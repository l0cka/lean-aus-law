# lean-aus-law

Formal structural verification and mechanical defect auditing for **Australian Commonwealth legislation**, inspired by [`lexifina/lean-us-law`](https://github.com/lexifina/lean-us-law).

`lean-aus-law` ingests official compilations of all **In-Force Principal Commonwealth Acts** (plus the *Commonwealth of Australia Constitution Act* and the complete Federal Register historical Act/Instrument tombstone index) as at a pinned point-in-time snapshot (**`2026-12-09`**), parses Office of Parliamentary Counsel (OPC) EPUB/XHTML and Word XML renditions into typed provision trees, resolves Australian statutory citations under *Acts Interpretation Act 1901* (Cth) scoping rules, proves structural and cross-reference faults inside the **Lean 4** proof kernel (`rfl` definitional kernel reduction, literally zero axioms — not even `propext`), and exports verified defect datasets under [`results/`](results/SCHEMA.md).

## Validation Tiers

1. **`proved` (`results/proved.jsonl`, `results/proved.csv`)** — Defects formally proved by a compiled Lean 4 theorem in `AusLaw.Proofs.*` with an empty axiom footprint (`#print axioms` reports no axioms, no `sorry`, and no `native_decide` / `Lean.ofReduceBool`):
   - `dangling_internal_ref`: An active provision cites an internal section, subsection, paragraph, subparagraph, Part, Division, Subdivision, Schedule, or clause absent from the active compilation tree.
   - `repealed_internal_ref`: An active provision cites an internal section/provision recorded in Endnote 4 as repealed or expired (`rep` / `exp`).
   - `repealed_target_act`: An active provision cites another Commonwealth Act or Instrument whose Register status as at the snapshot date is `Repealed`, `Ceased`, or `NeverEffective`.
   - `dangling_external_ref` / `repealed_target_provision`: An active provision cites a specific provision of another in-force Commonwealth Principal Act that is absent or Endnote-4-repealed in that target Act's compilation as at the snapshot date.
   - `duplicate_sibling_number`: Two active sibling provisions under the same parent share an identical provision designator (typically introduced when concurrent amending Acts insert the same section or paragraph number).

2. **`mechanical` (`results/mechanical.jsonl`, `results/mechanical.csv`)** — Deterministic AST, Endnote, definition-scope, and lifecycle defects extracted directly from official OPC markup:
   - `opc_misdescribed_amendment_unincorporated`: Endnote 4 entries marked `(md not incorp)` where an enacted amendment could not be given effect by First Parliamentary Counsel.
   - `opc_misdescribed_amendment`: Endnote 4 entries marked `(md)` recording misdescribed amendments corrected editorially.
   - `unincorporated_commenced_amendments`: Register metadata flags `hasCommencedUnincorporatedAmendments` or compilation `hasUnincorporatedAmendments` on an in-force Principal Act.
   - `missing_dictionary_term`: An OPC bold-italic defined-term marker or signpost (`see section ...` / Dictionary lookup) with no matching definition in the Act's Dictionary or interpretation scope.
   - `duplicate_definition_in_scope`: Multiple conflicting definitions of the exact same term within the same Act-wide Dictionary or interpretation section.
   - `outdated_short_title_ref`: An active provision cites another in-force Commonwealth Act under a superseded historical Short Title recorded in the target's `nameHistory`.

## Architecture & Host Split

- **Authoring & Fixture Gate (MacBook or any dev host)**:
  - `./scripts/check_fixtures.sh` runs deterministic `pytest` unit and OPC fixture tests offline.
  - `lake build` compiles `AusLaw` (`AusLaw.Kernel.Types`, `AusLaw.Kernel.Check`, `AusLaw.SmokeTest`) and `auslaw-verify`.
- **Full-Corpus Snapshot & Kernel Proof Build (Argus)**:
  - `./scripts/argus_run_snapshot.sh 2026-12-09` performs polite throttled fetching against `https://api.prod.legislation.gov.au/v1/`, parses all in-force Principal Act compilations, generates per-Act sharded binary-search-tree Lean modules (`AusLaw/Acts/<SeriesId>.lean`) and theorem shards (`AusLaw/Proofs/<SeriesId>.lean`), compiles `lake build AusLawGen`, verifies empty `#print axioms` on every fault theorem, and writes `results/`.

See [`docs/architecture.md`](docs/architecture.md) for the OPC parser grammar, citation scoping rules, and Lean 4 kernel design, and [`results/SCHEMA.md`](results/SCHEMA.md) for the exported dataset specification.
