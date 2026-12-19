FROM python:3.11-slim
WORKDIR /service
COPY api.txt .
RUN pip install --no-cache-dir -r api.txt
COPY model.py app.py ./
COPY runtime/releases/candidate.json runtime/releases/stable.json runtime/releases/
USER 10001
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8000","--no-access-log"]
