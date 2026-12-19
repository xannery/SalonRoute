#!/bin/bash
set -eu
cd "$(dirname "$0")"
docker build -t salonroute:1.0 .
cleanup() {
  docker logs "$id" > "runtime/$version.jsonl" 2> "runtime/$version.stderr" || true
  docker rm -f "$id" >/dev/null || true
}
for version in candidate stable; do
  id=$(docker run -d --memory=512m --cpus=1 -p 127.0.0.1:8000:8000 -e MODEL_VERSION="$version" salonroute:1.0)
  trap cleanup EXIT
  if ! bash smoke.sh "$version"; then
    docker inspect -f '{{.State.Status}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}}' "$id"
    docker logs --tail 30 "$id"
    exit 1
  fi
  cleanup
  trap - EXIT
done
echo "OK: candidate + stable"
