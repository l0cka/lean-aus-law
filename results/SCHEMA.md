# `results/` Dataset Schema (`lean-aus-law`)

All files in `results/` correspond to a single deterministic Federal Register of Legislation point-in-time snapshot (`snapshot_date`, e.g. `"2026-12-09"`), covering **in-force Commonwealth Principal Acts, the Constitution, and Legislative Instruments** (`82,355` indexed Principal series and `24,840` in-force compilations in the `2026-12-09` snapshot).

## Files

| File | Description |
| :--- | :--- |
| `results/proved.jsonl` & `results/proved.csv` | Structural and cross-reference faults formally proved by a compiled, zero-axiom Lean 4 theorem in `AusLaw.Proofs.*`. |
| `results/mechanical.jsonl` & `results/mechanical.csv` | Deterministic AST, OPC Endnote 4, definition-scope, and title-history faults extracted from official compilation markup and Register metadata. |
| `results/hazards.jsonl` & `results/hazards.csv` | Definition binding hazards: places where an inherited definition can change meaning inside a Part, Division or section. Each row is backed by a compiled, zero-axiom Lean 4 theorem in `AusLaw.Hazards.*`. Hazards are not faults and are not counted in any fault total. |
| `results/summary.json` | Snapshot corpus totals (Principal series indexed, in-force compilations parsed, provisions, citations checked) and defect breakdowns by `basis`, `family`, `kind`, and top instruments, plus a `hazards` block (total, instruments affected, breakdowns by `context` and `changed_qualifier`, top instruments). |

## Record Columns (`proved.*` and `mechanical.*`)

| Column | Type | Nullable | Description |
| :--- | :--- | :--- | :--- |
| `fault_id` | `string` | No | Deterministic identifier (`auslaw-<basis>-<12-hex-sha256>`). |
| `snapshot_date` | `string` | No | ISO-8601 date (`YYYY-MM-DD`) of the Register snapshot. |
| `basis` | `string` | No | `"proved"` or `"mechanical"`. |
| `context` | `string` | No | `"operative"` (live substantive provision) or `"transitional"` (transitional/consequential/saving Act or instrument, Part, Schedule, or historical framing clause). |
| `family` | `string` | No | `"cross_reference"`, `"logic"`, `"structure"`, `"editorial"`, `"lifecycle"`, or `"definition"`. |
| `kind` | `string` | No | Specific defect code (see table below). |
| `source_series_id` | `string` | No | Federal Register Title ID of the Act or instrument containing the fault (e.g. `"C2004A00818"`). |
| `source_compilation_id` | `string` | No | Federal Register Version/Compilation ID in force on `snapshot_date` (e.g. `"C2026C00117"`). |
| `source_act_title` | `string` | No | Official Short Title of the source Act or instrument. |
| `source_path` | `string` | No | Canonical slash path of the provision (e.g. `"/s/45/ss/2/p/a"` or `"/sch/2/s/18/ss/1"`). |
| `source_citation` | `string` | No | Human-readable Australian legal citation. |
| `register_url` | `string` | No | Direct `https://www.legislation.gov.au/<compilation_id>` link to the pinned compilation. |
| `raw_reference_text` | `string` | No | Verbatim statutory span or Endnote entry evidencing the defect. |
| `sentence_context` | `string` | No | Enclosing statutory sentence (up to 360 chars) for direct prose verification. |
| `target_series_id` | `string` | Yes | Resolved target Federal Register Title ID (for cross-reference faults). |
| `target_act_title` | `string` | Yes | Resolved target Act or instrument title. |
| `target_path` | `string` | Yes | Resolved canonical target provision path (e.g. `"/s/19BA"`). |
| `evidence` | `string` | No | Diagnostic witness (repeal history, missing path, duplicate count, or OPC Endnote 4 note). |
| `lean_theorem` | `string` | Yes | Fully qualified Lean 4 theorem name (non-null and axiom-audited for every `"proved"` row). |

## Fault Kinds

### `basis = "proved"`
- `dangling_internal_ref` (`family = "cross_reference"`): Target path within the same Act or instrument does not exist in its compiled AST or Endnote 4 tombstones.
- `repealed_internal_ref` (`family = "cross_reference"`): Target path within the same Act or instrument is absent from active body provisions and explicitly recorded as `rep` / `exp` in Endnote 4.
- `repealed_target_act` (`family = "cross_reference"`): Cited Commonwealth Act or Legislative Instrument has Register status `Repealed`, `Ceased`, or `NeverEffective` as at `snapshot_date`.
- `dangling_external_ref` (`family = "cross_reference"`): Cited target Act or Legislative Instrument is `InForce`, and the cited provision path is absent from its compiled AST.
- `repealed_target_provision` (`family = "cross_reference"`): Cited target Act or Legislative Instrument is `InForce`, and the cited provision path is recorded as `rep` / `exp` in the target Act or instrument's Endnote 4.
- `duplicate_sibling_number` (`family = "structure"`): Multiple active sibling provisions share the exact same canonical path designator (`siblingCount > 1`).
- `phantom_imported_definition` (`family = "logic"`): Active definition explicitly imports a term from an in-force target Act or instrument (`"has the same meaning as in <Target>"`), and the target Act or instrument defines no such term in its definitions, headings, or prose (`isPhantomImportedDef`).
- `circular_definition` (`family = "logic"`): Closed redirect cycle in the extracted definition graph with no grounding base case (`isCircularDefCycle`).
- `unsatisfiable_numeric_interval` (`family = "logic"`): Conjunctive numeric or temporal bounds in one clause admit no natural-number solution (`isUnsatisfiableInterval`).
- `numeric_boundary_gap` (`family = "logic"`): Adjacent strict sibling bounds (`< w` and `> w`) leave exact boundary witness `w` uncovered (`isBoundaryGapWitness`).
- `numeric_boundary_overlap` (`family = "logic"`): Adjacent inclusive sibling bounds (`<= w` and `>= w`) with distinct outcomes collide at exact witness `w` (`isBoundaryOverlapWitness`).

