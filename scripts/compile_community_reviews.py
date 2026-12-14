#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
from typing import Any

SCHEMA_VERSION = 1

FAULT_VERDICTS = frozenset({"confirmed_fault", "false_positive", "benign_contextual", "unsure"})
HAZARD_VERDICTS = frozenset({"real_lexical", "real_read_in", "real_nothing_turns", "not_real", "unsure"})

POSITIVE_VERDICTS = frozenset({"confirmed_fault", "real_lexical", "real_read_in", "real_nothing_turns"})
NEGATIVE_VERDICTS = frozenset({"false_positive", "not_real"})

FAULT_FP_REASONS = frozenset(
    {
        "non_opc_formatting",
        "heading_or_note_match",
        "wrong_target_resolution",
        "amendment_already_in_force",
        "transitional_misclassified",
        "other",
    }
)
HAZARD_FP_REASONS = frozenset(
    {
        "ordinary_sense",
        "longer_term_substring",
        "wrong_scope_limit",
        "anaphoric_shorthand",
        "heading_match",
        "other",
    }
)

REJECTED_LABELS = frozenset({"spam", "invalid"})
DISCLAIMER = (
    "Community review signals are crowdsourced, non-authoritative, "
    "do not constitute legal advice, and do not modify Lean 4 kernel outputs."
)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s:
            rows.append(json.loads(s))
    return rows


def index_corpus_records(results_dir: Path) -> tuple[str, dict[str, dict[str, str]]]:
    summary = json.loads((results_dir / "summary.json").read_text(encoding="utf-8"))
    snapshot_date = str(summary["snapshot_date"])
    index: dict[str, dict[str, str]] = {}
    for dataset, filename, id_col in (
        ("proved", "proved.jsonl", "fault_id"),
        ("mechanical", "mechanical.jsonl", "fault_id"),
        ("hazards", "hazards.jsonl", "hazard_id"),
    ):
        for row in load_jsonl(results_dir / filename):
            rid = str(row.get(id_col, "")).strip()
            if rid:
                index[rid] = {
                    "dataset": dataset,
                    "series_id": str(row.get("source_series_id", "")),
                    "title": str(row.get("source_act_title", "")),
                    "kind": str(row.get("kind", "")),
                }
    return snapshot_date, index


