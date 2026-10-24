# Article submission content

Material for the article planned for this product. The product code on the default branch is unchanged.

| Item | Value |
|------|-------|
| Target venue | Hydrology (MDPI) – ویژه‌شماره‌ی AI و ML در هیدرولوژی و مدیریت یکپارچه‌ی منابع آب |
| Type | special |
| Deadline | 2026-12-31 |
| Official page | https://www.mdpi.com/journal/hydrology/special_issues/Q08X1J1YZ1 |
| Abstract rule (MDPI journal) | Single paragraph, about 200 words maximum, no citations; a graphical abstract is optional. Typical length 150–200 words; keywords 3–10. |

## Title
Does Hydrograph-State Gating Improve Seven-Day Streamflow Forecasts? A Negative-Result Benchmark on Five USGS Rivers

## Abstract (draft)
Streamflow behaves differently on rising, receding and stable limbs of the hydrograph, and separate models for each state are often proposed. This study tests whether such state gating improves seven-day-ahead forecasts. For five USGS rivers (2000–2024), a global gradient-boosting model with lagged and seasonal features is compared with persistence and with a hard-gated model that selects a state-specific model from the hydrograph state of the current day, using chronological splits, RMSE and Nash–Sutcliffe efficiency. The global model outperformed persistence. The gated model was worse than the global model at all five stations. We report this as a negative result: gating divides the training data into smaller samples and adds no information beyond the lagged and seasonal features. Precipitation and snow forcing (for example from NLDAS or CAMELS-US), a deep-learning learner, the separation of dam-regulated gauges and rolling-origin evaluation with confidence intervals are [to be measured]. The benchmark and code are provided so that others can test gating in other basins.

**Keywords:** streamflow forecasting; hydrograph state; gradient boosting; benchmark; negative result

## Before submitting
1. Replace every `[bracketed]` placeholder with values the team measured; nothing marked `[to be measured]` has a result yet.
2. Patent rule: do not disclose methods covered by this product's filed claims; a patent attorney must review before submission.
3. Add author names and affiliations; confirm the abstract limits in the venue's author guidelines (the limits above are typical for the venue family).
4. Numbers are the results recorded for this venue in the page database (owner's own runs). Check them against the paper-drafts before use; anything marked [to be measured] has not been measured.
5. The Word file for the submission system is in the platform repository (`outputs/abstracts/`).
