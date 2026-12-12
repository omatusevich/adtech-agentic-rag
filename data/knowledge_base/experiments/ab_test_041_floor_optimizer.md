# A/B test #041: Dynamic floor optimizer

- Period: 04.05.2026 – 24.05.2026 (21 days)
- Traffic: 100% of eligible traffic, split 50/50 between A (control) and B (treatment)
- Data: `data/ab_tests/ab_test_041_floor_optimizer.csv`
- Primary metric: CPA (spend / conversions); secondary: CVR, CTR, win rate

## Hypothesis

Learning per-publisher floors raises margin without losing volume.

## Status

Completed. Decision (25.05.2026): No significant difference on any metric. Not rolled out.

## Results (whole period)

| Metric | Control | Treatment | Lift |
|---|---|---|---|
| Spend | $21.4K | $21.3K | -0.2% |
| Conversions | 8,925 | 8,847 | -0.9% |
| Win rate | 10.95% | 10.95% | -0.0% |
| CTR | 3.025% | 3.018% | -0.2% |
| CVR | 2.09% | 2.08% | -0.6% |
| CPA | $2.39 | $2.41 | +0.7% |

CVR two-proportion z-test p-value: 0.6826. Bayesian P(CVR_B > CVR_A): 0.342.
