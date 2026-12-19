import pytest
from fastapi.testclient import TestClient
import app

client = TestClient(app.app)


def test_api():
    assert client.get('/health').json() == {'status':'ok'}
    version = client.get('/version').json()['version']
    response = client.post('/predict', json={'text':'сколько стоит массаж'})
    assert response.json() == dict(result='price', version=version,
                                   request_id=response.headers['x-request-id'])


@pytest.mark.parametrize('body',[{}, {'text':123}, {'text':' '}, {'text':'я'*501},
                                 {'text':'<script>секрет</script>'}, {'text':'тест','extra':1}])
def test_bad_input(body, monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(app, 'predict', lambda *args: calls.append(args))
    response = client.post('/predict', json=body)
    assert response.status_code == 422 and not calls
    assert 'секрет' not in response.text + capsys.readouterr().out
