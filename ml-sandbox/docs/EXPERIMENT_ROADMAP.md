# PULSE QUANT Experiment Roadmap

**Execution mode:** CPU-first  
**Research direction:** Hybrid  
**Universe:** All registered domains, with target-specific experiments  
**Promotion principle:** Complexity must earn its place through repeatable out-of-sample evidence.

## Gate 0 — Preserve and reproduce existing evidence

**Objective:** Establish an immutable starting point.

Tasks:
1. Record the existing branch commit and current experiment artifact hashes.
2. Keep `artifacts/xauusd_daily_v0_1/` unchanged.
3. Re-run the v0.1 baseline into a new directory, for example `artifacts/xauusd_daily_v0_1_reproduction/`.
4. Compare predictions and metrics with the original run; document environment-dependent differences.
5. Keep the PP-v1 archive at `needs_review`; do not use its prediction arrays or test slices for training.

Exit: baseline reproduction is traceable; differences are explained; original artifacts remain unchanged.

## Gate 1 — Contracts and provenance

Implement:
- dataset manifest, observation, experiment, and forecast JSON schemas;
- lightweight runtime validation;
- dataset registry with explicit domain, target, unit, frequency, licence, and availability policy;
- raw SHA-256 verification and quality report;
- data-quality states and source review queue.

Tests:
- missing required fields;
- invalid timestamps and availability order;
- missing source/licence metadata;
- proxy labelling;
- invalid units/frequency declarations;
- checksum mismatch;
- rejected rows remain visible in diagnostics.

Exit: no dataset can enter an experiment without a valid manifest and accepted/review-required status plus an explicit reviewer decision.

## Gate 2 — Evaluation hardening

Implement repeated expanding/rolling-origin cut points, per-fold metrics, baseline-relative deltas, benchmark stability, and prediction artifact validation.

Keep persistence and drift in every applicable experiment. Add seasonal naive only when justified by the series.

Exit: the XAU baseline is reproduced across multiple cut points; no candidate is promoted on a single favourable split.

## Gate 3 — Point-in-time feature panel

Build an as-of join engine using `available_at`, with vintage selection and staleness limits. Keep source series independently stored. Add only documented transforms: returns, lags, rolling volatility, rolling mean, and calendar features.

Initial macro candidates from prior research:
- broad USD index: DTWEXBGS;
- US 10-year real yield: DFII10;
- 10-year breakeven inflation: T10YIE;
- USD/ZAR: DEXSFUS, explicitly a regional proxy rather than NAD/USD;
- WTI: DCOILWTICO.

Verify source definitions, licensing, observation frequency, units, and publication times before ingestion.

Exit: point-in-time alignment tests prove that no feature is available before its release/market availability time.

## Gate 4 — Regime intelligence

Sequence:
1. Establish rule-based low/high volatility states using training-window statistics only.
2. Compare regime-conditioned baselines and Ridge.
3. If useful, test a small Gaussian HMM (e.g. 2–4 states) using a lightweight optional dependency or a small implementation.
4. Assess state persistence, fold-to-fold stability, state occupancy, and interpretability.
5. Compare model errors by inferred state without using future state information.

Exit: regime features improve repeatable out-of-sample performance or calibrated uncertainty beyond the non-regime benchmark. Otherwise reject.

## Gate 5 — Cross-asset and macro information

Hypotheses:
- real yields and broad USD may contain information about gold returns;
- oil and inflation expectations may help explain selected macro/sector targets;
- USD/ZAR may proxy regional FX stress but is not a direct NAD measure.

Methods:
- rolling correlation as descriptive analysis;
- lagged regression;
- mutual information estimated within training windows;
- Granger-style predictive-content tests with stationarity and multiple-testing controls;
- conditional feature ablation and permutation importance on held-out windows.

Correlation is not causation. Test incremental forecast value, not narrative plausibility.

Exit: at least one macro feature set adds stable OOS value to a simple baseline on a clearly specified target/horizon.

## Gate 6 — Controlled nonlinear models

Add small CPU-friendly tree models only after Gates 1–5:
- RandomForestRegressor with bounded depth/estimators;
- HistGradientBoostingRegressor;
- optional XGBoost only if its dependency and memory footprint are justified.

Tune only inside training folds. Compare to persistence, drift, and Ridge. Report runtime and memory profile.

Exit: repeatable incremental improvement without excessive complexity or unstable fold performance.

## Gate 7 — Adaptive ensembles

Candidates:
- equal-weight ensemble;
- inverse historical error weights;
- rolling weights estimated from past out-of-fold predictions;
- regime-conditioned weights;
- stacked regression trained only on historical out-of-fold predictions.

Weights at time t must use only validation outcomes known before t. Never train the meta-model on in-sample base-model predictions.

Exit: ensemble beats the best constituent and simple baselines across multiple chronological windows, or offers a demonstrably better risk/uncertainty profile.

## Gate 8 — News and event intelligence

Create an event ledger with source, URL, publication timestamp, ingestion timestamp, entity, geography, sector, event type, polarity/sentiment, impact hypothesis, confidence, and extraction version.

Start with structured official releases and event categories before attempting large language models. Compare:
- market/macro features only;
- market/macro plus event features.

Sentiment alone is not a causal or predictive signal. Test incremental value and event-time leakage.

Exit: event features improve held-out forecasts or decision-relevant uncertainty measures.

## Gate 9 — Probabilistic forecasts and economic validation

Add quantile forecasts or conformal intervals. Evaluate pinball loss, coverage, interval width, and calibration by regime. For any trading-oriented study, separately include spread, commission, slippage, financing, turnover, and realistic execution timing.

Exit: uncertainty is calibrated and economically meaningful after costs. A statistical forecast improvement alone does not establish a tradable strategy.

## Gate 10 — Research qualification and integration design

Create model cards, monitoring metrics, reproducible reports, and a read-only forecast contract. Production integration remains out of scope until a separate security/governance review and explicit approval.

## Execution order and compute budget

Run one experiment family at a time. Start with XAU/USD because its baseline exists, then broaden to other market and macro targets as licensed raw data becomes available. Keep each domain's data in a separate file and experiment ID. Do not bulk-load all domains into RAM.

No deep learning, foundation-model fine-tuning, GPU requirement, or reinforcement learning is justified at the start. Consider pretrained time-series models only as later benchmarks after a clean evaluation harness exists.
