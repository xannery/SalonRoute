#!/bin/bash
set -eu
url=http://127.0.0.1:8000
curl -fsS --retry 10 --retry-connrefused --retry-delay 1 "$url/health" | grep '"ok"'
curl -fsS "$url/version" | grep "$1-"
for text in 'сколько стоит массаж' 'хочу записаться' 'отмените мою запись'; do
  curl -fsS -H 'Content-Type: application/json' -d "{\"text\":\"$text\"}" "$url/predict" | grep '"request_id"' | tee /dev/stderr | grep -E '"result":"(book|change|price)"'
done
test "$(curl -s -o /dev/null -w '%{http_code}' -H 'Content-Type: application/json' -d '{"text":""}' "$url/predict")" = 422
