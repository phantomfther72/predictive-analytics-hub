# Raw datasets

Place source CSV files here. Keep original source downloads unchanged where possible and document all cleaning or conversion steps. Do not commit confidential, restricted, or unlicensed datasets.

Each dataset must have a provenance record: source name, URL, licence/usage terms, extraction date, observation frequency, units, timezone, and transformations. Use config/datasets.example.yaml as a starting template.

Raw data files are ignored by Git by default.

## XAU/USD daily OHLCV import

The user-provided file is packaged for local installation as `Predictive_Pulse_XAUUSD_Dataset_Import.zip`. Extract the package at the repository root, preserving its internal directory structure. It places the unchanged CSV at:

`ml-sandbox/data/raw/xau_usd_ohlcv_daily.csv`

The corresponding provenance record is `ml-sandbox/config/xau_usd_ohlcv_daily.manifest.json`.

Validation performed on the uploaded file:

- 5,531 observations, six columns: date/open/high/low/close/volume
- 2004-06-11 through 2026-01-30
- Zero invalid dates, duplicate dates, missing cells, non-finite numeric values, OHLC relationship violations, or negative volume rows
- Long gaps: 2025-09-12 to 2025-10-15 (33 calendar days); 2026-01-13 to 2026-01-22 (9 calendar days)

The supplied file has not been published into this public GitHub repository. Its original vendor and redistribution licence are not verified. Volume semantics and exact price-unit metadata also require source confirmation. The time series is not current beyond 2026-01-30.

## Other source files located in the Library

- `/National Research Symposium/Namibia-CPI-July_2026-Excel-Tables.xlsx`: NSA CPI workbook, 1,762,059 bytes; raw-byte access was not authorized during the earlier Library import.
- `/National Research Symposium/2f0f09a7-bb3b-4a84-ab7b-25dfd0257dc4.xlsx`: unidentified workbook, 17,848 bytes. Inspect before assigning a dataset role.

Do not assume that the UUID-named workbook contains repo-rate data. Verify source licence/usage terms and inspect workbook sheets/columns before converting it to CSV.

The historical PP-v1 bundle slices are archived under `research_archive/legacy_pp_v1/` and are explicitly not full training datasets.
