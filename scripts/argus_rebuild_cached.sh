#!/usr/bin/env bash
set -euo pipefail

SNAPSHOT_DATE="${1:-2026-12-09}"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

export PATH="${HOME}/.elan/bin:${HOME}/.local/bin:/usr/local/bin:${PATH}"
export PYTHONPATH="${ROOT_DIR}/python"

"${ROOT_DIR}/scripts/check_fixtures.sh"

"${ROOT_DIR}/.venv/bin/python" -m auslaw_pipeline.cli --root "${ROOT_DIR}" prepare-lean \
  --as-of "${SNAPSHOT_DATE}" \
  --only-referenced-acts

lake build AusLaw auslaw-verify AusLawGen auslaw-audit

VERIFIED_JSON="${ROOT_DIR}/data/snapshots/${SNAPSHOT_DATE}/verified_theorems.json"
lake exe auslaw-audit AusLawGen "${VERIFIED_JSON}"

"${ROOT_DIR}/.venv/bin/python" -m auslaw_pipeline.cli --root "${ROOT_DIR}" export \
  --as-of "${SNAPSHOT_DATE}" \
  --verified-theorems "${VERIFIED_JSON}"
