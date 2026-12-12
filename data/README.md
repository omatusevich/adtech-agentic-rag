# Synthetic data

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
