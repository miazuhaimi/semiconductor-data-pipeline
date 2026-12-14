-- Full refresh: drop and recreate so every run gives the same result
DROP TABLE IF EXISTS fact_sensor_reading CASCADE;
DROP TABLE IF EXISTS dim_unit CASCADE;
DROP TABLE IF EXISTS dim_sensor CASCADE;

CREATE TABLE dim_unit (
    unit_id    VARCHAR(10) PRIMARY KEY,
    test_time  TIMESTAMP   NOT NULL,
    is_fail    BOOLEAN     NOT NULL,
    test_date  DATE        NOT NULL,
    result     VARCHAR(4)  NOT NULL CHECK (result IN ('Pass', 'Fail'))
);

CREATE TABLE dim_sensor (
    sensor_id     VARCHAR(12) PRIMARY KEY,
    missing_pct   NUMERIC(5, 2),
    mean          DOUBLE PRECISION,
    std           DOUBLE PRECISION,
    outlier_count INTEGER,
    is_constant   BOOLEAN,
    high_missing  BOOLEAN,
    keep          BOOLEAN
);

CREATE TABLE fact_sensor_reading (
    unit_id   VARCHAR(10) NOT NULL REFERENCES dim_unit (unit_id),
    sensor_id VARCHAR(12) NOT NULL REFERENCES dim_sensor (sensor_id),
    value     DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (unit_id, sensor_id)
);

CREATE INDEX idx_fact_sensor ON fact_sensor_reading (sensor_id);