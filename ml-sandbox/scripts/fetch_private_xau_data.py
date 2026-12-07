#!/usr/bin/env python3
"""Fetch the approved private XAU/USD source file without exposing its URL."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from pulse_ml.private_input import download_private_xau_csv, expected_xau_sha256
from pulse_ml.xauusd_research_experiment import load_xau_ohlcv


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config/xauusd_research_macro_sources.json")
    parser.add_argument("--output", default="data/private/xau_usd_ohlcv_daily.csv")
    parser.add_argument("--provenance-output", default="artifacts/private_input_provenance.json")
    args = parser.parse_args()

    download_url = os.environ.get("XAUUSD_DATA_URL", "")
    expected_hash = expected_xau_sha256(args.config)
    metadata = download_private_xau_csv(download_url, args.output, expected_hash)
    gold, quality = load_xau_ohlcv(args.output)
    metadata.update({
        "structural_validation": "passed",
        "rows": int(len(gold)),
        "start_date": quality["start_date"],
        "end_date": quality["end_date"],
        "long_gaps_over_7_days": quality["observation_gap_days"]["over_7_days"],
        "source_vendor_and_redistribution_licence": "unverified; input retained outside published artifact",
    })

    provenance_path = Path(args.provenance_output)
    provenance_path.parent.mkdir(parents=True, exist_ok=True)
    provenance_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
