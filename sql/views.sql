-- Views used by the Power BI dashboard

CREATE OR REPLACE VIEW vw_daily_yield AS
WITH daily AS (
    SELECT test_date,
           COUNT(*) AS units,
           SUM(CASE WHEN is_fail THEN 1 ELSE 0 END) AS fails
    FROM dim_unit
    GROUP BY test_date
)
SELECT test_date,
       units,
       fails,
       ROUND(100.0 * (units - fails) / units, 2) AS yield_pct,
       ROUND(100.0 * SUM(units - fails) OVER w / SUM(units) OVER w, 2) AS yield_7day_rolling
FROM daily
WINDOW w AS (ORDER BY test_date RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW);


CREATE OR REPLACE VIEW vw_sensor_ranking AS
WITH stats AS (
    SELECT f.sensor_id,
           AVG(f.value) FILTER (WHERE u.is_fail)     AS fail_mean,
           AVG(f.value) FILTER (WHERE NOT u.is_fail) AS pass_mean,
           STDDEV_SAMP(f.value)                      AS overall_std
    FROM fact_sensor_reading f
    JOIN dim_unit u ON u.unit_id = f.unit_id
    GROUP BY f.sensor_id
),
scored AS (
    SELECT sensor_id, fail_mean, pass_mean,
           (fail_mean - pass_mean) / NULLIF(overall_std, 0) AS effect_size
    FROM stats
)
SELECT RANK() OVER (ORDER BY ABS(effect_size) DESC NULLS LAST) AS sensor_rank,
       sensor_id,
       ROUND(fail_mean::numeric, 4)   AS fail_mean,
       ROUND(pass_mean::numeric, 4)   AS pass_mean,
       ROUND(effect_size::numeric, 3) AS effect_size
FROM scored;


CREATE OR REPLACE VIEW vw_sensor_quality AS
SELECT sensor_id,
       missing_pct,
       outlier_count,
       CASE
           WHEN is_constant THEN 'Dropped: constant value'
           WHEN high_missing THEN 'Dropped: over 50% missing'
           ELSE 'Kept'
       END AS decision
FROM dim_sensor;