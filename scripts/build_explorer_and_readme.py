#!/usr/bin/env python3
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
from typing import Any

TIER1_KINDS = (
    "repealed_target_act",
    "dangling_external_ref",
    "repealed_target_provision",
    "repealed_internal_ref",
)
TIER1B_KINDS = (
    "phantom_imported_definition",
    "circular_definition",
    "unsatisfiable_numeric_interval",
    "numeric_boundary_overlap",
    "numeric_boundary_gap",
)
TIER3_KINDS = (
    "dangling_internal_ref",
    "duplicate_sibling_number",
)
EXPLORER_BASE = "https://l0cka.github.io/lean-aus-law/"
START_MARKER = "<!-- FULL_RESULTS_START -->"
END_MARKER = "<!-- FULL_RESULTS_END -->"

PROVED_VIEW_COLS = (
    "fault_id",
    "kind",
    "source_series_id",
    "source_act_title",
    "source_citation",
    "raw_reference_text",
    "target_act_title",
    "target_path",
    "evidence",
    "lean_theorem",
    "register_url",
)
MECH_VIEW_COLS = (
    "fault_id",
    "kind",
    "source_series_id",
    "source_act_title",
    "source_citation",
    "raw_reference_text",
    "evidence",
    "register_url",
)
HAZARD_VIEW_COLS = (
    "hazard_id",
    "context",
    "source_series_id",
    "source_act_title",
    "scope_path",
    "inherited_term",
    "inherited_scope_path",
    "inherited_definition_citation",
    "changed_term",
    "changed_qualifier",
    "changed_definition_citation",
    "usage_citation",
    "lean_theorem",
    "register_url",
)


def is_act_series(series_id: str) -> bool:
    return len(series_id) >= 6 and series_id[5] in ("A", "Q")


def extract_enactment_year(title: str, series_id: str) -> int:
    years = [
        int(y)
        for y in re.findall(r"\b(19\d\d|20[0-2]\d)\b", title or "")
        if 1900 <= int(y) <= 2026
    ]
    if years:
        return years[-1]
    match = re.match(r"^[CF](\d{4})", series_id or "")
    return int(match.group(1)) if match else 2000


def scope_kind_of(path: str) -> str:
    segs = [s for s in (path or "").replace("|", "/").split("/") if s]
    return segs[-2] if len(segs) >= 2 else "root"


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def md_escape(text: str, max_len: int | None = None) -> str:
    clean = re.sub(r"\s+", " ", (text or "").strip())
    if max_len is not None and len(clean) > max_len:
        clean = clean[: max_len - 1].rstrip() + "…"
    return clean.replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")


def write_json_compact(path: Path, payload: Any) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    path.write_text(raw, encoding="utf-8")
    return len(raw.encode("utf-8"))


def write_csv_chunked(
    views_dir: Path,
    base_name: str,
    rows: list[dict[str, Any]],
    columns: tuple[str, ...],
    max_bytes: int = 440_000,
) -> list[tuple[str, int, int]]:
    views_dir.mkdir(parents=True, exist_ok=True)
    header_line = ",".join(columns) + "\n"
    header_size = len(header_line.encode("utf-8"))

    chunks: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    current_size = header_size

    for row in rows:
        projected = [str(row.get(col) or "") for col in columns]
        est = sum(len(cell.encode("utf-8")) + 3 for cell in projected) + 4
        if current and current_size + est > max_bytes:
            chunks.append(current)
            current = []
            current_size = header_size
        current.append(row)
        current_size += est
    if current or not chunks:
        chunks.append(current)

    written: list[tuple[str, int, int]] = []
    for idx, chunk in enumerate(chunks, start=1):
        fname = f"{base_name}.csv" if len(chunks) == 1 else f"{base_name}_part{idx}.csv"
        fpath = views_dir / fname
        with fpath.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(columns)
            for row in chunk:
                writer.writerow([row.get(col) or "" for col in columns])
        written.append((fname, len(chunk), fpath.stat().st_size))
    return written


def pack_fault(row: dict[str, Any]) -> dict[str, Any]:
    sid = str(row["source_series_id"])
    act = str(row["source_act_title"])
    return {
        "id": row["fault_id"],
        "k": row["kind"],
        "f": row["family"],
        "ctx": row["context"],
        "sid": sid,
        "cid": row["source_compilation_id"],
        "act": act,
        "yr": extract_enactment_year(act, sid),
        "cit": row["source_citation"],
        "url": row["register_url"],
        "raw": row["raw_reference_text"],
        "txt": row["sentence_context"],
        "tact": row.get("target_act_title") or "",
        "tpath": row.get("target_path") or "",
        "ev": row["evidence"],
        "thm": row.get("lean_theorem") or "",
        "li": not is_act_series(sid),
    }


