from __future__ import annotations

import pytest

from pulse_ml.contracts import (
    ContractError,
    validate_dataset_manifest,
    validate_experiment_record,
    validate_forecast_record,
    validate_observation,
)


SHA = "a" * 64


def _manifest():
    return {
        "schema_version": "1.0.0",
        "dataset_id": "usd_zar_proxy_daily",
        "version": "1.0.0",
        "domain": "fx_and_monetary",
        "geography": "South Africa / Namibia regional context",
        "target_name": "usd_zar",
        "is_proxy": True,
        "proxy_for": "regional_fx_pressure_only",
        "source": {"name": "Test source", "url": "https://example.org/data", "licence_status": "unknown"},
        "frequency": "daily",
        "timezone": "UTC",
        "unit": "ZAR_per_USD",
        "availability_policy": {"basis": "publication_time", "timestamp_column": "available_at", "conservative_lag": None},
        "extraction": {"retrieved_at": "2026-12-16T08:00:00+00:00"},
        "integrity": {"raw_sha256": SHA},
        "transformations": [],
        "quality_status": "review_required",
    }


def test_manifest_accepts_explicit_proxy_and_unknown_licence():
    validate_dataset_manifest(_manifest())


def test_manifest_rejects_unlabelled_proxy():
    record = _manifest()
    record.pop("proxy_for")
    with pytest.raises(ContractError, match="proxy_for"):
        validate_dataset_manifest(record)


def test_manifest_rejects_invalid_hash():
    record = _manifest()
    record["integrity"]["raw_sha256"] = "not-a-hash"
    with pytest.raises(ContractError, match="SHA-256"):
        validate_dataset_manifest(record)


def _observation():
    return {
        "dataset_id": "macro_series",
        "dataset_version": "1.0.0",
        "observation_time": "2026-12-15T00:00:00+00:00",
        "published_at": "2026-12-15T20:00:00+00:00",
        "available_at": "2026-12-15T20:00:00+00:00",
        "retrieved_at": "2026-12-16T06:00:00+00:00",
        "value": 1.85,
        "unit": "percent",
        "revision_id": "initial",
        "source_url": "https://example.org/data",
        "quality_status": "review_required",
    }


def test_observation_accepts_publication_time_availability():
    validate_observation(_observation())


def test_observation_rejects_lookahead_availability():
    record = _observation()
    record["available_at"] = "2026-12-15T18:00:00+00:00"
    with pytest.raises(ContractError, match="cannot precede published_at"):
        validate_observation(record)


def test_observation_rejects_naive_timezone():
    record = _observation()
    record["available_at"] = "2026-12-15T20:00:00"
    with pytest.raises(ContractError, match="include a timezone"):
        validate_observation(record)


def _experiment():
    return {
        "schema_version": "1.0.0",
        "experiment_id": "EXP-XAU-REGIME-001",
        "created_at": "2026-12-16T08:00:00+00:00",
        "hypothesis": "A volatility regime feature improves out-of-sample forecasts.",
        "research_track": "financial_markets",
        "target": {"target_id": "xauusd_close_daily", "unit": "USD_per_troy_ounce", "horizon": "1_observation"},
        "datasets": [{"dataset_id": "xau", "version": "1.0.0", "raw_sha256": SHA}],
        "features": [],
        "model": {"family": "regime", "name": "rule_based_volatility_state", "parameters": {}},
        "evaluation": {
            "protocol": "expanding_window",
            "cut_points": ["2024-01-01T00:00:00+00:00", "2025-01-01T00:00:00+00:00"],
            "metrics": {},
        },
        "runtime": {"code_commit": "abc123", "python_version": "3.11", "dependencies": {}},
        "results": {},
        "status": "queued",
    }


def test_experiment_accepts_chronological_cut_points():
    validate_experiment_record(_experiment())


def test_experiment_rejects_unsorted_cut_points():
    record = _experiment()
    record["evaluation"]["cut_points"].reverse()
    with pytest.raises(ContractError, match="chronological"):
        validate_experiment_record(record)


def _forecast():
    return {
        "forecast_id": "FCAST-001",
        "target_id": "xauusd_close_daily",
        "unit": "USD_per_troy_ounce",
        "forecast_origin": "2026-12-15T20:00:00+00:00",
        "target_timestamp": "2026-12-16T20:00:00+00:00",
        "horizon": "1_day",
        "model_id": "ridge_lags",
        "model_version": "0.1.0",
        "experiment_id": "EXP-XAU-BASE-001",
        "training_data_cutoff": "2026-12-15T19:00:00+00:00",
        "feature_data_cutoff": "2026-12-15T20:00:00+00:00",
        "prediction": 2500.0,
        "generated_at": "2026-12-15T20:01:00+00:00",
        "status": "research_only",
    }


def test_forecast_accepts_cutoffs_at_or_before_origin():
    validate_forecast_record(_forecast())


def test_forecast_rejects_feature_cutoff_after_origin():
    record = _forecast()
    record["feature_data_cutoff"] = "2026-12-15T20:01:00+00:00"
    with pytest.raises(ContractError, match="feature_data_cutoff"):
        validate_forecast_record(record)


def test_manifest_allows_unknown_source_only_while_review_required():
    record = _manifest()
    record["source"]["url"] = None
    record["source"]["licence_status"] = "unknown"
    record["quality_status"] = "review_required"
    validate_dataset_manifest(record)


def test_manifest_rejects_accepted_dataset_without_verified_source_and_licence():
    record = _manifest()
    record["source"]["url"] = None
    record["source"]["licence_status"] = "unknown"
    record["quality_status"] = "accepted"
    with pytest.raises(ContractError, match="verified_permitted"):
        validate_dataset_manifest(record)
