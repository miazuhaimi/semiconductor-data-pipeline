import numpy as np
import pandas as pd

from transform import build_dim_unit, build_fact_readings


def test_fact_drops_missing_readings():
    df = pd.DataFrame(
        {"unit_id": ["U1", "U2"], "sensor_001": [1.0, np.nan], "sensor_002": [3.0, 4.0]}
    )
    fact = build_fact_readings(df, ["sensor_001", "sensor_002"])
    assert len(fact) == 3
    assert fact["value"].notna().all()


def test_fact_only_includes_kept_sensors():
    df = pd.DataFrame(
        {"unit_id": ["U1", "U2"], "sensor_001": [1.0, 2.0], "sensor_002": [3.0, 4.0]}
    )
    fact = build_fact_readings(df, ["sensor_002"])
    assert set(fact["sensor_id"]) == {"sensor_002"}


def test_dim_unit_result_labels():
    df = pd.DataFrame(
        {
            "unit_id": ["U1", "U2"],
            "timestamp": pd.to_datetime(["2008-07-19 10:00", "2008-07-20 11:00"]),
            "is_fail": [True, False],
        }
    )
    dim = build_dim_unit(df)
    assert list(dim["result"]) == ["Fail", "Pass"]