#!/bin/bash
set -eu
export SALON_ROOT="$PWD" AIRFLOW_HOME="$PWD/runtime/airflow" AIRFLOW__CORE__DAGS_FOLDER="$PWD/dags" AIRFLOW__CORE__LOAD_EXAMPLES=False
export PATH="$PWD/.venv-airflow/bin:$PATH"
airflow db migrate
airflow tasks list salon_release --tree
for v in stable baseline candidate candidate; do
  airflow dags test -c "{\"version\":\"$v\"}" salon_release "$(date -u +%Y-%m-%dT%H:%M:%S)" || test "$v" = baseline
  sleep 1
done
airflow dags list-runs -d salon_release
