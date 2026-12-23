# Usage: source orchestration/env.sh   (sets up Airflow for this project)
export AIRFLOW_HOME=~/airflow-mbs
export AIRFLOW__CORE__DAGS_FOLDER=~/projects/media-blind-spots/orchestration/dags
export AIRFLOW__CORE__LOAD_EXAMPLES=False
unset AIRFLOW__DATABASE__SQL_ALCHEMY_CONN AIRFLOW__CORE__SQL_ALCHEMY_CONN
source ~/airflow-venv/bin/activate
