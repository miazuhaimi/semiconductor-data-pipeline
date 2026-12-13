"""Extract step: read raw SECOM files and combine sensor readings with labels."""
from pathlib import Path

import pandas as pd

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


def read_sensors(path: Path = RAW_DIR / "secom.data") -> pd.DataFrame:
    """Read 590 sensor readings per production unit."""
    df = pd.read_csv(path, sep=r"\s+", header=None)
    df.columns = [f"sensor_{i + 1:03d}" for i in range(df.shape[1])]
    return df


def read_labels(path: Path = RAW_DIR / "secom_labels.data") -> pd.DataFrame:
    """Read pass/fail result (-1 = pass, 1 = fail) and test timestamp."""
    df = pd.read_csv(path, sep=" ", header=None, names=["pass_fail", "timestamp"])
    df["timestamp"] = pd.to_datetime(df["timestamp"], format="%d/%m/%Y %H:%M:%S")
    df["is_fail"] = df["pass_fail"] == 1
    return df


def extract() -> pd.DataFrame:
    """Combine both sources into one table, one row per production unit."""
    sensors = read_sensors()
    labels = read_labels()

    if len(sensors) != len(labels):
        raise ValueError(
            f"Row count mismatch: sensors={len(sensors)}, labels={len(labels)}"
        )

    ids = pd.DataFrame({"unit_id": [f"U{i + 1:04d}" for i in range(len(sensors))]})
    df = pd.concat([ids, labels, sensors], axis=1)
    return df


if __name__ == "__main__":
    data = extract()
    print("Shape:", data.shape)
    print(data.iloc[:3, :6])
    print("Fail:", data["is_fail"].sum(), "| Pass:", (~data["is_fail"]).sum())