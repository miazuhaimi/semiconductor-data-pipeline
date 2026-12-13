"""Transform step: drop unusable sensors and reshape into star-schema tables."""
from pathlib import Path

import pandas as pd

from extract import extract
from quality import run_quality_checks

PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"


def build_dim_unit(df: pd.DataFrame) -> pd.DataFrame:
    """One row per production unit."""
    dim = df[["unit_id", "timestamp", "is_fail"]].copy()
    dim["test_date"] = dim["timestamp"].dt.date
    dim["result"] = dim["is_fail"].map({True: "Fail", False: "Pass"})
    return dim


def build_dim_sensor(profile: pd.DataFrame) -> pd.DataFrame:
    """One row per sensor, including the quality decision for each."""
    dim = profile.reset_index().rename(columns={"sensor": "sensor_id"})
    return dim[
        ["sensor_id", "missing_pct", "mean", "std", "outlier_count",
         "is_constant", "high_missing", "keep"]
    ]


def build_fact_readings(df: pd.DataFrame, kept_sensors: list[str]) -> pd.DataFrame:
    """Long format: one row per unit per kept sensor. Missing readings are not stored."""
    long = df[["unit_id"] + kept_sensors].melt(
        id_vars="unit_id", var_name="sensor_id", value_name="value"
    )
    return long.dropna(subset=["value"]).reset_index(drop=True)


def transform(df: pd.DataFrame, profile: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Build all tables and save them to data/processed."""
    kept = profile.index[profile["keep"]].tolist()
    tables = {
        "dim_unit": build_dim_unit(df),
        "dim_sensor": build_dim_sensor(profile),
        "fact_sensor_reading": build_fact_readings(df, kept),
    }

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(PROCESSED_DIR / f"{name}.csv", index=False)
    return tables


if __name__ == "__main__":
    data = extract()
    quality_profile, _ = run_quality_checks(data)
    result = transform(data, quality_profile)
    for table_name, table in result.items():
        print(f"{table_name:<22}{len(table):>10,} rows")