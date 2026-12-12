# A/B test #043: Pacing smoothing

- Period: 06.07.2026 – 19.07.2026 (14 days)
- Traffic: 20% of eligible traffic, split 50/50 between A (control) and B (treatment)
- Data: `data/ab_tests/ab_test_043_pacing_smoothing.csv`
- Primary metric: CPA (spend / conversions); secondary: CVR, CTR, win rate

## Hypothesis

Smoother intraday pacing increases conversions at equal spend.

## Status

Stopped early. Decision (20.07.2026): Stopped after 14 of 28 planned days (engineering capacity moved to fraud filter v3 follow-ups). Inconclusive: needs a bigger traffic share.

## Results (whole period)

| Metric | Control | Treatment | Lift |
|---|---|---|---|
| Spend | $1.1K | $1.1K | +0.4% |
| Conversions | 469 | 459 | -2.1% |
| Win rate | 10.94% | 10.95% | +0.1% |
| CTR | 2.894% | 2.894% | +0.0% |
| CVR | 1.92% | 1.88% | -2.2% |
| CPA | $2.43 | $2.49 | +2.6% |

CVR two-proportion z-test p-value: 0.7285. Bayesian P(CVR_B > CVR_A): 0.365.
