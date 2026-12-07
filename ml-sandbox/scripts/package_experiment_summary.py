#!/usr/bin/env python3
"""Validate a completed macro experiment and create a data-minimised artifact."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Required experiment output missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", default="artifacts/xauusd_research_v0_2_macro")
    parser.add_argument("--private-input-provenance", default="artifacts/private_input_provenance.json")
    parser.add_argument("--config", default="config/xauusd_research_macro_sources.json")
    parser.add_argument("--output-dir", default="artifacts/published_summary")
    args = parser.parse_args()

    results_dir = Path(args.results_dir)
    provenance = read_json(Path(args.private_input_provenance))
    config = read_json(Path(args.config))
    metrics = read_json(results_dir / "metrics.json")
    quality = read_json(results_dir / "data_quality.json")
    fred_manifest = read_json(results_dir / "fred_manifest.json")

    expected_hash = str(config["target_dataset"]["raw_gold_sha256"]).lower()
    if provenance.get("sha256") != expected_hash or quality.get("source_sha256") != expected_hash:
        raise ValueError("The gold input hash does not match the registered research dataset")
    if provenance.get("integrity_check") != "passed" or provenance.get("structural_validation") != "passed":
        raise ValueError("The private gold input did not pass integrity and structural validation")
    if metrics.get("macro_model_status") != "run":
        raise ValueError("Macro model status is not 'run'; refusing to publish a partial experiment")

    required_models = [
        "zero_return_persistence",
        "historical_mean_drift",
        "ridge_technical",
        "ridge_research_macro",
    ]
    model_results = metrics.get("models", {})
    missing_models = [name for name in required_models if name not in model_results]
    if missing_models:
        raise ValueError(f"Experiment outputs are missing required models: {missing_models}")
    observation_counts = {int(model_results[name]["observations"]) for name in required_models}
    if len(observation_counts) != 1 or next(iter(observation_counts)) != int(metrics.get("test_observations", -1)):
        raise ValueError("Models were not evaluated on the same complete-case observation window")

    series_expected = [item["series_id"] for item in config["macro_series"]]
    series_manifest = fred_manifest.get("series", {})
    if set(series_manifest) != set(series_expected):
        raise ValueError("FRED manifest does not contain exactly the configured five macro series")
    for series_id in series_expected:
        entry = series_manifest[series_id]
        raw_file = results_dir / entry["raw_file"]
        if not raw_file.is_file() or sha256_file(raw_file) != entry.get("sha256"):
            raise ValueError(f"FRED raw snapshot failed checksum validation: {series_id}")

    output_dir = Path(args.output_dir)
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True)

    # Do not publish raw XAU bars, raw FRED observations, the merged value
    # panel, or row-level predictions while source redistribution terms remain unverified.
    safe_files = [
        "metrics.json",
        "data_quality.json",
        "feature_sensitivity.csv",
        "experiment_report.md",
        "fred_manifest.json",
    ]
    for filename in safe_files:
        source = results_dir / filename
        if not source.is_file():
            raise FileNotFoundError(f"Required summary file missing: {source}")
        shutil.copy2(source, output_dir / filename)
    shutil.copy2(Path(args.private_input_provenance), output_dir / "private_input_provenance.json")

    execution = {
        "artifact_schema": "predictive-pulse-xauusd-macro-summary/1.0",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "repository": "phantomfther72/predictive-analytics-hub",
        "branch": os.environ.get("GITHUB_REF_NAME", "local"),
        "commit_sha": os.environ.get("GITHUB_SHA", "local"),
        "workflow_run_id": os.environ.get("GITHUB_RUN_ID"),
        "workflow_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "python": sys.version,
        "platform": platform.platform(),
        "gold_input": {
            "sha256": expected_hash,
            "bytes": provenance["bytes"],
            "rows": provenance["rows"],
            "start_date": provenance["start_date"],
            "end_date": provenance["end_date"],
            "location": "private download; URL and raw rows intentionally excluded",
        },
        "macro_input": {
            "series": series_expected,
            "retrieved_at_utc": fred_manifest.get("retrieved_at_utc"),
            "series_hashes": {sid: series_manifest[sid]["sha256"] for sid in series_expected},
        },
        "evaluation": {
            "test_observations": int(metrics["test_observations"]),
            "test_start": metrics.get("test_start_timestamp"),
            "test_end": metrics.get("test_end_timestamp"),
            "macro_model_status": metrics["macro_model_status"],
        },
        "distribution_policy": {
            "raw_gold_csv_included": False,
            "raw_fred_csvs_included": False,
            "merged_macro_values_included": False,
            "per_observation_predictions_included": False,
            "reason": "Source redistribution terms for the gold input are unverified. The artifact contains aggregate metrics and provenance only.",
        },
    }
    (output_dir / "execution_manifest.json").write_text(json.dumps(execution, indent=2) + "\n", encoding="utf-8")

    (output_dir / "README.md").write_text(
        "# Predictive Pulse XAU/USD Macro Experiment v0.2\n\n"
        "This artifact contains the completed common-window model comparison, aggregate diagnostics, feature sensitivity and source provenance. "
        "Raw gold observations, raw FRED series, the merged macro value panel and per-observation predictions are intentionally excluded. "
        "The gold vendor and redistribution licence remain unverified.\n\n"
        "The full private run outputs are retained only on the ephemeral execution runner. Reproduce by rerunning the workflow with the same private source file and inspecting its matching SHA-256.\n",
        encoding="utf-8",
    )
    artifact_hashes = {
        path.name: sha256_file(path)
        for path in sorted(output_dir.iterdir())
        if path.is_file()
    }
    (output_dir / "artifact_checksums.json").write_text(
        json.dumps({"sha256": artifact_hashes}, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"status": "validated", "summary_dir": str(output_dir), "files": sorted(p.name for p in output_dir.iterdir())}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
