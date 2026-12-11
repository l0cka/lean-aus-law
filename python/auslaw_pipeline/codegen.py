#!/usr/bin/env python3
import json
from pathlib import Path
import shutil
from typing import Any

from auslaw_pipeline.binding_hazards import (
    HAZARD_KIND,
    analyze_binding_hazards,
    scope_display_path,
    scope_path_up,
)
from auslaw_pipeline.citations import TitleIndex, is_amending_like_title, normalize_act_title
from auslaw_pipeline.logic import analyze_logical_contradictions
from auslaw_pipeline.models import (
    ActRecord,
    ActStatus,
    FaultRecord,
    HazardRecord,
    ParsedAct,
    ProvisionStatus,
    ResolvedCitation,
    human_citation,
    make_fault_id,
    make_hazard_id,
)

LEAN_ACT_STATUS: dict[ActStatus, str] = {
    ActStatus.IN_FORCE: ".inForce",
    ActStatus.REPEALED: ".repealed",
    ActStatus.CEASED: ".ceased",
    ActStatus.NEVER_EFFECTIVE: ".neverEffective",
}

LEAN_PROV_STATUS: dict[ProvisionStatus, str] = {
    ProvisionStatus.ACTIVE: ".active",
    ProvisionStatus.REPEALED: ".repealed",
    ProvisionStatus.UNCOMMENCED: ".uncommenced",
}

SUBTREE_THRESHOLD = 256


def _render_bst_expr(items: list[str], lo: int, hi: int, indent: int = 2) -> str:
    if lo >= hi:
        return ".leaf"
    mid = (lo + hi) // 2
    pad = " " * indent
    left_s = _render_bst_expr(items, lo, mid, indent + 2)
    right_s = _render_bst_expr(items, mid + 1, hi, indent + 2)
    return f"(.node\n{pad}{left_s}\n{pad}{items[mid]}\n{pad}{right_s})"


def _render_chunked_tree(
    type_name: str,
    root_name: str,
    items: list[str],
    chunk_size: int = SUBTREE_THRESHOLD,
) -> str:
    if not items:
        return f"def {root_name} : {type_name} := .leaf\n"
    if len(items) <= chunk_size:
        expr = _render_bst_expr(items, 0, len(items), indent=2)
        return f"def {root_name} : {type_name} :=\n  {expr}\n"

    lines: list[str] = []
    pivots: list[str] = []
    leaves: list[str] = []
    idx = 0
    chunk_idx = 0
    n = len(items)
    while True:
        sub_end = min(idx + chunk_size, n)
        sub_items = items[idx:sub_end]
        cname = f"_sub_{chunk_idx}"
        sub_expr = _render_bst_expr(sub_items, 0, len(sub_items), indent=2)
        lines.append(f"def {cname} : {type_name} :=\n  {sub_expr}\n")
        leaves.append(cname)
        chunk_idx += 1
        if sub_end >= n:
            break
        pivots.append(items[sub_end])
        idx = sub_end + 1
        if idx >= n:
            leaves.append(".leaf")
            break

    def _stitch(l_idx: int, r_idx: int, indent: int = 2) -> str:
        if l_idx == r_idx:
            return leaves[l_idx]
        mid_p = (l_idx + r_idx - 1) // 2
        pad = " " * indent
        left_t = _stitch(l_idx, mid_p, indent + 2)
        right_t = _stitch(mid_p + 1, r_idx, indent + 2)
        return f"(.node\n{pad}{left_t}\n{pad}{pivots[mid_p]}\n{pad}{right_t})"

    top_expr = _stitch(0, len(leaves) - 1, indent=2)
    lines.append(f"def {root_name} : {type_name} :=\n  {top_expr}\n")
    return "\n".join(lines)


def _render_opt_bound(bound: tuple[int, bool] | None) -> str:
    if bound is None:
        return "none"
    val, inc = bound
    return f"(some {{ value := {val}, inclusive := {'true' if inc else 'false'} }})"


def _render_interval(lo: tuple[int, bool] | None, hi: tuple[int, bool] | None) -> str:
    return f"{{ lo := {_render_opt_bound(lo)}, hi := {_render_opt_bound(hi)} }}"


