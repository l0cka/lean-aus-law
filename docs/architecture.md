# `lean-aus-law` Architecture

## 1. Point-in-Time Snapshot Selection (`--as-of YYYY-MM-DD`)

The Federal Register of Legislation Public API (`https://api.prod.legislation.gov.au/v1/`, OpenAPI 3.0.4) exposes OData metadata and binary compilation packages without authentication:

1. **Principal Series Tombstone Index**:
   - In full-register mode (`--include-legislative-instruments`, used for the published `2026-12-09` dataset), queries `/v1/Titles?$filter=isPrincipal eq true` across all `82,355` Commonwealth Principal series (Acts, Statutory Rules, Select Legislative Instruments, and Legislative Instruments) plus `/v1/Titles?$filter=name eq 'Commonwealth of Australia Constitution Act'` (`C2004Q00685`). In the faster Acts-only mode (`argus_run_snapshot.sh`), queries `seriesType eq 'Act'`, the Constitution, and `SR` / `SLI` tombstones.
   - Evaluates each Title's status **as at `--as-of`** using `makingDate` and `statusHistory` transitions (`start <= as_of`), so an Act or instrument repealed after `--as-of` remains `inForce` for that snapshot and one repealed on or before `--as-of` is classified as `repealed` / `ceased` with its repealing witness from `statusHistory[].reasons`.
   - Indexes both current `name` and every historical title in `nameHistory` (`start <= as_of`) so citations to renamed statutes (such as *Legislative Instruments Act 2003* -> *Legislation Act 2003* or *Trade Practices Act 1974* -> *Competition and Consumer Act 2010*) resolve to the continuing series ID under s 10 of the *Acts Interpretation Act 1901* (Cth).

2. **Compilation & Rendition Selection**:
   - Calls `/v1/versions/find(titleid='<id>',asat=YYYY-MM-DD)?$expand=documents` for each Principal Act, the Constitution, and (in full-register mode) each Principal Legislative Instrument in force on `--as-of` (`24,840` parsed compilations).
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
  - `AusLaw/Index/Defs.lean`: global `defGraph : DefTree` + `theorem def_graph_valid : isValidDefTree defGraph = true := rfl`.
  - `AusLaw/Acts/<SeriesId>.lean`: per-instrument `provs : ProvTree` + `theorem provs_valid : isValidProvTree provs = true := rfl`.
  - `AusLaw/Proofs/<SeriesId>.lean`: imports `AusLaw.Kernel.Check`, `AusLaw.Index.Acts`, `AusLaw.Index.Defs`, `AusLaw.Acts.<SeriesId>`, and referenced target modules, proving one theorem per fault via `⟨..., rfl⟩`.
- `AusLaw/AxiomAudit.lean` (`lake exe auslaw-audit`) runs Lean metaprogramming inspection (`CollectAxioms.collect`) over every theorem across `AusLaw.{Proofs,Index,Acts,Hazards,SmokeTest,Theory}` (`14,901` theorems in `AusLawGen`, `155` in `AusLaw`) to guarantee zero axioms (`[]`) before `export.py` emits `results/proved.{jsonl,csv}` and `results/hazards.{jsonl,csv}`.

## 5. Scoped Definition Theory (`AusLaw.Theory`)

`AusLaw/Theory/StatutoryVerification.lean` is a general Lean 4 model of scoped statutory definitions, and `AusLaw/Theory/Binding.lean` compares the two ways a reference to a defined term can be read. Both use only Lean core. `auslaw-audit` checks every theorem written in `AusLaw.Theory` for zero axioms, and the smoke theorems in `AusLaw/Theory/SmokeTest.lean` under `AusLaw.SmokeTest.ScopedDefinitions`. Within `AusLaw.Theory` it takes only constants that have a source declaration range, because the `injEq` lemmas Lean generates for the theory's structures use `propext` and no proof depends on them. For the same reason the theory proves its own `filterMap` lemmas: the ones in Lean core depend on `propext`.

No `results/proved.*` row depends on the theory. `results/hazards.*` (section 6) uses a `Bool` counterpart of its hazard definition.

- **Domain**:
  - `ScopeHierarchy S` is a forest of scopes (Act, Part, Division, ...) given by `parent`.
  - A `DefClause` is `(id, scope, term, qualifier, body)`. `Qualifier` is `means`, `includes`, `excludes` ("does not include"), `deemsPos` ("is taken to be") or `deemsNeg` ("is taken not to be").
  - A body is a `DefExpr`: Boolean combinations of primitive predicates and references to defined terms. `termRef z none` reads term `z` in the scope where the body is being read; `termRef z (some s)` reads it in scope `s`.
