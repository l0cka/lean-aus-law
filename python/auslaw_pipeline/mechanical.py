#!/usr/bin/env python3
from collections import defaultdict

from auslaw_pipeline.citations import TitleIndex, is_amending_like_title, normalize_act_title
from auslaw_pipeline.models import (
    ActStatus,
    CompilationRecord,
    FaultRecord,
    ParsedAct,
    ResolvedCitation,
    human_citation,
    make_fault_id,
)


def _term_variants(norm_term: str) -> set[str]:
    variants = {norm_term}
    if norm_term.endswith("ies") and len(norm_term) > 4:
        variants.add(norm_term[:-3] + "y")
    if norm_term.endswith("es") and len(norm_term) > 3:
        variants.add(norm_term[:-2])
    if norm_term.endswith("s") and len(norm_term) > 2:
        variants.add(norm_term[:-1])
    if norm_term.endswith("ed") and len(norm_term) > 4:
        variants.add(norm_term[:-2])
        variants.add(norm_term[:-1])
    if norm_term.endswith("ing") and len(norm_term) > 5:
        variants.add(norm_term[:-3])
        variants.add(norm_term[:-3] + "e")
    return variants


def collect_mechanical_faults(
    snapshot_date: str,
    compilations: dict[str, CompilationRecord],
    parsed_acts: dict[str, ParsedAct],
    citations: list[ResolvedCitation],
    title_index: TitleIndex,
) -> list[FaultRecord]:
    faults: dict[str, FaultRecord] = {}

    for series_id in sorted(parsed_acts.keys()):
        act = parsed_acts[series_id]
        comp = compilations.get(series_id)
        comp_id = act.compilation_id
        reg_url = f"https://www.legislation.gov.au/{comp_id}"
        act_ctx = (
            "transitional"
            if is_amending_like_title(normalize_act_title(act.act_title))
            else "operative"
        )

        if comp is not None and comp.has_unincorporated_amendments:
            fid = make_fault_id(
                "mechanical",
                "unincorporated_commenced_amendments",
                series_id,
                "/",
                None,
                None,
                comp_id,
            )
            faults[fid] = FaultRecord(
                fault_id=fid,
                snapshot_date=snapshot_date,
                basis="mechanical",
                context=act_ctx,
                family="lifecycle",
                kind="unincorporated_commenced_amendments",
                source_series_id=series_id,
                source_compilation_id=comp_id,
                source_act_title=act.act_title,
                source_path="/",
                source_citation=human_citation(act.act_title, "/"),
                register_url=reg_url,
                raw_reference_text=f"Compilation {comp.compilation_number} ({comp_id})",
                sentence_context=f"Compilation {comp.compilation_number} ({comp_id})",
                target_series_id=None,
                target_act_title=None,
                target_path=None,
                evidence="Federal Register flags commenced unincorporated amendments on active compilation",
                lean_theorem=None,
            )

        for ef in act.endnote_findings:
            spath = ef.canonical_path or "/"
            fid = make_fault_id(
                "mechanical",
                ef.kind,
                series_id,
                spath,
                None,
                None,
                ef.raw_text,
            )
            faults[fid] = FaultRecord(
                fault_id=fid,
                snapshot_date=snapshot_date,
                basis="mechanical",
                context=act_ctx,
                family="editorial",
                kind=ef.kind,
                source_series_id=series_id,
                source_compilation_id=comp_id,
                source_act_title=act.act_title,
                source_path=spath,
                source_citation=human_citation(act.act_title, spath),
                register_url=reg_url,
                raw_reference_text=ef.raw_text,
                sentence_context=ef.raw_text[:360],
                target_series_id=None,
                target_act_title=None,
                target_path=None,
                evidence=ef.evidence,
                lean_theorem=None,
            )

        defs_by_section_term: dict[tuple[str, str], list[str]] = defaultdict(list)
        all_defined_terms: set[str] = set()
        for d in act.definitions:
            all_defined_terms.add(d.normalized_term)
            sec_root = d.source_path.split("/def/")[0]
            defs_by_section_term[(sec_root, d.normalized_term)].append(d.text)

        for (sec_root, norm_term), texts in sorted(defs_by_section_term.items()):
            if len(norm_term) < 3 or norm_term.replace(".", "").isdigit():
                continue
            unique_texts = list(dict.fromkeys(texts))
            if len(unique_texts) > 1:
                raw_span = f"{norm_term} ({len(unique_texts)} distinct definitions in {sec_root})"
                fid = make_fault_id(
                    "mechanical",
                    "duplicate_definition_in_scope",
                    series_id,
                    sec_root,
                    None,
                    None,
                    raw_span,
                )
                faults[fid] = FaultRecord(
                    fault_id=fid,
                    snapshot_date=snapshot_date,
                    basis="mechanical",
                    context=act_ctx,
                    family="definition",
                    kind="duplicate_definition_in_scope",
                    source_series_id=series_id,
                    source_compilation_id=comp_id,
                    source_act_title=act.act_title,
                    source_path=sec_root,
                    source_citation=human_citation(act.act_title, sec_root),
                    register_url=reg_url,
                    raw_reference_text=raw_span,
                    sentence_context=" || ".join(t[:160] for t in unique_texts[:2]),
                    target_series_id=None,
                    target_act_title=None,
                    target_path=None,
                    evidence=f"Term '{norm_term}' defined {len(unique_texts)} times with distinct text in {sec_root}",
                    lean_theorem=None,
                )

        if act.has_dictionary and len(all_defined_terms) >= 10:
            seen_missing: set[tuple[str, str]] = set()
            for usage in act.asterisked_usages:
                if any(v in all_defined_terms for v in _term_variants(usage.normalized_term)):
                    continue
                key = (usage.source_path, usage.normalized_term)
                if key in seen_missing:
                    continue
                seen_missing.add(key)
                raw_span = f"*{usage.term}"
                fid = make_fault_id(
                    "mechanical",
                    "missing_dictionary_term",
                    series_id,
                    usage.source_path,
                    None,
                    None,
                    raw_span,
                )
                faults[fid] = FaultRecord(
                    fault_id=fid,
                    snapshot_date=snapshot_date,
                    basis="mechanical",
                    context=act_ctx,
                    family="definition",
                    kind="missing_dictionary_term",
                    source_series_id=series_id,
                    source_compilation_id=comp_id,
                    source_act_title=act.act_title,
                    source_path=usage.source_path,
                    source_citation=human_citation(act.act_title, usage.source_path),
                    register_url=reg_url,
                    raw_reference_text=raw_span,
                    sentence_context=usage.snippet[:360],
                    target_series_id=None,
                    target_act_title=None,
                    target_path=None,
                    evidence=(
                        f"Asterisked defined-term marker '*{usage.term}' has no matching entry "
                        f"among {len(all_defined_terms)} definitions in Act Dictionary"
                    ),
                    lean_theorem=None,
                )

    for cit in citations:
        if not cit.used_historical_title:
            continue
        target_rec = title_index.by_id.get(cit.target_series_id)
        if target_rec is None or target_rec.status_as_of != ActStatus.IN_FORCE:
            continue
        reg_url = f"https://www.legislation.gov.au/{cit.source_compilation_id}"
        fid = make_fault_id(
            "mechanical",
            "outdated_short_title_ref",
            cit.source_series_id,
            cit.source_path,
            cit.target_series_id,
            cit.target_path,
            cit.cited_title_text,
        )
        faults[fid] = FaultRecord(
            fault_id=fid,
            snapshot_date=snapshot_date,
            basis="mechanical",
            context=cit.source_context,
            family="lifecycle",
            kind="outdated_short_title_ref",
            source_series_id=cit.source_series_id,
            source_compilation_id=cit.source_compilation_id,
            source_act_title=cit.source_act_title,
            source_path=cit.source_path,
            source_citation=human_citation(cit.source_act_title, cit.source_path),
            register_url=reg_url,
            raw_reference_text=cit.raw_text,
            sentence_context=cit.sentence_context,
            target_series_id=cit.target_series_id,
            target_act_title=cit.target_act_title,
            target_path=cit.target_path,
            evidence=(
                f"Cites in-force Act '{cit.target_act_title}' ({cit.target_series_id}) "
                f"by superseded historical Short Title '{cit.cited_title_text}'"
            ),
            lean_theorem=None,
        )

    return [faults[k] for k in sorted(faults.keys())]
