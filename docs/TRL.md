# Technology Readiness Assessment — HydroGate

**Current assessment: TRL 4.** The forecasting prototype has now been exercised on relevant real public hydrological observations from seven USGS gauges, but that is not sufficient by itself to establish TRL 5. There is no documented operational integration, hydrologist-validated workflow or deployment/pilot in the target environment.

## Evidence

| Criterion | Evidence | Assessment |
|---|---|---|
| Working software prototype | CLI, CSV loader, feature pipeline, seven model variants, benchmark and tests | Demonstrated |
| Real-data ingestion | Seven USGS daily mean discharge series, 2010–2024, 38,353 station-days | Demonstrated |
| Source traceability | USGS API endpoint, site IDs, parameter/statistic codes, units, approval status and retrieval time in manifest | Demonstrated |
| Chronological evaluation | Per-station first-70%/later-30% split, 7-day horizon | Demonstrated |
| Model improvement | Log1p-global median RMSE is about 5% lower than raw global; it wins at 5/7 gauges | Partial / station-dependent |
| Value of hydrograph gating | Raw hard gate wins at 1/7 and raw soft gate at 2/7; log-gated variants do not improve median RMSE over log-global | Not demonstrated |
| Baseline quality | Several station NSE values are negative; more seasonal/hydrological baselines required | Gap |
| Relevant-environment use | No operational forecast desk / reservoir / utility integration or hydrologist pilot documented | Not demonstrated |
| Safety and operating acceptance | No documented alert threshold, escalation, monitoring, fallback or user acceptance process | Not demonstrated |

## USGS dataset

Retrieved 17 December 2026 using the modern USGS Water Data OGC API:
- Parameter \`00060\`: discharge.
- Statistic \`00003\`: daily mean.
- Requested dates: 2010-01-01 to 2024-12-31.
- Seven sites, each with 5,479 days, for 38,353 station-days.
- All retrieved rows in this snapshot were marked Approved.
- The attempted Platte River site \`USGS-06765500\` returned no daily records and is listed in \`failed_stations\`.
- Data, CSV files and retrieval manifest: \`data/real/usgs_daily/\`.

## Latest model results

Median across seven stations:

| Model | Median RMSE (ft³/s) | Median NSE |
|---|---:|---:|
| Persistence | 8,966.82 | -0.337 |
| Raw global | 7,302.99 | 0.082 |
| Raw hard gate | 7,493.59 | 0.018 |
| Raw soft gate | 7,326.84 | 0.067 |
| Log1p global | 6,940.78 | 0.215 |
| Log1p hard gate | 6,982.10 | 0.184 |
| Log1p soft gate | 6,965.14 | 0.194 |

The log1p global model lowers median RMSE by about 5.0% and wins against raw global at five of seven stations. The log1p soft gate wins against log1p global at four of seven stations but has slightly worse median RMSE; log1p hard gate wins at only one of seven. Therefore the target transformation looks promising, but the gating hypothesis is not supported as a general improvement. These are one fixed chronological split per station, not repeated validation or confidence intervals.

## Decision

**Retain TRL 4.** Real-data testing strengthens the evidence beyond the previous synthetic-only assessment, but the aggregate and station-specific forecasting performance, negative NSE values, one-period evaluation, and absence of an operational pilot do not justify TRL 5.

## Required next steps

1. Add repeated rolling-origin and multi-year backtests, with confidence intervals and a pre-registered evaluation plan.
2. Add seasonal-naïve/climatology, LightGBM/XGBoost (if dependencies are approved), and appropriate hydrological reference baselines.
3. Investigate low NSE and poor station transfer; consider per-station normalization and robust error metrics (MAE, MASE, peak-flow bias).
4. Report flood and low-flow strata separately; quantify extreme-event recall and missed high-flow events.
5. Ask a hydrologist to review the output and co-define acceptable errors and escalation criteria.
6. Pilot in advisory/read-only mode in a real reservoir/river operations workflow, with logging, monitoring and fallback.

## Reproduction files

- Downloader: \`scripts/download_usgs_daily.py\`
- Download manifest: \`data/real/usgs_daily/manifest.json\`
- Benchmark: \`src/hydrogate/benchmark.py\`
- Models: \`src/hydrogate/models.py\`
- CI: \`.github/workflows/ci.yml\`
