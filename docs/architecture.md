# `lean-aus-law` Architecture

## 1. Point-in-Time Snapshot Selection (`--as-of YYYY-MM-DD`)

The Federal Register of Legislation Public API (`https://api.prod.legislation.gov.au/v1/`, OpenAPI 3.0.4) exposes OData metadata and binary compilation packages without authentication:

1. **Principal Series Tombstone Index**:
   - Queries `/v1/Titles?$filter=isPrincipal eq true and seriesType eq 'Act'` (all Principal Commonwealth Acts since 1901, both `InForce` and `Repealed`/`Ceased`), `/v1/Titles?$filter=name eq 'Commonwealth of Australia Constitution Act'` (`C2004Q00685`), and Principal Regulations (`seriesType eq 'SR'` and `seriesType eq 'SLI'`), supplemented by cached exact-name lookups for any explicitly cited Legislative Instrument.
   - Evaluates each Title's status **as at `--as-of`** using `makingDate` and `statusHistory` transitions (`start <= as_of`), so an Act repealed after `--as-of` remains `inForce` for that snapshot and an Act repealed on or before `--as-of` is classified as `repealed` / `ceased` with its repealing Act witness from `statusHistory[].reasons`.
   - Indexes both current `name` and every historical title in `nameHistory` (`start <= as_of`) so citations to renamed statutes (such as *Legislative Instruments Act 2003* -> *Legislation Act 2003* or *Trade Practices Act 1974* -> *Competition and Consumer Act 2010*) resolve to the continuing series ID under s 10 of the *Acts Interpretation Act 1901* (Cth).

2. **Compilation & Rendition Selection**:
   - Calls `/v1/versions/find(titleid='<id>',asat=YYYY-MM-DD)?$expand=documents` for each Principal Act (and the Constitution) in force on `--as-of`.
   - Filters `Documents` to `Type == 0` (`Primary`), groups by `(UniqueTypeNumber, VolumeNumber)` so multi-volume statutes (*Corporations Act 2001*, *Income Tax Assessment Act 1997*, *Social Security Act 1991*) retain all volumes in order, and selects the highest `RectificationVersionNumber` whose `Rectified` date does not exceed `--as-of` (or latest rectification of that pinned compilation when rectification metadata only repairs EPUB TOC formatting).
   - Prefers `.epub` (`Format == 3`), falling back to `.docx` (`Format == 1`, WordprocessingML `word/document.xml`) when an older compilation lacks an EPUB package.

## 2. OPC EPUB / WordprocessingML Structural Parser

OPC generates `.epub` XHTML 1.1 (`OEBPS/document_*/document_*.html`) directly from its authoritative Word compilation template (`styles.css`):

- **Front-matter & Endnote boundaries**:
  - Table of contents paragraphs (`TOC*`, `TOCHeading`, `TofSects*`) and running headers (`Header`, `Footer`) are skipped.
  - Parsing enters statutory body mode at `LongT`, the first `ActHead*`, or `Preamble`, and switches into Endnote mode at `ENotesHeading1` / `ENotesHeading2` (`Endnote 1` through `Endnote 4`).
- **Containment hierarchy**:
  - `ActHead1`..`ActHead10`, `DivisionMigration`, `SubDivisionMigration`, `SubPartCASA`, `ItemHead`, and `SubitemHead` update the active structural path stack (`ch`, `pt`, `div`, `sdiv`, `s`, `sch`, `cl`, `it`):
    - Headings matching `^Schedule\b` or `^The Schedule\b` reset the stack to `/sch/<id>` so internal Schedule chapters, parts, divisions, clauses, or sections (such as Schedule 2 to the *Competition and Consumer Act 2010*, the *Australian Consumer Law*) live under `/sch/2/...` and never collide with body `/s/...`.
    - Section headings extract `<span class="CharSectno">` (or leading section/clause designators supporting alphanumeric `15AAA` and hyphenated `995-1` numbers).
  - Body provision blocks attach under the active section/clause/item:
    - `subsection`: extracts leading `(<num>)` (`ss/<num>`); unnumbered single-paragraph sections remain on the enclosing `s/<num>` node; `subsection2` appends continuation prose to the active subsection without resetting child paragraphs.
    - `paragraph` -> `p/<designator>`, `paragraphsub` -> `sp/<designator>`, `paragraphsub-sub` -> `ssp/<designator>`, `Paragraphsub-sub-sub` -> `sssp/<designator>`.
    - Non-operative or auxiliary list classes (`SOPara`, `notepara`, `notetext`, `noteToPara`, `NoteToSubpara`, `Tablea`, `Tablei`, `BoxPara`) have their text and citations attached to the enclosing operative provision rather than creating false sibling `(a)`/`(i)` nodes.