def pack_hazard(row: dict[str, Any]) -> dict[str, Any]:
    sid = str(row["source_series_id"])
    act = str(row["source_act_title"])
    sc = str(row["scope_path"])
    return {
        "id": row["hazard_id"],
        "ctx": row["context"],
        "sid": sid,
        "cid": row["source_compilation_id"],
        "act": act,
        "yr": extract_enactment_year(act, sid),
        "url": row["register_url"],
        "sc": sc,
        "sk": scope_kind_of(sc),
        "it": row["inherited_term"],
        "isc": row["inherited_scope_path"],
        "icit": row["inherited_definition_citation"],
        "itxt": row["inherited_definition_text"],
        "ct": row["changed_term"],
        "cq": row["changed_qualifier"],
        "ccit": row["changed_definition_citation"],
        "ctxt": row["changed_definition_text"],
        "ucit": row["usage_citation"],
        "utxt": row["usage_text"],
        "ev": row["evidence"],
        "thm": row["lean_theorem"],
        "li": not is_act_series(sid),
    }


def build_explorer_data(
    root_dir: Path,
    summary: dict[str, Any],
    proved_rows: list[dict[str, Any]],
    mech_rows: list[dict[str, Any]],
    hazard_rows: list[dict[str, Any]],
) -> dict[str, int]:
    data_dir = root_dir / "docs" / "data"
    t1_op = [
        pack_fault(r)
        for r in proved_rows
        if r["context"] == "operative" and r["kind"] in TIER1_KINDS
    ]
    t1b = [pack_fault(r) for r in proved_rows if r["kind"] in TIER1B_KINDS]
    t1_tr = [
        pack_fault(r)
        for r in proved_rows
        if r["context"] == "transitional" and r["kind"] in TIER1_KINDS
    ]
    mech_packed = [pack_fault(r) for r in mech_rows]
    haz_packed = [pack_hazard(r) for r in hazard_rows]
    t3_packed = [pack_fault(r) for r in proved_rows if r["kind"] in TIER3_KINDS]

    t1_counts_by_sid: Counter[str] = Counter()
    t1_title_by_sid: dict[str, str] = {}
    t1_acts = 0
    t1_lis = 0
    for r in t1_op:
        t1_counts_by_sid[r["sid"]] += 1
        t1_title_by_sid[r["sid"]] = r["act"]
        if r["li"]:
            t1_lis += 1
        else:
            t1_acts += 1

    explorer_summary = dict(summary)
    explorer_summary["explorer"] = {
        "tier1_operative_total": len(t1_op),
        "tier1_operative_acts": t1_acts,
        "tier1_operative_instruments": t1_lis,
        "tier1_transitional_total": len(t1_tr),
        "tier1b_logic_total": len(t1b),
        "tier2_mechanical_total": len(mech_packed),
        "hazards_total": len(haz_packed),
        "tier3_total": len(t3_packed),
        "top_tier1_laws": [
            {"sid": sid, "act": t1_title_by_sid[sid], "count": cnt}
            for sid, cnt in t1_counts_by_sid.most_common(12)
        ],
    }

    sizes = {
        "summary.json": write_json_compact(data_dir / "summary.json", explorer_summary),
        "tier1.json": write_json_compact(data_dir / "tier1.json", t1_op + t1b),
        "tier1_transitional.json": write_json_compact(data_dir / "tier1_transitional.json", t1_tr),
        "mechanical.json": write_json_compact(data_dir / "mechanical.json", mech_packed),
        "hazards.json": write_json_compact(data_dir / "hazards.json", haz_packed),
        "tier3.json": write_json_compact(data_dir / "tier3.json", t3_packed),
    }
    return sizes


