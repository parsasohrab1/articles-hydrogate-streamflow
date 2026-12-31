# Seven-day streamflow forecasts under gauge and temporal shift: A held-out USGS replay of point errors, interval coverage and high-flow alerts

**Research revision draft / additional experiment.** Pre-submission check: reconcile
original 120-gauge manuscript and this additional subset; verify site disjointness
against the original study; add verified author metadata, literature review and
final journal format. Do not treat this draft as a final exclusive submission.

## Abstract
A streamflow forecast may achieve acceptable average interval coverage while
failing as a high-flow warning. We evaluate seven-day forecasts on approved daily
USGS discharge from seven development gauges and five gauges excluded from model
fitting and calibration. An additional incomplete gauge was excluded by a
documented completeness rule. Site-specific historical normalization, pooled
gradient boosting, a state-conditioned interval calibration, seasonal climatology
and persistence are compared using purged chronological training (2013–2016),
calibration (2017–2019), and test (2020–2024) periods. Across the five held-out
gauges, median normalized MAE was 0.705 for boosting, 0.800 for climatology and
0.863 for persistence. Median empirical coverage was 94.2% for pooled and 92.9%
for regime-conditioned nominal 90% intervals; normalized widths were 2.72 and
2.93, respectively. Median high-flow recall was only 20.9% for a separately
calibrated classifier, versus 26.1% for persistence. These findings distinguish
point forecast error, empirical uncertainty and decision utility, and show that
the tested conditioning and classifier do not establish an operational advantage.

## Methods
Daily mean discharge (ft³/s), parameter 00060 and statistic 00003, was obtained from
the USGS OGC API. USGS source metadata and exact hashes are archived; 2010–2012
provides reference median and high-flow 90th percentile at each gauge. Approved
days only are used; gauges require at least 95% completeness for the reference
and entire period. The target is discharge seven calendar days after each origin.
Lagged log-normalized discharge, moving averages, a three-day change and seasonal
sine/cosine form predictors. A fixed gradient-boosting model is trained on seven
development gauges (10,178 observations) and calibrated using 7,616 later origins.
At every split, training target dates precede the next period's first origin.
Five additional complete gauges contribute only test observations and their
initial site reference statistics. This is a gauge-held-out evaluation relative
to the present model, not verified independence from a previous 120-gauge study.
Intervals use a finite-sample corrected empirical absolute log-residual quantile,
pooled or stratified by three-day change with fallback for sparse strata. A
separate classifier predicts high-flow exceedance; its probability threshold is
selected using calibration negatives with a 10% false-positive budget.
Persistence and calendar climatology are baseline point forecasts; the latter
uses a circular 31-day reference window. All model choices and outputs are in the
reproducible code. No test labels are used to tune thresholds.

## Results and limitations
The final test contained 21,840 origins across 12 gauges. See per_gauge.csv,
per_regime.csv, warning_by_gauge.csv and summary.json for station-level
results. Against persistence, median held-out normalized MAE is 18.3% lower,
but median NSE is 0.067 rather than 0.178. State-conditioned intervals show
lower median coverage and greater normalized width than pooled calibration.
The held-out classifier's median recall and false alarm fraction are 0.209 and
0.080 versus 0.261 and 0.059 for persistence. A historical replay without weather
forcing is insufficient for warning deployment, and temporal dependence and
spatial shift do not satisfy split-conformal exchangeability. High-flow
performance and gauge variability, not overall coverage alone, govern readiness.
A prospective independent pilot, hydrologist review and pre-specified acceptance
criteria are required before TRL 5 and operational use.

## Data and code availability
USGS Water Data Daily Values: https://api.waterdata.usgs.gov/
OGC API documentation: https://api.waterdata.usgs.gov/docs/ogcapi/
Code, snapshot manifest and evaluation artifacts: this repository. Historical
rows may be revised by USGS; frozen dataset hashes identify the evaluated snapshot.
