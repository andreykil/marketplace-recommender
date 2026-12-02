from datetime import timedelta
import os
from pathlib import Path

import pendulum
from airflow import DAG
from airflow.operators.python import PythonOperator


def refresh():
    import psycopg2

    sql = Path("/opt/airflow/sql/refresh_popularity.sql").read_text()
    with psycopg2.connect(os.environ["DATABASE_URL"]) as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql)
            print(f"Updated {cursor.rowcount} products in the rolling 24-hour window")


with DAG(
    dag_id="refresh_popularity_24h",
    schedule="*/5 * * * *",
    start_date=pendulum.datetime(2024, 1, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(seconds=20)},
    tags=["marketplace"],
) as dag:
    PythonOperator(task_id="rank_products", python_callable=refresh)