def build_csv_views(
    root_dir: Path,
    proved_rows: list[dict[str, Any]],
    mech_rows: list[dict[str, Any]],
    hazard_rows: list[dict[str, Any]],
) -> list[tuple[str, str, int, int]]:
    views_dir = root_dir / "results" / "views"
    if views_dir.exists():
        for existing in views_dir.glob("*.csv"):
            existing.unlink()

    t1_op_acts = [
        r
        for r in proved_rows
        if r["context"] == "operative"
        and r["kind"] in TIER1_KINDS
        and is_act_series(str(r["source_series_id"]))
    ]
    t1_op_lis = [
        r
        for r in proved_rows
        if r["context"] == "operative"
        and r["kind"] in TIER1_KINDS
        and not is_act_series(str(r["source_series_id"]))
    ]
    t1b_rows = [r for r in proved_rows if r["kind"] in TIER1B_KINDS]
    t2_md = [
        r
        for r in mech_rows
        if r["kind"] in ("opc_misdescribed_amendment_unincorporated", "opc_misdescribed_amendment")
    ]
    t2_uninc_defs = [
        r
        for r in mech_rows
        if r["kind"]
        in (
            "unincorporated_commenced_amendments",
            "duplicate_definition_in_scope",
            "missing_dictionary_term",
        )
    ]
    t2_titles = [r for r in mech_rows if r["kind"] == "outdated_short_title_ref"]

    specs = [
        ("Tier 1 Live Cross-Ref Faults — Principal Acts (Operative)", "tier1_operative_acts", t1_op_acts, PROVED_VIEW_COLS),
        ("Tier 1 Live Cross-Ref Faults — Legislative Instruments (Operative)", "tier1_operative_instruments", t1_op_lis, PROVED_VIEW_COLS),
        ("Tier 1B Formal Logic Proofs (Phantom Defs & Boundary Gaps)", "tier1b_logic", t1b_rows, PROVED_VIEW_COLS),
        ("Tier 2 Official OPC Misdescribed Amendments ((md) & (md not incorp))", "tier2_opc_misdescribed", t2_md, MECH_VIEW_COLS),
        ("Tier 2 Unincorporated Amendments & Definition Scope Faults", "tier2_unincorporated_and_defs", t2_uninc_defs, MECH_VIEW_COLS),
        ("Tier 2 Outdated Short-Title Citations", "tier2_outdated_titles", t2_titles, MECH_VIEW_COLS),
        ("Scoped Definition Binding Hazards (All Kernel-Proved Sites)", "hazards", hazard_rows, HAZARD_VIEW_COLS),
    ]

    manifest: list[tuple[str, str, int, int]] = []
    for label, base_name, rows, cols in specs:
        chunks = write_csv_chunked(views_dir, base_name, rows, cols)
        for idx, (fname, count, nbytes) in enumerate(chunks, start=1):
            part_label = label if len(chunks) == 1 else f"{label} (Part {idx}/{len(chunks)})"
            manifest.append((part_label, fname, count, nbytes))
    return manifest


