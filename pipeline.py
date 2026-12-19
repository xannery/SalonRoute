import csv
import hashlib
import json
import os
import platform
import subprocess
import sys
import uuid
from pathlib import Path
from model import LABELS, FEATURES, train, predict

ROOT = Path('runtime')


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.' + uuid.uuid4().hex)
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')
    tmp.replace(path)


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(d):
    rows = {}
    for name in ('train', 'eval'):
        with open(f'data/{name}.csv', encoding='utf8') as f:
            rows[name] = list(csv.DictReader(f))
    cases = rows['eval']
    assert len(set(r['id'] for r in cases)) == len(cases) == 18
    assert not {r['text'] for r in cases}.intersection(r['text'] for r in rows['train'])
    assert all(sum(r['expected'] == k for r in cases) == 5 for k in LABELS)
    paths = ['data/train.csv', 'data/eval.csv', 'gate.json', 'model.py', 'pipeline.py',
             'api.txt', 'requirements.txt']
    rows['hashes'] = {p: digest(Path(p)) for p in paths}
    rows['gate'] = read(Path('gate.json'))
    save(d/'inputs.json', rows)


def evaluate(d, version):
    data = read(d/'inputs.json')
    model = train(data['train'], version)
    save(d/'model.json', model)
    matrix = {k: dict.fromkeys((*LABELS, 'review', 'reject'), 0) for k in (*LABELS, 'reject')}
    for r in data['eval']:
        try:
            result = predict(model, r['text'])
        except ValueError:
            result = 'reject'
        matrix[r['expected']][result] += 1
        r['actual'] = result
    hits = [matrix[k][k] for k in LABELS]
    metrics = dict(accuracy=sum(hits)/15, min_correct_per_class=min(hits),
                   invalid_recall=matrix['reject']['reject']/3)
    report = dict(version=version, metrics=metrics, matrix=matrix, cases=data['eval'],
                  hashes=data['hashes'], model_sha=digest(d/'model.json'), gate=data['gate'],
                  python=platform.python_version(), features=FEATURES[version], alpha=1,
                  commit=subprocess.check_output(['git','rev-parse','HEAD'], text=True).strip())
    save(d/'report.json', report)
    print(version, metrics, [r['id']+':'+r['actual'] for r in data['eval'] if r['actual'] != r['expected']])


def passed(report):
    return all(report['metrics'][k] >= v for k,v in report['gate'].items())


def validate(d):
    report = read(d/'report.json')
    if not passed(report):
        raise SystemExit('BLOCKED by gate')
    save(d/'approved.json', digest(d/'report.json'))


def publish(d):
    report = read(d/'report.json')
    if (not passed(report) or read(d/'approved.json') != digest(d/'report.json')
            or digest(d/'model.json') != report['model_sha']
            or any(digest(Path(p)) != h for p,h in report['hashes'].items())):
        raise SystemExit('Unverified inputs')
    model = read(d/'model.json')
    model.update(sha=report['model_sha'], commit=report['commit'], run_id=report.get('run_id'))
    if report.get("run_id"):
        from tracking import register
        register(d)
    save(ROOT/'releases'/(report['version']+'.json'), model)


if __name__ == '__main__':
    step, version, job = sys.argv[1:]
    assert version in FEATURES and job.isalnum()
    d = ROOT/'jobs'/job/version
    if step in ('prepare','all'):
        prepare(d)
    if step in ('evaluate','all'):
        evaluate(d, version)
        if os.getenv('TRACK') == '1':
            from tracking import track
            track(d)
    if step in ('validate','all'):
        validate(d)
    if step in ('publish','all'):
        publish(d)