- **Meaning** (`SatisfiesClosure`): an interpretation `I x d r e` says entity `e` falls within term `x` as defined at scope `d` and above, read in scope `r`. The meaning of `x` in scope `s` is the diagonal `I x s s`.
  - `I x d r e` holds when some ground fires and overrides every exclusion that fires, where the grounds are the base and each `includes` or `deemsPos` clause at `d`, and the exclusions are the `excludes` and `deemsNeg` clauses at `d`.
  - The base is the `means` clauses at `d`; with none, it is `I x (parent d) r e`; at a parentless scope it is the ordinary meaning `x0`. The base overrides nothing.
  - A positive clause overrides an exclusion only where `ovr positiveId exclusionId` holds. `ovr` carries the text's "despite" and "subject to" signals. With `noOverride` the formula equals `(base ∨ includes ∨ deemsPos) ∧ ¬(excludes ∨ deemsNeg)` (`closureRHS_noOverride_iff`).
  - An exclusion inherited from a parent scope sits inside the base, so a child scope's positive clause prevails over it without an override.
- **Binding of a reference**: each reference to a defined term carries its own binding, and the theory has no default between them.
  - Read-in, `termRef z none`: `z` takes the meaning it has in the scope where the definition is being applied. A Part-level change to `z` then reaches an Act-level definition that uses `z` when that definition is read in the Part.
  - Lexical, `termRef z (some s)`: `z` keeps the meaning it has at scope `s`, normally the scope where the definition is printed.
  - Ordinary sense, `prim` or `custom`: the word is not read as a defined term at all.
  - Why no default: in the source-verified Round 4 sample (`n = 20`, section 6), of 16 real binding hazards, the lexical reading was required in 7, read-in in 3, and nothing turned on the choice in 6.
- **Lexical reading** (`lexicalCorpus`): the same corpus with every read-in reference in a clause rebound to that clause's own scope. References that already name a scope are left alone.
- **Binding hazard** (`BindingHazard H corpus d t x z`): looking `x` up from scope `t` reaches a clause at a strictly higher scope `d` without meeting a `means` clause for `x` on the way (`StrictInherits`); that clause uses `z` read-in; and `z` has a clause of its own at `t`.
- **Theorem** (`readings_agree_where_hazard_free`): take a ranked corpus, any model of it, and any model of its lexical reading. Let `G` be a set of reading scopes such that no hazard lies on any lookup path from a scope in `G`, and every scope-naming reference met on those paths points back into `G`. Then at every scope in `G` the two models give every term the same meaning. Hazards are therefore the only places where the choice between read-in and lexical can change a result.
  - `binding_hazard_changes_meaning`: Act-level "worker means employee" with Part-level "employee is taken to include labour hire". Read-in puts a labour-hire worker within "worker" in the Part; the lexical reading does not.
  - `readings_agree_above_the_hazard`: in the same corpus the two readings agree on every term at Act level.
- **Dependency graph** (`DefDepEdge`) over `(d, r, x)`: a clause for `x` at `d` whose body uses `z` depends on `(r, r, z)` for an unscoped reference and `(s, s, z)` for a reference scoped to `s`; with no `means` at `d`, `(d, r, x)` depends on `(parent d, r, x)`.
- **Theorem** (`unique_stratified_model_extension`): if the dependency graph has a rank into `Nat` that strictly decreases along every edge (`IsRankedDAG`), then for every choice of primitive facts and ordinary meanings there is an interpretation satisfying the closure, and any two agree everywhere. `isRankedDAG_acyclic` shows a ranked graph has no cycle.
- **Fidelity**: `deemsPos_fidelity` (a deeming that fires and overrides every firing exclusion puts the entity within the term) and `excludes_fidelity` (an exclusion that fires and that nothing overrides keeps it out).
- **Exclusion cycles**: two shapes of mutually dependent definitions, stated directly on the closure equations for a `means` clause with one `excludes` clause.
  - `excluded_subset_has_no_meaning`: if A is `base ∧ ¬B` and B is `A ∧ p` (B is defined as a kind of A, and A excludes B), then no meaning for A and B exists once some entity satisfies `base` and `p`. Example: "mercury ... does not include non-Minamata mercury" with "non-Minamata mercury means mercury to be used for ...".
  - `mutual_exclusion_has_two_meanings`: if A is `baseA ∧ ¬B` and B is `baseB ∧ ¬A`, then an entity satisfying both bases is within A under one meaning and outside it under another. Example: "expert means a person, other than a staff member, ..." with "staff member ... does not include an expert".
  - Both are schema theorems about a literal reading, and they are not a fault class. On legal review of the corpus instances, the use of A inside B's definition is normally read in A's ordinary or generic sense (the "unless the contrary intention appears" opener), which removes the cycle. No `results/` row uses them.
  - `ordinary_sense_reference_has_one_meaning`: with B defined from the ordinary sense of A instead of from A as defined, the subset shape has exactly one meaning.

