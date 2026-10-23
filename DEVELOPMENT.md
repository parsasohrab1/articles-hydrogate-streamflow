# HydroGate — development status (branch `develop`)
First development pass from the SRS in README.md (2026-10-23).
| SRS item | Status |
|---|---|
| FR-01 CSV (date, streamflow) | done (`load_csv`, validated); USGS RDB files also supported (`load_usgs`) |
| FR-02 lag + seasonal features | done (lags 0,1,2,3,7,14,30 of log flow, 1- and 3-day changes, rolling means, sin/cos day of year) — differs from the SRS "lag 1..L" by using a sparse lag set |
| FR-03 hydrograph state labels | done with the **3-day change of log flow** (thresholds +0.08 / -0.01), not a 3-day moving-average slope as literally written in the SRS |
| FR-04 global model | done (HistGradientBoosting) |
| FR-05 hard gate | done (one model per state, chosen by the state of the day) |
| FR-06 RMSE/NSE vs persistence | done in log-flow and flow space, CSV output |
| FR-07 negative-result report | done: `report.txt` flags every station where a gate is worse than the global model |
| SRS section 4 idea: fuzzy soft gate | implemented: sigmoid memberships blend the three state models; also a 50/50 soft+global blend |
| Performance: 5 stations < 2 min | met (7.8 s measured) |
Usage: `python -m hydrogate usgs data/usgs --out results/usgs` and `python -m hydrogate csv station.csv --out results/station`. Tests: `python -m pytest tests -q`.
## Measured (5 real USGS gauges, train 2000-2014, test 2015-2024, 7-day horizon; `results/usgs/`)
Mean NSE of log flow over the five stations: persistence 0.610, **global 0.689**, hard gate 0.664, soft gate 0.674, soft+global blend 0.692. Mean NSE in flow space: 0.108, 0.421, 0.400, 0.411, 0.424.
- Hard gate worse than global at 5/5 stations; **fuzzy soft gate also worse than global at 5/5** (gap 0.001-0.020 versus 0.003-0.050 for the hard gate). The 50/50 blend is better than global at 4/5 stations but by only ~0.003 on average — within what a single split cannot distinguish from noise. No significance test, one split, one learner, no tuning of the thresholds or tau.
## Improvement round 2 (2026-10-23): hydrological context features (`run_improved.py`, `results/improved_features.json`)
Added, from the training period only: deviation of today's log flow from the day-of-year climatological median, 14-day mean recession rate, 14-day rise sum, 30-day range. Same split and gates. Mean NSE of log flow over the five stations: global 0.689 -> **0.677**, hard gate 0.664 -> 0.660, soft gate 0.674 -> 0.670, soft+global blend 0.692 -> 0.683. The extra features did **not** help (they hurt the regulated Colorado/Lees Ferry gauge most: 0.631 -> 0.578, where climatology is misleading because of dam operation), and both gates remain worse than the global model at 5/5 stations. The negative result is therefore robust to feature enrichment; the honest paper is the negative-result benchmark. Remaining ideas (not tried): precipitation/snow forcing from NLDAS or CAMELS, regulated-gauge exclusion, LSTM.
## Synthetic data policy
The SRS appendix suggests synthetic hydrographs; they are not used. Only real USGS data (public domain) produce results. Synthetic series appear only inside unit tests with known behaviour.
## Next steps
Rolling-origin evaluation and confidence intervals, tuning of thresholds/tau on validation data, probabilistic forecasts, other learners, more gauges (CAMELS), Iranian catchments (needs data from water authorities).
