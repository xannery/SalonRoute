#!/bin/bash
set -eu
python -m unittest test_gate
for version in stable candidate; do
  python pipeline.py all "$version" verify
done
python -m pytest -q
