"""Generate fully synthetic adtech data for the agentic RAG pet project.

Every name, ID and number produced here is invented. The output imitates a
programmatic pop/push ad platform: an event log, weekly KPI reports, A/B test
write-ups (knowledge base for RAG) plus A/B test CSVs and campaign daily stats
(tabular data for the analytics tool).

Usage:
    python scripts/generate_data.py

Output is deterministic for a fixed SEED.
"""
import datetime as dt
import json
import math
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / 'data'
KB_DIR = DATA_DIR / 'knowledge_base'
AB_DIR = DATA_DIR / 'ab_tests'

START_DATE = dt.date(2025, 1, 6)  # Monday
END_DATE = dt.date(2026, 12, 6)  # Sunday, last full week before "today" (10.12.2026)
REPORT_LAG_DAYS = 3

_SEEDS = np.random.SeedSequence(SEED).spawn(8)
RNG_PLATFORM = np.random.default_rng(_SEEDS[0])
RNG_CAMPAIGNS = np.random.default_rng(_SEEDS[1])
RNG_EVENTS = np.random.default_rng(_SEEDS[2])
RNG_BAYES = np.random.default_rng(_SEEDS[4])

# --------------------------------------------------------------------------------------
# Reference entities (all invented)
# --------------------------------------------------------------------------------------
COUNTRY_TIERS = {
    'US': 1, 'GB': 1, 'DE': 1, 'CA': 1, 'AU': 1, 'FR': 1, 'NL': 1, 'SE': 1,
    'BR': 2, 'MX': 2, 'PL': 2, 'ES': 2, 'IT': 2, 'TR': 2, 'ZA': 2, 'AR': 2,
    'IN': 3, 'ID': 3, 'PH': 3, 'VN': 3, 'NG': 3, 'PK': 3, 'EG': 3, 'BD': 3, 'TH': 3,
}
TIER_CPC = {1: 0.085, 2: 0.038, 3: 0.016}
TIER_CVR = {1: 0.024, 2: 0.020, 3: 0.016}
TIER_CTR = {1: 1.10, 2: 1.00, 3: 0.92}

SSPS = [
    {'name': 'NovaPush', 'share': 0.28, 'wr': 1.05, 'ctr': 1.00, 'cpc': 1.00},
    {'name': 'Bluefin XCH', 'share': 0.22, 'wr': 0.95, 'ctr': 1.10, 'cpc': 1.15},
    {'name': 'Orbitra', 'share': 0.18, 'wr': 1.10, 'ctr': 0.95, 'cpc': 0.90},
    {
        'name': 'Kestrelio', 'share': 0.12, 'wr': 0.90, 'ctr': 1.05, 'cpc': 1.05,
        'end': dt.date(2026, 6, 30),
    },
    {
        'name': 'Lumora Pop', 'share': 0.14, 'wr': 1.20, 'ctr': 0.85, 'cpc': 0.70,
        'start': dt.date(2025, 4, 14),
    },
    {'name': 'Tidewave Ads', 'share': 0.08, 'wr': 1.00, 'ctr': 1.00, 'cpc': 1.00},
    {
        'name': 'Velnix', 'share': 0.10, 'wr': 0.90, 'ctr': 1.20, 'cpc': 1.25,
        'start': dt.date(2026, 2, 9),
    },
]
SSP_NAMES = [s['name'] for s in SSPS]

VERTICALS = [
    'igaming', 'finance', 'utilities', 'ecommerce', 'vpn', 'mobile_apps', 'sweepstakes',
    'nutra',
]

METRICS = ['volume', 'fill', 'throttle', 'win_rate', 'ctr', 'cvr', 'cpc', 'margin']

# --------------------------------------------------------------------------------------
# A/B tests
# --------------------------------------------------------------------------------------
AB_TESTS = [
    {
        'id': 40,
        'slug': 'first_price_shading',
        'name': 'First-price bid shading',
        'start': dt.date(2026, 3, 2),
        'days': 21,
        'rows': 250_000,
        'traffic_share': 1.0,
        'hypothesis': (
            'Shading bids in first-price auctions lowers CPC without hurting CTR or '
            'conversions.'
        ),
        'planted': (
            'B: CPC -8%, win rate -3%, CTR -5% during the first 3 days (shading model '
            'calibrating), then back to baseline. CVR unchanged.'
        ),
        'status': 'completed',
        'decision_date': dt.date(2026, 3, 23),
        'decision': (
            'Rolled out to 50% of traffic with shading factor capped at 0.9. The ~11% spend '
            'drop (lower CPC and win rate) was judged too large for margin at full rollout; '
            'revisit in Q3.'
        ),
    },
    {
        'id': 41,
        'slug': 'floor_optimizer',
        'name': 'Dynamic floor optimizer',
        'start': dt.date(2026, 5, 4),
        'days': 21,
        'rows': 200_000,
        'traffic_share': 1.0,
        'hypothesis': 'Learning per-publisher floors raises margin without losing volume.',
        'planted': 'No effect: A and B are drawn from identical distributions.',
        'status': 'completed',
        'decision_date': dt.date(2026, 5, 25),
        'decision': 'No significant difference on any metric. Not rolled out.',
    },
    {
        'id': 42,
        'slug': 'bid_router_v3',
        'name': 'Bid router v3',
        'start': dt.date(2026, 11, 9),
        'days': 28,
        'rows': 300_000,
        'traffic_share': 1.0,
        'hypothesis': (
            'Bid router v3 (conversion-aware publisher routing) increases conversion rate '
            'and lowers CPA at similar spend.'
        ),
        'planted': 'B: CVR (conversions / clicks) +8%, CPC +2%. CPA about -5.5%.',
        'status': 'analysis_pending',
        'decision_date': dt.date(2026, 12, 11),
        'decision': None,
    },
    {
        'id': 43,
        'slug': 'pacing_smoothing',
        'name': 'Pacing smoothing',
        'start': dt.date(2026, 7, 6),
        'days': 14,
        'rows': 60_000,
        'traffic_share': 0.2,
        'hypothesis': 'Smoother intraday pacing increases conversions at equal spend.',
        'planted': 'B: CVR +1.5% (true but tiny effect); test is heavily underpowered.',
        'status': 'stopped_early',
        'decision_date': dt.date(2026, 7, 20),
        'decision': (
            'Stopped after 14 of 28 planned days (engineering capacity moved to fraud '
            'filter v3 follow-ups). Inconclusive: needs a bigger traffic share.'
        ),
    },
    {
        'id': 44,
        'slug': 'cpa_bidder',
        'name': 'CPA-target bidder',
        'start': dt.date(2026, 9, 7),
        'days': 21,
        'rows': 250_000,
        'traffic_share': 1.0,
        'hypothesis': 'Bidding toward advertiser CPA targets increases total conversions.',
        'planted': (
            'B: CVR -6% in tier-1 countries, +10% in tier-2/3; B also shifts bid volume '
            'toward tier-3 (x1.3) and away from tier-1 (x0.85). Overall B looks better, '
            'but tier-1 advertisers are worse off (Simpson-style mix effect).'
        ),
        'status': 'completed',
        'decision_date': dt.date(2026, 9, 28),
        'decision': 'Rolled out to 100% of traffic based on overall CPA improvement.',
    },
]

