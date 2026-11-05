# Business Requirements Specification (BRS)

**Product:** HydroGate (articles-hydrogate-streamflow)
*Reconstructed from the README, the requirements document, the TRL assessment and the tests of this repository. Not reviewed by the owner. A patent attorney must review before publication of method details.*

## 1. Business problem
Seven-day streamflow forecasts may improve if separate models are used for rising, receding and stable hydrograph states, but it is not obvious that they do.

## 2. Business objectives
| ID | Objective |
|----|-----------|
| BO-1 | Compare a global model, a hard-gated model, a soft-gated model and persistence |
| BO-2 | Score them by RMSE and Nash-Sutcliffe efficiency on a chronological split |
| BO-3 | Report an explicit negative result when gating does not help |

## 3. Users and stakeholders (proposed; to be confirmed by the owner)
Hydrologists and water-resource forecasters.

## 4. Scope
In scope: benchmark on synthetic stations and on public series (for example USGS gauges).
Out of scope: operational forecasting, deep-learning comparison, flood warnings.

## 5. Constraints and assumptions
- All data are synthetic or public benchmark data; the product makes no clinical, operational or regulatory claim.
- Maturity is TRL 4 (see docs/TRL.md).

## 6. Success measures (to be measured on real data)
RMSE and NSE per station and across stations, with statistical tests, against persistence and a global model.
