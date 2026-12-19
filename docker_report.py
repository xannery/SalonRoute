"""Validate saved Docker smoke logs and retain only service telemetry."""
import json
import subprocess
import sys
from pipeline import ROOT, Path, read, save

for name in ('candidate','stable'):
    log = ROOT/(name+'.jsonl')
    rows = [json.loads(line) for line in log.read_text().splitlines() if line.startswith('{')]
    assert all(r['version'] == name+'-'+read(Path('artifacts')/(name+'.json'))['model_sha'][:12] for r in rows)
    assert any(r['route']=='/health' and r['status']==200 for r in rows)
    assert any(r['route']=='/version' and r['status']==200 for r in rows)
    assert [(r['status'],r['result']) for r in rows if r['route']=='/predict'] == [
        (200,'price'), (200,'book'), (200,'change'), (422,None)]
    summary = json.loads(subprocess.check_output([sys.executable,'monitor.py',str(log)]))
    save(Path('artifacts')/f'docker-{name}.json', dict(image='salonroute:1.0', summary=summary, requests=rows))
    print(name,summary)
