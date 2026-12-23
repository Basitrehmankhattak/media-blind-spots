"""Media Blind Spots pipelines.

Daily : GDELT download -> load to Snowflake -> dbt build
Weekly: HAPI download  -> load to Snowflake -> dbt build
Each task calls the same scripts we run by hand, with the project's own venv.
"""
from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

PROJECT = "/home/brk/projects/media-blind-spots"
PY = f"{PROJECT}/.venv/bin/python"
DBT_BUILD = (
    f"cd {PROJECT}/dbt_project && "
    f"DBT_ENGINE_MANAGE_STATE=false {PROJECT}/.venv/bin/dbt build"
)
# Export the final table to the public website and push it (only if the data changed)
PUBLISH = (
    f"cd {PROJECT} && {PY} publish/export_site_data.py && "
    "git add docs/data/blind_spots.json && "
    "(git diff --cached --quiet || "
    "(git commit -m 'Automated data refresh {{ ds }}' && git push))"
)
# GDELT for "yesterday": the run on 23 Dec processes 22 Dec (a complete day)
DAY = "{{ macros.ds_add(ds, -1) }}"

default_args = {
    "owner": "basit",
    "retries": 2,
    "retry_delay": timedelta(minutes=10),
}

with DAG(
    dag_id="media_blind_spots_daily",
    description="GDELT news attention -> Snowflake -> dbt",
    schedule="0 6 * * *",  # every day at 06:00 UTC
    start_date=datetime(2026, 12, 23),
    catchup=False,
    default_args=default_args,
    tags=["media-blind-spots"],
) as daily:
    gdelt_download = BashOperator(
        task_id="gdelt_download",
        bash_command=f"cd {PROJECT} && {PY} ingestion/gdelt_events.py {DAY}",
    )
    gdelt_load = BashOperator(
        task_id="gdelt_load",
        bash_command=f"cd {PROJECT} && {PY} ingestion/load_to_snowflake.py {DAY}",
    )
    dbt_build = BashOperator(task_id="dbt_build", bash_command=DBT_BUILD)

    publish_site = BashOperator(task_id="publish_site", bash_command=PUBLISH)

    gdelt_download >> gdelt_load >> dbt_build >> publish_site

with DAG(
    dag_id="media_blind_spots_weekly_hapi",
    description="UN HDX HAPI crisis severity -> Snowflake -> dbt",
    schedule="0 5 * * 1",  # every Monday at 05:00 UTC
    start_date=datetime(2026, 12, 23),
    catchup=False,
    default_args=default_args,
    tags=["media-blind-spots"],
) as weekly:
    hapi_download = BashOperator(
        task_id="hapi_download",
        bash_command=f"cd {PROJECT} && {PY} ingestion/hapi.py",
    )
    hapi_load = BashOperator(
        task_id="hapi_load",
        bash_command=f"cd {PROJECT} && {PY} ingestion/load_hapi_to_snowflake.py",
    )
    dbt_build_weekly = BashOperator(task_id="dbt_build", bash_command=DBT_BUILD)

    hapi_download >> hapi_load >> dbt_build_weekly
