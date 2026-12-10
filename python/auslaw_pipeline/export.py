#!/usr/bin/env python3
from collections import Counter
import csv
import json
from pathlib import Path
from typing import Any

from auslaw_pipeline.models import HAZARD_COLUMNS, SCHEMA_COLUMNS, FaultRecord, HazardRecord


def _write_dataset_pair(
    jsonl_path: Path,
    csv_path: Path,
    records: list[dict[str, Any]],
    columns: tuple[str, ...] = SCHEMA_COLUMNS,
) -> None:
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    with jsonl_path.open("w", encoding="utf-8") as jf:
        for row in records:
            ordered = {col: row.get(col) for col in columns}
            jf.write(json.dumps(ordered, ensure_ascii=False) + "\n")

    with csv_path.open("w", encoding="utf-8", newline="") as cf:
        writer = csv.DictWriter(cf, fieldnames=list(columns))
        writer.writeheader()
        for row in records:
            ordered = {col: ("" if row.get(col) is None else row.get(col)) for col in columns}
            writer.writerow(ordered)


def validate_results_against_schema(
    results_dir: Path,
    verified_theorem_set: set[str],
) -> dict[str, int]:
    proved_jsonl = results_dir / "proved.jsonl"
    mech_jsonl = results_dir / "mechanical.jsonl"
    proved_count = 0
    mech_count = 0
    seen_ids: set[str] = set()

    for line in proved_jsonl.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if tuple(row.keys()) != SCHEMA_COLUMNS:
            raise ValueError(f"Schema column mismatch in proved.jsonl: {list(row.keys())}")
        if row["basis"] != "proved":
            raise ValueError(f"Invalid basis in proved.jsonl: {row['basis']}")
        thm = row.get("lean_theorem")
        if not thm or thm not in verified_theorem_set:
            raise ValueError(f"Unverified theorem in proved.jsonl: {thm}")
        fid = row["fault_id"]
        if fid in seen_ids:
            raise ValueError(f"Duplicate fault_id: {fid}")
        seen_ids.add(fid)
        proved_count += 1

    for line in mech_jsonl.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if tuple(row.keys()) != SCHEMA_COLUMNS:
            raise ValueError(f"Schema column mismatch in mechanical.jsonl: {list(row.keys())}")
        if row["basis"] != "mechanical":
            raise ValueError(f"Invalid basis in mechanical.jsonl: {row['basis']}")
        if row.get("lean_theorem") is not None:
            raise ValueError("Mechanical row must have null lean_theorem")
        fid = row["fault_id"]
        if fid in seen_ids:
            raise ValueError(f"Duplicate fault_id: {fid}")
        seen_ids.add(fid)
        mech_count += 1

    hazard_count = 0
    for line in (results_dir / "hazards.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if tuple(row.keys()) != HAZARD_COLUMNS:
            raise ValueError(f"Schema column mismatch in hazards.jsonl: {list(row.keys())}")
        thm = row.get("lean_theorem")
        if not thm or thm not in verified_theorem_set:
            raise ValueError(f"Unverified theorem in hazards.jsonl: {thm}")
        hid = row["hazard_id"]
        if hid in seen_ids:
            raise ValueError(f"Duplicate hazard_id: {hid}")
        seen_ids.add(hid)
        hazard_count += 1

    return {"proved": proved_count, "mechanical": mech_count, "hazards": hazard_count}


def export_verified_results(
    root_dir: Path,
    snapshot_date: str,
    corpus_stats: dict[str, int],
    proved_candidates: list[FaultRecord],
    mechanical_faults: list[FaultRecord],
    hazard_candidates: list[HazardRecord],
    verified_theorems_json: Path,
) -> dict[str, Any]:
    audit_payload = json.loads(verified_theorems_json.read_text(encoding="utf-8"))
    verified_set = set(audit_payload.get("verified_theorems") or [])

    proved_rows: list[dict[str, Any]] = []
    missing_proofs: list[str] = []
    for cand in proved_candidates:
        if not cand.lean_theorem or cand.lean_theorem not in verified_set:
            missing_proofs.append(cand.lean_theorem or cand.fault_id)
            continue
        proved_rows.append(cand.to_dict())

    if missing_proofs:
        raise RuntimeError(
            f"{len(missing_proofs)} candidate proved faults were missing from zero-axiom audit: "
            f"{missing_proofs[:5]}"
        )

    missing_hazard_proofs = [h.lean_theorem for h in hazard_candidates if h.lean_theorem not in verified_set]
    if missing_hazard_proofs:
        raise RuntimeError(
            f"{len(missing_hazard_proofs)} candidate hazards were missing from zero-axiom audit: "
            f"{missing_hazard_proofs[:5]}"
        )
    hazard_rows = [h.to_dict() for h in hazard_candidates]
    hazard_rows.sort(
        key=lambda r: (r["source_series_id"], r["scope_path"], r["inherited_term"], r["hazard_id"])
    )

    proved_rows.sort(key=lambda r: (r["source_series_id"], r["source_path"], r["kind"], r["fault_id"]))
    mech_rows = [m.to_dict() for m in mechanical_faults]
    mech_rows.sort(key=lambda r: (r["source_series_id"], r["source_path"], r["kind"], r["fault_id"]))

    results_dir = root_dir / "results"
    _write_dataset_pair(
        results_dir / "proved.jsonl",
        results_dir / "proved.csv",
        proved_rows,
    )
    _write_dataset_pair(
        results_dir / "mechanical.jsonl",
        results_dir / "mechanical.csv",
        mech_rows,
    )
    _write_dataset_pair(
        results_dir / "hazards.jsonl",
        results_dir / "hazards.csv",
        hazard_rows,
        HAZARD_COLUMNS,
    )

    counts_verified = validate_results_against_schema(results_dir, verified_set)

    proved_by_kind = Counter(r["kind"] for r in proved_rows)
    proved_by_family = Counter(r["family"] for r in proved_rows)
    proved_by_context = Counter(r["context"] for r in proved_rows)
    proved_operative_by_kind = Counter(r["kind"] for r in proved_rows if r["context"] == "operative")
    proved_transitional_by_kind = Counter(
        r["kind"] for r in proved_rows if r["context"] == "transitional"
    )
    mech_by_kind = Counter(r["kind"] for r in mech_rows)
    mech_by_family = Counter(r["family"] for r in mech_rows)
    mech_by_context = Counter(r["context"] for r in mech_rows)
    top_proved_acts = Counter(
        f"{r['source_act_title']} ({r['source_series_id']})"
        for r in proved_rows
        if r["context"] == "operative"
    ).most_common(25)
    top_mech_acts = Counter(
        f"{r['source_act_title']} ({r['source_series_id']})" for r in mech_rows
    ).most_common(25)
    hazard_acts = Counter(f"{r['source_act_title']} ({r['source_series_id']})" for r in hazard_rows)

    summary: dict[str, Any] = {
        "snapshot_date": snapshot_date,
        "corpus": corpus_stats,
        "verification": {
            "lean_audit_module": audit_payload.get("module"),
            "zero_axiom_theorems_total": audit_payload.get("count", 0),
            "proved_fault_theorems": counts_verified["proved"],
            "hazard_theorems": counts_verified["hazards"],
            "axioms_permitted": [],
        },
        "totals": {
            "all_faults": counts_verified["proved"] + counts_verified["mechanical"],
            "proved": counts_verified["proved"],
            "proved_operative": proved_by_context.get("operative", 0),
            "proved_transitional": proved_by_context.get("transitional", 0),
            "mechanical": counts_verified["mechanical"],
        },
        "by_context": {
            "proved": dict(sorted(proved_by_context.items())),
            "mechanical": dict(sorted(mech_by_context.items())),
        },
        "by_family": {
            "proved": dict(sorted(proved_by_family.items())),
            "mechanical": dict(sorted(mech_by_family.items())),
        },
        "by_kind": {
            "proved": dict(sorted(proved_by_kind.items())),
            "proved_operative": dict(sorted(proved_operative_by_kind.items())),
            "proved_transitional": dict(sorted(proved_transitional_by_kind.items())),
            "mechanical": dict(sorted(mech_by_kind.items())),
        },
        "top_acts_by_operative_proved_faults": [
            {"act": act_label, "count": cnt} for act_label, cnt in top_proved_acts
        ],
        "top_acts_by_mechanical_faults": [
            {"act": act_label, "count": cnt} for act_label, cnt in top_mech_acts
        ],
        "hazards": {
            "total": counts_verified["hazards"],
            "instruments_affected": len(hazard_acts),
            "by_context": dict(sorted(Counter(r["context"] for r in hazard_rows).items())),
            "by_changed_qualifier": dict(
                sorted(Counter(r["changed_qualifier"] for r in hazard_rows).items())
            ),
            "top_acts": [
                {"act": act_label, "count": cnt} for act_label, cnt in hazard_acts.most_common(25)
            ],
        },
    }
    (results_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return summary
