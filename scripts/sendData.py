import argparse
import os

import pandas as pd
from sqlalchemy import create_engine, inspect, text

import foundit
import jobstreet


SCRAPERS = {
    "jobstreet": jobstreet.jobStreetScraper,
    "foundit": foundit.founditScraper,
}


def sendData(dfName, count):
    if dfName not in SCRAPERS:
        raise ValueError(f"Unsupported source: {dfName}")
    if count < 1:
        raise ValueError("count must be a positive integer.")

    database_url = os.environ.get("JOBAPPLI_DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "Set JOBAPPLI_DATABASE_URL in the Airflow task environment."
        )

    jobs = SCRAPERS[dfName](count)
    if not jobs:
        print(f"No job postings were scraped from {dfName}.")
        return 0

    jobs_df = pd.DataFrame(jobs)
    if "link" not in jobs_df.columns:
        raise ValueError(f"The {dfName} scraper returned rows without a link.")
    jobs_df = jobs_df.dropna(subset=["link"]).drop_duplicates(
        subset=["link"], keep="first"
    )
    if jobs_df.empty:
        print(f"No valid job links were scraped from {dfName}.")
        return 0

    table_name = f"{dfName}_raw_table"
    engine = create_engine(database_url)
    try:
        with engine.begin() as connection:
            connection.execute(text('CREATE SCHEMA IF NOT EXISTS "bronze"'))
            if inspect(connection).has_table(table_name, schema="bronze"):
                result = connection.execute(
                    text(f'SELECT "link" FROM "bronze"."{table_name}"')
                )
                existing_links = {row[0] for row in result}
                jobs_df = jobs_df.loc[~jobs_df["link"].isin(existing_links)]

            if jobs_df.empty:
                print(f"No new rows for {dfName}; all scraped links already exist.")
                return 0

            jobs_df.to_sql(
                name=table_name,
                schema="bronze",
                con=connection,
                if_exists="append",
                index=False,
            )
            inserted_count = len(jobs_df)
    finally:
        engine.dispose()

    print(f"Inserted {inserted_count} new rows into bronze.{table_name}.")
    return inserted_count


def main():
    parser = argparse.ArgumentParser(
        description="Scrape job postings and load them into PostgreSQL."
    )
    parser.add_argument("--platform", choices=SCRAPERS, action="append")
    parser.add_argument("--count", type=int, default=10)
    args = parser.parse_args()

    if args.count < 1:
        parser.error("--count must be a positive integer.")

    platforms = args.platform or list(SCRAPERS)
    for platform in platforms:
        sendData(platform, args.count)


if __name__ == "__main__":
    main()