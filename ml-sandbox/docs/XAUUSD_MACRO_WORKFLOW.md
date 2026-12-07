# XAU/USD Macro Experiment: One-Run Workflow Setup

The workflow performs the complete v0.2 research run on a GitHub-hosted runner:

1. Installs the modelling environment and runs tests.
2. Downloads the private XAU/USD source file through a secret-backed HTTPS link.
3. Verifies the source bytes against the SHA-256 registered in \`config/xauusd_research_macro_sources.json\`.
4. Structurally validates OHLC data.
5. Retrieves five current FRED macro series with bounded retries, retaining raw snapshots and checksums on the runner.
6. Runs the common-window expanding walk-forward comparison.
7. Validates required model metrics and macro input provenance.
8. Uploads an aggregate result and provenance artifact.

## One-time input setup

The repository is public, while the original XAU/USD data vendor and redistribution licence are unverified. The raw gold file must therefore stay outside this repository and outside the published workflow artifact.

1. Put the exact original \`xau_usd_ohlcv_daily.csv\` file in a private file store that can issue a direct HTTPS download link. Treat that link as a bearer credential. Use private object storage or an access-controlled file host; do not make the file publicly searchable.
2. In GitHub, open **Settings → Secrets and variables → Actions → New repository secret**.
3. Set the secret name to \`XAUUSD_DATA_URL\` and paste the private HTTPS direct-download link as its value.
4. Do not paste the URL into workflow inputs, source code, issues, commits, or logs. The workflow redacts it from provenance.
5. The workflow pins the exact registered input checksum: \`c913df7856f96f6a0946ccdd2c1b0e3b45f80da799bb1a200459bbc706c54833\`. A changed source file is rejected. To register a new source version, review its provenance and update the hash/configuration in a separate reviewed commit.

A missing secret, non-HTTPS URL, failed download, hash mismatch, invalid OHLC row, or missing macro series stops the run. No synthetic or stale fallback data is substituted.

## Run the experiment

1. Open [Actions → XAU/USD Macro Comparison Experiment v0.2](https://github.com/phantomfther72/predictive-analytics-hub/actions/workflows/xauusd-macro-experiment.yml).
2. Select branch \`codex/xauusd-research-v0-2\`.
3. Select **Run workflow**.
4. Inspect the test, input-validation, modelling and packaging steps.
5. Download the artifact named \`xauusd-macro-comparison-v0.2-<run-id>\`.

The result artifact is retained for 30 days.

## What the artifact contains

- \`metrics.json\`: common-window model metrics.
- \`experiment_report.md\`: human-readable report.
- \`feature_sensitivity.csv\`: model coefficient diagnostics.
- \`data_quality.json\`: source hash, coverage and data-quality diagnostics.
- \`fred_manifest.json\`: FRED series metadata, coverage and SHA-256 values.
- \`private_input_provenance.json\`: private input hash and validation metadata, without its URL.
- \`execution_manifest.json\` and \`artifact_checksums.json\`: run identity and output hashes.

## What is deliberately excluded

The workflow artifact does **not** contain the raw XAU/USD CSV, raw FRED observations, the merged macro value panel, or per-observation predictions containing actual/forecast price values.

This is deliberate. The exact gold source vendor and redistribution permission have not been verified, and a public repository artifact must not become an unintended redistribution channel. The complete inputs and prediction-level files exist only on the ephemeral GitHub runner and are discarded after the job. If prediction-level outputs are required for audit or publication, use a private runner or a private artifact store with access controls and a licence review.

## Reproducibility notes

The workflow uses Python 3.11, \`test_fraction=0.20\`, \`min_train_size=1200\`, and \`ridge_alpha=10.0\`. It records commit/run identifiers, input hashes, FRED retrieval timestamps and per-series hashes. Current FRED values may revise historical observations; the run is not an ALFRED real-time-vintage reconstruction.

The ZAR-per-USD observation is a proxy for NAD/USD, not a separately quoted NAD/USD series. The broad USD index is not ICE DXY. WTI is not Brent or Namibian pump prices. Monthly mining statistics and historical news sentiment are not included in this daily experiment.
