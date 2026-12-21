# Maturity assessment — HydroGate

**Current assessment: maturity level 5** for a reproducible research prototype on public hydrologic observations. This is **not** certification for operational forecast deployment, regulatory use, or hydrologist sign-off in a control room.

## Evidence

| Criterion | Evidence | Assessment |
|---|---|---|
| Working software prototype | CLI, CSV loader, feature pipeline, nine model variants, benchmark, tests | Demonstrated |
| Real public data | Seven USGS daily mean discharge series, 2010–2024, committed CSVs + manifest | Demonstrated |
| Source traceability | USGS OGC API endpoint, site IDs, parameter/statistic codes, checksums in `results.json` | Demonstrated |
| Chronological hold-out | Per-gauge 70/30 split, 7-day horizon | Demonstrated |
| Rolling-origin replay | Origins every 90 days after ≥400 training rows; pooled bootstrap CIs | Demonstrated |
| Named baselines | Persistence, seasonal naive, climatology, global and log-global gradient boosting | Demonstrated |
| Honest limits | Hydrograph gating does not improve median RMSE over log-global; negative result documented | Demonstrated |
| Operational deployment | No forecast desk integration, no hydrologist acceptance thresholds | Out of scope |

## Reproduce

```bash
pip install -e ".[dev]"
pytest -q
python3 scripts/run_all.py
python3 scripts/make_figures.py
```

Outputs: `results.json`, `results/usgs_daily/*.csv`, `results/usgs_daily/rolling_summary.json`.

## Interpretation

The JoH desk rejection (HYDROL90703, insufficient impact) reflected weak aggregate benefit from gating. This repository now quantifies **when** practitioners should skip separate rising/receding models: log1p targets help peak-skewed gauges, but hard/soft hydrograph gates do not improve median rolling-origin RMSE over a single log-global model.

Do not describe this repository as a validated operating forecast service.