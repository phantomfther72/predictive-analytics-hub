# Predictive Pulse ML Sandbox

An isolated Python workspace for building, testing, and comparing the first Predictive Pulse forecasting models. It lives beside the React/Supabase application and does not modify or connect to the production database.

## What v0.1 does

- Validates a time-series CSV before modelling.
- Runs expanding-window, one-step-ahead walk-forward backtests.
- Compares three starting approaches: persistence (naive), drift, and lagged Ridge regression.
- Reports MAE, RMSE, sMAPE, and directional accuracy.
- Saves reproducible run metadata, a data-quality report, metrics, and individual out-of-sample predictions.

This is an experimental baseline, not a production forecasting service. A model is not considered useful because it trained successfully. It must outperform simple baselines on untouched chronological data and remain stable across more than one evaluation window.

## 1. Environment

Python 3.10 or newer is recommended. The dependencies are intentionally modest; do not start with neural networks or GPU requirements.

### Windows PowerShell

From the repository root:

~~~powershell
cd ml-sandbox
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
~~~

### macOS / Linux

~~~bash
cd ml-sandbox
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
~~~

## 2. Prepare a dataset

Place a CSV in `data/raw/`. The minimum input is two columns: a timestamp and one numeric target.

Example shape:

~~~csv
date,close
2025-01-02,2650.25
2025-01-03,2671.40
2025-01-06,2668.10
~~~

Use the actual observations and preserve the source's original units. Do not fill missing market days with invented prices. Do not combine daily and monthly series into one target column. Keep one dataset and one target definition per experiment.

Before using a dataset, record its source name, source URL, licence/usage terms, extraction date, frequency, unit, timezone, and any transformations. The starter catalogue is in `config/datasets.example.yaml`. The sample catalogue is metadata only; it does not imply that data files are present.

## 3. Validate before training

~~~powershell
python -m pulse_ml.cli validate --input data/raw/your_dataset.csv --date-col date --target-col close
~~~

Validation rejects invalid dates, non-numeric or non-finite target values, duplicate timestamps, and undersized datasets. It sorts observations chronologically and reports the observed date span and timestamp gaps. It does not silently impute missing values.

## 4. Run a walk-forward experiment

~~~powershell
python -m pulse_ml.cli backtest --input data/raw/your_dataset.csv --date-col date --target-col close --output-dir artifacts/your_dataset --test-fraction 0.20 --min-train-size 60 --lag 5 --ridge-alpha 1.0
~~~

The first 80% (subject to the minimum training size) is used to establish the initial history. The remaining observations are predicted one at a time. At each step, the model only sees observations dated before the observation being predicted. The training window expands as new historical observations become available.

For monthly macroeconomic data, use a minimum training window appropriate to the sample length. Do not copy daily-market settings blindly.

## 5. Outputs

Each run writes:

- `metrics.json`: metrics for each model and the experiment settings.
- `predictions.csv`: timestamp, actual value, model prediction, and error for every test observation.
- `data_quality.json`: validation summary, date range, and timestamp-gap diagnostics.

The lowest-MAE model is only the best model in that specific test window. Preserve all runs. Do not tune repeatedly against the final holdout and then report that same holdout as independent evidence.

## Modelling rules

1. **Chronology first.** Never use random train/test splitting for time series.
2. **No leakage.** Every prediction must use only information available before its forecast timestamp. For macroeconomic features, future work must account for publication/release dates, not just the period the statistic describes.
3. **Baselines first.** A complex model must beat persistence and drift out of sample.
4. **Frequency separation.** Daily asset prices, monthly CPI, and policy rates are separate experiments until an explicit, defensible alignment strategy exists.
5. **Provenance.** Every dataset needs a citable source, a URL, licence/usage status, units, and transformation notes.
6. **No fabricated evidence.** Synthetic data may be used for software tests only. It must never be presented as a Predictive Pulse result.
7. **No automatic publishing.** This sandbox does not write forecasts to Supabase or the live application.
8. **Reproducibility.** Keep configuration, metrics, predictions, and source metadata together for each run.

## 6. Historical provenance import

Three previous experiment bundles were found in the Library and indexed under `research_archive/legacy_pp_v1/`. These are marked `needs_review` and are retained for audit and reproduction planning only. Their archived observations are test slices, not complete source datasets. Do not train on their saved prediction arrays or automatically merge them into `data/raw/`.

The separate raw source files have been located in the Library, but file-byte access was not available during this import. See `research_archive/README.md` for the source-file inventory and next ingestion requirement.

## Initial research queue

- Namibian CPI, monthly.
- Bank of Namibia repo rate, at the actual frequency of the source series.
- XAU/USD, market frequency as supplied by a licensed source.

The historical register contains unit/frequency/split warnings. Resolve those against the official source files before training. Complete each provenance record and establish new baselines using fresh, full-length source series.

## Tests

~~~powershell
pytest
~~~

The tests use generated deterministic values to verify code behaviour only. They are not model-performance evidence.

## Next stages

- Add a versioned feature panel with publication-time awareness for exogenous variables.
- Add additional simple statistical models only when the data volume and validation design justify them.
- Add repeated rolling-origin evaluation and benchmark stability checks.
- Define a forecast contract that maps cleanly to Predictive Pulse's existing forecasts records.
- Add an explicit, separately secured export adapter only after model governance and review are agreed.
