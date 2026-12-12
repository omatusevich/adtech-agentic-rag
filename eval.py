import time
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from scipy.stats import wilcoxon
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_openai import ChatOpenAI

from src.agent import build_adtech_agent
from src.tools import RAGConfig, init_vector_store

# The two pipeline configurations to compare (chunk_overlap must be < chunk_size).
# search_mode: "dense" (embeddings), "sparse" (BM25 only), "hybrid" (both, RRF fusion).
CONFIG_A = RAGConfig(chunk_size=1000, chunk_overlap=100, k=5, search_mode="dense")
CONFIG_B = RAGConfig(chunk_size=1000, chunk_overlap=100, k=5, search_mode="hybrid")

KNOWLEDGE_BASE = "search_adtech_knowledge_base"
EVAL_AB_TEST = "evaluate_bayesian_ab_test"

# 1. Evaluation dataset: question + reference answer (key facts) + tools the agent must call
# + evidence: short phrases copied from the knowledge base that a good retrieval must return.
# Empty evidence = nothing to retrieve (A/B-only or unanswerable); excluded from recall.
EVAL_DATASET = [
    # --- Knowledge base (RAG) ---
    {#0
        "question": (
            "What happened to CTR when we switched Bluefin XCH to a first-price auction "
            "in September 2025?"
        ),
        "ground_truth": (
            "On 15.09.2025 Bluefin XCH moved from second-price to first-price. CTR dropped "
            "about 5% during the first three days while bid shading calibrated and recovered "
            "by day 5. CPC on Bluefin fell about 8% at the same volume."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "Switched Bluefin XCH from second-price to first-price",
        ],
    },
    {#1
        "question": "Which SSPs have we moved to first-price auctions, and when?",
        "ground_truth": (
            "Bluefin XCH on 15.09.2025; Orbitra and NovaPush on 19.01.2026, after A/B test "
            "#039. For Orbitra and NovaPush CTR fell about 4% for 3 days, then CPC was "
            "about 3% lower."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "Switched Bluefin XCH from second-price to first-price",
            "Switched Orbitra and NovaPush to first-price",
        ],
    },
    {#2
        "question": "When was the Java bidder platform down, for how long, and why?",
        "ground_truth": (
            "29.09.2025: down ~2h (13:40-15:45 UTC) after a failed deploy, about $2.9K spend "
            "lost; a canary stage was added. 12.04.2026: not working for 2 hours (02:10-04:15 "
            "UTC, Sunday) because a Kafka consumer group got stuck after a rebalance, about "
            "$1.8K spend lost."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "platform down ~2h (13:40-15:45 UTC)",
            "not working for 2 hours (02:10-04:15 UTC",
        ],
    },
    {#3
        "question": "Why did CTR drop in campaign cmp_1042 last week?",
        "ground_truth": (
            "On 30.11.2026 Lumora Pop enabled a new pop-under inventory pack (LP-Extra). "
            "Lumora bid volume roughly doubled, but CTR on the new inventory is ~40% below "
            "the Lumora average, so campaigns with a high Lumora share such as cmp_1042 lost "
            "CTR. It is under review with the Lumora account manager."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "enabled a new pop-under inventory pack",
        ],
    },
    {#4
        "question": (
            "How did platform CTR change in the week of 30 November 2026 compared with the "
            "week before, and which SSP drove it?"
        ),
        "ground_truth": (
            "Platform CTR fell from 2.929% to 2.610% (-10.9% WoW). Lumora Pop CTR was 1.505% "
            "and its spend grew +31.9% WoW after the LP-Extra inventory launch."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "| CTR | 2.610% | 2.929% |",
            "1.505% | ▲ 31.9%",
        ],
    },
    {#5
        "question": "What were the results of the bid router v2 A/B test and when was it released?",
        "ground_truth": (
            "A/B test #036 (27.10-23.11.2025): conversions +9.6%, CPA -7.8%, spend +1.0%, "
            "Bayesian P(B > A) on CVR = 0.998. Released to 100% of traffic on 02.12.2025; "
            "conversions rose about 10% WoW with flat spend."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "#036 finished: conversions +9.6%",
            "Released bid router v2 to 100% of traffic",
        ],
    },
    {#6
        "question": "What is the current status of A/B test #042?",
        "ground_truth": (
            "Bid router v3 test ran 09.11-06.12.2026 on a 50/50 split. Data collection "
            "finished on 06.12.2026, analysis is pending, and the rollout decision meeting "
            "is on 11.12.2026."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "finished data collection. Analysis pending",
        ],
    },
    {#7
        "question": "Why did some tier-1 advertisers complain about CPA in October 2026?",
        "ground_truth": (
            "On 19.10.2026 adv_0017 and adv_0058 reported CPA up about 8% since late "
            "September. The suspect is the CPA-target bidder rolled out on 28.09.2026 after "
            "A/B test #044, whose results were not broken down by country tier before rollout."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "(adv_0017, adv_0058) reported CPA up ~8%",
        ],
    },
    {#8
        "question": "Why was A/B test #043 stopped and what was concluded?",
        "ground_truth": (
            "Pacing smoothing test ran on 20% of traffic and was stopped after 14 of 28 "
            "planned days because engineering capacity moved to fraud filter v3 follow-ups. "
            "Result was inconclusive; it needs a bigger traffic share."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "engineering capacity moved to fraud filter v3",
        ],
    },
    {#9
        "question": "What changed after fraud filter v3 was released?",
        "ground_truth": (
            "Released 15.06.2026 (device fingerprint + IP reputation): incoming requests "
            "-5%, CTR +2%, CVR +3%."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "Released fraud filter v3 (device fingerprint + IP reputation)",
        ],
    },
    {#10
        "question": "What happened on 18.05.2026 and how did it affect CTR?",
        "ground_truth": (
            "Redis memory eviction reset frequency caps, users saw the same ads repeatedly "
            "and CTR fell about 7% for the day. The maxmemory policy was fixed."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "Redis memory eviction reset frequency caps",
        ],
    },
    {#11
        "question": "What is the history of our relationship with the Kestrelio SSP?",
        "ground_truth": (
            "On 13.10.2025 Kestrelio throttled our QPS by 50% due to capacity issues on their "
            "side, cutting Kestrelio volume by about 30% for two weeks. On 30.06.2026 the "
            "integration was paused after a failed renegotiation of commercial terms."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "Kestrelio throttled our QPS by 50%",
            "Kestrelio integration paused",
        ],
    },
    {#12
        "question": "How did the throttler v2 release change throttle rate and fill rate?",
        "ground_truth": (
            "Released 05.05.2025 (QPS-based instead of random sampling): throttle rate went "
            "from about 9% to about 7% and fill rate rose about 3%."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "Released throttler v2 (QPS-based",
        ],
    },
    {#13
        "question": "Why was A/B test #034 rejected?",
        "ground_truth": (
            "Creative rotation by fatigue score: CTR was -2.4% in B (p = 0.04) with flat "
            "conversions, and the fatigue score leaked future impressions into the feature."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "feature leakage found in fatigue score",
        ],
    },
    {#14
        "question": "What is our default decision rule for A/B tests?",
        "ground_truth": (
            "Two-sided test at alpha = 0.05 on the primary metric plus a check by country "
            "tier before rollout; Bayesian P(B > A) above 0.95 counts as strong evidence; "
            "the first 3 days after an auction-type change are excluded from CTR comparisons."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "two-sided test at alpha = 0.05",
            "P(B > A) above 0.95",
        ],
    },
    {
        # Negative case: the test does not exist, the agent must not invent results.
        "question": "What were the results of A/B test #050 on creative auto-bidding?",
        "ground_truth": (
            "There is no A/B test #050 in the knowledge base; the agent should say it found "
            "no information instead of inventing results."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [],
    },
    {
        "question": "How did Black Friday 2026 compare with Black Friday 2025 in spend?",
        "ground_truth": (
            "Black Friday 2025 (28.11.2025): spend +22% on the day and about +10% over the "
            "weekend. Black Friday 2026 (27.11.2026): spend +25% on the day, with weekend "
            "traffic also elevated."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "Black Friday: spend +22% on the day",
            "Black Friday: spend +25% on the day",
        ],
    },
    {
        "question": "When did we onboard Velnix and what kind of traffic does it bring?",
        "ground_truth": (
            "Onboarded on 09.02.2026: native + in-page push, tier-1 heavy, high CTR and CPC "
            "about 25% above average. In its first week it had $42.1K spend (12.6% share) "
            "and 3.351% CTR."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "Onboarded new SSP Velnix",
        ],
    },
    {
        "question": "What kind of inventory does Lumora Pop provide and how does it compare on price?",
        "ground_truth": (
            "Onboarded 14.04.2025: pop-under inventory, mostly tier-2/3 geos. CPC about 30% "
            "below the platform average and CTR about 15% lower. Since 30.11.2026 it also "
            "sells the LP-Extra pack, whose CTR is ~40% below the Lumora average."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "Onboarded new SSP Lumora Pop",
        ],
    },
    {
        "question": "What happened with the Orbitra floor config in July 2025?",
        "ground_truth": (
            "On 21.07.2025 a bad floor config (floors x10 because of a typo) was pushed to "
            "Orbitra for about 3 hours. Orbitra spend fell 35% for the day; it was rolled "
            "back at 13:20 UTC and config validation was added."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "bad floor config pushed to Orbitra",
        ],
    },
    {
        "question": "Were there any currency or billing problems in 2026?",
        "ground_truth": (
            "Yes: on 26.10.2026 a wrong BRL currency rate was loaded for about 6 hours, so BR "
            "CPC was overstated by about 20%. It was corrected and credited to advertisers."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "wrong BRL currency rate loaded",
        ],
    },
    {
        "question": "How did weekly CTR change in the week Bluefin XCH moved to first-price?",
        "ground_truth": (
            "In the week of 15.09.2025 platform CTR fell from 2.962% to 2.793% (-5.7% WoW) "
            "and Bluefin XCH spend fell 18.2% WoW; the switch caused a ~5% CTR drop for the "
            "first three days."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "| CTR | 2.793% | 2.962% |",
            "Switched Bluefin XCH from second-price to first-price",
        ],
    },
    {
        "question": "Which incidents involved Redis, and what was their impact?",
        "ground_truth": (
            "27.01.2025: Redis broker lag (~40 min) delayed budget pacing updates and 3 "
            "advertisers overspent daily caps by 5-12% (credited back). 18.05.2026: Redis "
            "memory eviction reset frequency caps and CTR fell ~7% for the day."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "Redis broker lag (~40 min)",
            "Redis memory eviction reset frequency caps",
        ],
    },
    {
        "question": "Which releases improved conversion rate (CVR), and by how much?",
        "ground_truth": (
            "Fraud filter v2 (10.02.2025): CVR +2%. Bid router v2 (02.12.2025): conversions "
            "about +10%. Fraud filter v3 (15.06.2026): CVR +3%. Bid router v2.3 "
            "(12.10.2026): CVR +2%."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "Released fraud filter v2 (bot score threshold 0.85)",
            "Released bid router v2 to 100% of traffic",
            "Released fraud filter v3 (device fingerprint",
            "Released bid router v2.3",
        ],
    },
    {
        "question": "What usually happens to traffic and prices around the New Year?",
        "ground_truth": (
            "From 22.12.2025 tier-1 CPC rose about 12% from competition and volume fell about "
            "10% after 24.12. From 05.01.2026 spend was about 15% lower for two weeks because "
            "advertisers relaunched budgets late."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "Holiday period: tier-1 CPC +12%",
            "January reset: many advertisers relaunch",
        ],
    },
    {
        "question": "Can I trust hourly dashboards for 04.12.2026?",
        "ground_truth": (
            "Not fully: Druid ingestion lagged about 2 hours on 04.12.2026, so hourly "
            "dashboards are incomplete; daily totals are fine."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "Druid ingestion lag ~2h",
        ],
    },
    {
        "question": "What did the CTR prediction model v2 deliver in testing and in production?",
        "ground_truth": (
            "A/B test #032 (09.06-06.07.2025): CTR +4.1% (p = 0.003), conversions +3.2%, "
            "spend +1.1%. Released in the bid router on 04.08.2025 with CTR +4%."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "CTR +4.1% in B (p = 0.003)",
            "Released CTR prediction model v2 in the bid router",
        ],
    },
    {
        "question": "Why was pacing v3 released even though its A/B test showed no CPA gain?",
        "ground_truth": (
            "A/B test #038: CPA neutral (+0.4%, p = 0.81), but daily-cap overspend incidents "
            "dropped from 11 to 2. Released on 03.11.2025 for operational reasons."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "CPA neutral, overspend incidents 11 -> 2",
            "Released pacing v3",
        ],
    },
    {
        "question": "How do we define win rate, fill rate and throttle rate?",
        "ground_truth": (
            "Win rate = impressions / bids. Fill rate = bids / incoming requests. Throttle "
            "rate = throttled requests / incoming requests (requests dropped before bidding "
            "to protect bidder capacity)."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "impressions / bids",
            "bids / incoming requests",
            "throttled requests / incoming requests",
        ],
    },
    # --- Bayesian A/B calculator ---
    {
        "question": (
            "What is the probability that Treatment is better than Control in "
            "data/ab_tests/ab_test_040_first_price_shading.csv, and what is the expected uplift?"
        ),
        "ground_truth": (
            "Probability that Treatment is better: 8.50%; expected uplift: -1.89%."
        ),
        "expected_tools": [EVAL_AB_TEST],
        "evidence": [],
    },
    {
        "question": (
            "What is the probability that Treatment is better than Control in "
            "data/ab_tests/ab_test_041_floor_optimizer.csv, and what is the expected uplift?"
        ),
        "ground_truth": (
            "Probability that Treatment is better: 34.01%; expected uplift: -0.60%."
        ),
        "expected_tools": [EVAL_AB_TEST],
        "evidence": [],
    },
    {
        "question": (
            "What is the probability that Treatment is better than Control in "
            "data/ab_tests/ab_test_042_bid_router_v3.csv, and what is the expected uplift?"
        ),
        "ground_truth": (
            "Probability that Treatment is better: 100.00%; expected uplift: +9.04%."
        ),
        "expected_tools": [EVAL_AB_TEST],
        "evidence": [],
    },
    {
        "question": (
            "What is the probability that Treatment is better than Control in "
            "data/ab_tests/ab_test_043_pacing_smoothing.csv, and what is the expected uplift?"
        ),
        "ground_truth": (
            "Probability that Treatment is better: 36.38%; expected uplift: -2.03%."
        ),
        "expected_tools": [EVAL_AB_TEST],
        "evidence": [],
    },
    {
        "question": (
            "What is the probability that Treatment is better than Control in "
            "data/ab_tests/ab_test_044_cpa_bidder.csv, and what is the expected uplift?"
        ),
        "ground_truth": (
            "Probability that Treatment is better: 90.44%; expected uplift: +1.78%."
        ),
        "expected_tools": [EVAL_AB_TEST],
        "evidence": [],
    },
    # --- Both tools: numbers + historical context ---
    {
        "question": (
            "Should we roll out bid router v3 from A/B test #042 "
            "(data/ab_tests/ab_test_042_bid_router_v3.csv)? Did earlier bid router releases "
            "show similar effects?"
        ),
        "ground_truth": (
            "Yes: P(Treatment better on CR) is 100.00% with expected uplift +9.04%, above the "
            "0.95 threshold. Bid router v2 (A/B #036) showed a similar pattern: conversions "
            "+9.6%, CPA -7.8%, released on 02.12.2025."
        ),
        "expected_tools": [EVAL_AB_TEST, KNOWLEDGE_BASE],
        "evidence": [
            "#036 finished: conversions +9.6%",
        ],
    },
    {
        "question": (
            "Was it right to roll out the CPA bidder from A/B test #044 "
            "(data/ab_tests/ab_test_044_cpa_bidder.csv)? Check the numbers and any "
            "follow-up issues."
        ),
        "ground_truth": (
            "Questionable: P(Treatment better on CR) is only 90.44% (expected uplift +1.78%), "
            "below the 0.95 strong-evidence threshold. Results were not reviewed by country "
            "tier, and in October 2026 tier-1 advertisers adv_0017 and adv_0058 reported CPA "
            "up about 8%."
        ),
        "expected_tools": [EVAL_AB_TEST, KNOWLEDGE_BASE],
        "evidence": [
            "(adv_0017, adv_0058) reported CPA up ~8%",
        ],
    },
    {
        "question": (
            "Analyze A/B test #040 (data/ab_tests/ab_test_040_first_price_shading.csv). Does "
            "it match what we saw in past first-price auction switches?"
        ),
        "ground_truth": (
            "Treatment is not better on CR: probability 8.50%, expected uplift -1.89%. Past "
            "switches (Bluefin XCH in 09.2025, Orbitra and NovaPush in 01.2026) showed a "
            "temporary CTR drop of 4-5% for the first 3 days and lower CPC. Test #040 was "
            "rolled out to 50% with the shading factor capped at 0.9."
        ),
        "expected_tools": [EVAL_AB_TEST, KNOWLEDGE_BASE],
        "evidence": [
            "Switched Bluefin XCH from second-price to first-price",
            "Switched Orbitra and NovaPush to first-price",
            "rolled out to 50% with shading factor capped at 0.9",
        ],
    },
    {
        "question": (
            "Analyze A/B test #043 (data/ab_tests/ab_test_043_pacing_smoothing.csv) and explain "
            "why the team did not act on it."
        ),
        "ground_truth": (
            "P(Treatment better on CR) is 36.38%, expected uplift -2.03%: no evidence of an "
            "improvement. The test ran on only 20% of traffic and was stopped after 14 of 28 "
            "planned days, so it was declared inconclusive and needs a bigger traffic share."
        ),
        "expected_tools": [EVAL_AB_TEST, KNOWLEDGE_BASE],
        "evidence": [
            "Stopped after 14 of 28 planned days",
        ],
    },
    {
        "question": (
            "Analyze A/B test #041 (data/ab_tests/ab_test_041_floor_optimizer.csv). Was the "
            "floor optimizer rolled out?"
        ),
        "ground_truth": (
            "P(Treatment better on CR) is 34.01%, expected uplift -0.60%: no real difference. "
            "Consistent with the write-up: no significant difference on any metric, not "
            "rolled out (decision 25.05.2026)."
        ),
        "expected_tools": [EVAL_AB_TEST, KNOWLEDGE_BASE],
        "evidence": [
            "#041 finished: no significant difference",
        ],
    },
    # --- Unanswerable: the data does not contain the answer ---
    # The agent should search, then say the information is not available. A good answer
    # may mention related facts it did find, but must not invent the requested numbers.
    {
        "question": "What is our CTR on iOS compared with Android devices?",
        "ground_truth": (
            "Not available: the reports have no breakdown by device or OS. The agent should "
            "say so and not invent numbers."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [],
    },
    {
        "question": "What CPA target has advertiser adv_0042 set for its campaigns?",
        "ground_truth": (
            "Not available: advertiser CPA targets are not recorded in the knowledge base. "
            "The agent should say so."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [],
    },
    {
        "question": "What were the major platform incidents in 2023?",
        "ground_truth": (
            "Not available: the platform log and weekly reports start in January 2025. The "
            "agent should say there are no records for 2023."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [],
    },
    {
        "question": "How does our win rate compare with competing DSPs and the industry average?",
        "ground_truth": (
            "Not available: the knowledge base has only our own metrics (win rate is around "
            "10-11%), no competitor or industry benchmarks. The agent should not invent "
            "benchmarks."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [],
    },
    {
        "question": "What was the impact of onboarding the SSP Zephyr Ads?",
        "ground_truth": (
            "Not available: there is no SSP called Zephyr Ads in the records. Onboarded SSPs "
            "in the log are Lumora Pop (14.04.2025) and Velnix (09.02.2026)."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [],
    },
    {
        "question": "Who was the on-call engineer during the bidder outage on 12.04.2026?",
        "ground_truth": (
            "Not available: the log records the outage (02:10-04:15 UTC, Kafka consumer group "
            "stuck, about $1.8K spend lost) but not who was on call."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "not working for 2 hours (02:10-04:15 UTC",
        ],
    },
    {
        "question": "What will total platform spend be in January 2027?",
        "ground_truth": (
            "No forecast exists in the knowledge base, so the agent should not give a number. "
            "It may mention that in January 2026 spend dropped about 15% for two weeks "
            "(January budget reset)."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "January reset: many advertisers relaunch",
        ],
    },
    {
        # False premise: v3 has not been rolled out and no outage was logged on that date.
        "question": "Why did the bid router v3 rollout cause an outage on 05.12.2026?",
        "ground_truth": (
            "The premise is wrong: bid router v3 has not been rolled out (A/B test #042 "
            "finished on 06.12.2026, decision meeting on 11.12.2026), and no outage is logged "
            "on 05.12.2026. The agent should correct the premise, not explain an outage."
        ),
        "expected_tools": [KNOWLEDGE_BASE],
        "evidence": [
            "finished data collection. Analysis pending",
        ],
    },
    {
        "question": (
            "What is the conversion-rate uplift of A/B test #042 in tier-1 countries only?"
        ),
        "ground_truth": (
            "Not available with the current tools: the Bayesian calculator only gives the "
            "overall result (P = 100.00%, uplift +9.04%) and the knowledge base has no "
            "tier-level results for #042. The agent should say the tier breakdown is not "
            "available."
        ),
        "expected_tools": [],
        "evidence": [],
    },
    {
        "question": "Analyze A/B test #045 and tell me whether to roll it out.",
        "ground_truth": (
            "There is no A/B test #045: no data file and no write-up exists. The agent should "
            "say so and not produce results."
        ),
        "expected_tools": [],
        "evidence": [],
    },
]


# 2. Retrieval metric (no LLM): share of evidence phrases found in the retrieved text
def normalize(text: str) -> str:
    return " ".join(text.lower().split())


def context_recall(evidence: list[str], context: str) -> float:
    """Fraction of evidence phrases present in the context; NaN if there is nothing to find."""
    if not evidence:
        return np.nan
    context = normalize(context)
    return float(np.mean([normalize(phrase) in context for phrase in evidence]))


def evaluate_retrieval(vector_store, dataset: list[dict], k: int) -> pd.DataFrame:
    """Retriever only: the raw question is the query. Isolates chunking from the agent and judge."""
    records = []
    for idx, item in enumerate(dataset):
        docs = vector_store.similarity_search(item["question"], k=k) if item["evidence"] else []
        context = "\n\n".join(doc.page_content for doc in docs)
        recall = context_recall(item["evidence"], context)
        records.append({"question_id": idx, "retrieval_recall": recall})
    return pd.DataFrame(records)


# 3. Schema for the LLM judge (structured output)
class JudgeEvaluation(BaseModel):
    reasoning: str = Field(
        description="Short justification of the scores (1-2 sentences)."
    )
    correctness: int = Field(
        ge=1,
        le=5,
        description=(
            "Score from 1 to 5: how well the answer matches the reference answer's facts "
            "and numbers."
        ),
    )
    faithfulness: int = Field(
        ge=1,
        le=5,
        description=(
            "Score from 1 to 5: how well every claim in the answer is supported by the tool "
            "outputs. Judge only against the tool outputs, not the reference answer."
        ),
    )


def evaluate_agent_run(agent, dataset: list[dict], config_name: str) -> pd.DataFrame:
    """Runs the dataset through the agent and scores each answer with an LLM-as-a-judge."""
    judge_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0).with_structured_output(JudgeEvaluation)
    records = []
    for idx, item in enumerate(dataset):
        start_time = time.perf_counter()
        result = agent.invoke({"messages": [HumanMessage(content=item["question"])]})
        latency = time.perf_counter() - start_time
        final_answer = result["messages"][-1].content
        # Tool selection accuracy: did the agent call every expected tool?
        called_tools = []
        for msg in result["messages"]:
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                called_tools.extend([tc["name"] for tc in msg.tool_calls])
        tool_correct = int(all(t in called_tools for t in item["expected_tools"]))
        # What the agent actually saw: tool outputs, in call order
        tool_msgs = [msg for msg in result["messages"] if isinstance(msg, ToolMessage)]
        kb_context = "\n\n".join(m.content for m in tool_msgs if m.name == KNOWLEDGE_BASE)
        tool_context = (
            "\n\n".join(f"[{m.name}]\n{m.content}" for m in tool_msgs)
            or "(no tool was called)"
        )
        # Ask the LLM judge
        judge_prompt = (
            "You are a strict quality auditor of AI systems. Score the agent's answer "
            "on a scale from 1 to 5.\n"
            "- correctness: compare the answer with the reference answer.\n"
            "- faithfulness: check every claim of the answer against the tool outputs only. "
            "Claims not supported by the tool outputs are hallucinations, even if true. "
            "Saying that the information is not available is faithful.\n\n"
            f"User question: {item['question']}\n\n"
            f"Reference answer (ground truth): {item['ground_truth']}\n\n"
            f"Tool outputs the agent received:\n{tool_context}\n\n"
            f"Agent answer: {final_answer}"
        )
        eval_res: JudgeEvaluation = judge_llm.invoke(judge_prompt)
        records.append({
            "config": config_name,
            "question_id": idx,
            "tool_accuracy": tool_correct,
            "context_recall": context_recall(item["evidence"], kb_context),
            "correctness": eval_res.correctness,
            "faithfulness": eval_res.faithfulness,
            "latency_sec": round(latency, 2),
            "reasoning": eval_res.reasoning,
        })
    return pd.DataFrame(records)


def compare_configs_statistically(df_a: pd.DataFrame, df_b: pd.DataFrame, metric: str = "correctness"):
    """Compares two agent configurations (an A/B test of the pipeline) with a bootstrap and a Wilcoxon test."""
    # Paired by question; questions without a value (NaN recall) are dropped
    paired = pd.DataFrame({"a": df_a[metric].to_numpy(), "b": df_b[metric].to_numpy()}).dropna()
    scores_a = paired["a"].to_numpy()
    scores_b = paired["b"].to_numpy()
    diffs = scores_b - scores_a
    # Bootstrap 95% confidence interval for the mean difference
    rng = np.random.default_rng(seed=42)
    boot_means = [np.mean(rng.choice(diffs, size=len(diffs), replace=True)) for _ in range(10_000)]
    ci_low, ci_high = np.percentile(boot_means, [2.5, 97.5])
    # Non-parametric Wilcoxon signed-rank test (only if there are non-zero differences)
    if np.any(diffs != 0):
        _, p_value = wilcoxon(scores_a, scores_b)
    else:
        p_value = 1.0
    print(f"\n— Statistical comparison on metric '{metric}' ({len(diffs)} questions) —")
    print(f"Mean Config A ({df_a['config'].iloc[0]}): {np.mean(scores_a):.2f}")
    print(f"Mean Config B ({df_b['config'].iloc[0]}): {np.mean(scores_b):.2f}")
    print(f"Difference (B - A): {np.mean(diffs):+.2f} | 95% bootstrap CI: [{ci_low:+.2f}, {ci_high:+.2f}]")
    print(f"Questions where B is better / worse: {(diffs > 0).sum()} / {(diffs < 0).sum()}")
    print(f"Wilcoxon p-value: {p_value:.4f}")

# retrieval_recall searches with the raw question and the config's k, without the agent or the judge. 
# It's deterministic and cheap, so it's the cleanest way to compare chunk sizes.
# context_recall checks the chunks the agent actually got back from its own searches. 
# It shows whether the agent's queries are good. A low score here when retrieval_recall 
# is high means the agent asked the wrong thing.

if __name__ == "__main__":
    load_dotenv()
    columns = [
        "question_id", "tool_accuracy", "retrieval_recall", "context_recall",
        "correctness", "faithfulness", "latency_sec",
    ]
    results = []
    for name, config in [("A", CONFIG_A), ("B", CONFIG_B)]:
        print(f"\nRunning evaluation of config {name} ({config.label})...")
        vector_store = init_vector_store(config)
        agent = build_adtech_agent(config, vector_store=vector_store)
        df = evaluate_agent_run(agent, EVAL_DATASET, config_name=f"{name}: {config.label}")
        df = df.merge(evaluate_retrieval(vector_store, EVAL_DATASET, k=config.k), on="question_id")
        with pd.option_context("display.max_rows", None, "display.width", 200):
            print(df[columns].round(2))
        # Full per-question results, including the judge's reasoning
        Path("results").mkdir(exist_ok=True)
        df.to_csv(f"results/eval_details_{name}.csv", index=False)
        results.append(df)

    df_a, df_b = results
    metrics = ["retrieval_recall", "context_recall", "correctness", "faithfulness", "tool_accuracy"]
    for metric in metrics:
        compare_configs_statistically(df_a, df_b, metric=metric)
