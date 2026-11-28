# JobAppli project guide

## Project summary

JobAppli is a data engineering pipeline for collecting Philippine job-market listings from JobStreet Philippines and Foundit. It demonstrates how source data can be gathered, loaded into PostgreSQL, transformed into analytics-ready models with dbt, and coordinated with Apache Airflow.

This project is intentionally focused on the **pipeline itself**. It does not include a separate exploratory/statistical data-analysis section, written market findings, or a Power BI report. The resulting marts are a foundation that a future analysis or dashboard can consume.

## Problem it addresses

Job listings are published across separate websites and arrive as pages of semi-structured information. This project provides a repeatable workflow to:

- collect listings from more than one source;
- normalize the collected fields and retain source provenance;
- avoid reloading links already present in the raw tables during ordinary sequential runs;
- transform raw records into organized staging, dimensional, and summary models; and
- make the workflow visible as ordered, independently monitored Airflow tasks.

It is a portfolio-scale demonstration, not a production service or a guarantee of complete job-market coverage.

## Who may benefit

- **Data engineering learners and reviewers:** can inspect a small end-to-end pipeline using Python, PostgreSQL, dbt, and Airflow.
- **Job-market researchers or analysts:** can use the database models as a starting point for their own analysis, subject to source coverage and data-quality checks.
- **Recruiters, career services, or workforce-planning teams:** may find a consolidated dataset useful as an input to future reporting, after adding appropriate validation, historical capture, and operational safeguards.
- **Job seekers:** could benefit from a future dashboard or analysis built on the pipeline's output. This repository does not currently provide that analysis or interface.

## Data flow and components

1. **Collection — `scripts/jobstreet.py` and `scripts/foundit.py`:** Selenium opens each source, gathers listing links, reads listing attributes, and uses the keyword lists in `scripts/keywords.py` to derive labels.
2. **Loading — `scripts/sendData.py`:** selects a scraper, removes duplicate links from the current batch, checks links already stored for that platform, and appends new rows to the PostgreSQL `bronze` schema.
3. **Transformation — `jobAppliDBT/`:** staging models combine platform data; fact, dimension, bridge, and mart models organize postings and extracted labels in the `silver` and `gold` layers. `dbt build` runs the configured model and data tests.
4. **Orchestration — `dags/Main_DAG.py`:** Airflow runs one ingestion task per source. The dbt task depends on both ingestion tasks succeeding.
5. **Consumption — future extension:** the marts can be queried by SQL or connected to a BI tool. A dashboard and data-analysis deliverables are outside this repository's current scope.

## Local setup and run

The checked-in DAG uses Linux-style executable paths under `jobAppli-env/bin`, so run it in the configured Linux/WSL environment rather than a native Windows Python environment.

### Prerequisites

- PostgreSQL with the `jobapplidb` database created and a role allowed to create/write the required schemas and tables.
- The project virtual environment at `jobAppli-env/`, containing a compatible Airflow 3 installation, Selenium, pandas, SQLAlchemy, a PostgreSQL driver, and dbt with the PostgreSQL adapter.
- A Chrome/Chromium browser supported by Selenium in the same environment as the Airflow task.
- A dbt profile named `jobAppliDBT` in the Airflow user's `~/.dbt/profiles.yml`, configured for the same database.
- Permission to access and collect the relevant pages under each job site's terms and technical restrictions.

The repository currently has no dependency lockfile or requirements manifest. A fresh setup therefore needs an explicitly documented and tested dependency set before it can be reproduced reliably by another person.

### Configure and trigger

From the repository root in WSL/Linux, activate the project's environment, set the Airflow DAG directory, and export the database URL **before starting Airflow** so task processes inherit it:

```bash
source jobAppli-env/bin/activate
export JOBAPPLI_DATABASE_URL='postgresql+psycopg2://USER:PASSWORD@HOST:5432/jobapplidb'
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/dags"
```

Keep actual credentials out of source files, notebooks, shell history, and Git. Use your environment's secret-management mechanism where available. Make sure the dbt profile is configured separately; dbt reads it from the Airflow user's home directory.

For a local development instance, start Airflow from the same activated environment and shell:

```bash
airflow standalone
```

This command runs Airflow services for local use. Keep the terminal and laptop running while you demonstrate a DAG run.

In the Airflow UI:

1. Confirm that the `main_flow` DAG is visible and has no import errors.
2. Trigger `main_flow` manually; it has no time-based schedule.
3. Review both `scrape_and_load_*` task logs and confirm they succeeded.
4. Confirm `build_dbt_models` ran afterward and inspect its model and test results.
5. Check PostgreSQL row counts and a few representative records in the `bronze`, `silver`, and `gold` schemas.

Each source task requests 10 listings by default. Change the task's `--count` argument in the DAG if a different demonstration batch is desired.

## What to demonstrate

For a portfolio presentation, show:

- the DAG graph and a successful manual run, including per-task logs;
- the source-specific raw tables and representative rows in PostgreSQL;
- dbt's lineage/docs and the fact, dimension, bridge, and mart tables;
- dbt test results and a repeat run showing already-seen listing links are not reinserted;
- setup instructions that let another person reproduce the run without receiving your credentials.

If you want to claim reliability over time, run the schedule or manual workflow on an always-available host and retain run history. The current DAG is manual and will not capture listings while a laptop is off.

## Current limitations and next steps

- **No analysis or dashboard:** there are no statistical findings or Power BI report in this project; the pipeline produces data models only.
- **Current snapshot, not historical trend data:** reliable scrape/run timestamps and posting dates are not modeled yet.
- **Live-site fragility:** selectors, availability, access controls, and terms may change. Check each site's current terms and rate limits before running scrapers.
- **Browser and database setup are external:** install/verify a compatible headless browser in the Airflow task environment and configure its database credentials there.
- **Idempotency is not concurrency-proof:** the loader checks existing links in a transaction, but the code does not establish a database unique constraint or conflict-safe insert. Concurrent independent runs could race.
- **No configured Airflow retries:** the DAG currently uses the default of zero retries. Add a retry policy only after the database enforces duplicate protection and failure behavior has been tested.
- **Reproducibility and deployment:** a dependency manifest, automated non-live tests, and deployment instructions for an always-on host would strengthen this portfolio project.

## Scope note

JobAppli solves a data-collection and transformation problem: it assembles listings from two sources into structured, testable database models. It does **not** make conclusions about demand, salaries, skill trends, or career prospects. Those require a separate analysis layer and should not be implied by the existence of the pipeline alone.