def build_readme_full_results_block(
    proved_rows: list[dict[str, Any]],
    mech_rows: list[dict[str, Any]],
    hazard_rows: list[dict[str, Any]],
    csv_manifest: list[tuple[str, str, int, int]],
) -> str:
    lines: list[str] = [
        START_MARKER,
        "## Browse All Results (Interactive Explorer & Expandable Tables)",
        "",
        f"GitHub caps rendered Markdown and built-in CSV previews at 512 KB, whereas the full machine-verified dataset spans **14,395 rows** (`11.6 MB` across [`results/`](results/SCHEMA.md)). You can explore every row in two ways:",
        "",
        f"1. **[Launch the Interactive Statutory Explorer]({EXPLORER_BASE})** — Instant full-text search, filter pills, clickable Top-Law bar charts, side-by-side lexical vs read-in hazard comparisons, verbatim statutory excerpts, copyable Lean 4 theorem names, and CSV export across all `14,395` rows (served from [`docs/`](docs/index.html) via GitHub Pages).",
        "2. **GitHub-native searchable CSV views** (each split under 500 KB so GitHub renders an interactive searchable table right in your browser) and **complete collapsible tables** below.",
        "",
        "### GitHub-Searchable CSV Tables (`< 500 KB` Each)",
        "",
        "| Dataset Slice | Rows | Size | Interactive GitHub Table |",
        "| :--- | ---: | ---: | :--- |",
    ]
    for label, fname, count, nbytes in csv_manifest:
        kb = max(1, round(nbytes / 1024))
        lines.append(f"| {label} | **{count:,}** | {kb} KB | [`results/views/{fname}`](results/views/{fname}) |")

    t1b_rows = sorted(
        [r for r in proved_rows if r["kind"] in TIER1B_KINDS],
        key=lambda r: (0 if r["kind"] == "phantom_imported_definition" else 1, r["source_act_title"], r["source_citation"]),
    )
    lines += [
        "",
        "<details>",
        f"<summary><strong>Complete Table — All {len(t1b_rows)} Tier 1B Formal Logic Proofs (19 Phantom Imported Definitions + 2 Boundary Gaps)</strong></summary>",
        "",
        "| # | Kind | Source Provision | Defect & Verbatim Reference | Lean 4 Theorem (`axioms = []`) | Register |",
        "|---:|:---|:---|:---|:---|:---|",
    ]
    for idx, r in enumerate(t1b_rows, start=1):
        cit = md_escape(r["source_citation"], 85)
        ev = md_escape(f"{r['raw_reference_text']} — {r['evidence']}", 150)
        thm = r["lean_theorem"]
        cid = r["source_compilation_id"]
        url = r["register_url"]
        lines.append(f"| {idx} | `{r['kind']}` | {cit} | {ev} | `{thm}` | [{cid}]({url}) |")
    lines += ["", "</details>"]

    md_uninc = sorted(
        [r for r in mech_rows if r["kind"] == "opc_misdescribed_amendment_unincorporated"],
        key=lambda r: (r["source_act_title"], r["source_citation"]),
    )
    md_inc = sorted(
        [r for r in mech_rows if r["kind"] == "opc_misdescribed_amendment"],
        key=lambda r: (r["source_act_title"], r["source_citation"]),
    )
    lines += [
        "",
        "<details>",
        f"<summary><strong>Complete Table — All {len(md_uninc) + len(md_inc)} Official OPC Misdescribed Amendments ({len(md_uninc)} Unincorporable + {len(md_inc)} Editorial Patches)</strong></summary>",
        "",
        "| # | Kind | Provision | Official OPC Endnote 4 Record | Register |",
        "|---:|:---|:---|:---|:---|",
    ]
    for idx, r in enumerate(md_uninc + md_inc, start=1):
        tag = "`(md not incorp)`" if r["kind"] == "opc_misdescribed_amendment_unincorporated" else "`(md)`"
        cit = md_escape(r["source_citation"], 85)
        raw = md_escape(r["raw_reference_text"], 140)
        cid = r["source_compilation_id"]
        url = r["register_url"]
        lines.append(f"| {idx} | {tag} | {cit} | {raw} | [{cid}]({url}) |")
    lines += ["", "</details>"]

    uninc_rows = sorted(
        [r for r in mech_rows if r["kind"] == "unincorporated_commenced_amendments"],
        key=lambda r: (r["source_act_title"], r["source_series_id"]),
    )
    lines += [
        "",
        "<details>",
        f"<summary><strong>Complete Table — All {len(uninc_rows)} In-Force Laws with Unincorporated Commenced Amendments (as at 2026-12-09)</strong></summary>",
        "",
        "| # | In-Force Act or Legislative Instrument | Series | Type | Compilation |",
        "|---:|:---|:---|:---|:---|",
    ]
    for idx, r in enumerate(uninc_rows, start=1):
        sid = r["source_series_id"]
        kind_lbl = "Act" if is_act_series(sid) else "LI"
        title = md_escape(r["source_act_title"], 90)
        cid = r["source_compilation_id"]
        url = r["register_url"]
        lines.append(f"| {idx} | *{title}* | `{sid}` | {kind_lbl} | [{cid}]({url}) |")
    lines += ["", "</details>"]

    t1_by_sid: dict[str, Counter[str]] = defaultdict(Counter)
    t1_meta: dict[str, tuple[str, str, str]] = {}
    for r in proved_rows:
        if r["context"] != "operative" or r["kind"] not in TIER1_KINDS:
            continue
        sid = str(r["source_series_id"])
        t1_by_sid[sid][str(r["kind"])] += 1
        t1_meta[sid] = (str(r["source_act_title"]), str(r["source_compilation_id"]), str(r["register_url"]))

    t1_ranked = sorted(
        t1_by_sid.items(),
        key=lambda kv: (-sum(kv[1].values()), t1_meta[kv[0]][0]),
    )
    lines += [
        "",
        "<details>",
        f"<summary><strong>Complete Per-Law Index — All {len(t1_ranked)} In-Force Laws with Tier 1 Live Cross-Reference Faults (1,286 Operative Total)</strong></summary>",
        "",
        "| Rank | In-Force Law | Series | Rep. Act | Miss. Ext. | Rep. Ext. | Rep. Int. | Total | Explore |",
        "|---:|:---|:---|---:|---:|---:|---:|---:|:---|",
    ]
    for rank, (sid, counts) in enumerate(t1_ranked, start=1):
        title, cid, url = t1_meta[sid]
        tot = sum(counts.values())
        exp_url = f"{EXPLORER_BASE}#tier1?q={sid}"
        lines.append(
            f"| {rank} | *{md_escape(title, 78)}* | `{sid}` | "
            f"{counts['repealed_target_act']} | {counts['dangling_external_ref']} | "
            f"{counts['repealed_target_provision']} | {counts['repealed_internal_ref']} | "
            f"**{tot}** | [Filter]({exp_url}) · [{cid}]({url}) |"
        )
    lines += ["", "</details>"]

    haz_by_sid: dict[str, Counter[str]] = defaultdict(Counter)
    haz_meta: dict[str, tuple[str, str, str]] = {}
    for r in hazard_rows:
        sid = str(r["source_series_id"])
        haz_by_sid[sid][str(r["changed_qualifier"])] += 1
        haz_meta[sid] = (str(r["source_act_title"]), str(r["source_compilation_id"]), str(r["register_url"]))

    haz_ranked = sorted(
        haz_by_sid.items(),
        key=lambda kv: (-sum(kv[1].values()), haz_meta[kv[0]][0]),
    )
    lines += [
        "",
        "<details>",
        f"<summary><strong>Complete Per-Law Index — All {len(haz_ranked)} Laws with Kernel-Proved Scoped Definition Binding Hazards ({len(hazard_rows)} Sites)</strong></summary>",
        "",
        "| Rank | In-Force Law | Series | `means` | `includes` | `excludes` | Other | Total | Explore |",
        "|---:|:---|:---|---:|---:|---:|---:|---:|:---|",
    ]
    for rank, (sid, counts) in enumerate(haz_ranked, start=1):
        title, cid, url = haz_meta[sid]
        tot = sum(counts.values())
        other = tot - counts["means"] - counts["includes"] - counts["excludes"]
        exp_url = f"{EXPLORER_BASE}#hazards?q={sid}"
        lines.append(
            f"| {rank} | *{md_escape(title, 78)}* | `{sid}` | "
            f"{counts['means']} | {counts['includes']} | {counts['excludes']} | "
            f"{other} | **{tot}** | [Filter]({exp_url}) · [{cid}]({url}) |"
        )
    lines += ["", "</details>", END_MARKER]
    return "\n".join(lines)