Trade-offs:

- Self-referential definitions ("X includes a former X") have no rank and are rejected, because the definitions then admit more than one meaning.
- Read-in exposes cycles that the lexical reading does not have, for example Act-level "worker means employee" with Part-level "employee includes a worker" (`read_in_cycle_is_rejected`, `lexical_reading_breaks_read_in_cycle`).
- `readings_agree_where_hazard_free` compares a corpus with its fully lexical reading and assumes the corpus is ranked under its own bindings. Applied to a corpus that already names a scope on some references, it compares that mixed reading with the fully lexical one.
- Recursion through a definition is still rejected. Accepting well-founded recursion ("X includes a former X" read as the smallest set closed under the rule) needs a least-fixed-point meaning in place of the rank; it would be worth building if a results class came to depend on recursive definitions.
- `ovr` is one level: it cannot express "A despite B despite C".
- Each corpus needs its rank proved by case analysis. Per-Act use needs a `Bool` rank checker with a soundness theorem, in the style of `AusLaw.Kernel.Check`.

## 6. Definition Binding Hazards (`results/hazards.*`)

A binding hazard is a place where an inherited definition can change meaning inside a Part, Division or section because a term it uses is defined again there. It is reported for a reader to resolve, and it is not a fault: either reading may be the intended one.

1. **Extraction** (`binding_hazards.py`), per non-amending instrument:
   - **Scope of a definition**: taken from the lead-in of the provision holding it (`In this Part`, `In this Division`, `In this section`, `In subsection (2)`), or of the definition itself, resolved against the provision's `container_path`. A unit scope is written `<container>|<unit>` and its parent is the container; the parent of a container is the path two segments shorter; `/` has no parent. The lead-in must name its own instrument or unit (`this`, `these`); `in the Scheme` or `in the item` inside a sentence is not a lead-in. The finest scope is a section, so `In subsection (2)` and `In this subsection` scope to the whole section, and the subsections named are kept as a limit on where the term may be found in use (step 2). A range (`subsections (2) to (5)`) carries no limit. `In this Subpart` scopes to the enclosing Division; a Subpart that sits directly in a Part cannot be told apart from the Part, so its definitions are left out. A definition in a section or clause with no lead-in is left out, because the text states no scope the model can hold: a formula's `where:` list, a definition made for a named provision, or a lead-in the parser did not capture. A definition printed directly under a Chapter, Part or Division heading, as in a dictionary, takes the parser's `scope_path`.
   - **Qualifier**: the earliest of `has the same meaning as`, a signpost (`: see`, `has the meaning`, `has a meaning affected by`, `is defined in`), `is taken not to`, `does not include`, `is taken to`, `means`, `includes` in the first 200 characters after the term. `means`, imports, signposts and unclassified definitions replace an inherited definition; the others add to it.
   - **Reference matching**: a definition refers to another defined term when the term (or its singular, plural, possessive or head-noun plural before a preposition, matched longest-span-first up to 10 tokens) appears in its body. Pure signposts and pure imports record empty `refs` (while retaining `replaces = True`), and pure signpost sub-branches in mixed definitions are stripped before matching. In an instrument with 50 or more asterisked usages only asterisked terms count. To hold precision, these are not references: text in a Note or Example; bracketed heading annotations (`[Part 5.7B ...]`) and parenthetical structural heading or abbreviation glosses (`Part 5.2 (receivers ... of property)`, `(short for ...)`); meta-linguistic `definition of <term> in ...` citations and noun phrases explicitly scoped `within the meaning of` another Act or Part; text after the next subsection or the next definition has started; a capitalised match of a term defined in lower case; a match next to other capitalised words (a proper name); matches inside a run of four or more capitalised words after `means the`; and a match of a term defined only `in relation to X` when `X` is not near the match.