- **Duplicate sibling numbering**:
  - When two operative siblings under the exact same parent emit identical canonical paths (for example, two active `s/34A` or `p/ba` provisions inserted by separate amending Acts), the parser increments `sibling_count` on that canonical path and records a `duplicate_sibling_number` witness for kernel verification.
- **Endnote 4 repealed tombstones & misdescribed amendments**:
  - Endnote 4 rows (`Provision affected` | `How affected`) whose final lifecycle event begins with `rep ` or `exp ` emit `ProvisionStatus.repealed` tombstones on their canonical path so references to repealed sections are kernel-proved as `repealed_target_provision` / `repealed_internal_ref`.
  - Entries containing `(md not incorp)` or `(md)` emit `opc_misdescribed_amendment_unincorporated` and `opc_misdescribed_amendment` mechanical findings.

## 3. Australian Statutory Citation Resolution

`auslaw_pipeline.citations` uses a zero-backtracking lexer (`tokenize_sentence`), a deterministic recursive-descent coordinated-designator parser, and a word-trie `TitleIndex.match_tokens` implementing Commonwealth drafting conventions and *Acts Interpretation Act 1901* relative scoping:

1. **Zero-backtracking tokenization & coordinated lists**:
   - Designators (`453B`, `105`, `353-1`, `(1)(a)(ii)`) and multi-word units (`sub-subparagraph`) are lexed as indivisible tokens so negative lookahead backtracking cannot truncate `453B` to `453` or match `subparagraph` inside `sub-subparagraph`.
   - Coordinated lists (`section 98A or 100 of that Act`, `paragraphs (1)(a) and (b)`) parse as a single coordinate sequence so trailing qualifiers (`of that Act`, `of the <Title>`) attach uniformly to every item.
2. **External target binding & context tagging**:
   - Trailing `"of the <Title>"` phrases match against the Federal Register word trie (current `name`, `nameHistory`, and built-in aliases for `Constitution`, `Criminal Code`, and `Australian Consumer Law`). Unknown external statute phrases (`of the ART Act`, `of that Act`) are consumed and excluded rather than falling back to internal resolution.
   - Every resolved citation is classified as `context = "operative"` or `context = "transitional"` based on source Act title, enclosing Part/Division/Schedule/section headings, and historical framing verbs (`established by`, `appointed under`, `old Act`, `immediately before`, `continues in existence`).
3. **Raw-EPUB falsification gate**:
   - Before emitting a missing-section fault, `reconcile_target_path` checks `target_act.raw_heading_tokens` extracted directly from non-Endnote body blocks. Any match is recorded to `parser_coverage_gaps.json` and excluded from `results/proved.*`.

## 4. Per-Act Sharded Lean 4 Proof Architecture (`AusLaw.Kernel`)

Inside Lean 4's pure trusted kernel reducer (`rfl` definitional reduction, without `native_decide` or even `propext` from `by decide`), `Array` indexing reduces via `List` traversal in $O(n)$ steps. To make pure zero-axiom kernel verification $O(\log n)$ (~12–15 reductions per proof) even on 25,000-provision statutes:

- `AusLaw.Kernel.Types` defines explicit inductive binary search trees (`ActTree` and `ProvTree`) keyed by bijective interned `Nat` IDs (`actIdx` and per-Act `pathIdx`) compared via primitive `Nat.beq` / `Nat.blt` and direct `Bool` pattern matches (zero `UInt32`/`Decidable`/`propext` dependencies).
- `codegen.py` constructs height-balanced BST literals in:
  - `AusLaw/Index/Acts.lean`: global `registerActs : ActTree` + `theorem register_acts_valid : isValidActTree registerActs = true := rfl`.
  - `AusLaw/Acts/<SeriesId>.lean`: per-Act `provs : ProvTree` + `theorem provs_valid : isValidProvTree provs = true := rfl`.
  - `AusLaw/Proofs/<SeriesId>.lean`: imports **only** `AusLaw.Index.Acts`, `AusLaw.Acts.<SeriesId>`, and referenced target Act modules, proving one theorem per fault via `⟨..., rfl⟩`.
- `AusLaw/AxiomAudit.lean` (`lake exe auslaw-audit`) runs Lean metaprogramming inspection (`CollectAxioms.collect`) over every generated `fault_*` constant in `AusLawGen` to guarantee zero axioms (`[]`) before `export.py` emits `results/proved.{jsonl,csv}`.

## 5. Scoped Definition Theory (`AusLaw.Theory`)

