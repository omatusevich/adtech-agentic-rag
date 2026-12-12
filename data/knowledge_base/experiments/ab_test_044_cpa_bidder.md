# A/B test #044: CPA-target bidder

- Period: 07.09.2026 – 27.09.2026 (21 days)
- Traffic: 100% of eligible traffic, split 50/50 between A (control) and B (treatment)
- Data: `data/ab_tests/ab_test_044_cpa_bidder.csv`
- Primary metric: CPA (spend / conversions); secondary: CVR, CTR, win rate

## Hypothesis

Bidding toward advertiser CPA targets increases total conversions.

## Status

Completed. Decision (28.09.2026): Rolled out to 100% of traffic based on overall CPA improvement.

## Results (whole period)

| Metric | Control | Treatment | Lift |
|---|---|---|---|
| Spend | $27.5K | $25.4K | -7.8% |
| Conversions | 10,789 | 11,140 | +3.2% |
| Win rate | 10.96% | 10.96% | -0.0% |
| CTR | 2.969% | 2.934% | -1.2% |
| CVR | 2.02% | 2.06% | +1.8% |
| CPA | $2.55 | $2.28 | -10.7% |

CVR two-proportion z-test p-value: 0.1874. Bayesian P(CVR_B > CVR_A): 0.906.

Segment breakdown by country tier was not reviewed before the rollout.