2. **Hazard**, for a scope `r` below Act or Schedule level, with terms `x` and `z`:
   - `z` has a definition at `r`;
   - `x` has a definition at an ancestor scope `d` that refers to `z`, and no replacing definition of `x` lies between `r` and `d`;
   - that definition of `x` is not itself limited to a named Part, Division or section;
   - where every definition of `z` at `r` carries a non-locating domain context (`z, in relation to Y` or `z of a Y`, from either the definition or its provision lead-in), the inherited definition body of `x` at `d` shows `Y`;
   - `x` is used in a provision inside `r`, outside Notes, Examples and the lead-in of a definitions provision;
   - where every definition of `z` at `r` is limited to named subsections, that use is inside one of them;
   - where the definition of `x` is limited to a context (`x, in relation to Y, means`, `x of a Y means`) and the instrument also defines `x` without a context, the subsection holding that use shows the context: every significant word of `Y`, or of one of its alternatives when `Y` is `A or B`. Without this, an ordinary use of `x` falls under the general definition and the context-limited one never applies. Where `x` has only context-limited definitions the reference-matching rule in step 1 applies and nothing more is asked.
   One row is written per `(r, x, z)`, at the nearest such `d`, citing the first use that meets these conditions. Where several definitions of `x` at `d` refer to `z`, one with no context is preferred. Where `r` has several definitions of `z`, the row reports the one that changes most: `means`, then `does not include`, `is taken not to`, `includes`, `is taken to`, an import, a signpost. A scope with more than 400,000 words of text is not scanned for usage and yields no rows.
3. **Proof**: `codegen.py` writes `AusLaw/Hazards/<SeriesId>.lean` for each instrument with a hazard. It holds every scope with a definition and its ancestors (`ScopeTree`), every `(scope, term)` with a replacing flag and its references (`ScopedDefTree`), and one theorem per row: both trees are valid and `isBindingHazard` (`AusLaw.Kernel.Scoped`) evaluates to `true` by `rfl`. `isBindingHazard` checks that `r` differs from `d`, that walking parents from `r` reaches `d` without a replacing definition of `x`, that `x` at `d` refers to `z`, and that `z` is defined at `r`. The walk is bounded by the instrument's scope depth plus one. A valid `ScopeTree` is a search tree in which every scope records its depth, a scope with no parent has depth 0, and every other scope's parent is in the tree one level up. Parent links therefore form a forest, the `Bool` counterpart of `ScopeHierarchy.parent_lt_depth` in section 5.
4. **Gate**: `export.py` refuses to write `results/hazards.*` unless every row's theorem is in the zero-axiom audit output, the same rule as `results/proved.*`.

What the proof establishes, and what it does not:

- It establishes that the extracted definition tables contain the hazard shape. It does not establish that the tables match the text. Four random audits measured precision against the statutory text, drawing a fresh sample after each tightening round so surviving rows never flatter the estimate: two initial 15-row audits (seeds `20261210` and `20261211`, 11 and 10 real on first pass), a reviewed 15-row audit on the 859-row list (seed `20261212`, 8 real of 15, exposing compound-term, bracketed-heading, signpost, and `z`-context artefacts), and a source-verified 20-row audit on the current 737-row list (seed `20261213`). In the 20-row sample, **16 of 20 (80%)** were real against the full compilation provisions: the lexical reading was right in 7, read-in in 3, and nothing turned on the choice in 6. All four mechanical artefact classes from Round 3 dropped to zero in the sample; the 4 rows that were not real were words used in an ordinary or different sense (3) and a sentence-internal anaphoric shorthand (`"of the Convention"`, 1). A sample of 20 gives a 95% Wilson interval of roughly 58% to 92%.
- `AusLaw/Theory/KernelBridge.lean` proves with zero axioms (`isBindingHazard_sound`, `isBindingHazard_cert_sound`) that whenever `isValidScopeTree scopes = true`, `isValidScopedDefTree defs = true`, and `isBindingHazard scopes defs fuel site = true`, `AusLaw.Theory.Binding.BindingHazard` holds on the induced `ScopeHierarchy` (`scopeTreeHierarchy`) and canonical `DefCorpus` (`scopedDefCorpus`, mapping `replaces = true` to `.means`, `replaces = false` to `.includes`, and each entry in `refs` to an unscoped `termRef z none`). Note that in the Python extractor `replaces = True` also marks imports, signposts and unclassified definitions because they block inheritance of an outer base definition in the same way as `means`.
- The list is not exhaustive for the theory's hazard definition: it leaves out Act-level and Schedule-level reading scopes, inherited terms not used in the scope, scopes too large to scan, and definitions with no stated scope. The last group includes a dictionary that the parser attaches to the section before it, as it does for the Criminal Code.
