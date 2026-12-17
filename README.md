# HydroGate — hydrograph-state streamflow forecasting

HydroGate evaluates whether hard or fuzzy hydrograph-state gating improves 7-day daily streamflow forecasts relative to a global model and persistence. The repository now includes a reproducible **real-data USGS evaluation** and an additional \`log1p\` target transformation.

> **Current readiness: TRL 4.** A multi-gauge public-data benchmark has been run, but no operational deployment or hydrologist-reviewed pilot is documented. The results are mixed: \`log1p\` improves median RMSE relative to the raw-target global model, while gating does not show a consistent aggregate benefit. This does not justify a TRL 5 claim.

## Real USGS dataset (retrieved 17 December 2026)

- USGS daily mean streamflow, parameter code \`00060\`, statistic \`00003\`.
- Requested interval: 2010-01-01 to 2024-12-31.
- Seven stations returned valid observations, each with 5,479 daily records: **38,353 station-days** total.
- One attempted station (\`USGS-06765500\`) returned no daily mean discharge records and is documented as failed rather than silently replaced.
- Units: cubic feet per second (\`ft^3/s\`); all retrieved records were marked Approved in the download manifest.
- Each CSV and \`manifest.json\` are committed in \`data/real/usgs_daily/\`. The manifest preserves station identity, date range, API endpoint, parameter/statistic, units, approval status and retrieval time.

Source endpoint: [USGS Water Data OGC API](https://api.waterdata.usgs.gov/ogcapi/v1/collections/daily/items). See [docs/REAL_DATA_VALIDATION.md](docs/REAL_DATA_VALIDATION.md) for provenance, station list and benchmark interpretation.

## Benchmark protocol

- Features: daily lags 0–6 and seasonal sine/cosine; hydrograph-state signal uses only past observations.
- Forecast horizon: seven days.
- Per-station chronological split: first 70% train, later 30% test.
- Models: persistence, raw-target global, hard gate, soft gate, \`log1p\` global, \`log1p\` hard gate and \`log1p\` soft gate.
- Metrics: RMSE in each station's native discharge unit (\`ft^3/s\`) and Nash–Sutcliffe efficiency (NSE). Summary reports median across stations; per-station results are retained.

### Median results across seven USGS stations

| Model | Median RMSE (ft³/s) | Median NSE |
|---|---:|---:|
| Persistence | 8,966.82 | -0.337 |
| Raw global | 7,302.99 | 0.082 |
| Raw hard gate | 7,493.59 | 0.018 |
| Raw soft gate | 7,326.84 | 0.067 |
| **Log1p global** | **6,940.78** | **0.215** |
| Log1p hard gate | 6,982.63 | 0.184 |
| Log1p soft gate | 6,965.14 | 0.194 |

\`log1p\` global reduced median RMSE by approximately 5.0% relative to the raw global model and beat it at 5/7 stations. However, the log1p hard-gated and soft-gated variants did not improve the median RMSE over log1p global. Log1p soft-gating beat log1p global at 4/7 individual stations, so its benefits are station-specific rather than consistent. The raw hard gate beat the raw global model at 1/7 stations; raw soft gate at 2/7.

These results are a negative/mixed finding, not evidence that gating is superior. NSE is negative at several station/model combinations, and there is no hydrologist-in-the-loop acceptance study. Do not market the model as a validated operating forecast service on the basis of this benchmark.

## Reproduce

~~~bash
pip install -e ".[dev]"
pytest -q

# Synthetic smoke test only
hydrogate run --stations 5 --years 4 --out results/synthetic

# Download and benchmark USGS daily mean data
python scripts/download_usgs_daily.py --start 2010-01-01 --end 2024-12-31 --min-stations 5 --min-days 1800
hydrogate run --csv data/real/usgs_daily/USGS_*.csv --out results/usgs_daily
~~~

CI runs the unit/synthetic tests and a separate real-USGS download and benchmark job on pushes to main. Data and benchmark artifacts are committed back to main. \`USGS_API_KEY\` is optional for the tested requests; the downloader also supports an environment variable for rate-limited use.

## Readiness gaps before TRL 5 reassessment

1. Repeat evaluation across more catchments and multiple pre-registered chronological splits/seeds; report confidence intervals and station-level ranks.
2. Compare against climatology/seasonal-naïve, persistence, strong tree ensembles, and hydrological models; include flood/low-flow performance and seasonal strata.
3. Investigate low or negative NSE at individual stations and station-specific scale/domain shift.
4. Evaluate provisional data handling and reproducibly refresh the data snapshot.
5. Obtain hydrologist review and a relevant-environment workflow/pilot with acceptance thresholds and failure handling.
6. Demonstrate integration into a real operational decision workflow before asserting TRL 5.

Historical synthetic-only results are retained in the CI synthetic smoke test and must not be mixed with these USGS results.
