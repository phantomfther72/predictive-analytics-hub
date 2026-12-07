from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd
import pytest

from pulse_ml import xauusd_research_experiment as experiment
from pulse_ml.xauusd_research_experiment import (
    FRED_SERIES,
    MACRO_FEATURES,
    build_macro_features,
    build_technical_features,
)


def sample_gold(n: int = 80) -> pd.DataFrame:
    dates = pd.bdate_range("2024-01-02", periods=n, tz="UTC")
    close = 2000 + np.arange(n, dtype=float) * 0.7 + np.sin(np.arange(n) / 4)
    open_ = close - np.cos(np.arange(n) / 5)
    high = np.maximum(open_, close) + 2.0
    low = np.minimum(open_, close) - 2.0
    return pd.DataFrame({"timestamp": dates, "open": open_, "high": high, "low": low, "close": close})


def sample_macro() -> pd.DataFrame:
    dates = pd.bdate_range("2023-12-01", periods=120, tz="UTC")
    frame = pd.DataFrame({"timestamp": dates})
    for index, series_id in enumerate(FRED_SERIES):
        frame[series_id] = 100 + index * 5 + np.arange(len(frame), dtype=float) * (0.01 + index * 0.002)
    return frame


def test_technical_features_are_lagged_and_complete_schema():
    features = build_technical_features(sample_gold())
    assert set(features.columns) >= {"return_lag_1", "volatility_20", "range_pct", "atr14_pct"}
    assert features.iloc[0].isna().any()
    assert np.isfinite(features.iloc[30].to_numpy(dtype=float)).all()


def test_macro_features_never_use_same_day_or_future_observations():
    gold, macro = sample_gold(), sample_macro()
    aligned, diagnostic = build_macro_features(gold, macro)
    assert aligned[MACRO_FEATURES].notna().any(axis=None)
    assert diagnostic["cutoff_rule"].startswith("latest macro observation dated no later")
    target_index = 20
    cutoff = gold.loc[target_index - 1, "timestamp"] - pd.Timedelta(days=1)
    for series_id, meta in FRED_SERIES.items():
        raw_values = macro[series_id].astype(float)
        candidate = np.log(raw_values.where(raw_values > 0)).diff() if meta["transform"] == "log_return" else raw_values.diff()
        eligible = macro.loc[macro["timestamp"] <= cutoff].copy()
        eligible["candidate"] = candidate.loc[eligible.index]
        eligible = eligible.dropna(subset=["candidate"])
        assert not eligible.empty
        assert np.isclose(aligned.loc[target_index, meta["feature"]], float(eligible.iloc[-1]["candidate"]))
        assert cutoff <= gold.loc[target_index, "timestamp"] - pd.Timedelta(days=2)


def test_macro_missing_values_do_not_get_replaced_with_zero():
    gold, macro = sample_gold(), sample_macro()
    macro.loc[:, "T10YIE"] = np.nan
    aligned, _ = build_macro_features(gold, macro)
    assert aligned["breakeven_inflation_change_pp"].isna().all()


def test_fred_download_preserves_original_bytes_and_hashes(tmp_path, monkeypatch):
    payloads = {}

    def fake_download(series_id, *, timeout=45, attempts=3):
        payload = (f"observation_date,{series_id}\n2024-01-02,100.0\n2024-01-03,101.0\n").encode()
        payloads[series_id] = payload
        return payload, 1

    monkeypatch.setattr(experiment, "_download_fred_csv_bytes", fake_download)
    macro, manifest = experiment.download_fred_macro(tmp_path)
    assert set(manifest["series"]) == set(FRED_SERIES)
    assert len(macro) == 2
    for series_id, payload in payloads.items():
        entry = manifest["series"][series_id]
        assert (tmp_path / entry["raw_file"]).read_bytes() == payload
        assert entry["sha256"] == hashlib.sha256(payload).hexdigest()
        assert entry["attempts_used"] == 1


def test_fred_csv_parser_rejects_empty_numeric_series():
    payload = b"observation_date,DTWEXBGS\n2024-01-02,.\n"
    with pytest.raises(ValueError, match="no numeric observations"):
        experiment._parse_fred_csv_bytes("DTWEXBGS", payload)
