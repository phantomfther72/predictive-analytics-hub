from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path


def write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def test_summary_package_excludes_row_level_and_raw_inputs(tmp_path):
    repo = Path(__file__).resolve().parents[1]
    config_path = repo / "config/xauusd_research_macro_sources.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    expected_gold_hash = config["target_dataset"]["raw_gold_sha256"]

    results = tmp_path / "results"
    raw_dir = results / "raw_fred"
    raw_dir.mkdir(parents=True)
    series_manifest = {}
    for series in config["macro_series"]:
        series_id = series["series_id"]
        content = f"observation_date,{series_id}\n2024-01-02,100.0\n".encode()
        raw_file = raw_dir / f"{series_id}.csv"
        raw_file.write_bytes(content)
        series_manifest[series_id] = {
            "raw_file": f"raw_fred/{series_id}.csv",
            "sha256": hashlib.sha256(content).hexdigest(),
            "download_url": f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}",
        }

    model_names = [
        "zero_return_persistence",
        "historical_mean_drift",
        "ridge_technical",
        "ridge_research_macro",
    ]
    write_json(results / "metrics.json", {
        "macro_model_status": "run",
        "test_observations": 9,
        "test_start_timestamp": "2024-01-01T00:00:00+00:00",
        "test_end_timestamp": "2024-02-01T00:00:00+00:00",
        "models": {name: {"observations": 9} for name in model_names},
    })
    write_json(results / "data_quality.json", {"source_sha256": expected_gold_hash})
    write_json(results / "fred_manifest.json", {
        "retrieved_at_utc": "2026-12-08T00:00:00+00:00",
        "series": series_manifest,
    })
    (results / "feature_sensitivity.csv").write_text("feature,importance\nlag_1,0.1\n")
    (results / "experiment_report.md").write_text("Validated report\n")
    (results / "predictions.csv").write_text("actual_close,forecast_close\n1,1.1\n")
    (results / "fred_macro_merged.csv").write_text("timestamp,DTWEXBGS\n2024-01-02,100\n")

    private_provenance = tmp_path / "private_input_provenance.json"
    write_json(private_provenance, {
        "sha256": expected_gold_hash,
        "bytes": 100,
        "rows": 20,
        "start_date": "2004-06-11",
        "end_date": "2026-01-30",
        "integrity_check": "passed",
        "structural_validation": "passed",
    })
    output = tmp_path / "published_summary"
    subprocess.run([
        sys.executable,
        str(repo / "scripts/package_experiment_summary.py"),
        "--results-dir", str(results),
        "--private-input-provenance", str(private_provenance),
        "--config", str(config_path),
        "--output-dir", str(output),
    ], check=True, cwd=repo, capture_output=True, text=True)

    names = {p.name for p in output.iterdir()}
    assert "metrics.json" in names
    assert "execution_manifest.json" in names
    assert "predictions.csv" not in names
    assert "fred_macro_merged.csv" not in names
    assert "xau_usd_ohlcv_daily.csv" not in names
    assert not (output / "raw_fred").exists()