# Historical tests that only exist as text in the knowledge base.
TEXT_ONLY_TESTS = [
    {
        'id': 31, 'name': 'Publisher bid caps tuning',
        'start': dt.date(2025, 3, 3), 'end': dt.date(2025, 3, 23),
        'result': (
            'CPA -2.9% in B (95% CI -7.1% .. +1.4%), p = 0.19. Not significant. '
            'Not rolled out.'
        ),
    },
    {
        'id': 32, 'name': 'CTR prediction model v2',
        'start': dt.date(2025, 6, 9), 'end': dt.date(2025, 7, 6),
        'result': (
            'CTR +4.1% in B (p = 0.003), conversions +3.2%, spend +1.1%. '
            'Rolled out on 04.08.2025.'
        ),
    },
    {
        'id': 34, 'name': 'Creative rotation by fatigue score',
        'start': dt.date(2025, 8, 18), 'end': dt.date(2025, 9, 7),
        'result': (
            'CTR -2.4% in B (p = 0.04), conversions flat. Hypothesis rejected; '
            'fatigue score was leaking future impressions into the feature.'
        ),
    },
    {
        'id': 36, 'name': 'Bid router v2',
        'start': dt.date(2025, 10, 27), 'end': dt.date(2025, 11, 23),
        'result': (
            'Conversions +9.6%, CPA -7.8%, spend +1.0%. Bayesian P(B > A) on CVR = 0.998. '
            'Rolled out to 100% on 02.12.2025.'
        ),
    },
    {
        'id': 38, 'name': 'Pacing v3',
        'start': dt.date(2025, 9, 22), 'end': dt.date(2025, 10, 19),
        'result': (
            'CPA neutral (+0.4%, p = 0.81), but daily-cap overspend incidents dropped from '
            '11 to 2. Rolled out on 03.11.2025 for operational reasons.'
        ),
    },
    {
        'id': 39, 'name': 'Second-price to first-price on Orbitra',
        'start': dt.date(2025, 12, 1), 'end': dt.date(2025, 12, 21),
        'result': (
            'CTR -4.6% in B during the first 3 days, recovered by day 5. Overall CPC -3%, '
            'conversions flat. Rolled out on 19.01.2026 together with NovaPush.'
        ),
    },
]

