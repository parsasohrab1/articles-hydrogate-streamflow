# HydroGate — measured results and patentability (preliminary, NOT legal advice)
Train 2000-2014, test 2015-2024, 7-day-ahead log-flow, HistGradientBoosting; NSE on log flow (`results/usgs_7day.json`).
| Gauge | persistence | global model | state-gated | low-flow RMSE global / gated |
|---|---|---|---|---|
| Potomac | 0.507 | 0.573 | 0.548 | 0.456 / 0.514 |
| Vermilion | 0.425 | 0.537 | 0.515 | 0.759 / 0.754 |
| Yellowstone | 0.923 | 0.945 | 0.942 | 0.106 / 0.110 |
| Colorado (Lees Ferry) | 0.536 | 0.619 | 0.556 | 0.193 / 0.208 |
| Green | 0.661 | 0.720 | 0.689 | 0.147 / 0.180 |
**Result: state gating did NOT help — the global model was better than the gated one on all 5 gauges, and both beat persistence.** The honest paper is a negative result
("does hydrograph-state gating help ML flow forecasting?"), or the product must pivot (soft gating/mixture-of-experts, physics-informed recession features, probabilistic forecasts) — **[to be measured]**.
Single split, 5 US rivers, one learner; no hyper-parameter tuning; not a regional study; nothing about Iranian catchments (data from Iran's water authorities needed).

## Patentability (preliminary)
Switching models by hydrograph state is long established (e.g. threshold/regime models, recession-curve analysis); with a negative result there is nothing to claim. Patentability: very low. A patentable
direction would need a real technical effect (e.g. calibrated flood-warning decision rule); not established. A Google Patents search was blocked after the first queries (CAPTCHA) — a full prior-art search remains to be done by a professional.
