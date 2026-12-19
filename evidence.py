"""Audit the latest four DAG runs against SQLite, Registry and local predictions."""
import sqlite3
import mlflow
import pandas as pd
from pipeline import ROOT, Path, read, save, passed

db = sqlite3.connect(ROOT/'airflow/airflow.db')
mlflow.set_tracking_uri('sqlite:///runtime/mlflow.db')
runs = db.execute("select id,run_id,state from dag_run where dag_id='salon_release' order by id desc limit 4").fetchall()
assert len(runs) == 4
audit = []
for (job,run,state), version in zip(reversed(runs), ['stable','baseline','candidate','candidate']):
    tasks = dict(db.execute("select task_id,state from task_instance where dag_id='salon_release' and run_id=?", (run,)))
    d = ROOT/'jobs'/f'af{job}'/version
    r = read(d/'report.json')
    ok = version != 'baseline'
    assert passed(r) == ok
    assert state == ('success' if ok else 'failed')
    assert tasks == dict(prepare='success',evaluate='success',validate='success' if ok else 'failed',
                         publish='success' if ok else 'upstream_failed')
    record = mlflow.get_run(r['run_id'])
    assert record.info.status == 'FINISHED' and record.data.metrics == r['metrics']
    row = dict(dag=run, tasks=tasks, state=state, model=version, run=r['run_id'],
               experiment=record.info.experiment_id, sha=r['model_sha'])
    if ok:
        v = read(d/'registry.json')['registry']
        assert mlflow.MlflowClient().get_model_version('SalonRoute',v).run_id == r['run_id']
        model = mlflow.pyfunc.load_model(f'models:/SalonRoute/{v}')
        cases = pd.DataFrame([c for c in r['cases'] if c['category'] != 'invalid'])
        assert list(model.predict(cases[['text']])) == list(cases.actual)
        row.update(registry=v, matching_predictions=len(cases))
    else:
        assert not (d/'registry.json').exists()
    audit.append(row)
    save(ROOT/'audit'/(version+'.json'), r)
assert audit[-1]['sha'] == audit[-2]['sha']
save(ROOT/'audit'/'airflow.json',audit)
print('Verified DAG runs, Registry and repeated model hash')
