import mlflow
from pipeline import read, save, passed, ROOT
from model import predict


class Router(mlflow.pyfunc.PythonModel):
    def load_context(self, context):
        import json
        with open(context.artifacts['weights']) as f:
            self.model = json.load(f)

    def predict(self, context, model_input):
        return [predict(self.model, t) for t in model_input['text']]


def track(d):
    r = read(d/'report.json')
    mlflow.set_tracking_uri('sqlite:///runtime/mlflow.db')
    mlflow.set_experiment('SalonRoute')
    with mlflow.start_run(run_name=r['version']) as run:
        r['run_id'] = run.info.run_id
        mlflow.set_tags({'git':r['commit'], 'eval':r['hashes']['data/eval.csv'],
                         'train':r['hashes']['data/train.csv'], 'passed':str(passed(r))})
        mlflow.log_params({k:r[k] for k in ('alpha','features','python','version','model_sha')})
        mlflow.log_params({'command':f'TRACK=1 python pipeline.py all {r["version"]} {d.parent.name}',
                           'mlflow':mlflow.__version__})
        mlflow.log_metrics(r['metrics'])
        mlflow.pyfunc.log_model('router', python_model=Router(), artifacts={'weights':str(d/'model.json')},
                               code_paths=['model.py','tracking.py','pipeline.py'],
                               pip_requirements=['mlflow==2.22.0','cloudpickle=='+__import__('cloudpickle').__version__])
        save(d/'report.json', r)
        for file in (d/'report.json',d/'inputs.json','requirements.txt','api.txt'):
            mlflow.log_artifact(str(file))


def register(d):
    mlflow.set_tracking_uri('sqlite:///runtime/mlflow.db')
    r = read(d/'report.json')
    v = mlflow.register_model('runs:/'+r['run_id']+'/router','SalonRoute')
    save(d/'registry.json', dict(run_id=r['run_id'], registry=v.version, version=r['version']))
