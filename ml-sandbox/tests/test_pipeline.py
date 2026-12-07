from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from pulse_ml.cli import load_series, run_backtest


def _sample_frame(size: int = 80) -> pd.DataFrame:
    values = 100.0 + np.arange(size) * 0.7 + np.sin(np.arange(size) / 3.0)
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2024-01-01", periods=size, freq="D", tz="UTC"),
            "target": values,
        }
    )


def test_load_series_sorts_and_reports_quality(tmp_path):
    source = pd.DataFrame(
        {
            "date": ["2024-01-03", "2024-01-01", "2024-01-02"],
            "value": [3.0, 1.0, 2.0],
        }
    )
    path = tmp_path / "series.csv"
    source.to_csv(path, index=False)

    frame, quality = load_series(path, "date", "value", min_observations=3)

    assert frame["target"].tolist() == [1.0, 2.0, 3.0]
    assert quality["row_count"] == 3
    assert quality["duplicate_timestamps"] == 0


def test_load_series_rejects_duplicate_timestamps(tmp_path):
    source = pd.DataFrame(
        {
            "date": ["2024-01-01", "2024-01-01"],
            "value": [1.0, 2.0],
        }
    )
    path = tmp_path / "duplicates.csv"
    source.to_csv(path, index=False)

    with pytest.raises(ValueError, match="Duplicate timestamps"):
        load_series(path, "date", "value", min_observations=2)


def test_load_series_rejects_non_numeric_target(tmp_path):
    source = pd.DataFrame(
        {
            "date": ["2024-01-01", "2024-01-02"],
            "value": ["1.0", "not-a-number"],
        }
    )
    path = tmp_path / "invalid.csv"
    source.to_csv(path, index=False)

    with pytest.raises(ValueError, match="invalid dates or non-finite target values"):
        load_series(path, "date", "value", min_observations=2)


def test_backtest_uses_chronological_expanding_window():
    frame = _sample_frame()
    report, predictions = run_backtest(
        frame,
        test_fraction=0.20,
        min_train_size=30,
        lag=5,
        ridge_alpha=1.0,
    )

    assert report["protocol"] == "expanding_window_one_step_ahead_walk_forward"
    assert report["test_observations"] == 16
    assert set(report["models"]) == {"naive", "drift", "ridge_lags"}
    assert len(predictions) == report["test_observations"] * 3

    naive = predictions[predictions["model"] == "naive"].reset_index(drop=True)
    expected_previous_values = frame["target"].iloc[
        report["initial_training_observations"] - 1 : -1
    ].to_numpy()
    np.testing.assert_allclose(naive["prediction"].to_numpy(), expected_previous_values)


def test_backtest_rejects_invalid_configuration():
    frame = _sample_frame()
    with pytest.raises(ValueError, match="lag \\+ 10"):
        run_backtest(frame, min_train_size=10, lag=5)
