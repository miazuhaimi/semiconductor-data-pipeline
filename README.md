# Semiconductor Sensor Data Pipeline

An end-to-end data pipeline that takes raw sensor data from a semiconductor manufacturing process, checks its quality, models it as a star schema in PostgreSQL, and reports yield and sensor behaviour in Power BI.

![Dashboard](dashboard/dashboard.png)

## Key numbers

| Metric | Value |
| --- | --- |
| Production units | 1,567 (104 failed, 6.64% fail rate) |
| Sensors profiled | 590 |
| Sensors dropped by quality rules | 144 (116 constant, 28 over 50% missing) |
| Sensor readings loaded | 688,014 |
| Full pipeline run time | about 10 seconds |
| Unit tests | 7 passing |

## Architecture

```mermaid
flowchart LR
    A[Raw files<br/>secom.data<br/>secom_labels.data] --> B[extract.py<br/>combine and validate]
    B --> C[quality.py<br/>profile 590 sensors]
    C --> D[transform.py<br/>build star schema]
    D --> E[(PostgreSQL<br/>bulk load with COPY)]
    E --> F[SQL views]
    F --> G[Power BI dashboard]
    H[Windows Task Scheduler] -.daily run.-> B
```

## Pipeline steps

1. **Extract** (`src/extract.py`): reads the sensor file and the label file, checks that both have the same number of rows, and combines them into one table with a unit ID, test timestamp and pass/fail flag.
2. **Data quality** (`src/quality.py`): profiles every sensor for missing values, constant values, outliers (3 × IQR) and duplicate units. Results are saved to `reports/`.
3. **Transform** (`src/transform.py`): drops sensors that fail the quality rules and builds three tables. Missing readings are not stored or filled in, so the database holds only measured values.
4. **Load** (`src/load.py`): recreates the schema and bulk-loads all tables with PostgreSQL `COPY` in a single transaction, then rebuilds the reporting views. Reruns give the same result (full refresh).
5. **Orchestration** (`src/pipeline.py`): runs all steps in order, logs each step and checks that row counts in the database match the transformed data.
6. **Scheduling** (`run_pipeline.bat`): runs the pipeline daily through Windows Task Scheduler and appends output to `logs/pipeline.log`.

## Data model

| Table | Grain | Rows |
| --- | --- | --- |
| `dim_unit` | One production unit | 1,567 |
| `dim_sensor` | One sensor, with its quality decision | 590 |
| `fact_sensor_reading` | One reading per unit per kept sensor | 688,014 |

Constraints in the database enforce the rules: primary keys stop duplicate readings, foreign keys ensure every reading belongs to a valid unit and sensor, and a `CHECK` constraint limits results to Pass or Fail.

## SQL analysis

`sql/analysis.sql` and `sql/views.sql` use CTEs, window functions (`SUM OVER`, `LAG`, `RANK`) and `FILTER` clauses to answer:

- **Why were sensors dropped?** Kept sensors average 1.55% missing values; dropped high-missing sensors average 68.98%.
- **How did yield change over time?** The 7-day rolling yield, weighted by units, was about 73–80% in late July 2008, rose to 96–99% in September and dipped to about 90% in early October.
- **Which sensors differ most between failed and passed units?** `sensor_060` ranked first (effect size 0.62). Sensors 431, 432, 435 and 436 ranked close together, which may point to a related process step.

The sensor ranking is a screening signal for engineers, not proof of root cause. The data has only 104 failed units, and sensor names in the source data are anonymised.

## How to run

1. Install Python 3.12 or later and PostgreSQL.
2. Download the SECOM dataset from the [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/179/secom) and place `secom.data` and `secom_labels.data` in `data/raw/`.
3. Create a database called `semicon_db`.
4. Create a `.env` file in the project root:

    ```
    DB_HOST=localhost
    DB_PORT=5432
    DB_NAME=semicon_db
    DB_USER=postgres
    DB_PASSWORD=your_password
    ```

5. Set up the environment and run the pipeline:

    ```
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python src/pipeline.py
    ```

6. Run the tests:

    ```
    pytest -v
    ```

## Project structure

```
semiconductor-data-pipeline/
├── dashboard/        Power BI file and screenshot
├── data/raw/         Source files (not committed)
├── data/processed/   Transformed tables (not committed)
├── reports/          Data quality reports
├── sql/              Schema, views and analysis queries
├── src/              Pipeline code
├── tests/            Unit tests
└── run_pipeline.bat  Scheduled run script
```

## Limitations and next steps

- The SECOM dataset is static, so scheduled runs reload the same data. In production, the extract step would read new files or query the source system.
- The load uses a full refresh. A larger or growing dataset would need incremental loading.
- Power BI refreshes from the local database. Scheduled refresh in Power BI Service would need a gateway.

## Data source

McCann, M. and Johnston, A. (2008). SECOM [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C54305 (CC BY 4.0)

## Author

Nur Damia Izzati Binti Zuhaimi · [LinkedIn](https://www.linkedin.com/in/nur-damia-izzati-zuhaimi-4a2897298) · [GitHub](https://github.com/miazuhaimi)