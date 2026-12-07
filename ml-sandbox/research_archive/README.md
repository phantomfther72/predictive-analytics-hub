# Research archive

This directory contains provenance records and audit summaries from prior Predictive Pulse research runs. It is deliberately separate from `data/raw/` and is not an automatic model-training input.

## Imported from the ChatGPT Library

The 20 October 2026 OPS empirical export archive was located in the user's Library:

- `Predictive_Pulse_OPS_Empirical_Results_Bundles_2026-10-20.zip`
- `Predictive_Pulse_OPS_Empirical_Export_Checksums_2026-10-20.json`
- `Predictive_Pulse_OPS_Empirical_Export_Report_2026-10-20.md`

The outer ZIP and all three inner experiment ZIPs passed ZIP integrity checks. All three inner bundle SHA-256 values matched the checksum register. The full original archive remains in the user's Library; this repository copy contains a compact index rather than duplicating potentially restricted market data.

See `legacy_pp_v1/experiment_index.json` and `legacy_pp_v1/README.md` for the experiment-level record.

## Source files located but not ingested

The Library also lists the following source artefacts:

- `/National Research Symposium/XAU_1d_data(3).csv` (297,131 bytes)
- `/National Research Symposium/Namibia-CPI-July_2026-Excel-Tables.xlsx` (1,762,059 bytes)
- `/National Research Symposium/2f0f09a7-bb3b-4a84-ab7b-25dfd0257dc4.xlsx` (17,848 bytes; contents not yet confirmed)
- `/National Research Symposium/Predictive_Pulse_XAU_Normalized_v1.zip`
- `/National Research Symposium/Predictive_Pulse_Research_Dataset_Pack_v1.zip`

The current file-access path did not authorize raw-byte materialization for these source files. They have therefore **not** been copied into this repository, parsed, or used for training. The UUID-named workbook must not be assumed to be a repo-rate source until its contents are inspected.

Re-attach the original source files to a session with raw-file access, or provide them directly in `ml-sandbox/data/raw/`, before running new experiments.

## Data governance

- Do not publish or redistribute a dataset until the source licence/terms have been checked.
- Do not treat historical test observations or saved model predictions as a complete training series.
- Keep each target and frequency in a separate experiment unless a documented alignment design justifies combining them.
- Preserve all original values and provenance; corrections belong in a documented processed copy.