# --------------------------------------------------------------------------------------
# Event log. Each effect: metric multiplier, optional SSP scope, optional duration (days).
# --------------------------------------------------------------------------------------
KEY_EVENTS = [
    ('13.01.2025', 'release',
     'Released bid router v1.4 with per-publisher bid caps. Fill rate +2%.',
     [{'metric': 'fill', 'mult': 1.02}]),
    ('27.01.2025', 'incident',
     'Incident: Redis broker lag (~40 min) delayed budget pacing updates; 3 advertisers '
     'overspent daily caps by 5-12%. Overspend credited back.',
     [{'metric': 'margin', 'mult': 0.97, 'days': 1}]),
    ('10.02.2025', 'release',
     'Released fraud filter v2 (bot score threshold 0.85). Win rate -4% as suspicious '
     'impressions are no longer bought; CTR +3%, CVR +2%.',
     [
         {'metric': 'win_rate', 'mult': 0.96},
         {'metric': 'ctr', 'mult': 1.03},
         {'metric': 'cvr', 'mult': 1.02},
     ]),
    ('03.03.2025', 'ab_test', 'A/B test #031 (publisher bid caps tuning) started, 50/50 split.',
     []),
    ('24.03.2025', 'incident',
     'Incident: Java bidder GC pauses caused timeouts on NovaPush 09:00-11:30 UTC. NovaPush '
     'win rate -20% for the day. Heap settings fixed.',
     [{'metric': 'win_rate', 'mult': 0.80, 'days': 1, 'ssp': 'NovaPush'}]),
    ('24.03.2025', 'ab_test', 'A/B test #031 finished: CPA -2.9%, not significant. Not rolled out.',
     []),
    ('14.04.2025', 'ssp',
     'Onboarded new SSP Lumora Pop (pop-under inventory, mostly tier-2/3 geos). Cheap '
     'traffic: CPC about 30% below platform average, CTR about 15% lower.',
     []),
    ('05.05.2025', 'release',
     'Released throttler v2 (QPS-based instead of random sampling). Throttle rate down '
     'from ~9% to ~7%, fill rate +3%.',
     [{'metric': 'throttle', 'mult': 0.78}, {'metric': 'fill', 'mult': 1.03}]),
    ('19.05.2025', 'data',
     'Data delay: Athena partitions for 17-18.05 landed ~6h late. Reports were delayed; no '
     'traffic impact.',
     []),
    ('09.06.2025', 'ab_test', 'A/B test #032 (CTR prediction model v2) started.', []),
    ('07.07.2025', 'seasonality',
     'Summer slowdown: tier-1 advertisers cut budgets, platform spend about -6% through '
     'July-August.',
     [{'metric': 'volume', 'mult': 0.94, 'days': 56}]),
    ('21.07.2025', 'incident',
     'Incident: bad floor config pushed to Orbitra (floors x10 due to a typo) for ~3h. '
     'Orbitra spend -35% for the day. Rolled back 13:20 UTC; config validation added.',
     [{'metric': 'volume', 'mult': 0.65, 'days': 1, 'ssp': 'Orbitra'}]),
    ('04.08.2025', 'release',
     'Released CTR prediction model v2 in the bid router (after A/B #032). CTR +4%.',
     [{'metric': 'ctr', 'mult': 1.04}]),
    ('18.08.2025', 'ab_test', 'A/B test #034 (creative rotation by fatigue score) started.',
     []),
    ('08.09.2025', 'ab_test',
     'A/B test #034 rejected: CTR -2.4% in B; feature leakage found in fatigue score.', []),
    ('15.09.2025', 'auction',
     'Switched Bluefin XCH from second-price to first-price auction. CTR dropped ~5% during '
     'the first three days while bid shading calibrated, recovered by day 5. CPC on '
     'Bluefin -8% at the same volume.',
     [
         {'metric': 'ctr', 'mult': 0.95, 'days': 3, 'ssp': 'Bluefin XCH'},
         {'metric': 'cpc', 'mult': 0.92, 'ssp': 'Bluefin XCH'},
     ]),
    ('22.09.2025', 'ab_test', 'A/B test #038 (pacing v3) started.', []),
    ('29.09.2025', 'incident',
     'Incident: Java bidder platform down ~2h (13:40-15:45 UTC) after a failed deploy. '
     'About $2.9K spend lost. Deploy pipeline now requires canary stage.',
     [{'metric': 'volume', 'mult': 0.92, 'days': 1}]),
    ('13.10.2025', 'ssp',
     'Kestrelio throttled our QPS by 50% because of capacity issues on their side; '
     'Kestrelio volume -30% for two weeks.',
     [{'metric': 'volume', 'mult': 0.70, 'days': 14, 'ssp': 'Kestrelio'}]),
    ('20.10.2025', 'ab_test',
     'A/B test #038 finished: CPA neutral, overspend incidents 11 -> 2.', []),
    ('27.10.2025', 'ab_test', 'A/B test #036 (bid router v2) started, 50/50 split.', []),
    ('03.11.2025', 'release',
     'Released pacing v3 (smoother intraday budget delivery) after A/B #038.', []),
    ('24.11.2025', 'ab_test',
     'A/B test #036 finished: conversions +9.6%, CPA -7.8%. Rollout approved.', []),
    ('28.11.2025', 'seasonality',
     'Black Friday: spend +22% on the day, about +10% over the weekend.',
     [{'metric': 'volume', 'mult': 1.22, 'days': 1}]),
    ('29.11.2025', 'seasonality', 'Black Friday weekend traffic.',
     [{'metric': 'volume', 'mult': 1.10, 'days': 2}]),
    ('01.12.2025', 'ab_test', 'A/B test #039 (first-price on Orbitra) started.', []),
    ('02.12.2025', 'release',
     'Released bid router v2 to 100% of traffic. Number of conversions increased ~10% WoW, '
     'spend flat.',
     [{'metric': 'cvr', 'mult': 1.10}]),
    ('22.12.2025', 'seasonality',
     'Holiday period: tier-1 CPC +12% from competition, volume -10% after 24.12.',
     [{'metric': 'cpc', 'mult': 1.12, 'days': 14}, {'metric': 'volume', 'mult': 0.90,
                                                    'days': 12, 'offset': 2}]),
    ('05.01.2026', 'seasonality',
     'January reset: many advertisers relaunch budgets late; spend about -15% for two '
     'weeks.',
     [{'metric': 'volume', 'mult': 0.85, 'days': 14}]),
    ('19.01.2026', 'auction',
     'Switched Orbitra and NovaPush to first-price auction (after A/B #039). CTR -4% for '
     '3 days on both, CPC -3% afterwards.',
     [
         {'metric': 'ctr', 'mult': 0.96, 'days': 3, 'ssp': 'Orbitra'},
         {'metric': 'ctr', 'mult': 0.96, 'days': 3, 'ssp': 'NovaPush'},
         {'metric': 'cpc', 'mult': 0.97, 'ssp': 'Orbitra'},
         {'metric': 'cpc', 'mult': 0.97, 'ssp': 'NovaPush'},
     ]),
    ('09.02.2026', 'ssp',
     'Onboarded new SSP Velnix (native + in-page push, tier-1 heavy). High CTR, CPC about '
     '25% above average.',
     []),
    ('02.03.2026', 'ab_test', 'A/B test #040 (first-price bid shading) started, 50/50 split.',
     []),
    ('23.03.2026', 'ab_test',
     'A/B test #040 decided: rolled out to 50% with shading factor capped at 0.9.',
     [{'metric': 'cpc', 'mult': 0.96}]),
    ('12.04.2026', 'incident',
     'Incident: Java bidder platform was not working for 2 hours (02:10-04:15 UTC, Sunday) '
     '- Kafka consumer group stuck after rebalance. About $1.8K spend lost.',
     [{'metric': 'volume', 'mult': 0.93, 'days': 1}]),
    ('04.05.2026', 'ab_test', 'A/B test #041 (dynamic floor optimizer) started.', []),
    ('18.05.2026', 'incident',
     'Incident: Redis memory eviction reset frequency caps; users saw the same ads '
     'repeatedly and CTR fell ~7% for the day. maxmemory policy fixed.',
     [{'metric': 'ctr', 'mult': 0.93, 'days': 1}]),
    ('25.05.2026', 'ab_test', 'A/B test #041 finished: no significant difference.', []),
    ('15.06.2026', 'release',
     'Released fraud filter v3 (device fingerprint + IP reputation). Incoming requests '
     '-5%, CTR +2%, CVR +3%.',
     [
         {'metric': 'volume', 'mult': 0.95},
         {'metric': 'ctr', 'mult': 1.02},
         {'metric': 'cvr', 'mult': 1.03},
     ]),
    ('30.06.2026', 'ssp',
     'Kestrelio integration paused after failed renegotiation of commercial terms.', []),
    ('06.07.2026', 'ab_test',
     'A/B test #043 (pacing smoothing) started on 20% of traffic.', []),
    ('20.07.2026', 'ab_test',
     'A/B test #043 stopped early after 14 days; inconclusive.', []),
    ('03.08.2026', 'data',
     'Data delay: S3 outage in eu-central-1, ETL delayed ~5h. Bidding unaffected.', []),
    ('07.09.2026', 'ab_test', 'A/B test #044 (CPA-target bidder) started, 50/50 split.', []),
    ('28.09.2026', 'ab_test',
     'A/B test #044 rolled out to 100%: overall conversions up, CPA down.',
     [{'metric': 'cvr', 'mult': 1.03}]),
    ('12.10.2026', 'release',
     'Released bid router v2.3: publisher quality scores refreshed hourly instead of '
     'daily. CVR +2%.',
     [{'metric': 'cvr', 'mult': 1.02}]),
    ('19.10.2026', 'advertiser',
     'Two tier-1 advertisers (adv_0017, adv_0058) reported CPA up ~8% since late '
     'September. Investigation open; CPA bidder rollout (A/B #044) is a suspect.',
     []),
    ('26.10.2026', 'incident',
     'Incident: wrong BRL currency rate loaded for ~6h; BR CPC overstated ~20%. Corrected '
     'and credited to advertisers.',
     []),
    ('09.11.2026', 'ab_test',
     'A/B test #042 (bid router v3) started, 50/50 split, planned 28 days.', []),
    ('27.11.2026', 'seasonality', 'Black Friday: spend +25% on the day.',
     [{'metric': 'volume', 'mult': 1.25, 'days': 1}]),
    ('28.11.2026', 'seasonality', 'Black Friday weekend traffic.',
     [{'metric': 'volume', 'mult': 1.10, 'days': 2}]),
    ('30.11.2026', 'ssp',
     'Lumora Pop enabled a new pop-under inventory pack ("LP-Extra"). Lumora bid volume '
     'roughly doubled, but CTR on the new inventory is ~40% below Lumora average. '
     'Campaigns with a high Lumora share (e.g. cmp_1042) show a CTR drop. Under review '
     'with Lumora account manager.',
     [
         {'metric': 'volume', 'mult': 2.2, 'ssp': 'Lumora Pop'},
         {'metric': 'ctr', 'mult': 0.6, 'ssp': 'Lumora Pop'},
     ]),
    ('04.12.2026', 'data',
     'Data delay: Druid ingestion lag ~2h; hourly dashboards incomplete, daily totals fine.',
     []),
    ('06.12.2026', 'ab_test',
     'A/B test #042 (bid router v3) finished data collection. Analysis pending; rollout '
     'decision meeting on 11.12.2026.',
     []),
]

FILLER_FIXES = [
    'fixed rounding of bid price in OpenRTB response',
    'reduced p99 bid latency from 38 ms to 31 ms',
    'fixed timezone bug in day-parting targeting',
    'added publisher blocklist hot reload',
    'upgraded Kafka client library',
    'fixed memory leak in creative cache',
    'added per-country QPS limits',
    'fixed duplicate win notifications on retries',
    'improved logging of no-bid reasons',
    'faster budget pacing recovery after restarts',
]


def parse_date(s: str) -> dt.date:
    """Parse a DD.MM.YYYY string."""
    return dt.datetime.strptime(s, '%d.%m.%Y').date()


def fmt_date(d: dt.date) -> str:
    """Format a date as DD.MM.YYYY."""
    return d.strftime('%d.%m.%Y')


def fmt_money(x: float) -> str:
    """Format money like $245.7K."""
    if abs(x) >= 1_000_000:
        return f'${x / 1_000_000:.2f}M'
    if abs(x) >= 1000:
        return f'${x / 1000:.1f}K'
    return f'${x:.0f}'


