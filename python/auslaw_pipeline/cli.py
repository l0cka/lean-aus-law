#!/usr/bin/env python3
import argparse
import json
from pathlib import Path
import sys

from auslaw_pipeline.citations import TitleIndex, extract_and_resolve_citations
from auslaw_pipeline.codegen import generate_hazard_modules, generate_lean_corpus_and_candidates
from auslaw_pipeline.export import export_verified_results
from auslaw_pipeline.fetch import harvest_snapshot
from auslaw_pipeline.mechanical import collect_mechanical_faults
from auslaw_pipeline.models import (
    ActRecord,
    CompilationRecord,
    FaultRecord,
    HazardRecord,
    ProvisionStatus,
)
from auslaw_pipeline.opc_parser import parse_snapshot_compilations


def _load_manifest(root_dir: Path, as_of: str) -> tuple[list[ActRecord], list[CompilationRecord]]:
    mpath = root_dir / "data" / "snapshots" / as_of / "manifest.json"
    raw = json.loads(mpath.read_text(encoding="utf-8"))
    series = [ActRecord.from_dict(x) for x in raw["series_index"]]
    comps = [CompilationRecord.from_dict(x) for x in raw["compilations"]]
    return series, comps


def cmd_fetch(args: argparse.Namespace) -> int:
    root_dir = Path(args.root).resolve()
    mpath = harvest_snapshot(
        root_dir=root_dir,
        as_of_date=args.as_of,
        min_interval_sec=args.min_interval,
        include_sr_tombstones=not args.skip_sr_tombstones,
        include_legislative_instruments=args.include_legislative_instruments,
        limit_acts=args.limit,
    )
    print(f"[fetch] wrote manifest: {mpath}", flush=True)
    return 0


def cmd_prepare_lean(args: argparse.Namespace) -> int:
    root_dir = Path(args.root).resolve()
    snap_dir = root_dir / "data" / "snapshots" / args.as_of
    series, comps = _load_manifest(root_dir, args.as_of)
    comp_map = {c.series_id: c for c in comps}

    parsed_acts = parse_snapshot_compilations(
        root_dir,
        args.as_of,
        comps,
        workers=args.workers,
    )
    title_index = TitleIndex(series)
    coverage_gaps: list[dict[str, str]] = []
    citations = extract_and_resolve_citations(
        parsed_acts,
        title_index,
        coverage_gaps=coverage_gaps,
    )
    mech_faults = collect_mechanical_faults(
        snapshot_date=args.as_of,
        compilations=comp_map,
        parsed_acts=parsed_acts,
        citations=citations,
        title_index=title_index,
    )
    hazard_cands, hazard_modules = generate_hazard_modules(
        root_dir=root_dir,
        snapshot_date=args.as_of,
        parsed_acts=parsed_acts,
    )
    proved_cands, _ = generate_lean_corpus_and_candidates(
        root_dir=root_dir,
        snapshot_date=args.as_of,
        series_records=series,
        parsed_acts=parsed_acts,
        citations=citations,
        title_index=title_index,
        only_referenced_acts=args.only_referenced_acts,
        extra_modules=tuple(hazard_modules),
    )

    active_provs = sum(
        1
        for pa in parsed_acts.values()
        for pn in pa.provisions.values()
        if pn.status == ProvisionStatus.ACTIVE
    )
    repealed_provs = sum(
        1
        for pa in parsed_acts.values()
        for pn in pa.provisions.values()
        if pn.status == ProvisionStatus.REPEALED
    )
    total_defs = sum(len(pa.definitions) for pa in parsed_acts.values())

    gaps_path = snap_dir / "parser_coverage_gaps.json"
    gaps_path.write_text(json.dumps(coverage_gaps, indent=2), encoding="utf-8")

    stage_state = {
        "snapshot_date": args.as_of,
        "corpus_stats": {
            "indexed_series_total": len(series),
            "in_force_compilations_parsed": len(parsed_acts),
            "active_provisions": active_provs,
            "endnote4_repealed_tombstones": repealed_provs,
            "definitions_extracted": total_defs,
            "resolved_citations_checked": len(citations),
            "parser_coverage_gaps_filtered": len(coverage_gaps),
        },
        "mechanical_faults": [m.to_dict() for m in mech_faults],
        "proved_candidates": [p.to_dict() for p in proved_cands],
        "hazard_candidates": [h.to_dict() for h in hazard_cands],
    }
    state_path = snap_dir / "pipeline_state.json"
    state_path.write_text(json.dumps(stage_state, indent=2), encoding="utf-8")
    op_proved = sum(1 for p in proved_cands if p.context == "operative")
    print(
        f"[prepare-lean] acts={len(parsed_acts)} active_provs={active_provs} "
        f"citations={len(citations)} proved_candidates={len(proved_cands)} "
        f"(operative={op_proved}) mechanical={len(mech_faults)} hazards={len(hazard_cands)} "
        f"coverage_gaps_filtered={len(coverage_gaps)}",
        flush=True,
    )
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    root_dir = Path(args.root).resolve()
    snap_dir = root_dir / "data" / "snapshots" / args.as_of
    state = json.loads((snap_dir / "pipeline_state.json").read_text(encoding="utf-8"))
    proved_cands = [FaultRecord(**r) for r in state["proved_candidates"]]
    mech_faults = [FaultRecord(**r) for r in state["mechanical_faults"]]
    hazard_cands = [HazardRecord(**r) for r in state.get("hazard_candidates", ())]
    verified_json = Path(args.verified_theorems).resolve()

    summary = export_verified_results(
        root_dir=root_dir,
        snapshot_date=args.as_of,
        corpus_stats=state["corpus_stats"],
        proved_candidates=proved_cands,
        mechanical_faults=mech_faults,
        hazard_candidates=hazard_cands,
        verified_theorems_json=verified_json,
    )
    print(
        f"[export] exported proved={summary['totals']['proved']} "
        f"(operative={summary['totals']['proved_operative']}) "
        f"mechanical={summary['totals']['mechanical']} "
        f"hazards={summary['hazards']['total']} -> {root_dir / 'results'}",
        flush=True,
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="auslaw")
    parser.add_argument("--root", default=".")
    sub = parser.add_subparsers(dest="command", required=True)

    p_fetch = sub.add_parser("fetch")
    p_fetch.add_argument("--as-of", required=True)
    p_fetch.add_argument("--min-interval", type=float, default=0.45)
    p_fetch.add_argument("--skip-sr-tombstones", action="store_true")
    p_fetch.add_argument("--include-legislative-instruments", action="store_true")
    p_fetch.add_argument("--limit", type=int, default=None)
    p_fetch.set_defaults(func=cmd_fetch)

    p_prep = sub.add_parser("prepare-lean")
    p_prep.add_argument("--as-of", required=True)
    p_prep.add_argument("--workers", type=int, default=None)
    p_prep.add_argument("--only-referenced-acts", action="store_true")
    p_prep.set_defaults(func=cmd_prepare_lean)

    p_exp = sub.add_parser("export")
    p_exp.add_argument("--as-of", required=True)
    p_exp.add_argument("--verified-theorems", required=True)
    p_exp.set_defaults(func=cmd_export)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