def generate_hazard_modules(
    root_dir: Path,
    snapshot_date: str,
    parsed_acts: dict[str, ParsedAct],
) -> tuple[list[HazardRecord], list[str]]:
    hazards_dir = root_dir / "AusLaw" / "Hazards"
    if hazards_dir.exists():
        shutil.rmtree(hazards_dir)
    hazards_dir.mkdir(parents=True, exist_ok=True)

    records: list[HazardRecord] = []
    modules: list[str] = []
    for act_hazards in analyze_binding_hazards(parsed_acts):
        sid = act_hazards.series_id
        act = parsed_acts[sid]
        scope_idx = {s: idx for idx, s in enumerate(sorted(act_hazards.scope_parents), start=1)}
        terms: set[str] = set()
        for (_, key), (_, refs) in act_hazards.entries.items():
            terms.add(key)
            terms.update(refs)
        term_idx = {t: idx for idx, t in enumerate(sorted(terms), start=1)}

        scope_items = [
            f"{{ scopeIdx := {scope_idx[s]}, depth := {len(scope_path_up(s)) - 1}, parent := "
            + ("none" if parent is None else f"some {scope_idx[parent]}")
            + " }"
            for s, parent in sorted(act_hazards.scope_parents.items(), key=lambda kv: scope_idx[kv[0]])
        ]
        ordered_entries = sorted(
            act_hazards.entries.items(),
            key=lambda kv: (scope_idx[kv[0][0]], term_idx[kv[0][1]]),
        )
        def_items = [
            f"{{ key := {{ scopeIdx := {scope_idx[scope]}, termIdx := {term_idx[key]} }}, "
            f"replaces := {'true' if replaces else 'false'}, "
            f"refs := [{', '.join(str(term_idx[z]) for z in refs)}] }}"
            for (scope, key), (replaces, refs) in ordered_entries
        ]
        fuel = max(len(scope_path_up(s)) for s in act_hazards.scope_parents) + 1

        mod_name = f"AusLaw.Hazards.{sid}"
        reg_url = f"https://www.legislation.gov.au/{act.compilation_id}"
        decls: list[str] = []
        for finding in act_hazards.findings:
            hid = make_hazard_id(
                HAZARD_KIND,
                sid,
                finding.scope,
                finding.inherited_scope,
                finding.inherited_key,
                finding.changed_key,
            )
            thm_local = f"hazard_{hid.rsplit('-', 1)[-1]}"
            decls.append(
                f"theorem {thm_local} :\n"
                "    isValidScopeTree ScopeTable.scopes = true ∧\n"
                "    isValidScopedDefTree DefTable.scopedDefs = true ∧\n"
                f"    isBindingHazard ScopeTable.scopes DefTable.scopedDefs {fuel}\n"
                f"      {{ definedAt := {scope_idx[finding.inherited_scope]}, "
                f"redefinedAt := {scope_idx[finding.scope]}, "
                f"term := {term_idx[finding.inherited_key]}, "
                f"usedTerm := {term_idx[finding.changed_key]} }} = true :=\n"
                "  ⟨scopes_valid, scoped_defs_valid, rfl⟩\n"
            )
            scope_path = scope_display_path(finding.scope)
            inherited_scope_path = scope_display_path(finding.inherited_scope)
            records.append(
                HazardRecord(
                    hazard_id=hid,
                    snapshot_date=snapshot_date,
                    kind=HAZARD_KIND,
                    context=finding.context,
                    source_series_id=sid,
                    source_compilation_id=act.compilation_id,
                    source_act_title=act.act_title,
                    register_url=reg_url,
                    scope_path=scope_path,
                    inherited_term=finding.inherited_term,
                    inherited_scope_path=inherited_scope_path,
                    inherited_definition_path=finding.inherited_path,
                    inherited_definition_citation=human_citation(act.act_title, finding.inherited_path),
                    inherited_definition_text=finding.inherited_text,
                    changed_term=finding.changed_term,
                    changed_qualifier=finding.changed_qualifier,
                    changed_definition_path=finding.changed_path,
                    changed_definition_citation=human_citation(act.act_title, finding.changed_path),
                    changed_definition_text=finding.changed_text,
                    usage_path=finding.usage_path,
                    usage_citation=human_citation(act.act_title, finding.usage_path),
                    usage_text=finding.usage_text,
                    evidence=(
                        f"'{finding.inherited_term}' is defined at {inherited_scope_path} using "
                        f"'{finding.changed_term}'; {scope_path} has its own definition of "
                        f"'{finding.changed_term}' ({finding.changed_qualifier}) and uses "
                        f"'{finding.inherited_term}'"
                    ),
                    lean_theorem=f"{mod_name}.{thm_local}",
                )
            )

        scope_tree_code = _render_chunked_tree("ScopeTree", "scopes", scope_items)
        def_tree_code = _render_chunked_tree("ScopedDefTree", "scopedDefs", def_items)
        (hazards_dir / f"{sid}.lean").write_text(
            "import AusLaw.Kernel.Scoped\n\n"
            "set_option maxHeartbeats 8000000\n\n"
            f"namespace {mod_name}\n\n"
            "open AusLaw.Kernel\n\n"
            "namespace ScopeTable\n\n"
            f"{scope_tree_code}\n"
            "end ScopeTable\n\n"
            "namespace DefTable\n\n"
            f"{def_tree_code}\n"
            "end DefTable\n\n"
            "theorem scopes_valid : isValidScopeTree ScopeTable.scopes = true :=\n"
            "  rfl\n\n"
            "theorem scoped_defs_valid : isValidScopedDefTree DefTable.scopedDefs = true :=\n"
            "  rfl\n\n"
            + "\n".join(decls)
            + f"\nend {mod_name}\n",
            encoding="utf-8",
        )
        modules.append(mod_name)

    records.sort(key=lambda r: r.hazard_id)
    return records, modules


