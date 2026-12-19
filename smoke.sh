#!/bin/bash
set -euo pipefail
url=http://127.0.0.1:8000
curl -fsS --retry 10 --retry-connrefused --retry-delay 1 "$url/health" | grep '"ok"'
curl -fsS "$url/version" | grep "$1-"
check_prediction() {
  result=$(curl -fsS -H 'Content-Type: application/json' -d "{\"text\":\"$1\"}" "$url/predict")
  echo "$result" | grep '"request_id"' | grep -F "\"result\":\"$2\""
}
check_prediction 'сколько стоит массаж' price
check_prediction 'хочу записаться' book
check_prediction 'отмените мою запись' change
test "$(curl -s -o /dev/null -w '%{http_code}' -H 'Content-Type: application/json' -d '{"text":""}' "$url/predict")" = 422
