#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

export PYTHONPATH="${ROOT_DIR}/python"

if [[ -x "${ROOT_DIR}/.venv/bin/pytest" ]]; then
  "${ROOT_DIR}/.venv/bin/pytest" tests -q
elif command -v pytest >/dev/null 2>&1; then
  pytest tests -q
else
  python3 -m unittest discover -s tests -p "test_*.py" -v
fi
