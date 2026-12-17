# USGS daily streamflow data and multi-gauge evaluation

**Retrieved:** 17 December 2026  
**Data period requested:** 2010-01-01 through 2024-12-31  
**Source:** USGS Water Data OGC API, daily collection  
**Endpoint:** https://api.waterdata.usgs.gov/ogcapi/v1/collections/daily/items  
**Parameter:** \`00060\` — discharge  
**Statistic:** \`00003\` — daily mean  
**Units:** \`ft^3/s\`  
**Local snapshot:** \`data/real/usgs_daily/\`  
**Manifest:** \`data/real/usgs_daily/manifest.json\`

## Stations retrieved

| USGS site | River / station | Observations |
|---|---|---:|
| 01100000 | Connecticut River at Montague City, MA | 5,479 |
| 01491000 | Delaware River at Trenton, NJ | 5,479 |
| 01646500 | Potomac River at Point of Rocks, MD | 5,479 |
| 02035000 | James River at Cartersville, VA | 5,479 |
| 03353000 | Wabash River at Lafayette, IN | 5,479 |
| 05587450 | Mississippi River at St. Louis, MO | 5,479 |
| 07020500 | Current River at Van Buren, MO | 5,479 |
| **Total** | **7 sites** | **38,353** |

Attempted but unavailable in this query: \`USGS-06765500\` (Platte River at Louisville, Nebraska). The API returned no daily mean discharge observations for the requested interval. It is not replaced with synthetic data.

The manifest records each site's retrieval time, requested range, API endpoint, site name, parameter/statistic, unit, row count, date span, approval counts and series IDs. Every downloaded row in this snapshot was marked Approved; the downloader nevertheless retains approval status in the CSV for later refreshes and quality checks.

## Benchmark protocol

Each site is split chronologically: first 70% for training, later 30% for testing. Features use lagged streamflow values and seasonal sine/cosine. Forecast horizon is seven days. No random mixing of future observations into training occurs.

### Median performance across sites

| Model | Median RMSE (ft³/s) | Median NSE |
|---|---:|---:|
| Persistence | 8,966.82 | -0.337 |
| Raw global | 7,302.99 | 0.082 |
| Raw hard gate | 7,493.59 | 0.018 |
| Raw soft gate | 7,326.84 | 0.067 |
| Log1p global | 6,940.78 | 0.215 |
| Log1p hard gate | 6,982.10 | 0.184 |
| Log1p soft gate | 6,965.14 | 0.194 |

The log1p global model reduces median RMSE by about 5.0% relative to the raw global model, improving at 5/7 sites. The log1p soft gate improves on log1p global at 4/7 sites, but not on median RMSE. The log1p hard gate improves on log1p global at 1/7. This supports evaluating a transformed-target baseline further, but does not support a general claim for state gating.

The previous raw-gating experiment found hard gate better than raw global at 1/7 sites and soft gate at 2/7 sites. A result that the more complex model is worse is retained and reported rather than suppressed.

## Limitations

- One fixed chronological split per gauge; no repeated rolling-origin intervals or confidence intervals yet.
- Some site/model NSE values remain negative.
- Seven stations are a small sample of hydrological regimes.
- No hydrologist-reviewed acceptance criteria, deployment integration or live operational pilot.
- The test set is not an independent regional generalization study; the results are a research benchmark only.

## Reproduce

~~~bash
pip install -e ".[dev]"
python scripts/download_usgs_daily.py --start 2010-01-01 --end 2024-12-31 --min-stations 5 --min-days 1800
hydrogate run --csv data/real/usgs_daily/USGS_*.csv --out results/usgs_daily
pytest -q
~~~
