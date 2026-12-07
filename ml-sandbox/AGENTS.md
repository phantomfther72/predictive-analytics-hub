# Instructions for Codex

This file applies to work inside this directory.

## Scope

This is the isolated Python model-research workspace for Predictive Pulse. Keep changes inside ml-sandbox/ unless a task explicitly requires a separately reviewed integration.

## Required practices

- Read README.md and CODEX_CONTEXT.md before changing the modelling pipeline.
- Preserve the existing React frontend and Supabase integration. Do not modify production services, schemas, edge functions, secrets, or deployment configuration from this workspace.
- Do not connect to production Supabase or publish model outputs automatically.
- Use chronological, walk-forward or rolling-origin evaluation. Never use random train/test splits for time-series experiments.
- Prevent look-ahead leakage. Every feature must be available at the forecast origin. For macroeconomic data, use the actual release/publication timestamp.
- Keep persistence and drift baselines in every model comparison.
- Prefer small, interpretable models and dependencies that work on modest CPU-only hardware.
- Reject bad source rows transparently. Do not silently drop, impute, interpolate, or aggregate observations.
- Record source URL, licence/usage status, extraction date, units, timezone, frequency, and transformations for every dataset.
- Synthetic observations are allowed only in tests. Never report their metrics as research findings.
- Add tests for new functionality. Run pytest from this directory and report honestly if the test suite could not be run.
- Do not commit raw data, credentials, access tokens, or private datasets.

## Definition of done

A change is complete only when its assumptions are documented, tests cover its behaviour, evaluation remains leakage-safe, and output files can be reproduced from a documented command.
