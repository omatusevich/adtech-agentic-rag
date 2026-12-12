# Platform log: releases, incidents and experiments

Chronological log kept by the ad platform team. One line per event, format `DD.MM.YYYY — text`.


## January 2025

- 13.01.2025 — [release] Released bid router v1.4 with per-publisher bid caps. Fill rate +2%.
- 27.01.2025 — [incident] Incident: Redis broker lag (~40 min) delayed budget pacing updates; 3 advertisers overspent daily caps by 5-12%. Overspend credited back.

## February 2025

- 05.02.2025 — [release] Bidder release v1.4.1: improved logging of no-bid reasons.
- 10.02.2025 — [release] Released fraud filter v2 (bot score threshold 0.85). Win rate -4% as suspicious impressions are no longer bought; CTR +3%, CVR +2%.
- 24.02.2025 — [ssp] Orbitra raised our QPS limit from 70k to 83k.
- 25.02.2025 — [ssp] Kestrelio raised our QPS limit from 20k to 28k.

## March 2025

- 03.03.2025 — [ab_test] A/B test #031 (publisher bid caps tuning) started, 50/50 split.
- 21.03.2025 — [ssp] NovaPush raised our QPS limit from 38k to 44k.
- 24.03.2025 — [incident] Incident: Java bidder GC pauses caused timeouts on NovaPush 09:00-11:30 UTC. NovaPush win rate -20% for the day. Heap settings fixed.
- 24.03.2025 — [ab_test] A/B test #031 finished: CPA -2.9%, not significant. Not rolled out.

## April 2025

- 01.04.2025 — [advertiser] adv_0027 raised daily cap from $1400 to $2200.
- 14.04.2025 — [ssp] Onboarded new SSP Lumora Pop (pop-under inventory, mostly tier-2/3 geos). Cheap traffic: CPC about 30% below platform average, CTR about 15% lower.
- 25.04.2025 — [advertiser] adv_0007 raised daily cap from $800 to $1100.

## May 2025

- 05.05.2025 — [release] Released throttler v2 (QPS-based instead of random sampling). Throttle rate down from ~9% to ~7%, fill rate +3%.
- 12.05.2025 — [data] Data delay: Athena partition for 11.05.2025 landed ~4h late; reports refreshed, no traffic impact.
- 14.05.2025 — [ssp] Bluefin XCH raised our QPS limit from 34k to 57k.
- 16.05.2025 — [ssp] Lumora Pop raised our QPS limit from 38k to 48k.
- 19.05.2025 — [data] Data delay: Athena partitions for 17-18.05 landed ~6h late. Reports were delayed; no traffic impact.

## June 2025

- 09.06.2025 — [ab_test] A/B test #032 (CTR prediction model v2) started.

## July 2025

- 07.07.2025 — [seasonality] Summer slowdown: tier-1 advertisers cut budgets, platform spend about -6% through July-August.
- 21.07.2025 — [incident] Incident: bad floor config pushed to Orbitra (floors x10 due to a typo) for ~3h. Orbitra spend -35% for the day. Rolled back 13:20 UTC; config validation added.
- 27.07.2025 — [fraud] Fraud filter blocked 139 publisher IDs on Kestrelio (bot score > 0.9); Kestrelio impressions -3% next day.

## August 2025