`AusLaw/Theory/StatutoryVerification.lean` is a general Lean 4 model of scoped statutory definitions. It uses only Lean core, and its smoke theorems in `AusLaw/Theory/SmokeTest.lean` sit under `AusLaw.SmokeTest.ScopedDefinitions`, so `auslaw-audit` checks them, and through them every theory theorem they use, for zero axioms. The theory's types stay outside the audited prefixes because Lean's generated `injEq` lemmas for structures use `propext`.

It is not yet connected to `codegen.py`: no `results/proved.*` row depends on it.

- **Domain**:
  - `ScopeHierarchy S` is a forest of scopes (Act, Part, Division, ...) given by `parent`.
  - A `DefClause` is `(id, scope, term, qualifier, body)`. `Qualifier` is `means`, `includes`, `excludes` ("does not include"), `deemsPos` ("is taken to be") or `deemsNeg` ("is taken not to be").
  - A body is a `DefExpr`: Boolean combinations of primitive predicates and references to defined terms. `termRef z none` reads term `z` in the scope where the body is being read; `termRef z (some s)` reads it in scope `s`.
- **Meaning** (`SatisfiesClosure`): an interpretation `I x d r e` says entity `e` falls within term `x` as defined at scope `d` and above, read in scope `r`. The meaning of `x` in scope `s` is the diagonal `I x s s`.
  - `I x d r e` holds when some ground fires and overrides every exclusion that fires, where the grounds are the base and each `includes` or `deemsPos` clause at `d`, and the exclusions are the `excludes` and `deemsNeg` clauses at `d`.
  - The base is the `means` clauses at `d`; with none, it is `I x (parent d) r e`; at a parentless scope it is the ordinary meaning `x0`. The base overrides nothing.
  - A positive clause overrides an exclusion only where `ovr positiveId exclusionId` holds. `ovr` carries the text's "despite" and "subject to" signals. With `noOverride` the formula equals `(base ∨ includes ∨ deemsPos) ∧ ¬(excludes ∨ deemsNeg)` (`closureRHS_noOverride_iff`).
  - An exclusion inherited from a parent scope sits inside the base, so a child scope's positive clause prevails over it without an override.
- **Read-in**: every body is evaluated in the reading scope `r`, so a Part-level change to a term reaches Act-level definitions that use that term when they are read in that Part. This follows the method of reading a definition into the operative provision before construing it. The alternative, binding each term where its definition is printed, was rejected because the answer then depends on drafting layout.
- **Dependency graph** (`DefDepEdge`) over `(d, r, x)`: a clause for `x` at `d` whose body uses `z` depends on `(r, r, z)` for an unscoped reference and `(s, s, z)` for a reference scoped to `s`; with no `means` at `d`, `(d, r, x)` depends on `(parent d, r, x)`.
- **Theorem** (`unique_stratified_model_extension`): if the dependency graph has a rank into `Nat` that strictly decreases along every edge (`IsRankedDAG`), then for every choice of primitive facts and ordinary meanings there is an interpretation satisfying the closure, and any two agree everywhere. `isRankedDAG_acyclic` shows a ranked graph has no cycle.
- **Fidelity**: `deemsPos_fidelity` (a deeming that fires and overrides every firing exclusion puts the entity within the term) and `excludes_fidelity` (an exclusion that fires and that nothing overrides keeps it out).
- **Exclusion cycles**: two shapes of mutually dependent definitions, stated directly on the closure equations for a `means` clause with one `excludes` clause.
  - `excluded_subset_has_no_meaning`: if A is `base ∧ ¬B` and B is `A ∧ p` (B is defined as a kind of A, and A excludes B), then no meaning for A and B exists once some entity satisfies `base` and `p`. Example: "mercury ... does not include non-Minamata mercury" with "non-Minamata mercury means mercury to be used for ...".
  - `mutual_exclusion_has_two_meanings`: if A is `baseA ∧ ¬B` and B is `baseB ∧ ¬A`, then an entity satisfying both bases is within A under one meaning and outside it under another. Example: "expert means a person, other than a staff member, ..." with "staff member ... does not include an expert".
  - Both are schema theorems about a literal reading, and they are not a fault class. On legal review of the corpus instances, the use of A inside B's definition is normally read in A's ordinary or generic sense (the "unless the contrary intention appears" opener), which removes the cycle. No `results/` row uses them.

Trade-offs:

- Self-referential definitions ("X includes a former X") have no rank and are rejected, because the definitions then admit more than one meaning.
- Read-in exposes cycles that a layout-bound reading hides, for example Act-level "worker means employee" with Part-level "employee includes a worker" (`read_in_cycle_is_rejected`).
- `ovr` is one level: it cannot express "A despite B despite C".
- Each corpus needs its rank proved by case analysis. Per-Act use needs a `Bool` rank checker with a soundness theorem, in the style of `AusLaw.Kernel.Check`.

