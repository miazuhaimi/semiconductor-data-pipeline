-- 1. Data quality decisions: why sensors were kept or dropped
SELECT CASE
           WHEN is_constant THEN 'Dropped: constant value'
           WHEN high_missing THEN 'Dropped: over 50% missing'
           ELSE 'Kept'
       END AS decision,
       COUNT(*) AS sensors,
       ROUND(AVG(missing_pct), 2) AS avg_missing_pct
FROM dim_sensor
GROUP BY 1
ORDER BY sensors DESC;


-- 2. Daily yield with a 7-day rolling yield weighted by units (CTE + window)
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
WINDOW w AS (ORDER BY test_date RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW)
ORDER BY test_date;

-- 3. Monthly fail rate and change from previous month (LAG)
WITH monthly AS (
    SELECT DATE_TRUNC('month', test_time)::date AS month,
           COUNT(*) AS units,
           ROUND(100.0 * AVG(is_fail::int), 2) AS fail_rate_pct
    FROM dim_unit
    GROUP BY 1
)
SELECT month,
       units,
       fail_rate_pct,
       fail_rate_pct - LAG(fail_rate_pct) OVER (ORDER BY month) AS change_vs_prev_month
FROM monthly
ORDER BY month;


-- 4. Top 10 sensors that differ most between failed and passed units (RANK)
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
    SELECT sensor_id,
           fail_mean,
           pass_mean,
           (fail_mean - pass_mean) / NULLIF(overall_std, 0) AS effect_size
    FROM stats
)
SELECT RANK() OVER (ORDER BY ABS(effect_size) DESC NULLS LAST) AS sensor_rank,
       sensor_id,
       ROUND(fail_mean::numeric, 4)   AS fail_mean,
       ROUND(pass_mean::numeric, 4)   AS pass_mean,
       ROUND(effect_size::numeric, 3) AS effect_size
FROM scored
ORDER BY sensor_rank
LIMIT 10;