### `basis = "mechanical"`
- `opc_misdescribed_amendment_unincorporated` (`family = "editorial"`): Endnote 4 records `(md not incorp)` for an enacted amendment that could not be incorporated.
- `opc_misdescribed_amendment` (`family = "editorial"`): Endnote 4 records `(md)` for a misdescribed amendment given editorial effect.
- `unincorporated_commenced_amendments` (`family = "lifecycle"`): Register flags commenced unincorporated amendments on an in-force compilation as at `snapshot_date`.
- `missing_dictionary_term` (`family = "definition"`): A signpost or `*asterisked*` defined-term usage in a Dictionary Act or instrument lacks a matching definition entry.
- `duplicate_definition_in_scope` (`family = "definition"`): Duplicate defined term declared multiple times within the same instrument-wide interpretation/Dictionary section.
- `outdated_short_title_ref` (`family = "lifecycle"`): Active provision cites a renamed in-force Commonwealth Act or Legislative Instrument by a former Short Title from `nameHistory`.

## Hazard Columns (`hazards.*`)

No row may be written unless its `lean_theorem` compiled in `AusLawGen` and passed the zero-axiom audit. The theorem proves that the extracted definition tables contain the hazard shape; it does not prove the tables match the text. Detection rules and measured precision are in `docs/architecture.md` section 6.

| Column | Type | Description |
| :--- | :--- | :--- |
| `hazard_id` | `string` | Deterministic identifier (`auslaw-hazard-<12-hex-sha256>`). |
| `snapshot_date` | `string` | ISO-8601 date of the Register snapshot. |
| `kind` | `string` | `"definition_binding_hazard"`. |
| `context` | `string` | `"operative"` or `"transitional"`, classified at the changed definition. |
| `source_series_id` | `string` | Federal Register Title ID of the instrument. |
| `source_compilation_id` | `string` | Compilation ID in force on `snapshot_date`. |
| `source_act_title` | `string` | Official Short Title. |
| `register_url` | `string` | Link to the pinned compilation. |
| `scope_path` | `string` | The Part, Division or section in which the meaning can change (e.g. `"/pt/3"`, `"/s/45"`). |
| `inherited_term` | `string` | The term defined higher up and used in `scope_path`. |
| `inherited_scope_path` | `string` | Where `inherited_term` is defined (`"/"` is the whole instrument). |
| `inherited_definition_path` | `string` | Canonical path of that definition. |
| `inherited_definition_citation` | `string` | Human-readable citation of that definition. |
| `inherited_definition_text` | `string` | Its text (up to 700 chars). |
| `changed_term` | `string` | The term used by the inherited definition and defined again in `scope_path`. |
| `changed_qualifier` | `string` | How `scope_path` defines it: `means`, `includes`, `excludes`, `deemsPos`, `deemsNeg`, `import`, `signpost` or `other`. |
| `changed_definition_path` | `string` | Canonical path of the definition in `scope_path`. |
| `changed_definition_citation` | `string` | Human-readable citation of that definition. |
| `changed_definition_text` | `string` | Its text (up to 700 chars). |
| `usage_path` | `string` | A provision in `scope_path` that uses `inherited_term`. |
| `usage_citation` | `string` | Human-readable citation of that provision. |
| `usage_text` | `string` | Lower-cased words around the first use that meets the hazard conditions. |
| `evidence` | `string` | One-sentence statement of the hazard. |
| `lean_theorem` | `string` | Fully qualified Lean 4 theorem name, axiom-audited. |

The question each row poses: when `inherited_term` is applied in `scope_path`, does `changed_term` inside its definition take the meaning it has in `scope_path` (read-in) or the meaning it has at `inherited_scope_path` (lexical)?

## Data Source & Commonwealth Copyright Attribution (CC BY 4.0)

Verbatim statutory excerpts, official titles, and compilation metadata in `results/*.{jsonl,csv}` and `results/summary.json` are sourced from the official [Federal Register of Legislation](https://www.legislation.gov.au) (Office of Parliamentary Counsel, Commonwealth of Australia) and redistributed under the [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/) licence. Each record links directly to its pinned compilation via `register_url`.
