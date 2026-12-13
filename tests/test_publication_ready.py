#!/usr/bin/env python3
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "python") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "python"))

from auslaw_pipeline.models import HAZARD_COLUMNS, SCHEMA_COLUMNS


def _parse_int(raw: str) -> int:
    digits = re.sub(r"[^0-9]", "", raw)
    if not digits:
        raise ValueError(f"Expected integer in {raw!r}")
    return int(digits)


def _is_act_or_constitution(series_id: str) -> bool:
    return len(series_id) >= 6 and series_id[5] in ("A", "Q")


def _load_jsonl(path: Path) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def _load_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    return fieldnames, rows


def _parse_schema_md(schema_text: str) -> tuple[
    list[str],
    set[str],
    list[str],
    dict[str, str],
    dict[str, str],
    set[str],
]:
    sections = re.split(r"^##\s+", schema_text, flags=re.MULTILINE)
    rec_sec = next(s for s in sections if s.startswith("Record Columns"))
    fault_sec = next(s for s in sections if s.startswith("Fault Kinds"))
    haz_sec = next(s for s in sections if s.startswith("Hazard Columns"))

    rec_cols: list[str] = []
    rec_nullable: set[str] = set()
    for line in rec_sec.splitlines():
        m = re.match(r"^\|\s*`([^`]+)`\s*\|\s*`[^`]+`\s*\|\s*(Yes|No)\s*\|", line)
        if m:
            rec_cols.append(m.group(1))
            if m.group(2) == "Yes":
                rec_nullable.add(m.group(1))

    haz_cols: list[str] = []
    haz_qualifiers: set[str] = set()
    for line in haz_sec.splitlines():
        m = re.match(r"^\|\s*`([^`]+)`\s*\|\s*`[^`]+`\s*\|\s*(.+?)\s*\|$", line)
        if m:
            col_name = m.group(1)
            haz_cols.append(col_name)
            if col_name == "changed_qualifier":
                after_colon = m.group(2).split(":", 1)[-1]
                haz_qualifiers = set(re.findall(r"`([A-Za-z]+)`", after_colon))

    sub_secs = re.split(r"^###\s+", fault_sec, flags=re.MULTILINE)
    proved_sub = next(s for s in sub_secs if '`basis = "proved"`' in s.splitlines()[0])
    mech_sub = next(s for s in sub_secs if '`basis = "mechanical"`' in s.splitlines()[0])

    proved_kinds: dict[str, str] = {}
    for m in re.finditer(r"^-\s*`([a-z_]+)`\s*\(`family\s*=\s*\"([a-z_]+)\"`\)", proved_sub, re.MULTILINE):
        proved_kinds[m.group(1)] = m.group(2)

    mech_kinds: dict[str, str] = {}
    for m in re.finditer(r"^-\s*`([a-z_]+)`\s*\(`family\s*=\s*\"([a-z_]+)\"`\)", mech_sub, re.MULTILINE):
        mech_kinds[m.group(1)] = m.group(2)

    return rec_cols, rec_nullable, haz_cols, proved_kinds, mech_kinds, haz_qualifiers


def _extract_markdown_tables(section_text: str) -> list[list[list[str]]]:
    tables: list[list[list[str]]] = []
    current: list[list[str]] = []
    for line in section_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if all(re.match(r"^:?-{3,}:?$", c) for c in cells if c):
                continue
            current.append(cells)
        else:
            if current:
                tables.append(current)
                current = []
    if current:
        tables.append(current)
    return tables


def _extract_relative_links(md_text: str) -> list[str]:
    badge_pat = r"\[!\[[^\]]*\]\((?:[^()]+|\([^()]*\))*\)\]\(([^)\s]+)\)"
    targets: list[str] = [m.group(1) for m in re.finditer(badge_pat, md_text)]
    without_badges = re.sub(badge_pat, "", md_text)
    without_fences = re.sub(r"```[\s\S]*?```", "", without_badges)
    without_inline_code = re.sub(r"`[^`\n]+`", "", without_fences)
    for m in re.finditer(r"!?\[[^\]]*\]\(([^)\s]+)\)", without_inline_code):
        targets.append(m.group(1))
    for m in re.finditer(r'<img\b[^>]*\bsrc=["\']([^"\']+)["\']', without_inline_code):
        targets.append(m.group(1))
    rel_targets: list[str] = []
    for raw in targets:
        if raw.startswith(("http://", "https://", "mailto:", "tel:", "#")):
            continue
        cleaned = raw.split("#", 1)[0].split("?", 1)[0]
        if cleaned:
            rel_targets.append(cleaned)
    return rel_targets


