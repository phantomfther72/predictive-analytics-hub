"""Research-informed, leakage-aware XAU/USD daily forecasting experiment v0.2."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FRED_SERIES: dict[str, dict[str, str]] = {
    "DTWEXBGS": {"name": "Nominal Broad U.S. Dollar Index", "unit": "Index Jan 2006=100", "source": "Board of Governors of the Federal Reserve System (US)", "url": "https://fred.stlouisfed.org/series/DTWEXBGS", "feature": "broad_usd_log_return", "transform": "log_return"},
    "DFII10": {"name": "10-Year Treasury Inflation-Indexed Yield", "unit": "Percent per annum", "source": "Board of Governors of the Federal Reserve System (US)", "url": "https://fred.stlouisfed.org/series/DFII10", "feature": "real_yield_change_pp", "transform": "difference"},
    "T10YIE": {"name": "10-Year Breakeven Inflation Rate", "unit": "Percent", "source": "Federal Reserve Bank of St. Louis (FRED); derived from DGS10 and DFII10", "url": "https://fred.stlouisfed.org/series/T10YIE", "feature": "breakeven_inflation_change_pp", "transform": "difference"},
    "DEXSFUS": {"name": "South African Rand to U.S. Dollar Spot Exchange Rate", "unit": "Rand per U.S. dollar", "source": "Board of Governors of the Federal Reserve System (US)", "url": "https://fred.stlouisfed.org/series/DEXSFUS", "feature": "nad_usd_proxy_log_return", "transform": "log_return"},
    "DCOILWTICO": {"name": "Crude Oil Prices: WTI - Cushing, Oklahoma", "unit": "U.S. dollars per barrel", "source": "U.S. Energy Information Administration", "url": "https://fred.stlouisfed.org/series/DCOILWTICO", "feature": "wti_log_return", "transform": "log_return"},
}
TECH_FEATURES = [
    "return_lag_1", "return_lag_2", "return_lag_3", "return_lag_5", "return_lag_10",
    "momentum_3", "momentum_5", "momentum_10", "volatility_5", "volatility_10",
    "volatility_20", "range_pct", "body_pct", "close_location", "atr14_pct",
    "weekday_sin", "weekday_cos",
]
MACRO_FEATURES = [
    "broad_usd_log_return", "real_yield_change_pp",
    "breakeven_inflation_change_pp", "nad_usd_proxy_log_return", "wti_log_return",
]


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, allow_nan=False)
        handle.write("\n")


def load_xau_ohlcv(path: str | Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"XAU/USD input file not found: {source}")
    raw = pd.read_csv(source)
    required = ["date", "open", "high", "low", "close"]
    missing = [column for column in required if column not in raw.columns]
    if missing:
        raise ValueError(f"XAU/USD CSV is missing required columns: {missing}")
    frame = raw[required].copy()
    frame["timestamp"] = pd.to_datetime(frame.pop("date"), errors="coerce", utc=True)
    for column in ["open", "high", "low", "close"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    invalid = frame["timestamp"].isna()
    for column in ["open", "high", "low", "close"]:
        invalid |= ~np.isfinite(frame[column].to_numpy(dtype=float))
    if invalid.any():
        raise ValueError(f"XAU/USD input contains {int(invalid.sum())} invalid OHLC rows")
    if frame["timestamp"].duplicated().any():
        raise ValueError("Duplicate XAU/USD timestamps are not allowed")
    if (frame[["open", "high", "low", "close"]] <= 0).any().any():
        raise ValueError("OHLC values must be positive")
    violation = (
        (frame["high"] < frame[["open", "low", "close"]].max(axis=1))
        | (frame["low"] > frame[["open", "high", "close"]].min(axis=1))
    )
    if violation.any():
        raise ValueError(f"Found {int(violation.sum())} invalid OHLC relationships")
    frame = frame.sort_values("timestamp").reset_index(drop=True)
    gap_days = frame["timestamp"].diff().dt.total_seconds().div(86400)
    long_gaps = frame.loc[gap_days > 7, ["timestamp"]].copy()
    long_gap_records = []
    for row_index in long_gaps.index:
        previous_date = frame.loc[row_index - 1, "timestamp"]
        current_date = frame.loc[row_index, "timestamp"]
        long_gap_records.append({
            "from": previous_date.date().isoformat(),
            "to": current_date.date().isoformat(),
            "calendar_days": int((current_date - previous_date).total_seconds() // 86400),
        })
    file_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    quality = {
        "source_file": str(source),
        "source_sha256": file_hash,
        "rows": int(len(frame)),
        "start_date": frame["timestamp"].iloc[0].date().isoformat(),
        "end_date": frame["timestamp"].iloc[-1].date().isoformat(),
        "invalid_rows": 0,
        "duplicate_timestamps": 0,
        "ohlc_relationship_violations": 0,
        "observation_gap_days": {
            "median": float(gap_days.dropna().median()),
            "maximum": float(gap_days.dropna().max()),
            "over_7_days": int((gap_days > 7).sum()),
        },
        "gaps_over_7_calendar_days": long_gap_records,
        "policy": "No price interpolation, imputation, or fabricated bars. Targets immediately following gaps over seven calendar days are excluded; rolling features remain unavailable until their lookback window is clean.",
    }
    return frame, quality


def _download_fred_csv_bytes(series_id: str, *, timeout: int = 45, attempts: int = 3) -> tuple[bytes, int]:
    if series_id not in FRED_SERIES:
        raise ValueError(f"Unsupported FRED series: {series_id}")
    if attempts < 1:
        raise ValueError("attempts must be at least one")
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    request = urllib.request.Request(url, headers={"User-Agent": "PredictivePulse-Research/0.2 (research use)"})
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                content = response.read()
            if not content:
                raise RuntimeError(f"FRED returned an empty CSV for {series_id}")
            return content, attempt
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code != 429 and exc.code < 500:
                raise RuntimeError(f"FRED rejected series {series_id} with HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError, RuntimeError) as exc:
            last_error = exc
        if attempt < attempts:
            time.sleep(min(2 ** attempt, 8))
    error_type = type(last_error).__name__ if last_error else "UnknownError"
    raise RuntimeError(f"Could not download FRED series {series_id} after {attempts} attempts ({error_type})") from None


def _parse_fred_csv_bytes(series_id: str, content: bytes) -> tuple[pd.DataFrame, list[str], int]:
    raw = pd.read_csv(io.BytesIO(content))
    if raw.shape[1] < 2:
        raise ValueError(f"Unexpected FRED CSV schema for {series_id}")
    date_column = raw.columns[0]
    value_column = series_id if series_id in raw.columns else raw.columns[1]
    result = pd.DataFrame({
        "timestamp": pd.to_datetime(raw[date_column], errors="coerce", utc=True),
        "value": pd.to_numeric(raw[value_column], errors="coerce"),
    })
    result = result.dropna(subset=["timestamp", "value"]).sort_values("timestamp")
    result = result.drop_duplicates(subset="timestamp", keep="last").reset_index(drop=True)
    if result.empty:
        raise ValueError(f"FRED series {series_id} returned no numeric observations")
    return result, [str(column) for column in raw.columns], int(len(raw))


def fetch_fred_series(series_id: str, timeout: int = 45) -> pd.DataFrame:
    content, _ = _download_fred_csv_bytes(series_id, timeout=timeout)
    result, _, _ = _parse_fred_csv_bytes(series_id, content)
    return result


def download_fred_macro(output_dir: str | Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    output = Path(output_dir)
    raw_dir = output / "raw_fred"
    raw_dir.mkdir(parents=True, exist_ok=True)
    merged: pd.DataFrame | None = None
    manifest: dict[str, Any] = {
        "provider": "Federal Reserve Bank of St. Louis FRED; original data providers vary by series",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "retrieval_method": "FRED graph CSV endpoint; original response bytes preserved",
        "retry_policy": {"maximum_attempts_per_series": 3, "backoff_seconds": [2, 4]},
        "series": {},
        "vintage_caveat": "Current FRED downloads may contain revised historical observations; this is not an ALFRED real-time-vintage reconstruction.",
        "usage_note": "Review source-series notes and copyright/usage conditions before redistribution. Raw downloads are not committed to the public repository by this experiment.",
    }
    for series_id, metadata in FRED_SERIES.items():
        content, attempts_used = _download_fred_csv_bytes(series_id)
        result, headers, raw_rows = _parse_fred_csv_bytes(series_id, content)
        raw_path = raw_dir / f"{series_id}.csv"
        raw_path.write_bytes(content)
        digest = hashlib.sha256(content).hexdigest()
        if merged is None:
            merged = result.rename(columns={"value": series_id})
        else:
            merged = merged.merge(result.rename(columns={"value": series_id}), on="timestamp", how="outer")
        manifest["series"][series_id] = {
            **metadata,
            "download_url": f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}",
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
            "raw_file": f"raw_fred/{series_id}.csv",
            "sha256": digest,
            "bytes": int(len(content)),
            "csv_headers": headers,
            "raw_rows": raw_rows,
            "numeric_observations": int(len(result)),
            "attempts_used": attempts_used,
            "start_date": result["timestamp"].min().date().isoformat(),
            "end_date": result["timestamp"].max().date().isoformat(),
        }
    if merged is None:
        raise RuntimeError("No FRED series were downloaded")
    merged = merged.sort_values("timestamp").reset_index(drop=True)
    merged["timestamp"] = merged["timestamp"].dt.strftime("%Y-%m-%d")
    merged.to_csv(output / "fred_macro_merged.csv", index=False)
    _write_json(output / "fred_manifest.json", manifest)
    merged["timestamp"] = pd.to_datetime(merged["timestamp"], utc=True)
    return merged, manifest


def load_macro_csv(path: str | Path) -> pd.DataFrame:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"Macro CSV not found: {source}")
    frame = pd.read_csv(source)
    date_column = "timestamp" if "timestamp" in frame.columns else "date" if "date" in frame.columns else None
    if date_column is None:
        raise ValueError("Macro CSV requires a 'date' or 'timestamp' column")
    missing = [series for series in FRED_SERIES if series not in frame.columns]
    if missing:
        raise ValueError(f"Macro CSV is missing FRED columns: {missing}")
    frame["timestamp"] = pd.to_datetime(frame[date_column], errors="coerce", utc=True)
    if frame["timestamp"].isna().any():
        raise ValueError("Macro CSV contains invalid timestamps")
    for series in FRED_SERIES:
        frame[series] = pd.to_numeric(frame[series], errors="coerce")
    return frame[["timestamp", *FRED_SERIES.keys()]].sort_values("timestamp").drop_duplicates("timestamp").reset_index(drop=True)


def build_technical_features(frame: pd.DataFrame) -> pd.DataFrame:
    data = frame.copy()
    close = data["close"].astype(float)
    previous_close = close.shift(1)
    gaps = data["timestamp"].diff().dt.total_seconds().div(86400)
    log_return = np.log(close).diff()
    log_return = log_return.where(gaps.le(7) | gaps.isna())
    features = pd.DataFrame(index=data.index)
    for lag in [1, 2, 3, 5, 10]:
        features[f"return_lag_{lag}"] = log_return.shift(lag)
    for window in [3, 5, 10]:
        features[f"momentum_{window}"] = np.log(close / close.shift(window)).shift(1)
    for window in [5, 10, 20]:
        features[f"volatility_{window}"] = log_return.rolling(window).std().shift(1)
    daily_range = (data["high"] - data["low"]) / close
    candle_body = (data["close"] - data["open"]) / data["open"]
    candle_width = (data["high"] - data["low"]).replace(0, np.nan)
    close_location = (data["close"] - data["low"]) / candle_width
    true_range = pd.concat([
        data["high"] - data["low"],
        (data["high"] - previous_close).abs(),
        (data["low"] - previous_close).abs(),
    ], axis=1).max(axis=1)
    atr14_pct = true_range.rolling(14).mean() / close
    features["range_pct"] = daily_range.shift(1)
    features["body_pct"] = candle_body.shift(1)
    features["close_location"] = close_location.shift(1)
    features["atr14_pct"] = atr14_pct.shift(1)
    weekday_angle = 2.0 * np.pi * data["timestamp"].dt.dayofweek / 7.0
    features["weekday_sin"] = np.sin(weekday_angle)
    features["weekday_cos"] = np.cos(weekday_angle)
    return features[TECH_FEATURES]


def build_macro_features(gold: pd.DataFrame, macro: pd.DataFrame, max_age_days: int = 7) -> tuple[pd.DataFrame, dict[str, Any]]:
    if max_age_days < 1:
        raise ValueError("max_age_days must be positive")
    macro_data = macro.copy().sort_values("timestamp").reset_index(drop=True)
    macro_features: dict[str, pd.Series] = {}
    source_stats: dict[str, Any] = {}
    for series_id, metadata in FRED_SERIES.items():
        values = pd.to_numeric(macro_data[series_id], errors="coerce")
        transformed = np.log(values.where(values > 0)).diff() if metadata["transform"] == "log_return" else values.diff()
        feature_name = metadata["feature"]
        macro_features[feature_name] = transformed
        source_stats[series_id] = {
            "feature": feature_name,
            "available_observations": int(values.notna().sum()),
            "units": metadata["unit"],
            "transform": metadata["transform"],
        }
    gold_dates = gold["timestamp"].reset_index(drop=True)
    previous_gold_date = gold_dates.shift(1)
    cutoff = previous_gold_date - pd.Timedelta(days=1)
    left = pd.DataFrame({"row_id": np.arange(len(gold)), "feature_cutoff": cutoff})
    valid_left = left.dropna(subset=["feature_cutoff"]).sort_values("feature_cutoff")
    aligned = pd.DataFrame(index=np.arange(len(gold)))
    age_columns: list[str] = []
    for feature_name, transformed in macro_features.items():
        series = pd.DataFrame({
            "macro_date": macro_data["timestamp"],
            feature_name: transformed.to_numpy(dtype=float),
        }).dropna(subset=["macro_date", feature_name]).sort_values("macro_date")
        if series.empty or valid_left.empty:
            aligned[feature_name] = np.nan
            continue
        joined = pd.merge_asof(
            valid_left, series, left_on="feature_cutoff", right_on="macro_date",
            direction="backward", tolerance=pd.Timedelta(days=max_age_days),
        )
        values = pd.Series(np.nan, index=np.arange(len(gold)), dtype=float)
        values.loc[joined["row_id"].to_numpy(dtype=int)] = joined[feature_name].to_numpy(dtype=float)
        aligned[feature_name] = values
        age_name = f"age_days_{feature_name}"
        ages = pd.Series(np.nan, index=np.arange(len(gold)), dtype=float)
        age_values = (joined["feature_cutoff"] - joined["macro_date"]).dt.total_seconds().div(86400)
        ages.loc[joined["row_id"].to_numpy(dtype=int)] = age_values.to_numpy(dtype=float)
        aligned[age_name] = ages
        age_columns.append(age_name)
    aligned["macro_max_age_days"] = aligned[age_columns].max(axis=1) if age_columns else np.nan
    aligned = aligned.drop(columns=[column for column in age_columns if column in aligned.columns])
    aligned.index = gold.index
    diagnostics = {
        "macro_max_age_days": max_age_days,
        "cutoff_rule": "latest macro observation dated no later than one calendar day before the previous observed XAU/USD bar",
        "lookahead_policy": "No same-day macro value is used for a gold target. Each series is independently backward-as-of joined with a seven-calendar-day maximum age by default.",
        "source_series": source_stats,
        "rows_with_all_macro_features": int(aligned[MACRO_FEATURES].notna().all(axis=1).sum()),
        "rows_total": int(len(aligned)),
    }
    return aligned, diagnostics


def _metrics(actual_return: np.ndarray, predicted_return: np.ndarray, previous_close: np.ndarray, actual_close: np.ndarray) -> dict[str, float]:
    predicted_close = previous_close * np.exp(predicted_return)
    price_error = predicted_close - actual_close
    denominator = np.abs(predicted_close) + np.abs(actual_close)
    smape = np.divide(200.0 * np.abs(price_error), denominator, out=np.zeros_like(price_error, dtype=float), where=denominator != 0)
    return {
        "mae_price_usd_per_oz": float(np.mean(np.abs(price_error))),
        "rmse_price_usd_per_oz": float(math.sqrt(np.mean(np.square(price_error)))),
        "smape_price_pct": float(np.mean(smape)),
        "mae_log_return_bps": float(np.mean(np.abs(predicted_return - actual_return)) * 10000.0),
        "directional_accuracy_pct": float(np.mean(np.sign(predicted_return) == np.sign(actual_return)) * 100.0),
        "observations": int(len(actual_return)),
    }


def run_walk_forward(
    gold: pd.DataFrame,
    macro_features: pd.DataFrame | None = None,
    test_fraction: float = 0.20,
    min_train_size: int = 1200,
    ridge_alpha: float = 10.0,
) -> tuple[dict[str, Any], pd.DataFrame, pd.DataFrame]:
    if not 0.05 <= test_fraction <= 0.50:
        raise ValueError("test_fraction must be between 0.05 and 0.50")
    if min_train_size < 100:
        raise ValueError("min_train_size must be at least 100")
    if ridge_alpha <= 0:
        raise ValueError("ridge_alpha must be positive")
    technical = build_technical_features(gold)
    data = pd.concat([gold.copy().reset_index(drop=True), technical.reset_index(drop=True)], axis=1)
    macro_enabled = macro_features is not None
    if macro_enabled:
        data = pd.concat([data, macro_features.reset_index(drop=True)[MACRO_FEATURES]], axis=1)
    gaps = data["timestamp"].diff().dt.total_seconds().div(86400)
    data["target_log_return"] = np.log(data["close"] / data["close"].shift(1))
    data["previous_close"] = data["close"].shift(1)
    data["valid_session_step"] = gaps.le(7) | gaps.isna()
    required = [*TECH_FEATURES, "target_log_return", "previous_close"]
    if macro_enabled:
        required.extend(MACRO_FEATURES)
    prepared = data.loc[data["valid_session_step"]].dropna(subset=required).reset_index(drop=True)
    if len(prepared) <= min_train_size:
        raise ValueError(f"Only {len(prepared)} complete observations remain; need more than min_train_size={min_train_size}.")
    values = prepared["target_log_return"].to_numpy(dtype=float)
    actual_close = prepared["close"].to_numpy(dtype=float)
    previous_close = prepared["previous_close"].to_numpy(dtype=float)
    timestamps = prepared["timestamp"].reset_index(drop=True)
    tech_x = prepared[TECH_FEATURES].to_numpy(dtype=float)
    macro_x = prepared[[*TECH_FEATURES, *MACRO_FEATURES]].to_numpy(dtype=float) if macro_enabled else None
    test_start = max(min_train_size, int(math.floor(len(prepared) * (1.0 - test_fraction))))
    if test_start >= len(prepared):
        raise ValueError("No test observations remain after the chronological split")
    names = ["zero_return_persistence", "historical_mean_drift", "ridge_technical"]
    if macro_enabled:
        names.append("ridge_research_macro")
    prediction_records: list[dict[str, Any]] = []
    importance: dict[str, list[float]] = {}
    for index in range(test_start, len(prepared)):
        history = values[:index]
        predictions: dict[str, float] = {
            "zero_return_persistence": 0.0,
            "historical_mean_drift": float(np.mean(history)),
        }
        tech_model = Pipeline([("scale", StandardScaler()), ("ridge", Ridge(alpha=ridge_alpha))])
        tech_model.fit(tech_x[:index], history)
        predictions["ridge_technical"] = float(tech_model.predict(tech_x[index:index + 1])[0])
        for feature_name, coefficient in zip(TECH_FEATURES, tech_model.named_steps["ridge"].coef_):
            importance.setdefault(f"technical::{feature_name}", []).append(float(coefficient))
        if macro_enabled and macro_x is not None:
            macro_model = Pipeline([("scale", StandardScaler()), ("ridge", Ridge(alpha=ridge_alpha))])
            macro_model.fit(macro_x[:index], history)
            predictions["ridge_research_macro"] = float(macro_model.predict(macro_x[index:index + 1])[0])
            for feature_name, coefficient in zip([*TECH_FEATURES, *MACRO_FEATURES], macro_model.named_steps["ridge"].coef_):
                importance.setdefault(f"macro_model::{feature_name}", []).append(float(coefficient))
        target_date = timestamps.iloc[index]
        for model_name, forecast_return in predictions.items():
            prediction_records.append({
                "timestamp": target_date.isoformat(),
                "actual_close": float(actual_close[index]),
                "previous_close": float(previous_close[index]),
                "actual_log_return": float(values[index]),
                "model": model_name,
                "predicted_log_return": float(forecast_return),
                "predicted_close": float(previous_close[index] * np.exp(forecast_return)),
                "error_log_return": float(forecast_return - values[index]),
            })
    predictions = pd.DataFrame(prediction_records)
    overall: dict[str, Any] = {}
    by_period: dict[str, Any] = {}
    for model_name in names:
        model_rows = predictions.loc[predictions["model"] == model_name].copy()
        overall[model_name] = _metrics(
            model_rows["actual_log_return"].to_numpy(), model_rows["predicted_log_return"].to_numpy(),
            model_rows["previous_close"].to_numpy(), model_rows["actual_close"].to_numpy(),
        )
        model_rows["period"] = pd.to_datetime(model_rows["timestamp"], utc=True).dt.strftime("%Y")
        by_period[model_name] = {}
        for period, group in model_rows.groupby("period", sort=True):
            by_period[model_name][str(period)] = _metrics(
                group["actual_log_return"].to_numpy(), group["predicted_log_return"].to_numpy(),
                group["previous_close"].to_numpy(), group["actual_close"].to_numpy(),
            )
    sensitivity_records = []
    for feature_name, coefficients in importance.items():
        coefficient_array = np.asarray(coefficients, dtype=float)
        sensitivity_records.append({
            "model_feature": feature_name,
            "mean_standardized_coefficient": float(np.mean(coefficient_array)),
            "mean_absolute_standardized_coefficient": float(np.mean(np.abs(coefficient_array))),
            "refits": int(len(coefficient_array)),
            "interpretation": "Predictive association/sensitivity only; not causal importance.",
        })
    sensitivity = pd.DataFrame(sensitivity_records).sort_values("mean_absolute_standardized_coefficient", ascending=False) if sensitivity_records else pd.DataFrame()
    report = {
        "experiment_id": "xauusd_research_v0_2",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "protocol": "expanding_window_one_step_ahead_walk_forward",
        "target": "next_observed_XAUUSD_log_return",
        "forecast_horizon": "one next observed gold bar; targets immediately following >7-calendar-day gaps excluded",
        "total_raw_observations": int(len(gold)),
        "complete_model_observations": int(len(prepared)),
        "excluded_gap_or_incomplete_observations": int(len(data) - len(prepared)),
        "initial_training_observations": int(test_start),
        "test_observations": int(len(prepared) - test_start),
        "test_start_timestamp": timestamps.iloc[test_start].isoformat(),
        "test_end_timestamp": timestamps.iloc[-1].isoformat(),
        "test_fraction_requested": float(test_fraction),
        "ridge_alpha": float(ridge_alpha),
        "technical_features": TECH_FEATURES,
        "macro_features": MACRO_FEATURES if macro_enabled else [],
        "macro_model_status": "run" if macro_enabled else "blocked_no_historical_macro_input",
        "models": overall,
        "metrics_by_calendar_year": by_period,
        "interpretation_warning": "Exploratory research only. Lowest error in one historical window is not evidence of a stable trading edge. Coefficients are associations, not causal effects. This is not a live feed.",
    }
    return report, predictions, sensitivity


def write_report(output_dir: Path, report: dict[str, Any], quality: dict[str, Any], macro_diag: dict[str, Any] | None) -> None:
    lines = [
        "# XAU/USD Research-Informed Experiment v0.2", "",
        f"Generated: {report['created_at_utc']}", "",
        "## Research source and hypotheses", "",
        "PULSE/LAB Research Intelligence Scan, 25 November 2026, identified gold's sensitivity to U.S. inflation/Fed-rate expectations, broad U.S. dollar strength and Treasury yields. It also recommended testing NAD/USD exposure and fuel/oil-price interactions. The Namibia dollar is pegged one-to-one to the South African rand, so FRED's daily ZAR-per-USD series is used as a proxy, not a separately observed NAD/USD series.", "",
        "## Predictors tested", "",
        "Technical OHLC features: lagged log returns, 3/5/10-bar momentum, 5/10/20-bar realized volatility, intraday range, candle body, close location, ATR(14) percentage, and weekday seasonality. Volume is excluded because its semantics in the supplied file are unverified.", "",
        "Research macro features: broad USD index return, 10-year real-yield change, 10-year breakeven-inflation change, ZAR-per-USD return as an NAD/USD proxy, and WTI return.", "",
        "The broad USD series is not ICE DXY. Monthly Namibian mining indicators are excluded because their frequency and publication dates require a separate release-aware design.", "",
        "## Method", "",
        "Predict next observed XAU/USD log return using an expanding-window, one-step-ahead walk-forward protocol. Compare zero-return persistence, historical-mean drift and Ridge regression. No random split or price imputation is used.", "",
        "Macro observations are aligned with a backward as-of join. For each target date, the cutoff is one calendar day before the previous gold bar date, with a seven-calendar-day maximum observation age.", "",
        "## Run outcome", "",
        f"- Macro model status: **{report['macro_model_status']}**",
        f"- Raw gold rows: {report['total_raw_observations']}",
        f"- Complete modelling rows: {report['complete_model_observations']}",
        f"- Test period: {report['test_start_timestamp']} to {report['test_end_timestamp']}",
        f"- Test observations: {report['test_observations']}", "",
        "| Model | Price MAE (USD/oz) | Price RMSE (USD/oz) | sMAPE | Return MAE (bps) | Direction accuracy |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for model, metrics in report["models"].items():
        lines.append(f"| {model} | {metrics['mae_price_usd_per_oz']:.4f} | {metrics['rmse_price_usd_per_oz']:.4f} | {metrics['smape_price_pct']:.4f}% | {metrics['mae_log_return_bps']:.4f} | {metrics['directional_accuracy_pct']:.2f}% |")
    lines.extend([
        "", "## Data quality", "",
        f"- Gold source rows: {quality['rows']}",
        f"- Gold dates: {quality['start_date']} to {quality['end_date']}",
        f"- Source gaps over seven calendar days: {quality['observation_gap_days']['over_7_days']}",
        f"- Gap details: {json.dumps(quality.get('gaps_over_7_calendar_days', []))}",
        "- No interpolation or imputation is applied.", "",
        "## Limitations", "",
        "- Original XAU/USD vendor, session timezone and redistribution licence remain unverified.",
        "- The gold series ends on 2026-01-30 and is not a current market feed.",
        "- FRED data may be revised; this is not an ALFRED real-time-vintage reconstruction.",
        "- Broad USD is not ICE DXY; ZAR/USD is an NAD/USD proxy; WTI is not Brent or Namibian pump prices.",
        "- This assesses next-observed-bar statistical prediction, not trading profitability after transaction costs.", "",
        "## Macro alignment diagnostics", "",
        json.dumps(macro_diag, indent=2) if macro_diag else "No historical macro data supplied.", "",
        "Reproduction command: python -m pulse_ml.xauusd_research_experiment --input data/private/xau_usd_ohlcv_daily.csv --output-dir artifacts/xauusd_research_v0_2 --download-fred", "",
    ])
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "experiment_report.md").write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the Predictive Pulse XAU/USD research-informed experiment v0.2")
    parser.add_argument("--input", required=True, help="XAU/USD daily OHLCV CSV")
    parser.add_argument("--output-dir", default="artifacts/xauusd_research_v0_2")
    parser.add_argument("--macro-input", help="Optional merged FRED CSV")
    parser.add_argument("--download-fred", action="store_true", help="Download five research-scan macro series from FRED")
    parser.add_argument("--test-fraction", type=float, default=0.20)
    parser.add_argument("--min-train-size", type=int, default=1200)
    parser.add_argument("--ridge-alpha", type=float, default=10.0)
    args = parser.parse_args(argv)
    output_dir = Path(args.output_dir)
    try:
        gold, quality = load_xau_ohlcv(args.input)
        macro = None
        macro_diag = None
        macro_manifest = None
        if args.download_fred and args.macro_input:
            raise ValueError("Use either --download-fred or --macro-input, not both")
        if args.download_fred:
            macro, macro_manifest = download_fred_macro(output_dir)
        elif args.macro_input:
            macro = load_macro_csv(args.macro_input)
        aligned_macro = build_macro_features(gold, macro)[0] if macro is not None else None
        if macro is not None:
            _, macro_diag = build_macro_features(gold, macro)
        report, predictions, sensitivity = run_walk_forward(
            gold, macro_features=aligned_macro, test_fraction=args.test_fraction,
            min_train_size=args.min_train_size, ridge_alpha=args.ridge_alpha,
        )
        quality["macro_data_supplied"] = macro is not None
        quality["macro_manifest"] = macro_manifest
        _write_json(output_dir / "data_quality.json", quality)
        _write_json(output_dir / "metrics.json", report)
        predictions.to_csv(output_dir / "predictions.csv", index=False)
        sensitivity.to_csv(output_dir / "feature_sensitivity.csv", index=False)
        write_report(output_dir, report, quality, macro_diag)
        print(json.dumps({
            "status": "completed", "experiment_id": report["experiment_id"],
            "macro_model_status": report["macro_model_status"],
            "test_observations": report["test_observations"], "metrics": report["models"],
            "output_dir": str(output_dir),
        }, indent=2))
        return 0
    except (FileNotFoundError, ValueError, OSError, RuntimeError, pd.errors.ParserError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
