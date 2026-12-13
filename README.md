# `lean-aus-law`

**Formal verification and structural auditing for Australian Commonwealth legislation in Lean 4**, inspired by [`lexifina/lean-us-law`](https://github.com/lexifina/lean-us-law).

[![Lean 4](https://img.shields.io/badge/Lean_4-v4.16.0-0F223D?style=flat-square)](lean-toolchain)
[![Zero Axioms](https://img.shields.io/badge/Axioms-%5B%5D_(rfl_only)-1F6F78?style=flat-square)](AusLaw/AxiomAudit.lean)
[![Snapshot](https://img.shields.io/badge/Federal_Register_Snapshot-2026--12--09-D49A3A?style=flat-square)](results/summary.json)
[![In-Force Laws](https://img.shields.io/badge/In--Force_Laws-24%2C840_(99.94%25)-0F223D?style=flat-square)](results/summary.json)
[![Provisions](https://img.shields.io/badge/Active_Provisions-1%2C548%2C536-1F6F78?style=flat-square)](results/summary.json)
[![Interactive Explorer](https://img.shields.io/badge/Interactive_Explorer-Browse_All_14%2C395_Rows-CD4A2E?style=flat-square)](https://l0cka.github.io/lean-aus-law/)
[![License: MIT](https://img.shields.io/badge/Code_License-MIT-0F223D?style=flat-square)](LICENSE)

<p align="center">
  <img src="docs/lean-aus-law-infographic-charts.png" alt="Formally Verifying Australian Federal Law in Lean 4 — 2026-12-09 Full-Register Snapshot" width="760" />
</p>

<p align="center">
  <strong><a href="https://l0cka.github.io/lean-aus-law/">Launch Interactive Statutory Explorer &rarr;</a></strong> &nbsp;&middot;&nbsp;
  <a href="#browse-all-results-interactive-explorer--expandable-tables">Expand Full Tables Below</a> &nbsp;&middot;&nbsp;
  <a href="results/SCHEMA.md">Dataset Schema</a>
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

<!-- FULL_RESULTS_START -->
## Browse All Results (Interactive Explorer & Expandable Tables)

GitHub caps rendered Markdown and built-in CSV previews at 512 KB, whereas the full machine-verified dataset spans **14,395 rows** (`11.6 MB` across [`results/`](results/SCHEMA.md)). You can explore every row in two ways:

1. **[Launch the Interactive Statutory Explorer](https://l0cka.github.io/lean-aus-law/)** — Instant full-text search, filter pills, clickable Top-Law bar charts, side-by-side lexical vs read-in hazard comparisons, verbatim statutory excerpts, copyable Lean 4 theorem names, and CSV export across all `14,395` rows (served from [`docs/`](docs/index.html) via GitHub Pages).
2. **GitHub-native searchable CSV views** (each split under 500 KB so GitHub renders an interactive searchable table right in your browser) and **complete collapsible tables** below.

### GitHub-Searchable CSV Tables (`< 500 KB` Each)

| Dataset Slice | Rows | Size | Interactive GitHub Table |
| :--- | ---: | ---: | :--- |
| Tier 1 Live Cross-Ref Faults — Principal Acts (Operative) | **670** | 328 KB | [`results/views/tier1_operative_acts.csv`](results/views/tier1_operative_acts.csv) |
| Tier 1 Live Cross-Ref Faults — Legislative Instruments (Operative) | **616** | 357 KB | [`results/views/tier1_operative_instruments.csv`](results/views/tier1_operative_instruments.csv) |
| Tier 1B Formal Logic Proofs (Phantom Defs & Boundary Gaps) | **21** | 13 KB | [`results/views/tier1b_logic.csv`](results/views/tier1b_logic.csv) |
| Tier 2 Official OPC Misdescribed Amendments ((md) & (md not incorp)) | **100** | 46 KB | [`results/views/tier2_opc_misdescribed.csv`](results/views/tier2_opc_misdescribed.csv) |
| Tier 2 Unincorporated Amendments & Definition Scope Faults | **250** | 89 KB | [`results/views/tier2_unincorporated_and_defs.csv`](results/views/tier2_unincorporated_and_defs.csv) |
| Tier 2 Outdated Short-Title Citations | **654** | 317 KB | [`results/views/tier2_outdated_titles.csv`](results/views/tier2_outdated_titles.csv) |
| Scoped Definition Binding Hazards (All Kernel-Proved Sites) | **737** | 292 KB | [`results/views/hazards.csv`](results/views/hazards.csv) |

<details>
<summary><strong>Complete Table — All 21 Tier 1B Formal Logic Proofs (19 Phantom Imported Definitions + 2 Boundary Gaps)</strong></summary>

| # | Kind | Source Provision | Defect & Verbatim Reference | Lean 4 Theorem (`axioms = []`) | Register |
|---:|:---|:---|:---|:---|:---|
| 1 | `phantom_imported_definition` | Anti-Money Laundering and Counter-Terrorism Financing Act 2006 (Cth) s 5 (def member… | member of the staff of the Australian Crime Commission has the same meaning as in the Australian Crime Commission Act 2002. — 'member of the staff of… | `AusLaw.Proofs.C2006A00169.fault_logic_81c46f015cb3` | [C2026C00520](https://www.legislation.gov.au/C2026C00520) |
| 2 | `phantom_imported_definition` | Australian Charities and Not-for-profits Commission Regulations 2022 (Cth) s 1.5 (de… | private ancillary fund has the same meaning as in the Income Tax Assessment Act 1997. — 'private ancillary fund' imports definition 'private ancillar… | `AusLaw.Proofs.F2022L01301.fault_logic_9a9325020fb8` | [F2023C01018](https://www.legislation.gov.au/F2023C01018) |
| 3 | `phantom_imported_definition` | Australian Charities and Not-for-profits Commission Regulations 2022 (Cth) s 1.5 (de… | private ancillary fund guidelines has the same meaning as in the Income Tax Assessment Act 1997. — 'private ancillary fund guidelines' imports defini… | `AusLaw.Proofs.F2022L01301.fault_logic_d086c90851ac` | [F2023C01018](https://www.legislation.gov.au/F2023C01018) |
| 4 | `phantom_imported_definition` | Australian Security Intelligence Organisation Act 1979 (Cth) s 4 (def intercept_a_co… | intercept a communication passing over a telecommunications system has the same meaning as in the Telecommunications (Interception and Access) Act 19… | `AusLaw.Proofs.C2004A02123.fault_logic_24f1b85e185d` | [C2026C00492](https://www.legislation.gov.au/C2026C00492) |
| 5 | `phantom_imported_definition` | Civil Aviation Safety Regulations 1998 (Cth) s 139.705(1) (def airside) | airside of an aerodrome has the same meaning as airside of an airport in the Airports Act 1996. — 'airside' imports definition 'airside of an airport… | `AusLaw.Proofs.F1998B00220.fault_logic_b4d893a7975e` | [F2026C01047](https://www.legislation.gov.au/F2026C01047) |
| 6 | `phantom_imported_definition` | Civil Aviation Safety Regulations 1998 (Cth) s 92.085(1) (def screening_authority) | screening authority has the same meaning as in the Air Navigation Act 1920. — 'screening authority' imports definition 'screening authority' from 'Ai… | `AusLaw.Proofs.F1998B00220.fault_logic_fab9c27d1eba` | [F2026C01047](https://www.legislation.gov.au/F2026C01047) |
| 7 | `phantom_imported_definition` | Combating the Financing of People Smuggling and Other Measures Act 2011 (Cth) sch 3… | credit information file has the same meaning as in the Privacy Act 1988. — 'credit information file' imports definition 'credit information file' fro… | `AusLaw.Proofs.C2011A00060.fault_logic_fc940774fc67` | [C2011A00060](https://www.legislation.gov.au/C2011A00060) |
| 8 | `phantom_imported_definition` | Combating the Financing of People Smuggling and Other Measures Act 2011 (Cth) sch 3… | credit reporting agency has the same meaning as in the Privacy Act 1988. — 'credit reporting agency' imports definition 'credit reporting agency' fro… | `AusLaw.Proofs.C2011A00060.fault_logic_73e1be6b87ad` | [C2011A00060](https://www.legislation.gov.au/C2011A00060) |
| 9 | `phantom_imported_definition` | Coronavirus Economic Response Package (Payments and Benefits) Rules 2020 (Cth) s 4(1… | dad and partner pay has the same meaning as in the Paid Parental Leave Act 2010. — 'dad and partner pay' imports definition 'dad and partner pay' fro… | `AusLaw.Proofs.F2020L00419.fault_logic_aa7d5f3832ae` | [F2022C00026](https://www.legislation.gov.au/F2022C00026) |
| 10 | `phantom_imported_definition` | Coronavirus Economic Response Package (Payments and Benefits) Rules 2020 (Cth) s 4(1… | PPL period has the same meaning as in the Paid Parental Leave Act 2010. — 'PPL period' imports definition 'ppl period' from 'Paid Parental Leave Act… | `AusLaw.Proofs.F2020L00419.fault_logic_c7d56b4e2c77` | [F2022C00026](https://www.legislation.gov.au/F2022C00026) |
| 11 | `phantom_imported_definition` | Corporations Regulations 2001 (Cth) sch 10A pt 8 item 8.1(17) (def protected_member) | protected member has the same meaning as in the Retirement Savings Accounts Regulations 1997. — 'protected member' imports definition 'protected memb… | `AusLaw.Proofs.F2001B00274.fault_logic_74cb464986fb` | [F2026C00854](https://www.legislation.gov.au/F2026C00854) |
| 12 | `phantom_imported_definition` | Health Insurance Commission (Reform and Separation of Functions) Act 1997 (Cth) s 4… | Chairperson, in relation to the Commission, has the same meaning as in the Health Insurance Commission Act 1973. — 'Chairperson' imports definition '… | `AusLaw.Proofs.C2004A05252.fault_logic_94724541bbcd` | [C2023C00374](https://www.legislation.gov.au/C2023C00374) |
| 13 | `phantom_imported_definition` | Health Insurance Commission (Reform and Separation of Functions) Act 1997 (Cth) s 4… | contributor, in relation to a health benefits fund, has the same meaning as in the National Health Act 1953. — 'contributor' imports definition 'cont… | `AusLaw.Proofs.C2004A05252.fault_logic_3bbf45d7a87f` | [C2023C00374](https://www.legislation.gov.au/C2023C00374) |
| 14 | `phantom_imported_definition` | Health Insurance Commission (Reform and Separation of Functions) Act 1997 (Cth) s 47… | Managing Director, in relation to the Commission, has the same meaning as in the Health Insurance Commission Act 1973. — 'Managing Director' imports… | `AusLaw.Proofs.C2004A05252.fault_logic_8b9dfa2706e7` | [C2023C00374](https://www.legislation.gov.au/C2023C00374) |
| 15 | `phantom_imported_definition` | Income Tax Assessment Act 1936 (Cth) s 6(1) (def shareholders_funds) | shareholders’ funds has the same meaning as in the Life Insurance Act 1995. — 'shareholders’ funds' imports definition 'shareholders’ funds' from 'Li… | `AusLaw.Proofs.C1936A00027.fault_logic_5ab5c3564617` | [C2026C00454](https://www.legislation.gov.au/C2026C00454) |
| 16 | `phantom_imported_definition` | Law Enforcement (AFP Professional Standards and Related Measures) Act 2006 (Cth) sch… | collective agreement has the same meaning as in the Workplace Relations Act 1996. — 'collective agreement' imports definition 'collective agreement'… | `AusLaw.Proofs.C2006A00084.fault_logic_325e877226a7` | [C2006A00084](https://www.legislation.gov.au/C2006A00084) |
| 17 | `phantom_imported_definition` | Petroleum Resource Rent Tax Assessment Act 1987 (Cth) s 2 (def greater_sunrise_unit_… | Greater Sunrise unit area has the same meaning as in the Offshore Petroleum and Greenhouse Gas Storage Act 2006. — 'Greater Sunrise unit area' import… | `AusLaw.Proofs.C2004A03551.fault_logic_647b1665b5a9` | [C2024C00818](https://www.legislation.gov.au/C2024C00818) |
| 18 | `phantom_imported_definition` | Superannuation (Government Co-contribution for Low Income Earners) Act 2003 (Cth) s… | reportable fringe benefits total has the same meaning as in the Income Tax Assessment Act 1936. — 'reportable fringe benefits total' imports definiti… | `AusLaw.Proofs.C2004A01195.fault_logic_14769730fe4b` | [C2018C00325](https://www.legislation.gov.au/C2018C00325) |
| 19 | `phantom_imported_definition` | Trade Marks Act 1995 (Cth) s 6(1) (def australian_continental_shelf) | Australian continental shelf has the same meaning as in the Seas and Submerged Lands Act 1973. — 'Australian continental shelf' imports definition 'a… | `AusLaw.Proofs.C2004A04969.fault_logic_c93b444d76c0` | [C2026C00421](https://www.legislation.gov.au/C2026C00421) |
| 20 | `numeric_boundary_gap` | Farm Household Support Act 2014 (Cth) s 102A(2) | &lt; 1460 days vs &gt; 1460 days (missing 1460 days) — Sibling clauses /s/102A/ss/2 (&lt; 1460 days) and /s/102A/ss/3 (&gt; 1460 days) leave exact boundary value… | `AusLaw.Proofs.C2014A00012.fault_logic_7a83323f0b2d` | [C2022C00163](https://www.legislation.gov.au/C2022C00163) |
| 21 | `numeric_boundary_gap` | Taxation Administration Regulations 2017 (Cth) s 26(2) | &lt; $1 vs &gt; $1 (missing $1) — Sibling clauses /s/26/ss/2 (&lt; $1) and /s/26/ss/3 (&gt; $1) leave exact boundary value $1 uncovered | `AusLaw.Proofs.F2017L01227.fault_logic_05f47d66ca84` | [F2026C01210](https://www.legislation.gov.au/F2026C01210) |

</details>

<details>
<summary><strong>Complete Table — All 100 Official OPC Misdescribed Amendments (65 Unincorporable + 35 Editorial Patches)</strong></summary>

| # | Kind | Provision | Official OPC Endnote 4 Record | Register |
|---:|:---|:---|:---|:---|
| 1 | `(md not incorp)` | Anti-Money Laundering and Counter-Terrorism Financing Act 2006 (Cth) s 123 | s 123: am No 110, 2024; No 75, 2025 (md not incorp) | [C2026C00520](https://www.legislation.gov.au/C2026C00520) |
| 2 | `(md not incorp)` | Child Care Subsidy Minister’s Rules 2017 (Cth) s 48 | s 48: (md not incorp) F2018L01830 | [F2026C00800](https://www.legislation.gov.au/F2026C00800) |
| 3 | `(md not incorp)` | Civil Aviation Safety Regulations 1998 (Cth) | r 202.170 (prev r 202.4): am No 350, 2002 (md not incorp) | [F2026C01047](https://www.legislation.gov.au/F2026C01047) |
| 4 | `(md not incorp)` | Civil Aviation Safety Regulations 1998 (Cth) | r 202.171 (prev r 202.5): am No 350, 2002 (md not incorp) | [F2026C01047](https://www.legislation.gov.au/F2026C01047) |
| 5 | `(md not incorp)` | Civil Aviation Safety Regulations 1998 (Cth) | r 202.050 (prev r 202.1): am No 350, 2002 (md not incorp); F2016L01448 | [F2026C01047](https://www.legislation.gov.au/F2026C01047) |
| 6 | `(md not incorp)` | Civil Aviation Safety Regulations 1998 (Cth) | r 202.052 (prev r 202.3): am No 350, 2002 (md not incorp); F2016L01448 | [F2026C01047](https://www.legislation.gov.au/F2026C01047) |
| 7 | `(md not incorp)` | Civil Aviation Safety Regulations 1998 (Cth) | r 202.172 (prev r 202.6): am No 350, 2002 (md not incorp) | [F2026C01047](https://www.legislation.gov.au/F2026C01047) |
| 8 | `(md not incorp)` | Civil Aviation Safety Regulations 1998 (Cth) | r 202.051 (prev r 202.2): am No 350, 2002 (md not incorp); F2016L01448 | [F2026C01047](https://www.legislation.gov.au/F2026C01047) |
| 9 | `(md not incorp)` | Cocos (Keeling) Islands Act 1955 (Cth) s 12 | s 12: am No 4, 2016 (md not incorp) | [C2021C00085](https://www.legislation.gov.au/C2021C00085) |
| 10 | `(md not incorp)` | Corporations Regulations 2001 (Cth) | r 8.2.01: am No 301, 2010 (md not incorp); No 175, 2014; F2023L01458 | [F2026C00854](https://www.legislation.gov.au/F2026C00854) |
| 11 | `(md not incorp)` | Currency (Australian Coins) Determination 2019 (Cth) | Division 1 clause 1, table items 2 and 3 clause 1, table item 4 clause 2, table items 31 to 49 clause 2, table items 50 to 67 clause 2, tab… | [F2026C01271](https://www.legislation.gov.au/F2026C01271) |
| 12 | `(md not incorp)` | Currency (Australian Coins) Determination 2019 (Cth) | clause 3, table item 33 clause 3, table item 35 clause 3, table item 132 clause 3, table item 160 clause 3, table item 186 clause 3, table… | [F2026C01271](https://www.legislation.gov.au/F2026C01271) |
| 13 | `(md not incorp)` | Declaration under s178, s181, and s183 of the Environment Protection and Biodiversit… | Species that are vulnerable: am C2014L00001; F2005B02658; F2005B02659; F2005B02661; F2005B02663; F2005B02666; F2005B02669; F2005B02670; F20… | [F2026C01156](https://www.legislation.gov.au/F2026C01156) |
| 14 | `(md not incorp)` | Defence Determination 2016/19, Conditions of service (Cth) | 7.3.22: am: 2022/11; 2026/4 and 7 (md not incorp). | [F2026C01162](https://www.legislation.gov.au/F2026C01162) |
| 15 | `(md not incorp)` | Defence Determination 2016/19, Conditions of service (Cth) | 6.5.12A: ad: 2018/25. am: 2021/16; 2022/8. (md not incorp): 2023/1 (2nd occurring); 2025/4. | [F2026C01162](https://www.legislation.gov.au/F2026C01162) |
| 16 | `(md not incorp)` | Defence Determination 2016/19, Conditions of service (Cth) | 3.4.12: ad: 2023/7. am: 2023/8; 2024/2,10 (md not incorp) and 11. rs: 2025/2. am: 2025/18. | [F2026C01162](https://www.legislation.gov.au/F2026C01162) |
| 17 | `(md not incorp)` | Defence Determination 2016/19, Conditions of service (Cth) | 14.6.7: am: 2021/7; 2025/8 and 13 (md not incorp). | [F2026C01162](https://www.legislation.gov.au/F2026C01162) |
| 18 | `(md not incorp)` | Defence Determination 2016/19, Conditions of service (Cth) | 7.8.2A: ad: 2025/19 (md not incorp) and 20. | [F2026C01162](https://www.legislation.gov.au/F2026C01162) |
| 19 | `(md not incorp)` | Defence Determination 2016/19, Conditions of service (Cth) | 3.2.47L: ad: 2018/19. rs: 2020/4. am: 2020/28; 2025/1 and 3 (md not incorp); 2026/14. | [F2026C01162](https://www.legislation.gov.au/F2026C01162) |
| 20 | `(md not incorp)` | Defence Determination 2016/19, Conditions of service (Cth) | 14.3.5: am: 2018/29; 2021/17; 2025/8; 2026/12 (md not incorp), 15 and 17. | [F2026C01162](https://www.legislation.gov.au/F2026C01162) |
| 21 | `(md not incorp)` | Defence Determination 2016/19, Conditions of service (Cth) | 6.5.5: am: 2017/45; 2018/15; 2019/3; 2021/16. rs: 2021/14. am: 2022/11, 14 and 15; 2023/1 (2nd occurring) and 8; 2025/10 and 19; 2026/2 and… | [F2026C01162](https://www.legislation.gov.au/F2026C01162) |
| 22 | `(md not incorp)` | Defence Determination 2016/19, Conditions of service (Cth) | 7.8.2B: ad: 2025/19 (md not incorp). | [F2026C01162](https://www.legislation.gov.au/F2026C01162) |
| 23 | `(md not incorp)` | Defence Determination 2016/19, Conditions of service (Cth) | 7.4.29: am: 2016/41; 2017/42; 2018/43; 2019/36; 2021/6 and 25; 2023/2; 2024/5. rs: 2025/10. am: 2025/7 (md not incorp) and 10; 2026/8 (md n… | [F2026C01162](https://www.legislation.gov.au/F2026C01162) |
| 24 | `(md not incorp)` | Education Services for Overseas Students Act 2000 (Cth) s 111A | s 111A: am No 83, 2021 (md not incorp) | [C2026C00474](https://www.legislation.gov.au/C2026C00474) |
| 25 | `(md not incorp)` | Health Insurance (General Medical Services Table) Regulations 2021 (Cth) | cl 2.16.12A: am F2025L00636 (md not incorp) | [F2026C01183](https://www.legislation.gov.au/F2026C01183) |
| 26 | `(md not incorp)` | Health Insurance (Section 3C General Medical Services – Other Medical Practitioner)… | cl 1.11.1: am F2020L00535 (md not incorp) | [F2026C01214](https://www.legislation.gov.au/F2026C01214) |
| 27 | `(md not incorp)` | Migration Regulations 1994 (Cth) | cl 211.211: rs No 211, 1996 (md not incorp) (r 30.2 disallowed) | [F2026C01242](https://www.legislation.gov.au/F2026C01242) |
| 28 | `(md not incorp)` | Migration Regulations 1994 (Cth) | cl 866.223: am Act No 135, 2014 (md not incorp) | [F2026C01242](https://www.legislation.gov.au/F2026C01242) |
| 29 | `(md not incorp)` | Migration Regulations 1994 (Cth) | cl 213.321: rs No 211, 1996 (md not incorp) (r 30.6 disallowed) | [F2026C01242](https://www.legislation.gov.au/F2026C01242) |
| 30 | `(md not incorp)` | Migration Regulations 1994 (Cth) | cl 187.233: am No 103, 2015 (md not incorp); No 242, 2015; F2017L00816; F2018L00262 | [F2026C01242](https://www.legislation.gov.au/F2026C01242) |
| 31 | `(md not incorp)` | National Consumer Credit Protection Regulations 2010 (Cth) | r 28LI: am No 117, 2012 (md not incorp) | [F2026C00861](https://www.legislation.gov.au/F2026C00861) |
| 32 | `(md not incorp)` | National Consumer Credit Protection Regulations 2010 (Cth) | r 24C: ad No 185, 2010 (md not incorp) | [F2026C00861](https://www.legislation.gov.au/F2026C00861) |
| 33 | `(md not incorp)` | National Consumer Credit Protection Regulations 2010 (Cth) | r 28LK: ad No 201, 2011 (md not incorp) | [F2026C00861](https://www.legislation.gov.au/F2026C00861) |
| 34 | `(md not incorp)` | National Consumer Credit Protection Regulations 2010 (Cth) | r 28LFA: ad No 201, 2011 (md not incorp) | [F2026C00861](https://www.legislation.gov.au/F2026C00861) |
| 35 | `(md not incorp)` | National Consumer Credit Protection Regulations 2010 (Cth) | r 28LM: ad No 201, 2011 (md not incorp) | [F2026C00861](https://www.legislation.gov.au/F2026C00861) |
| 36 | `(md not incorp)` | National Consumer Credit Protection Regulations 2010 (Cth) | r 28LH: ad No 201, 2011 (md not incorp) | [F2026C00861](https://www.legislation.gov.au/F2026C00861) |
| 37 | `(md not incorp)` | National Consumer Credit Protection Regulations 2010 (Cth) | r 28LJ: ad No 201, 2011 (md not incorp) | [F2026C00861](https://www.legislation.gov.au/F2026C00861) |
| 38 | `(md not incorp)` | National Consumer Credit Protection Regulations 2010 (Cth) | r 28LFB: ad No 117, 2012 (md not incorp) | [F2026C00861](https://www.legislation.gov.au/F2026C00861) |
| 39 | `(md not incorp)` | National Consumer Credit Protection Regulations 2010 (Cth) | r 28LN: ad No 201, 2011 (md not incorp) | [F2026C00861](https://www.legislation.gov.au/F2026C00861) |
| 40 | `(md not incorp)` | National Consumer Credit Protection Regulations 2010 (Cth) | r 28LJ: am No 117, 2012 (md not incorp) | [F2026C00861](https://www.legislation.gov.au/F2026C00861) |
| 41 | `(md not incorp)` | National Consumer Credit Protection Regulations 2010 (Cth) | r 28LI: ad No 201, 2011 (md not incorp) | [F2026C00861](https://www.legislation.gov.au/F2026C00861) |
| 42 | `(md not incorp)` | National Consumer Credit Protection Regulations 2010 (Cth) | r 28LL: ad No 201, 2011 (md not incorp) | [F2026C00861](https://www.legislation.gov.au/F2026C00861) |
| 43 | `(md not incorp)` | National Consumer Credit Protection Regulations 2010 (Cth) | r 28LF: ad No 201, 2011 (md not incorp) | [F2026C00861](https://www.legislation.gov.au/F2026C00861) |
| 44 | `(md not incorp)` | National Consumer Credit Protection Regulations 2010 (Cth) | r 28LG: ad No 201, 2011 (md not incorp) | [F2026C00861](https://www.legislation.gov.au/F2026C00861) |
| 45 | `(md not incorp)` | National Transport Commission (Road Transport Legislation – Vehicle Standards) Regul… | r 21: am No 37, 2006 (md not incorp) | [F2016C00407](https://www.legislation.gov.au/F2016C00407) |
| 46 | `(md not incorp)` | National Transport Commission (Road Transport Legislation – Vehicle Standards) Regul… | r 40A: ad No 37, 2006 (md not incorp) | [F2016C00407](https://www.legislation.gov.au/F2016C00407) |
| 47 | `(md not incorp)` | National Transport Commission (Road Transport Legislation – Vehicle Standards) Regul… | r 40C: ad No 37, 2006 (md not incorp) | [F2016C00407](https://www.legislation.gov.au/F2016C00407) |
| 48 | `(md not incorp)` | National Transport Commission (Road Transport Legislation – Vehicle Standards) Regul… | Division 5: ad No 37, 2006 (md not incorp) | [F2016C00407](https://www.legislation.gov.au/F2016C00407) |
| 49 | `(md not incorp)` | National Transport Commission (Road Transport Legislation – Vehicle Standards) Regul… | r 16: am No 37, 2006 (md not incorp) | [F2016C00407](https://www.legislation.gov.au/F2016C00407) |
| 50 | `(md not incorp)` | National Transport Commission (Road Transport Legislation – Vehicle Standards) Regul… | r 40D: ad No 37, 2006 (md not incorp) | [F2016C00407](https://www.legislation.gov.au/F2016C00407) |
| 51 | `(md not incorp)` | National Transport Commission (Road Transport Legislation – Vehicle Standards) Regul… | r 40B: ad No 37, 2006 (md not incorp) | [F2016C00407](https://www.legislation.gov.au/F2016C00407) |
| 52 | `(md not incorp)` | Offshore Petroleum and Greenhouse Gas Storage Act 2006 (Cth) s 790C | s 790C: am No 43, 2020 (md not incorp); No 96, 2021 | [C2026C00394](https://www.legislation.gov.au/C2026C00394) |
| 53 | `(md not incorp)` | Offshore Petroleum and Greenhouse Gas Storage Act 2006 (Cth) s 790D | s 790D: am No 43, 2020 (md not incorp); No 96, 2021 | [C2026C00394](https://www.legislation.gov.au/C2026C00394) |
| 54 | `(md not incorp)` | Social Security Act 1991 (Cth) | Subdivision EA: ad No 106, 2000 (md not incorp) | [C2026C00519](https://www.legislation.gov.au/C2026C00519) |
| 55 | `(md not incorp)` | Social Security Act 1991 (Cth) | 1066-E1: am No 17, 2020 (md not incorp) | [C2026C00519](https://www.legislation.gov.au/C2026C00519) |
| 56 | `(md not incorp)` | Social Security Act 1991 (Cth) s 1361A | s 1361A: ad No 106, 2000 (md not incorp) | [C2026C00519](https://www.legislation.gov.au/C2026C00519) |
| 57 | `(md not incorp)` | Social Security Act 1991 (Cth) s 19AA | s 19AA: ad No 106, 2000 (md not incorp); No 169, 2015 | [C2026C00519](https://www.legislation.gov.au/C2026C00519) |
| 58 | `(md not incorp)` | Social Security Act 1991 (Cth) s 549E | s 549E: am No 45, 1998 (md not incorp); No 55, 2016; No 168, 2018 | [C2026C00519](https://www.legislation.gov.au/C2026C00519) |
| 59 | `(md not incorp)` | Social Security Act 1991 (Cth) s 565F | s 565F: ad No 106, 2000 (md not incorp) | [C2026C00519](https://www.legislation.gov.au/C2026C00519) |
| 60 | `(md not incorp)` | Social Security Act 1991 (Cth) s 565G | s 565G: ad No 106, 2000 (md not incorp) | [C2026C00519](https://www.legislation.gov.au/C2026C00519) |
| 61 | `(md not incorp)` | Superannuation (PSS) Approved Authority Inclusion Declaration 1995 (Cth) s 4 | s 4: am No 230, 1995; No 283, 1995; No 397, 1995; No 94, 1996; No 156, 1996; No 174, 1996; No 213, 1997; No 229, 1997; No 93, 1998 (md not… | [F2026C01238](https://www.legislation.gov.au/F2026C01238) |
| 62 | `(md not incorp)` | Superannuation (Self Managed Superannuation Funds) Taxation Act 1987 (Cth) s 3 | s 3: am No 138, 1987; Nos 97 and 105, 1989; No 61, 1990; No 55, 1991; Nos 92 and 208, 1992; Nos 7, 84 and 118, 1993; No 53, 1995; No 60, 19… | [C2025C00124](https://www.legislation.gov.au/C2025C00124) |
| 63 | `(md not incorp)` | Superannuation Industry (Supervision) Act 1993 (Cth) s 126A | s 126A: am No 141, 2020 (md not incorp); No 69, 2023 | [C2026C00361](https://www.legislation.gov.au/C2026C00361) |
| 64 | `(md not incorp)` | Superannuation Industry (Supervision) Act 1993 (Cth) s 6 | s 6: am No 121, 1999; No 128, 1999; No 24, 2000; No 160, 2000; No 123, 2001; No 53, 2004; No 82, 2005; No 9, 2007; No 154, 2007; No 145, 20… | [C2026C00361](https://www.legislation.gov.au/C2026C00361) |
| 65 | `(md not incorp)` | Tax Agent Services Act 2009 (Cth) s 70-30 | s 70-30: am No 120, 2013; No 37, 2024; No 38, 2024 (md not incorp); No 14, 2025; No 86, 2026 | [C2026C00441](https://www.legislation.gov.au/C2026C00441) |
| 66 | `(md)` | Carbon Credits (Carbon Farming Initiative) Act 2011 (Cth) | Division 2 heading: rs No 119, 2014 (md) | [C2024C00490](https://www.legislation.gov.au/C2024C00490) |
| 67 | `(md)` | Carbon Credits (Carbon Farming Initiative) Rule 2015 (Cth) s 125 | s 125: ad (md) F2022L00492 | [F2026C00890](https://www.legislation.gov.au/F2026C00890) |
| 68 | `(md)` | Corporations Act 2001 (Cth) s 211 | s 211: am No 61, 2013 (md) | [C2026C00432](https://www.legislation.gov.au/C2026C00432) |
| 69 | `(md)` | Corporations Regulations 2001 (Cth) sch 10BA | Schedule 10BA: ad No 324, 2005 (md) | [F2026C00854](https://www.legislation.gov.au/F2026C00854) |
| 70 | `(md)` | Great Barrier Reef Marine Park Act 1975 (Cth) s 61B | s 61B: am No 25, 1995; No 15, 2001; No 125, 2008; No 4, 2010; No 62, 2014 (md) | [C2025C00131](https://www.legislation.gov.au/C2025C00131) |
| 71 | `(md)` | Income Tax Assessment Act 1997 (Cth) s 820-185 | s 820-185: am No 53, 2002; No 142, 2003; No 101, 2006; No 110, 2014 (md); No 23, 2024 | [C2026C00471](https://www.legislation.gov.au/C2026C00471) |
| 72 | `(md)` | Income Tax Assessment Act 1997 (Cth) s 820-85 | s 820-85: am No 53, 2002; No 142, 2003; No 101, 2006; No 110, 2014 (md); No 23, 2024; No 136, 2024 | [C2026C00471](https://www.legislation.gov.au/C2026C00471) |
| 73 | `(md)` | Jervis Bay Territory Rural Fires Ordinance 2014 (Cth) sch 1A | Schedule 1A: ad No 5, 2015 (md) | [F2019C00912](https://www.legislation.gov.au/F2019C00912) |
| 74 | `(md)` | Judiciary Act 1903 (Cth) s 88 | s. 88: am. No. 157, 1989; No. 140, 2003; No 10, 2015 (md) | [C2024C00864](https://www.legislation.gov.au/C2024C00864) |
| 75 | `(md)` | Licence Area Plan - Cairns (Radio) - October 1997 (Cth) | Attachment 1.15: rs. No.1 of 2011; am. No.1 of 2017; rs. No.1 of 2018 (md). | [F2018C00600](https://www.legislation.gov.au/F2018C00600) |
| 76 | `(md)` | Licence Area Plan - Cairns (Radio) - October 1997 (Cth) | Attachment 1.16: rs. No.1 of 2011; am. No.1 of 2017; rs. No.1 of 2018 (md). | [F2018C00600](https://www.legislation.gov.au/F2018C00600) |
| 77 | `(md)` | Licence Area Plan - Cairns (Radio) - October 1997 (Cth) | Attachment 1.18: rs. No.1 of 2011; am. No.1 of 2017; rs. No.1 of 2018 (md). | [F2018C00600](https://www.legislation.gov.au/F2018C00600) |
| 78 | `(md)` | Licence Area Plan - Cairns (Radio) - October 1997 (Cth) | Attachment 1.26: ad. Variation September 2004; rs. No.1 of 2011; am. No.1 of 2017; rs. No. 1 of 2018 (md). | [F2018C00600](https://www.legislation.gov.au/F2018C00600) |
| 79 | `(md)` | Licence Area Plan - Cairns (Radio) - October 1997 (Cth) | Attachment 1.22: ad. Variation October 1998; rs. No.1 of 2011; am. No.1 of 2017; rs. No.1 of 2018 (md). | [F2018C00600](https://www.legislation.gov.au/F2018C00600) |
| 80 | `(md)` | Licence Area Plan - Cairns (Radio) - October 1997 (Cth) | Attachment 1.19: rs. No.1 of 2011; am. No.1 of 2017; rs. No.1 of 2018 (md). | [F2018C00600](https://www.legislation.gov.au/F2018C00600) |
| 81 | `(md)` | Licence Area Plan - Cairns (Radio) - October 1997 (Cth) | Attachment 1.17: rs. No.1 of 2011; am. No.1 of 2017; rs. No.1 of 2018 (md). | [F2018C00600](https://www.legislation.gov.au/F2018C00600) |
| 82 | `(md)` | Licence Area Plan - Cairns (Radio) - October 1997 (Cth) | Attachment 1.20: rep. Variation October 1998; ad. No.1 of 2011; am. No.1 of 2017; rs. No.1 of 2018 (md). | [F2018C00600](https://www.legislation.gov.au/F2018C00600) |
| 83 | `(md)` | Licence Area Plan - Cairns (Radio) - October 1997 (Cth) | Attachment 1.21: am. Variation October 1998; rs. No.1 of 2011; am. No.1 of 2017; rs. No.1 of 2018 (md). | [F2018C00600](https://www.legislation.gov.au/F2018C00600) |
| 84 | `(md)` | Licence Area Plan - Warrnambool Radio (Cth) | Attachment 2.1: am. No.1 of 2004 (md); rs. No.1 of 2018 | [F2018C00250](https://www.legislation.gov.au/F2018C00250) |
| 85 | `(md)` | Licence Area Plan - Warrnambool Radio (Cth) | Attachment 1.7: am; No.1 of 2004 (md); rs. No.1 of 2018 | [F2018C00250](https://www.legislation.gov.au/F2018C00250) |
| 86 | `(md)` | Licence Area Plan - Warrnambool Radio (Cth) | Schedule One: am. No. 1 of 2004 (md); am. No.1 of 2018 | [F2018C00250](https://www.legislation.gov.au/F2018C00250) |
| 87 | `(md)` | Licence Area Plan - Warrnambool Radio (Cth) | Attachment 1.1: am. No. 1 of 2004 (md); rs. No.1 of 2018 | [F2018C00250](https://www.legislation.gov.au/F2018C00250) |
| 88 | `(md)` | Migration Regulations 1994 (Cth) | cl 152.411: am No 91, 1997 (md) | [F2026C01242](https://www.legislation.gov.au/F2026C01242) |
| 89 | `(md)` | Migration Regulations 1994 (Cth) pt 790 | Part 790: ad Act No 135, 2014 (md) | [F2026C01242](https://www.legislation.gov.au/F2026C01242) |
| 90 | `(md)` | Offshore Petroleum and Greenhouse Gas Storage Act 2006 (Cth) | c 77A: am No 36, 2013 (md); No 43, 2024 | [C2026C00394](https://www.legislation.gov.au/C2026C00394) |
| 91 | `(md)` | Offshore Petroleum and Greenhouse Gas Storage Act 2006 (Cth) | c 87: am No 11, 2013 (md) | [C2026C00394](https://www.legislation.gov.au/C2026C00394) |
| 92 | `(md)` | Offshore Petroleum and Greenhouse Gas Storage Act 2006 (Cth) s 675 | s 675: am No 21, 2008; No 112, 2011; No 11, 2013 (md); No 36, 2013 | [C2026C00394](https://www.legislation.gov.au/C2026C00394) |
| 93 | `(md)` | Patents Act 1990 (Cth) s 102 | s 102: am No 140, 2000 (md); No 160, 2001; No 35, 2012; No 9, 2020 | [C2026C00446](https://www.legislation.gov.au/C2026C00446) |
| 94 | `(md)` | Superannuation (PSSAP) Trust Deed (Cth) | r 3.6.3: am 11th Amdt, 2015 (md); F2017L00658; F2026L00615 | [F2026C00697](https://www.legislation.gov.au/F2026C00697) |
| 95 | `(md)` | Superannuation Industry (Supervision) Regulations 1994 (Cth) | r 12.19: am No 155, 2013 (md) | [F2026C00541](https://www.legislation.gov.au/F2026C00541) |
| 96 | `(md)` | Taxation Administration Act 1953 (Cth) | Subdivision 12-FAA: ad No 9, 2007 (md) | [C2026C00516](https://www.legislation.gov.au/C2026C00516) |
| 97 | `(md)` | Taxation Administration Act 1953 (Cth) s 12-312 | s 12-312: ad No 9, 2007 (md) | [C2026C00516](https://www.legislation.gov.au/C2026C00516) |
| 98 | `(md)` | Taxation Administration Act 1953 (Cth) s 12-313 | s 12-313: ad No 9, 2007 (md) | [C2026C00516](https://www.legislation.gov.au/C2026C00516) |
| 99 | `(md)` | Trade Marks Regulations 1995 (Cth) | r 21.35: am No 122, 2008; No 31, 2013 (md); F2016L01754; F2024L01299 | [F2026C00009](https://www.legislation.gov.au/F2026C00009) |
| 100 | `(md)` | Trade Marks Regulations 1995 (Cth) | r 7.1: am No 31, 2013 (md) | [F2026C00009](https://www.legislation.gov.au/F2026C00009) |

</details>

<details>
<summary><strong>Complete Table — All 135 In-Force Laws with Unincorporated Commenced Amendments (as at 2026-12-09)</strong></summary>

| # | In-Force Act or Legislative Instrument | Series | Type | Compilation |
|---:|:---|:---|:---|:---|
| 1 | *A New Tax System (Family Assistance) Act 1999* | `C2004A00490` | Act | [C2026C00331](https://www.legislation.gov.au/C2026C00331) |
| 2 | *ASIC Corporations (Auditing) Instrument 2026/469* | `F2026L01229` | LI | [F2026C00988](https://www.legislation.gov.au/F2026C00988) |
| 3 | *ASIC Corporations (Cash Settlement Fact Sheet and Confirming Transactions) Instrument 202…* | `F2022L01249` | LI | [F2022L01249](https://www.legislation.gov.au/F2022L01249) |
| 4 | *ASIC Corporations (Employee Share Schemes) Instrument 2022/1021* | `F2022L01686` | LI | [F2022L01686](https://www.legislation.gov.au/F2022L01686) |
| 5 | *ASIC Corporations (Financial Requirements for Issuers of Retail OTC Derivatives) Instrume…* | `F2022L01181` | LI | [F2026C00742](https://www.legislation.gov.au/F2026C00742) |
| 6 | *ASIC Corporations (Financial Services Guides) Instrument 2022/910* | `F2022L01530` | LI | [F2022L01530](https://www.legislation.gov.au/F2022L01530) |
| 7 | *ASIC Corporations (Group Purchasing Bodies) Instrument 2018/751* | `F2018L01313` | LI | [F2024C01051](https://www.legislation.gov.au/F2024C01051) |
| 8 | *ASIC Corporations (In-use Notices for Employer-sponsored Superannuation and Superannuatio…* | `F2022L00762` | LI | [F2022L00762](https://www.legislation.gov.au/F2022L00762) |
| 9 | *ASIC Corporations (Notification of Authorised Representatives) Instrument 2022/301* | `F2022L00756` | LI | [F2022L00756](https://www.legislation.gov.au/F2022L00756) |
| 10 | *ASIC Corporations (Shorter PDS and Delivery of Accessible Financial Products Disclosure b…* | `F2022L00764` | LI | [F2026C00748](https://www.legislation.gov.au/F2026C00748) |
| 11 | *ASIC Corporations (Wholly-owned Companies) Instrument 2026/533* | `F2026L01307` | LI | [F2026L01307](https://www.legislation.gov.au/F2026L01307) |
| 12 | *ASIC Market Integrity Rules (Futures Markets) Class Waiver 2018/313* | `F2018L00551` | LI | [F2024C00267](https://www.legislation.gov.au/F2024C00267) |
| 13 | *Acts Interpretation (Substituted References) Order 1998* | `F2008B00163` | LI | [F2008B00163](https://www.legislation.gov.au/F2008B00163) |
| 14 | *Aged Care (Leave from Approved Residential Care Homes) (Situation of Emergency—Human Coro…* | `F2025L01242` | LI | [F2025C01261](https://www.legislation.gov.au/F2025C01261) |
| 15 | *Aged Care Rules 2025* | `F2025L01173` | LI | [F2026C01276](https://www.legislation.gov.au/F2026C01276) |
| 16 | *Australian Trade Commission (Transitional Provisions and Consequential Amendments) Act 19…* | `C2004A03226` | Act | [C2004A03226](https://www.legislation.gov.au/C2004A03226) |
| 17 | *Biosecurity (First Point of Entry—Port of Brisbane) Determination 2019* | `F2019L00757` | LI | [F2026C01014](https://www.legislation.gov.au/F2026C01014) |
| 18 | *Blue, Fin and Sei Whale Recovery Plan 2005-2010* | `F2005L01892` | LI | [F2005L01892](https://www.legislation.gov.au/F2005L01892) |
| 19 | *CASA EX108/25 — Operation of RPA Near People and BVLOS (Emergency Service Operations) Exe…* | `F2025L01653` | LI | [F2025L01653](https://www.legislation.gov.au/F2025L01653) |
| 20 | *Carbon Credits (Carbon Farming Initiative—Reducing Methane Emissions from Landfill Gas) M…* | `F2025L01430` | LI | [F2025L01430](https://www.legislation.gov.au/F2025L01430) |
| 21 | *Child Support (Registration and Collection) Act 1988* | `C2004A03596` | Act | [C2026C00287](https://www.legislation.gov.au/C2026C00287) |
| 22 | *Civil Aviation Legislation Amendment Act 1995* | `C2004A04932` | Act | [C2004A04932](https://www.legislation.gov.au/C2004A04932) |
| 23 | *Clean Energy Regulator Regulations 2018* | `F2018L01623` | LI | [F2026C00136](https://www.legislation.gov.au/F2026C00136) |
| 24 | *Commonwealth Banks Act 1973* | `C1973A00018` | Act | [C1973A00018](https://www.legislation.gov.au/C1973A00018) |
| 25 | *Commonwealth Places (Mirror Taxes) Modification of Applied Laws (Queensland) Notice 2002* | `F2006B07691` | LI | [F2006B07691](https://www.legislation.gov.au/F2006B07691) |
| 26 | *Community Radio Licence Area Plan - Bordertown (Radio) - August 1996* | `F2005B00681` | LI | [F2005B00681](https://www.legislation.gov.au/F2005B00681) |
| 27 | *Community Radio Licence Area Plan - Tenterfield (Radio) - December 1996* | `F2005B00631` | LI | [F2005B00631](https://www.legislation.gov.au/F2005B00631) |
| 28 | *Community and Open Narrowcasting Radio Licence Area Plan - Ceduna (Radio) - July 1996* | `F2005B00691` | LI | [F2005B00691](https://www.legislation.gov.au/F2005B00691) |
| 29 | *Competition Policy Reform Act 1995* | `C2004A04938` | Act | [C2004A04938](https://www.legislation.gov.au/C2004A04938) |
| 30 | *Competition and Consumer Regulations 2010* | `F1996B01420` | LI | [F2026C00856](https://www.legislation.gov.au/F2026C00856) |
| 31 | *Corporate Law Reform Act 1992* | `C2004A04501` | Act | [C2004A04501](https://www.legislation.gov.au/C2004A04501) |
| 32 | *Corporations Act 2001* | `C2004A00818` | Act | [C2026C00432](https://www.legislation.gov.au/C2026C00432) |
| 33 | *Corporations Regulations 2001* | `F2001B00274` | LI | [F2026C00854](https://www.legislation.gov.au/F2026C00854) |
| 34 | *Criminal Code Act 1995* | `C2004A04868` | Act | [C2026C00538](https://www.legislation.gov.au/C2026C00538) |
| 35 | *Currency (Royal Australian Mint) Determination 2002 (No. 2)* | `F2005B02908` | LI | [F2005B02908](https://www.legislation.gov.au/F2005B02908) |
| 36 | *Currency (Royal Australian Mint) Determination 2002 (No. 3)* | `F2005B02910` | LI | [F2005B02910](https://www.legislation.gov.au/F2005B02910) |
| 37 | *Currency (Royal Australian Mint) Determination 2002 (No. 5)* | `F2005B02912` | LI | [F2005B02912](https://www.legislation.gov.au/F2005B02912) |
| 38 | *Currency Determination 1999 (No. 1)* | `F2006B00607` | LI | [F2006B00607](https://www.legislation.gov.au/F2006B00607) |
| 39 | *Currency Determination 1999 (No. 2)* | `F2005B03051` | LI | [F2005B03051](https://www.legislation.gov.au/F2005B03051) |
| 40 | *Currency Determination 1999 (No. 5)* | `F2006B00480` | LI | [F2006B00480](https://www.legislation.gov.au/F2006B00480) |
| 41 | *Currency Determination No. 3 of 1995* | `F2005B02823` | LI | [F2005B02823](https://www.legislation.gov.au/F2005B02823) |
| 42 | *Currency Determination No. 5 of 1994* | `F2008B00106` | LI | [F2008B00106](https://www.legislation.gov.au/F2008B00106) |
| 43 | *Defence Determination 2016/19, Conditions of service* | `F2016L00643` | LI | [F2026C01162](https://www.legislation.gov.au/F2026C01162) |
| 44 | *Digital ID (AGDIS) Data Standards 2024* | `F2024L01443` | LI | [F2024L01443](https://www.legislation.gov.au/F2024L01443) |
| 45 | *Electronic Transactions Regulations 2020* | `F2020L00956` | LI | [F2025C01016](https://www.legislation.gov.au/F2025C01016) |
| 46 | *Environment Protection and Biodiversity Conservation Act 1999* | `C2004A00485` | Act | [C2026C00369](https://www.legislation.gov.au/C2026C00369) |
| 47 | *Environment Protection and Biodiversity Conservation Act 1999 - Proclamation - Australian…* | `F2007B00696` | LI | [F2007B00696](https://www.legislation.gov.au/F2007B00696) |
| 48 | *Environment Protection and Biodiversity Conservation Act 1999 - Proclamation - Booderee N…* | `F2007B00697` | LI | [F2007B00697](https://www.legislation.gov.au/F2007B00697) |
| 49 | *Environment Protection and Biodiversity Conservation Act 1999 - Proclamation - Norfolk Is…* | `F2008B00735` | LI | [F2008B00735](https://www.legislation.gov.au/F2008B00735) |
| 50 | *Environment Protection and Biodiversity Conservation Act 1999 - Proclamation - Norfolk Is…* | `F2008B00733` | LI | [F2008B00733](https://www.legislation.gov.au/F2008B00733) |
| 51 | *Environment Protection and Biodiversity Conservation Act 1999 - Proclamation - Uluru-Kata…* | `F2008B00724` | LI | [F2008B00724](https://www.legislation.gov.au/F2008B00724) |
| 52 | *Environment Protection and Biodiversity Conservation Act 1999 - Register of Critical Habi…* | `F2009B00248` | LI | [F2009B00248](https://www.legislation.gov.au/F2009B00248) |
| 53 | *Environment Protection and Biodiversity Conservation Act 1999 - section 269A - Adoption o…* | `F2005L01896` | LI | [F2005L01896](https://www.legislation.gov.au/F2005L01896) |
| 54 | *Environment Protection and Biodiversity Conservation Act 1999 - section 269A - Adoption o…* | `F2005L01289` | LI | [F2005L01289](https://www.legislation.gov.au/F2005L01289) |
| 55 | *Environment Protection and Biodiversity Conservation Act 1999 - section 269A - Adoption o…* | `F2005L02519` | LI | [F2005L02519](https://www.legislation.gov.au/F2005L02519) |
| 56 | *Environment Protection and Biodiversity Conservation Act 1999 - section 269A - Adoption o…* | `F2005L03453` | LI | [F2005L03453](https://www.legislation.gov.au/F2005L03453) |
| 57 | *Environment Protection and Biodiversity Conservation Act 1999 - section 269A - Instrument…* | `F2011L00621` | LI | [F2011L00621](https://www.legislation.gov.au/F2011L00621) |
| 58 | *Environment Protection and Biodiversity Conservation Regulations 2025* | `F2025L01584` | LI | [F2026C00868](https://www.legislation.gov.au/F2026C00868) |
| 59 | *Export Control (Tariff Rate Quotas—Sheepmeat and Goatmeat Export to the European Union an…* | `F2019L01564` | LI | [F2026C00056](https://www.legislation.gov.au/F2026C00056) |
| 60 | *Family Law Regulations 2024* | `F2024L01638` | LI | [F2026C00931](https://www.legislation.gov.au/F2026C00931) |
| 61 | *Federal Court and Federal Circuit and Family Court Regulations 2022* | `F2023L00023` | LI | [F2026C00371](https://www.legislation.gov.au/F2026C00371) |
| 62 | *Fisheries Management (Fishing Levy Collection) Regulations 2018* | `F2018L01536` | LI | [F2026C00018](https://www.legislation.gov.au/F2026C00018) |
| 63 | *Fishing Levy Regulations 2018* | `F2018L01542` | LI | [F2026C00023](https://www.legislation.gov.au/F2026C00023) |
| 64 | *Health Insurance (Section 3C General Medical Services – Allied Health and other Primary H…* | `F2024L00111` | LI | [F2026C01213](https://www.legislation.gov.au/F2026C01213) |
| 65 | *Health Insurance Regulations 2018* | `F2018L01365` | LI | [F2026C01186](https://www.legislation.gov.au/F2026C01186) |
| 66 | *High Court Rules 2004* | `F2004B00343` | LI | [F2026C00188](https://www.legislation.gov.au/F2026C00188) |
| 67 | *Housing Australia Investment Mandate Direction 2018* | `F2018L00994` | LI | [F2026C00787](https://www.legislation.gov.au/F2026C00787) |
| 68 | *Income Tax Assessment (1997 Act) Regulations 2021* | `F2021L00206` | LI | [F2026C00602](https://www.legislation.gov.au/F2026C00602) |
| 69 | *Income Tax Assessment Act 1997* | `C2004A05138` | Act | [C2026C00471](https://www.legislation.gov.au/C2026C00471) |
| 70 | *Industry Research and Development Act 1986 - Biotechnology Innovation Fund Directions No.…* | `F2009B00223` | LI | [F2009B00223](https://www.legislation.gov.au/F2009B00223) |
| 71 | *Licence Area Plan - Ballarat (Radio) - August 1997* | `F2005B00773` | LI | [F2005B00773](https://www.legislation.gov.au/F2005B00773) |
| 72 | *Licence Area Plan - Bridgetown (Radio) - October 1996* | `F2005B01236` | LI | [F2005B01236](https://www.legislation.gov.au/F2005B01236) |
| 73 | *Licence Area Plan - Inverell (Radio) - June 1998* | `F2005B00615` | LI | [F2005B00615](https://www.legislation.gov.au/F2005B00615) |
| 74 | *Licence Area Plan - Katanning (Radio) - October 1996* | `F2005B01220` | LI | [F2005B01220](https://www.legislation.gov.au/F2005B01220) |
| 75 | *Licence Area Plan - Nambour Radio - December 2000* | `F2005B00931` | LI | [F2005B00931](https://www.legislation.gov.au/F2005B00931) |
| 76 | *Licence Area Plan - Narrogin (Radio) - October 1996* | `F2005B01222` | LI | [F2005B01222](https://www.legislation.gov.au/F2005B01222) |
| 77 | *Licence Area Plan - Parkes (Radio) - May 1997* | `F2005B01133` | LI | [F2005B01133](https://www.legislation.gov.au/F2005B01133) |
| 78 | *Life Insurance Regulations 2024* | `F2024L00195` | LI | [F2024L00195](https://www.legislation.gov.au/F2024L00195) |
| 79 | *List of Exempt Native Specimens Instrument 2001* | `F2005B02138` | LI | [F2026C01243](https://www.legislation.gov.au/F2026C01243) |
| 80 | *Migration (Arrangements for Subclass 462 (Work and Holiday) Visa) Instrument 2026* | `F2026L00883` | LI | [F2026L00883](https://www.legislation.gov.au/F2026L00883) |
| 81 | *Migration (Subclass 462 (Work and Holiday) Visa Pre-application Process) Determination (L…* | `F2024L01141` | LI | [F2024L01141](https://www.legislation.gov.au/F2024L01141) |
| 82 | *Migration Regulations 1994* | `F1996B03551` | LI | [F2026C01242](https://www.legislation.gov.au/F2026C01242) |
| 83 | *National Health (Highly Specialised Drugs Program) Special Arrangement 2021* | `F2021L00374` | LI | [F2026C01187](https://www.legislation.gov.au/F2026C01187) |
| 84 | *National Health (Listed Drugs on F1 or F2) Determination 2021* | `F2021L00390` | LI | [F2026C01159](https://www.legislation.gov.au/F2026C01159) |
| 85 | *National Health (Listing of Pharmaceutical Benefits) Instrument 2024* | `F2024L00426` | LI | [F2026C01205](https://www.legislation.gov.au/F2026C01205) |
| 86 | *National Health (Minimum Stockholding) Determination 2023* | `F2023L00919` | LI | [F2026C01168](https://www.legislation.gov.au/F2026C01168) |
| 87 | *National Health (Pharmaceutical Benefits Scheme‑Exempt items ‑ Section 84AH) Determinatio…* | `F2017L01265` | LI | [F2026C00994](https://www.legislation.gov.au/F2026C00994) |
| 88 | *National Health (Price and Special Patient Contribution) Determination 2022* | `F2022L01295` | LI | [F2026C01195](https://www.legislation.gov.au/F2026C01195) |
| 89 | *National Health Act 1953* | `C1953A00095` | Act | [C2026C00410](https://www.legislation.gov.au/C2026C00410) |
| 90 | *National Security Information (Criminal and Civil Proceedings) Act 2004* | `C2004A01385` | Act | [C2022C00001](https://www.legislation.gov.au/C2022C00001) |
| 91 | *Norfolk Island Applied Laws Ordinance 2016* | `F2016L00729` | LI | [F2023C00532](https://www.legislation.gov.au/F2023C00532) |
| 92 | *Norfolk Island Applied Laws and Service Delivery (Queensland) Ordinance 2021* | `F2021L01821` | LI | [F2025C00739](https://www.legislation.gov.au/F2025C00739) |
| 93 | *Online Safety Act 2021* | `C2021A00076` | Act | [C2026C00396](https://www.legislation.gov.au/C2026C00396) |
| 94 | *Papua New Guinea (Staffing Assistance) Termination Act 1976* | `C2004A01500` | Act | [C2004A01500](https://www.legislation.gov.au/C2004A01500) |
| 95 | *Parliamentary and Judicial Retiring Allowances Act 1973* | `C2004A00035` | Act | [C2004A00035](https://www.legislation.gov.au/C2004A00035) |
| 96 | *Payment Systems (Regulation) Act 1998 - The Setting of Wholesale ('Interchange') Fees in…* | `F2006L00468` | LI | [F2009C00144](https://www.legislation.gov.au/F2009C00144) |
| 97 | *Policies and Practices of the IR & D Board in relation to the Pre-Seed Fund (PSF) Program…* | `F2009B00251` | LI | [F2009B00251](https://www.legislation.gov.au/F2009B00251) |
| 98 | *Postal and Telecommunications Amendment Act 1983* | `C2004A02864` | Act | [C2004A02864](https://www.legislation.gov.au/C2004A02864) |
| 99 | *Prices Justification Act 1973* | `C1973A00037` | Act | [C1973A00037](https://www.legislation.gov.au/C1973A00037) |
| 100 | *Privacy Act 1988* | `C2004A03712` | Act | [C2026C00227](https://www.legislation.gov.au/C2026C00227) |
| 101 | *Public Governance, Performance and Accountability (Section 75 Transfers) Determination 20…* | `F2025L00794` | LI | [F2026C00455](https://www.legislation.gov.au/F2026C00455) |
| 102 | *Public Governance, Performance and Accountability (Section 75 Transfers) Determination 20…* | `F2026L00935` | LI | [F2026L00935](https://www.legislation.gov.au/F2026L00935) |
| 103 | *Public Governance, Performance and Accountability Rule 2014* | `F2014L00911` | LI | [F2026C00700](https://www.legislation.gov.au/F2026C00700) |
| 104 | *Radiocommunications (Charges) Determination 2022* | `F2022L01245` | LI | [F2025C00857](https://www.legislation.gov.au/F2025C00857) |
| 105 | *Repatriation Acts Amendment Act 1974* | `C2004A00148` | Act | [C2004A00148](https://www.legislation.gov.au/C2004A00148) |
| 106 | *Repatriation Acts Amendment Act 1979* | `C2004A02028` | Act | [C2004A02028](https://www.legislation.gov.au/C2004A02028) |
| 107 | *Retirement Savings Accounts Regulations 1997* | `F1997B02633` | LI | [F2026C00369](https://www.legislation.gov.au/F2026C00369) |
| 108 | *Service and Execution of Process Regulations 2018* | `F2018L01040` | LI | [F2024C00350](https://www.legislation.gov.au/F2024C00350) |
| 109 | *Stevedoring Industry Act 1965* | `C1965A00066` | Act | [C2004C07091](https://www.legislation.gov.au/C2004C07091) |
| 110 | *Superannuation (CSS) (Surcharge Commutation Amount - Conversion Factors) Determination No…* | `F2008B00239` | LI | [F2008B00239](https://www.legislation.gov.au/F2008B00239) |
| 111 | *Superannuation (CSS) (Surcharge Deduction Amount - Conversion Factors) Determination No. 1* | `F2008B00403` | LI | [F2008B00403](https://www.legislation.gov.au/F2008B00403) |
| 112 | *Superannuation (CSS) Approved Part-time Employee Declaration No. 4* | `F2008B00479` | LI | [F2008B00479](https://www.legislation.gov.au/F2008B00479) |
| 113 | *Superannuation (PSS) (Surcharge Commutation Amount - Conversion Factors) Determination No…* | `F2008B00495` | LI | [F2008B00495](https://www.legislation.gov.au/F2008B00495) |
| 114 | *Superannuation (PSS) (Surcharge Deduction Amount - Conversion Factors) Determination No. 1* | `F2008B00262` | LI | [F2008B00262](https://www.legislation.gov.au/F2008B00262) |
| 115 | *Superannuation (PSSAP) Public Sector Employees Declaration 2005* | `F2005L01883` | LI | [F2005L01883](https://www.legislation.gov.au/F2005L01883) |
| 116 | *Superannuation (PSSAP) Unit Pricing Determination 2005* | `F2005L02074` | LI | [F2005L02074](https://www.legislation.gov.au/F2005L02074) |
| 117 | *Superannuation Act 1990 (Eligible Superannuation Schemes) Declaration No. 1* | `F2008B00482` | LI | [F2008B00482](https://www.legislation.gov.au/F2008B00482) |
| 118 | *Superannuation Industry (Supervision) Act 1993* | `C2004A04633` | Act | [C2026C00361](https://www.legislation.gov.au/C2026C00361) |
| 119 | *Superannuation Industry (Supervision) Regulations 1994* | `F1996B00580` | LI | [F2026C00541](https://www.legislation.gov.au/F2026C00541) |
| 120 | *Supreme Court Act 1933* | `C1933A00034` | Act | [C2004C02023](https://www.legislation.gov.au/C2004C02023) |
| 121 | *Surveillance Devices Act 2004* | `C2004A01387` | Act | [C2026C00371](https://www.legislation.gov.au/C2026C00371) |
| 122 | *Taxation (Multinational—Global and Domestic Minimum Tax) Rules 2024* | `F2024L01740` | LI | [F2026C00639](https://www.legislation.gov.au/F2026C00639) |
| 123 | *Taxation Administration Regulations 2017* | `F2017L01227` | LI | [F2026C01210](https://www.legislation.gov.au/F2026C01210) |
| 124 | *Telecommunications (Charges) Determination 2022* | `F2022L01253` | LI | [F2025C00856](https://www.legislation.gov.au/F2025C00856) |
| 125 | *Telecommunications (Interception and Access) Act 1979* | `C2004A02124` | Act | [C2026C00372](https://www.legislation.gov.au/C2026C00372) |
| 126 | *Telecommunications (Labelling Notice for Customer Equipment and Customer Cabling) Instrum…* | `F2025L00401` | LI | [F2025L00401](https://www.legislation.gov.au/F2025L00401) |
| 127 | *Telecommunications (Numbering Charges) (Allocation Charge) Determination 2025* | `F2025L00413` | LI | [F2025L00413](https://www.legislation.gov.au/F2025L00413) |
| 128 | *Tertiary Education Quality and Standards Agency (Charges) Regulations 2022* | `F2022L01523` | LI | [F2026C00007](https://www.legislation.gov.au/F2026C00007) |
| 129 | *Therapeutic Goods (Medical Devices—Authorised Supply) Rules 2022* | `F2022L01711` | LI | [F2025C01167](https://www.legislation.gov.au/F2025C01167) |
| 130 | *Therapeutic Goods (Medicines Watch List) Determination 2018* | `F2018L01679` | LI | [F2025C00244](https://www.legislation.gov.au/F2025C00244) |
| 131 | *Therapeutic Goods (Medicines and OTG—Authorised Supply) Rules 2022* | `F2022L01766` | LI | [F2026C00123](https://www.legislation.gov.au/F2026C00123) |
| 132 | *Therapeutic Goods (Serious Scarcity and Substitutable Medicine) (Dapsone) Instrument 2026* | `F2026L01050` | LI | [F2026L01050](https://www.legislation.gov.au/F2026L01050) |
| 133 | *Therapeutic Goods Act 1989* | `C2004A03952` | Act | [C2025C00525](https://www.legislation.gov.au/C2025C00525) |
| 134 | *Vehicle Standard (Australian Design Rule 42/02 – General Safety Requirements) 2006* | `F2006L03057` | LI | [F2007C00220](https://www.legislation.gov.au/F2007C00220) |
| 135 | *Veterans' Entitlements (Rewrite) Transition Act 1991* | `C2004A04148` | Act | [C2004A04148](https://www.legislation.gov.au/C2004A04148) |

</details>

<details>
<summary><strong>Complete Per-Law Index — All 419 In-Force Laws with Tier 1 Live Cross-Reference Faults (1,286 Operative Total)</strong></summary>

| Rank | In-Force Law | Series | Rep. Act | Miss. Ext. | Rep. Ext. | Rep. Int. | Total | Explore |
|---:|:---|:---|---:|---:|---:|---:|---:|:---|
| 1 | *Acts Interpretation (Substituted References — Section 19B) Order 1997* | `F2007B00254` | 11 | 3 | 29 | 0 | **43** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2007B00254) · [F2015C01004](https://www.legislation.gov.au/F2015C01004) |
| 2 | *Corporations Regulations 2001* | `F2001B00274` | 40 | 0 | 0 | 0 | **40** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2001B00274) · [F2026C00854](https://www.legislation.gov.au/F2026C00854) |
| 3 | *Offshore Petroleum and Greenhouse Gas Storage Act 2006* | `C2006A00014` | 35 | 0 | 0 | 3 | **38** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2006A00014) · [C2026C00394](https://www.legislation.gov.au/C2026C00394) |
| 4 | *A New Tax System (Family Assistance and Related Measures) Act 2000* | `C2004A00637` | 0 | 24 | 9 | 0 | **33** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00637) · [C2004C01310](https://www.legislation.gov.au/C2004C01310) |
| 5 | *Civil Aviation Safety Regulations 1998* | `F1998B00220` | 1 | 28 | 1 | 0 | **30** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F1998B00220) · [F2026C01047](https://www.legislation.gov.au/F2026C01047) |
| 6 | *Commonwealth Functions (Statutes Review) Act 1981* | `C2004A02451` | 23 | 1 | 0 | 0 | **24** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A02451) · [C2004C00357](https://www.legislation.gov.au/C2004C00357) |
| 7 | *A New Tax System (Family Assistance) Act 1999* | `C2004A00490` | 0 | 1 | 1 | 21 | **23** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00490) · [C2026C00331](https://www.legislation.gov.au/C2026C00331) |
| 8 | *Social Security Act 1991* | `C2004A04121` | 6 | 8 | 2 | 7 | **23** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04121) · [C2026C00519](https://www.legislation.gov.au/C2026C00519) |
| 9 | *Veterans' Entitlements Act 1986* | `C2004A03268` | 6 | 2 | 7 | 6 | **21** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A03268) · [C2026C00526](https://www.legislation.gov.au/C2026C00526) |
| 10 | *Income Tax Assessment Act 1997* | `C2004A05138` | 0 | 6 | 4 | 8 | **18** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A05138) · [C2026C00471](https://www.legislation.gov.au/C2026C00471) |
| 11 | *Superannuation (CSS) Eligible Employees Regulations 1976* | `F1996B02225` | 16 | 1 | 0 | 0 | **17** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F1996B02225) · [F2021C01111](https://www.legislation.gov.au/F2021C01111) |
| 12 | *Defence Forces Retirement Benefits Act 1948* | `C1948A00031` | 1 | 0 | 0 | 15 | **16** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1948A00031) · [C2022C00288](https://www.legislation.gov.au/C2022C00288) |
| 13 | *Fair Work Act 2009* | `C2009A00028` | 0 | 5 | 0 | 11 | **16** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2009A00028) · [C2026C00355](https://www.legislation.gov.au/C2026C00355) |
| 14 | *Governance Review Implementation (Treasury Portfolio Agencies) Act 2007* | `C2007A00074` | 0 | 2 | 13 | 0 | **15** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2007A00074) · [C2007A00074](https://www.legislation.gov.au/C2007A00074) |
| 15 | *Road Vehicle Standards Rules 2019* | `F2019L00198` | 15 | 0 | 0 | 0 | **15** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2019L00198) · [F2024C00112](https://www.legislation.gov.au/F2024C00112) |
| 16 | *Social Security (Coronavirus Economic Response—2020 Measures No. 14) Determin…* | `F2020L01093` | 0 | 11 | 4 | 0 | **15** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L01093) · [F2020L01093](https://www.legislation.gov.au/F2020L01093) |
| 17 | *Aged Care (Living Longer Living Better) Act 2013* | `C2013A00076` | 13 | 0 | 0 | 0 | **13** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2013A00076) · [C2016C00170](https://www.legislation.gov.au/C2016C00170) |
| 18 | *Commonwealth Serum Laboratories Act 1961* | `C1961A00038` | 13 | 0 | 0 | 0 | **13** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1961A00038) · [C2017C00073](https://www.legislation.gov.au/C2017C00073) |
| 19 | *Social Security (Coronavirus Economic Response—2020 Measures No. 16) Determin…* | `F2020L01671` | 0 | 9 | 4 | 0 | **13** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L01671) · [F2020L01671](https://www.legislation.gov.au/F2020L01671) |
| 20 | *Great Barrier Reef Marine Park Regulations 2019* | `F2019L00166` | 0 | 12 | 0 | 0 | **12** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2019L00166) · [F2024C01022](https://www.legislation.gov.au/F2024C01022) |
| 21 | *National Transport Commission (Road Transport Legislation – Vehicle Standards…* | `F2006L00264` | 12 | 0 | 0 | 0 | **12** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006L00264) · [F2016C00407](https://www.legislation.gov.au/F2016C00407) |
| 22 | *Social Security (Coronavirus Economic Response—2020 Measures No. 15) Determin…* | `F2020L01436` | 0 | 8 | 4 | 0 | **12** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L01436) · [F2020L01436](https://www.legislation.gov.au/F2020L01436) |
| 23 | *Australian Airlines (Conversion to Public Company) Act 1988* | `C2004A03599` | 10 | 1 | 0 | 0 | **11** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A03599) · [C2012C00793](https://www.legislation.gov.au/C2012C00793) |
| 24 | *Corporations Act 2001* | `C2004A00818` | 1 | 1 | 1 | 8 | **11** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00818) · [C2026C00432](https://www.legislation.gov.au/C2026C00432) |
| 25 | *Income Tax Assessment Act 1936* | `C1936A00027` | 0 | 1 | 3 | 6 | **10** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1936A00027) · [C2026C00454](https://www.legislation.gov.au/C2026C00454) |
| 26 | *Migration Regulations 1994* | `F1996B03551` | 9 | 0 | 1 | 0 | **10** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F1996B03551) · [F2026C01242](https://www.legislation.gov.au/F2026C01242) |
| 27 | *Military Superannuation and Benefits Trust Deed* | `F2005B00244` | 4 | 5 | 1 | 0 | **10** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2005B00244) · [F2022C00514](https://www.legislation.gov.au/F2022C00514) |
| 28 | *Trade Marks Regulations 1995* | `F1996B00084` | 10 | 0 | 0 | 0 | **10** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F1996B00084) · [F2026C00009](https://www.legislation.gov.au/F2026C00009) |
| 29 | *Aboriginal Land Rights (Northern Territory) Act 1976* | `C2004A01620` | 6 | 1 | 0 | 2 | **9** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A01620) · [C2024C00794](https://www.legislation.gov.au/C2024C00794) |
| 30 | *Commonwealth Banks Act 1959* | `C1959A00005` | 9 | 0 | 0 | 0 | **9** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1959A00005) · [C2023C00149](https://www.legislation.gov.au/C2023C00149) |
| 31 | *Commonwealth Teaching Service Act 1972* | `C1972A00013` | 9 | 0 | 0 | 0 | **9** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1972A00013) · [C2004C02964](https://www.legislation.gov.au/C2004C02964) |
| 32 | *Public Order (Protection of Persons and Property) Act 1971* | `C1971A00026` | 0 | 9 | 0 | 0 | **9** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1971A00026) · [C2018C00190](https://www.legislation.gov.au/C2018C00190) |
| 33 | *Aboriginal and Torres Strait Islander Act 2005* | `C2004A03898` | 2 | 0 | 0 | 6 | **8** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A03898) · [C2025C00105](https://www.legislation.gov.au/C2025C00105) |
| 34 | *Domestic Gas Reservation Act 2026* | `C2026A00119` | 0 | 8 | 0 | 0 | **8** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2026A00119) · [C2026A00119](https://www.legislation.gov.au/C2026A00119) |
| 35 | *Fisheries Levy Act 1984* | `C2004A03015` | 8 | 0 | 0 | 0 | **8** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A03015) · [C2016C00295](https://www.legislation.gov.au/C2016C00295) |
| 36 | *Legislation (Exemptions and Other Matters) Regulation 2015* | `F2015L01475` | 2 | 2 | 4 | 0 | **8** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2015L01475) · [F2026C00064](https://www.legislation.gov.au/F2026C00064) |
| 37 | *Moomba-Sydney Pipeline System Sale Act 1994* | `C2004A04746` | 8 | 0 | 0 | 0 | **8** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04746) · [C2018C00106](https://www.legislation.gov.au/C2018C00106) |
| 38 | *Radiocommunications (Transmitter Licence Tax) Determination 2025* | `F2025L00058` | 0 | 0 | 8 | 0 | **8** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L00058) · [F2026C00790](https://www.legislation.gov.au/F2026C00790) |
| 39 | *Social Security (Administration) Act 1999* | `C2004A00580` | 0 | 0 | 1 | 7 | **8** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00580) · [C2026C00442](https://www.legislation.gov.au/C2026C00442) |
| 40 | *Taxation Administration Act 1953* | `C1953A00001` | 0 | 4 | 0 | 4 | **8** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1953A00001) · [C2026C00516](https://www.legislation.gov.au/C2026C00516) |
| 41 | *Aged Care (Accommodation Payment Security) Act 2006* | `C2006A00026` | 7 | 0 | 0 | 0 | **7** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2006A00026) · [C2025C00601](https://www.legislation.gov.au/C2025C00601) |
| 42 | *National Transport Commission (Road Transport Legislation – Heavy Vehicle Sta…* | `F2006L00238` | 7 | 0 | 0 | 0 | **7** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006L00238) · [F2016C00773](https://www.legislation.gov.au/F2016C00773) |
| 43 | *National Transport Commission (Road Transport Legislation – Heavy Vehicles Re…* | `F2006L00243` | 7 | 0 | 0 | 0 | **7** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006L00243) · [F2016C00629](https://www.legislation.gov.au/F2016C00629) |
| 44 | *Parliamentary Contributory Superannuation Act 1948* | `C1948A00089` | 3 | 4 | 0 | 0 | **7** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1948A00089) · [C2026C00237](https://www.legislation.gov.au/C2026C00237) |
| 45 | *A New Tax System (Goods and Services Tax) Regulations 2019* | `F2019L00417` | 2 | 4 | 0 | 0 | **6** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2019L00417) · [F2026C01275](https://www.legislation.gov.au/F2026C01275) |
| 46 | *Assessment Rule 2016* | `F2016L01973` | 6 | 0 | 0 | 0 | **6** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2016L01973) · [F2016L01973](https://www.legislation.gov.au/F2016L01973) |
| 47 | *Defence Force (Superannuation) (Productivity Benefit) Determination 1988* | `F2005B01445` | 0 | 6 | 0 | 0 | **6** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2005B01445) · [F2015C00404](https://www.legislation.gov.au/F2015C00404) |
| 48 | *Parliamentary Injury Compensation Scheme Instrument 2016* | `F2016L00652` | 4 | 2 | 0 | 0 | **6** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2016L00652) · [F2016L00652](https://www.legislation.gov.au/F2016L00652) |
| 49 | *Radiocommunications (Transmitter Licence Tax) Act 1983* | `C2004A02854` | 0 | 0 | 6 | 0 | **6** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A02854) · [C2021C00245](https://www.legislation.gov.au/C2021C00245) |
| 50 | *Snowy Hydro Corporatisation Act 1997* | `C2004A05270` | 6 | 0 | 0 | 0 | **6** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A05270) · [C2014C00390](https://www.legislation.gov.au/C2014C00390) |
| 51 | *Biosecurity Act 2015* | `C2015A00061` | 5 | 0 | 0 | 0 | **5** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2015A00061) · [C2026C00403](https://www.legislation.gov.au/C2026C00403) |
| 52 | *Broadcasting Services Act 1992* | `C2004A04401` | 2 | 0 | 3 | 0 | **5** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04401) · [C2026C00414](https://www.legislation.gov.au/C2026C00414) |
| 53 | *Copyright Act 1968* | `C1968A00063` | 5 | 0 | 0 | 0 | **5** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1968A00063) · [C2026C00138](https://www.legislation.gov.au/C2026C00138) |
| 54 | *Environment Protection and Biodiversity Conservation Act 1999* | `C2004A00485` | 1 | 0 | 0 | 4 | **5** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00485) · [C2026C00369](https://www.legislation.gov.au/C2026C00369) |
| 55 | *Higher Education Support (Other Grants) Guidelines 2022* | `F2022L00347` | 3 | 2 | 0 | 0 | **5** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2022L00347) · [F2026C00838](https://www.legislation.gov.au/F2026C00838) |
| 56 | *Higher Education Support (VET) Guidelines 2026* | `F2026L00388` | 5 | 0 | 0 | 0 | **5** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00388) · [F2026L00388](https://www.legislation.gov.au/F2026L00388) |
| 57 | *Superannuation Act 1922* | `C1922A00033` | 1 | 0 | 0 | 4 | **5** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1922A00033) · [C2024C00825](https://www.legislation.gov.au/C2024C00825) |
| 58 | *Superannuation Act 1976* | `C2004A01462` | 1 | 1 | 2 | 1 | **5** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A01462) · [C2026C00326](https://www.legislation.gov.au/C2026C00326) |
| 59 | *Wool Services Privatisation Act 2000* | `C2004A00738` | 4 | 0 | 0 | 1 | **5** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00738) · [C2025C00024](https://www.legislation.gov.au/C2025C00024) |
| 60 | *Acts Interpretation (Substituted References - Section 19BA) Order 2004* | `F2007B01061` | 0 | 2 | 2 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2007B01061) · [F2025C00937](https://www.legislation.gov.au/F2025C00937) |
| 61 | *Australian Prudential Regulation Authority Act 1998* | `C2004A00310` | 0 | 0 | 4 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00310) · [C2024C00079](https://www.legislation.gov.au/C2024C00079) |
| 62 | *Australian Securities and Investments Commission Act 2001* | `C2004A00819` | 0 | 2 | 0 | 2 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00819) · [C2026C00504](https://www.legislation.gov.au/C2026C00504) |
| 63 | *Combating the Financing of People Smuggling and Other Measures Act 2011* | `C2011A00060` | 0 | 2 | 2 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2011A00060) · [C2011A00060](https://www.legislation.gov.au/C2011A00060) |
| 64 | *Competition and Consumer Act 2010* | `C2004A00109` | 1 | 0 | 0 | 3 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00109) · [C2026C00486](https://www.legislation.gov.au/C2026C00486) |
| 65 | *Federal Court Rules 2011* | `F2011L01551` | 3 | 1 | 0 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2011L01551) · [F2026C00512](https://www.legislation.gov.au/F2026C00512) |
| 66 | *Federal Court of Australia Act 1976* | `C2004A01586` | 4 | 0 | 0 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A01586) · [C2024C00819](https://www.legislation.gov.au/C2024C00819) |
| 67 | *Governance Review Implementation (AASB and AUASB) Act 2008* | `C2008A00061` | 2 | 2 | 0 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2008A00061) · [C2008A00061](https://www.legislation.gov.au/C2008A00061) |
| 68 | *Inspector-General of Aged Care Act 2023* | `C2023A00055` | 4 | 0 | 0 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2023A00055) · [C2025C00582](https://www.legislation.gov.au/C2025C00582) |
| 69 | *Maritime Transport and Offshore Facilities Security Regulations 2003* | `F2003B00383` | 3 | 0 | 1 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2003B00383) · [F2026C00073](https://www.legislation.gov.au/F2026C00073) |
| 70 | *Marriage Act 1961* | `C1961A00012` | 4 | 0 | 0 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1961A00012) · [C2026C00129](https://www.legislation.gov.au/C2026C00129) |
| 71 | *Mutual Assistance in Criminal Matters Act 1987* | `C2004A03494` | 0 | 4 | 0 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A03494) · [C2026C00386](https://www.legislation.gov.au/C2026C00386) |
| 72 | *Radiocommunications Act 1992* | `C2004A04465` | 1 | 1 | 2 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04465) · [C2025C00412](https://www.legislation.gov.au/C2025C00412) |
| 73 | *Radiocommunications Spectrum Marketing Plan (26 GHz Band) 2020* | `F2020L01450` | 4 | 0 | 0 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L01450) · [F2020L01450](https://www.legislation.gov.au/F2020L01450) |
| 74 | *Roads to Recovery Funding Conditions 2014* | `F2014L01359` | 4 | 0 | 0 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2014L01359) · [F2014L01359](https://www.legislation.gov.au/F2014L01359) |
| 75 | *Safety, Rehabilitation and Compensation Act 1988* | `C2004A03668` | 3 | 0 | 0 | 1 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A03668) · [C2026C00285](https://www.legislation.gov.au/C2026C00285) |
| 76 | *Social Security (Coronavirus Economic Response—2020 Measures No. 2) Determina…* | `F2020L00311` | 0 | 4 | 0 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L00311) · [F2022C00806](https://www.legislation.gov.au/F2022C00806) |
| 77 | *Social Security (Coronavirus Economic Response—2020 Measures No. 6) Determina…* | `F2020L00475` | 0 | 4 | 0 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L00475) · [F2021C00042](https://www.legislation.gov.au/F2021C00042) |
| 78 | *Superannuation Industry (Supervision) Regulations 1994* | `F1996B00580` | 1 | 3 | 0 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F1996B00580) · [F2026C00541](https://www.legislation.gov.au/F2026C00541) |
| 79 | *A New Tax System (Goods and Services Tax) Act 1999* | `C2004A00446` | 0 | 2 | 0 | 1 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00446) · [C2026C00081](https://www.legislation.gov.au/C2026C00081) |
| 80 | *Australian National Railways Commission Sale Act 1997* | `C2004A05189` | 2 | 0 | 1 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A05189) · [C2004C00908](https://www.legislation.gov.au/C2004C00908) |
| 81 | *Australian National University Act 1991* | `C2004A04206` | 0 | 0 | 0 | 3 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04206) · [C2014C00377](https://www.legislation.gov.au/C2014C00377) |
| 82 | *Australian War Memorial Heritage Management Plan 2022* | `F2023L00437` | 3 | 0 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2023L00437) · [F2023L00437](https://www.legislation.gov.au/F2023L00437) |
| 83 | *Carbon Credits (Carbon Farming Initiative—Industrial and Commercial Emissions…* | `F2021L01789` | 2 | 1 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L01789) · [F2021L01789](https://www.legislation.gov.au/F2021L01789) |
| 84 | *Defence Force Retirement and Death Benefits Act 1973* | `C2004A00006` | 3 | 0 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00006) · [C2026C00113](https://www.legislation.gov.au/C2026C00113) |
| 85 | *Families, Community Services and Indigenous Affairs and Other Legislation (20…* | `C2006A00082` | 0 | 2 | 1 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2006A00082) · [C2006A00082](https://www.legislation.gov.au/C2006A00082) |
| 86 | *Family Law (Superannuation) (Provision of Information — NSW State Authorities…* | `F2011L00027` | 0 | 3 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2011L00027) · [F2019C00280](https://www.legislation.gov.au/F2019C00280) |
| 87 | *Health Insurance (Diagnostic Imaging Accreditation) Instrument 2020* | `F2020L00351` | 3 | 0 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L00351) · [F2026C01092](https://www.legislation.gov.au/F2026C01092) |
| 88 | *Higher Education Funding Act 1988* | `C2004A03750` | 1 | 0 | 0 | 2 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A03750) · [C2025C00125](https://www.legislation.gov.au/C2025C00125) |
| 89 | *James Hardie (Investigations and Proceedings) Act 2004* | `C2004A01379` | 0 | 0 | 3 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A01379) · [C2015C00555](https://www.legislation.gov.au/C2015C00555) |
| 90 | *Judicial and Statutory Officers (Remuneration and Allowances) Act 1984* | `C2004A02968` | 3 | 0 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A02968) · [C2021C00464](https://www.legislation.gov.au/C2021C00464) |
| 91 | *National Transport Commission (Road Transport Legislation - Australian Road R…* | `F2006L00240` | 3 | 0 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006L00240) · [F2016C00716](https://www.legislation.gov.au/F2016C00716) |
| 92 | *National Transport Commission (Road Transport Legislation – Heavy Vehicles Re…* | `F2006L00289` | 3 | 0 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006L00289) · [F2016C00718](https://www.legislation.gov.au/F2016C00718) |
| 93 | *National Transport Commission (Road Transport Legislation – Vehicles and Traf…* | `F2006L00286` | 3 | 0 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006L00286) · [F2016C00548](https://www.legislation.gov.au/F2016C00548) |
| 94 | *Part 105 (Parachuting from Aircraft) Manual of Standards 2023* | `F2023L01107` | 3 | 0 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2023L01107) · [F2023L01107](https://www.legislation.gov.au/F2023L01107) |
| 95 | *Part 149 (Approved Self-administering Aviation Organisations) Manual of Stand…* | `F2018L01800` | 0 | 3 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L01800) · [F2023C01154](https://www.legislation.gov.au/F2023C01154) |
| 96 | *Radiocommunications Spectrum Marketing Plan (3.4/3.7 GHz Bands) 2023* | `F2023L00854` | 3 | 0 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2023L00854) · [F2023L00854](https://www.legislation.gov.au/F2023L00854) |
| 97 | *Radiocommunications Spectrum Marketing Plan (3.6 GHz Band) 2018* | `F2018L01064` | 3 | 0 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L01064) · [F2018L01064](https://www.legislation.gov.au/F2018L01064) |
| 98 | *Remuneration Tribunals Act 1973* | `C2004A00043` | 3 | 0 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00043) · [C2019C00081](https://www.legislation.gov.au/C2019C00081) |
| 99 | *Road Vehicle Standards (Model Reports—Compliance with Standards) Determinatio…* | `F2021L00838` | 3 | 0 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L00838) · [F2023C00871](https://www.legislation.gov.au/F2023C00871) |
| 100 | *Safety, Rehabilitation and Compensation (Defence-related Claims) (Full-time S…* | `F2018L01450` | 0 | 3 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L01450) · [F2018L01450](https://www.legislation.gov.au/F2018L01450) |
| 101 | *Superannuation (CSS) (Eligible Employees—Exclusion) Declaration 2003* | `F2006B01700` | 2 | 1 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006B01700) · [F2025C00334](https://www.legislation.gov.au/F2025C00334) |
| 102 | *Superannuation (Distribution of Surplus) Act 1974* | `C2004A00074` | 0 | 2 | 1 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00074) · [C2004A00074](https://www.legislation.gov.au/C2004A00074) |
| 103 | *Supported Accommodation Assistance Act 1994* | `C2004A04835` | 0 | 0 | 3 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04835) · [C2014C00101](https://www.legislation.gov.au/C2014C00101) |
| 104 | *Taxation (Interest on Overpayments and Early Payments) Act 1983* | `C2004A02729` | 0 | 0 | 0 | 3 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A02729) · [C2024C00692](https://www.legislation.gov.au/C2024C00692) |
| 105 | *A New Tax System (Goods and Services Tax) (GST-free Supply—National Disabilit…* | `F2021L00846` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L00846) · [F2025C00318](https://www.legislation.gov.au/F2025C00318) |
| 106 | *A New Tax System (Wine Equalisation Tax) Act 1999* | `C2004A00452` | 0 | 0 | 1 | 1 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00452) · [C2026C00149](https://www.legislation.gov.au/C2026C00149) |
| 107 | *Administrative Decisions (Judicial Review) Act 1977* | `C2004A01697` | 1 | 1 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A01697) · [C2026C00448](https://www.legislation.gov.au/C2026C00448) |
| 108 | *Advance Australia Logo Protection Act 1984* | `C2004A02884` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A02884) · [C2015C00626](https://www.legislation.gov.au/C2015C00626) |
| 109 | *AeroSpace Technologies of Australia Limited Sale Act 1994* | `C2004A04817` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04817) · [C2026C00418](https://www.legislation.gov.au/C2026C00418) |
| 110 | *Agricultural and Veterinary Chemicals Code Act 1994* | `C2004A04723` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04723) · [C2024C00508](https://www.legislation.gov.au/C2024C00508) |
| 111 | *Air Accidents (Commonwealth Government Liability) Act 1963* | `C1963A00074` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1963A00074) · [C2021C00232](https://www.legislation.gov.au/C2021C00232) |
| 112 | *Anti-Money Laundering and Counter-Terrorism Financing (Proliferation Financin…* | `F2026L00412` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00412) · [F2026L00412](https://www.legislation.gov.au/F2026L00412) |
| 113 | *AusCheck Regulations 2017* | `F2017L00971` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L00971) · [F2026C00069](https://www.legislation.gov.au/F2026C00069) |
| 114 | *Australian Education (Financial Assistance for Non-participating States and T…* | `F2017L01447` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L01447) · [F2017L01447](https://www.legislation.gov.au/F2017L01447) |
| 115 | *Australian Education Act 2013* | `C2013A00067` | 1 | 0 | 1 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2013A00067) · [C2024C00865](https://www.legislation.gov.au/C2024C00865) |
| 116 | *Australian Hearing Services Act 1991* | `C2004A04244` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04244) · [C2024C00568](https://www.legislation.gov.au/C2024C00568) |
| 117 | *Australian National University (Parking and Traffic) Statute 2019* | `F2019L01596` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2019L01596) · [F2019L01596](https://www.legislation.gov.au/F2019L01596) |
| 118 | *Australian Participants in British Nuclear Tests and British Commonwealth Occ…* | `C2006A00135` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2006A00135) · [C2026C00268](https://www.legislation.gov.au/C2026C00268) |
| 119 | *Australian Sports Commission Act 1989* | `C2004A03760` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A03760) · [C2020C00256](https://www.legislation.gov.au/C2020C00256) |
| 120 | *Banking Act 1959* | `C1959A00006` | 0 | 0 | 0 | 2 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1959A00006) · [C2026C00104](https://www.legislation.gov.au/C2026C00104) |
| 121 | *Banking Executive Accountability Regime (Size of an Authorised Deposit-taking…* | `F2021L00425` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L00425) · [F2021L00425](https://www.legislation.gov.au/F2021L00425) |
| 122 | *Business Names Registration Regulations 2011* | `F2011L02406` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2011L02406) · [F2026C00753](https://www.legislation.gov.au/F2026C00753) |
| 123 | *CFM Sale Act 1996* | `C2004A05102` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A05102) · [C2026C00440](https://www.legislation.gov.au/C2026C00440) |
| 124 | *Carbon Credits (Carbon Farming Initiative—Savanna Fire Management—Sequestrati…* | `F2026L00431` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00431) · [F2026L00431](https://www.legislation.gov.au/F2026L00431) |
| 125 | *Classification (Publications, Films and Computer Games) Act 1995* | `C2004A04863` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04863) · [C2025C00114](https://www.legislation.gov.au/C2025C00114) |
| 126 | *Commonwealth Electoral Act 1918* | `C1918A00027` | 1 | 1 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1918A00027) · [C2026C00260](https://www.legislation.gov.au/C2026C00260) |
| 127 | *Commonwealth Electoral Legislation (Provision of Information) Act 2000* | `C2004A00720` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00720) · [C2004A00720](https://www.legislation.gov.au/C2004A00720) |
| 128 | *Commonwealth Inscribed Stock Act 1911* | `C1911A00020` | 1 | 0 | 0 | 1 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1911A00020) · [C2023C00415](https://www.legislation.gov.au/C2023C00415) |
| 129 | *Competition and Consumer (Industry Codes—Franchising) Regulations 2024* | `F2024L01605` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2024L01605) · [F2025C01029](https://www.legislation.gov.au/F2025C01029) |
| 130 | *Continence Aids Payment Scheme 2020* | `F2020L00758` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L00758) · [F2026C00674](https://www.legislation.gov.au/F2026C00674) |
| 131 | *Coral Sea Marine Park Management Plan 2018* | `F2018L00327` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L00327) · [F2018L00327](https://www.legislation.gov.au/F2018L00327) |
| 132 | *Crimes (Aviation) Act 1991* | `C2004A04214` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04214) · [C2018C00156](https://www.legislation.gov.au/C2018C00156) |
| 133 | *Crimes Act 1914* | `C1914A00012` | 0 | 0 | 1 | 1 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1914A00012) · [C2026C00528](https://www.legislation.gov.au/C2026C00528) |
| 134 | *Defence (Security Authorised Member of the Defence Force—Training and Qualifi…* | `F2026L00269` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00269) · [F2026L00269](https://www.legislation.gov.au/F2026L00269) |
| 135 | *Defence Force Retirement and Death Benefits Regulations 2017* | `F2017L01095` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L01095) · [F2017L01095](https://www.legislation.gov.au/F2017L01095) |
| 136 | *Defence Forces Retirement Benefits (Pension Increases) Act 1967* | `C1967A00091` | 0 | 0 | 2 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1967A00091) · [C2014C00579](https://www.legislation.gov.au/C2014C00579) |
| 137 | *Defence Regulations 2026* | `F2026L01185` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L01185) · [F2026L01185](https://www.legislation.gov.au/F2026L01185) |
| 138 | *Education Services for Overseas Students (Registration Charges) Act 1997* | `C2004A05119` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A05119) · [C2022C00008](https://www.legislation.gov.au/C2022C00008) |
| 139 | *Environment Protection and Biodiversity Conservation (Australian National Bot…* | `F2022L00636` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2022L00636) · [F2022L00636](https://www.legislation.gov.au/F2022L00636) |
| 140 | *Environment Protection and Biodiversity Conservation (Norfolk Island Region T…* | `F2025L00287` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L00287) · [F2025L00287](https://www.legislation.gov.au/F2025L00287) |
| 141 | *Environment Protection and Biodiversity Conservation (Old Parliament House an…* | `F2021L01869` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L01869) · [F2021L01869](https://www.legislation.gov.au/F2021L01869) |
| 142 | *Environment Protection and Biodiversity Conservation (Restoration Charge Impo…* | `C2025A00067` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2025A00067) · [C2025A00067](https://www.legislation.gov.au/C2025A00067) |
| 143 | *Environment Protection and Biodiversity Conservation Regulations 2025* | `F2025L01584` | 1 | 1 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L01584) · [F2026C00868](https://www.legislation.gov.au/F2026C00868) |
| 144 | *Export Control (Plants and Plant Products) Rules 2021* | `F2021L00315` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L00315) · [F2023C00759](https://www.legislation.gov.au/F2023C00759) |
| 145 | *Family Law Act 1975* | `C2004A00275` | 1 | 0 | 0 | 1 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00275) · [C2025C00341](https://www.legislation.gov.au/C2025C00341) |
| 146 | *Hazardous Waste (Regulation of Exports and Imports) Act 1989* | `C2004A03937` | 0 | 0 | 0 | 2 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A03937) · [C2026C00508](https://www.legislation.gov.au/C2026C00508) |
| 147 | *Health Insurance Act 1973* | `C2004A00101` | 1 | 0 | 0 | 1 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00101) · [C2026C00491](https://www.legislation.gov.au/C2026C00491) |
| 148 | *Health Insurance Commission (Reform and Separation of Functions) Act 1997* | `C2004A05252` | 1 | 1 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A05252) · [C2023C00374](https://www.legislation.gov.au/C2023C00374) |
| 149 | *Higher Doctorates Rule 2015* | `F2015L01799` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2015L01799) · [F2015L01799](https://www.legislation.gov.au/F2015L01799) |
| 150 | *International Arbitration Act 1974* | `C2004A00192` | 1 | 0 | 1 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00192) · [C2022C00086](https://www.legislation.gov.au/C2022C00086) |
| 151 | *Interpretation Ordinance 1958 (CI)* | `F2006B00791` | 0 | 1 | 1 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006B00791) · [F2025C01208](https://www.legislation.gov.au/F2025C01208) |
| 152 | *Law Enforcement (AFP Professional Standards and Related Measures) Act 2006* | `C2006A00084` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2006A00084) · [C2006A00084](https://www.legislation.gov.au/C2006A00084) |
| 153 | *Long Service Leave (Commonwealth Employees) Act 1976* | `C2004A01621` | 1 | 0 | 1 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A01621) · [C2023C00339](https://www.legislation.gov.au/C2023C00339) |
| 154 | *Manual of Standards Part 173—Standards Applicable to Instrument Flight Proced…* | `F2007B01090` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2007B01090) · [F2022C00813](https://www.legislation.gov.au/F2022C00813) |
| 155 | *Marine Safety (Domestic Commercial Vessel) National Law Regulation 2013* | `F2013L00900` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2013L00900) · [F2024C00974](https://www.legislation.gov.au/F2024C00974) |
| 156 | *Migration (Prohibited Things) Determination 2025* | `F2025L01422` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L01422) · [F2025L01422](https://www.legislation.gov.au/F2025L01422) |
| 157 | *Migration (Specification of Required Medical Assessment) Instrument 2025* | `F2025L01437` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L01437) · [F2025L01437](https://www.legislation.gov.au/F2025L01437) |
| 158 | *Migration (Temporary Visa Subclasses for PIC 4005 and 4007) Instrument 2026* | `F2026L00112` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00112) · [F2026L00112](https://www.legislation.gov.au/F2026L00112) |
| 159 | *Migration Act 1958* | `C1958A00062` | 0 | 0 | 1 | 1 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1958A00062) · [C2026C00522](https://www.legislation.gov.au/C2026C00522) |
| 160 | *National Health Act 1953* | `C1953A00095` | 0 | 0 | 0 | 2 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1953A00095) · [C2026C00410](https://www.legislation.gov.au/C2026C00410) |
| 161 | *National Transport Commission (Road Transport Legislation – Driving Hours Reg…* | `F2006L00250` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006L00250) · [F2016C00721](https://www.legislation.gov.au/F2016C00721) |
| 162 | *Natural Resources Management (Financial Assistance) Act 1992* | `C2004A04533` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04533) · [C2018C00235](https://www.legislation.gov.au/C2018C00235) |
| 163 | *Old Parliament House and Curtilage Heritage Management Plan 2021–2026* | `F2021L01868` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L01868) · [F2021L01868](https://www.legislation.gov.au/F2021L01868) |
| 164 | *Olympic Insignia Protection Act 1987* | `C2004A03436` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A03436) · [C2023C00446](https://www.legislation.gov.au/C2023C00446) |
| 165 | *Personal Property Securities Act 2009* | `C2009A00130` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2009A00130) · [C2024C00719](https://www.legislation.gov.au/C2024C00719) |
| 166 | *Personal Property Securities Regulations 2010* | `F2010L03071` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2010L03071) · [F2022C00632](https://www.legislation.gov.au/F2022C00632) |
| 167 | *Privacy Act 1988* | `C2004A03712` | 0 | 0 | 2 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A03712) · [C2026C00227](https://www.legislation.gov.au/C2026C00227) |
| 168 | *Private Health Insurance (Benefit Requirements) Rules 2011* | `F2011L02160` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2011L02160) · [F2026C01184](https://www.legislation.gov.au/F2026C01184) |
| 169 | *Public Governance, Performance and Accountability Rule 2014* | `F2014L00911` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2014L00911) · [F2026C00700](https://www.legislation.gov.au/F2026C00700) |
| 170 | *Radiocommunications Licence Conditions (PTS Licence) Determination 2024* | `F2024L00316` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2024L00316) · [F2024L00316](https://www.legislation.gov.au/F2024L00316) |
| 171 | *Remuneration Tribunal (Judicial and Related Offices—Remuneration and Allowanc…* | `F2025L00718` | 0 | 1 | 1 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L00718) · [F2025C00849](https://www.legislation.gov.au/F2025C00849) |
| 172 | *Reserve Bank of Australia Head Office, 65 Martin Place, Sydney Heritage Manag…* | `F2020L01031` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L01031) · [F2021C01223](https://www.legislation.gov.au/F2021C01223) |
| 173 | *Safety, Rehabilitation and Compensation (Defence-related Claims) (Specificati…* | `F2019L00494` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2019L00494) · [F2019L00494](https://www.legislation.gov.au/F2019L00494) |
| 174 | *Same-Sex Relationships (Equal Treatment in Commonwealth Laws—Superannuation)…* | `C2008A00134` | 1 | 0 | 1 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2008A00134) · [C2015C00455](https://www.legislation.gov.au/C2015C00455) |
| 175 | *Superannuation (CSS) Salary Regulations 1978* | `F1996B02192` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F1996B02192) · [F2023C01043](https://www.legislation.gov.au/F2023C01043) |
| 176 | *Superannuation (Pension Increases) Act 1971* | `C1971A00073` | 0 | 1 | 1 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1971A00073) · [C2014C00569](https://www.legislation.gov.au/C2014C00569) |
| 177 | *Superannuation Guarantee (Administration) – Choice of Fund – Written Guidelin…* | `F2021L01453` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L01453) · [F2021L01453](https://www.legislation.gov.au/F2021L01453) |
| 178 | *Telecommunications (Interception and Access) Act 1979* | `C2004A02124` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A02124) · [C2026C00372](https://www.legislation.gov.au/C2026C00372) |
| 179 | *Telecommunications (Mobile Number Pre-Porting Additional Identity Verificatio…* | `F2020L00179` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L00179) · [F2020L00179](https://www.legislation.gov.au/F2020L00179) |
| 180 | *Telecommunications Act 1997* | `C2004A05145` | 1 | 0 | 1 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A05145) · [C2026C00487](https://www.legislation.gov.au/C2026C00487) |
| 181 | *Telecommunications Service Provider (Customer Identity Authentication) Determ…* | `F2022L00548` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2022L00548) · [F2022L00548](https://www.legislation.gov.au/F2022L00548) |
| 182 | *Telstra Corporation Act 1991* | `C2004A04154` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04154) · [C2024C00549](https://www.legislation.gov.au/C2024C00549) |
| 183 | *Textile, Clothing and Footwear Investment and Innovation Programs Act 1999* | `C2004A00571` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00571) · [C2019C00064](https://www.legislation.gov.au/C2019C00064) |
| 184 | *Torres Strait Fisheries Act 1984* | `C2004A02887` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A02887) · [C2024C00644](https://www.legislation.gov.au/C2024C00644) |
| 185 | *Uluru-Kata Tjuta National Park Management Plan 2021* | `F2021L01354` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L01354) · [F2021L01354](https://www.legislation.gov.au/F2021L01354) |
| 186 | *VET Student Loans Rules 2016* | `F2016L02030` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2016L02030) · [F2023C00945](https://www.legislation.gov.au/F2023C00945) |
| 187 | *Veterans' Entitlements (Provisional Access to Medical Treatment) Determinatio…* | `F2017L00764` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L00764) · [F2026C00572](https://www.legislation.gov.au/F2026C00572) |
| 188 | *Wine Australia Regulations 2018* | `F2018L00286` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L00286) · [F2025C00049](https://www.legislation.gov.au/F2025C00049) |
| 189 | *A New Tax System (Family Assistance) (Administration) Act 1999* | `C2004A00491` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00491) · [C2026C00541](https://www.legislation.gov.au/C2026C00541) |
| 190 | *A New Tax System (Goods and Services Tax) (Correcting GST Errors) Determinati…* | `F2023L01284` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2023L01284) · [F2023L01284](https://www.legislation.gov.au/F2023L01284) |
| 191 | *A New Tax System (Luxury Car Tax) Regulations 2019* | `F2019L01158` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2019L01158) · [F2019L01158](https://www.legislation.gov.au/F2019L01158) |
| 192 | *A New Tax System (Managing the GST Rate and Base) Act 1999* | `C2004A00502` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00502) · [C2009C00250](https://www.legislation.gov.au/C2009C00250) |
| 193 | *AIDC Sale Act 1997* | `C2004A05165` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A05165) · [C2004A05165](https://www.legislation.gov.au/C2004A05165) |
| 194 | *Aboriginal Land and Waters (Jervis Bay Territory) Act 1986* | `C2004A03405` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A03405) · [C2023C00222](https://www.legislation.gov.au/C2023C00222) |
| 195 | *Academic Integrity Rule 2021* | `F2021L00997` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L00997) · [F2021L00997](https://www.legislation.gov.au/F2021L00997) |
| 196 | *Academic Progress Rule 2019* | `F2019L01601` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2019L01601) · [F2019L01601](https://www.legislation.gov.au/F2019L01601) |
| 197 | *Academic and Ceremonial Dress Rule 2018* | `F2018L00657` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L00657) · [F2018L00657](https://www.legislation.gov.au/F2018L00657) |
| 198 | *Age Discrimination Act 2004* | `C2004A01302` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A01302) · [C2026C00266](https://www.legislation.gov.au/C2026C00266) |
| 199 | *Aged Care Act 2024* | `C2024A00104` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2024A00104) · [C2026C00490](https://www.legislation.gov.au/C2026C00490) |
| 200 | *Aged Care Rules 2025* | `F2025L01173` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L01173) · [F2026C01276](https://www.legislation.gov.au/F2026C01276) |
| 201 | *Aircraft Noise Levy Collection Act 1995* | `C2004A04948` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04948) · [C2024C00428](https://www.legislation.gov.au/C2024C00428) |
| 202 | *Antarctic Treaty (Environment Protection) Proclamation 2007* | `F2007L02622` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2007L02622) · [F2016C01080](https://www.legislation.gov.au/F2016C01080) |
| 203 | *Appeals Rule 2023* | `F2023L00984` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2023L00984) · [F2023L00984](https://www.legislation.gov.au/F2023L00984) |
| 204 | *Australian Airspace Policy Statement (AAPS) 2026* | `F2026L00238` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00238) · [F2026L00238](https://www.legislation.gov.au/F2026L00238) |
| 205 | *Australian Crime Commission (Criminal Intelligence Assessment) Instrument 2023* | `F2023L01030` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2023L01030) · [F2023L01030](https://www.legislation.gov.au/F2023L01030) |
| 206 | *Australian Federal Police Act 1979* | `C2004A02068` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A02068) · [C2025C00647](https://www.legislation.gov.au/C2025C00647) |
| 207 | *Australian Federal Police Regulations 2018* | `F2018L01121` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L01121) · [F2018L01121](https://www.legislation.gov.au/F2018L01121) |
| 208 | *Australian Information Commissioner Act 2010* | `C2010A00052` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2010A00052) · [C2024C00822](https://www.legislation.gov.au/C2024C00822) |
| 209 | *Australian National Audit Office Auditing Standards 2026* | `F2026L00614` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00614) · [F2026L00614](https://www.legislation.gov.au/F2026L00614) |
| 210 | *Australian National Maritime Museum Act 1990* | `C2004A04021` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04021) · [C2021C00215](https://www.legislation.gov.au/C2021C00215) |
| 211 | *Australian Participants in British Nuclear Tests and British Commonwealth Occ…* | `F2017L00761` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L00761) · [F2017L00761](https://www.legislation.gov.au/F2017L00761) |
| 212 | *Australian Prudential Regulation Authority Supervisory Levies Determination 2…* | `F2026L00786` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00786) · [F2026L00786](https://www.legislation.gov.au/F2026L00786) |
| 213 | *Australian Securities and Investments Commission Regulations 2001* | `F2001B00273` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2001B00273) · [F2026C00952](https://www.legislation.gov.au/F2026C00952) |
| 214 | *Australian Trade and Investment Commission Act 1985* | `C2004A03225` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A03225) · [C2026C00130](https://www.legislation.gov.au/C2026C00130) |
| 215 | *Australian War Memorial Act 1980* | `C2004A02305` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A02305) · [C2016C01079](https://www.legislation.gov.au/C2016C01079) |
| 216 | *Australian War Memorial Regulations 1983* | `F1996B00301` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F1996B00301) · [F2007C00599](https://www.legislation.gov.au/F2007C00599) |
| 217 | *Autonomous Sanctions Regulations 2011* | `F2011L02673` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2011L02673) · [F2025C01175](https://www.legislation.gov.au/F2025C01175) |
| 218 | *Bankruptcy Act 1966* | `C1966A00033` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1966A00033) · [C2026C00215](https://www.legislation.gov.au/C2026C00215) |
| 219 | *Basin Plan 2012* | `F2012L02240` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2012L02240) · [F2026C00862](https://www.legislation.gov.au/F2026C00862) |
| 220 | *Biosecurity (First Point of Entry—Gold Coast Broadwater) Determination 2017* | `F2017L01167` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L01167) · [F2018C00450](https://www.legislation.gov.au/F2018C00450) |
| 221 | *Builders Labourers' Federation (Cancellation of Registration) Act 1986* | `C2004A03247` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A03247) · [C2004A03247](https://www.legislation.gov.au/C2004A03247) |
| 222 | *Business Services Wage Assessment Tool Payment Scheme Act 2015* | `C2015A00111` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2015A00111) · [C2020C00377](https://www.legislation.gov.au/C2020C00377) |
| 223 | *Carbon Credits (Carbon Farming Initiative—Savanna Fire Management—Emissions A…* | `F2026L00430` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00430) · [F2026L00430](https://www.legislation.gov.au/F2026L00430) |
| 224 | *Carriage of Goods by Sea Regulations 1998* | `F1998B00160` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F1998B00160) · [F2015C00644](https://www.legislation.gov.au/F2015C00644) |
| 225 | *Charter of the United Nations (Dealing with Assets) Regulations 2008* | `F2008L00917` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2008L00917) · [F2026C00283](https://www.legislation.gov.au/F2026C00283) |
| 226 | *Charter of the United Nations (Sanctions – Democratic People’s Republic of Ko…* | `F2017L00635` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L00635) · [F2017L00635](https://www.legislation.gov.au/F2017L00635) |
| 227 | *Child Care Subsidy Minister’s Rules 2017* | `F2017L01464` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L01464) · [F2026C00800](https://www.legislation.gov.au/F2026C00800) |
| 228 | *Child Support (Assessment) Regulations 2018* | `F2018L00307` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L00307) · [F2024C01070](https://www.legislation.gov.au/F2024C01070) |
| 229 | *Child Support (Registration and Collection) Act 1988* | `C2004A03596` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A03596) · [C2026C00287](https://www.legislation.gov.au/C2026C00287) |
| 230 | *Coal Mining Industry (Long Service Leave) Administration Act 1992* | `C2004A04351` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04351) · [C2026C00370](https://www.legislation.gov.au/C2026C00370) |
| 231 | *Coal Research Assistance Act 1977* | `C2004A01773` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A01773) · [C2014C00225](https://www.legislation.gov.au/C2014C00225) |
| 232 | *Coastal Trading (Revitalising Australian Shipping) Act 2012* | `C2012A00055` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2012A00055) · [C2024C00440](https://www.legislation.gov.au/C2024C00440) |
| 233 | *Commonwealth Electoral (Secure Telephone Voting Method for Coronavirus Affect…* | `F2022L00702` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2022L00702) · [F2022L00702](https://www.legislation.gov.au/F2022L00702) |
| 234 | *Competition and Consumer (Class Exemption—Collective Bargaining) Determinatio…* | `F2020L01334` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L01334) · [F2020L01334](https://www.legislation.gov.au/F2020L01334) |
| 235 | *Competition and Consumer (Industry Codes—Oil) Regulations 2017* | `F2017L00223` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L00223) · [F2025C00176](https://www.legislation.gov.au/F2025C00176) |
| 236 | *Competition and Consumer (Notification of Acquisitions) Determination 2025* | `F2025L00753` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L00753) · [F2026C00002](https://www.legislation.gov.au/F2026C00002) |
| 237 | *Competition and Consumer (Notification of Acquisitions—Forms) Determination 2…* | `F2025L01604` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L01604) · [F2025L01604](https://www.legislation.gov.au/F2025L01604) |
| 238 | *Competition and Consumer (Price Inquiry—Supermarkets) Direction 2024* | `F2024L00132` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2024L00132) · [F2024L00132](https://www.legislation.gov.au/F2024L00132) |
| 239 | *Competition and Consumer (Scams Prevention Framework) Rules 2026* | `F2026L01140` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L01140) · [F2026L01140](https://www.legislation.gov.au/F2026L01140) |
| 240 | *Consumer Goods (Babies’ Dummies and Dummy Chains) Safety Standard 2017* | `F2017L00516` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L00516) · [F2017L00516](https://www.legislation.gov.au/F2017L00516) |
| 241 | *Coronavirus Economic Response Package (Payments and Benefits) Higher Rate Det…* | `F2020L01172` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L01172) · [F2020L01172](https://www.legislation.gov.au/F2020L01172) |
| 242 | *Corporations (Provisional Relevant Providers—Expressions) Determination 2018* | `F2018L01775` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L01775) · [F2018L01775](https://www.legislation.gov.au/F2018L01775) |
| 243 | *Corporations (Relevant Providers Continuing Professional Development Standard…* | `F2018L01817` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L01817) · [F2020C00711](https://www.legislation.gov.au/F2020C00711) |
| 244 | *Corporations (Work and Training Professional Year Standard) Determination 2018* | `F2018L01804` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L01804) · [F2018L01804](https://www.legislation.gov.au/F2018L01804) |
| 245 | *Crimes at Sea Act 2000* | `C2004A00605` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00605) · [C2019C00248](https://www.legislation.gov.au/C2019C00248) |
| 246 | *Criminal Code Act 1995* | `C2004A04868` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04868) · [C2026C00538](https://www.legislation.gov.au/C2026C00538) |
| 247 | *Crown Debts (Priority) Act 1981* | `C2004A02470` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A02470) · [C2006C00538](https://www.legislation.gov.au/C2006C00538) |
| 248 | *Customs (International Obligations) Regulation 2015* | `F2015L00373` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2015L00373) · [F2026C00301](https://www.legislation.gov.au/F2026C00301) |
| 249 | *Customs Act 1901* | `C1901A00006` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1901A00006) · [C2026C00484](https://www.legislation.gov.au/C2026C00484) |
| 250 | *Customs Regulation 2015* | `F2015L00375` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2015L00375) · [F2026C01235](https://www.legislation.gov.au/F2026C01235) |
| 251 | *Defence (Visiting Forces) Regulations 1963* | `F1996B00990` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F1996B00990) · [F2026C00743](https://www.legislation.gov.au/F2026C00743) |
| 252 | *Defence Force Retirement and Death Benefits (Pension Increases) Act 1976* | `C2004A01465` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A01465) · [C2016C00054](https://www.legislation.gov.au/C2016C00054) |
| 253 | *Dental Benefits Rules 2026* | `F2026L00110` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00110) · [F2026L00110](https://www.legislation.gov.au/F2026L00110) |
| 254 | *Disability Services and Inclusion (Compliance Standards and Alternative Compl…* | `F2023L01723` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2023L01723) · [F2023L01723](https://www.legislation.gov.au/F2023L01723) |
| 255 | *Disaster Ready Fund Act 2019* | `C2019A00090` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2019A00090) · [C2024C00295](https://www.legislation.gov.au/C2024C00295) |
| 256 | *Discipline Rule 2021* | `F2021L00998` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L00998) · [F2021L00998](https://www.legislation.gov.au/F2021L00998) |
| 257 | *Electricity Supply Fees Determination (Jervis Bay Territory) 2026* | `F2026L00325` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00325) · [F2026L00325](https://www.legislation.gov.au/F2026L00325) |
| 258 | *Electronic Transactions Act 1999* | `C2004A00553` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00553) · [C2026C00011](https://www.legislation.gov.au/C2026C00011) |
| 259 | *Environment Protection (Alligator Rivers Region) Act 1978* | `C2004A01827` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A01827) · [C2016C01109](https://www.legislation.gov.au/C2016C01109) |
| 260 | *Environment Protection and Biodiversity Conservation (Heritage Theme for 2026…* | `F2026L00757` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00757) · [F2026L00757](https://www.legislation.gov.au/F2026L00757) |
| 261 | *Environment Protection and Biodiversity Conservation (Jabiru Town Plan) Appro…* | `F2019L01386` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2019L01386) · [F2019L01386](https://www.legislation.gov.au/F2019L01386) |
| 262 | *Environment Protection and Biodiversity Conservation Act 1999 - Proclamation…* | `F2007B00733` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2007B00733) · [F2025C00455](https://www.legislation.gov.au/F2025C00455) |
| 263 | *Excise Regulation 2015* | `F2015L00355` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2015L00355) · [F2025C01171](https://www.legislation.gov.au/F2025C01171) |
| 264 | *Explosives Act 1961* | `C1961A00065` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1961A00065) · [C2024C00816](https://www.legislation.gov.au/C2024C00816) |
| 265 | *Export Control (Wood and Woodchips) Rules 2021* | `F2021L00318` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L00318) · [F2026C00514](https://www.legislation.gov.au/F2026C00514) |
| 266 | *Family Law (Child Abduction Convention) Regulations 1986* | `F1996B00941` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F1996B00941) · [F2024C00436](https://www.legislation.gov.au/F2024C00436) |
| 267 | *Family Law (Superannuation) (Provision of Information - SA Local Government S…* | `F2003B00312` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2003B00312) · [F2022C00615](https://www.legislation.gov.au/F2022C00615) |
| 268 | *Federal Court (Corporations) Rules 2000* | `F2002B00094` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2002B00094) · [F2024C00490](https://www.legislation.gov.au/F2024C00490) |
| 269 | *Federation Reform Fund Act 2008* | `C2008A00156` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2008A00156) · [C2024C00272](https://www.legislation.gov.au/C2024C00272) |
| 270 | *Fees Rule 2017* | `F2017L01617` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L01617) · [F2017L01617](https://www.legislation.gov.au/F2017L01617) |
| 271 | *Financial Agreement Act 1994* | `C2004A04779` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04779) · [C2014C00538](https://www.legislation.gov.au/C2014C00538) |
| 272 | *Financial Corporations (Transfer of Assets and Liabilities) Act 1993* | `C2004A04652` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04652) · [C2016C00633](https://www.legislation.gov.au/C2016C00633) |
| 273 | *Financial Planners and Advisers Code of Ethics 2019* | `F2019L00117` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2019L00117) · [F2019L00117](https://www.legislation.gov.au/F2019L00117) |
| 274 | *Fisheries Management (Fish Receiver Permits) Declaration 2018* | `F2018L01309` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L01309) · [F2018L01309](https://www.legislation.gov.au/F2018L01309) |
| 275 | *Fisheries Management (Heard Island and McDonald Islands Fishery) Regulations…* | `F2002B00116` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2002B00116) · [F2025C00922](https://www.legislation.gov.au/F2025C00922) |
| 276 | *Fisheries Management (Northern Prawn Fishery Limited-take and Prohibited-take…* | `F2021L00253` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L00253) · [F2022C00883](https://www.legislation.gov.au/F2022C00883) |
| 277 | *Fisheries Management Act 1991* | `C2004A04237` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04237) · [C2024C00591](https://www.legislation.gov.au/C2024C00591) |
| 278 | *GST-free Supply (Long Day Care and In-home Care) Determination 2017* | `F2017L00285` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L00285) · [F2017L00285](https://www.legislation.gov.au/F2017L00285) |
| 279 | *General Interest Charge (Imposition) Act 1999* | `C2004A00400` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00400) · [C2006C00582](https://www.legislation.gov.au/C2006C00582) |
| 280 | *Governance Rule 2023* | `F2023L00868` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2023L00868) · [F2023L00868](https://www.legislation.gov.au/F2023L00868) |
| 281 | *Greenhouse and Energy Minimum Standards Act 2012* | `C2012A00132` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2012A00132) · [C2025C00666](https://www.legislation.gov.au/C2025C00666) |
| 282 | *Guide to Determining Impairment and Compensation 2026* | `F2026L00595` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00595) · [F2026L00595](https://www.legislation.gov.au/F2026L00595) |
| 283 | *Health Insurance (Accredited Pathology Laboratories—Approval) Principles 2017* | `F2017L01291` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L01291) · [F2026C00750](https://www.legislation.gov.au/F2026C00750) |
| 284 | *Health Insurance (Section 3C General Medical Services – Telehealth Attendance…* | `F2021L01805` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L01805) · [F2026C01217](https://www.legislation.gov.au/F2026C01217) |
| 285 | *Health and Other Services (Compensation) Act 1995* | `C2004A04980` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04980) · [C2025C00628](https://www.legislation.gov.au/C2025C00628) |
| 286 | *Heard Island and McDonald Islands Fishery (Trawl Fishing Capacity) Determinat…* | `F2025L01409` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L01409) · [F2025L01409](https://www.legislation.gov.au/F2025L01409) |
| 287 | *Higher Education Provider Guidelines 2023* | `F2023L00400` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2023L00400) · [F2025C00865](https://www.legislation.gov.au/F2025C00865) |
| 288 | *Higher Education Support (ACT Education Group Pty Ltd) VET Provider Approval…* | `F2017L00447` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L00447) · [F2017L00447](https://www.legislation.gov.au/F2017L00447) |
| 289 | *Higher Education Support (Administration) Guidelines 2022* | `F2022L00344` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2022L00344) · [F2026C00390](https://www.legislation.gov.au/F2026C00390) |
| 290 | *Higher Education Support (Churchill Education Pty Ltd as trustee for Decelle…* | `F2018L01704` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L01704) · [F2018L01704](https://www.legislation.gov.au/F2018L01704) |
| 291 | *Higher Education Support (Fit and Proper Person) Instrument 2019* | `F2019L01682` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2019L01682) · [F2019L01682](https://www.legislation.gov.au/F2019L01682) |
| 292 | *Higher Education Support (Unique International College Pty Ltd) VET Provider…* | `F2017L00460` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L00460) · [F2017L00460](https://www.legislation.gov.au/F2017L00460) |
| 293 | *Household Stimulus Package Act (No. 2) 2009* | `C2009A00004` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2009A00004) · [C2009A00004](https://www.legislation.gov.au/C2009A00004) |
| 294 | *Human Services (Centrelink) Act 1997* | `C2004A05130` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A05130) · [C2025C00596](https://www.legislation.gov.au/C2025C00596) |
| 295 | *Human Services (Medicare) Act 1973* | `C2004A00100` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00100) · [C2025C00609](https://www.legislation.gov.au/C2025C00609) |
| 296 | *Identity Verification Services Act 2023* | `C2023A00115` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2023A00115) · [C2024C00830](https://www.legislation.gov.au/C2024C00830) |
| 297 | *Indigenous Student Assistance Grants Guidelines 2017* | `F2017L00036` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L00036) · [F2018C00933](https://www.legislation.gov.au/F2018C00933) |
| 298 | *Intelligence Services Act 2001* | `C2004A00928` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00928) · [C2026C00377](https://www.legislation.gov.au/C2026C00377) |
| 299 | *Interactive Gambling (Cost Recovery Levy) Act 2026* | `C2026A00073` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2026A00073) · [C2026A00073](https://www.legislation.gov.au/C2026A00073) |
| 300 | *Interpretation Ordinance 1955 (CKI)* | `F2006B00765` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006B00765) · [F2025C01263](https://www.legislation.gov.au/F2025C01263) |
| 301 | *Law Officers Act 1964* | `C1964A00091` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1964A00091) · [C2024C00533](https://www.legislation.gov.au/C2024C00533) |
| 302 | *Leases Ordinance 1992 (Jervis Bay Territory)* | `F2006B00100` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006B00100) · [F2024C01014](https://www.legislation.gov.au/F2024C01014) |
| 303 | *Life Insurance Act 1995* | `C2004A04860` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04860) · [C2025C00135](https://www.legislation.gov.au/C2025C00135) |
| 304 | *Long Service Leave (Commonwealth Employees) Regulations 2026* | `F2026L01251` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L01251) · [F2026L01251](https://www.legislation.gov.au/F2026L01251) |
| 305 | *MRCA Private Patient Principles 2004 (6 August 2015)* | `F2015L01339` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2015L01339) · [F2015L01339](https://www.legislation.gov.au/F2015L01339) |
| 306 | *MRCA Treatment Principles (No. MRCC 53/2013)* | `F2013L02016` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2013L02016) · [F2026C01251](https://www.legislation.gov.au/F2026C01251) |
| 307 | *Macquarie Island Toothfish Fishery (Fishing Year) Determination 2021* | `F2021L01158` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L01158) · [F2021L01158](https://www.legislation.gov.au/F2021L01158) |
| 308 | *Macquarie Island Toothfish Fishery (Total Allowable Catch) Determination 2025* | `F2025L01410` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L01410) · [F2025L01410](https://www.legislation.gov.au/F2025L01410) |
| 309 | *Medical Indemnity (Prudential Supervision and Product Standards) (Notice of P…* | `F2020L00449` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L00449) · [F2020L00449](https://www.legislation.gov.au/F2020L00449) |
| 310 | *Migration (Annual Applicant Limits for Subclass 202 (Global Special Humanitar…* | `F2026L00975` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00975) · [F2026L00975](https://www.legislation.gov.au/F2026L00975) |
| 311 | *Migration (Health Criteria—Specified Countries) Instrument 2026* | `F2026L01315` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L01315) · [F2026L01315](https://www.legislation.gov.au/F2026L01315) |
| 312 | *Migration (Specified Courses and Exams for Registration as a Migration Agent)…* | `F2026L00245` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00245) · [F2026L00245](https://www.legislation.gov.au/F2026L00245) |
| 313 | *Migration (Student Visa Applications to Be Made from outside Australia) Instr…* | `F2026L01348` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L01348) · [F2026L01348](https://www.legislation.gov.au/F2026L01348) |
| 314 | *Military Rehabilitation and Compensation (Accelerated Access to Rehabilitatio…* | `F2017L00759` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L00759) · [F2018C00275](https://www.legislation.gov.au/F2018C00275) |
| 315 | *Military Rehabilitation and Compensation (Non-liability Rehabilitation Pilot)…* | `F2021L01880` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L01880) · [F2021L01880](https://www.legislation.gov.au/F2021L01880) |
| 316 | *Military Rehabilitation and Compensation Act 2004* | `C2004A01285` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A01285) · [C2026C00443](https://www.legislation.gov.au/C2026C00443) |
| 317 | *Military Rehabilitation and Compensation Regulations 2020* | `F2020L00297` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L00297) · [F2026C00642](https://www.legislation.gov.au/F2026C00642) |
| 318 | *Murray-Darling Basin Agreement (Schedule D – Adjusting Valley Accounts and St…* | `F2026L00905` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00905) · [F2026L00905](https://www.legislation.gov.au/F2026L00905) |
| 319 | *Museum of Australia Act 1980* | `C2004A02316` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A02316) · [C2021C00206](https://www.legislation.gov.au/C2021C00206) |
| 320 | *National Code of Practice for Providers of Education and Training to Overseas…* | `F2017L01182` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L01182) · [F2026C01096](https://www.legislation.gov.au/F2026C01096) |
| 321 | *National Consumer Credit Protection Act 2009* | `C2009A00134` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2009A00134) · [C2026C00340](https://www.legislation.gov.au/C2026C00340) |
| 322 | *National Disability Insurance Scheme (Participating Jurisdiction) Specificati…* | `F2018L00506` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L00506) · [F2020C01095](https://www.legislation.gov.au/F2020C01095) |
| 323 | *National Disability Insurance Scheme (Specialist Disability Accommodation) Ru…* | `F2020L00769` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L00769) · [F2025C00260](https://www.legislation.gov.au/F2025C00260) |
| 324 | *National Emergency Declaration Act 2020* | `C2020A00128` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2020A00128) · [C2026C00205](https://www.legislation.gov.au/C2026C00205) |
| 325 | *National Environment Protection Council Act 1994* | `C2004A04799` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04799) · [C2021C00298](https://www.legislation.gov.au/C2021C00298) |
| 326 | *National Gallery Regulations 2018* | `F2018L00212` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L00212) · [F2021C00424](https://www.legislation.gov.au/F2021C00424) |
| 327 | *National Health (Closing the Gap—PBS Co-payment Program) Special Arrangement…* | `F2026L00219` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00219) · [F2026L00219](https://www.legislation.gov.au/F2026L00219) |
| 328 | *National Health (Highly Specialised Drugs Program) Special Arrangement 2021* | `F2021L00374` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L00374) · [F2026C01187](https://www.legislation.gov.au/F2026C01187) |
| 329 | *National Health (Medication Program for Homeless People) Special Arrangement…* | `F2021L00844` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L00844) · [F2024C00626](https://www.legislation.gov.au/F2024C00626) |
| 330 | *National Health (Supply of Pharmaceutical Benefits—Under Co-payment Data and…* | `F2022L00436` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2022L00436) · [F2025C00665](https://www.legislation.gov.au/F2025C00665) |
| 331 | *National Health (Take Home Naloxone) Special Arrangement 2019* | `F2019L01542` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2019L01542) · [F2024C01094](https://www.legislation.gov.au/F2024C01094) |
| 332 | *National Measurement Act 1960* | `C1960A00064` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1960A00064) · [C2024C00648](https://www.legislation.gov.au/C2024C00648) |
| 333 | *National Redress Scheme for Institutional Child Sexual Abuse Act 2018* | `C2018A00045` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2018A00045) · [C2024C00613](https://www.legislation.gov.au/C2024C00613) |
| 334 | *National Transport Commission (Model Heavy Vehicle Charges Act) Regulations 2…* | `F2008L02216` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2008L02216) · [F2016C00523](https://www.legislation.gov.au/F2016C00523) |
| 335 | *National Transport Commission (Model Legislation - Heavy Vehicle Driver Fatig…* | `F2007L03869` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2007L03869) · [F2016C00713](https://www.legislation.gov.au/F2016C00713) |
| 336 | *National Transport Commission (Model Legislation - Rail Safety Bill) Regulati…* | `F2006L04074` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006L04074) · [F2016C00700](https://www.legislation.gov.au/F2016C00700) |
| 337 | *National Transport Commission (Road Transport Legislation – Higher Mass Limit…* | `F2006L00272` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006L00272) · [F2016C00561](https://www.legislation.gov.au/F2016C00561) |
| 338 | *National Transport Commission (Road Transport Legislation – Mass and Loading…* | `F2006L00258` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006L00258) · [F2016C00737](https://www.legislation.gov.au/F2016C00737) |
| 339 | *National Transport Commission (Road Transport Legislation – Oversize and Over…* | `F2006L00245` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006L00245) · [F2016C00742](https://www.legislation.gov.au/F2016C00742) |
| 340 | *National Transport Commission (Road Transport Legislation – Restricted Access…* | `F2006L00248` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006L00248) · [F2016C00581](https://www.legislation.gov.au/F2016C00581) |
| 341 | *National Transport Commission (Road Transport Legislation – Road Transport Ch…* | `F2006L00282` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006L00282) · [F2016C00619](https://www.legislation.gov.au/F2016C00619) |
| 342 | *North Marine Parks Network Management Plan 2018* | `F2018L00324` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L00324) · [F2018L00324](https://www.legislation.gov.au/F2018L00324) |
| 343 | *Northern Prawn Fishery (Fishing Capacity) Determination 2025* | `F2025L01559` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L01559) · [F2025L01559](https://www.legislation.gov.au/F2025L01559) |
| 344 | *Not-for-profit Sector Freedom to Advocate Act 2013* | `C2013A00056` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2013A00056) · [C2013A00056](https://www.legislation.gov.au/C2013A00056) |
| 345 | *Ombudsman Act 1976* | `C2004A01611` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A01611) · [C2026C00475](https://www.legislation.gov.au/C2026C00475) |
| 346 | *Parliamentary Business Resources Regulations 2017* | `F2017L01512` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L01512) · [F2026C00567](https://www.legislation.gov.au/F2026C00567) |
| 347 | *Parliamentary Joint Committee on Law Enforcement Act 2010* | `C2010A00128` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2010A00128) · [C2026C00211](https://www.legislation.gov.au/C2026C00211) |
| 348 | *Parliamentary Service Act 1999* | `C2004A00536` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00536) · [C2019C00092](https://www.legislation.gov.au/C2019C00092) |
| 349 | *Parliamentary Superannuation Act 2004* | `C2004A01315` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A01315) · [C2026C00245](https://www.legislation.gov.au/C2026C00245) |
| 350 | *Part 135 (Australian Air Transport Operations—Smaller Aeroplanes) Manual of S…* | `F2020L01622` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L01622) · [F2026C00600](https://www.legislation.gov.au/F2026C00600) |
| 351 | *Petermann Aboriginal Land Trust (Boundaries) Act 1985* | `C2004A03148` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A03148) · [C2004A03148](https://www.legislation.gov.au/C2004A03148) |
| 352 | *Petroleum Excise (Prices) Regulations 2018* | `F2018L00276` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L00276) · [F2022C00635](https://www.legislation.gov.au/F2022C00635) |
| 353 | *Private Health Insurance (Incentives) Rules 2012 (No. 2)* | `F2012L01498` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2012L01498) · [F2026C00338](https://www.legislation.gov.au/F2026C00338) |
| 354 | *Private Health Insurance Act 2007* | `C2007A00031` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2007A00031) · [C2026C00412](https://www.legislation.gov.au/C2026C00412) |
| 355 | *Proceeds of Crime Act 2002* | `C2004A01022` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A01022) · [C2026C00483](https://www.legislation.gov.au/C2026C00483) |
| 356 | *Product Grants and Benefits Administration Act 2000* | `C2004A00653` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00653) · [C2024C00452](https://www.legislation.gov.au/C2024C00452) |
| 357 | *Public Interest Disclosure Act 2013* | `C2013A00133` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2013A00133) · [C2026C00225](https://www.legislation.gov.au/C2026C00225) |
| 358 | *Public Service (Terms and Conditions of Employment) (Defence and Veterans’ Se…* | `F2025L01039` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L01039) · [F2025L01039](https://www.legislation.gov.au/F2025L01039) |
| 359 | *Public Service Act 1999* | `C2004A00538` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A00538) · [C2024C00795](https://www.legislation.gov.au/C2024C00795) |
| 360 | *Public Works Committee Act 1969* | `C1969A00092` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1969A00092) · [C2017C00098](https://www.legislation.gov.au/C2017C00098) |
| 361 | *Qantas Sale Act 1992* | `C2004A04487` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04487) · [C2026C00417](https://www.legislation.gov.au/C2026C00417) |
| 362 | *Radiocommunications (Duration of Community Television Transmitter Licences) D…* | `F2018L00710` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L00710) · [F2020C00777](https://www.legislation.gov.au/F2020C00777) |
| 363 | *Radiocommunications (Electromagnetic Compatibility) Standard 2017* | `F2018L00024` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L00024) · [F2018L00024](https://www.legislation.gov.au/F2018L00024) |
| 364 | *Radiocommunications (Low Interference Potential Devices) Class Licence 2025* | `F2025L01047` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L01047) · [F2025L01047](https://www.legislation.gov.au/F2025L01047) |
| 365 | *Radiocommunications Advisory Guidelines (Managing Interference from Spectrum…* | `F2023L00274` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2023L00274) · [F2023L00274](https://www.legislation.gov.au/F2023L00274) |
| 366 | *Radiocommunications Advisory Guidelines (Managing Interference from Spectrum…* | `F2021L01148` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L01148) · [F2021L01148](https://www.legislation.gov.au/F2021L01148) |
| 367 | *Radiocommunications Advisory Guidelines (Managing Interference to Spectrum Li…* | `F2023L00289` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2023L00289) · [F2023L00289](https://www.legislation.gov.au/F2023L00289) |
| 368 | *Radiocommunications Equipment (General) Rules 2021* | `F2021L00661` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L00661) · [F2026C00051](https://www.legislation.gov.au/F2026C00051) |
| 369 | *Radiocommunications Labelling (Electromagnetic Compatibility) Notice 2017* | `F2018L00028` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L00028) · [F2021C01287](https://www.legislation.gov.au/F2021C01287) |
| 370 | *Radiocommunications Licence Conditions (Area-Wide Licence) Determination 2020* | `F2020L00070` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2020L00070) · [F2026C00350](https://www.legislation.gov.au/F2026C00350) |
| 371 | *Radiocommunications Licence Conditions (Broadcasting Licence) Determination 2…* | `F2025L00390` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L00390) · [F2025L00390](https://www.legislation.gov.au/F2025L00390) |
| 372 | *Radiocommunications Spectrum Marketing Plan (1800 MHz unallocated lots band)…* | `F2017L01258` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L01258) · [F2017L01258](https://www.legislation.gov.au/F2017L01258) |
| 373 | *Radiocommunications Spectrum Marketing Plan (2.3 GHz unallocated lots band) 2…* | `F2017L01256` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L01256) · [F2017L01256](https://www.legislation.gov.au/F2017L01256) |
| 374 | *Radiocommunications Spectrum Marketing Plan (850/900 MHz Band) 2021* | `F2021L01150` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L01150) · [F2021L01150](https://www.legislation.gov.au/F2021L01150) |
| 375 | *Recycling and Waste Reduction (Product Stewardship—Televisions and Computers)…* | `F2021L00624` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L00624) · [F2026C00774](https://www.legislation.gov.au/F2026C00774) |
| 376 | *Register of Foreign Ownership of Water or Agricultural Land Rules 2017* | `F2017L00833` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L00833) · [F2017L00833](https://www.legislation.gov.au/F2017L00833) |
| 377 | *Renewable Energy (Electricity) Regulations 2001* | `F2001B00053` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2001B00053) · [F2026C01001](https://www.legislation.gov.au/F2026C01001) |
| 378 | *Repatriation Private Patient Principles* | `F2015L01344` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2015L01344) · [F2015L01344](https://www.legislation.gov.au/F2015L01344) |
| 379 | *Research Awards Rule 2021* | `F2021L00996` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L00996) · [F2021L00996](https://www.legislation.gov.au/F2021L00996) |
| 380 | *Retirement Savings Accounts Regulations 1997* | `F1997B02633` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F1997B02633) · [F2026C00369](https://www.legislation.gov.au/F2026C00369) |
| 381 | *Safety, Rehabilitation and Compensation (Defence-related Claims) (Specified D…* | `C2004L09749` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004L09749) · [F2022C00756](https://www.legislation.gov.au/F2022C00756) |
| 382 | *Safety, Rehabilitation and Compensation (Defence-related Claims) Act 1988* | `C1988A00156` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1988A00156) · [C2026C00265](https://www.legislation.gov.au/C2026C00265) |
| 383 | *Safety, Rehabilitation and Compensation (Defence-related Claims)—Guide to the…* | `F2023L00364` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2023L00364) · [F2023L00364](https://www.legislation.gov.au/F2023L00364) |
| 384 | *Schools Assistance Act 2008* | `C2008A00153` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2008A00153) · [C2016C00447](https://www.legislation.gov.au/C2016C00447) |
| 385 | *Science and Industry Research Act 1949* | `C1949A00013` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1949A00013) · [C2022C00256](https://www.legislation.gov.au/C2022C00256) |
| 386 | *Seacare Authority Code of Practice Approval 2018 - Health and Safety in Shipb…* | `F2018L01173` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2018L01173) · [F2018L01173](https://www.legislation.gov.au/F2018L01173) |
| 387 | *Seafarers Rehabilitation and Compensation Act 1992 – Guide to the Assessment…* | `F2023L00223` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2023L00223) · [F2023L00223](https://www.legislation.gov.au/F2023L00223) |
| 388 | *Seafarers Rehabilitation and Compensation Levy Collection Act 1992* | `C2004A04523` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04523) · [C2004C00776](https://www.legislation.gov.au/C2004C00776) |
| 389 | *Seat of Government (Administration) Act 1910* | `C1910A00025` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1910A00025) · [C2017C00093](https://www.legislation.gov.au/C2017C00093) |
| 390 | *Sex Discrimination Act 1984* | `C2004A02868` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A02868) · [C2025C00597](https://www.legislation.gov.au/C2025C00597) |
| 391 | *Small Superannuation Accounts Act 1995* | `C2004A04905` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04905) · [C2026C00311](https://www.legislation.gov.au/C2026C00311) |
| 392 | *Snowy Mountains Engineering Corporation Limited Sale Act 1993* | `C2004A04609` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04609) · [C2026C00445](https://www.legislation.gov.au/C2026C00445) |
| 393 | *Special Broadcasting Service Act 1991* | `C2004A04255` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A04255) · [C2023C00366](https://www.legislation.gov.au/C2023C00366) |
| 394 | *Student Assistance Regulations 2021* | `F2021L00201` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L00201) · [F2022C00508](https://www.legislation.gov.au/F2022C00508) |
| 395 | *Superannuation (CSS) (SG Minimum Contribution) Determination 2013* | `F2013L01144` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2013L01144) · [F2013L01144](https://www.legislation.gov.au/F2013L01144) |
| 396 | *Superannuation (CSS) Former Eligible Employees Regulations 1986* | `F1996B04159` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F1996B04159) · [F2011C00466](https://www.legislation.gov.au/F2011C00466) |
| 397 | *Superannuation (PSS) Membership Inclusion Declaration 2006* | `F2006L04171` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2006L04171) · [F2025C00367](https://www.legislation.gov.au/F2025C00367) |
| 398 | *Superannuation (Pension Increases) Act 1967* | `C1967A00090` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C1967A00090) · [C2011C00795](https://www.legislation.gov.au/C2011C00795) |
| 399 | *Superannuation Contributions Tax (Members of Constitutionally Protected Super…* | `C2004A05278` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A05278) · [C2005C00533](https://www.legislation.gov.au/C2005C00533) |
| 400 | *Superannuation Contributions Tax Imposition Act 1997* | `C2004A05170` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A05170) · [C2005C00530](https://www.legislation.gov.au/C2005C00530) |
| 401 | *Superannuation Guarantee (Administration) – Stapled Fund – Guidelines for the…* | `F2021L01451` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2021L01451) · [F2021L01451](https://www.legislation.gov.au/F2021L01451) |
| 402 | *Sydney Airport Slot Management Scheme 2025* | `F2025L01237` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L01237) · [F2025L01237](https://www.legislation.gov.au/F2025L01237) |
| 403 | *Telecommunications (Emergency Call Service) Determination 2019* | `F2019L01509` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2019L01509) · [F2025C01030](https://www.legislation.gov.au/F2025C01030) |
| 404 | *Telecommunications (Industry Standard for Mobile Number Pre-Porting Additiona…* | `F2019L01332` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2019L01332) · [F2019L01332](https://www.legislation.gov.au/F2019L01332) |
| 405 | *Telecommunications (Labelling Notice for Customer Equipment and Customer Cabl…* | `F2025L00401` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L00401) · [F2025L00401](https://www.legislation.gov.au/F2025L00401) |
| 406 | *Telecommunications Numbering Plan 2025* | `F2025L00409` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2025L00409) · [F2025L00409](https://www.legislation.gov.au/F2025L00409) |
| 407 | *Telecommunications Universal Service Obligation (Standard Telephone Service –…* | `F2023L00221` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2023L00221) · [F2026C00745](https://www.legislation.gov.au/F2026C00745) |
| 408 | *Tobacco Plain Packaging Regulations 2011* | `F2011L02644` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2011L02644) · [F2018C00935](https://www.legislation.gov.au/F2018C00935) |
| 409 | *Torres Strait Regional Authority Election Rules 2017* | `F2017L01279` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2017L01279) · [F2017L01279](https://www.legislation.gov.au/F2017L01279) |
| 410 | *Trade Practices (Consumer Product Safety Standards) Regulations 1979* | `F1997B01840` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F1997B01840) · [F2017C00397](https://www.legislation.gov.au/F2017C00397) |
| 411 | *Transfer of Prisoners Act 1983* | `C2004A02812` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A02812) · [C2024C00810](https://www.legislation.gov.au/C2024C00810) |
| 412 | *Treatment Benefits (Special Access) (Modifications of the Treatment Principle…* | `F2019L00893` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2019L00893) · [F2026C00086](https://www.legislation.gov.au/F2026C00086) |
| 413 | *Treatment Principles (No. R52/2013)* | `F2013L02029` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2013L02029) · [F2026C01264](https://www.legislation.gov.au/F2026C01264) |
| 414 | *Veterans' Entitlements (Clarke Review) Act 2004* | `C2004A01336` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2004A01336) · [C2026C00321](https://www.legislation.gov.au/C2026C00321) |
| 415 | *Veterans' Entitlements Regulations 1986* | `F1996B00223` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F1996B00223) · [F2026C00607](https://www.legislation.gov.au/F2026C00607) |
| 416 | *Veterans’ Entitlements (Guidelines for Determining Whether Income Stream is A…* | `F2022L00415` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2022L00415) · [F2026C01161](https://www.legislation.gov.au/F2026C01161) |
| 417 | *Veterans’ Entitlements (Veterans’ Children Education Scheme—Guidance and Coun…* | `F2026L00053` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00053) · [F2026L00053](https://www.legislation.gov.au/F2026L00053) |
| 418 | *Water Act 2007* | `C2007A00137` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=C2007A00137) · [C2026C00398](https://www.legislation.gov.au/C2026C00398) |
| 419 | *Western Tuna and Billfish Fishery (Overcatch and Undercatch) Determination 20…* | `F2026L00311` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#tier1?q=F2026L00311) · [F2026L00311](https://www.legislation.gov.au/F2026L00311) |

</details>

<details>
<summary><strong>Complete Per-Law Index — All 116 Laws with Kernel-Proved Scoped Definition Binding Hazards (737 Sites)</strong></summary>

| Rank | In-Force Law | Series | `means` | `includes` | `excludes` | Other | Total | Explore |
|---:|:---|:---|---:|---:|---:|---:|---:|:---|
| 1 | *Corporations Act 2001* | `C2004A00818` | 19 | 29 | 0 | 3 | **51** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A00818) · [C2026C00432](https://www.legislation.gov.au/C2026C00432) |
| 2 | *Income Tax Assessment Act 1936* | `C1936A00027` | 12 | 21 | 8 | 7 | **48** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1936A00027) · [C2026C00454](https://www.legislation.gov.au/C2026C00454) |
| 3 | *Civil Aviation Safety Regulations 1998* | `F1998B00220` | 23 | 10 | 0 | 13 | **46** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F1998B00220) · [F2026C01047](https://www.legislation.gov.au/F2026C01047) |
| 4 | *Customs Act 1901* | `C1901A00006` | 27 | 9 | 6 | 0 | **42** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1901A00006) · [C2026C00484](https://www.legislation.gov.au/C2026C00484) |
| 5 | *Competition and Consumer Act 2010* | `C2004A00109` | 12 | 21 | 0 | 4 | **37** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A00109) · [C2026C00486](https://www.legislation.gov.au/C2026C00486) |
| 6 | *Family Law Act 1975* | `C2004A00275` | 3 | 32 | 0 | 2 | **37** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A00275) · [C2025C00341](https://www.legislation.gov.au/C2025C00341) |
| 7 | *Copyright Act 1968* | `C1968A00063` | 24 | 8 | 2 | 1 | **35** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1968A00063) · [C2026C00138](https://www.legislation.gov.au/C2026C00138) |
| 8 | *Commonwealth Electoral Act 1918* | `C1918A00027` | 24 | 4 | 0 | 3 | **31** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1918A00027) · [C2026C00260](https://www.legislation.gov.au/C2026C00260) |
| 9 | *Crimes Act 1914* | `C1914A00012` | 17 | 4 | 7 | 0 | **28** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1914A00012) · [C2026C00528](https://www.legislation.gov.au/C2026C00528) |
| 10 | *Offshore Petroleum and Greenhouse Gas Storage Act 2006* | `C2006A00014` | 11 | 14 | 1 | 1 | **27** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2006A00014) · [C2026C00394](https://www.legislation.gov.au/C2026C00394) |
| 11 | *Health Insurance Act 1973* | `C2004A00101` | 13 | 3 | 3 | 4 | **23** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A00101) · [C2026C00491](https://www.legislation.gov.au/C2026C00491) |
| 12 | *Service and Execution of Process Act 1992* | `C2004A04463` | 8 | 5 | 4 | 0 | **17** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04463) · [C2018C00175](https://www.legislation.gov.au/C2018C00175) |
| 13 | *Veterans' Entitlements Act 1986* | `C2004A03268` | 5 | 6 | 2 | 2 | **15** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A03268) · [C2026C00526](https://www.legislation.gov.au/C2026C00526) |
| 14 | *Telecommunications Act 1997* | `C2004A05145` | 6 | 5 | 0 | 3 | **14** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A05145) · [C2026C00487](https://www.legislation.gov.au/C2026C00487) |
| 15 | *Environment Protection and Biodiversity Conservation Act 1999* | `C2004A00485` | 2 | 3 | 1 | 7 | **13** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A00485) · [C2026C00369](https://www.legislation.gov.au/C2026C00369) |
| 16 | *Superannuation Industry (Supervision) Act 1993* | `C2004A04633` | 10 | 1 | 0 | 0 | **11** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04633) · [C2026C00361](https://www.legislation.gov.au/C2026C00361) |
| 17 | *Australian Securities and Investments Commission Act 2001* | `C2004A00819` | 4 | 3 | 0 | 2 | **9** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A00819) · [C2026C00504](https://www.legislation.gov.au/C2026C00504) |
| 18 | *Bankruptcy Act 1966* | `C1966A00033` | 3 | 6 | 0 | 0 | **9** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1966A00033) · [C2026C00215](https://www.legislation.gov.au/C2026C00215) |
| 19 | *Family Law (Superannuation) (Methods and Factors for Valuing Particular Super…* | `F2025L00281` | 3 | 0 | 0 | 6 | **9** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F2025L00281) · [F2026C00100](https://www.legislation.gov.au/F2026C00100) |
| 20 | *Migration Act 1958* | `C1958A00062` | 5 | 4 | 0 | 0 | **9** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1958A00062) · [C2026C00522](https://www.legislation.gov.au/C2026C00522) |
| 21 | *Local Government (Financial Assistance) Act 1995* | `C2004A04936` | 0 | 0 | 8 | 0 | **8** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04936) · [C2016C00566](https://www.legislation.gov.au/C2016C00566) |
| 22 | *Seafarers Rehabilitation and Compensation Act 1992* | `C2004A04525` | 1 | 0 | 4 | 3 | **8** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04525) · [C2025C00116](https://www.legislation.gov.au/C2025C00116) |
| 23 | *Criminal Code Act 1995* | `C2004A04868` | 3 | 3 | 0 | 1 | **7** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04868) · [C2026C00538](https://www.legislation.gov.au/C2026C00538) |
| 24 | *Social Security Act 1991* | `C2004A04121` | 2 | 2 | 0 | 3 | **7** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04121) · [C2026C00519](https://www.legislation.gov.au/C2026C00519) |
| 25 | *Judiciary Act 1903* | `C1903A00006` | 1 | 3 | 1 | 1 | **6** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1903A00006) · [C2024C00864](https://www.legislation.gov.au/C2024C00864) |
| 26 | *National Health Act 1953* | `C1953A00095` | 1 | 5 | 0 | 0 | **6** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1953A00095) · [C2026C00410](https://www.legislation.gov.au/C2026C00410) |
| 27 | *Superannuation Act 1922* | `C1922A00033` | 6 | 0 | 0 | 0 | **6** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1922A00033) · [C2024C00825](https://www.legislation.gov.au/C2024C00825) |
| 28 | *Federal Circuit and Family Court of Australia (Family Law) Rules 2021* | `F2021L01197` | 2 | 1 | 2 | 0 | **5** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F2021L01197) · [F2025C00594](https://www.legislation.gov.au/F2025C00594) |
| 29 | *Higher Education Funding Act 1988* | `C2004A03750` | 5 | 0 | 0 | 0 | **5** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A03750) · [C2025C00125](https://www.legislation.gov.au/C2025C00125) |
| 30 | *National Measurement Regulations 1999* | `F1999B00110` | 1 | 1 | 3 | 0 | **5** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F1999B00110) · [F2024C01009](https://www.legislation.gov.au/F2024C01009) |
| 31 | *Safety, Rehabilitation and Compensation Act 1988* | `C2004A03668` | 0 | 1 | 4 | 0 | **5** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A03668) · [C2026C00285](https://www.legislation.gov.au/C2026C00285) |
| 32 | *Superannuation Industry (Supervision) Regulations 1994* | `F1996B00580` | 1 | 2 | 0 | 2 | **5** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F1996B00580) · [F2026C00541](https://www.legislation.gov.au/F2026C00541) |
| 33 | *Agricultural and Veterinary Chemicals Code Act 1994* | `C2004A04723` | 1 | 0 | 3 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04723) · [C2024C00508](https://www.legislation.gov.au/C2024C00508) |
| 34 | *Australian Security Intelligence Organisation Act 1979* | `C2004A02123` | 0 | 4 | 0 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A02123) · [C2026C00492](https://www.legislation.gov.au/C2026C00492) |
| 35 | *Corporations Regulations 2001* | `F2001B00274` | 1 | 2 | 0 | 1 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F2001B00274) · [F2026C00854](https://www.legislation.gov.au/F2026C00854) |
| 36 | *Education Services for Overseas Students Act 2000* | `C2004A00757` | 0 | 1 | 0 | 3 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A00757) · [C2026C00474](https://www.legislation.gov.au/C2026C00474) |
| 37 | *Fisheries Management Act 1991* | `C2004A04237` | 2 | 2 | 0 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04237) · [C2024C00591](https://www.legislation.gov.au/C2024C00591) |
| 38 | *Safety, Rehabilitation and Compensation (Defence-related Claims) Act 1988* | `C1988A00156` | 1 | 0 | 2 | 1 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1988A00156) · [C2026C00265](https://www.legislation.gov.au/C2026C00265) |
| 39 | *Torres Strait Fisheries Act 1984* | `C2004A02887` | 2 | 2 | 0 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A02887) · [C2024C00644](https://www.legislation.gov.au/C2024C00644) |
| 40 | *Water Act 2007* | `C2007A00137` | 3 | 1 | 0 | 0 | **4** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2007A00137) · [C2026C00398](https://www.legislation.gov.au/C2026C00398) |
| 41 | *Australian Postal Corporation Act 1989* | `C2004A03812` | 0 | 1 | 2 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A03812) · [C2025C00040](https://www.legislation.gov.au/C2025C00040) |
| 42 | *Aviation Transport Security Act 2004* | `C2004A01242` | 0 | 3 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A01242) · [C2026C00102](https://www.legislation.gov.au/C2026C00102) |
| 43 | *Aviation Transport Security Regulations 2005* | `F2005L00366` | 0 | 0 | 3 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F2005L00366) · [F2026C00282](https://www.legislation.gov.au/F2026C00282) |
| 44 | *Broadcasting Services Act 1992* | `C2004A04401` | 0 | 1 | 2 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04401) · [C2026C00414](https://www.legislation.gov.au/C2026C00414) |
| 45 | *Fair Work (Registered Organisations) Act 2009* | `C2004A03679` | 3 | 0 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A03679) · [C2026C00503](https://www.legislation.gov.au/C2026C00503) |
| 46 | *Offshore Electricity Infrastructure Act 2021* | `C2021A00120` | 0 | 3 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2021A00120) · [C2025C00179](https://www.legislation.gov.au/C2025C00179) |
| 47 | *Offshore Petroleum and Greenhouse Gas Storage (Resource Management and Admini…* | `F2025L01450` | 2 | 0 | 0 | 1 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F2025L01450) · [F2026C00401](https://www.legislation.gov.au/F2026C00401) |
| 48 | *Privacy Act 1988* | `C2004A03712` | 1 | 1 | 1 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A03712) · [C2026C00227](https://www.legislation.gov.au/C2026C00227) |
| 49 | *Proceeds of Crime Act 1987* | `C2004A03496` | 3 | 0 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A03496) · [C2018C00169](https://www.legislation.gov.au/C2018C00169) |
| 50 | *Protection of the Sea (Powers of Intervention) Act 1981* | `C2004A02411` | 0 | 3 | 0 | 0 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A02411) · [C2019C00190](https://www.legislation.gov.au/C2019C00190) |
| 51 | *Telstra Corporation Act 1991* | `C2004A04154` | 0 | 2 | 0 | 1 | **3** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04154) · [C2024C00549](https://www.legislation.gov.au/C2024C00549) |
| 52 | *Antarctic Treaty (Environment Protection) Act 1980* | `C2004A02304` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A02304) · [C2024C00551](https://www.legislation.gov.au/C2024C00551) |
| 53 | *Australian Capital Territory (Self-Government) Act 1988* | `C2004A03699` | 1 | 1 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A03699) · [C2024C00836](https://www.legislation.gov.au/C2024C00836) |
| 54 | *Australian Crime Commission Act 2002* | `C2004A02905` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A02905) · [C2026C00222](https://www.legislation.gov.au/C2026C00222) |
| 55 | *Christmas Island Act 1958* | `C1958A00041` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1958A00041) · [C2021C00068](https://www.legislation.gov.au/C2021C00068) |
| 56 | *Cocos (Keeling) Islands Act 1955* | `C1955A00034` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1955A00034) · [C2021C00085](https://www.legislation.gov.au/C2021C00085) |
| 57 | *Commonwealth Serum Laboratories Act 1961* | `C1961A00038` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1961A00038) · [C2017C00073](https://www.legislation.gov.au/C2017C00073) |
| 58 | *Corporations (Aboriginal and Torres Strait Islander) Act 2006* | `C2006A00124` | 1 | 0 | 1 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2006A00124) · [C2025C00681](https://www.legislation.gov.au/C2025C00681) |
| 59 | *Defence Force (Home Loans Assistance) Act 1990* | `C2004A04089` | 0 | 0 | 1 | 1 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04089) · [C2024C00682](https://www.legislation.gov.au/C2024C00682) |
| 60 | *Excise Act 1901* | `C1901A00009` | 1 | 1 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1901A00009) · [C2026C00380](https://www.legislation.gov.au/C2026C00380) |
| 61 | *Fair Work Act 2009* | `C2009A00028` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2009A00028) · [C2026C00355](https://www.legislation.gov.au/C2026C00355) |
| 62 | *Family Law (Superannuation) Regulations 2025* | `F2025L00178` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F2025L00178) · [F2026C00775](https://www.legislation.gov.au/F2026C00775) |
| 63 | *Fisheries Administration Act 1991* | `C2004A04236` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04236) · [C2025C00032](https://www.legislation.gov.au/C2025C00032) |
| 64 | *Income Tax Assessment (Digital Games Tax Offset) Rules 2023* | `F2023L00992` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F2023L00992) · [F2023L00992](https://www.legislation.gov.au/F2023L00992) |
| 65 | *Military Rehabilitation and Compensation Act 2004* | `C2004A01285` | 0 | 1 | 1 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A01285) · [C2026C00443](https://www.legislation.gov.au/C2026C00443) |
| 66 | *My Health Records Act 2012* | `C2012A00063` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2012A00063) · [C2026C00277](https://www.legislation.gov.au/C2026C00277) |
| 67 | *Ozone Protection and Synthetic Greenhouse Gas Management Act 1989* | `C2004A03755` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A03755) · [C2026C00501](https://www.legislation.gov.au/C2026C00501) |
| 68 | *Papua New Guinea (Staffing Assistance) (Superannuation) Regulations 1973* | `F1997B02148` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F1997B02148) · [F2025C00426](https://www.legislation.gov.au/F2025C00426) |
| 69 | *Primary Industries Research and Development Act 1989* | `C2004A03948` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A03948) · [C2025C00027](https://www.legislation.gov.au/C2025C00027) |
| 70 | *Protection of the Sea (Prevention of Pollution from Ships) Act 1983* | `C2004A02758` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A02758) · [C2024C00540](https://www.legislation.gov.au/C2024C00540) |
| 71 | *Retirement Savings Accounts Regulations 1997* | `F1997B02633` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F1997B02633) · [F2026C00369](https://www.legislation.gov.au/F2026C00369) |
| 72 | *Sex Discrimination Act 1984* | `C2004A02868` | 0 | 2 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A02868) · [C2025C00597](https://www.legislation.gov.au/C2025C00597) |
| 73 | *Superannuation Act 1976* | `C2004A01462` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A01462) · [C2026C00326](https://www.legislation.gov.au/C2026C00326) |
| 74 | *Superannuation Contributions Tax (Assessment and Collection) Act 1997* | `C2004A05168` | 2 | 0 | 0 | 0 | **2** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A05168) · [C2023C00409](https://www.legislation.gov.au/C2023C00409) |
| 75 | *Air Services Act 1995* | `C2004A04931` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04931) · [C2024C00624](https://www.legislation.gov.au/C2024C00624) |
| 76 | *Australian Hearing Services Act 1991* | `C2004A04244` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04244) · [C2024C00568](https://www.legislation.gov.au/C2024C00568) |
| 77 | *Australian Maritime Safety Authority Act 1990* | `C2004A04009` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04009) · [C2014C00368](https://www.legislation.gov.au/C2014C00368) |
| 78 | *Child Support (Registration and Collection) Act 1988* | `C2004A03596` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A03596) · [C2026C00287](https://www.legislation.gov.au/C2026C00287) |
| 79 | *Civil Aviation (Carriers' Liability) Act 1959* | `C1959A00002` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1959A00002) · [C2021C00236](https://www.legislation.gov.au/C2021C00236) |
| 80 | *Civil Aviation Act 1988* | `C2004A03656` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A03656) · [C2024C00556](https://www.legislation.gov.au/C2024C00556) |
| 81 | *Civil Aviation Regulations 1988* | `F1997B00935` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F1997B00935) · [F2026C00555](https://www.legislation.gov.au/F2026C00555) |
| 82 | *Crimes at Sea Act 2000* | `C2004A00605` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A00605) · [C2019C00248](https://www.legislation.gov.au/C2019C00248) |
| 83 | *Defence Act 1903* | `C1903A00020` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1903A00020) · [C2026C00436](https://www.legislation.gov.au/C2026C00436) |
| 84 | *Defence Force Discipline Act 1982* | `C2004A02711` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A02711) · [C2026C00467](https://www.legislation.gov.au/C2026C00467) |
| 85 | *Defence Force Retirement and Death Benefits Act 1973* | `C2004A00006` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A00006) · [C2026C00113](https://www.legislation.gov.au/C2026C00113) |
| 86 | *Defence Forces Retirement Benefits Act 1948* | `C1948A00031` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1948A00031) · [C2022C00288](https://www.legislation.gov.au/C2022C00288) |
| 87 | *Defence Service Homes Act 1918* | `C1918A00043` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1918A00043) · [C2025C00096](https://www.legislation.gov.au/C2025C00096) |
| 88 | *Disability Discrimination Act 1992* | `C2004A04426` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04426) · [C2026C00456](https://www.legislation.gov.au/C2026C00456) |
| 89 | *Environment Protection (Sea Dumping) Act 1981* | `C2004A02478` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A02478) · [C2026C00502](https://www.legislation.gov.au/C2026C00502) |
| 90 | *Export Control (Plants and Plant Products) Rules 2021* | `F2021L00315` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F2021L00315) · [F2023C00759](https://www.legislation.gov.au/F2023C00759) |
| 91 | *Federal Court of Australia Act 1976* | `C2004A01586` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A01586) · [C2024C00819](https://www.legislation.gov.au/C2024C00819) |
| 92 | *Future Made in Australia (Guarantee of Origin) Rules 2025* | `F2025L01281` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F2025L01281) · [F2026C00985](https://www.legislation.gov.au/F2026C00985) |
| 93 | *Inspector-General of Intelligence and Security Act 1986* | `C2004A03342` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A03342) · [C2026C00233](https://www.legislation.gov.au/C2026C00233) |
| 94 | *Insurance Act 1973* | `C1973A00076` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1973A00076) · [C2025C00157](https://www.legislation.gov.au/C2025C00157) |
| 95 | *Intelligence Services Act 2001* | `C2004A00928` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A00928) · [C2026C00377](https://www.legislation.gov.au/C2026C00377) |
| 96 | *Interactive Gambling Act 2001* | `C2004A00851` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A00851) · [C2024C00646](https://www.legislation.gov.au/C2024C00646) |
| 97 | *National Consumer Credit Protection Act 2009* | `C2009A00134` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2009A00134) · [C2026C00340](https://www.legislation.gov.au/C2026C00340) |
| 98 | *National Greenhouse and Energy Reporting Act 2007* | `C2007A00175` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2007A00175) · [C2025C00621](https://www.legislation.gov.au/C2025C00621) |
| 99 | *National Health Security Act 2007* | `C2007A00174` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2007A00174) · [C2026C00059](https://www.legislation.gov.au/C2026C00059) |
| 100 | *National Transport Commission (Model Legislation—Transport of Dangerous Goods…* | `F2007L03868` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F2007L03868) · [F2024C00392](https://www.legislation.gov.au/F2024C00392) |
| 101 | *Natural Resources Management (Financial Assistance) Act 1992* | `C2004A04533` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04533) · [C2018C00235](https://www.legislation.gov.au/C2018C00235) |
| 102 | *Northern Territory (Self-Government) Act 1978* | `C2004A01857` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A01857) · [C2024C00815](https://www.legislation.gov.au/C2024C00815) |
| 103 | *Offshore Petroleum and Greenhouse Gas Storage (Regulatory Levies) Regulations…* | `F2022L01663` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F2022L01663) · [F2026C00387](https://www.legislation.gov.au/F2026C00387) |
| 104 | *Offshore Petroleum and Greenhouse Gas Storage (Safety) Regulations 2024* | `F2024L01588` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F2024L01588) · [F2026C00273](https://www.legislation.gov.au/F2026C00273) |
| 105 | *Parliamentary Contributory Superannuation Act 1948* | `C1948A00089` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1948A00089) · [C2026C00237](https://www.legislation.gov.au/C2026C00237) |
| 106 | *Plant Breeder's Rights Act 1994* | `C2004A04783` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04783) · [C2024C00537](https://www.legislation.gov.au/C2024C00537) |
| 107 | *Public Governance, Performance and Accountability (Establishing Old Parliamen…* | `F2016L00739` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=F2016L00739) · [F2019C00925](https://www.legislation.gov.au/F2019C00925) |
| 108 | *Radiocommunications Act 1992* | `C2004A04465` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04465) · [C2025C00412](https://www.legislation.gov.au/C2025C00412) |
| 109 | *Referendum (Machinery Provisions) Act 1984* | `C2004A02908` | 0 | 0 | 0 | 1 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A02908) · [C2026C00258](https://www.legislation.gov.au/C2026C00258) |
| 110 | *Renewable Energy (Electricity) Act 2000* | `C2004A00767` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A00767) · [C2026C00019](https://www.legislation.gov.au/C2026C00019) |
| 111 | *Small Superannuation Accounts Act 1995* | `C2004A04905` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04905) · [C2026C00311](https://www.legislation.gov.au/C2026C00311) |
| 112 | *Superannuation Guarantee (Administration) Act 1992* | `C2004A04402` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A04402) · [C2026C00272](https://www.legislation.gov.au/C2026C00272) |
| 113 | *Taxation Administration Act 1953* | `C1953A00001` | 0 | 0 | 1 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C1953A00001) · [C2026C00516](https://www.legislation.gov.au/C2026C00516) |
| 114 | *Textile, Clothing and Footwear Investment and Innovation Programs Act 1999* | `C2004A00571` | 1 | 0 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A00571) · [C2019C00064](https://www.legislation.gov.au/C2019C00064) |
| 115 | *Therapeutic Goods Act 1989* | `C2004A03952` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A03952) · [C2025C00525](https://www.legislation.gov.au/C2025C00525) |
| 116 | *Tradex Scheme Act 1999* | `C2004A00574` | 0 | 1 | 0 | 0 | **1** | [Filter](https://l0cka.github.io/lean-aus-law/#hazards?q=C2004A00574) · [C2024C00499](https://www.legislation.gov.au/C2024C00499) |

</details>
<!-- FULL_RESULTS_END -->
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
python3 ./scripts/build_explorer_and_readme.py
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
