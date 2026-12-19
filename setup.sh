#!/bin/bash
set -e
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:$PATH"
uv python install 3.11
uv venv --allow-existing --python 3.11 .venv
uv pip install --python .venv/bin/python -r requirements.txt
uv venv --allow-existing --python 3.11 .venv-airflow
uv pip install --python .venv-airflow/bin/python apache-airflow==2.10.5 --constraint https://raw.githubusercontent.com/apache/airflow/constraints-2.10.5/constraints-3.11.txt
.venv/bin/python -c 'import mlflow,fastapi;print(mlflow.__version__,fastapi.__version__)'
AIRFLOW_HOME="$PWD/runtime/airflow" .venv-airflow/bin/airflow version
