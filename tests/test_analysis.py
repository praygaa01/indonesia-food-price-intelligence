"""Tests use SYNTHETIC prices. They check the code, not the real market."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import anomaly_detection
import data_cleaning
import feature_engineering
import seasonality_analysis


def daily(prices, dates, provinces=30):
    return pd.concat([pd.DataFrame({"commodity": "X", "province": f"P{i}", "date": pd.to_datetime(dates),
                                    "price": prices}) for i in range(provinces)], ignore_index=True)


def test_holiday_repeat_is_flagged_but_kept():
    # 10 April 2024 was Eid al-Fitr.
    result = data_cleaning.add_flags(daily([100.0, 100.0, 100.0], ["2024-04-03", "2024-04-04", "2024-04-10"]))
    first = result[result["province"] == "P0"]
    assert first["is_suspected_carry_forward"].tolist() == [False, False, True]
    assert len(result) == 90


def test_one_day_spike_is_suspicious_but_lasting_jump_is_not():
    dates = ["2024-07-01", "2024-07-02", "2024-07-03"]
    spike = data_cleaning.add_flags(daily([100.0, 1000.0, 100.0], dates))
    lasting = data_cleaning.add_flags(daily([100.0, 200.0, 200.0], dates))
    assert (spike["quality_flag"] == "suspicious").sum() == 30
    assert (lasting["quality_flag"] == "suspicious").sum() == 0


def test_low_coverage_day_is_flagged():
    result = data_cleaning.add_flags(daily([100.0], ["2024-07-01"], provinces=2))
    assert (result["quality_flag"] == "low_coverage").all()


def weekly(values, provinces=30):
    weeks = pd.date_range("2018-01-01", periods=len(values), freq="7D")
    return pd.concat([pd.DataFrame({"commodity": "X", "province": f"P{i}", "week": weeks, "price": values})
                      for i in range(provinces)], ignore_index=True)


def test_anomaly_found_and_future_does_not_change_the_past():
    values = 100 + np.random.default_rng(0).normal(0, 1, 120)
    values[100] = 150
    full = anomaly_detection.detect(feature_engineering.add_changes(weekly(values)))
    cut = anomaly_detection.detect(feature_engineering.add_changes(weekly(values[:101])))
    spike_week = pd.Timestamp("2018-01-01") + pd.Timedelta(weeks=100)
    assert "Unusually high price" in full.loc[full["week"] == spike_week, "anomaly_type"].values
    assert (full.loc[full["week"] == spike_week, "scope"] == "Nationwide").all()
    before = full[full["week"] <= spike_week][["province", "week", "anomaly_type", "robust_z"]]
    key = ["province", "week", "anomaly_type"]
    pd.testing.assert_frame_equal(before.sort_values(key, ignore_index=True),
                                  cut[before.columns].sort_values(key, ignore_index=True))


def test_national_average_ignores_a_province_dropping_out():
    data = weekly(np.full(20, 100.0))
    data.loc[data["province"] == "P0", "price"] = 1000.0
    expected = data[data["week"] == data["week"].min()]["price"].mean()
    data.loc[(data["province"] == "P0") & (data["week"] == pd.Timestamp("2018-03-05")), "price"] = np.nan
    assert np.allclose(feature_engineering.national_weekly(data)["price"], expected)


def test_window_change_uses_the_weeks_before_the_event():
    prices = np.full(20, 100.0)
    prices[9] = 120.0
    result = seasonality_analysis.window_changes(prices, 10)
    assert round(result["final"], 6) == 0.2 and result["early"] == 0
