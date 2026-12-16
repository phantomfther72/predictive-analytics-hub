# PULSE QUANT: Hybrid Market and Economic Intelligence Architecture

**Status:** Research architecture v1.0  
**Base:** `codex/pulse-ml-sandbox`  
**Implementation branch:** `research/pulse-quant-hybrid-architecture`  
**Execution profile:** CPU-first, isolated research only

## 1. Objective

PULSE QUANT is the research architecture for discovering, validating, combining, and monitoring predictive information across financial markets, macroeconomics, currencies, commodities, crypto, and Namibian/Southern African sector indicators.

The Medallion inspiration is methodological, not a claim to reproduce Renaissance Technologies' private systems: pursue many independently testable signals, preserve simple benchmarks, combine only complementary evidence, and continuously test for decay.

## 2. Non-negotiable boundaries

- All work remains inside `ml-sandbox/` unless a separately reviewed integration is approved.
- Do not modify React application code, Supabase schemas, edge functions, production credentials, or deployment configuration.
- Do not connect to production Supabase or publish model outputs automatically.
- Existing experiment outputs and legacy PP-v1 archives are immutable historical evidence. New work writes to new versioned experiment directories.
- No random train/test splits. Use chronological expanding-window or rolling-origin evaluation.
- Every feature must be available at the forecast origin. Macro and news features use actual publication/availability timestamps and vintage-aware data where possible.
- Persistence and drift baselines remain in every eligible comparison.
- No silent dropping, imputation, interpolation, resampling, or aggregation. Every transformation must be explicit and recorded.
- Synthetic observations are permitted only in unit tests and must never enter research reports.
- Raw data, credentials, tokens, and unlicensed/private datasets must not be committed.
- A complex model is not promoted because it trains successfully. It must demonstrate repeatable out-of-sample incremental value.

## 3. Logical architecture

1. **Intelligence acquisition:** market prices, macroeconomic releases, official statistics, sector indicators, and timestamped news/events.
2. **Data contracts and provenance:** manifests, immutable raw inputs, checksums, source/licence metadata, revision history, and quality gates.
3. **Feature intelligence:** lags, returns, volatility, rolling statistics, calendar features, point-in-time macro joins, cross-asset features, and event features.
4. **Model laboratory:** persistence, drift, linear/statistical models, regime models, tree-based models, adaptive ensembles, and probabilistic models.
5. **Adaptive intelligence:** regime-conditioned model selection, historical out-of-fold ensemble weighting, signal-quality tracking, and model-decay detection.
6. **Validation and risk:** repeated walk-forward evaluation, uncertainty calibration, multiple-testing controls, transaction-cost sensitivity where relevant, and stability checks.
7. **Research outputs:** versioned forecasts, scenario distributions, evidence reports, model cards, and limitations.
8. **Approval-gated integration boundary:** a future export contract only. No live connection or automatic publication is implemented by this research architecture.

## 4. Research tracks and target isolation

The initial universe is broad, but each target is modelled and evaluated independently.

| Track | Initial series / domains | Rule |
|---|---|---|
| Global markets | XAU/USD, BTC/USD, USTEC | Separate target and instrument contracts; verify source and market session |
| FX and monetary | USD indices, USD/ZAR proxy, NAD context, repo rate | Label proxies explicitly; do not substitute USD/ZAR for NAD/USD |
| Global macro | US real yields, breakevens, policy rates, WTI | Point-in-time joins using publication availability |
| Namibia macro | CPI, repo rate, inflation components | Verify raw official sources, units, frequency, and release calendars |
| Sector intelligence | Mining, agriculture, housing, tourism, energy, green hydrogen | Define measurable indicators and target before modelling |
| News and events | Official releases, central-bank communication, sector/business news | Store publication time, event type, source, entity, confidence, and URL |

Daily market prices, monthly CPI, and policy rates of their actual source frequency must not be concatenated as if they were equivalent observations. Cross-frequency feature panels are created only through documented as-of joins.

## 5. Model families

### Baselines
- Persistence / last observation.
- Drift / historical average change.
- Seasonal naive only when the series has enough observations and a defensible seasonal period.

### Statistical and interpretable models
- Ridge / regularised linear regression.
- AR and ARIMA-family models where stationarity and sample size justify them.
- Rolling regression and residual diagnostics.
- Rule-based volatility states as the low-dependency regime baseline.

### Regime and nonlinear models
- Gaussian HMM with a small number of states as an optional CPU experiment.
- Random forest or scikit-learn histogram gradient boosting only after feature and baseline validation.
- No deep-learning framework in the base environment.

### Adaptive and probabilistic models
- Equal-weight and inverse-error ensembles.
- Stacked regression trained only on historical out-of-fold predictions.
- Regime-conditioned weights estimated only from past validation outcomes.
- Quantile forecasts and conformal intervals, evaluated for coverage and width.

