import json
import os
import time
import uuid
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, field_validator
from model import predict, check

app = FastAPI(title='SalonRoute')
name = os.getenv('MODEL_VERSION', 'candidate')
if name not in ('candidate', 'stable'):
    raise RuntimeError('Unknown release')
model = json.loads(Path(f'runtime/releases/{name}.json').read_text())
version = name + '-' + model['sha'][:12]


class Message(BaseModel):
    model_config = ConfigDict(extra='forbid')
    text: str

    @field_validator('text')
    @classmethod
    def validate_text(cls, value):
        return check(value)


class Answer(BaseModel):
    result: str
    version: str
    request_id: str


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({'detail':'Нужен только text на русском, 1–500 символов без разметки',
                         'request_id':request.state.id}, status_code=422)


@app.middleware('http')
async def log(request: Request, call_next):
    start = time.perf_counter()
    request.state.id = uuid.uuid4().hex
    try:
        response = await call_next(request)
    except Exception:
        response = JSONResponse({'detail':'Ошибка обработки','request_id':request.state.id}, status_code=500)
    response.headers['X-Request-ID'] = request.state.id
    print(json.dumps(dict(request_id=request.state.id, ts=time.time(), version=version,
                          status=response.status_code, route=getattr(request.scope.get('route'),'path','other'),
                          ms=round((time.perf_counter()-start)*1000,4),
                          chars=getattr(request.state,'chars',None),
                          inference_ms=getattr(request.state,'elapsed',None),
                          result=getattr(request.state,'result',None))), flush=True)
    return response


@app.get('/health')
def health():
    return {'status':'ok'}


@app.get('/version')
def info():
    return dict(version=version, commit=model['commit'], run_id=model['run_id'])


@app.post('/predict')
def classify(body: Message, request: Request) -> Answer:
    request.state.chars = len(body.text)
    start = time.perf_counter()
    request.state.result = predict(model, body.text)
    request.state.elapsed = round((time.perf_counter()-start)*1000,5)
    return Answer(result=request.state.result, version=version, request_id=request.state.id)
