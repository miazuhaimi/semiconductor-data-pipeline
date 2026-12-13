"""Load step: create the schema and bulk-load processed tables into PostgreSQL."""
import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "data" / "processed"
SCHEMA_FILE = ROOT / "sql" / "schema.sql"

# Dimensions load before the fact table because of the foreign keys
TABLES = {
    "dim_unit": "unit_id, test_time, is_fail, test_date, result",
    "dim_sensor": "sensor_id, missing_pct, mean, std, outlier_count, "
                  "is_constant, high_missing, keep",
    "fact_sensor_reading": "unit_id, sensor_id, value",
}


def get_connection():
    load_dotenv(ROOT / ".env")
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
    )


def load() -> dict[str, int]:
    """Recreate tables and bulk-load with COPY in a single transaction."""
    conn = get_connection()
    try:
        with conn, conn.cursor() as cur:
            cur.execute(SCHEMA_FILE.read_text())
            for table, columns in TABLES.items():
                with open(PROCESSED_DIR / f"{table}.csv", encoding="utf-8") as f:
                    cur.copy_expert(
                        f"COPY {table} ({columns}) FROM STDIN "
                        "WITH (FORMAT csv, HEADER true)",
                        f,
                    )

            counts = {}
            for table in TABLES:
                cur.execute(f"SELECT COUNT(*) FROM {table}")
                counts[table] = cur.fetchone()[0]
        return counts
    finally:
        conn.close()


if __name__ == "__main__":
    for table_name, rows in load().items():
        print(f"{table_name:<22}{rows:>10,} rows loaded")