import json
import sys
import statistics
import math
from pathlib import Path

rows = [json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines() if line.startswith('{')]
pred = [r for r in rows if r['route']=='/predict']
times = sorted(r['ms'] for r in pred)
inference = [r['inference_ms'] for r in pred if r['inference_ms'] is not None]
assert len(rows) == len({r['request_id'] for r in rows})
print(json.dumps(dict(requests=len(rows), predict=len(pred), errors_422=sum(r['status']==422 for r in rows),
                      errors_5xx=sum(r['status']>=500 for r in rows),
                      predict_p95_ms=times[math.ceil(.95*len(times))-1],
                      mean_inference_ms=round(statistics.mean(inference),5),
                      max_chars=max(r['chars'] or 0 for r in rows)),indent=2))
