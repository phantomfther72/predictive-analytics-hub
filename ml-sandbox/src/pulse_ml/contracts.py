"""Lightweight runtime guards for PULSE QUANT data and research records.

The JSON Schemas in ../schemas are the canonical interchange contracts. These
helpers enforce high-risk invariants without adding a runtime dependency.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Mapping


class ContractError(ValueError):
    """Raised when a research record violates a required contract invariant."""


def _required(record: Mapping[str, Any], fields: tuple[str, ...], label: str) -> None:
    missing = [field for field in fields if field not in record or record[field] is None]
    if missing:
        raise ContractError(f"{label} missing required field(s): {', '.join(missing)}")


def _timestamp(value: Any, field: str, label: str) -> datetime:
    if not isinstance(value, str):
        raise ContractError(f"{label}.{field} must be an ISO-8601 timestamp string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ContractError(f"{label}.{field} is not a valid ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise ContractError(f"{label}.{field} must include a timezone")
    return parsed


def validate_dataset_manifest(record: Mapping[str, Any]) -> None:
    """Validate minimum manifest requirements and provenance safety."""
    label = "dataset_manifest"
    _required(
        record,
        (
            "schema_version", "dataset_id", "version", "domain", "geography",
            "target_name", "source", "frequency", "timezone", "unit",
            "availability_policy", "extraction", "integrity",
            "transformations", "quality_status",
        ),
        label,
    )
    if record["schema_version"] != "1.0.0":
        raise ContractError(f"{label}.schema_version must be 1.0.0")
    source = record["source"]
    if not isinstance(source, Mapping):
        raise ContractError(f"{label}.source must be an object")
    _required(source, ("name", "licence_status"), f"{label}.source")
    if source["licence_status"] not in {
        "verified_permitted", "verified_restricted", "unknown", "not_applicable"
    }:
        raise ContractError(f"{label}.source.licence_status is invalid")
    integrity = record["integrity"]
    if not isinstance(integrity, Mapping):
        raise ContractError(f"{label}.integrity must be an object")
    _required(integrity, ("raw_sha256",), f"{label}.integrity")
    if not re.fullmatch(r"[a-fA-F0-9]{64}", str(integrity["raw_sha256"])):
        raise ContractError(f"{label}.integrity.raw_sha256 must be a 64-character SHA-256 hex digest")
    if record.get("is_proxy") is True and not record.get("proxy_for"):
        raise ContractError(f"{label} proxy datasets must declare proxy_for")
    if record["quality_status"] not in {"accepted", "review_required", "rejected"}:
        raise ContractError(f"{label}.quality_status is invalid")
    if record["quality_status"] == "accepted":
        if not source.get("url") or source["licence_status"] != "verified_permitted":
            raise ContractError(
                f"{label} accepted datasets require a source URL and verified_permitted licence"
            )


def validate_observation(record: Mapping[str, Any]) -> None:
    """Validate point-in-time availability and missing-value semantics."""
    label = "observation"
    _required(
        record,
        (
            "dataset_id", "dataset_version", "observation_time", "available_at",
            "retrieved_at", "value", "unit", "source_url", "quality_status",
        ),
        label,
    )
    observation_time = _timestamp(record["observation_time"], "observation_time", label)
    available_at = _timestamp(record["available_at"], "available_at", label)
    retrieved_at = _timestamp(record["retrieved_at"], "retrieved_at", label)
    if available_at < observation_time:
        raise ContractError(
            "observation.available_at cannot precede observation_time; "
            "use the actual availability timestamp or document a valid event-time policy"
        )
    if retrieved_at < available_at:
        raise ContractError("observation.retrieved_at cannot precede available_at")
    published_at = record.get("published_at")
    if published_at is not None:
        published = _timestamp(published_at, "published_at", label)
        if available_at < published:
            raise ContractError("observation.available_at cannot precede published_at")
    if record["quality_status"] == "missing":
        if record["value"] is not None or not record.get("missing_reason"):
            raise ContractError("missing observations require value=null and a missing_reason")
    elif record["value"] is None:
        raise ContractError("non-missing observations must contain a numeric value")
    if record["quality_status"] not in {"accepted", "review_required", "rejected", "missing"}:
        raise ContractError("observation.quality_status is invalid")


def validate_experiment_record(record: Mapping[str, Any]) -> None:
    """Validate experiment identity, dataset lineage, and chronological cut points."""
    label = "experiment_record"
    _required(
        record,
        (
            "schema_version", "experiment_id", "created_at", "hypothesis",
            "research_track", "target", "datasets", "features", "model",
            "evaluation", "runtime", "results", "status",
        ),
        label,
    )
    if record["schema_version"] != "1.0.0":
        raise ContractError(f"{label}.schema_version must be 1.0.0")
    _timestamp(record["created_at"], "created_at", label)
    if not isinstance(record["datasets"], list) or not record["datasets"]:
        raise ContractError(f"{label}.datasets must be a non-empty list")
    for index, dataset in enumerate(record["datasets"]):
        _required(dataset, ("dataset_id", "version", "raw_sha256"), f"{label}.datasets[{index}]")
        if not re.fullmatch(r"[a-fA-F0-9]{64}", str(dataset["raw_sha256"])):
            raise ContractError(f"{label}.datasets[{index}].raw_sha256 is invalid")
    evaluation = record["evaluation"]
    _required(evaluation, ("protocol", "cut_points", "metrics"), f"{label}.evaluation")
    if evaluation["protocol"] not in {"expanding_window", "rolling_origin"}:
        raise ContractError(f"{label}.evaluation.protocol must be chronological")
    cut_points = evaluation["cut_points"]
    if not isinstance(cut_points, list) or not cut_points:
        raise ContractError(f"{label}.evaluation.cut_points must be non-empty")
    parsed = [_timestamp(point, f"cut_points[{i}]", label) for i, point in enumerate(cut_points)]
    if parsed != sorted(parsed) or len(set(parsed)) != len(parsed):
        raise ContractError(f"{label}.evaluation.cut_points must be unique and chronological")
    runtime = record["runtime"]
    _required(runtime, ("code_commit", "python_version", "dependencies"), f"{label}.runtime")


def validate_forecast_record(record: Mapping[str, Any]) -> None:
    """Ensure forecast cutoffs precede the forecast origin and target."""
    label = "forecast_record"
    _required(
        record,
        (
            "forecast_id", "target_id", "unit", "forecast_origin", "target_timestamp",
            "horizon", "model_id", "model_version", "experiment_id",
            "training_data_cutoff", "feature_data_cutoff", "prediction",
            "generated_at", "status",
        ),
        label,
    )
    origin = _timestamp(record["forecast_origin"], "forecast_origin", label)
    target = _timestamp(record["target_timestamp"], "target_timestamp", label)
    training_cutoff = _timestamp(record["training_data_cutoff"], "training_data_cutoff", label)
    feature_cutoff = _timestamp(record["feature_data_cutoff"], "feature_data_cutoff", label)
    _timestamp(record["generated_at"], "generated_at", label)
    if training_cutoff > origin:
        raise ContractError("forecast.training_data_cutoff cannot exceed forecast_origin")
    if feature_cutoff > origin:
        raise ContractError("forecast.feature_data_cutoff cannot exceed forecast_origin")
    if target <= origin:
        raise ContractError("forecast.target_timestamp must be later than forecast_origin")
    if record["status"] not in {"research_only", "review_required", "approved_for_external_use"}:
        raise ContractError("forecast.status is invalid")