### Research-only later extensions
- Lightweight pretrained time-series foundation-model benchmarks.
- NLP/event extraction from timestamped news.
- Cross-asset residual/statistical-arbitrage experiments.
These are not assumed to be deployable or beneficial.

## 6. Evaluation protocol

- Primary protocol: expanding-window one-step-ahead walk-forward; add repeated rolling-origin cut points before making promotion decisions.
- Every fold fits scalers, feature selection, imputation (if explicitly approved), model parameters, and ensemble weights using training data only.
- Exogenous values are joined using `available_at <= forecast_origin`, never merely by observation-period label.
- Preserve prediction-level records for every model and origin.
- Metrics: MAE, RMSE, sMAPE where meaningful, directional accuracy, benchmark-relative error, and stability across folds.
- Probabilistic metrics: pinball loss, interval coverage/width, CRPS where implemented, and Brier score for directional probabilities.
- Economic evaluation is a separate stage: spreads, fees, slippage, financing, turnover, liquidity, and execution assumptions must be explicit.
- Correct for multiple comparisons and retain a final untouched evaluation period where sample size permits.

## 7. Model promotion gates

A candidate may move from exploratory to research-qualified only if:
1. Dataset provenance and licence status are acceptable for the intended use.
2. Point-in-time feature availability and target alignment pass audit.
3. It beats relevant simple baselines on multiple chronological evaluation windows, or demonstrates another clearly defined value such as calibrated uncertainty.
4. Improvement is not concentrated in one regime or one anomalous interval.
5. Results survive reasonable parameter and data perturbations.
6. The run is reproducible from recorded code, configuration, dataset hashes, and environment.
7. Limitations, failure modes, and scope are documented.

Research-qualified does not mean production-approved. Production integration requires separate governance, security, privacy, operational, and human-approval reviews.

## 8. CPU-first execution profile

- Keep NumPy, pandas, and scikit-learn as the core dependencies.
- Use small feature matrices, bounded lag counts, and single-process experiments by default.
- Avoid GPU frameworks and large model downloads on the 4 GB RAM development laptop.
- Use optional dependencies only in isolated experiment extras and only after a simple benchmark establishes a reason.
- Persist compact CSV/JSON outputs; do not load the full multi-domain universe into memory at once.
- Use a remote/cloud environment only for a later, explicitly approved experiment that cannot be answered with CPU methods.

## 9. Repository layout

```
ml-sandbox/
  config/
    datasets.example.yaml
    research_universe.yaml
    pulse_quant_architecture.yaml
    xau_usd_ohlcv_daily.manifest.json
  data/
    raw/                 # local-only; never commit restricted inputs
    processed/           # reproducible derived panels; generated, not hand-edited
  schemas/
    dataset_manifest.schema.json
    observation.schema.json
    experiment_record.schema.json
    forecast_record.schema.json
  src/pulse_ml/
    cli.py               # existing baseline pipeline
    contracts.py         # lightweight contract validation
    ingestion/           # future source adapters
    features/            # future point-in-time feature builders
    evaluation/          # future rolling-origin evaluation
    models/              # future model families
    registry/            # future experiment/model registry
  artifacts/
    <experiment_id>/     # immutable run outputs
  research_archive/
    legacy_pp_v1/        # historical; needs_review; do not train from
  docs/
    PULSE_QUANT_ARCHITECTURE.md
    DATA_CONTRACTS.md
    EXPERIMENT_ROADMAP.md
```

## 10. Initial implementation order

1. Freeze and fingerprint existing results; reproduce the current XAU baseline without overwriting its original output.
2. Implement and test manifest/observation/experiment/forecast contracts.
3. Add dataset registry and quality/provenance validation.
4. Add repeated rolling-origin evaluation and benchmark stability reporting.
5. Add point-in-time feature panel and macro availability joins.
6. Run regime and cross-asset information experiments.
7. Add controlled nonlinear models, adaptive ensembles, news, and probabilistic forecasts.
8. Build model cards and research output interfaces.
9. Consider a separately reviewed export adapter; production remains disconnected by default.

## 11. Current evidence baseline

The existing XAU/USD v0.1 experiment used 5,531 daily observations, with a 1,107-observation final test window. Recorded MAE: persistence 19.1474, drift 19.1183, Ridge 19.3777. Drift's improvement over persistence was marginal; Ridge underperformed. This is not a demonstrated predictive edge.

The source vendor/licence, volume semantics, and market-session timezone remain unverified. Two long data gaps require review. The source file ends 2026-01-30 and is not a live feed.

The legacy PP-v1 XAU, repo-rate, and CPI bundles remain `needs_review`; archived actuals are test slices, not training histories. Do not train on archived prediction arrays.

## 12. Definition of done

Each stage must include a documented hypothesis, data and code versions, leakage-safe tests, deterministic reproduction command, metrics against baselines, and an explicit decision: reject, investigate, or retain for further research. No production publishing is part of this definition.
