# Philippine Job Market Pipeline

An end-to-end data engineering project that collects job listings from JobStreet Philippines and Foundit, stores raw records in PostgreSQL, transforms them with dbt, and coordinates the workflow with Apache Airflow.

> **Project scope:** this repository focuses on building the data pipeline. It does not include a separate statistical analysis, job-market findings, or a Power BI dashboard.

## What it does

- Scrapes a configurable number of job listings from each supported source.
- Extracts job attributes and keyword-matched skills, qualifications, titles, seniority, and work setup.
- Loads new listing links into PostgreSQL's `bronze` schema.
- Builds dbt staging views and dimensional models/marts in the `silver` and `gold` schemas.
- Provides a manually triggered Airflow DAG that runs both ingestion tasks before `dbt build`.

The marts describe the current collected snapshot. The source data does not currently provide a reliable scrape timestamp or posting date for historical trend analysis.

## Architecture

```text
JobStreet Philippines ─┐
                       ├─> Selenium scrapers ─> PostgreSQL bronze
Foundit ───────────────┘                            │
                                                   v
                                            dbt silver views
                                                   │
                                                   v
                                           dbt gold models/marts
```

Airflow DAG `main_flow` is defined in [`dags/Main_DAG.py`](dags/Main_DAG.py). It runs JobStreet and Foundit ingestion as separate tasks, then starts `dbt build` only when both succeed. The DAG is manual (`schedule=None`), uses `catchup=False`, and permits one active DAG run at a time.

For the full walkthrough, project purpose, setup, run instructions, limitations, and intended beneficiaries, see the [project guide](PROJECT_GUIDE.md).

## Run locally

The DAG expects a Linux/WSL-style project virtual environment at `jobAppli-env/`, with Airflow, Selenium, the PostgreSQL driver, and dbt installed. Selenium also needs a compatible Chrome/Chromium browser. Configure PostgreSQL and a dbt profile named `jobAppliDBT` before triggering the DAG.

Set the connection string in the environment inherited by the Airflow scheduler and task processes; do not commit real credentials:

```bash
export JOBAPPLI_DATABASE_URL='postgresql+psycopg2://USER:PASSWORD@HOST:5432/jobapplidb'
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/dags"
```

Then start Airflow in that same environment:

```bash
airflow standalone
```

Open the Airflow UI, confirm `main_flow` has no import errors, and trigger it manually. The ingestion tasks each request 10 listings by default, after which dbt builds the models and runs the declared tests.

> The repository does not yet include a dependency lock/requirements file or a portable deployment configuration. Follow [PROJECT_GUIDE.md](PROJECT_GUIDE.md) for the setup checklist and validation notes.
