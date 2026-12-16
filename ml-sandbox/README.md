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

## 2. Install the XAU/USD dataset

Download `Predictive_Pulse_XAUUSD_Dataset_Import.zip` from the chat and extract it at the repository root. Preserve the internal directory structure. It will install:

- `ml-sandbox/data/raw/xau_usd_ohlcv_daily.csv`
- `ml-sandbox/config/xau_usd_ohlcv_daily.manifest.json`

The CSV is deliberately excluded from this public GitHub repository until its original vendor and redistribution licence are confirmed. It remains an unchanged raw file in the import package.

## 3. Validate before training

From the `ml-sandbox/` directory:

~~~powershell
python -m pulse_ml.cli validate --input data/raw/xau_usd_ohlcv_daily.csv --date-col date --target-col close
~~~

The supplied XAU/USD file has 5,531 observations from 2004-06-11 to 2026-01-30. It passed structural checks for dates, duplicates, missing cells, finite OHLCV values, and OHLC relationships. Two gaps require source review: 2025-09-12 to 2025-10-15 (33 calendar days), and 2026-01-13 to 2026-01-22 (9 calendar days). Do not fill these gaps with invented prices.

The source file's vendor, redistribution licence, volume semantics, and market-session timezone have not been verified. The dataset is historical and is not a live/current feed.

## 4. Run the first XAU/USD close-only baseline

~~~powershell
python -m pulse_ml.cli backtest --input data/raw/xau_usd_ohlcv_daily.csv --date-col date --target-col close --output-dir artifacts/xauusd_daily_v0_1 --test-fraction 0.20 --min-train-size 1500 --lag 10 --ridge-alpha 1.0
~~~

This setting uses 4,424 initial training observations and evaluates the final 1,107 observations (2021-09-08 to 2026-01-30). The first run in this environment recorded:

| Model | MAE | RMSE | sMAPE |
|---|---:|---:|---:|
| Persistence / naive | 19.1474 | 37.3493 | 0.7515% |
| Drift | 19.1183 | 37.3138 | 0.7504% |
| Ridge on 10 close lags | 19.3777 | 38.3808 | 0.7585% |

Drift's MAE improvement over persistence is approximately 0.15%, which is marginal. Ridge lag regression underperformed persistence. This is a useful baseline, not evidence of a meaningful predictive edge. The experiment uses the close series only; OHLC and volume have not yet been used as features. The directional metric for a persistence model is zero here because it always predicts no change under the current directional-score definition.

The experiment's outputs are stored under `artifacts/xauusd_daily_v0_1/` and should remain provisional until source and gap review, repeated rolling-origin evaluation, and feature experiments are completed.

## 5. General validation and backtest commands

For a generic dataset:

~~~powershell
python -m pulse_ml.cli validate --input data/raw/your_dataset.csv --date-col date --target-col close
python -m pulse_ml.cli backtest --input data/raw/your_dataset.csv --date-col date --target-col close --output-dir artifacts/your_dataset --test-fraction 0.20 --min-train-size 60 --lag 5 --ridge-alpha 1.0
~~~

The pipeline rejects invalid dates, non-numeric or non-finite target values, duplicate timestamps, and undersized datasets. It sorts observations chronologically and reports timestamp-gap diagnostics. It does not silently impute missing values.

## 6. Modelling rules

1. **Chronology first.** Never use random train/test splitting for time series.
2. **No leakage.** Every prediction must use only information available before its forecast timestamp. For macroeconomic features, future work must account for publication/release dates, not just the period the statistic describes.
3. **Baselines first.** A complex model must beat persistence and drift out of sample.
4. **Frequency separation.** Daily asset prices, monthly CPI, and policy rates are separate experiments until an explicit, defensible alignment strategy exists.
5. **Provenance.** Every dataset needs a citable source, a URL, licence/usage status, units, and transformation notes.
6. **No fabricated evidence.** Synthetic data may be used for software tests only. It must never be presented as a Predictive Pulse result.
7. **No automatic publishing.** This sandbox does not write forecasts to Supabase or the live application.
8. **Reproducibility.** Keep configuration, metrics, predictions, and source metadata together for each run.

## 7. Historical provenance import

Three previous PP-v1 experiment bundles were found in the Library and indexed under `research_archive/legacy_pp_v1/`. These are marked `needs_review` and are retained for audit and reproduction planning only. Their archived observations are test slices, not complete source datasets. Do not train on their saved prediction arrays or automatically merge them into `data/raw/`.

The old CPI and repo-rate source workbooks still require raw-byte ingestion and inspection. See `research_archive/README.md` for their inventory and restrictions.

## Initial research queue

- XAU/USD daily close modelling, followed by carefully timestamped OHLC-derived features.
- Namibian CPI, monthly.
- Bank of Namibia repo rate, at the actual frequency of the source series.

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


## PULSE QUANT hybrid architecture (v1.0)

The next research stage is specified in:

- `docs/PULSE_QUANT_ARCHITECTURE.md` — architecture, research tracks, modelling rules, CPU profile, isolation and promotion gates.
- `docs/DATA_CONTRACTS.md` — dataset, point-in-time observation, experiment and forecast contracts.
- `docs/EXPERIMENT_ROADMAP.md` — staged experiment sequence and exit criteria.
- `config/pulse_quant_architecture.yaml` — machine-readable architecture and evaluation defaults.
- `config/research_universe.yaml` — all-domain research track inventory and target-isolation rules.
- `schemas/` — JSON Schema contracts for dataset manifests, observations, experiments and forecasts.

Lightweight runtime guards are available in `pulse_ml.contracts`:

~~~python
from pulse_ml.contracts import validate_dataset_manifest, validate_observation

validate_dataset_manifest(manifest)
validate_observation(observation)
~~~

The runtime guards enforce high-risk invariants without adding dependencies. The JSON Schemas define the broader interchange shape. Run `pytest` to execute both the existing baseline tests and the new contract tests.

All PULSE QUANT outputs remain research-only. The architecture does not connect to production Supabase, change production schemas, or publish forecasts. The legacy PP-v1 archive remains unchanged and `needs_review`.
