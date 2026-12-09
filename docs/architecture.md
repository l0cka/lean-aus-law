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

`auslaw_pipeline.citations` implements deterministic Commonwealth drafting patterns and *Acts Interpretation Act 1901* relative scoping:

1. **Exclusions against false positives**:
   - Strips or masks quoted amendment payloads (`"..."` / `\u201c...\u201d`), legislative history notes, references to State/Territory/Imperial/foreign Acts, generic references (`"another Act"`, `"any Act"`, `"an Act"`), and self-defining `"for the purposes of"` forward placeholders where appropriate.
2. **External target binding**:
   - Citations with explicit trailing `"of the <Title Year>"` or `"of the Constitution"` bind to the target series in the Snapshot Tombstone Index (matching current `name` or `nameHistory`).
   - Citations with `"of this Act"` escape any enclosing Schedule root back to the body root `/` of the current Act.
3. **Relative internal resolution**:
   - `"subsection (2)"` inside `/s/45/...` -> `/s/45/ss/2` (or `/sch/2/s/18/ss/2` when inside `/sch/2/s/18/...`).
   - `"paragraph (a)"` inside `/s/45/ss/2/...` -> `/s/45/ss/2/p/a`, whereas `"paragraph (1)(a)"` inside `/s/45/ss/2/...` -> `/s/45/ss/1/p/a`, and `"paragraph 45(1)(a)"` -> `/s/45/ss/1/p/a`.
   - `"subparagraph (ii)"` inside `.../p/b/...` -> `.../p/b/sp/ii`, whereas `"subparagraph (1)(b)(ii)"` inside `/s/45/...` -> `/s/45/ss/1/p/b/sp/ii`.
   - `"section 18"` inside `/sch/2/ch/1/...` resolves within `/sch/2/s/18` if `/sch/2` is a section-numbered Schedule code, falling back to body `/s/18` when the Schedule uses clauses/items.

## 4. Per-Act Sharded Lean 4 Proof Architecture (`AusLaw.Kernel`)

Inside Lean 4's pure trusted kernel reducer (`rfl` definitional reduction, without `native_decide` or even `propext` from `by decide`), `Array` indexing reduces via `List` traversal in $O(n)$ steps. To make pure zero-axiom kernel verification $O(\log n)$ (~12–15 reductions per proof) even on 25,000-provision statutes:

- `AusLaw.Kernel.Types` defines explicit inductive binary search trees (`ActTree` and `ProvTree`) keyed by bijective interned `Nat` IDs (`actIdx` and per-Act `pathIdx`) compared via primitive `Nat.beq` / `Nat.blt` and direct `Bool` pattern matches (zero `UInt32`/`Decidable`/`propext` dependencies).
- `codegen.py` constructs height-balanced BST literals in:
  - `AusLaw/Index/Acts.lean`: global `registerActs : ActTree` + `theorem register_acts_valid : isValidActTree registerActs = true := rfl`.
  - `AusLaw/Acts/<SeriesId>.lean`: per-Act `provs : ProvTree` + `theorem provs_valid : isValidProvTree provs = true := rfl`.
  - `AusLaw/Proofs/<SeriesId>.lean`: imports **only** `AusLaw.Index.Acts`, `AusLaw.Acts.<SeriesId>`, and referenced target Act modules, proving one theorem per fault via `⟨..., rfl⟩`.
- `AusLaw/AxiomAudit.lean` (`lake exe auslaw-audit`) runs Lean metaprogramming inspection (`CollectAxioms.collect`) over every generated `fault_*` constant in `AusLawGen` to guarantee zero axioms (`[]`) before `export.py` emits `results/proved.{jsonl,csv}`.
