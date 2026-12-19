#!/bin/bash
set -euo pipefail
url=http://127.0.0.1:8000
ready=0
for attempt in {1..30}; do
  if curl -fs --max-time 2 "$url/health" | grep -q '"ok"'; then
    ready=1
    break
  fi
  sleep 1
done
if [ "$ready" != 1 ]; then
  echo "Health check failed" >&2
  exit 1
fi
echo "Health OK: $1"
curl -fsS "$url/version" | grep "$1-"
check_prediction() {
  result=$(curl -fsS -H 'Content-Type: application/json' -d "{\"text\":\"$1\"}" "$url/predict")
  echo "$result" | grep '"request_id"' | grep -F "\"result\":\"$2\""
}
check_prediction 'сколько стоит массаж' price
check_prediction 'хочу записаться' book
check_prediction 'отмените мою запись' change
test "$(curl -s -o /dev/null -w '%{http_code}' -H 'Content-Type: application/json' -d '{"text":""}' "$url/predict")" = 422
