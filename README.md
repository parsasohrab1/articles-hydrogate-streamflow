# HydroGate – does hydrograph-state gating improve seven-day streamflow forecasts?

Reproducible benchmark: a global model, a **hard-gated** model (one model per hydrograph state: rising / receding / stable), a **soft (fuzzy) gate**
and persistence, scored by RMSE and Nash–Sutcliffe efficiency, with an explicit **negative-result report** when gating does not help.

**Maturity: TRL 4** (laboratory validation on synthetic stations; the requirements document, [docs/SRS.md](docs/SRS.md), asks for a benchmark and an honest negative result, not a patent claim). See [docs/TRL.md](docs/TRL.md).
Moving to TRL 5 needs real daily series (`hydrogate run --csv station1.csv ...`, columns `date,streamflow`, e.g. five USGS gauges).

## Pipeline
| SRS | What it does | Where |
|-----|--------------|-------|
| FR-01 | Load `date,streamflow` CSV, or generate stations | `data.py` |
| FR-02 | Lag features (day t … t−6) and seasonal sin/cos | `features.build` |
| FR-03 | Hydrograph state from the change of the last 3 days (past data only) | `features.hydrograph_state` |
| FR-04 | Global gradient-boosting model, 7-day horizon | `models.Global` |
| FR-05 | Hard gate: model per state selected by today's state; soft gate with fuzzy memberships | `models.HardGate`, `SoftGate` |
| FR-06 | RMSE and NSE for persistence, global, hard and soft gate; chronological 70/30 split | `benchmark.py` |
| FR-07 | Negative-result report | `benchmark.report` |

```bash
pip install -e ".[dev]"
pytest -q
hydrogate run --stations 5 --years 4 --out results
```

## Lab result (5 synthetic stations, 4 years, seed 0; not a hydrological claim)
Median RMSE: global 11.07, soft gate 11.20, hard gate 11.59, persistence 12.57 (median NSE 0.17 / 0.15 / 0.09 / 0.04).
The hard gate beats the global model at 2 of 5 stations and the soft gate at 2 of 5, so the report prints **NEGATIVE RESULT**: gating is not worth its complexity on this generator.
