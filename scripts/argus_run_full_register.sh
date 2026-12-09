#!/usr/bin/env bash
set -euo pipefail

SNAPSHOT_DATE="${1:-2026-12-09}"
MIN_INTERVAL="${2:-0.40}"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

export PATH="${HOME}/.elan/bin:${HOME}/.local/bin:/usr/local/bin:${PATH}"
export PYTHONPATH="${ROOT_DIR}/python"

if [[ ! -d "${ROOT_DIR}/.venv" ]]; then
  uv venv "${ROOT_DIR}/.venv"
fi
uv pip install --python "${ROOT_DIR}/.venv/bin/python" -e ".[dev]"

"${ROOT_DIR}/scripts/check_fixtures.sh"

"${ROOT_DIR}/.venv/bin/python" -m auslaw_pipeline.cli --root "${ROOT_DIR}" fetch \
  --as-of "${SNAPSHOT_DATE}" \
  --min-interval "${MIN_INTERVAL}" \
  --include-legislative-instruments

"${ROOT_DIR}/.venv/bin/python" -m auslaw_pipeline.cli --root "${ROOT_DIR}" prepare-lean \
  --as-of "${SNAPSHOT_DATE}" \
  --only-referenced-acts

lake build AusLaw auslaw-verify AusLawGen auslaw-audit

VERIFIED_JSON="${ROOT_DIR}/data/snapshots/${SNAPSHOT_DATE}/verified_theorems.json"
lake exe auslaw-audit AusLawGen "${VERIFIED_JSON}"

"${ROOT_DIR}/.venv/bin/python" -m auslaw_pipeline.cli --root "${ROOT_DIR}" export \
  --as-of "${SNAPSHOT_DATE}" \
  --verified-theorems "${VERIFIED_JSON}"
