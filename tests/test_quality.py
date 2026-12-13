import numpy as np
import pandas as pd

from quality import profile_sensors, summarise


def make_sample() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "unit_id": ["U0001", "U0002", "U0003", "U0004", "U0005"],
            "timestamp": pd.to_datetime(["2008-07-19 10:00"] * 5),
            "is_fail": [False, True, False, False, False],
            "sensor_001": [1.0, 2.0, 3.0, 4.0, 5.0],            # normal
            "sensor_002": [5.0, 5.0, 5.0, 5.0, 5.0],            # constant
            "sensor_003": [np.nan, np.nan, np.nan, 1.0, 2.0],   # 60% missing
        }
    )


def test_constant_sensor_is_dropped():
    profile = profile_sensors(make_sample())
    assert profile.loc["sensor_002", "is_constant"]
    assert not profile.loc["sensor_002", "keep"]


def test_high_missing_sensor_is_dropped():
    profile = profile_sensors(make_sample())
    assert profile.loc["sensor_003", "missing_pct"] == 60.0
    assert profile.loc["sensor_003", "high_missing"]
    assert not profile.loc["sensor_003", "keep"]


def test_normal_sensor_is_kept():
    profile = profile_sensors(make_sample())
    assert profile.loc["sensor_001", "keep"]


def test_summary_counts():
    df = make_sample()
    summary = summarise(df, profile_sensors(df))
    assert summary["sensors_kept"] == 1
    assert summary["duplicate_units"] == 0
    assert summary["fail_rate_pct"] == 20.0