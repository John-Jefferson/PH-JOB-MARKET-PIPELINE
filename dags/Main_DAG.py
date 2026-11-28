from datetime import datetime
from pathlib import Path
import subprocess

from airflow.sdk import dag, task


PROJECT_DIR = Path(__file__).resolve().parents[1]
DBT_PROJECT_DIR = PROJECT_DIR / "jobAppliDBT"
VENV_DIR = PROJECT_DIR / "jobAppli-env"
PYTHON_EXECUTABLE = VENV_DIR / "bin" / "python"
DBT_EXECUTABLE = VENV_DIR / "bin" / "dbt"


@dag(
    schedule=None,
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
)
def main_flow():
    @task
    def scrape_and_load_source(platform: str) -> None:
        subprocess.run(
            [
                str(PYTHON_EXECUTABLE),
                str(PROJECT_DIR / "scripts" / "sendData.py"),
                "--platform",
                platform,
                "--count",
                "10",
            ],
            cwd=PROJECT_DIR,
            check=True,
        )

    @task
    def build_dbt_models() -> None:
        subprocess.run(
            [str(DBT_EXECUTABLE), "build"],
            cwd=DBT_PROJECT_DIR,
            check=True,
        )

    jobstreet_load = scrape_and_load_source.override(
        task_id="scrape_and_load_jobstreet"
    )("jobstreet")
    foundit_load = scrape_and_load_source.override(
        task_id="scrape_and_load_foundit"
    )("foundit")
    dbt_build = build_dbt_models()

    [jobstreet_load, foundit_load] >> dbt_build


main_flow()
