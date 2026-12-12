# Metrics glossary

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
