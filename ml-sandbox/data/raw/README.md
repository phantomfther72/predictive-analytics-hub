# Raw datasets

Place source CSV files here. Keep original source downloads unchanged where possible and document all cleaning or conversion steps. Do not commit confidential, restricted, or unlicensed datasets.

Each dataset must have a provenance record: source name, URL, licence/usage terms, extraction date, observation frequency, units, timezone, and transformations. Use `config/datasets.example.yaml` as a starting template.

Raw data files are ignored by Git by default.

## Source files located in the Library

The following original source files have been identified but were not ingested into this repository because raw-byte access was not authorized during the Library import:

- `/National Research Symposium/XAU_1d_data(3).csv`: XAU/USD daily source file, 297,131 bytes.
- `/National Research Symposium/Namibia-CPI-July_2026-Excel-Tables.xlsx`: NSA CPI workbook, 1,762,059 bytes.
- `/National Research Symposium/2f0f09a7-bb3b-4a84-ab7b-25dfd0257dc4.xlsx`: unidentified workbook, 17,848 bytes. Inspect before assigning a dataset role.

Do not assume that the UUID-named workbook contains repo-rate data. Re-attach or provide the raw sources before ingestion. Verify source licence/usage terms and inspect workbook sheets/columns before converting to CSV.

The historical PP-v1 bundle slices are archived under `research_archive/legacy_pp_v1/` and are explicitly not full training datasets.
