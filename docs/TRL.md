# TRL assessment – HydroGate

Level reached: **TRL 4 – component/subsystem validated in the laboratory.**

| Evidence | Status |
|----------|--------|
| Working prototype: data loader/generator, features, four forecasters, benchmark, negative-result report, CLI | done |
| Automated tests: generator and loader, state uses only past data, memberships, target is the future flow, metrics, models beat persistence, negative-result flag, CLI | `pytest` – 9 tests, run in CI |
| Reproducible end-to-end run | `hydrogate run` |

Gaps before TRL 5: real gauge data (USGS), several seeds / catchments, comparison with LSTM or other state-of-the-art models, statistical tests across stations.
