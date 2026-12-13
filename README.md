# `lean-aus-law`

**Formal verification and structural auditing for Australian Commonwealth legislation in Lean 4**, inspired by [`lexifina/lean-us-law`](https://github.com/lexifina/lean-us-law).

[![Lean 4](https://img.shields.io/badge/Lean_4-v4.16.0-0F223D?style=flat-square)](lean-toolchain)
[![Zero Axioms](https://img.shields.io/badge/Axioms-%5B%5D_(rfl_only)-1F6F78?style=flat-square)](AusLaw/AxiomAudit.lean)
[![Snapshot](https://img.shields.io/badge/Federal_Register_Snapshot-2026--12--09-D49A3A?style=flat-square)](results/summary.json)
[![In-Force Laws](https://img.shields.io/badge/In--Force_Laws-24%2C840_(99.94%25)-0F223D?style=flat-square)](results/summary.json)
[![Provisions](https://img.shields.io/badge/Active_Provisions-1%2C548%2C536-1F6F78?style=flat-square)](results/summary.json)
[![License: MIT](https://img.shields.io/badge/Code_License-MIT-0F223D?style=flat-square)](LICENSE)

<p align="center">
  <img src="docs/lean-aus-law-infographic-charts.png" alt="Formally Verifying Australian Federal Law in Lean 4 — 2026-12-09 Full-Register Snapshot" width="760" />
</p>

`lean-aus-law` ingests official compilations of **all 24,840 in-force Australian Commonwealth Principal Acts, Regulations, and Legislative Instruments** (`1,266` Principal Acts + *Commonwealth of Australia Constitution Act* + `23,573` Legislative Instruments, indexed against **`82,355`** Federal Register Principal series) pinned as at **`2026-12-09`**. It parses Office of Parliamentary Counsel (OPC) EPUB/XHTML and WordprocessingML renditions into typed provision trees, resolves cross-references with a zero-backtracking recursive-descent parser, compiles sharded binary search trees into **Lean 4**, audits every generated theorem for an empty axiom footprint (`axioms = []`), and publishes machine-readable results in [`results/`](results/SCHEMA.md).

---

## `2026-12-09` Full-Register Results

### Corpus Coverage & Kernel Verification ([`results/summary.json`](results/summary.json))

| Metric | Value |
| :--- | ---: |
| Federal Register Principal series indexed (`<= 2026-12-09`) | **82,355** |
| In-force compilations parsed (Acts + Constitution + Legislative Instruments) | **24,840 / 24,856 (99.94%)** |
| Active statutory provision nodes | **1,548,536** |
| Endnote 4 repealed provision tombstones | **20,109** |
| Extracted statutory definitions | **91,572** |
| Resolved statutory citations checked | **390,096** |
| Unmapped raw-EPUB headings filtered by falsification gate | **1,308** |
| Compiled Lean 4 zero-axiom theorems (`rfl`, `axioms = []`) | **14,901** |

### Tier 1 — High-Precision Live Cross-Reference Faults (`1,286` Operative, ~94–97% Blind-Audit Verified)

Across a 48-row independent stratified random spot check (seed `99`), the four repealed-target and external cross-reference categories achieved **~94–97% verified true-positive precision** (`8/8` on `repealed_target_act`, `8/8` on `repealed_target_provision`, `7–8/8` on `dangling_external_ref`, `4/4` on Principal-Act `repealed_internal_ref`):

| Fault Kind | Principal Acts | Legislative Instruments | Total Operative | Transitional / Historical (Separated) |
| :--- | ---: | ---: | ---: | ---: |
| `repealed_target_act` | 288 | 330 | **618** | 1,579 |
| `dangling_external_ref` | 130 | 202 | **332** | 521 |
| `repealed_target_provision` | 97 | 78 | **175** | 489 |
| `repealed_internal_ref` | 155 | 6 | **161** | 344 |
| **Tier 1 Subtotal (`proved`, operative)** | **670** | **616** | **1,286** | **2,933** |

### Tier 1B — Logical Contradiction & Definition-Graph Proofs (`family = "logic"`, `21` Theorems)

Using zero-axiom Lean 4 predicates over `DefTree` (`isPhantomImportedDef`, `isCircularDefCycle`) and scaled integer `Interval` arithmetic (`isUnsatisfiableInterval`, `isBoundaryGapWitness`, `isBoundaryOverlapWitness`), with a strict **zero-occurrence raw-text gate** (requiring the imported term to appear zero times anywhere in the target Act's active text):

| Logic Fault Kind | Principal Acts (Op.) | Legislative Instruments (Op.) | Transitional | Verified Outcome |
| :--- | ---: | ---: | ---: | :--- |
| `phantom_imported_definition` | 12 | 7 | 0 | **19 / 19 (100% hand-audited)** definitions importing terms (`"has the same meaning as in <Target Act>"`) that do not appear anywhere in the target Act's active text |
| `circular_definition` | 0 | 0 | 0 | **0** mutual or cross-Act definition cycles across all 91,572 definitions |
| `unsatisfiable_numeric_interval` | 0 | 0 | 0 | **0** unsatisfiable conjunctive numeric/temporal windows across all 24,840 laws |
| `numeric_boundary_overlap` | 0 | 0 | 0 | **0** conflicting inclusive boundary overlaps across all 24,840 laws |
| `numeric_boundary_gap` | 1 | 1 | 0 | Only 2 strict `< w / > w` sibling pairs across 1.55M provisions (both benign upon prose check: whole-dollar rounding in *Taxation Administration Regulations 2017* s 26 and pre/post-waiver totals in *Farm Household Support Act 2014* s 102A) |

Selected 100%-verified zero-occurrence `phantom_imported_definition` examples:
- *Petroleum Resource Rent Tax Assessment Act 1987* s 2 ([C2024C00818](https://www.legislation.gov.au/C2024C00818)) — imports `Greater Sunrise unit area` from *Offshore Petroleum and Greenhouse Gas Storage Act 2006* (0 occurrences; `AusLaw.Proofs.C2004A03551.fault_logic_647b1665b5a9`).
- *Superannuation (Government Co-contribution for Low Income Earners) Act 2003* s 56 ([C2018C00325](https://www.legislation.gov.au/C2018C00325)) — imports `reportable fringe benefits total` from *Income Tax Assessment Act 1936* (0 occurrences — lives in *ITAA 1997*/*FBTAA*; `AusLaw.Proofs.C2004A01195.fault_logic_14769730fe4b`).
- *Income Tax Assessment Act 1936* s 6(1) ([C2026C00454](https://www.legislation.gov.au/C2026C00454)) — imports `shareholders' funds` from *Life Insurance Act 1995* (0 occurrences; `AusLaw.Proofs.C1936A00027.fault_logic_5ab5c3564617`).
- *Civil Aviation Safety Regulations 1998* s 92.085(1) ([F2026C01047](https://www.legislation.gov.au/F2026C01047)) — imports `screening authority` from *Air Navigation Act 1920* (0 occurrences — moved to *Aviation Transport Security Act 2004*; `AusLaw.Proofs.F1998B00220.fault_logic_fab9c27d1eba`).
- *Australian Charities and Not-for-profits Commission Regulations 2022* s 1.5 ([F2023C01018](https://www.legislation.gov.au/F2023C01018)) — imports `private ancillary fund` and `private ancillary fund guidelines` from *Income Tax Assessment Act 1997* (0 occurrences — defined in *TAA 1953* Sch 1; `AusLaw.Proofs.F2022L01301.fault_logic_9a9325020fb8`, `AusLaw.Proofs.F2022L01301.fault_logic_d086c90851ac`).
- *Coronavirus Economic Response Package (Payments and Benefits) Rules 2020* s 4(1) ([F2022C00026](https://www.legislation.gov.au/F2022C00026)) — imports `dad and partner pay` and `PPL period` from *Paid Parental Leave Act 2010* (0 occurrences — abolished in 2023; `AusLaw.Proofs.F2020L00419.fault_logic_aa7d5f3832ae`, `AusLaw.Proofs.F2020L00419.fault_logic_c7d56b4e2c77`).

### Tier 2 — Official OPC & Federal Register Mechanical Findings (`1,004` Total)

Extracted directly from Federal Register metadata, OPC `nameHistory`, and OPC Endnote 4 amendment tables ([`results/mechanical.csv`](results/mechanical.csv)):

| Fault Kind | Principal Acts | Legislative Instruments | Total | What It Measures |
| :--- | ---: | ---: | ---: | :--- |
| `outdated_short_title_ref` | 398 | 256 | **654** | Active provisions citing renamed in-force laws by superseded `nameHistory` titles |
| `unincorporated_commenced_amendments` | 28 | 107 | **135** | In-force laws with commenced amendments not yet compiled on `2026-12-09` |
| `duplicate_definition_in_scope` | 74 | 40 | **114** | Identical term defined multiple times with distinct text inside one section |
| `opc_misdescribed_amendment_unincorporated` | 16 | 49 | **65** | Endnote 4 `(md not incorp)` — enacted amendments OPC could not legally incorporate |
| `opc_misdescribed_amendment` | 13 | 22 | **35** | Endnote 4 `(md)` — misdescribed amendments patched editorially by First Parliamentary Counsel |
| `missing_dictionary_term` | 0 | 1 | **1** | Asterisked defined term absent from a Dictionary Act/instrument |
| **Tier 2 Subtotal (`mechanical`)** | **529** | **475** | **1,004** | |

### Tier 3 — Additional Internal & Structural Proofs (With Precision Caveats)

[`results/proved.csv`](results/proved.csv) also ships two broader categories proved against the extracted AST (`12,654` total proved rows across all tiers). Blind random sampling shows these still carry non-trivial parser noise from heterogeneous legacy agency Word documents, technical standards, method statements, and munitions lists, so they are reported separately from Tier 1:

| Fault Kind | Principal Acts (Op.) | Legislative Instruments (Op.) | Transitional | Caveat from Blind Spot Check |
| :--- | ---: | ---: | ---: | :--- |
| `dangling_internal_ref` | 1,754 | 3,542 | 1,040 | Contains genuine broken internal refs (~50% in Acts) mixed with non-OPC agency document headings and bibliographic citations |
| `duplicate_sibling_number` | 185 | 1,856 | 37 | Predominantly structural formatting noise (method statements, technical standards, munitions lists, treaties) rather than drafting defects |

### Interpretation Hazards — Definitions That Can Change Meaning Inside a Part (`737`, Not Faults)

[`results/hazards.csv`](results/hazards.csv) lists places where a definition made for the whole instrument (or an outer Chapter/Part) uses a term that a Part, Division or section defines again for itself, and the outer definition is used inside that Part. The reader must decide whether the inner term takes its local meaning (read-in) or the meaning it has where the outer definition is printed (lexical). [`AusLaw/Theory/Binding.lean`](AusLaw/Theory/Binding.lean) proves that these are the only places where that choice can change a result (`readings_agree_where_hazard_free`), and [`AusLaw/Theory/KernelBridge.lean`](AusLaw/Theory/KernelBridge.lean) proves with zero axioms that every generated `Bool` kernel check entails the theoretical hazard predicate (`isBindingHazard_sound`).

| Measure | Value |
| :--- | ---: |
| Hazards, each with a zero-axiom theorem in `AusLaw.Hazards.*` | **737** |
| Instruments affected | **116** |
| Operative / transitional | **719 / 18** |
| Local definition replaces the term (`means`) / adds to it (`includes`) / narrows it (`excludes`) | **315 / 263 / 76** |
| Real, in a random sample of 20 drawn from this list | **16 (four in five; 95% Wilson CI 58%–92%)** |

Most affected: *Corporations Act 2001* (51), *Income Tax Assessment Act 1936* (48), *Civil Aviation Safety Regulations 1998* (46), *Customs Act 1901* (42), *Competition and Consumer Act 2010* (37), *Family Law Act 1975* (37).

Audited example: *Family Law Act 1975* s 4(1) defines `property settlement proceedings` by reference to the parties to a `marriage`; Part VIIIB says `marriage` includes a void marriage, and uses `property settlement proceedings` ([C2025C00341](https://www.legislation.gov.au/C2025C00341), `AusLaw.Hazards.C2004A00275.hazard_b706ac6a3be8`). Read-in carries the void-marriage extension into the Act-level definition; the lexical reading does not.

A hazard is a question for the reader, not a drafting defect. In a fresh random sample of 20 rows drawn after the current extraction rules were fixed (seed `20261213`) and verified by hand against the full compilation provisions, **16 of 20 (80%)** were real: the lexical reading was right in 7, read-in in 3, and nothing turned on the choice in 6. The 4 that were not real were words used in an ordinary or different sense (3) and an anaphoric shorthand reference (`"of the Convention"`, 1); a sample of 20 leaves a 95% Wilson interval of roughly 58% to 92%.

---

## Most Affected In-Force Laws (Tier 1 High-Precision Live Faults)

| Rank | In-Force Act or Legislative Instrument | Series ID | Tier 1 Operative Faults |
|---:|:---|:---|---:|
| 1 | *Acts Interpretation (Substituted References — Section 19B) Order 1997* | `F2007B00254` | **43** |
| 2 | *Corporations Regulations 2001* | `F2001B00274` | **40** |
| 3 | *Offshore Petroleum and Greenhouse Gas Storage Act 2006* | `C2006A00014` | **38** |
| 4 | *A New Tax System (Family Assistance and Related Measures) Act 2000* | `C2004A00637` | **33** |
| 5 | *Civil Aviation Safety Regulations 1998* | `F1998B00220` | **30** |
| 6 | *Commonwealth Functions (Statutes Review) Act 1981* | `C2004A02451` | **24** |
| 7 | *A New Tax System (Family Assistance) Act 1999* | `C2004A00490` | **23** |
| 8 | *Social Security Act 1991* | `C2004A04121` | **23** |
| 9 | *Veterans' Entitlements Act 1986* | `C2004A03268` | **21** |
| 10 | *Income Tax Assessment Act 1997* | `C2004A05138` | **18** |

---

## Prose-Verified Examples (Clickable Federal Register Links)

### Tier 1 Live Cross-Reference Defects (Proved in Lean 4)

| Source Provision | Live Statutory Citation | Verified Defect | Lean 4 Theorem (`axioms = []`) | Compilation |
| :--- | :--- | :--- | :--- | :--- |
| *Aged Care (Accommodation Payment Security) Act 2006* s 6(1) | `Schedule 1 to the Aged Care Act 1997` | *Aged Care Act 1997* repealed by *Aged Care (Consequential and Transitional Provisions) Act 2024* Sch 3 item 1 | `AusLaw.Proofs.C2006A00026.fault_repact_f9c505e19c5c` | [C2025C00601](https://www.legislation.gov.au/C2025C00601) |
| *Radiocommunications Advisory Guidelines (850/900 MHz Band) 2021* s 5(3)(b) | `Schedule 1 to the Radiocommunications (Interpretation) Determination 2015` | Target determination sunsetted / repealed in 2025 | `AusLaw.Proofs.F2021L01148.fault_repact_1fcd54ed80c2` | [F2021L01148](https://www.legislation.gov.au/F2021L01148) |
| *Telecommunications (Interception and Access) Act 1979* s 5D(5B)(a) | `section 44ZZRF or 44ZZRG of the Competition and Consumer Act 2010` | Cartel provisions moved from `s 44ZZRG` to `s 45AG` | `AusLaw.Proofs.C2004A02124.fault_ref_3767e7953e81` | [C2026C00372](https://www.legislation.gov.au/C2026C00372) |
| *Interpretation Ordinance 1958 (CI)* s 5(1) (`barrister`) | `section 55D of the Judiciary Act 1903` | `s 55D` repealed in *Judiciary Act 1903* | `AusLaw.Proofs.F2006B00791.fault_ref_896028feac80` | [F2025C01208](https://www.legislation.gov.au/F2025C01208) |
| *Legislation (Exemptions and Other Matters) Regulation 2015* s 12 | `section 36 of the Radiocommunications Act 1992` | `s 36` repealed in *Radiocommunications Act 1992* | `AusLaw.Proofs.F2015L01475.fault_ref_006b4b18de34` | [F2026C00064](https://www.legislation.gov.au/F2026C00064) |
| *Income Tax Assessment Act 1997* s 245-145(1)(b) | `Section 124ZAFA of the Income Tax Assessment Act 1936` | `s 124ZAFA` repealed in *ITAA 1936* | `AusLaw.Proofs.C2004A05138.fault_ref_5f403779b6b8` | [C2026C00471](https://www.legislation.gov.au/C2026C00471) |
| *Competition and Consumer Act 2010* s 131A(2)(c)(iv) | `section 152` | Internal reference to repealed `s 152` | `AusLaw.Proofs.C2004A00109.fault_ref_23c73b6bd96e` | [C2026C00486](https://www.legislation.gov.au/C2026C00486) |
| *Customs Act 1901* s 154(1) (`trade mark`) | `under the Trade Marks Act 1955` | *Trade Marks Act 1955* repealed by s 232 of *Trade Marks Act 1995* | `AusLaw.Proofs.C1901A00006.fault_repact_61a8f9aa0465` | [C2026C00484](https://www.legislation.gov.au/C2026C00484) |

### Official Unincorporable Amendments (`(md not incorp)` in OPC Endnote 4)

| Provision | OPC Endnote 4 Record | Compilation |
| :--- | :--- | :--- |
| *Migration Regulations 1994* cl 866.223 | `am Act No 135, 2014 (md not incorp)` | [F2026C01242](https://www.legislation.gov.au/F2026C01242) |
| *Education Services for Overseas Students Act 2000* s 111A | `am No 83, 2021 (md not incorp)` | [C2026C00474](https://www.legislation.gov.au/C2026C00474) |
| *Cocos (Keeling) Islands Act 1955* s 12 | `am No 4, 2016 (md not incorp)` | [C2021C00085](https://www.legislation.gov.au/C2021C00085) |
| *Migration Regulations 1994* cl 211.211 | `rs No 211, 1996 (md not incorp) (r 30.2 disallowed)` | [F2026C01242](https://www.legislation.gov.au/F2026C01242) |
| *Superannuation (SMSF) Taxation Act 1987* s 3 | `am ... No 60, 1996 (md not incorp)` | [C2025C00124](https://www.legislation.gov.au/C2025C00124) |

---

## Pipeline Architecture

```mermaid
flowchart LR
    A["Federal Register API v1 (82,355 Series + 24,840 Compilations)"] --> B["Polite Resumable Fetcher (SQLite Cache + EPUB/DOCX)"]
    B --> C["OPC AST & Endnote 4 Parser (1,548,536 Active Nodes)"]
    C --> D["Recursive-Descent Citation Parser (390,096 Edges + Context Tag)"]
    D --> E["Raw-EPUB Falsification Gate (1,308 Parser Gaps Filtered)"]
    E --> F["Sharded Lean 4 BST Codegen (AusLaw/Acts/*.lean + Defs.lean)"]
    F --> G["Lean 4 Kernel ('rfl', 0 Axioms) + auslaw-audit (14,901 Theorems)"]
    G --> H["results/proved.{jsonl,csv}"]
    C --> I["Mechanical & Endnote 4 Linter"]
    D --> I
    I --> J["results/mechanical.{jsonl,csv}"]
    G --> L["results/hazards.{jsonl,csv}"]
    H --> K["results/summary.json"]
    L --> K
    J --> K
```

### Verification Guarantees & Honest Boundaries

- **Zero-axiom Lean 4 kernel proofs**: Every `AusLaw.Kernel` check runs over height-balanced inductive binary search trees (`ActTree`, `ProvTree`) using primitive `Nat.beq` and `Nat.blt`, discharged purely by definitional equality (`rfl`). [`AusLaw/AxiomAudit.lean`](AusLaw/AxiomAudit.lean) runs `Lean.CollectAxioms.collect` across every generated theorem and fails the build if *any* axiom appears (`[]` — forbidding `sorry`, `Classical.choice`, `Quot.sound`, `Lean.ofReduceBool` / `native_decide`, and even `propext`).
- **What Lean proves vs what parsing assumes**: Lean proves with mathematical certainty that a target node is absent, repealed, or duplicated *in the extracted AST*. Every row includes verbatim `sentence_context` and a direct `legislation.gov.au` `register_url` so lawyers, drafters, and researchers can inspect the exact statutory text directly.

---

## Reproducing Locally or on a Build Host

Prerequisites: Python `>= 3.11` (`uv` recommended for full-corpus scripts), Lean `v4.16.0` via [`elan`](https://github.com/leanprover/elan) for kernel builds, and `Pillow` for regenerating the chart PNG.

```bash
./scripts/check_fixtures.sh

lake build AusLaw auslaw-verify auslaw-audit
lake exe auslaw-audit AusLaw /tmp/smoke_audit.json

./scripts/argus_run_full_register.sh 2026-12-09 0.40

./scripts/argus_rebuild_cached.sh 2026-12-09

python3 ./scripts/render_infographic.py
```

- `./scripts/check_fixtures.sh` runs offline parser/citation/hazard unit tests, zero-comment checks, and dataset/README parity verification (`tests/`).
- `lake build AusLaw ... && lake exe auslaw-audit AusLaw ...` compiles and zero-axiom-audits the hand-written kernel, scoped-definition theory, and soundness bridge (`155` theorems).
- `./scripts/argus_run_full_register.sh` harvests all `82,355` Principal series and `24,840` in-force compilations as at `2026-12-09`, compiles `AusLawGen` (`14,901` zero-axiom theorems), and exports `results/` (`./scripts/argus_run_snapshot.sh` runs the Principal-Acts-only subset).
- `./scripts/argus_rebuild_cached.sh` regenerates and re-audits `AusLawGen` and `results/` from an existing `data/snapshots/<date>/` cache.

## Licence & Data Source Attribution (`MIT` / `CC BY 4.0`)

- **Source code & formal proofs**: Licensed under the [MIT License](LICENSE).
- **Statutory corpus excerpts**: Statutory titles, compilation metadata, Endnote 4 entries, and verbatim legislative excerpts in [`results/`](results/SCHEMA.md) are sourced from the official **Federal Register of Legislation** ([`https://www.legislation.gov.au`](https://www.legislation.gov.au), Office of Parliamentary Counsel, Commonwealth of Australia) and redistributed under the [Creative Commons Attribution 4.0 International (`CC BY 4.0`)](https://creativecommons.org/licenses/by/4.0/) licence.

## Documentation

- [`docs/architecture.md`](docs/architecture.md) — Snapshot selection, OPC XHTML/DOCX AST mapping, zero-backtracking citation grammar, raw-EPUB falsification gate, sharded Lean 4 BST kernel design, the scoped definition theory, and definition binding hazards.
- [`results/SCHEMA.md`](results/SCHEMA.md) — Exact column contract and fault taxonomy for `results/proved.*`, `results/mechanical.*`, `results/hazards.*`, and `results/summary.json`.
- [`AGENTS.md`](AGENTS.md) — Repository invariants (zero comments in code, polite API throttling, host placement, zero-axiom export gate).