def parse_issue_form_body(body: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {}
    current_key: str | None = None
    for raw_line in (body or "").replace("\r\n", "\n").splitlines():
        m = re.match(r"^###\s+(.+?)\s*$", raw_line)
        if m:
            current_key = m.group(1).strip().lower()
            sections[current_key] = []
        elif current_key is not None:
            sections[current_key].append(raw_line)
    out: dict[str, str] = {}
    for k, lines in sections.items():
        val = "\n".join(lines).strip()
        if val == "_No response_":
            val = ""
        out[k] = val
    return out


def normalize_fp_reason(raw: Any) -> str | None:
    if raw is None:
        return None
    val = str(raw).strip()
    if not val or val.lower() in ("none", "_no response_", "n/a", "null"):
        return None
    return val


def validate_review(
    candidate: dict[str, Any],
    snapshot_date: str,
    record_index: dict[str, dict[str, str]],
) -> tuple[dict[str, Any] | None, str | None]:
    if int(candidate.get("schema_version", 0)) != SCHEMA_VERSION:
        return None, "unsupported_schema_version"
    snap = str(candidate.get("snapshot_date", "")).strip()
    if snap != snapshot_date:
        return None, f"snapshot_mismatch:{snap}"
    rid = str(candidate.get("record_id", "")).strip()
    meta = record_index.get(rid)
    if meta is None:
        return None, f"unknown_record_id:{rid}"
    dataset = str(candidate.get("dataset", "")).strip()
    if dataset != meta["dataset"]:
        return None, f"dataset_mismatch:{dataset}!={meta['dataset']}"
    verdict = str(candidate.get("verdict", "")).strip()
    allowed_verdicts = HAZARD_VERDICTS if dataset == "hazards" else FAULT_VERDICTS
    if verdict not in allowed_verdicts:
        return None, f"invalid_verdict:{verdict}"

    fp_reason = normalize_fp_reason(candidate.get("fp_reason"))
    if verdict in NEGATIVE_VERDICTS:
        if fp_reason is not None:
            allowed_fp = HAZARD_FP_REASONS if dataset == "hazards" else FAULT_FP_REASONS
            if fp_reason not in allowed_fp:
                return None, f"invalid_fp_reason:{fp_reason}"
    else:
        fp_reason = None

    submitter = str(candidate.get("submitter", "")).strip()
    if not submitter:
        return None, "missing_submitter"
    source_ref = str(candidate.get("source_ref", "")).strip()
    if not source_ref:
        return None, "missing_source_ref"
    submitted_at = str(candidate.get("submitted_at", "")).strip() or f"{snapshot_date}T00:00:00Z"
    rationale = re.sub(r"\s+", " ", str(candidate.get("rationale", "") or "").strip())[:1000]

    return (
        {
            "schema_version": SCHEMA_VERSION,
            "snapshot_date": snapshot_date,
            "record_id": rid,
            "dataset": dataset,
            "verdict": verdict,
            "fp_reason": fp_reason,
            "checked_register_source": bool(candidate.get("checked_register_source", False)),
            "rationale": rationale,
            "submitter": submitter,
            "source_ref": source_ref,
            "submitted_at": submitted_at,
        },
        None,
    )


def extract_issue_candidates(
    issues_json_path: Path | None,
    require_label: str | None,
) -> list[dict[str, Any]]:
    if issues_json_path is None or not issues_json_path.is_file():
        return []
    raw_issues = json.loads(issues_json_path.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for issue in raw_issues:
        if "pull_request" in issue:
            continue
        labels = {
            str(lb.get("name", lb) if isinstance(lb, dict) else lb).strip().lower()
            for lb in issue.get("labels", [])
        }
        if "community-review" not in labels:
            continue
        if labels & REJECTED_LABELS:
            continue
        if require_label and require_label.lower() not in labels:
            continue

        sec = parse_issue_form_body(str(issue.get("body", "")))
        ack_txt = sec.get("public & non-authoritative acknowledgement", "")
        if ack_txt and "[x]" not in ack_txt.lower():
            continue
        src_txt = sec.get("source compilation verification", "")
        checked_src = "[x]" in src_txt.lower()
        user_obj = issue.get("user") or issue.get("author") or {}
        login = str(user_obj.get("login", "")).strip()
        num = issue.get("number")
        ts = str(issue.get("updated_at") or issue.get("created_at") or "").strip()

        out.append(
            {
                "schema_version": SCHEMA_VERSION,
                "snapshot_date": sec.get("snapshot date", ""),
                "record_id": sec.get("record id", ""),
                "dataset": sec.get("dataset", ""),
                "verdict": sec.get("verification verdict", ""),
                "fp_reason": sec.get("false-positive category (optional)", ""),
                "checked_register_source": checked_src,
                "rationale": sec.get("brief rationale / citation note (optional)", ""),
                "submitter": f"github:{login}" if login else "",
                "source_ref": f"issue#{num}",
                "submitted_at": ts,
            }
        )
    return out


def extract_submission_file_candidates(submissions_dir: Path) -> list[dict[str, Any]]:
    if not submissions_dir.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for path in sorted(submissions_dir.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        env_schema = int(payload.get("schema_version", 0))
        env_snap = str(payload.get("snapshot_date", "")).strip()
        env_ts = str(payload.get("exported_at", "")).strip()
        env_sub = str(payload.get("submitter_note", "")).strip()
        default_sub = f"batch:{env_sub or path.stem}"
        for item in payload.get("reviews", []):
            out.append(
                {
                    "schema_version": int(item.get("schema_version", env_schema)),
                    "snapshot_date": str(item.get("snapshot_date", env_snap)).strip(),
                    "record_id": item.get("record_id", ""),
                    "dataset": item.get("dataset", ""),
                    "verdict": item.get("verdict", ""),
                    "fp_reason": item.get("fp_reason"),
                    "checked_register_source": bool(item.get("checked_register_source", False)),
                    "rationale": item.get("rationale", ""),
                    "submitter": str(item.get("submitter") or default_sub).strip(),
                    "source_ref": f"batch:{path.name}",
                    "submitted_at": str(item.get("submitted_at") or env_ts).strip(),
                }
            )
    return out


def load_maintainer_audits(
    path: Path,
    snapshot_date: str,
    record_index: dict[str, dict[str, str]],
) -> dict[str, dict[str, Any]]:
    audits: dict[str, dict[str, Any]] = {}
    for row in load_jsonl(path):
        rid = str(row.get("record_id", "")).strip()
        if rid not in record_index:
            continue
        if str(row.get("snapshot_date", snapshot_date)).strip() != snapshot_date:
            continue
        verdict = str(row.get("verdict", "")).strip()
        if not verdict:
            continue
        audits[rid] = {
            "verdict": verdict,
            "round": str(row.get("audit_round", "")).strip() or "maintainer",
            "src": bool(row.get("checked_register_source", True)),
        }
    return audits


def deduplicate_reviews(reviews: list[dict[str, Any]]) -> list[dict[str, Any]]:
    latest: dict[tuple[str, str], dict[str, Any]] = {}
    for r in reviews:
        key = (r["submitter"], r["record_id"])
        prev = latest.get(key)
        if prev is None or (r["submitted_at"], r["source_ref"]) >= (prev["submitted_at"], prev["source_ref"]):
            latest[key] = r
    return sorted(
        latest.values(),
        key=lambda r: (r["record_id"], r["submitted_at"], r["submitter"], r["source_ref"]),
    )


def build_public_bundle(
    snapshot_date: str,
    reviews: list[dict[str, Any]],
    maintainer_audits: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    by_rid: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in reviews:
        by_rid[r["record_id"]].append(r)

    all_rids = sorted(set(by_rid.keys()) | set(maintainer_audits.keys()))
    records_out: dict[str, dict[str, Any]] = {}
    disputed_total = 0

    for rid in all_rids:
        items = by_rid.get(rid, [])
        v_counts: Counter[str] = Counter()
        fp_counts: Counter[str] = Counter()
        pos = 0
        neg = 0
        neu = 0
        src = 0
        refs: list[str] = []
        for item in items:
            v = item["verdict"]
            v_counts[v] += 1
            if v in POSITIVE_VERDICTS:
                pos += 1
            elif v in NEGATIVE_VERDICTS:
                neg += 1
            else:
                neu += 1
            if item["checked_register_source"]:
                src += 1
            if item["fp_reason"]:
                fp_counts[item["fp_reason"]] += 1
            if item["source_ref"] not in refs:
                refs.append(item["source_ref"])
        disputed = pos > 0 and neg > 0
        if disputed:
            disputed_total += 1
        entry: dict[str, Any] = {
            "n": len(items),
            "pos": pos,
            "neg": neg,
            "neu": neu,
            "src": src,
            "disputed": disputed,
            "v": dict(sorted(v_counts.items())),
            "refs": sorted(refs)[:20],
        }
        if fp_counts:
            entry["fp"] = dict(sorted(fp_counts.items()))
        if rid in maintainer_audits:
            entry["m"] = maintainer_audits[rid]
        records_out[rid] = entry

    return {
        "schema_version": SCHEMA_VERSION,
        "snapshot_date": snapshot_date,
        "generated_from": {
            "community_reviews": len(reviews),
            "unique_records_reviewed": len(by_rid),
            "unique_contributors": len({r["submitter"] for r in reviews}),
            "disputed_records": disputed_total,
            "maintainer_audited_records": len(maintainer_audits),
        },
        "disclaimer": DISCLAIMER,
        "records": records_out,
    }


def render_triage_report(
    snapshot_date: str,
    reviews: list[dict[str, Any]],
    bundle: dict[str, Any],
    record_index: dict[str, dict[str, str]],
    rejected: list[tuple[str, str]],
) -> str:
    stats = bundle["generated_from"]
    fp_reasons: Counter[str] = Counter()
    fp_by_inst: Counter[tuple[str, str]] = Counter()
    disputed_rows: list[tuple[str, int, int, str]] = []

    for r in reviews:
        if r["verdict"] in NEGATIVE_VERDICTS:
            fp_reasons[r["fp_reason"] or "unspecified"] += 1
            meta = record_index.get(r["record_id"], {})
            fp_by_inst[(meta.get("series_id", ""), meta.get("title", ""))] += 1

    for rid, rec in bundle["records"].items():
        if rec["disputed"]:
            meta = record_index.get(rid, {})
            disputed_rows.append((rid, rec["pos"], rec["neg"], meta.get("title", "")))
    disputed_rows.sort(key=lambda x: (-(x[1] + x[2]), x[0]))

    lines = [
        f"# Community Verification Triage Report (`{snapshot_date}`)",
        "",
        "Non-authoritative crowdsourced summary compiled by `scripts/compile_community_reviews.py`.",
        "",
        "| Metric | Count |",
        "| :--- | ---: |",
        f"| Accepted community reviews (deduplicated) | {stats['community_reviews']} |",
        f"| Unique records with community input | {stats['unique_records_reviewed']} |",
        f"| Unique contributors | {stats['unique_contributors']} |",
        f"| Disputed records (both positive & negative verdicts) | {stats['disputed_records']} |",
        f"| Maintainer-audited records | {stats['maintainer_audited_records']} |",
        f"| Rejected/skipped malformed candidates | {len(rejected)} |",
        "",
        "## Reported False-Positive Classes",
        "",
    ]
    if fp_reasons:
        lines.extend(["| False-Positive Reason | Reports |", "| :--- | ---: |"])
        for reason, cnt in fp_reasons.most_common():
            lines.append(f"| `{reason}` | {cnt} |")
    else:
        lines.append("No false-positive reports compiled yet.")

    lines.extend(["", "## Instruments With Most False-Positive Reports", ""])
    if fp_by_inst:
        lines.extend(["| Instrument | Series ID | FP Reports |", "| :--- | :--- | ---: |"])
        for (sid, title), cnt in fp_by_inst.most_common(15):
            lines.append(f"| {title} | `{sid}` | {cnt} |")
    else:
        lines.append("None yet.")

    lines.extend(["", "## Disputed Records (Needs Maintainer Check)", ""])
    if disputed_rows:
        lines.extend(["| Record ID | Positive | Negative | Instrument |", "| :--- | ---: | ---: | :--- |"])
        for rid, pos, neg, title in disputed_rows[:25]:
            lines.append(f"| `{rid}` | {pos} | {neg} | {title} |")
    else:
        lines.append("No disputed records.")

    lines.append("")
    return "\n".join(lines)


def compile_community(
    root: Path,
    issues_json: Path | None = None,
    require_label: str | None = "accepted-intake",
    write_triage: bool = True,
) -> dict[str, Any]:
    results_dir = root / "results"
    community_dir = root / "community"
    submissions_dir = community_dir / "submissions"
    snapshot_date, record_index = index_corpus_records(results_dir)

    candidates = extract_issue_candidates(issues_json, require_label) + extract_submission_file_candidates(
        submissions_dir
    )
    valid: list[dict[str, Any]] = []
    rejected: list[tuple[str, str]] = []
    for cand in candidates:
        norm, err = validate_review(cand, snapshot_date, record_index)
        if norm is not None:
            valid.append(norm)
        else:
            rejected.append((str(cand.get("source_ref", "?")), err or "invalid"))

    deduped = deduplicate_reviews(valid)
    maintainer_audits = load_maintainer_audits(
        community_dir / "maintainer_audits.jsonl",
        snapshot_date,
        record_index,
    )
    bundle = build_public_bundle(snapshot_date, deduped, maintainer_audits)

    community_dir.mkdir(parents=True, exist_ok=True)
    reviews_path = community_dir / "reviews.jsonl"
    reviews_text = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in deduped)
    reviews_path.write_text(reviews_text, encoding="utf-8")

    pub_path = root / "docs" / "data" / "community.json"
    pub_path.parent.mkdir(parents=True, exist_ok=True)
    pub_path.write_text(json.dumps(bundle, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    if write_triage:
        triage_md = render_triage_report(snapshot_date, deduped, bundle, record_index, rejected)
        (community_dir / "triage_report.md").write_text(triage_md, encoding="utf-8")

    return {
        "reviews": len(deduped),
        "rejected": len(rejected),
        "bundle": bundle,
    }


def parse_args() -> argparse.Namespace:
    default_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(prog="compile_community_reviews.py")
    parser.add_argument("--root", type=Path, default=default_root)
    parser.add_argument("--issues-json", type=Path, default=None)
    parser.add_argument("--require-label", type=str, default="accepted-intake")
    parser.add_argument("--no-triage-report", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    summary = compile_community(
        root=args.root.resolve(),
        issues_json=args.issues_json.resolve() if args.issues_json else None,
        require_label=args.require_label or None,
        write_triage=not args.no_triage_report,
    )
    stats = summary["bundle"]["generated_from"]
    print(
        f"[community] compiled reviews={stats['community_reviews']} "
        f"records={stats['unique_records_reviewed']} "
        f"contributors={stats['unique_contributors']} "
        f"rejected={summary['rejected']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
