# Codex context: Predictive Pulse ML Sandbox

You are working inside ml-sandbox/, an isolated Python experimentation workspace in the Predictive Pulse repository.

## Product and research context

Predictive Pulse is intended to produce useful, auditable market and sector intelligence with an emphasis on Namibia and the wider Southern African region. The current candidate research series include Namibian CPI, the Bank of Namibia repo rate, and XAU/USD. These datasets must remain separate by frequency and target definition unless a documented feature-alignment design is implemented.

## Non-negotiable engineering constraints

- Do not alter the React application, Supabase schema, production edge functions, deployment configuration, or credentials while working on the model sandbox.
- Do not connect to production Supabase or publish forecasts automatically.
- Keep the code usable on a modest Windows laptop. Avoid deep-learning frameworks, GPU dependencies, and unnecessarily large packages in the first iterations.
- Never randomly split chronological time-series data.
- Use walk-forward or rolling-origin evaluation. Ensure each prediction uses only information available before its prediction timestamp.
- Treat release/publication dates as the availability date for macroeconomic features. A value describing January but released in February cannot be made available to a model in January.
- Keep naive and drift baselines. A more complicated model must demonstrate out-of-sample improvement.
- Track dataset source, URL, licence/usage status, units, timezone, frequency, extraction time, and transformations.
- Never use synthetic test data as research evidence or publish it as a Predictive Pulse forecast.
- Keep all outputs reproducible and add tests for every new feature.

## Current v0.1 scope

The CLI validates one numeric time series and runs expanding-window, one-step-ahead comparisons of persistence, drift, and lagged Ridge regression. Metrics and predictions are written to an experiment folder.

## XAU/USD source dataset

A user-provided XAU/USD daily OHLCV file has been structurally validated and its provenance is recorded in `config/xau_usd_ohlcv_daily.manifest.json`.

- 5,531 rows from 2004-06-11 to 2026-01-30.
- Columns: date, open, high, low, close, volume.
- Zero missing cells, duplicate dates, non-finite values, invalid OHLC relationships, or negative volumes.
- Unusually long gaps: 33 calendar days (2025-09-12 to 2025-10-15) and 9 calendar days (2026-01-13 to 2026-01-22).
- Exact vendor/source, redistribution licence, volume semantics, and source market timezone are unverified.
- The file ends 2026-01-30 and is not a current market feed.
- The raw file is excluded from the public GitHub repository pending source/licence review. Extract `Predictive_Pulse_XAUUSD_Dataset_Import.zip` at the repository root to place it in `data/raw/`.

A first local v0.1 close-only walk-forward experiment used 4,424 initial training observations and 1,107 test observations (2021-09-08 to 2026-01-30), lag 10, Ridge alpha 1.0. MAE: naive 19.1474, drift 19.1183, Ridge 19.3777. Drift's 0.15% MAE improvement over naive is marginal; Ridge underperformed naive. Treat as provisional, one-window evidence, not a validated forecasting edge. OHLC and volume were not used as model features.

## Legacy research artifacts

The Library contains three historical PP-v1 empirical experiment bundles for XAU/USD, Namibia repo rate, and Namibia CPI. Their metadata and audit findings are indexed in `research_archive/legacy_pp_v1/`.

- All three remain `needs_review`.
- The saved multi-step horizons are not validated due to the PP-v1 horizon defect.
- The archived observations are test-window slices only, not full historical training datasets.
- Repo-rate metadata reports quarterly frequency but the archived timestamps are monthly; the recorded NAD unit needs correction.
- CPI's recorded NAD unit needs verification against the source.
- XAU's saved test window is 2007-2008 even though the registered source series ends in 2026; investigate before relying on the split.
- The historical source code commit, raw dataset hash, and pinned runtime were not recorded.

Do not train on saved prediction arrays or use these test slices as a replacement for the full raw series. Only use raw source files after they are explicitly provided in `data/raw/`, checked for licence/terms, validated, and hashed.

## Suggested next Codex tasks

1. Inspect the current implementation and run the tests.
2. Add manifest-driven dataset registration and provenance validation.
3. Add explicit gap detection and gap review to data-quality output.
4. Add repeated rolling-origin evaluation across multiple cut points.
5. Add benchmark stability checks and more statistical baselines.
6. Design, but do not yet activate, a forecast export contract compatible with the current forecasts table. Require explicit approval before any database integration.