- 04.08.2025 — [release] Released CTR prediction model v2 in the bid router (after A/B #032). CTR +4%.
- 13.08.2025 — [fraud] Fraud filter blocked 88 publisher IDs on Orbitra (bot score > 0.9); Orbitra impressions -7% next day.
- 17.08.2025 — [advertiser] adv_0112 raised daily cap from $200 to $500.
- 18.08.2025 — [ab_test] A/B test #034 (creative rotation by fatigue score) started.
- 27.08.2025 — [data] Data delay: Athena partition for 26.08.2025 landed ~3h late; reports refreshed, no traffic impact.
- 31.08.2025 — [fraud] Fraud filter blocked 60 publisher IDs on Bluefin XCH (bot score > 0.9); Bluefin XCH impressions -6% next day.

## September 2025

- 08.09.2025 — [ab_test] A/B test #034 rejected: CTR -2.4% in B; feature leakage found in fatigue score.
- 12.09.2025 — [ssp] Tidewave Ads raised our QPS limit from 40k to 66k.
- 15.09.2025 — [auction] Switched Bluefin XCH from second-price to first-price auction. CTR dropped ~5% during the first three days while bid shading calibrated, recovered by day 5. CPC on Bluefin -8% at the same volume.
- 22.09.2025 — [ab_test] A/B test #038 (pacing v3) started.
- 29.09.2025 — [incident] Incident: Java bidder platform down ~2h (13:40-15:45 UTC) after a failed deploy. About $2.9K spend lost. Deploy pipeline now requires canary stage.

## October 2025

- 13.10.2025 — [ssp] Kestrelio throttled our QPS by 50% because of capacity issues on their side; Kestrelio volume -30% for two weeks.
- 20.10.2025 — [ab_test] A/B test #038 finished: CPA neutral, overspend incidents 11 -> 2.
- 24.10.2025 — [fraud] Fraud filter blocked 76 publisher IDs on Kestrelio (bot score > 0.9); Kestrelio impressions -7% next day.
- 27.10.2025 — [ab_test] A/B test #036 (bid router v2) started, 50/50 split.

## November 2025

- 03.11.2025 — [release] Released pacing v3 (smoother intraday budget delivery) after A/B #038.
- 24.11.2025 — [ab_test] A/B test #036 finished: conversions +9.6%, CPA -7.8%. Rollout approved.
- 28.11.2025 — [seasonality] Black Friday: spend +22% on the day, about +10% over the weekend.
- 29.11.2025 — [seasonality] Black Friday weekend traffic.

## December 2025

- 01.12.2025 — [ab_test] A/B test #039 (first-price on Orbitra) started.
- 02.12.2025 — [release] Released bid router v2 to 100% of traffic. Number of conversions increased ~10% WoW, spend flat.
- 20.12.2025 — [advertiser] adv_0073 raised daily cap from $400 to $1000.
- 22.12.2025 — [seasonality] Holiday period: tier-1 CPC +12% from competition, volume -10% after 24.12.
- 31.12.2025 — [ssp] Orbitra raised our QPS limit from 42k to 65k.

## January 2026

- 05.01.2026 — [seasonality] January reset: many advertisers relaunch budgets late; spend about -15% for two weeks.
- 12.01.2026 — [data] Data delay: Athena partition for 11.01.2026 landed ~3h late; reports refreshed, no traffic impact.
- 19.01.2026 — [auction] Switched Orbitra and NovaPush to first-price auction (after A/B #039). CTR -4% for 3 days on both, CPC -3% afterwards.
- 29.01.2026 — [ssp] NovaPush raised our QPS limit from 60k to 69k.

## February 2026

- 09.02.2026 — [ssp] Onboarded new SSP Velnix (native + in-page push, tier-1 heavy). High CTR, CPC about 25% above average.
- 20.02.2026 — [fraud] Fraud filter blocked 109 publisher IDs on Bluefin XCH (bot score > 0.9); Bluefin XCH impressions -3% next day.

## March 2026

- 02.03.2026 — [ab_test] A/B test #040 (first-price bid shading) started, 50/50 split.
- 23.03.2026 — [ab_test] A/B test #040 decided: rolled out to 50% with shading factor capped at 0.9.

## April 2026

- 12.04.2026 — [incident] Incident: Java bidder platform was not working for 2 hours (02:10-04:15 UTC, Sunday) - Kafka consumer group stuck after rebalance. About $1.8K spend lost.
- 19.04.2026 — [advertiser] adv_0098 raised daily cap from $800 to $1200.

## May 2026

- 01.05.2026 — [release] Bidder release v1.4.2: fixed rounding of bid price in OpenRTB response.
- 04.05.2026 — [ab_test] A/B test #041 (dynamic floor optimizer) started.
- 06.05.2026 — [fraud] Fraud filter blocked 94 publisher IDs on Bluefin XCH (bot score > 0.9); Bluefin XCH impressions -3% next day.
- 12.05.2026 — [fraud] Fraud filter blocked 86 publisher IDs on Tidewave Ads (bot score > 0.9); Tidewave Ads impressions -3% next day.
- 17.05.2026 — [release] Bidder release v1.4.3: added publisher blocklist hot reload.
- 18.05.2026 — [incident] Incident: Redis memory eviction reset frequency caps; users saw the same ads repeatedly and CTR fell ~7% for the day. maxmemory policy fixed.
- 22.05.2026 — [ssp] Tidewave Ads raised our QPS limit from 79k to 103k.
- 25.05.2026 — [ab_test] A/B test #041 finished: no significant difference.
- 31.05.2026 — [ssp] Orbitra raised our QPS limit from 79k to 88k.

## June 2026

- 15.06.2026 — [release] Released fraud filter v3 (device fingerprint + IP reputation). Incoming requests -5%, CTR +2%, CVR +3%.
- 29.06.2026 — [release] Bidder release v1.4.4: fixed timezone bug in day-parting targeting.
- 30.06.2026 — [ssp] Kestrelio integration paused after failed renegotiation of commercial terms.

## July 2026

- 06.07.2026 — [ab_test] A/B test #043 (pacing smoothing) started on 20% of traffic.
- 20.07.2026 — [ab_test] A/B test #043 stopped early after 14 days; inconclusive.

## August 2026

- 01.08.2026 — [fraud] Fraud filter blocked 103 publisher IDs on Tidewave Ads (bot score > 0.9); Tidewave Ads impressions -6% next day.
- 03.08.2026 — [data] Data delay: S3 outage in eu-central-1, ETL delayed ~5h. Bidding unaffected.
- 16.08.2026 — [ssp] NovaPush raised our QPS limit from 40k to 54k.
- 20.08.2026 — [release] Bidder release v1.4.5: reduced p99 bid latency from 38 ms to 31 ms.

## September 2026

- 01.09.2026 — [advertiser] adv_0072 raised daily cap from $800 to $1200.
- 07.09.2026 — [ab_test] A/B test #044 (CPA-target bidder) started, 50/50 split.
- 23.09.2026 — [advertiser] adv_0063 raised daily cap from $300 to $400.
- 25.09.2026 — [release] Bidder release v1.4.6: fixed duplicate win notifications on retries.
- 28.09.2026 — [ab_test] A/B test #044 rolled out to 100%: overall conversions up, CPA down.

## October 2026

- 09.10.2026 — [advertiser] adv_0032 raised daily cap from $700 to $1000.
- 11.10.2026 — [release] Bidder release v1.4.7: improved logging of no-bid reasons.
- 12.10.2026 — [release] Released bid router v2.3: publisher quality scores refreshed hourly instead of daily. CVR +2%.
- 19.10.2026 — [advertiser] Two tier-1 advertisers (adv_0017, adv_0058) reported CPA up ~8% since late September. Investigation open; CPA bidder rollout (A/B #044) is a suspect.
- 23.10.2026 — [release] Bidder release v1.4.8: fixed timezone bug in day-parting targeting.
- 26.10.2026 — [incident] Incident: wrong BRL currency rate loaded for ~6h; BR CPC overstated ~20%. Corrected and credited to advertisers.

## November 2026

- 09.11.2026 — [ab_test] A/B test #042 (bid router v3) started, 50/50 split, planned 28 days.
- 17.11.2026 — [fraud] Fraud filter blocked 31 publisher IDs on Velnix (bot score > 0.9); Velnix impressions -3% next day.
- 23.11.2026 — [ssp] Velnix raised our QPS limit from 61k to 85k.
- 27.11.2026 — [seasonality] Black Friday: spend +25% on the day.
- 28.11.2026 — [seasonality] Black Friday weekend traffic.
- 30.11.2026 — [ssp] Lumora Pop enabled a new pop-under inventory pack ("LP-Extra"). Lumora bid volume roughly doubled, but CTR on the new inventory is ~40% below Lumora average. Campaigns with a high Lumora share (e.g. cmp_1042) show a CTR drop. Under review with Lumora account manager.

## December 2026

- 04.12.2026 — [data] Data delay: Druid ingestion lag ~2h; hourly dashboards incomplete, daily totals fine.
- 06.12.2026 — [ab_test] A/B test #042 (bid router v3) finished data collection. Analysis pending; rollout decision meeting on 11.12.2026.