def update_readme(root_dir: Path, block: str) -> int:
    readme_path = root_dir / "README.md"
    text = readme_path.read_text(encoding="utf-8")
    if START_MARKER in text and END_MARKER in text:
        pattern = re.compile(
            re.escape(START_MARKER) + r"[\s\S]*?" + re.escape(END_MARKER),
            re.MULTILINE,
        )
        updated = pattern.sub(lambda _: block, text, count=1)
    else:
        anchor = "\n---\n\n## Pipeline Architecture"
        if anchor not in text:
            raise SystemExit("Could not locate insertion anchor in README.md")
        updated = text.replace(anchor, "\n---\n\n" + block + anchor, 1)
    readme_path.write_text(updated, encoding="utf-8")
    return len(updated.encode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--skip-readme", action="store_true")
    args = parser.parse_args()

    root_dir = Path(args.root).resolve()
    summary = json.loads((root_dir / "results" / "summary.json").read_text(encoding="utf-8"))
    proved_rows = load_jsonl(root_dir / "results" / "proved.jsonl")
    mech_rows = load_jsonl(root_dir / "results" / "mechanical.jsonl")
    hazard_rows = load_jsonl(root_dir / "results" / "hazards.jsonl")

    json_sizes = build_explorer_data(root_dir, summary, proved_rows, mech_rows, hazard_rows)
    csv_manifest = build_csv_views(root_dir, proved_rows, mech_rows, hazard_rows)

    print("[explorer-data]")
    for name, nbytes in json_sizes.items():
        print(f"  docs/data/{name}: {nbytes:,} bytes ({nbytes / 1024:.1f} KB)")
    print("[csv-views]")
    for _, fname, cnt, nbytes in csv_manifest:
        print(f"  results/views/{fname}: {cnt:,} rows, {nbytes:,} bytes ({nbytes / 1024:.1f} KB)")

    if not args.skip_readme:
        block = build_readme_full_results_block(proved_rows, mech_rows, hazard_rows, csv_manifest)
        readme_bytes = update_readme(root_dir, block)
        print(f"[readme] README.md updated: {readme_bytes:,} bytes ({readme_bytes / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
