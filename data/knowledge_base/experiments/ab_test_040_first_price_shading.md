# A/B test #040: First-price bid shading

- Period: 02.03.2026 – 22.03.2026 (21 days)
- Traffic: 100% of eligible traffic, split 50/50 between A (control) and B (treatment)
- Data: `data/ab_tests/ab_test_040_first_price_shading.csv`
- Primary metric: CPA (spend / conversions); secondary: CVR, CTR, win rate

## Hypothesis

Shading bids in first-price auctions lowers CPC without hurting CTR or conversions.

## Status

Completed. Decision (23.03.2026): Rolled out to 50% of traffic with shading factor capped at 0.9. The ~11% spend drop (lower CPC and win rate) was judged too large for margin at full rollout; revisit in Q3.

## Results (whole period)

| Metric | Control | Treatment | Lift |
|---|---|---|---|
| Spend | $24.5K | $21.8K | -11.1% |
| Conversions | 10,297 | 9,735 | -5.5% |
| Win rate | 11.08% | 10.75% | -3.0% |
| CTR | 2.848% | 2.828% | -0.7% |
| CVR | 2.05% | 2.01% | -1.9% |
| CPA | $2.38 | $2.24 | -6.0% |

CVR two-proportion z-test p-value: 0.1732. Bayesian P(CVR_B > CVR_A): 0.086.

Note: CTR in B was ~5% lower during the first three days while the shading model calibrated, then matched A.
