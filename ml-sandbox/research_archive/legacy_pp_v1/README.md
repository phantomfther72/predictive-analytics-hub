# Legacy PP-v1 experiment records

Imported as **historical research evidence requiring review**, not as validated model results or training data.

The source archive was generated on 20 October 2026. Its three experiment bundles contain prediction arrays, test-window actual observations, metrics, manifests, and reproduction notes. The bundles' arithmetic checks and ZIP integrity checks passed; these checks do not establish methodological validity.

## Experiment register

| Experiment | Dataset | Archived test observations | Test window | Prediction rows | Review state |
|---|---|---:|---|---:|---|
| EXP - GOLD - 01 | XAU/USD daily | 150 | 2007-10-19 to 2008-05-20 | 2,700 | needs_review |
| EXP - Repo rate 1 | Namibia repo rate | 65 | 2021-05-01 to 2026-09-01 | 1,170 | needs_review |
| EXP-20260909-NFRW | Namibia CPI monthly | 45 | 2022-11-01 to 2026-07-01 | 810 | needs_review |

All runs use methodology label `pp-v1`. All contain 18 model/horizon combinations. The historical exporter reported zero stored-metric discrepancies and zero array issues, but metric arithmetic agreement is not evidence that the forecasting method was valid.

## One-step MAE values in the historical reports

These are transcribed from the bundle's `metrics.csv` rows where metric=`MAE_recalculated` and horizon is one observation step. They remain historical, unvalidated figures.

### XAU/USD (recorded unit USD)

| Model family / index | MAE |
|---|---:|
| Naive | 10.2198667 |
| Seasonal | 25.6805333 |
| Statistical 3 | 10.3893251 |
| Statistical 4 | 10.5563919 |
| ML | 13.4840730 |
| Predictive Pulse | 12.8968362 |

In this saved one-step test slice, the naive baseline has the lowest MAE. No saved model demonstrated an improvement over it.

### Repo rate (recorded unit NAD, requires correction)

| Model family / index | MAE |
|---|---:|
| Naive | 0.0846154 |
| Seasonal | 0.3384615 |
| Statistical 3 | 0.1002600 |
| Statistical 4 | 0.1132668 |
| ML | 0.1296841 |
| Predictive Pulse | 0.1425309 |

The observation dates are monthly (2021-05-01 through 2026-09-01), despite the registered frequency saying quarterly. The recorded unit `NAD` is implausible for a repo-rate series and must be checked against the official source. Do not compare these MAE values with other series.

### Namibian CPI (recorded unit NAD, requires correction)

| Model family / index | MAE |
|---|---:|
| Naive | 0.6511165 |
| Seasonal | 7.2461953 |
| Statistical 3 | 0.5019480 |
| Statistical 4 | 0.5112271 |
| ML | 1.4628844 |
| Predictive Pulse | 0.5977341 |

The recorded unit `NAD` requires verification: the target is labelled a consumer price index and may be index points rather than currency. The exact series definition and transformation must be checked against the NSA workbook.

## Blocking methodology and provenance issues

1. A PP-v1 multi-step horizon defect was identified in an operational audit dated 16 October 2026. Horizons greater than one may contain one-step forecasts. Do not use them as validated multi-step evidence.
2. All three bundles retain `needs_review` status.
3. Source-code commit and fully pinned runtime environment were not recorded in the historical source records.
4. Dataset hashes are absent from the source manifests.
5. Kaggle's exact licence for the gold dataset was not independently verified.
6. CPI and repo-rate unit metadata require correction or confirmation.
7. Repo-rate frequency metadata conflicts with the monthly timestamp spacing in the archived test slice.
8. XAU/USD's archived evaluation window (2007-10-19 to 2008-05-20) is far earlier than the registered dataset end (2026-01-30). The split/window relationship requires investigation.
9. Directional accuracy was not independently recalculated in the export.
10. Recalculated metric agreement validates arithmetic consistency only, not leakage, split design, target alignment, model superiority, or scientific reproducibility.

## Permitted use in this sandbox

- Historical provenance and audit reference.
- Regression tests for parsing and archive integrity.
- Methodology review and reproduction planning.
- Comparison of new, independently rerun results after their datasets and methods are validated.

## Not permitted

- Do not use these 260 archived actual test observations as a substitute for full training histories.
- Do not train on saved prediction values.
- Do not claim that any PP-v1 result is validated or that a machine-learning model outperformed the naive baseline.
- Do not promote any result to production or publish it as a current forecast.