def generate_lean_corpus_and_candidates(
    root_dir: Path,
    snapshot_date: str,
    series_records: list[ActRecord],
    parsed_acts: dict[str, ParsedAct],
    citations: list[ResolvedCitation],
    title_index: TitleIndex,
    only_referenced_acts: bool = False,
    extra_modules: tuple[str, ...] = (),
) -> tuple[list[FaultRecord], Path]:
    index_dir = root_dir / "AusLaw" / "Index"
    acts_dir = root_dir / "AusLaw" / "Acts"
    proofs_dir = root_dir / "AusLaw" / "Proofs"
    for d in (index_dir, acts_dir, proofs_dir):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)

    sorted_series = sorted(series_records, key=lambda r: r.series_id)
    act_to_idx: dict[str, int] = {
        rec.series_id: idx for idx, rec in enumerate(sorted_series, start=1)
    }

    extra_paths_by_act: dict[str, set[str]] = {sid: set() for sid in parsed_acts}
    for cit in citations:
        if cit.target_path and cit.target_series_id in extra_paths_by_act:
            extra_paths_by_act[cit.target_series_id].add(cit.target_path)
        if cit.source_path and cit.source_series_id in extra_paths_by_act:
            extra_paths_by_act[cit.source_series_id].add(cit.source_path)

    path_to_idx_by_act: dict[str, dict[str, int]] = {}
    for sid in sorted(parsed_acts.keys()):
        all_paths = sorted(set(parsed_acts[sid].provisions.keys()) | extra_paths_by_act[sid])
        path_to_idx_by_act[sid] = {p: idx for idx, p in enumerate(all_paths, start=1)}

    candidate_faults: dict[str, tuple[FaultRecord, str, set[str]]] = {}
    ref_seq = 0

    for sid in sorted(parsed_acts.keys()):
        act = parsed_acts[sid]
        act_is_amending = is_amending_like_title(normalize_act_title(act.act_title))
        act_ctx = "transitional" if act_is_amending else "operative"
        pmap = path_to_idx_by_act[sid]
        reg_url = f"https://www.legislation.gov.au/{act.compilation_id}"
        for pkey in sorted(act.provisions.keys()):
            pnode = act.provisions[pkey]
            if act_is_amending and pkey.startswith("/sch/"):
                continue
            if pnode.status == ProvisionStatus.ACTIVE and pnode.sibling_count > 1:
                raw_span = pnode.heading or pkey
                fid = make_fault_id(
                    "proved",
                    "duplicate_sibling_number",
                    sid,
                    pkey,
                    sid,
                    pkey,
                    raw_span,
                )
                if fid in candidate_faults:
                    continue
                short_hex = fid.rsplit("-", 1)[-1]
                thm_local = f"fault_dup_{short_hex}"
                full_thm = f"AusLaw.Proofs.{sid}.{thm_local}"
                pidx = pmap[pkey]
                lean_decl = (
                    f"theorem {thm_local} :\n"
                    f"    isValidProvTree AusLaw.Acts.{sid}.provs = true ∧\n"
                    f"    hasDuplicateSibling AusLaw.Acts.{sid}.provs {pidx} = true :=\n"
                    f"  ⟨AusLaw.Acts.{sid}.provs_valid, rfl⟩\n"
                )
                frec = FaultRecord(
                    fault_id=fid,
                    snapshot_date=snapshot_date,
                    basis="proved",
                    context=act_ctx,
                    family="structure",
                    kind="duplicate_sibling_number",
                    source_series_id=sid,
                    source_compilation_id=act.compilation_id,
                    source_act_title=act.act_title,
                    source_path=pkey,
                    source_citation=human_citation(act.act_title, pkey),
                    register_url=reg_url,
                    raw_reference_text=raw_span[:240],
                    sentence_context=(pnode.text or raw_span)[:360],
                    target_series_id=sid,
                    target_act_title=act.act_title,
                    target_path=pkey,
                    evidence=f"Active compilation contains {pnode.sibling_count} sibling provisions sharing path {pkey}",
                    lean_theorem=full_thm,
                )
                candidate_faults[fid] = (frec, lean_decl, {f"AusLaw.Acts.{sid}"})

    for cit in citations:
        sid = cit.source_series_id
        tsid = cit.target_series_id
        if sid not in act_to_idx or tsid not in act_to_idx:
            continue
        target_meta = title_index.by_id.get(tsid)
        if target_meta is None:
            continue
        src_act_idx = act_to_idx[sid]
        tgt_act_idx = act_to_idx[tsid]
        src_path_idx = path_to_idx_by_act[sid][cit.source_path]
        reg_url = f"https://www.legislation.gov.au/{cit.source_compilation_id}"

        if target_meta.status_as_of != ActStatus.IN_FORCE:
            fid = make_fault_id(
                "proved",
                "repealed_target_act",
                sid,
                cit.source_path,
                tsid,
                cit.target_path,
                cit.raw_text,
            )
            if fid in candidate_faults:
                continue
            ref_seq += 1
            short_hex = fid.rsplit("-", 1)[-1]
            thm_local = f"fault_repact_{short_hex}"
            full_thm = f"AusLaw.Proofs.{sid}.{thm_local}"
            lean_ref = (
                f"{{ refId := {ref_seq}, sourceActIdx := {src_act_idx}, "
                f"sourcePathIdx := {src_path_idx}, targetActIdx := {tgt_act_idx}, targetPathIdx := 0 }}"
            )
            lean_decl = (
                f"theorem {thm_local} :\n"
                f"    isValidActTree AusLaw.Index.Acts.registerActs = true ∧\n"
                f"    isRepealedActTarget AusLaw.Index.Acts.registerActs {lean_ref} = true :=\n"
                f"  ⟨AusLaw.Index.Acts.register_acts_valid, rfl⟩\n"
            )
            ev = (
                f"Target '{target_meta.name}' ({tsid}) has status {target_meta.status_as_of.value} "
                f"as at {snapshot_date}"
            )
            if target_meta.repeal_evidence:
                ev = f"{ev} ({target_meta.repeal_evidence})"
            frec = FaultRecord(
                fault_id=fid,
                snapshot_date=snapshot_date,
                basis="proved",
                context=cit.source_context,
                family="cross_reference",
                kind="repealed_target_act",
                source_series_id=sid,
                source_compilation_id=cit.source_compilation_id,
                source_act_title=cit.source_act_title,
                source_path=cit.source_path,
                source_citation=human_citation(cit.source_act_title, cit.source_path),
                register_url=reg_url,
                raw_reference_text=cit.raw_text,
                sentence_context=cit.sentence_context,
                target_series_id=tsid,
                target_act_title=target_meta.name,
                target_path=cit.target_path,
                evidence=ev,
                lean_theorem=full_thm,
            )
            candidate_faults[fid] = (frec, lean_decl, {"AusLaw.Index.Acts"})
            continue

        if cit.target_path is None or tsid not in parsed_acts:
            continue

        target_parsed = parsed_acts[tsid]
        tgt_path_idx = path_to_idx_by_act[tsid][cit.target_path]
        t_node = target_parsed.provisions.get(cit.target_path)
        is_internal = sid == tsid

        if t_node is not None and t_node.status == ProvisionStatus.ACTIVE:
            continue
        if t_node is not None and t_node.status == ProvisionStatus.UNCOMMENCED:
            continue

        if t_node is None:
            kind = "dangling_internal_ref" if is_internal else "dangling_external_ref"
            pred_fn = "isMissingProvisionInAct"
            ev = (
                f"Cited path {cit.target_path} does not exist in active compilation "
                f"{target_parsed.compilation_id} of '{target_parsed.act_title}'"
            )
        else:
            kind = "repealed_internal_ref" if is_internal else "repealed_target_provision"
            pred_fn = "isRepealedProvisionInAct"
            ev = (
                f"Cited path {cit.target_path} is repealed in '{target_parsed.act_title}' "
                f"({t_node.repeal_note or 'Endnote 4 repeal'})"
            )

        fid = make_fault_id(
            "proved",
            kind,
            sid,
            cit.source_path,
            tsid,
            cit.target_path,
            cit.raw_text,
        )
        if fid in candidate_faults:
            continue
        ref_seq += 1
        short_hex = fid.rsplit("-", 1)[-1]
        thm_local = f"fault_ref_{short_hex}"
        full_thm = f"AusLaw.Proofs.{sid}.{thm_local}"
        lean_ref = (
            f"{{ refId := {ref_seq}, sourceActIdx := {src_act_idx}, "
            f"sourcePathIdx := {src_path_idx}, targetActIdx := {tgt_act_idx}, "
            f"targetPathIdx := {tgt_path_idx} }}"
        )
        lean_decl = (
            f"theorem {thm_local} :\n"
            f"    isValidProvTree AusLaw.Acts.{tsid}.provs = true ∧\n"
            f"    {pred_fn} AusLaw.Acts.{tsid}.provs {lean_ref} = true :=\n"
            f"  ⟨AusLaw.Acts.{tsid}.provs_valid, rfl⟩\n"
        )
        frec = FaultRecord(
            fault_id=fid,
            snapshot_date=snapshot_date,
            basis="proved",
            context=cit.source_context,
            family="cross_reference",
            kind=kind,
            source_series_id=sid,
            source_compilation_id=cit.source_compilation_id,
            source_act_title=cit.source_act_title,
            source_path=cit.source_path,
            source_citation=human_citation(cit.source_act_title, cit.source_path),
            register_url=reg_url,
            raw_reference_text=cit.raw_text,
            sentence_context=cit.sentence_context,
            target_series_id=tsid,
            target_act_title=target_parsed.act_title,
            target_path=cit.target_path,
            evidence=ev,
            lean_theorem=full_thm,
        )
        candidate_faults[fid] = (frec, lean_decl, {f"AusLaw.Acts.{tsid}"})

    logic_res = analyze_logical_contradictions(parsed_acts, title_index)
    all_logic_terms: set[str] = set()
    for (k_sid, k_term), tgt_val in logic_res.def_entries.items():
        all_logic_terms.add(k_term)
        if tgt_val is not None:
            all_logic_terms.add(tgt_val[1])
    for df in logic_res.def_findings:
        all_logic_terms.add(df.src_key[1])
        all_logic_terms.add(df.tgt_key[1])
        for _, ct in df.cycle_keys:
            all_logic_terms.add(ct)
    term_to_idx: dict[str, int] = {
        term: idx for idx, term in enumerate(sorted(all_logic_terms), start=1)
    }

    for df in logic_res.def_findings:
        sid = df.source_series_id
        tsid = df.target_series_id
        if sid not in act_to_idx or tsid not in act_to_idx:
            continue
        fid = make_fault_id(
            "proved",
            df.kind,
            sid,
            df.source_path,
            tsid,
            None,
            df.raw_text,
        )
        if fid in candidate_faults:
            continue
        short_hex = fid.rsplit("-", 1)[-1]
        thm_local = f"fault_logic_{short_hex}"
        full_thm = f"AusLaw.Proofs.{sid}.{thm_local}"
        if df.kind == "circular_definition":
            if any(ck[0] not in act_to_idx for ck in df.cycle_keys):
                continue
            cyc_expr = ", ".join(
                f"{{ actIdx := {act_to_idx[ck[0]]}, termIdx := {term_to_idx[ck[1]]} }}"
                for ck in df.cycle_keys
            )
            lean_decl = (
                f"theorem {thm_local} :\n"
                f"    isValidDefTree AusLaw.Index.Defs.defGraph = true ∧\n"
                f"    isCircularDefCycle AusLaw.Index.Defs.defGraph [{cyc_expr}] = true :=\n"
                f"  ⟨AusLaw.Index.Defs.def_graph_valid, rfl⟩\n"
            )
        else:
            src_k_expr = f"{{ actIdx := {act_to_idx[df.src_key[0]]}, termIdx := {term_to_idx[df.src_key[1]]} }}"
            tgt_k_expr = f"{{ actIdx := {act_to_idx[df.tgt_key[0]]}, termIdx := {term_to_idx[df.tgt_key[1]]} }}"
            lean_decl = (
                f"theorem {thm_local} :\n"
                f"    isValidDefTree AusLaw.Index.Defs.defGraph = true ∧\n"
                f"    isPhantomImportedDef AusLaw.Index.Defs.defGraph {src_k_expr} {tgt_k_expr} = true :=\n"
                f"  ⟨AusLaw.Index.Defs.def_graph_valid, rfl⟩\n"
            )
        frec = FaultRecord(
            fault_id=fid,
            snapshot_date=snapshot_date,
            basis="proved",
            context=df.context,
            family="logic",
            kind=df.kind,
            source_series_id=sid,
            source_compilation_id=df.source_compilation_id,
            source_act_title=df.source_act_title,
            source_path=df.source_path,
            source_citation=human_citation(df.source_act_title, df.source_path),
            register_url=f"https://www.legislation.gov.au/{df.source_compilation_id}",
            raw_reference_text=df.raw_text,
            sentence_context=df.sentence_context,
            target_series_id=tsid,
            target_act_title=df.target_act_title,
            target_path=None,
            evidence=df.evidence,
            lean_theorem=full_thm,
        )
        candidate_faults[fid] = (frec, lean_decl, {"AusLaw.Index.Defs"})

    for ivf in logic_res.interval_findings:
        sid = ivf.source_series_id
        if sid not in act_to_idx:
            continue
        fid = make_fault_id(
            "proved",
            ivf.kind,
            sid,
            ivf.source_path,
            sid,
            ivf.source_path,
            ivf.raw_text,
        )
        if fid in candidate_faults:
            continue
        short_hex = fid.rsplit("-", 1)[-1]
        thm_local = f"fault_logic_{short_hex}"
        full_thm = f"AusLaw.Proofs.{sid}.{thm_local}"
        iv1_expr = _render_interval(ivf.lo1, ivf.hi1)
        if ivf.kind == "unsatisfiable_numeric_interval":
            lean_decl = (
                f"theorem {thm_local} :\n"
                f"    isUnsatisfiableInterval {iv1_expr} = true :=\n"
                f"  rfl\n"
            )
        elif ivf.kind == "numeric_boundary_gap":
            iv2_expr = _render_interval(ivf.lo2, ivf.hi2)
            lean_decl = (
                f"theorem {thm_local} :\n"
                f"    isBoundaryGapWitness {iv1_expr} {iv2_expr} {ivf.witness} = true :=\n"
                f"  rfl\n"
            )
        else:
            iv2_expr = _render_interval(ivf.lo2, ivf.hi2)
            lean_decl = (
                f"theorem {thm_local} :\n"
                f"    isBoundaryOverlapWitness {iv1_expr} {iv2_expr} {ivf.witness} = true :=\n"
                f"  rfl\n"
            )
        frec = FaultRecord(
            fault_id=fid,
            snapshot_date=snapshot_date,
            basis="proved",
            context=ivf.context,
            family="logic",
            kind=ivf.kind,
            source_series_id=sid,
            source_compilation_id=ivf.source_compilation_id,
            source_act_title=ivf.source_act_title,
            source_path=ivf.source_path,
            source_citation=human_citation(ivf.source_act_title, ivf.source_path),
            register_url=f"https://www.legislation.gov.au/{ivf.source_compilation_id}",
            raw_reference_text=ivf.raw_text,
            sentence_context=ivf.sentence_context,
            target_series_id=sid,
            target_act_title=ivf.source_act_title,
            target_path=ivf.source_path,
            evidence=ivf.evidence,
            lean_theorem=full_thm,
        )
        candidate_faults[fid] = (frec, lean_decl, set())

    referenced_act_sids: set[str] = set()
    for _, _, deps in candidate_faults.values():
        for dep in deps:
            if dep.startswith("AusLaw.Acts."):
                referenced_act_sids.add(dep.split(".", 2)[2])

    act_sids_to_emit = (
        sorted(referenced_act_sids)
        if only_referenced_acts
        else sorted(parsed_acts.keys())
    )

    referenced_index_sids = {
        frec.target_series_id
        for frec, _, _ in candidate_faults.values()
        if frec.kind == "repealed_target_act" and frec.target_series_id
    }
    if only_referenced_acts and len(sorted_series) > 20000:
        index_series = [
            rec
            for rec in sorted_series
            if rec.series_id in referenced_index_sids
            or rec.collection in ("Act", "Constitution")
            or rec.series_id in referenced_act_sids
        ]
    else:
        index_series = sorted_series

    act_items = [
        f"{{ actIdx := {act_to_idx[rec.series_id]}, status := {LEAN_ACT_STATUS[rec.status_as_of]} }}"
        for rec in index_series
    ]
    acts_tree_code = _render_chunked_tree("ActTree", "registerActs", act_items, chunk_size=256)
    (index_dir / "Acts.lean").write_text(
        "import AusLaw.Kernel.Check\n\n"
        "set_option maxHeartbeats 8000000\n\n"
        "namespace AusLaw.Index.Acts\n\n"
        "open AusLaw.Kernel\n\n"
        f"{acts_tree_code}\n"
        "theorem register_acts_valid : isValidActTree registerActs = true :=\n"
        "  rfl\n\n"
        "end AusLaw.Index.Acts\n",
        encoding="utf-8",
    )

    ordered_def_entries = sorted(
        (
            (act_to_idx[k[0]], term_to_idx[k[1]], v)
            for k, v in logic_res.def_entries.items()
            if k[0] in act_to_idx and (v is None or v[0] in act_to_idx)
        ),
        key=lambda item: (item[0], item[1]),
    )
    def_items: list[str] = []
    for a_i, t_i, tgt_v in ordered_def_entries:
        if tgt_v is None:
            tgt_expr = "none"
        else:
            tgt_expr = f"(some {{ actIdx := {act_to_idx[tgt_v[0]]}, termIdx := {term_to_idx[tgt_v[1]]} }})"
        def_items.append(
            f"{{ key := {{ actIdx := {a_i}, termIdx := {t_i} }}, target := {tgt_expr} }}"
        )
    def_tree_code = _render_chunked_tree("DefTree", "defGraph", def_items, chunk_size=256)
    (index_dir / "Defs.lean").write_text(
        "import AusLaw.Kernel.Check\n\n"
        "set_option maxHeartbeats 8000000\n\n"
        "namespace AusLaw.Index.Defs\n\n"
        "open AusLaw.Kernel\n\n"
        f"{def_tree_code}\n"
        "theorem def_graph_valid : isValidDefTree defGraph = true :=\n"
        "  rfl\n\n"
        "end AusLaw.Index.Defs\n",
        encoding="utf-8",
    )

    act_modules: list[str] = []
    for sid in act_sids_to_emit:
        act = parsed_acts[sid]
        pmap = path_to_idx_by_act[sid]
        ordered_existing = sorted(act.provisions.keys(), key=lambda p: pmap[p])
        prov_items = [
            f"{{ pathIdx := {pmap[p]}, status := {LEAN_PROV_STATUS[act.provisions[p].status]}, "
            f"siblingCount := {min(act.provisions[p].sibling_count, 65535)} }}"
            for p in ordered_existing
        ]
        prov_tree_code = _render_chunked_tree("ProvTree", "provs", prov_items, chunk_size=256)
        mod_name = f"AusLaw.Acts.{sid}"
        act_modules.append(mod_name)
        (acts_dir / f"{sid}.lean").write_text(
            "import AusLaw.Kernel.Check\n\n"
            "set_option maxHeartbeats 8000000\n\n"
            f"namespace {mod_name}\n\n"
            "open AusLaw.Kernel\n\n"
            f"{prov_tree_code}\n"
            "theorem provs_valid : isValidProvTree provs = true :=\n"
            "  rfl\n\n"
            f"end {mod_name}\n",
            encoding="utf-8",
        )

    by_source_act: dict[str, list[tuple[str, str, set[str]]]] = {}
    for fid in sorted(candidate_faults.keys()):
        frec, decl, deps = candidate_faults[fid]
        by_source_act.setdefault(frec.source_series_id, []).append((fid, decl, deps))

    proof_modules: list[str] = []
    for sid in sorted(by_source_act.keys()):
        entries = by_source_act[sid]
        imports: set[str] = {"AusLaw.Kernel.Check"}
        body_decls: list[str] = []
        for _, decl, deps in entries:
            imports.update(deps)
            body_decls.append(decl)
        import_block = "\n".join(f"import {imp}" for imp in sorted(imports))
        pmod = f"AusLaw.Proofs.{sid}"
        proof_modules.append(pmod)
        (proofs_dir / f"{sid}.lean").write_text(
            f"{import_block}\n\n"
            "set_option maxHeartbeats 8000000\n\n"
            f"namespace {pmod}\n\n"
            "open AusLaw.Kernel\n\n"
            + "\n".join(body_decls)
            + f"\nend {pmod}\n",
            encoding="utf-8",
        )

    gen_imports = (
        ["AusLaw", "AusLaw.Index.Acts", "AusLaw.Index.Defs"]
        + act_modules
        + proof_modules
        + list(extra_modules)
    )
    (root_dir / "AusLawGen.lean").write_text(
        "\n".join(f"import {m}" for m in gen_imports) + "\n",
        encoding="utf-8",
    )

    snap_dir = root_dir / "data" / "snapshots" / snapshot_date
    snap_dir.mkdir(parents=True, exist_ok=True)
    symbols_payload: dict[str, Any] = {
        "snapshot_date": snapshot_date,
        "indexed_series_in_lean": len(index_series),
        "emitted_act_modules": len(act_modules),
        "emitted_proof_modules": len(proof_modules),
        "candidate_proved_count": len(candidate_faults),
    }
    (snap_dir / "symbols_summary.json").write_text(
        json.dumps(symbols_payload, indent=2),
        encoding="utf-8",
    )

    ordered_candidates = [candidate_faults[k][0] for k in sorted(candidate_faults.keys())]
    cand_path = snap_dir / "proved_candidates.json"
    cand_path.write_text(
        json.dumps([c.to_dict() for c in ordered_candidates], indent=2),
        encoding="utf-8",
    )
    return ordered_candidates, cand_path