class PublicationReadinessTests(unittest.TestCase):
    proved_rows: list[dict[str, object]]
    mech_rows: list[dict[str, object]]
    hazard_rows: list[dict[str, object]]
    summary: dict[str, object]

    @classmethod
    def setUpClass(cls) -> None:
        results_dir = REPO_ROOT / "results"
        cls.proved_rows = _load_jsonl(results_dir / "proved.jsonl")
        cls.mech_rows = _load_jsonl(results_dir / "mechanical.jsonl")
        cls.hazard_rows = _load_jsonl(results_dir / "hazards.jsonl")
        cls.summary = json.loads((results_dir / "summary.json").read_text(encoding="utf-8"))

    def test_citation_cff_metadata(self) -> None:
        cff_path = REPO_ROOT / "CITATION.cff"
        self.assertTrue(cff_path.is_file(), "Missing CITATION.cff at repository root")
        text = cff_path.read_text(encoding="utf-8")
        pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        ver_match = re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.MULTILINE)
        self.assertIsNotNone(ver_match)
        assert ver_match is not None
        expected_version = ver_match.group(1)

        self.assertRegex(text, r"(?m)^cff-version:\s*\"?1\.2\.0\"?\s*$")
        self.assertRegex(text, r"(?m)^message:\s*.+$")
        self.assertIn("lean-aus-law", text)
        self.assertIn(
            "Formal verification and structural auditing for Australian Commonwealth legislation in Lean 4",
            text,
        )
        self.assertRegex(text, r'(?m)^\s*-\s*family-names:\s*"?Alkurdi"?\s*$')
        self.assertRegex(text, r'(?m)^\s*given-names:\s*"?Daniel"?\s*$')
        self.assertRegex(
            text,
            r'(?m)^repository-code:\s*"?https://github\.com/l0cka/lean-aus-law"?\s*$',
        )
        self.assertRegex(text, rf'(?m)^version:\s*"?{re.escape(expected_version)}"?\s*$')
        self.assertRegex(text, r'(?m)^date-released:\s*"?\d{4}-\d{2}-\d{2}"?\s*$')
        self.assertRegex(text, r"(?m)^keywords:\s*$")
        self.assertRegex(text, r'(?m)^license:\s*"?MIT"?\s*$')
        license_path = REPO_ROOT / "LICENSE"
        self.assertTrue(license_path.is_file())
        self.assertTrue(license_path.read_text(encoding="utf-8").startswith("MIT License"))

    def test_jsonl_csv_parity_and_schema_compliance(self) -> None:
        results_dir = REPO_ROOT / "results"
        schema_text = (results_dir / "SCHEMA.md").read_text(encoding="utf-8")
        (
            rec_cols,
            rec_nullable,
            haz_cols,
            proved_kinds,
            mech_kinds,
            haz_qualifiers,
        ) = _parse_schema_md(schema_text)

        self.assertEqual(tuple(rec_cols), SCHEMA_COLUMNS)
        self.assertEqual(tuple(haz_cols), HAZARD_COLUMNS)
        self.assertTrue(proved_kinds)
        self.assertTrue(mech_kinds)
        self.assertTrue(haz_qualifiers)

        snapshot_date = str(self.summary["snapshot_date"])
        seen_ids: set[str] = set()
        seen_theorems: set[str] = set()
        errors: list[str] = []

        url_re = re.compile(r"^https://www\.legislation\.gov\.au/[CF][0-9]{4}[A-Z][0-9A-Za-z]+$")
        proved_id_re = re.compile(r"^auslaw-proved-[0-9a-f]{12}$")
        mech_id_re = re.compile(r"^auslaw-mechanical-[0-9a-f]{12}$")
        hazard_id_re = re.compile(r"^auslaw-hazard-[0-9a-f]{12}$")
        proved_thm_re = re.compile(r"^AusLaw\.Proofs\.[CF][0-9]{4}[A-Z][0-9A-Za-z]+\.fault_[a-z0-9_]+$")
        hazard_thm_re = re.compile(r"^AusLaw\.Hazards\.[CF][0-9]{4}[A-Z][0-9A-Za-z]+\.hazard_[0-9a-f]{12}$")

        datasets = [
            ("proved", self.proved_rows, rec_cols, rec_nullable - {"lean_theorem"}),
            ("mechanical", self.mech_rows, rec_cols, rec_nullable),
            ("hazards", self.hazard_rows, haz_cols, set()),
        ]

        for name, j_rows, expected_cols, nullable_cols in datasets:
            csv_cols, c_rows = _load_csv(results_dir / f"{name}.csv")
            if csv_cols != expected_cols:
                errors.append(f"{name}.csv columns {csv_cols} != SCHEMA.md {expected_cols}")
            if len(j_rows) != len(c_rows):
                errors.append(f"{name} row count mismatch: jsonl={len(j_rows)} vs csv={len(c_rows)}")
            if not j_rows:
                errors.append(f"{name} dataset is empty")

            id_key = "hazard_id" if name == "hazards" else "fault_id"

            for idx, (jr, cr) in enumerate(zip(j_rows, c_rows)):
                if list(jr.keys()) != expected_cols:
                    errors.append(f"{name}.jsonl row {idx} keys {list(jr.keys())} != {expected_cols}")
                expected_csv_row = {
                    col: ("" if jr.get(col) is None else str(jr.get(col))) for col in expected_cols
                }
                if cr != expected_csv_row:
                    errors.append(f"{name} row {idx} ({jr.get(id_key)}) JSONL/CSV cell mismatch")

                rec_id = str(jr.get(id_key) or "")
                if rec_id in seen_ids:
                    errors.append(f"Duplicate ID {rec_id} in {name} row {idx}")
                seen_ids.add(rec_id)

                if name == "proved" and not proved_id_re.match(rec_id):
                    errors.append(f"Invalid proved fault_id {rec_id!r} at row {idx}")
                elif name == "mechanical" and not mech_id_re.match(rec_id):
                    errors.append(f"Invalid mechanical fault_id {rec_id!r} at row {idx}")
                elif name == "hazards" and not hazard_id_re.match(rec_id):
                    errors.append(f"Invalid hazard_id {rec_id!r} at row {idx}")

                for col in expected_cols:
                    val = jr.get(col)
                    if col in nullable_cols:
                        if val is not None and (not isinstance(val, str) or not val.strip()):
                            errors.append(
                                f"{name} row {idx} ({rec_id}) nullable field {col!r} has empty string instead of null"
                            )
                    else:
                        if not isinstance(val, str) or not val.strip():
                            errors.append(
                                f"{name} row {idx} ({rec_id}, kind={jr.get('kind')}) has empty required field {col!r}"
                            )

                if jr.get("snapshot_date") != snapshot_date:
                    errors.append(
                        f"{name} row {idx} ({rec_id}) snapshot_date {jr.get('snapshot_date')!r} != {snapshot_date!r}"
                    )

                ctx = jr.get("context")
                if ctx not in ("operative", "transitional"):
                    errors.append(f"{name} row {idx} ({rec_id}) invalid context {ctx!r}")

                url = str(jr.get("register_url") or "")
                comp_id = str(jr.get("source_compilation_id") or "")
                if not url_re.match(url) or url != f"https://www.legislation.gov.au/{comp_id}":
                    errors.append(
                        f"{name} row {idx} ({rec_id}) invalid register_url {url!r} for compilation {comp_id!r}"
                    )

                thm = jr.get("lean_theorem")
                if name == "proved":
                    if jr.get("basis") != "proved":
                        errors.append(f"proved row {idx} ({rec_id}) has basis {jr.get('basis')!r}")
                    kind = str(jr.get("kind") or "")
                    if kind not in proved_kinds:
                        errors.append(f"proved row {idx} ({rec_id}) unknown kind {kind!r}")
                    elif jr.get("family") != proved_kinds[kind]:
                        errors.append(
                            f"proved row {idx} ({rec_id}) family {jr.get('family')!r} != {proved_kinds[kind]!r}"
                        )
                    if not isinstance(thm, str) or not proved_thm_re.match(thm):
                        errors.append(f"proved row {idx} ({rec_id}) invalid lean_theorem {thm!r}")
                    else:
                        if thm in seen_theorems:
                            errors.append(f"Duplicate lean_theorem {thm!r} in proved row {idx}")
                        seen_theorems.add(thm)
                elif name == "mechanical":
                    if jr.get("basis") != "mechanical":
                        errors.append(f"mechanical row {idx} ({rec_id}) has basis {jr.get('basis')!r}")
                    kind = str(jr.get("kind") or "")
                    if kind not in mech_kinds:
                        errors.append(f"mechanical row {idx} ({rec_id}) unknown kind {kind!r}")
                    elif jr.get("family") != mech_kinds[kind]:
                        errors.append(
                            f"mechanical row {idx} ({rec_id}) family {jr.get('family')!r} != {mech_kinds[kind]!r}"
                        )
                    if thm is not None:
                        errors.append(f"mechanical row {idx} ({rec_id}) must have null lean_theorem, got {thm!r}")
                elif name == "hazards":
                    if jr.get("kind") != "definition_binding_hazard":
                        errors.append(f"hazards row {idx} ({rec_id}) invalid kind {jr.get('kind')!r}")
                    qual = str(jr.get("changed_qualifier") or "")
                    if qual not in haz_qualifiers:
                        errors.append(f"hazards row {idx} ({rec_id}) invalid changed_qualifier {qual!r}")
                    if not isinstance(thm, str) or not hazard_thm_re.match(thm):
                        errors.append(f"hazards row {idx} ({rec_id}) invalid lean_theorem {thm!r}")
                    else:
                        if thm in seen_theorems:
                            errors.append(f"Duplicate lean_theorem {thm!r} in hazards row {idx}")
                        seen_theorems.add(thm)

                if len(errors) >= 50:
                    break

        if errors:
            self.fail(f"Schema/parity violations ({len(errors)} shown):\n" + "\n".join(errors))

    def test_summary_json_exact_recomputation(self) -> None:
        proved = self.proved_rows
        mech = self.mech_rows
        haz = self.hazard_rows
        summary = self.summary

        proved_ctx = dict(sorted(Counter(str(r["context"]) for r in proved).items()))
        mech_ctx = dict(sorted(Counter(str(r["context"]) for r in mech).items()))
        proved_fam = dict(sorted(Counter(str(r["family"]) for r in proved).items()))
        mech_fam = dict(sorted(Counter(str(r["family"]) for r in mech).items()))
        proved_kind = dict(sorted(Counter(str(r["kind"]) for r in proved).items()))
        proved_op_kind = dict(
            sorted(Counter(str(r["kind"]) for r in proved if r["context"] == "operative").items())
        )
        proved_tr_kind = dict(
            sorted(Counter(str(r["kind"]) for r in proved if r["context"] == "transitional").items())
        )
        mech_kind = dict(sorted(Counter(str(r["kind"]) for r in mech).items()))

        expected_totals = {
            "all_faults": len(proved) + len(mech),
            "proved": len(proved),
            "proved_operative": proved_ctx.get("operative", 0),
            "proved_transitional": proved_ctx.get("transitional", 0),
            "mechanical": len(mech),
        }
        self.assertEqual(summary["totals"], expected_totals)
        self.assertEqual(summary["by_context"], {"proved": proved_ctx, "mechanical": mech_ctx})
        self.assertEqual(summary["by_family"], {"proved": proved_fam, "mechanical": mech_fam})
        self.assertEqual(
            summary["by_kind"],
            {
                "proved": proved_kind,
                "proved_operative": proved_op_kind,
                "proved_transitional": proved_tr_kind,
                "mechanical": mech_kind,
            },
        )

        haz_section = summary["hazards"]
        assert isinstance(haz_section, dict)
        haz_instruments = {f"{r['source_act_title']} ({r['source_series_id']})" for r in haz}
        haz_series_ids = {str(r["source_series_id"]) for r in haz}
        self.assertEqual(len(haz_instruments), len(haz_series_ids))
        self.assertEqual(haz_section["total"], len(haz))
        self.assertEqual(haz_section["instruments_affected"], len(haz_series_ids))
        self.assertEqual(
            haz_section["by_context"],
            dict(sorted(Counter(str(r["context"]) for r in haz).items())),
        )
        self.assertEqual(
            haz_section["by_changed_qualifier"],
            dict(sorted(Counter(str(r["changed_qualifier"]) for r in haz).items())),
        )

        ver = summary["verification"]
        assert isinstance(ver, dict)
        self.assertEqual(ver["proved_fault_theorems"], len(proved))
        self.assertEqual(ver["hazard_theorems"], len(haz))
        self.assertEqual(ver["axioms_permitted"], [])
        self.assertGreaterEqual(
            int(ver["zero_axiom_theorems_total"]),
            int(ver["proved_fault_theorems"]) + int(ver["hazard_theorems"]),
        )

    def test_readme_zero_drift_against_results(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        toolchain = (REPO_ROOT / "lean-toolchain").read_text(encoding="utf-8").strip()
        summary = self.summary
        corpus = summary["corpus"]
        ver = summary["verification"]
        totals = summary["totals"]
        by_family = summary["by_family"]
        by_kind = summary["by_kind"]
        haz_summary = summary["hazards"]
        assert isinstance(corpus, dict)
        assert isinstance(ver, dict)
        assert isinstance(totals, dict)
        assert isinstance(by_family, dict)
        assert isinstance(by_kind, dict)
        assert isinstance(haz_summary, dict)

        errors: list[str] = []

        def check_eq(label: str, actual: object, expected: object) -> None:
            if actual != expected:
                errors.append(f"{label}: README has {actual!r}, expected {expected!r}")

        lean_ver = toolchain.split(":")[-1]
        m_lean_badge = re.search(r"badge/Lean_4-(v[0-9]+\.[0-9]+\.[0-9]+)-", readme)
        if not m_lean_badge:
            errors.append("Missing Lean 4 version badge in README.md")
        else:
            check_eq("Lean 4 badge version", m_lean_badge.group(1), lean_ver)

        m_snap_badge = re.search(r"badge/Federal_Register_Snapshot-([0-9]{4})--([0-9]{2})--([0-9]{2})-", readme)
        if not m_snap_badge:
            errors.append("Missing Federal Register Snapshot badge in README.md")
        else:
            badge_date = f"{m_snap_badge.group(1)}-{m_snap_badge.group(2)}-{m_snap_badge.group(3)}"
            check_eq("Snapshot badge date", badge_date, summary["snapshot_date"])

        m_laws_badge = re.search(r"badge/In--Force_Laws-([0-9]+(?:%2C[0-9]+)*)_", readme)
        if not m_laws_badge:
            errors.append("Missing In-Force Laws badge in README.md")
        else:
            check_eq(
                "In-Force Laws badge",
                _parse_int(m_laws_badge.group(1).replace("%2C", ",")),
                corpus["in_force_compilations_parsed"],
            )

        m_provs_badge = re.search(r"badge/Active_Provisions-([0-9]+(?:%2C[0-9]+)*)-", readme)
        if not m_provs_badge:
            errors.append("Missing Active Provisions badge in README.md")
        else:
            check_eq(
                "Active Provisions badge",
                _parse_int(m_provs_badge.group(1).replace("%2C", ",")),
                corpus["active_provisions"],
            )

        m_intro_sum = re.search(
            r"`([\d,]+)`\s+Principal Acts\s*\+\s*\*Commonwealth of Australia Constitution Act\*\s*\+\s*`([\d,]+)`\s+Legislative Instruments",
            readme,
        )
        if m_intro_sum:
            intro_total = _parse_int(m_intro_sum.group(1)) + 1 + _parse_int(m_intro_sum.group(2))
            check_eq(
                "README intro (Principal Acts + Constitution + Legislative Instruments) sum",
                intro_total,
                corpus["in_force_compilations_parsed"],
            )

        sections: dict[str, str] = {}
        current_heading = "INTRO"
        buf: list[str] = []
        for line in readme.splitlines():
            if line.startswith("### ") or line.startswith("## "):
                sections[current_heading] = "\n".join(buf)
                current_heading = line.strip()
                buf = [line]
            else:
                buf.append(line)
        sections[current_heading] = "\n".join(buf)

        def find_section(prefix: str) -> str:
            for heading, body in sections.items():
                if heading.startswith(prefix):
                    return body
            errors.append(f"Missing README section starting with {prefix!r}")
            return ""

        cov_sec = find_section("### Corpus Coverage")
        if cov_sec:
            cov_tables = _extract_markdown_tables(cov_sec)
            if not cov_tables:
                errors.append("No markdown table in Corpus Coverage section")
            else:
                metric_specs = [
                    ("series indexed", "indexed_series_total", corpus["indexed_series_total"]),
                    ("in-force compilations parsed", "in_force_compilations_parsed", corpus["in_force_compilations_parsed"]),
                    ("active statutory provision", "active_provisions", corpus["active_provisions"]),
                    ("endnote 4 repealed", "endnote4_repealed_tombstones", corpus["endnote4_repealed_tombstones"]),
                    ("extracted statutory definitions", "definitions_extracted", corpus["definitions_extracted"]),
                    ("resolved statutory citations", "resolved_citations_checked", corpus["resolved_citations_checked"]),
                    ("unmapped raw-epub headings", "parser_coverage_gaps_filtered", corpus["parser_coverage_gaps_filtered"]),
                    ("zero-axiom theorems", "zero_axiom_theorems_total", ver["zero_axiom_theorems_total"]),
                ]
                seen_metrics: set[str] = set()
                for row in cov_tables[0][1:]:
                    label_low = row[0].lower()
                    val_cell = row[1].split("/", 1)[0]
                    for needle, key_name, expected_val in metric_specs:
                        if needle in label_low:
                            seen_metrics.add(key_name)
                            check_eq(f"Corpus Coverage table ({key_name})", _parse_int(val_cell), expected_val)
                for _, key_name, _ in metric_specs:
                    if key_name not in seen_metrics:
                        errors.append(f"Missing {key_name} row in Corpus Coverage table")

        proved_op_by_kind = by_kind["proved_operative"]
        proved_tr_by_kind = by_kind["proved_transitional"]
        mech_by_kind = by_kind["mechanical"]
        assert isinstance(proved_op_by_kind, dict)
        assert isinstance(proved_tr_by_kind, dict)
        assert isinstance(mech_by_kind, dict)

        proved_act_op = Counter(
            str(r["kind"])
            for r in self.proved_rows
            if r["context"] == "operative" and _is_act_or_constitution(str(r["source_series_id"]))
        )
        proved_li_op = Counter(
            str(r["kind"])
            for r in self.proved_rows
            if r["context"] == "operative" and not _is_act_or_constitution(str(r["source_series_id"]))
        )
        mech_act = Counter(
            str(r["kind"])
            for r in self.mech_rows
            if _is_act_or_constitution(str(r["source_series_id"]))
        )
        mech_li = Counter(
            str(r["kind"])
            for r in self.mech_rows
            if not _is_act_or_constitution(str(r["source_series_id"]))
        )

        t1_kinds = (
            "repealed_target_act",
            "dangling_external_ref",
            "repealed_target_provision",
            "repealed_internal_ref",
        )
        t1_sec = find_section("### Tier 1 —")
        if t1_sec:
            t1_expected_op = sum(int(proved_op_by_kind.get(k, 0)) for k in t1_kinds)
            t1_expected_tr = sum(int(proved_tr_by_kind.get(k, 0)) for k in t1_kinds)
            t1_expected_act = sum(proved_act_op[k] for k in t1_kinds)
            t1_expected_li = sum(proved_li_op[k] for k in t1_kinds)

            m_t1_head = re.search(r"`([\d,]+)`\s+Operative", t1_sec.splitlines()[0])
            if not m_t1_head:
                errors.append("Missing Tier 1 operative count in section heading")
            else:
                check_eq("Tier 1 heading operative count", _parse_int(m_t1_head.group(1)), t1_expected_op)

            t1_tables = _extract_markdown_tables(t1_sec)
            if not t1_tables:
                errors.append("Missing Tier 1 markdown table")
            else:
                found_t1: set[str] = set()
                saw_t1_subtotal = False
                for row in t1_tables[0][1:]:
                    if "Subtotal" in row[0]:
                        saw_t1_subtotal = True
                        check_eq("Tier 1 subtotal Principal Acts", _parse_int(row[1]), t1_expected_act)
                        check_eq("Tier 1 subtotal Legislative Instruments", _parse_int(row[2]), t1_expected_li)
                        check_eq("Tier 1 subtotal Total Operative", _parse_int(row[3]), t1_expected_op)
                        check_eq("Tier 1 subtotal Transitional", _parse_int(row[4]), t1_expected_tr)
                    else:
                        m_kind = re.search(r"`([a-z_]+)`", row[0])
                        if m_kind:
                            k = m_kind.group(1)
                            found_t1.add(k)
                            check_eq(f"Tier 1 {k} Principal Acts", _parse_int(row[1]), proved_act_op[k])
                            check_eq(f"Tier 1 {k} Legislative Instruments", _parse_int(row[2]), proved_li_op[k])
                            check_eq(f"Tier 1 {k} Total Operative", _parse_int(row[3]), int(proved_op_by_kind.get(k, 0)))
                            check_eq(f"Tier 1 {k} Transitional", _parse_int(row[4]), int(proved_tr_by_kind.get(k, 0)))
                if set(t1_kinds) != found_t1:
                    errors.append(f"Tier 1 table kinds {sorted(found_t1)} != {sorted(t1_kinds)}")
                if not saw_t1_subtotal:
                    errors.append("Missing Tier 1 Subtotal row")

        t1b_kinds = (
            "phantom_imported_definition",
            "circular_definition",
            "unsatisfiable_numeric_interval",
            "numeric_boundary_overlap",
            "numeric_boundary_gap",
        )
        t1b_sec = find_section("### Tier 1B —")
        if t1b_sec:
            proved_families = by_family["proved"]
            assert isinstance(proved_families, dict)
            expected_logic_total = int(proved_families.get("logic", 0))
            m_t1b_head = re.search(r"`([\d,]+)`\s+Theorems", t1b_sec.splitlines()[0])
            if not m_t1b_head:
                errors.append("Missing Tier 1B theorem count in section heading")
            else:
                check_eq("Tier 1B heading theorem count", _parse_int(m_t1b_head.group(1)), expected_logic_total)

            t1b_tables = _extract_markdown_tables(t1b_sec)
            if not t1b_tables:
                errors.append("Missing Tier 1B markdown table")
            else:
                found_t1b: set[str] = set()
                for row in t1b_tables[0][1:]:
                    m_kind = re.search(r"`([a-z_]+)`", row[0])
                    if not m_kind:
                        continue
                    k = m_kind.group(1)
                    found_t1b.add(k)
                    act_val = _parse_int(row[1])
                    li_val = _parse_int(row[2])
                    tr_val = _parse_int(row[3])
                    check_eq(f"Tier 1B {k} Principal Acts (Op.)", act_val, proved_act_op[k])
                    check_eq(f"Tier 1B {k} Legislative Instruments (Op.)", li_val, proved_li_op[k])
                    check_eq(f"Tier 1B {k} Operative sum", act_val + li_val, int(proved_op_by_kind.get(k, 0)))
                    check_eq(f"Tier 1B {k} Transitional", tr_val, int(proved_tr_by_kind.get(k, 0)))
                    m_defs_note = re.search(r"across all ([\d,]+) definitions", row[4])
                    if m_defs_note:
                        check_eq(
                            f"Tier 1B {k} prose definitions_extracted",
                            _parse_int(m_defs_note.group(1)),
                            corpus["definitions_extracted"],
                        )
                    m_laws_note = re.search(r"across all ([\d,]+) laws", row[4])
                    if m_laws_note:
                        check_eq(
                            f"Tier 1B {k} prose in_force_compilations_parsed",
                            _parse_int(m_laws_note.group(1)),
                            corpus["in_force_compilations_parsed"],
                        )
                if set(t1b_kinds) != found_t1b:
                    errors.append(f"Tier 1B table kinds {sorted(found_t1b)} != {sorted(t1b_kinds)}")

        t2_kinds = (
            "outdated_short_title_ref",
            "unincorporated_commenced_amendments",
            "duplicate_definition_in_scope",
            "opc_misdescribed_amendment_unincorporated",
            "opc_misdescribed_amendment",
            "missing_dictionary_term",
        )
        t2_sec = find_section("### Tier 2 —")
        if t2_sec:
            m_t2_head = re.search(r"`([\d,]+)`\s+Total", t2_sec.splitlines()[0])
            if not m_t2_head:
                errors.append("Missing Tier 2 total count in section heading")
            else:
                check_eq("Tier 2 heading total", _parse_int(m_t2_head.group(1)), totals["mechanical"])

            t2_tables = _extract_markdown_tables(t2_sec)
            if not t2_tables:
                errors.append("Missing Tier 2 markdown table")
            else:
                found_t2: set[str] = set()
                saw_t2_subtotal = False
                for row in t2_tables[0][1:]:
                    if "Subtotal" in row[0]:
                        saw_t2_subtotal = True
                        check_eq("Tier 2 subtotal Principal Acts", _parse_int(row[1]), sum(mech_act.values()))
                        check_eq("Tier 2 subtotal Legislative Instruments", _parse_int(row[2]), sum(mech_li.values()))
                        check_eq("Tier 2 subtotal Total", _parse_int(row[3]), totals["mechanical"])
                    else:
                        m_kind = re.search(r"`([a-z_]+)`", row[0])
                        if m_kind:
                            k = m_kind.group(1)
                            found_t2.add(k)
                            check_eq(f"Tier 2 {k} Principal Acts", _parse_int(row[1]), mech_act[k])
                            check_eq(f"Tier 2 {k} Legislative Instruments", _parse_int(row[2]), mech_li[k])
                            check_eq(f"Tier 2 {k} Total", _parse_int(row[3]), int(mech_by_kind.get(k, 0)))
                if set(t2_kinds) != found_t2:
                    errors.append(f"Tier 2 table kinds {sorted(found_t2)} != {sorted(t2_kinds)}")
                if not saw_t2_subtotal:
                    errors.append("Missing Tier 2 Subtotal row")

        t3_kinds = ("dangling_internal_ref", "duplicate_sibling_number")
        t3_sec = find_section("### Tier 3 —")
        if t3_sec:
            m_t3_tot = re.search(r"`([\d,]+)`\s+total proved rows", t3_sec)
            if m_t3_tot:
                check_eq("Tier 3 intro total proved rows", _parse_int(m_t3_tot.group(1)), totals["proved"])
            t3_tables = _extract_markdown_tables(t3_sec)
            if not t3_tables:
                errors.append("Missing Tier 3 markdown table")
            else:
                found_t3: set[str] = set()
                for row in t3_tables[0][1:]:
                    m_kind = re.search(r"`([a-z_]+)`", row[0])
                    if not m_kind:
                        continue
                    k = m_kind.group(1)
                    found_t3.add(k)
                    act_val = _parse_int(row[1])
                    li_val = _parse_int(row[2])
                    tr_val = _parse_int(row[3])
                    check_eq(f"Tier 3 {k} Principal Acts (Op.)", act_val, proved_act_op[k])
                    check_eq(f"Tier 3 {k} Legislative Instruments (Op.)", li_val, proved_li_op[k])
                    check_eq(f"Tier 3 {k} Operative sum", act_val + li_val, int(proved_op_by_kind.get(k, 0)))
                    check_eq(f"Tier 3 {k} Transitional", tr_val, int(proved_tr_by_kind.get(k, 0)))
                if set(t3_kinds) != found_t3:
                    errors.append(f"Tier 3 table kinds {sorted(found_t3)} != {sorted(t3_kinds)}")

        haz_sec = find_section("### Interpretation Hazards")
        if haz_sec:
            m_haz_head = re.search(r"\(`([\d,]+)`", haz_sec.splitlines()[0])
            if not m_haz_head:
                errors.append("Missing hazard count in Interpretation Hazards heading")
            else:
                check_eq("Interpretation Hazards heading total", _parse_int(m_haz_head.group(1)), haz_summary["total"])

            haz_tables = _extract_markdown_tables(haz_sec)
            if not haz_tables:
                errors.append("Missing Interpretation Hazards markdown table")
            else:
                haz_ctx = haz_summary["by_context"]
                haz_quals = haz_summary["by_changed_qualifier"]
                assert isinstance(haz_ctx, dict)
                assert isinstance(haz_quals, dict)
                checked_haz_rows: set[str] = set()
                for row in haz_tables[0][1:]:
                    label_low = row[0].lower()
                    val_str = row[1]
                    if "auslaw.hazards" in label_low or label_low.startswith("hazards"):
                        checked_haz_rows.add("total")
                        check_eq("Hazards table total", _parse_int(val_str), haz_summary["total"])
                    elif "instruments affected" in label_low:
                        checked_haz_rows.add("instruments")
                        check_eq("Hazards table instruments_affected", _parse_int(val_str), haz_summary["instruments_affected"])
                    elif "operative" in label_low and "transitional" in label_low:
                        checked_haz_rows.add("context")
                        parts = [_parse_int(p) for p in val_str.split("/")]
                        check_eq(
                            "Hazards table operative / transitional",
                            parts,
                            [int(haz_ctx.get("operative", 0)), int(haz_ctx.get("transitional", 0))],
                        )
                    elif "`means`" in label_low and "`includes`" in label_low and "`excludes`" in label_low:
                        checked_haz_rows.add("qualifiers")
                        parts = [_parse_int(p) for p in val_str.split("/")]
                        check_eq(
                            "Hazards table means / includes / excludes",
                            parts,
                            [
                                int(haz_quals.get("means", 0)),
                                int(haz_quals.get("includes", 0)),
                                int(haz_quals.get("excludes", 0)),
                            ],
                        )
                for req in ("total", "instruments", "context", "qualifiers"):
                    if req not in checked_haz_rows:
                        errors.append(f"Missing {req!r} row in Interpretation Hazards table")

            haz_by_title = Counter(str(r["source_act_title"]) for r in self.hazard_rows)
            for line in haz_sec.splitlines():
                if line.startswith("Most affected:"):
                    for m_top in re.finditer(r"\*([^*]+)\*\s*\(([\d,]+)\)", line):
                        act_title, cnt_str = m_top.group(1), m_top.group(2)
                        check_eq(
                            f"Hazards Most affected ({act_title})",
                            _parse_int(cnt_str),
                            haz_by_title[act_title],
                        )

        top_t1_sec = find_section("## Most Affected In-Force Laws")
        if top_t1_sec:
            t1_by_series = Counter(
                str(r["source_series_id"])
                for r in self.proved_rows
                if r["context"] == "operative" and str(r["kind"]) in t1_kinds
            )
            top_tables = _extract_markdown_tables(top_t1_sec)
            if top_tables:
                for row in top_tables[0][1:]:
                    m_sid = re.search(r"`([CF][0-9]{4}[A-Z][0-9A-Za-z]+)`", row[2])
                    if m_sid:
                        sid = m_sid.group(1)
                        check_eq(f"Most Affected Tier 1 ({sid})", _parse_int(row[3]), t1_by_series[sid])

        m_mermaid = re.search(r"```mermaid\n([\s\S]*?)```", readme)
        if m_mermaid:
            m_txt = m_mermaid.group(1)
            mermaid_checks = [
                (r"([\d,]+)\s+Series", "Mermaid indexed_series_total", corpus["indexed_series_total"]),
                (r"([\d,]+)\s+Compilations", "Mermaid in_force_compilations_parsed", corpus["in_force_compilations_parsed"]),
                (r"([\d,]+)\s+Active Nodes", "Mermaid active_provisions", corpus["active_provisions"]),
                (r"([\d,]+)\s+Edges", "Mermaid resolved_citations_checked", corpus["resolved_citations_checked"]),
                (r"([\d,]+)\s+Parser Gaps Filtered", "Mermaid parser_coverage_gaps_filtered", corpus["parser_coverage_gaps_filtered"]),
                (r"([\d,]+)\s+Theorems", "Mermaid zero_axiom_theorems_total", ver["zero_axiom_theorems_total"]),
            ]
            for pat, label, expected_val in mermaid_checks:
                mm = re.search(pat, m_txt)
                if mm:
                    check_eq(label, _parse_int(mm.group(1)), expected_val)

        proved_by_thm = {str(r["lean_theorem"]): r for r in self.proved_rows}
        hazard_by_thm = {str(r["lean_theorem"]): r for r in self.hazard_rows}

        quoted_proof_thms = re.findall(r"AusLaw\.Proofs\.[A-Za-z0-9_]+\.[A-Za-z0-9_]+", readme)
        quoted_hazard_thms = re.findall(r"AusLaw\.Hazards\.[A-Za-z0-9_]+\.[A-Za-z0-9_]+", readme)
        if not quoted_proof_thms:
            errors.append("Expected at least one quoted AusLaw.Proofs.* theorem in README.md")
        if not quoted_hazard_thms:
            errors.append("Expected at least one quoted AusLaw.Hazards.* theorem in README.md")

        for line_no, line in enumerate(readme.splitlines(), start=1):
            line_comps = re.findall(
                r"https://www\.legislation\.gov\.au/([CF][0-9]{4}[A-Z][0-9A-Za-z]+)",
                line,
            )
            for thm in re.findall(r"AusLaw\.Proofs\.[A-Za-z0-9_]+\.[A-Za-z0-9_]+", line):
                row = proved_by_thm.get(thm)
                if row is None:
                    errors.append(f"README.md:{line_no} theorem {thm} missing from results/proved.jsonl")
                elif len(line_comps) == 1 and line_comps[0] != row["source_compilation_id"]:
                    errors.append(
                        f"README.md:{line_no} theorem {thm} compilation {line_comps[0]} != {row['source_compilation_id']}"
                    )
            for thm in re.findall(r"AusLaw\.Hazards\.[A-Za-z0-9_]+\.[A-Za-z0-9_]+", line):
                row = hazard_by_thm.get(thm)
                if row is None:
                    errors.append(f"README.md:{line_no} theorem {thm} missing from results/hazards.jsonl")
                elif len(line_comps) == 1 and line_comps[0] != row["source_compilation_id"]:
                    errors.append(
                        f"README.md:{line_no} theorem {thm} compilation {line_comps[0]} != {row['source_compilation_id']}"
                    )

        if errors:
            self.fail(f"README.md <-> results/ drift detected ({len(errors)} item(s)):\n" + "\n".join(errors))

    def test_public_doc_links_and_path_hygiene(self) -> None:
        link_docs = (
            REPO_ROOT / "README.md",
            REPO_ROOT / "docs" / "architecture.md",
            REPO_ROOT / "results" / "SCHEMA.md",
            REPO_ROOT / "AGENTS.md",
        )
        hygiene_docs = (
            REPO_ROOT / "README.md",
            REPO_ROOT / "docs" / "architecture.md",
            REPO_ROOT / "results" / "SCHEMA.md",
            REPO_ROOT / "CITATION.cff",
        )

        errors: list[str] = []
        root_resolved = REPO_ROOT.resolve()

        for doc_path in link_docs:
            self.assertTrue(doc_path.is_file(), f"Missing expected doc {doc_path}")
            text = doc_path.read_text(encoding="utf-8")
            for rel_target in _extract_relative_links(text):
                candidate = (
                    (REPO_ROOT / rel_target.lstrip("/")).resolve()
                    if rel_target.startswith("/")
                    else (doc_path.parent / rel_target).resolve()
                )
                if not candidate.is_relative_to(root_resolved) or not candidate.exists():
                    errors.append(f"{doc_path.relative_to(REPO_ROOT)}: broken relative link {rel_target!r}")

        forbidden_prefixes = ("/" + "Users/", "/" + "home/")
        for doc_path in hygiene_docs:
            self.assertTrue(doc_path.is_file(), f"Missing expected file {doc_path}")
            text = doc_path.read_text(encoding="utf-8")
            for line_no, line in enumerate(text.splitlines(), start=1):
                for prefix in forbidden_prefixes:
                    if prefix in line:
                        errors.append(
                            f"{doc_path.relative_to(REPO_ROOT)}:{line_no} contains local path prefix {prefix!r}"
                        )

        if errors:
            self.fail("Public doc link / path hygiene failures:\n" + "\n".join(errors))

    def test_explorer_bundles_and_csv_views_parity(self) -> None:
        readme_bytes = (REPO_ROOT / "README.md").stat().st_size
        self.assertLess(readme_bytes, 480_000, f"README.md too large for GitHub render limit: {readme_bytes}")

        for asset in ("index.html", "app.js", "styles.css", ".nojekyll"):
            self.assertTrue((REPO_ROOT / "docs" / asset).is_file(), f"Missing docs/{asset}")

        data_dir = REPO_ROOT / "docs" / "data"
        t1 = json.loads((data_dir / "tier1.json").read_text(encoding="utf-8"))
        t1_tr = json.loads((data_dir / "tier1_transitional.json").read_text(encoding="utf-8"))
        mech = json.loads((data_dir / "mechanical.json").read_text(encoding="utf-8"))
        haz = json.loads((data_dir / "hazards.json").read_text(encoding="utf-8"))
        t3 = json.loads((data_dir / "tier3.json").read_text(encoding="utf-8"))
        ex_sum = json.loads((data_dir / "summary.json").read_text(encoding="utf-8"))

        self.assertEqual(len(t1) + len(t1_tr) + len(t3), len(self.proved_rows))
        self.assertEqual(len(mech), len(self.mech_rows))
        self.assertEqual(len(haz), len(self.hazard_rows))
        self.assertEqual(ex_sum["explorer"]["hazards_total"], len(self.hazard_rows))
        self.assertEqual(ex_sum["explorer"]["tier2_mechanical_total"], len(self.mech_rows))

        views_dir = REPO_ROOT / "results" / "views"
        csv_files = sorted(views_dir.glob("*.csv"))
        self.assertGreaterEqual(len(csv_files), 7)
        for cf in csv_files:
            self.assertLess(cf.stat().st_size, 500_000, f"CSV view exceeds GitHub 512 KB viewer limit: {cf}")


if __name__ == "__main__":
    unittest.main()
