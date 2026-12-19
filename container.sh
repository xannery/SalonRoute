#!/bin/bash
set -eu
docker build -t salonroute:1.0 .
for version in candidate stable; do
  id=$(docker run -d --memory=512m --cpus=1 -p 127.0.0.1:8000:8000 -e MODEL_VERSION="$version" salonroute:1.0)
  trap 'docker rm -f "$id"' EXIT
  bash smoke.sh "$version"
  docker logs "$id" > "runtime/$version.jsonl"
  docker rm -f "$id"
  trap - EXIT
done
echo "OK: candidate + stable"
