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

## Suggested next Codex tasks

1. Inspect the current implementation and run the tests.
2. Improve the experiment report with clear definitions and warnings, without changing the leakage-safe evaluation logic.
3. Add a formal dataset manifest loader that validates provenance fields.
4. Add rolling-origin evaluation across multiple cut points.
5. Design, but do not yet activate, a forecast export contract compatible with the current forecasts table. Require an explicit approval step before any database integration.
