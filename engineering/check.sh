#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 -m venv "$work/env"
source "$work/env/bin/activate"
python -m pip install -e . pytest matplotlib 'numpy<3' 'pandas<3' scikit-learn scipy pyarrow 'fastapi==0.115.14' 'httpx==0.28.1'
python -m lab.run --mode storm
python -m pytest tests benchmark -q
