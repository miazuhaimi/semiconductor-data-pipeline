"""Data quality checks on extracted SECOM data."""
import json
from pathlib import Path

import pandas as pd

from extract import extract

REPORT_DIR = Path(__file__).resolve().parent.parent / "reports"
MISSING_THRESHOLD_PCT = 50  # sensors missing more than this are dropped later


def sensor_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c.startswith("sensor_")]


def profile_sensors(df: pd.DataFrame) -> pd.DataFrame:
    """Build one quality row per sensor."""
    sensors = df[sensor_columns(df)]

    q1 = sensors.quantile(0.25)
    q3 = sensors.quantile(0.75)
    iqr = q3 - q1
    outliers = ((sensors < q1 - 3 * iqr) | (sensors > q3 + 3 * iqr)).sum()
    outliers = outliers.where(iqr > 0, 0)  # skip sensors with no spread

    profile = pd.DataFrame(
        {
            "missing_count": sensors.isna().sum(),
            "missing_pct": (sensors.isna().mean() * 100).round(2),
            "unique_values": sensors.nunique(),
            "mean": sensors.mean().round(4),
            "std": sensors.std().round(4),
            "min": sensors.min(),
            "max": sensors.max(),
            "outlier_count": outliers.astype(int),
        }
    )
    profile.index.name = "sensor"
    profile["is_constant"] = profile["unique_values"] <= 1
    profile["high_missing"] = profile["missing_pct"] > MISSING_THRESHOLD_PCT
    profile["keep"] = ~(profile["is_constant"] | profile["high_missing"])
    return profile


def summarise(df: pd.DataFrame, profile: pd.DataFrame) -> dict:
    """Dataset-level quality summary."""
    total_cells = len(df) * len(profile)
    return {
        "units": int(len(df)),
        "sensors": int(len(profile)),
        "duplicate_units": int(df.duplicated(subset=sensor_columns(df)).sum()),
        "missing_timestamps": int(df["timestamp"].isna().sum()),
        "missing_cells_pct": round(profile["missing_count"].sum() / total_cells * 100, 2),
        "constant_sensors": int(profile["is_constant"].sum()),
        "high_missing_sensors": int(profile["high_missing"].sum()),
        "sensors_kept": int(profile["keep"].sum()),
        "fail_rate_pct": round(df["is_fail"].mean() * 100, 2),
    }


def run_quality_checks(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Run all checks and save the reports."""
    profile = profile_sensors(df)
    summary = summarise(df, profile)

    REPORT_DIR.mkdir(exist_ok=True)
    profile.to_csv(REPORT_DIR / "sensor_quality_profile.csv")
    with open(REPORT_DIR / "quality_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    return profile, summary


if __name__ == "__main__":
    data = extract()
    _, result = run_quality_checks(data)
    for key, value in result.items():
        print(f"{key:<22}{value}")