# `lean-aus-law`

**Formal verification and structural auditing for Australian Commonwealth legislation in Lean 4**, inspired by [`lexifina/lean-us-law`](https://github.com/lexifina/lean-us-law).

[![Lean 4](https://img.shields.io/badge/Lean_4-v4.16.0-0B1B2B?style=flat-square)](lean-toolchain)
[![Zero Axioms](https://img.shields.io/badge/Axioms-%5B%5D_(rfl_only)-1F7A70?style=flat-square)](AusLaw/AxiomAudit.lean)
[![Snapshot](https://img.shields.io/badge/Federal_Register_Snapshot-2026--12--09-D4A24C?style=flat-square)](results/summary.json)
[![Principal Acts](https://img.shields.io/badge/Principal_Acts-1%2C267%2F1%2C267_(100%25)-0B1B2B?style=flat-square)](results/summary.json)
[![Provisions](https://img.shields.io/badge/Active_Provisions-1%2C003%2C088-1F7A70?style=flat-square)](results/summary.json)

<p align="center">
  <img src="docs/lean-aus-law-infographic-charts.png" alt="Formally Verifying Australian Commonwealth Law in Lean 4 — 2026-12-09 Snapshot Results" width="760" />
</p>

`lean-aus-law` ingests official compilations of **all 1,267 in-force Australian Commonwealth Principal Acts** (plus the *Commonwealth of Australia Constitution Act* and a 9,919-series Federal Register historical tombstone index) pinned as at **`2026-12-09`**, parses Office of Parliamentary Counsel (OPC) EPUB/XHTML and WordprocessingML renditions into typed provision trees, resolves citations with a zero-backtracking recursive-descent parser, compiles sharded binary search trees into **Lean 4**, audits every generated theorem for an empty axiom footprint (`axioms = []`), and publishes machine-readable findings in [`results/`](results/SCHEMA.md).

---

## `2026-12-09` Snapshot Results

### Corpus Coverage & Kernel Verification ([`results/summary.json`](results/summary.json))

| Metric | Value |
| :--- | ---: |
| Federal Register Principal series tombstones (`<= 2026-12-09`) | **9,919** |
| In-force Principal Commonwealth Acts + Constitution parsed | **1,267 / 1,267 (100%)** |
| Active statutory provision nodes | **1,003,088** |
| Endnote 4 repealed provision tombstones | **17,701** |
| Extracted statutory definitions | **52,091** |
| Resolved statutory citations checked | **306,116** |
| Unmapped raw-EPUB headings filtered by falsification gate | **62** |
| Compiled Lean 4 zero-axiom theorems (`rfl`, `axioms = []`) | **8,966** |

### Lean 4 Kernel-Proved Findings: Operative vs Transitional ([`results/proved.csv`](results/proved.csv))

A core empirical finding of this project is that **63%–82% of raw cross-Act repealed/dangling flags sit inside intentional transitional, saving, or commencement provisions** (preserving historical rights under prior Acts). Separating `context = "operative"` from `context = "transitional"` prevents inflated "bug counts" and surfaces genuine live-law maintenance debt:

| Fault Kind | Operative (Live Law) | Transitional / Historical | Total Proved | Share Transitional |
| :--- | ---: | ---: | ---: | ---: |
| `repealed_target_act` | **303** | 1,210 | 1,513 | 80% |
| `dangling_external_ref` | **178** | 437 | 615 | 71% |
| `repealed_internal_ref` | **195** | 335 | 530 | 63% |
| `repealed_target_provision` | **96** | 425 | 521 | 82% |
| `duplicate_sibling_number` | **279** | 19 | 298 | 6% |
| `dangling_internal_ref` | **3,335** | 886 | 4,221 | 21% |
| **Total (`proved`)** | **4,386** | **3,312** | **7,698** | **43%** |

### Official & Mechanical Findings ([`results/mechanical.csv`](results/mechanical.csv))

| Fault Kind | Family | Count | What It Measures |
| :--- | :--- | ---: | :--- |
| `outdated_short_title_ref` | `lifecycle` | **376** | Active provisions citing renamed in-force Acts by former `nameHistory` titles |
| `duplicate_definition_in_scope` | `definition` | **77** | Identical term defined multiple times with distinct text inside one section |
| `unincorporated_commenced_amendments` | `lifecycle` | **27** | In-force Principal Acts with commenced amendments not yet compiled on `2026-12-09` (incl. *Corporations Act 2001*, *Criminal Code Act 1995*) |
| `opc_misdescribed_amendment_unincorporated` | `editorial` | **16** | Endnote 4 `(md not incorp)` — enacted Parliamentary amendments OPC could not legally incorporate |
| `opc_misdescribed_amendment` | `editorial` | **13** | Endnote 4 `(md)` — misdescribed amendments patched editorially by First Parliamentary Counsel |
| **Total (`mechanical`)** | | **509** | |

---

## Prose-Verified Examples (Clickable Federal Register Links)

### Live Operative Cross-Reference Defects (Proved in Lean 4)

| Source Provision | Live Statutory Citation | Verified Defect | Lean 4 Theorem (`axioms = []`) | Compilation |
| :--- | :--- | :--- | :--- | :--- |
| *Aged Care (Accommodation Payment Security) Act 2006* s 6(1) | `Schedule 1 to the Aged Care Act 1997` | *Aged Care Act 1997* repealed by *Aged Care (Consequential and Transitional Provisions) Act 2024* | `AusLaw.Proofs.C2006A00026.fault_repact_f9c505e19c5c` | [C2025C00601](https://www.legislation.gov.au/C2025C00601) |
| *Personal Property Securities Act 2009* s 7(6) | `paragraph 17(a) of the Acts Interpretation Act 1901` | `/s/17/p/a` omitted/moved from *Acts Interpretation Act 1901* in 2011 | `AusLaw.Proofs.C2009A00130.fault_ref_bd15f8293a03` | [C2024C00719](https://www.legislation.gov.au/C2024C00719) |
| *Income Tax Assessment Act 1997* s 995-1(1) | `section 16-125 in Schedule 1 to the Taxation Administration Act 1953` | `s 16-125` repealed by Act No. 101, 2006 | `AusLaw.Proofs.C2004A05138.fault_ref_ef2c972e50c8` | [C2026C00471](https://www.legislation.gov.au/C2026C00471) |
| *Customs Act 1901* s 154(1) (`trade mark`) | `under the Trade Marks Act 1955` | *Trade Marks Act 1955* repealed by s 232 of *Trade Marks Act 1995* | `AusLaw.Proofs.C1901A00006.fault_repact_61a8f9aa0465` | [C2026C00484](https://www.legislation.gov.au/C2026C00484) |
| *Seat of Government (Administration) Act 1910* s 12(1)(k) | `Schedule 3 to the Australian Capital Territory (Self-Government) Act 1988` | Schedule 3 repealed by Act No. 6, 1994 | `AusLaw.Proofs.C1910A00025.fault_ref_04635c1c5df3` | [C2017C00093](https://www.legislation.gov.au/C2017C00093) |
| *Broadcasting Services Act 1992* sch 2 s 7(1)(p) | `section 101B, 101C, 102 or 102A of the Radiocommunications Act 1992` | `s 102A` repealed by Act No. 22, 2015 | `AusLaw.Proofs.C2004A04401.fault_ref_7e34adc88847` | [C2026C00414](https://www.legislation.gov.au/C2026C00414) |

### Unincorporable Parliamentary Amendments (`(md not incorp)` in OPC Endnote 4)

| Provision | OPC Endnote 4 Record | Compilation |
| :--- | :--- | :--- |
| *Anti-Money Laundering and Counter-Terrorism Financing Act 2006* s 123 | `am No 110, 2024; No 75, 2025 (md not incorp)` | [C2026C00520](https://www.legislation.gov.au/C2026C00520) |
| *Tax Agent Services Act 2009* s 70-30 | `am No 38, 2024 (md not incorp)` | [C2026C00441](https://www.legislation.gov.au/C2026C00441) |
| *Education Services for Overseas Students Act 2000* s 111A | `am No 83, 2021 (md not incorp)` | [C2026C00474](https://www.legislation.gov.au/C2026C00474) |
| *Offshore Petroleum and Greenhouse Gas Storage Act 2006* s 790C & s 790D | `am No 43, 2020 (md not incorp)` | [C2026C00394](https://www.legislation.gov.au/C2026C00394) |
| *Superannuation Industry (Supervision) Act 1993* s 126A | `am No 141, 2020 (md not incorp)` | [C2026C00361](https://www.legislation.gov.au/C2026C00361) |

---

## Pipeline Architecture

```mermaid
flowchart LR
    A["Federal Register API v1 (9,919 Series + Point-in-Time Compilations)"] --> B["Polite Resumable Fetcher (SQLite Cache + EPUB/DOCX)"]
    B --> C["OPC AST & Endnote 4 Parser (1,003,088 Active Nodes)"]
    C --> D["Zero-Backtracking Citation Parser (306,116 Edges + Context Tag)"]
    D --> E["Raw-EPUB Falsification Gate (62 Parser Gaps Filtered)"]
    E --> F["Sharded Lean 4 BST Codegen (AusLaw/Acts/*.lean)"]
    F --> G["Lean 4 Kernel ('rfl', 0 Axioms) + auslaw-audit"]
    G --> H["results/proved.{jsonl,csv}"]
    C --> I["Mechanical & Endnote 4 Linter"]
    D --> I
    I --> J["results/mechanical.{jsonl,csv}"]
    H --> K["results/summary.json"]
    J --> K
```

### Verification Guarantees & Caveats

- **Zero-axiom Lean 4 kernel proofs**: Every `AusLaw.Kernel` check runs over height-balanced inductive binary search trees (`ActTree`, `ProvTree`) using primitive `Nat.beq` and `Nat.blt`, discharged purely by definitional equality (`rfl`). [`AusLaw/AxiomAudit.lean`](AusLaw/AxiomAudit.lean) runs `Lean.CollectAxioms.collect` across every generated theorem and fails the build if *any* axiom appears (`[]` — forbidding `sorry`, `Classical.choice`, `Quot.sound`, `Lean.ofReduceBool` / `native_decide`, and even `propext`).
- **What Lean proves vs what still needs legal reading**: Lean proves with mathematical certainty that a target node is absent, repealed, or duplicated *in the extracted AST*. While our tokenized recursive-descent parser, raw-EPUB heading falsification gate, and `operative`/`transitional` tagging remove the vast majority of noise, every row includes verbatim `sentence_context` and a direct `legislation.gov.au` `register_url` so readers can inspect the exact statutory text before treating any edge case as a substantive drafting defect.

---

## Reproducing Locally or on a Build Host

```bash
./scripts/check_fixtures.sh

lake build AusLaw auslaw-verify auslaw-audit
lake exe auslaw-audit AusLaw /tmp/smoke_audit.json

./scripts/argus_run_snapshot.sh 2026-12-09 0.45

./scripts/argus_run_full_register.sh 2026-12-09 0.40
```

## Documentation

- [`docs/architecture.md`](docs/architecture.md) — Snapshot selection, OPC XHTML/DOCX AST mapping, zero-backtracking citation grammar, raw-EPUB falsification gate, and sharded Lean 4 BST kernel design.
- [`results/SCHEMA.md`](results/SCHEMA.md) — Exact column contract and fault taxonomy for `results/proved.*`, `results/mechanical.*`, and `results/summary.json`.
- [`AGENTS.md`](AGENTS.md) — Repository invariants (zero comments in code, polite API throttling, host placement, zero-axiom export gate).
