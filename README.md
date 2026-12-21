# HydroGate — hydrograph-state streamflow forecasting benchmark

HydroGate tests whether hard or fuzzy **hydrograph-state gating** improves seven-day daily streamflow forecasts relative to persistence, seasonal baselines, and global gradient-boosting models on **public USGS daily mean discharge**. The repository is at **maturity level 5**: one-command reproduction on committed real data, rolling-origin evaluation, bootstrap uncertainty, and an honest **negative result** on gating.

## Maturity level 5 evidence

| Item | Location |
|------|----------|
| Public data + manifest | `data/real/usgs_daily/` |
| Full reproduction | `python3 scripts/run_all.py` |
| Machine-readable results | `results.json` |
| Assessment write-up | `docs/MATURITY.md` |
| Validation notes | `docs/REAL_DATA_VALIDATION.md` |

**Limits:** not an operational forecast deployment; no hydrologist-in-the-loop acceptance study.

## Data (retrieved 17 December 2026)

- USGS daily mean streamflow (parameter `00060`, statistic `00003`), 2010-01-01–2024-12-31.
- Seven stations, 5,479 days each (**38,353 station-days**). One candidate site returned no records and is listed in `manifest.json` as failed.
- Source: [USGS Water Data OGC API](https://api.waterdata.usgs.gov/ogcapi/v1/collections/daily/items).

## Methods

- Features: lags 0–6, seasonal sine/cosine, hydrograph state from past relative changes only.
- Models: persistence, seasonal naive, climatology, raw global / hard / soft gate, log1p global / hard / soft gate.
- **Static hold-out:** first 70% train, last 30% test per gauge.
- **Rolling-origin:** refit every 90 days after ≥400 training rows; bootstrap 95% intervals on median RMSE differences.

## Headline findings (from `results.json` after `run_all`)

- **Log1p global** lowers median hold-out RMSE versus raw global at most gauges (~5% median reduction).
- **Hydrograph gating** does **not** improve **median** RMSE over log-global on rolling-origin origins; treat gating as optional only after gauge-specific verification.
- Several gauge–model pairs still show negative NSE; seasonal baselines remain competitive on some rivers.

## Reproduce

```bash
pip install -e ".[dev]"
pytest -q
python3 scripts/run_all.py
python3 scripts/make_figures.py
```

Synthetic smoke test (not used in the manuscript):

```bash
hydrogate run --stations 5 --years 4 --out results/synthetic
```

## CI

Unit tests and a real-USGS benchmark job run on pushes to `main`. Committed data snapshots are the manuscript source of truth.