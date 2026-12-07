# Private XAU/USD input

The one-run GitHub Actions workflow downloads the raw CSV into this ignored directory at runtime. Never commit the CSV here. Its source vendor and redistribution licence remain unverified.

The workflow requires the repository Actions secret `XAUUSD_DATA_URL` and verifies the downloaded bytes against the hash recorded in `config/xauusd_research_macro_sources.json`.
