"""Command-line tools for leakage-aware time-series experiments."""

from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from pulse_ml import __version__


def load_series(
    input_path: str | Path,
    date_col: str,
    target_col: str,
    min_observations: int = 25,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load and strictly validate one numeric time series.

    Invalid rows and duplicate timestamps are rejected rather than silently
    dropped, imputed, or aggregated.
    """
    path = Path(input_path)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Input CSV does not exist: {path}")

    try:
        raw = pd.read_csv(path)
    except pd.errors.EmptyDataError as exc:
        raise ValueError("The input CSV is empty.") from exc

    missing_columns = [name for name in (date_col, target_col) if name not in raw.columns]
    if missing_columns:
        raise ValueError(
            "Missing required column(s): "
            + ", ".join(missing_columns)
            + f". Available columns: {', '.join(map(str, raw.columns))}"
        )

    timestamps = pd.to_datetime(raw[date_col], errors="coerce", utc=True)
    values = pd.to_numeric(raw[target_col], errors="coerce")
    finite_values = np.isfinite(values.to_numpy(dtype=float, na_value=np.nan))
    invalid_mask = timestamps.isna().to_numpy() | values.isna().to_numpy() | ~finite_values

    if invalid_mask.any():
        bad_rows = (np.flatnonzero(invalid_mask) + 2).tolist()
        preview = ", ".join(map(str, bad_rows[:10]))
        suffix = "..." if len(bad_rows) > 10 else ""
        raise ValueError(
            f"Found {int(invalid_mask.sum())} row(s) with invalid dates or "
            f"non-finite target values. CSV row number(s): {preview}{suffix}. "
            "Correct the source or document a separate cleaning step."
        )

    frame = pd.DataFrame(
        {
            "timestamp": timestamps,
            "target": values.astype(float),
        }
    )

    duplicate_mask = frame["timestamp"].duplicated(keep=False)
    if duplicate_mask.any():
        duplicate_values = (
            frame.loc[duplicate_mask, "timestamp"]
            .dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            .drop_duplicates()
            .tolist()
        )
        raise ValueError(
            "Duplicate timestamps found: "
            + ", ".join(duplicate_values[:10])
            + ". Resolve duplicates explicitly before training."
        )

    frame = frame.sort_values("timestamp").reset_index(drop=True)
    if len(frame) < min_observations:
        raise ValueError(
            f"Only {len(frame)} valid observations found; "
            f"at least {min_observations} are required."
        )

    gaps = (
        frame["timestamp"]
        .diff()
        .dt.total_seconds()
        .div(86400)
        .dropna()
    )
    quality = {
        "input_file": str(path),
        "date_column": date_col,
        "target_column": target_col,
        "row_count": int(len(frame)),
        "invalid_rows": 0,
        "duplicate_timestamps": 0,
        "start_timestamp": frame["timestamp"].iloc[0].isoformat(),
        "end_timestamp": frame["timestamp"].iloc[-1].isoformat(),
        "timestamp_gap_days": {
            "minimum": float(gaps.min()) if not gaps.empty else None,
            "median": float(gaps.median()) if not gaps.empty else None,
            "maximum": float(gaps.max()) if not gaps.empty else None,
        },
        "note": (
            "Gap statistics are descriptive only. Market holidays, weekends, "
            "and source-specific publication schedules are not automatically "
            "treated as missing observations."
        ),
    }
    return frame, quality


def make_lagged_training_data(values: np.ndarray, lag: int) -> tuple[np.ndarray, np.ndarray]:
    """Convert a one-dimensional history into supervised lag rows."""
    if lag < 1:
        raise ValueError("lag must be at least 1")
    if len(values) <= lag:
        raise ValueError("Not enough observations to construct lagged training data")

    features = np.vstack(
        [values[index - lag : index][::-1] for index in range(lag, len(values))]
    )
    targets = values[lag:]
    return features, targets


def _metric_bundle(
    actual: np.ndarray,
    predicted: np.ndarray,
    previous_actual: np.ndarray,
) -> dict[str, float]:
    errors = predicted - actual
    absolute_errors = np.abs(errors)
    denominator = np.abs(actual) + np.abs(predicted)
    smape_values = np.divide(
        200.0 * absolute_errors,
        denominator,
        out=np.zeros_like(absolute_errors, dtype=float),
        where=denominator != 0,
    )
    direction_matches = np.sign(actual - previous_actual) == np.sign(
        predicted - previous_actual
    )

    return {
        "mae": float(np.mean(absolute_errors)),
        "rmse": float(math.sqrt(np.mean(np.square(errors)))),
        "smape_pct": float(np.mean(smape_values)),
        "directional_accuracy_pct": float(np.mean(direction_matches) * 100.0),
    }


def run_backtest(
    frame: pd.DataFrame,
    test_fraction: float = 0.20,
    min_train_size: int = 30,
    lag: int = 5,
    ridge_alpha: float = 1.0,
) -> tuple[dict[str, Any], pd.DataFrame]:
    """Run an expanding-window one-step-ahead walk-forward backtest."""
    if not 0.05 <= test_fraction <= 0.50:
        raise ValueError("test_fraction must be between 0.05 and 0.50")
    if min_train_size < lag + 10:
        raise ValueError("min_train_size must be at least lag + 10")
    if lag < 1:
        raise ValueError("lag must be at least 1")
    if ridge_alpha <= 0:
        raise ValueError("ridge_alpha must be greater than 0")

    values = frame["target"].to_numpy(dtype=float)
    timestamps = frame["timestamp"]
    test_start = max(min_train_size, int(math.floor(len(values) * (1.0 - test_fraction))))

    if test_start >= len(values):
        raise ValueError(
            f"No test observations remain: {len(values)} total rows and "
            f"test_start={test_start}. Reduce min_train_size or add data."
        )

    records: list[dict[str, Any]] = []
    model_predictions: dict[str, list[float]] = {
        "naive": [],
        "drift": [],
        "ridge_lags": [],
    }

    for index in range(test_start, len(values)):
        history = values[:index]
        previous_value = float(history[-1])

        # Persistence baseline: the next value equals the latest known value.
        naive_prediction = previous_value

        # Drift baseline: extend the mean historical one-step change by one step.
        mean_change = float(np.mean(np.diff(history))) if len(history) > 1 else 0.0
        drift_prediction = previous_value + mean_change

        # Refit using only observations strictly earlier than the target timestamp.
        x_train, y_train = make_lagged_training_data(history, lag)
        ridge_model = Pipeline(
            steps=[
                ("scale", StandardScaler()),
                ("ridge", Ridge(alpha=ridge_alpha)),
            ]
        )
        ridge_model.fit(x_train, y_train)
        x_next = history[-lag:][::-1].reshape(1, -1)
        ridge_prediction = float(ridge_model.predict(x_next)[0])

        predictions = {
            "naive": float(naive_prediction),
            "drift": float(drift_prediction),
            "ridge_lags": ridge_prediction,
        }

        actual = float(values[index])
        timestamp = timestamps.iloc[index].isoformat()
        for model_name, prediction in predictions.items():
            model_predictions[model_name].append(prediction)
            records.append(
                {
                    "timestamp": timestamp,
                    "actual": actual,
                    "model": model_name,
                    "prediction": prediction,
                    "error": prediction - actual,
                    "absolute_error": abs(prediction - actual),
                }
            )

    actual_test = values[test_start:]
    previous_test = values[test_start - 1 : -1]
    metrics = {
        model_name: _metric_bundle(
            actual_test,
            np.asarray(predictions, dtype=float),
            previous_test,
        )
        for model_name, predictions in model_predictions.items()
    }
    winner = min(metrics, key=lambda name: metrics[name]["mae"])

    report = {
        "protocol": "expanding_window_one_step_ahead_walk_forward",
        "total_observations": int(len(values)),
        "initial_training_observations": int(test_start),
        "test_observations": int(len(values) - test_start),
        "test_start_timestamp": timestamps.iloc[test_start].isoformat(),
        "test_end_timestamp": timestamps.iloc[-1].isoformat(),
        "lag": int(lag),
        "ridge_alpha": float(ridge_alpha),
        "test_fraction_requested": float(test_fraction),
        "models": metrics,
        "lowest_mae_model_in_this_test_window": winner,
        "interpretation_warning": (
            "The selected model is only the lowest-MAE model in this test window. "
            "Repeated tuning against this same window invalidates its use as an "
            "independent final evaluation."
        ),
    }
    return report, pd.DataFrame.from_records(records)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, allow_nan=False)
        handle.write("\n")


def command_validate(args: argparse.Namespace) -> int:
    frame, quality = load_series(
        args.input,
        args.date_col,
        args.target_col,
        min_observations=args.min_observations,
    )
    quality["target_minimum"] = float(frame["target"].min())
    quality["target_maximum"] = float(frame["target"].max())
    quality["target_mean"] = float(frame["target"].mean())
    print(json.dumps(quality, indent=2))
    return 0


def command_backtest(args: argparse.Namespace) -> int:
    frame, quality = load_series(
        args.input,
        args.date_col,
        args.target_col,
        min_observations=max(25, args.min_train_size + 1),
    )
    report, predictions = run_backtest(
        frame,
        test_fraction=args.test_fraction,
        min_train_size=args.min_train_size,
        lag=args.lag,
        ridge_alpha=args.ridge_alpha,
    )

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    metadata = {
        "experiment_id": output_dir.name,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "package_version": __version__,
        "input_file": str(Path(args.input)),
        "date_column": args.date_col,
        "target_column": args.target_col,
        "protocol": report["protocol"],
        "software": {
            "python": __import__("platform").python_version(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
        },
    }
    report["experiment"] = metadata
    report["run_settings"] = {
        "test_fraction": args.test_fraction,
        "min_train_size": args.min_train_size,
        "lag": args.lag,
        "ridge_alpha": args.ridge_alpha,
    }

    quality_path = output_dir / "data_quality.json"
    metrics_path = output_dir / "metrics.json"
    predictions_path = output_dir / "predictions.csv"

    _write_json(quality_path, quality)
    _write_json(metrics_path, report)
    predictions.to_csv(predictions_path, index=False)

    print(json.dumps(
        {
            "status": "completed",
            "experiment_dir": str(output_dir),
            "lowest_mae_model_in_this_test_window": report[
                "lowest_mae_model_in_this_test_window"
            ],
            "metrics_file": str(metrics_path),
            "predictions_file": str(predictions_path),
        },
        indent=2,
    ))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pulse-ml",
        description="Validate and evaluate Predictive Pulse time-series datasets.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser(
        "validate",
        help="Validate one timestamp/value CSV without training a model.",
    )
    validate_parser.add_argument("--input", required=True, help="Path to the input CSV.")
    validate_parser.add_argument("--date-col", default="date")
    validate_parser.add_argument("--target-col", default="value")
    validate_parser.add_argument("--min-observations", type=int, default=25)
    validate_parser.set_defaults(handler=command_validate)

    backtest_parser = subparsers.add_parser(
        "backtest",
        help="Run a leakage-aware expanding-window backtest.",
    )
    backtest_parser.add_argument("--input", required=True, help="Path to the input CSV.")
    backtest_parser.add_argument("--date-col", default="date")
    backtest_parser.add_argument("--target-col", default="value")
    backtest_parser.add_argument("--output-dir", default="artifacts/latest")
    backtest_parser.add_argument("--test-fraction", type=float, default=0.20)
    backtest_parser.add_argument("--min-train-size", type=int, default=30)
    backtest_parser.add_argument("--lag", type=int, default=5)
    backtest_parser.add_argument("--ridge-alpha", type=float, default=1.0)
    backtest_parser.set_defaults(handler=command_backtest)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return int(args.handler(args))
    except (FileNotFoundError, ValueError, OSError, pd.errors.ParserError) as exc:
        parser.exit(2, f"Error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