def fmt_wow(cur: float, prev: float) -> str:
    """Format a week-over-week change with an arrow."""
    if not prev:
        return 'n/a'
    change = (cur / prev - 1) * 100
    arrow = '▲' if change >= 0 else '▼'
    return f'{arrow} {abs(change):.1f}%'


def ar1(n: int, phi: float, sigma: float, rng: np.random.Generator) -> np.ndarray:
    """AR(1) noise series in log space."""
    eps = rng.normal(0, sigma, n)
    x = np.zeros(n)
    for t in range(1, n):
        x[t] = phi * x[t - 1] + eps[t]
    return x


# --------------------------------------------------------------------------------------
# Events
# --------------------------------------------------------------------------------------
def build_events() -> list[dict]:
    events = []
    for date_str, ev_type, text, effects in KEY_EVENTS:
        events.append({
            'date': parse_date(date_str),
            'type': ev_type,
            'text': text,
            'effects': effects,
        })

    n_days = (END_DATE - START_DATE).days
    taken = {e['date'] for e in events}
    version = [1, 4, 0]
    filler = []
    for _ in range(40):
        while True:
            d = START_DATE + dt.timedelta(days=int(RNG_EVENTS.integers(0, n_days)))
            if d not in taken:
                break
        taken.add(d)
        filler.append(d)

    for d in sorted(filler):
        kind = RNG_EVENTS.choice(['minor_release', 'data', 'fraud', 'budget', 'ssp_ops'])
        effects = []
        if kind == 'minor_release':
            version[2] += 1
            fix = FILLER_FIXES[int(RNG_EVENTS.integers(0, len(FILLER_FIXES)))]
            text = f'Bidder release v{version[0]}.{version[1]}.{version[2]}: {fix}.'
            ev_type = 'release'
        elif kind == 'data':
            hours = int(RNG_EVENTS.integers(2, 8))
            text = (
                f'Data delay: Athena partition for {fmt_date(d - dt.timedelta(days=1))} '
                f'landed ~{hours}h late; reports refreshed, no traffic impact.'
            )
            ev_type = 'data'
        elif kind == 'fraud':
            ssp = active_ssps(d)[int(RNG_EVENTS.integers(0, len(active_ssps(d))))]
            n_pubs = int(RNG_EVENTS.integers(12, 160))
            pct = int(RNG_EVENTS.integers(2, 9))
            text = (
                f'Fraud filter blocked {n_pubs} publisher IDs on {ssp} (bot score > 0.9); '
                f'{ssp} impressions -{pct}% next day.'
            )
            effects = [{
                'metric': 'win_rate', 'mult': 1 - pct / 100, 'days': 1, 'ssp': ssp,
                'offset': 1,
            }]
            ev_type = 'fraud'
        elif kind == 'budget':
            adv = int(RNG_EVENTS.integers(1, 121))
            old = int(RNG_EVENTS.integers(2, 15)) * 100
            new = old + int(RNG_EVENTS.integers(1, 10)) * 100
            text = f'adv_{adv:04d} raised daily cap from ${old} to ${new}.'
            ev_type = 'advertiser'
        else:
            ssp = active_ssps(d)[int(RNG_EVENTS.integers(0, len(active_ssps(d))))]
            old = int(RNG_EVENTS.integers(20, 80))
            new = old + int(RNG_EVENTS.integers(5, 30))
            text = f'{ssp} raised our QPS limit from {old}k to {new}k.'
            effects = [{'metric': 'volume', 'mult': 1.03, 'ssp': ssp}]
            ev_type = 'ssp'
        events.append({'date': d, 'type': ev_type, 'text': text, 'effects': effects})

    events.sort(key=lambda e: e['date'])
    return events


def active_ssps(d: dt.date) -> list[str]:
    return [
        s['name'] for s in SSPS
        if s.get('start', dt.date.min) <= d < s.get('end', dt.date.max)
    ]


def build_multipliers(events: list[dict], dates: pd.DatetimeIndex) -> dict:
    """Return {scope: {metric: daily multiplier array}}; scope is 'platform' or SSP name."""
    n = len(dates)
    scopes = ['platform'] + SSP_NAMES
    mult = {scope: {m: np.ones(n) for m in METRICS} for scope in scopes}
    day0 = dates[0].date()
    for ev in events:
        for eff in ev['effects']:
            start = (ev['date'] - day0).days + eff.get('offset', 0)
            end = n if eff.get('days') is None else start + eff['days']
            start, end = max(start, 0), min(end, n)
            if start >= end:
                continue
            scope = eff.get('ssp') or 'platform'
            mult[scope][eff['metric']][start:end] *= eff['mult']
    return mult


# --------------------------------------------------------------------------------------
# Platform daily stats by SSP
# --------------------------------------------------------------------------------------
def build_platform_daily(dates: pd.DatetimeIndex, mult: dict) -> pd.DataFrame:
    n = len(dates)
    rng = RNG_PLATFORM
    doy = dates.day_of_year.to_numpy()
    years = np.arange(n) / 365
    dow = np.where(dates.day_of_week.to_numpy() >= 5, 0.93, 1.0)
    season = 1 + 0.06 * np.sin(2 * np.pi * (doy - 229) / 365)
    growth = 1 + 0.12 * years

    pm = mult['platform']
    base = {
        'requests': 4.0e9 * growth * season * dow * np.exp(ar1(n, 0.85, 0.03, rng)),
        'fill': 0.062 * np.exp(ar1(n, 0.9, 0.015, rng)),
        'throttle': 0.092 * np.exp(ar1(n, 0.9, 0.02, rng)),
        'win_rate': 0.11 * np.exp(ar1(n, 0.85, 0.015, rng)),
        'ctr': 0.0275 * np.exp(ar1(n, 0.85, 0.015, rng)),
        'cvr': 0.019 * np.exp(ar1(n, 0.85, 0.02, rng)),
        'cpc': 0.046 * np.exp(ar1(n, 0.9, 0.015, rng)),
        'margin': 0.43 + ar1(n, 0.9, 0.004, rng),
    }
    base['requests'] *= pm['volume']
    for m in ['fill', 'throttle', 'win_rate', 'ctr', 'cvr', 'cpc', 'margin']:
        base[m] = base[m] * pm[m]

    frames = []
    for ssp in SSPS:
        name = ssp['name']
        sm = mult[name]
        active = np.array([
            ssp.get('start', dt.date.min) <= d.date() < ssp.get('end', dt.date.max)
            for d in dates
        ])
        weight = ssp['share'] * np.exp(ar1(n, 0.95, 0.03, rng)) * active * sm['volume']
        requests = base['requests'] * weight
        bids = requests * base['fill'] * sm['fill']
        impressions = bids * base['win_rate'] * ssp['wr'] * sm['win_rate']
        clicks = impressions * base['ctr'] * ssp['ctr'] * sm['ctr']
        conversions = clicks * base['cvr'] * sm['cvr']
        spend = clicks * base['cpc'] * ssp['cpc'] * sm['cpc']
        frames.append(pd.DataFrame({
            'date': dates,
            'ssp': name,
            'requests': requests,
            'throttled': requests * base['throttle'] * sm['throttle'],
            'bids': bids,
            'impressions': impressions,
            'clicks': clicks,
            'conversions': conversions,
            'spend': spend,
            'profit': spend * base['margin'] * sm['margin'],
        }))
    df = pd.concat(frames, ignore_index=True)
    df = df[df['requests'] > 0].reset_index(drop=True)
    return df


