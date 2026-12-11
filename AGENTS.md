# Repository Contract (`lean-aus-law`)

## Code and Documentation Rules

- **No comments in code**: Write zero comments or docstrings in `.py`, `.lean`, or `.sh` files (shebangs such as `#!/usr/bin/env python3` and `#!/usr/bin/env bash` are exempt). Record all design rationale, contracts, OPC style mappings, and caveats in `docs/architecture.md`, `README.md`, or `results/SCHEMA.md`.
- **Host workload placement**:
  - Local workstation: authoring, documentation, and fast offline fixture checks (`./scripts/check_fixtures.sh`).
  - Dedicated Linux build host: Federal Register snapshot harvests, full-corpus AST parsing, and parallel `lake build AusLawGen` Lean 4 proof compilation.
- **Federal Register politeness**:
  - Respect `https://api.prod.legislation.gov.au/v1/` and `legislation.gov.au` throttling limits. Never disable rate limiting or caching in `auslaw_pipeline.fetch`; keep SQLite/content-addressed download state resumable and idempotent.
- **Zero-axiom kernel invariant**:
  - No row may be written to `results/proved.jsonl`, `results/proved.csv`, `results/hazards.jsonl`, or `results/hazards.csv` unless its named `lean_theorem` compiled in `AusLawGen`, passed `AusLaw/AxiomAudit.lean` (`lake exe auslaw-audit`) with zero axioms (`[]` — forbidding `sorry`, `axiom`, `propext`, `Classical.choice`, `Quot.sound`, and `native_decide` / `Lean.ofReduceBool`), and was verified by `auslaw_pipeline.export`.
