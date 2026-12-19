import os
from datetime import datetime, timezone
from airflow import DAG
from airflow.models.param import Param
from airflow.operators.bash import BashOperator

with DAG('salon_release', start_date=datetime(2024,1,1,tzinfo=timezone.utc),
         schedule=None, catchup=False, max_active_runs=1,
         params={'version':Param('candidate',enum=['baseline','stable','candidate'])}) as dag:
    previous = None
    for step in ('prepare','evaluate','validate','publish'):
        task = BashOperator(task_id=step, cwd=os.environ['SALON_ROOT'],
            bash_command=f'.venv/bin/python pipeline.py {step} "$VERSION" "$JOB"',
            env={'VERSION':'{{ params.version }}','JOB':'af{{ dag_run.id }}','TRACK':'1'},
            append_env=True)
        if previous is not None:
            previous >> task
        previous = task