# --------------------------------------------------------------------------------------
# Campaign daily stats
# --------------------------------------------------------------------------------------
def build_campaigns(dates: pd.DatetimeIndex, mult: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = RNG_CAMPAIGNS
    n_campaigns = 200
    n_days = len(dates)
    countries = list(COUNTRY_TIERS)
    country_w = 1 / np.arange(1, len(countries) + 1) ** 0.7
    country_w = rng.permutation(country_w / country_w.sum())

    advertisers = [f'adv_{i:04d}' for i in range(1, 121)]
    adv_vertical = {a: VERTICALS[int(rng.integers(0, len(VERTICALS)))] for a in advertisers}

    rows = []
    for i in range(n_campaigns):
        cid = f'cmp_{1000 + i}'
        adv = advertisers[int(rng.integers(0, len(advertisers)))]
        country = countries[int(rng.choice(len(countries), p=country_w))]
        start = int(rng.integers(-120, n_days - 14))
        duration = int(rng.lognormal(np.log(150), 0.8))
        end = start + max(duration, 14)
        budget = float(rng.lognormal(np.log(140), 0.7))
        n_ssp = int(rng.integers(2, 5))
        ssps = list(rng.choice(SSP_NAMES, size=n_ssp, replace=False))
        shares = rng.dirichlet(np.ones(n_ssp) * 2)
        ssp_shares = dict(zip(ssps, shares))
        if cid == 'cmp_1042':
            adv, country, budget = 'adv_0042', 'BR', 260.0
            start = (dt.date(2026, 5, 18) - START_DATE).days
            end = n_days + 365
            ssp_shares = {'NovaPush': 0.40, 'Lumora Pop': 0.35, 'Orbitra': 0.25}
        rows.append({
            'campaign_id': cid,
            'advertiser_id': adv,
            'vertical': adv_vertical[adv],
            'country': country,
            'start_idx': start,
            'end_idx': end,
            'daily_budget': budget,
            'ssp_shares': ssp_shares,
            'ctr_factor': float(rng.lognormal(0, 0.25)),
            'cvr_factor': float(rng.lognormal(0, 0.35)),
            'cpc_factor': float(rng.lognormal(0, 0.2)),
        })

    ssp_info = {s['name']: s for s in SSPS}
    dows = np.where(dates.day_of_week.to_numpy() >= 5, 0.92, 1.0)
    pm = mult['platform']
    vol_norm = pm['volume']
    frames = []
    for c in rows:
        idx = np.arange(max(c['start_idx'], 0), min(c['end_idx'], n_days))
        if len(idx) == 0:
            continue
        tier = COUNTRY_TIERS[c['country']]
        spend_day = (
            c['daily_budget']
            * dows[idx]
            * vol_norm[idx]
            * np.exp(rng.normal(0, 0.12, len(idx)))
        )
        weights = {}
        for ssp, share in c['ssp_shares'].items():
            info = ssp_info[ssp]
            active = np.array([
                info.get('start', dt.date.min) <= dates[j].date() < info.get('end', dt.date.max)
                for j in idx
            ])
            weights[ssp] = share * active * mult[ssp]['volume'][idx]
        total_w = sum(weights.values())
        total_w = np.where(total_w > 0, total_w, np.nan)
        for ssp, w in weights.items():
            info = ssp_info[ssp]
            share = np.nan_to_num(w / total_w)
            spend_s = spend_day * share
            cpc = (
                TIER_CPC[tier] * c['cpc_factor'] * info['cpc']
                * pm['cpc'][idx] * mult[ssp]['cpc'][idx]
            )
            ctr = np.clip(
                0.0275 * TIER_CTR[tier] * c['ctr_factor'] * info['ctr']
                * pm['ctr'][idx] * mult[ssp]['ctr'][idx],
                0.001,
                0.2,
            )
            cvr = np.clip(
                TIER_CVR[tier] * c['cvr_factor'] * pm['cvr'][idx] * mult[ssp]['cvr'][idx],
                0.0005,
                0.3,
            )
            impressions = rng.poisson(spend_s / cpc / ctr)
            clicks = rng.binomial(impressions, ctr)
            conversions = rng.binomial(clicks, cvr)
            spend = clicks * cpc * np.exp(rng.normal(0, 0.03, len(idx)))
            frames.append(pd.DataFrame({
                'date': dates[idx].strftime('%Y-%m-%d'),
                'campaign_id': c['campaign_id'],
                'advertiser_id': c['advertiser_id'],
                'vertical': c['vertical'],
                'country': c['country'],
                'ssp': ssp,
                'spend': np.round(spend, 2),
                'impressions': impressions,
                'clicks': clicks,
                'conversions': conversions,
            }))
    df = pd.concat(frames, ignore_index=True)
    df = df[df['impressions'] > 0]
    df = df.sort_values(['date', 'campaign_id', 'ssp']).reset_index(drop=True)
    meta = pd.DataFrame([
        {
            'campaign_id': c['campaign_id'],
            'advertiser_id': c['advertiser_id'],
            'country': c['country'],
            'start_date': (START_DATE + dt.timedelta(days=max(c['start_idx'], 0))).isoformat(),
            'end_date': (
                None if c['end_idx'] >= n_days
                else (START_DATE + dt.timedelta(days=c['end_idx'] - 1)).isoformat()
            ),
        }
        for c in rows
    ])
    return df, meta


# --------------------------------------------------------------------------------------
# A/B test CSVs
# --------------------------------------------------------------------------------------
def b_multipliers(test_id: int, day_idx: np.ndarray, tiers: np.ndarray) -> dict:
    """Planted treatment effects for arm B, each of shape (days, combos)."""
    shape = (len(day_idx), len(tiers))
    m = {k: np.ones(shape) for k in ['bids', 'win_rate', 'ctr', 'cvr', 'cpc']}
    if test_id == 40:
        m['cpc'] *= 0.92
        m['win_rate'] *= 0.97
        m['ctr'][day_idx < 3, :] *= 0.95
    elif test_id == 42:
        m['cvr'] *= 1.08
        m['cpc'] *= 1.02
    elif test_id == 43:
        m['cvr'] *= 1.015
    elif test_id == 44:
        tier1 = tiers == 1
        m['cvr'][:, tier1] *= 0.94
        m['cvr'][:, ~tier1] *= 1.10
        m['bids'][:, tier1] *= 0.85
        m['bids'][:, tiers == 3] *= 1.30
    return m


def build_ab_test(test: dict) -> pd.DataFrame:
    # Independent stream per test, so adding a test does not reshuffle the others.
    rng = np.random.default_rng([SEED, test['id']])
    days = test['days']
    k = test['rows'] // (2 * days)
    countries = np.array(list(COUNTRY_TIERS))
    country_w = 1 / np.arange(1, len(countries) + 1) ** 0.6
    country_w = rng.permutation(country_w / country_w.sum())

    country = countries[rng.choice(len(countries), size=k, p=country_w)]
    tiers = np.array([COUNTRY_TIERS[c] for c in country])
    targeting_id = rng.integers(50_000, 53_000, size=k)
    pub_pool = np.arange(10_000, 12_000)
    pub_q = rng.lognormal(-0.06, 0.35, size=len(pub_pool))
    pub_idx = rng.integers(0, len(pub_pool), size=k)
    publisher_id = pub_pool[pub_idx]

    traffic_scale = test['traffic_share']
    lam = rng.lognormal(np.log(800), 1.0, size=k) * traffic_scale
    win_rate = rng.beta(11, 89, size=k)
    ctr = np.clip(
        0.029
        * pub_q[pub_idx]
        * np.array([TIER_CTR[t] for t in tiers])
        * rng.lognormal(-0.02, 0.2, size=k),
        0.002,
        0.2,
    )
    cvr = np.clip(
        np.array([TIER_CVR[t] for t in tiers]) * rng.lognormal(-0.08, 0.4, size=k),
        0.001,
        0.3,
    )
    cpc = np.array([TIER_CPC[t] for t in tiers]) * rng.lognormal(-0.03, 0.25, size=k)

    day_idx = np.arange(days)
    dates = pd.date_range(test['start'], periods=days)
    dow = np.where(dates.day_of_week.to_numpy() >= 5, 0.92, 1.0)
    day_noise = np.exp(rng.normal(0, 0.05, days))
    day_factor = (dow * day_noise)[:, None]

    frames = []
    for arm in ['control', 'treatment']:
        if arm == 'treatment':
            m = b_multipliers(test['id'], day_idx, tiers)
        else:
            m = b_multipliers(0, day_idx, tiers)
        bids = rng.poisson(lam[None, :] * day_factor * m['bids'])
        impressions = rng.binomial(bids, np.clip(win_rate[None, :] * m['win_rate'], 0, 1))
        clicks = rng.binomial(impressions, np.clip(ctr[None, :] * m['ctr'], 0, 1))
        conversions = rng.binomial(clicks, np.clip(cvr[None, :] * m['cvr'], 0, 1))
        spend = clicks * cpc[None, :] * m['cpc'] * rng.lognormal(0, 0.05, size=bids.shape)
        frames.append(pd.DataFrame({
            'date': np.repeat(dates.strftime('%Y-%m-%d'), k),
            'targeting_id': np.tile(targeting_id, days),
            'country': np.tile(country, days),
            'publisher_id': np.tile(publisher_id, days),
            'spend': np.round(spend.ravel(), 4),
            'bids': bids.ravel(),
            'impressions': impressions.ravel(),
            'clicks': clicks.ravel(),
            'conversions': conversions.ravel(),
            'variant': arm,
        }))
    df = pd.concat(frames, ignore_index=True)
    df = df[df['bids'] > 0]
    return df.sort_values(['date', 'variant', 'targeting_id', 'publisher_id']).reset_index(
        drop=True,
    )


def prop_test(x_a: int, n_a: int, x_b: int, n_b: int) -> float:
    """Two-sided two-proportion z-test p-value."""
    p = (x_a + x_b) / (n_a + n_b)
    se = math.sqrt(p * (1 - p) * (1 / n_a + 1 / n_b))
    z = (x_b / n_b - x_a / n_a) / se
    return math.erfc(abs(z) / math.sqrt(2))


def prob_b_beats_a(x_a: int, n_a: int, x_b: int, n_b: int) -> float:
    """Bayesian P(rate_B > rate_A) with Beta(1, 1) priors."""
    a = RNG_BAYES.beta(1 + x_a, 1 + n_a - x_a, 200_000)
    b = RNG_BAYES.beta(1 + x_b, 1 + n_b - x_b, 200_000)
    return float((b > a).mean())


def summarize_ab(df: pd.DataFrame) -> dict:
    agg = df.groupby('variant')[
        ['spend', 'bids', 'impressions', 'clicks', 'conversions']
    ].sum()
    a, b = agg.loc['control'], agg.loc['treatment']

    def rates(r):
        return {
            'spend': float(r['spend']),
            'conversions': int(r['conversions']),
            'win_rate': float(r['impressions'] / r['bids']),
            'ctr': float(r['clicks'] / r['impressions']),
            'cvr': float(r['conversions'] / r['clicks']),
            'cpa': float(r['spend'] / r['conversions']),
        }

    ra, rb = rates(a), rates(b)
    return {
        'control': ra,
        'treatment': rb,
        'lift_pct': {k: round((rb[k] / ra[k] - 1) * 100, 2) for k in ra},
        'cvr_p_value': prop_test(
            int(a['conversions']), int(a['clicks']), int(b['conversions']), int(b['clicks']),
        ),
        'ctr_p_value': prop_test(
            int(a['clicks']), int(a['impressions']), int(b['clicks']), int(b['impressions']),
        ),
        'cvr_prob_b_beats_a': prob_b_beats_a(
            int(a['conversions']), int(a['clicks']), int(b['conversions']), int(b['clicks']),
        ),
    }


# --------------------------------------------------------------------------------------
# Markdown writers
# --------------------------------------------------------------------------------------
def write_past_reports(events: list[dict]) -> None:
    lines = [
        '# Platform log: releases, incidents and experiments',
        '',
        'Chronological log kept by the ad platform team. One line per event, '
        'format `DD.MM.YYYY — text`.',
        '',
    ]
    month = None
    for ev in events:
        m = ev['date'].strftime('%Y-%m')
        if m != month:
            month = m
            lines += ['', f'## {ev["date"].strftime("%B %Y")}', '']
        lines.append(f'- {fmt_date(ev["date"])} — [{ev["type"]}] {ev["text"]}')
    (KB_DIR / 'past_reports.md').write_text('\n'.join(lines) + '\n')


def write_weekly_reports(
        platform: pd.DataFrame,
        campaigns: pd.DataFrame,
        events: list[dict],
) -> None:
    out_dir = KB_DIR / 'weekly_reports'
    out_dir.mkdir(parents=True, exist_ok=True)
    platform = platform.copy()
    platform['week'] = platform['date'] - pd.to_timedelta(platform['date'].dt.day_of_week, 'D')
    cmp = campaigns.copy()
    cmp['date'] = pd.to_datetime(cmp['date'])
    cmp['week'] = cmp['date'] - pd.to_timedelta(cmp['date'].dt.day_of_week, 'D')

    sums = ['requests', 'throttled', 'bids', 'impressions', 'clicks', 'conversions', 'spend',
            'profit']
    weekly = platform.groupby('week')[sums].sum()
    weekly_ssp = platform.groupby(['week', 'ssp'])[sums].sum()
    weekly_adv = cmp.groupby(['week', 'advertiser_id'])['spend'].sum()
    adv_last = cmp.groupby('advertiser_id')['date'].max()
    weekly_daily_spend = platform.groupby('date')['spend'].sum()

    weeks = list(weekly.index)
    for i, wk in enumerate(weeks):
        if i == 0:
            continue
        cur, prev = weekly.loc[wk], weekly.loc[weeks[i - 1]]
        wk_end = wk + pd.Timedelta(days=6)
        generated = (wk_end + pd.Timedelta(days=REPORT_LAG_DAYS)).date()

        def kpis(r):
            return {
                'Total Spend': (r['spend'], fmt_money(r['spend'])),
                'Total Profit': (r['profit'], fmt_money(r['profit'])),
                'Margin': (r['profit'] / r['spend'], f'{r["profit"] / r["spend"] * 100:.1f}%'),
                'Conversions': (r['conversions'], f'{r["conversions"]:,.0f}'),
                'Win Rate': (r['impressions'] / r['bids'],
                             f'{r["impressions"] / r["bids"] * 100:.2f}%'),
                'CTR': (r['clicks'] / r['impressions'],
                        f'{r["clicks"] / r["impressions"] * 100:.3f}%'),
                'CVR': (r['conversions'] / r['clicks'],
                        f'{r["conversions"] / r["clicks"] * 100:.2f}%'),
                'Throttle Rate': (r['throttled'] / r['requests'],
                                  f'{r["throttled"] / r["requests"] * 100:.1f}%'),
                'Fill Rate': (r['bids'] / r['requests'],
                              f'{r["bids"] / r["requests"] * 100:.2f}%'),
                'eCPM': (r['spend'] / r['impressions'] * 1000,
                         f'${r["spend"] / r["impressions"] * 1000:.3f}'),
                'RPM': (r['spend'] / r['requests'] * 1000,
                        f'${r["spend"] / r["requests"] * 1000:.5f}'),
                'CPA': (r['spend'] / r['conversions'], f'${r["spend"] / r["conversions"]:.2f}'),
            }

        k_cur, k_prev = kpis(cur), kpis(prev)
        daily = weekly_daily_spend.loc[wk:wk_end]
        lines = [
            f'# Weekly Platform Report — {wk.strftime("%b %d, %Y")} → '
            f'{wk_end.strftime("%b %d, %Y")}',
            '',
            f'Week: {fmt_date(wk.date())} – {fmt_date(wk_end.date())}. '
            f'Generated: {generated.isoformat()}.',
            '',
            '## Executive Summary',
            '',
            '| KPI | This week | Prev week | WoW |',
            '|---|---|---|---|',
        ]
        for name, (val, txt) in k_cur.items():
            pval, ptxt = k_prev[name]
            lines.append(f'| {name} | {txt} | {ptxt} | {fmt_wow(val, pval)} |')
        lines += [
            '',
            f'Average daily spend: {fmt_money(daily.mean())} '
            f'(min {fmt_money(daily.min())}, max {fmt_money(daily.max())}).',
            '',
            '## SSP Analysis',
            '',
            '| SSP | Spend | Share | Win Rate | CTR | Spend WoW |',
            '|---|---|---|---|---|---|',
        ]
        ssp_cur = weekly_ssp.loc[wk].sort_values('spend', ascending=False)
        ssp_prev = weekly_ssp.loc[weeks[i - 1]]
        for ssp, r in ssp_cur.iterrows():
            prev_spend = ssp_prev['spend'].get(ssp, 0)
            wow = fmt_wow(r['spend'], prev_spend) if prev_spend else 'new'
            lines.append(
                f'| {ssp} | {fmt_money(r["spend"])} | {r["spend"] / cur["spend"] * 100:.1f}% '
                f'| {r["impressions"] / r["bids"] * 100:.2f}% '
                f'| {r["clicks"] / r["impressions"] * 100:.3f}% | {wow} |'
            )

        lines += [
            '',
            '## Top Advertisers (managed campaigns)',
            '',
            '| # | Advertiser | Spend LW | Spend PW | WoW | Status |',
            '|---|---|---|---|---|---|',
        ]
        if wk in weekly_adv.index.get_level_values(0):
            adv_cur = weekly_adv.loc[wk].sort_values(ascending=False).head(5)
            prev_wk = weeks[i - 1]
            adv_prev = (
                weekly_adv.loc[prev_wk]
                if prev_wk in weekly_adv.index.get_level_values(0) else pd.Series(dtype=float)
            )
            for rank, (adv, spend) in enumerate(adv_cur.items(), start=1):
                p = float(adv_prev.get(adv, 0.0))
                if p == 0:
                    status = 'new'
                elif adv_last[adv] <= wk_end - pd.Timedelta(days=1):
                    status = 'stopped'
                else:
                    status = 'returning'
                wow = fmt_wow(spend, p) if p else 'n/a'
                lines.append(
                    f'| {rank} | {adv} | {fmt_money(spend)} | {fmt_money(p)} | {wow} '
                    f'| {status} |'
                )

        notes = []
        for ev in events:
            if wk.date() <= ev['date'] <= wk_end.date() and ev['type'] != 'advertiser':
                notes.append(f'{fmt_date(ev["date"])}: {ev["text"]}')
        for t in AB_TESTS:
            t_end = t['start'] + dt.timedelta(days=t['days'] - 1)
            if t['start'] <= wk_end.date() and t_end >= wk.date():
                day_n = min((wk_end.date() - t['start']).days + 1, t['days'])
                notes.append(
                    f'A/B #{t["id"]:03d} ({t["name"]}) running: day {day_n} of {t["days"]}.'
                )
        spend_change = cur['spend'] / prev['spend'] - 1
        has_incident = any(
            wk.date() <= ev['date'] <= wk_end.date() and ev['effects'] for ev in events
        )
        if abs(spend_change) > 0.05 and not has_incident:
            notes.append(
                f'Spend {spend_change * 100:+.1f}% WoW with no logged incident; driven by '
                'normal demand variation across SSPs.'
            )
        if not notes:
            notes.append('Quiet week: no incidents, releases or experiment changes.')
        lines += ['', '## Notes', ''] + [f'- {n}' for n in notes]

        fname = f'weekly_report_{wk.date().isoformat()}.md'
        (out_dir / fname).write_text('\n'.join(lines) + '\n')


def write_experiments(results: dict) -> None:
    out_dir = KB_DIR / 'experiments'
    out_dir.mkdir(parents=True, exist_ok=True)

    for t in TEXT_ONLY_TESTS:
        text = [
            f'# A/B test #{t["id"]:03d}: {t["name"]}',
            '',
            f'- Period: {fmt_date(t["start"])} – {fmt_date(t["end"])}',
            '- Split: 50/50 by user hash',
            '- Raw data: archived (not available in this repository)',
            '',
            '## Result',
            '',
            t['result'],
            '',
        ]
        slug = t['name'].lower().replace(' ', '_').replace('-', '_')
        (out_dir / f'ab_test_{t["id"]:03d}_{slug}.md').write_text('\n'.join(text))

    for t in AB_TESTS:
        t_end = t['start'] + dt.timedelta(days=t['days'] - 1)
        text = [
            f'# A/B test #{t["id"]:03d}: {t["name"]}',
            '',
            f'- Period: {fmt_date(t["start"])} – {fmt_date(t_end)} ({t["days"]} days)',
            f'- Traffic: {int(t["traffic_share"] * 100)}% of eligible traffic, split 50/50 '
            'between A (control) and B (treatment)',
            f'- Data: `data/ab_tests/ab_test_{t["id"]:03d}_{t["slug"]}.csv`',
            '- Primary metric: CPA (spend / conversions); secondary: CVR, CTR, win rate',
            '',
            '## Hypothesis',
            '',
            t['hypothesis'],
            '',
            '## Status',
            '',
        ]
        if t['status'] == 'analysis_pending':
            text += [
                f'Data collection finished on {fmt_date(t_end)}. Analysis pending; rollout '
                f'decision meeting on {fmt_date(t["decision_date"])}.',
                '',
                'Early dashboard read (first week, not significance-tested): B looked slightly '
                'better on conversions but noisy.',
            ]
        else:
            r = results[t['id']]
            lift = r['lift_pct']
            ctl, trt = r['control'], r['treatment']
            text += [
                f'{t["status"].replace("_", " ").capitalize()}. '
                f'Decision ({fmt_date(t["decision_date"])}): {t["decision"]}',
                '',
                '## Results (whole period)',
                '',
                '| Metric | Control | Treatment | Lift |',
                '|---|---|---|---|',
                f'| Spend | {fmt_money(ctl["spend"])} | {fmt_money(trt["spend"])} '
                f'| {lift["spend"]:+.1f}% |',
                f'| Conversions | {ctl["conversions"]:,} | {trt["conversions"]:,} '
                f'| {lift["conversions"]:+.1f}% |',
                f'| Win rate | {ctl["win_rate"] * 100:.2f}% | {trt["win_rate"] * 100:.2f}% '
                f'| {lift["win_rate"]:+.1f}% |',
                f'| CTR | {ctl["ctr"] * 100:.3f}% | {trt["ctr"] * 100:.3f}% '
                f'| {lift["ctr"]:+.1f}% |',
                f'| CVR | {ctl["cvr"] * 100:.2f}% | {trt["cvr"] * 100:.2f}% '
                f'| {lift["cvr"]:+.1f}% |',
                f'| CPA | ${ctl["cpa"]:.2f} | ${trt["cpa"]:.2f} | {lift["cpa"]:+.1f}% |',
                '',
                f'CVR two-proportion z-test p-value: {r["cvr_p_value"]:.4f}. '
                f'Bayesian P(CVR_B > CVR_A): {r["cvr_prob_b_beats_a"]:.3f}.',
            ]
            if t['id'] == 40:
                text += [
                    '',
                    'Note: CTR in B was ~5% lower during the first three days while the '
                    'shading model calibrated, then matched A.',
                ]
            if t['id'] == 44:
                text += [
                    '',
                    'Segment breakdown by country tier was not reviewed before the rollout.',
                ]
        (out_dir / f'ab_test_{t["id"]:03d}_{t["slug"]}.md').write_text('\n'.join(text) + '\n')


GLOSSARY = """# Metrics glossary

All metrics are computed from platform logs. Money is in USD.

- **Requests** — incoming bid requests from SSPs.
- **Throttle rate** — throttled requests / incoming requests. Requests dropped before
  bidding to protect bidder capacity.
- **Fill rate** — bids / incoming requests. Share of requests we answered with a bid.
- **Win rate** — impressions / bids. Share of our bids that won the auction.
- **CTR** — clicks / impressions.
- **CVR** — conversions / clicks (postback-confirmed conversions).
- **CPC** — spend / clicks. Advertisers pay per click on pop and push traffic.
- **CPA** — spend / conversions. Primary efficiency metric for advertisers.
- **eCPM** — spend / impressions * 1000.
- **RPM** — spend / incoming requests * 1000.
- **Margin** — profit / spend, where profit = advertiser spend - SSP cost.
- **WoW** — week-over-week change, weeks run Monday to Sunday.

## Country tiers

- Tier 1: US, GB, DE, CA, AU, FR, NL, SE — highest CPC.
- Tier 2: BR, MX, PL, ES, IT, TR, ZA, AR.
- Tier 3: IN, ID, PH, VN, NG, PK, EG, BD, TH — cheapest traffic, highest volume.

## A/B testing conventions

- Traffic is split by user hash; column `variant` is `control` (A) or `treatment` (B).
- Default decision rule: two-sided test at alpha = 0.05 on the primary metric, plus a
  check of results by country tier before rollout.
- Bayesian P(B > A) above 0.95 is treated as strong evidence.
- First 3 days after an auction-type change are usually excluded from CTR comparisons
  (bid shading calibration period).
"""

DATA_README = """# Synthetic data

Everything in this folder is **synthetic**, produced by `scripts/generate_data.py`
(seed 42). Platform, SSP, advertiser, campaign and publisher names are invented.

- `knowledge_base/` — text for RAG: event log (`past_reports.md`), weekly KPI
  reports, A/B test write-ups, metrics glossary.
- `ab_tests/*.csv` — row-level A/B test data for the bid router experiments:
  `date,targeting_id,country,publisher_id,spend,bids,impressions,clicks,conversions,variant`
  where `variant` is `control` or `treatment`.
- `campaign_daily_stats.csv` — campaign x day x SSP stats.
- `campaigns.csv` — campaign metadata (advertiser, country, active dates).
- `ground_truth.json` — the effects that were planted on purpose, for evaluation.
"""


def main() -> None:
    if DATA_DIR.exists():
        shutil.rmtree(DATA_DIR)
    KB_DIR.mkdir(parents=True)
    AB_DIR.mkdir(parents=True)

    dates = pd.date_range(START_DATE, END_DATE)
    events = build_events()
    mult = build_multipliers(events, dates)

    platform = build_platform_daily(dates, mult)
    campaigns, campaign_meta = build_campaigns(dates, mult)
    campaigns.to_csv(DATA_DIR / 'campaign_daily_stats.csv', index=False)
    campaign_meta.to_csv(DATA_DIR / 'campaigns.csv', index=False)

    results = {}
    for t in AB_TESTS:
        df = build_ab_test(t)
        df.to_csv(AB_DIR / f'ab_test_{t["id"]:03d}_{t["slug"]}.csv', index=False)
        results[t['id']] = summarize_ab(df)
        if t['id'] == 44:
            df['tier'] = df['country'].map(COUNTRY_TIERS)
            results[44]['by_tier'] = {
                int(tier): summarize_ab(g) for tier, g in df.groupby('tier')
            }

    write_past_reports(events)
    write_weekly_reports(platform, campaigns, events)
    write_experiments(results)
    (KB_DIR / 'glossary.md').write_text(GLOSSARY)
    (DATA_DIR / 'README.md').write_text(DATA_README)

    c = campaigns[campaigns['campaign_id'] == 'cmp_1042'].copy()
    c['date'] = pd.to_datetime(c['date'])
    last_week = c[c['date'] >= '2026-11-30']
    prior = c[(c['date'] >= '2026-11-02') & (c['date'] < '2026-11-30')]
    ground_truth = {
        'generated_with_seed': SEED,
        'today': '2026-12-10',
        'last_full_week': ['2026-11-30', '2026-12-06'],
        'events': [
            {
                'date': e['date'].isoformat(),
                'type': e['type'],
                'text': e['text'],
                'effects': e['effects'],
            }
            for e in events
        ],
        'ab_tests': {
            f'{t["id"]:03d}': {
                'name': t['name'],
                'start': t['start'].isoformat(),
                'days': t['days'],
                'planted_effect': t['planted'],
                'status': t['status'],
                'observed': results[t['id']],
            }
            for t in AB_TESTS
        },
        'campaign_story': {
            'campaign_id': 'cmp_1042',
            'planted': (
                'CTR drop in week 30.11-06.12.2026 caused by Lumora Pop LP-Extra inventory '
                '(Lumora volume x2.2, CTR x0.6); campaign spend share on Lumora rises.'
            ),
            'ctr_prior_4_weeks': float(prior['clicks'].sum() / prior['impressions'].sum()),
            'ctr_last_week': float(last_week['clicks'].sum() / last_week['impressions'].sum()),
        },
    }
    (DATA_DIR / 'ground_truth.json').write_text(json.dumps(ground_truth, indent=2) + '\n')

    for path in DATA_DIR.rglob('*'):
        if path.suffix in ('.md', '.json'):
            text = path.read_text()
            assert '@' not in text and 'http' not in text, f'unexpected contact/url in {path}'

    for path in sorted(DATA_DIR.rglob('*.csv')):
        size_mb = path.stat().st_size / 1e6
        assert size_mb < 200, f'{path} is too large'
        print(f'{path.relative_to(ROOT)}: {size_mb:.1f} MB')
    n_md = len(list(KB_DIR.rglob('*.md')))
    print(f'knowledge base: {n_md} markdown files')


if __name__ == '__main__':
    main()
