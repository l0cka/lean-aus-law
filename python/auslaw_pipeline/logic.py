#!/usr/bin/env python3
from dataclasses import dataclass
import re

from auslaw_pipeline.citations import (
    TitleIndex,
    _classify_context,
    is_amending_like_title,
    normalize_act_title,
)
from auslaw_pipeline.models import (
    ActStatus,
    ParsedAct,
    ProvisionStatus,
    SegmentKind,
    format_path,
    parse_path,
)

RE_EXT_DEF_IMPORT = re.compile(
    r"^(?:[\"\u201c]?[A-Za-z0-9][A-Za-z0-9 \-/()'\u2019]{0,90}[\"\u201d]?)"
    r"(?:,\s+(?:in\s+relation\s+to|of\s+a|for\s+a)[^,.;]{1,90},)?"
    r"\s+has\s+the\s+same\s+meaning\s+as\s+"
    r"(?:(?:a|an|the)\s+)?(?:(?P<other_term>[A-Za-z][A-Za-z0-9 \-/']{1,60}?)\s+(?:has\s+)?)?"
    r"in\s+(?:the\s+)?(?P<title>[A-Z][A-Za-z0-9 ()'\u2019\-—–]+?\b(?:18|19|20)[0-9]{2})\b"
    r"(?P<tail>[^.]{0,120})?\.?\s*$",
    re.IGNORECASE,
)

RE_INT_DEF_REDIRECT = re.compile(
    r"^(?:[\"\u201c]?[A-Za-z0-9][A-Za-z0-9 \-/()']{0,70}[\"\u201d]?)\s+"
    r"(?:means|has\s+the\s+same\s+meaning\s+as)\s+"
    r"(?:(?:a|an|the)\s+)?(?P<target>[A-Za-z][A-Za-z0-9 \-']{1,60})\s*\.\s*$",
    re.IGNORECASE,
)

RE_INT_DEF_SIGNPOST = re.compile(
    r"^(?:[\"\u201c]?[A-Za-z0-9][A-Za-z0-9 \-/()']{0,70}[\"\u201d]?)\s*:\s*see\s+"
    r"(?:the\s+definition\s+of\s+)?(?:(?:a|an|the)\s+)?(?P<target>[A-Za-z][A-Za-z0-9 \-']{1,60})\s*\.\s*$",
    re.IGNORECASE,
)

RE_AMOUNT_SPEC = (
    r"(?:"
    r"\$(?P<aud_num>[0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)"
    r"(?:\s*(?P<aud_mult>million|billion|thousand))?"
    r"|(?P<pct_num>[0-9]+(?:\.[0-9]{1,2})?)\s*(?:%|per\s*cent|percent)\b"
    r"|(?P<unit_num>[0-9]{1,3}(?:,[0-9]{3})*|[0-9]+)\s+"
    r"(?P<unit_name>days?|months?|years?|weeks?|penalty\s+units?)\b"
    r")"
)

RE_BOUND_PRE = re.compile(
    r"\b(?P<op>"
    r"not\s+more\s+than|no\s+more\s+than|at\s+most|not\s+exceeding|does\s+not\s+exceed|up\s+to|"
    r"not\s+less\s+than|no\s+less\s+than|at\s+least|"
    r"more\s+than|greater\s+than|exceeding|exceeds|"
    r"less\s+than|fewer\s+than|under|below|over|above"
    r")\s+" + RE_AMOUNT_SPEC,
    re.IGNORECASE,
)

RE_BOUND_POST = re.compile(
    RE_AMOUNT_SPEC + r"\s+or\s+(?P<op>more|greater|less|fewer)\b",
    re.IGNORECASE,
)

RE_ADJACENT_CONJ = re.compile(r"^\s*(?:and|but)\s+(?:is\s+|be\s+|of\s+|for\s+)?$", re.IGNORECASE)
RE_OTHERWISE = re.compile(r"\b(?:otherwise|in\s+any\s+other\s+case|equal(?:s|\s+to)?|exactly)\b", re.IGNORECASE)
RE_OUTCOME_MARKER = re.compile(r"(?:[—–]|\bthe\s+(?:fee|rate|amount|penalty|limit|threshold|maximum|minimum|period|charge|levy|tax|offset|rebate)\s+is\b|\bmust\b|\bmay\b|\bis\s+\$|\bis\s+[0-9])", re.IGNORECASE)
RE_CONJ_END = re.compile(r"(?:;\s*and|\band)\s*$", re.IGNORECASE)
RE_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "the",
        "of",
        "to",
        "in",
        "for",
        "on",
        "by",
        "is",
        "be",
        "are",
        "or",
        "and",
        "if",
        "at",
        "than",
        "not",
        "no",
        "more",
        "less",
        "least",
        "most",
        "under",
        "over",
        "exceeds",
        "exceeding",
        "up",
        "days",
        "day",
        "months",
        "month",
        "years",
        "year",
        "weeks",
        "week",
        "penalty",
        "units",
        "unit",
        "percent",
        "cent",
    }
)


@dataclass(frozen=True, slots=True)
class NumericBound:
    side: str
    value: int
    inclusive: bool
    unit: str
    scale: int
    display: str
    start: int
    end: int


@dataclass(frozen=True, slots=True)
class DefRedirectFinding:
    kind: str
    source_series_id: str
    source_compilation_id: str
    source_act_title: str
    source_path: str
    context: str
    raw_text: str
    sentence_context: str
    target_series_id: str
    target_act_title: str
    src_key: tuple[str, str]
    tgt_key: tuple[str, str]
    cycle_keys: tuple[tuple[str, str], ...]
    evidence: str


@dataclass(frozen=True, slots=True)
class IntervalFinding:
    kind: str
    source_series_id: str
    source_compilation_id: str
    source_act_title: str
    source_path: str
    context: str
    raw_text: str
    sentence_context: str
    unit: str
    lo1: tuple[int, bool] | None
    hi1: tuple[int, bool] | None
    lo2: tuple[int, bool] | None
    hi2: tuple[int, bool] | None
    witness: int | None
    evidence: str


@dataclass(slots=True)
class LogicAnalysisResult:
    def_entries: dict[tuple[str, str], tuple[str, str] | None]
    def_findings: list[DefRedirectFinding]
    interval_findings: list[IntervalFinding]


ANAPHOR_TARGETS = frozenset(
    {
        "that expression",
        "that term",
        "the same expression",
        "the same term",
        "that phrase",
        "it",
    }
)


def _norm_term(raw: str) -> str:
    cleaned = raw.replace("\xa0", " ").replace("\u2011", "-").replace("\u2019", "'")
    cleaned = re.sub(r"\s+", " ", cleaned).strip("*\"'\u201c\u201d.,:;() ")
    return cleaned.lower()


def _term_variants(norm: str) -> tuple[str, ...]:
    bases: list[str] = [norm]
    m_par = re.match(r"^([^(]{2,80}?)\s*\(([^)]{2,80})\)$", norm)
    if m_par:
        outer = m_par.group(1).strip()
        inner = m_par.group(2).strip()
        if outer and outer not in bases:
            bases.append(outer)
        if inner and inner not in bases:
            bases.append(inner)
    out: list[str] = []
    for b in bases:
        if b not in out:
            out.append(b)
        if b.endswith("s") and len(b) > 3 and b[:-1] not in out:
            out.append(b[:-1])
        elif len(b) > 2 and (b + "s") not in out:
            out.append(b + "s")
    return tuple(out)


def _norm_haystack(raw: str) -> str:
    return raw.replace("\xa0", " ").replace("\u2011", "-").replace("\u2019", "'").lower()


def _term_appears_anywhere_in_act(
    target_act: ParsedAct,
    term: str,
    cache: dict[tuple[str, str], bool],
) -> bool:
    ckey = (target_act.series_id, term)
    if ckey in cache:
        return cache[ckey]
    escaped = "|".join(re.escape(v) for v in _term_variants(term))
    pat = re.compile(rf"(?<![a-z0-9])(?:{escaped})(?![a-z0-9])")
    found = False
    for pnode in target_act.provisions.values():
        if pnode.status != ProvisionStatus.ACTIVE:
            continue
        if pnode.heading and pat.search(_norm_haystack(pnode.heading)):
            found = True
            break
        if pnode.text and pat.search(_norm_haystack(pnode.text)):
            found = True
            break
    cache[ckey] = found
    return found


def _analyze_definitions(
    parsed_acts: dict[str, ParsedAct],
    title_index: TitleIndex,
) -> tuple[dict[tuple[str, str], tuple[str, str] | None], list[DefRedirectFinding]]:
    defined_terms_by_act: dict[str, set[str]] = {}
    for sid, act in parsed_acts.items():
        terms: set[str] = set()
        for d in act.definitions:
            if d.normalized_term:
                terms.add(d.normalized_term)
        defined_terms_by_act[sid] = terms

    pure_edges: dict[tuple[str, str], tuple[tuple[str, str], str, str, str, str, str]] = {}
    phantom_findings: list[DefRedirectFinding] = []
    phantom_entries: dict[tuple[str, str], tuple[str, str] | None] = {}
    inline_cache: dict[tuple[str, str], bool] = {}

    for sid in sorted(parsed_acts.keys()):
        act = parsed_acts[sid]
        if is_amending_like_title(normalize_act_title(act.act_title)):
            continue
        for d in act.definitions:
            src_term = d.normalized_term
            if not src_term or len(src_term) < 2:
                continue
            txt = d.text.strip()
            if not txt:
                continue

            m_ext = RE_EXT_DEF_IMPORT.search(txt)
            if m_ext:
                raw_title = m_ext.group("title").strip()
                hit = title_index.resolve_title(raw_title)
                if hit is not None:
                    trec, _, _ = hit
                    if (
                        trec.status_as_of == ActStatus.IN_FORCE
                        and trec.series_id != sid
                        and trec.series_id in parsed_acts
                    ):
                        other_raw = m_ext.group("other_term")
                        if other_raw:
                            norm_other = _norm_term(other_raw)
                            tgt_term = src_term if norm_other in ANAPHOR_TARGETS else norm_other
                        else:
                            tgt_term = src_term
                        if (
                            tgt_term
                            and len(tgt_term) >= 2
                            and not any(
                                w in tgt_term.split()
                                for w in ("section", "subsection", "part", "division", "schedule", "clause", "act")
                            )
                        ):
                            tail = (m_ext.group("tail") or "").strip()
                            is_pure = not tail or tail in (".", ";")
                            src_key = (sid, src_term)
                            tgt_key = (trec.series_id, tgt_term)
                            ctx = _classify_context(act, d.source_path, txt)
                            if is_pure and src_key not in pure_edges:
                                pure_edges[src_key] = (
                                    tgt_key,
                                    d.source_path,
                                    ctx,
                                    txt[:240],
                                    txt[:360],
                                    trec.name,
                                )
                            t_act = parsed_acts[trec.series_id]
                            t_terms = defined_terms_by_act.get(trec.series_id, set())
                            if (
                                len(t_terms) >= 3
                                and not any(v in t_terms for v in _term_variants(tgt_term))
                                and not _term_appears_anywhere_in_act(t_act, tgt_term, inline_cache)
                            ):
                                phantom_entries[src_key] = tgt_key
                                phantom_findings.append(
                                    DefRedirectFinding(
                                        kind="phantom_imported_definition",
                                        source_series_id=sid,
                                        source_compilation_id=act.compilation_id,
                                        source_act_title=act.act_title,
                                        source_path=d.source_path,
                                        context=ctx,
                                        raw_text=txt[:240],
                                        sentence_context=txt[:360],
                                        target_series_id=trec.series_id,
                                        target_act_title=trec.name,
                                        src_key=src_key,
                                        tgt_key=tgt_key,
                                        cycle_keys=(),
                                        evidence=(
                                            f"'{d.term}' imports definition '{tgt_term}' from "
                                            f"'{trec.name}' ({trec.series_id}), where '{tgt_term}' "
                                            f"does not appear anywhere in the active text"
                                        ),
                                    )
                                )
                continue

            m_int = RE_INT_DEF_REDIRECT.match(txt) or RE_INT_DEF_SIGNPOST.match(txt)
            if m_int:
                tgt_term = _norm_term(m_int.group("target"))
                if (
                    tgt_term
                    and len(tgt_term) >= 2
                    and tgt_term in defined_terms_by_act.get(sid, set())
                ):
                    src_key = (sid, src_term)
                    tgt_key = (sid, tgt_term)
                    if src_key not in pure_edges:
                        ctx = _classify_context(act, d.source_path, txt)
                        pure_edges[src_key] = (
                            tgt_key,
                            d.source_path,
                            ctx,
                            txt[:240],
                            txt[:360],
                            act.act_title,
                        )

    cycle_findings: list[DefRedirectFinding] = []
    seen_cycles: set[tuple[tuple[str, str], ...]] = set()
    cycle_entries: dict[tuple[str, str], tuple[str, str] | None] = {}

    for start_key in sorted(pure_edges.keys()):
        path_list: list[tuple[str, str]] = []
        pos_map: dict[tuple[str, str], int] = {}
        curr: tuple[str, str] | None = start_key
        while curr is not None and curr in pure_edges:
            if curr in pos_map:
                raw_cycle = path_list[pos_map[curr] :]
                if len(raw_cycle) < 2:
                    break
                min_i = min(range(len(raw_cycle)), key=lambda idx: raw_cycle[idx])
                canon_cycle = tuple(raw_cycle[min_i:] + raw_cycle[:min_i])
                if canon_cycle not in seen_cycles:
                    seen_cycles.add(canon_cycle)
                    head = canon_cycle[0]
                    tgt_k, spath, ctx, raw_t, sent_t, tgt_title = pure_edges[head]
                    src_act = parsed_acts[head[0]]
                    for idx_c, ck in enumerate(canon_cycle):
                        nxt_k = canon_cycle[(idx_c + 1) % len(canon_cycle)]
                        cycle_entries[ck] = nxt_k
                    chain_str = " -> ".join(f"{k[0]}:{k[1]}" for k in canon_cycle) + f" -> {head[0]}:{head[1]}"
                    cycle_findings.append(
                        DefRedirectFinding(
                            kind="circular_definition",
                            source_series_id=head[0],
                            source_compilation_id=src_act.compilation_id,
                            source_act_title=src_act.act_title,
                            source_path=spath,
                            context=ctx,
                            raw_text=raw_t,
                            sentence_context=sent_t,
                            target_series_id=tgt_k[0],
                            target_act_title=tgt_title,
                            src_key=head,
                            tgt_key=tgt_k,
                            cycle_keys=canon_cycle,
                            evidence=f"Unfounded definition cycle ({len(canon_cycle)} nodes): {chain_str}",
                        )
                    )
                break
            pos_map[curr] = len(path_list)
            path_list.append(curr)
            curr = pure_edges[curr][0]

    combined_entries: dict[tuple[str, str], tuple[str, str] | None] = {}
    combined_entries.update(phantom_entries)
    combined_entries.update(cycle_entries)
    return combined_entries, cycle_findings + phantom_findings


def _parse_amount_match(m: re.Match[str]) -> tuple[int, str, int, str] | None:
    if m.group("aud_num"):
        num_str = m.group("aud_num").replace(",", "")
        mult_raw = (m.group("aud_mult") or "").lower()
        mult = {"thousand": 1_000, "million": 1_000_000, "billion": 1_000_000_000}.get(mult_raw, 1)
        if "." in num_str:
            whole, frac = num_str.split(".", 1)
            frac_pad = (frac + "00")[:2]
            cents = (int(whole) * 100 + int(frac_pad)) * mult
        else:
            cents = int(num_str) * 100 * mult
        disp = f"${m.group('aud_num')}" + (f" {mult_raw}" if mult_raw else "")
        return cents, "AUD", 100, disp
    if m.group("pct_num"):
        num_str = m.group("pct_num")
        if "." in num_str:
            whole, frac = num_str.split(".", 1)
            frac_pad = (frac + "00")[:2]
            bp = int(whole) * 100 + int(frac_pad)
        else:
            bp = int(num_str) * 100
        return bp, "percent", 100, f"{num_str}%"
    if m.group("unit_num") and m.group("unit_name"):
        val = int(m.group("unit_num").replace(",", ""))
        uname = re.sub(r"\s+", " ", m.group("unit_name").lower()).strip()
        if uname.startswith("day"):
            return val, "days", 1, f"{val} days"
        if uname.startswith("week"):
            return val, "weeks", 1, f"{val} weeks"
        if uname.startswith("month"):
            return val, "months", 1, f"{val} months"
        if uname.startswith("year"):
            if 1850 <= val <= 2150:
                return None
            return val, "years", 1, f"{val} years"
        if uname.startswith("penalty"):
            return val, "penalty_units", 1, f"{val} penalty units"
    return None


def _extract_numeric_bounds(text: str) -> list[NumericBound]:
    bounds: list[NumericBound] = []
    used_spans: list[tuple[int, int]] = []

    def _overlaps(s: int, e: int) -> bool:
        return any(not (e <= us or s >= ue) for us, ue in used_spans)

    for m in RE_BOUND_PRE.finditer(text):
        parsed = _parse_amount_match(m)
        if parsed is None:
            continue
        val, unit, scale, disp = parsed
        op = re.sub(r"\s+", " ", m.group("op").lower()).strip()
        if op in ("not more than", "no more than", "at most", "not exceeding", "does not exceed", "up to"):
            side, inc = "hi", True
        elif op in ("less than", "fewer than", "under", "below"):
            side, inc = "hi", False
        elif op in ("not less than", "no less than", "at least"):
            side, inc = "lo", True
        else:
            side, inc = "lo", False
        bounds.append(NumericBound(side, val, inc, unit, scale, disp, m.start(), m.end()))
        used_spans.append((m.start(), m.end()))

    for m in RE_BOUND_POST.finditer(text):
        if _overlaps(m.start(), m.end()):
            continue
        parsed = _parse_amount_match(m)
        if parsed is None:
            continue
        val, unit, scale, disp = parsed
        op = m.group("op").lower()
        if op in ("more", "greater"):
            side, inc = "lo", True
        else:
            side, inc = "hi", True
        bounds.append(NumericBound(side, val, inc, unit, scale, disp, m.start(), m.end()))
        used_spans.append((m.start(), m.end()))

    bounds.sort(key=lambda b: b.start)
    return bounds


def _content_words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]{3,}", text.lower()) if w not in RE_STOPWORDS}


def _analyze_numeric_intervals(
    parsed_acts: dict[str, ParsedAct],
) -> list[IntervalFinding]:
    findings: list[IntervalFinding] = []

    for sid in sorted(parsed_acts.keys()):
        act = parsed_acts[sid]
        if is_amending_like_title(normalize_act_title(act.act_title)):
            continue

        siblings_by_parent: dict[str, list[tuple[str, str, list[NumericBound]]]] = {}
        all_siblings_by_parent: dict[str, list[str]] = {}

        for pkey in sorted(act.provisions.keys()):
            node = act.provisions[pkey]
            if node.status != ProvisionStatus.ACTIVE or not node.text:
                continue
            txt = node.text.strip()
            segs = parse_path(pkey)
            if (
                len(segs) >= 2
                and segs[-1].kind in (SegmentKind.PARAGRAPH, SegmentKind.SUBPARAGRAPH, SegmentKind.SUBSECTION, SegmentKind.SUBCLAUSE)
                and not any(s.kind == SegmentKind.DEFINITION for s in segs)
            ):
                parent_path = format_path(segs[:-1])
                all_siblings_by_parent.setdefault(parent_path, []).append(txt)
            bounds = _extract_numeric_bounds(txt)
            if not bounds:
                continue

            for idx in range(len(bounds) - 1):
                b1 = bounds[idx]
                b2 = bounds[idx + 1]
                if b1.unit != b2.unit or b1.side == b2.side:
                    continue
                between = txt[b1.end : b2.start]
                if not RE_ADJACENT_CONJ.match(between):
                    continue
                lo_b = b1 if b1.side == "lo" else b2
                hi_b = b2 if b1.side == "lo" else b1
                if hi_b.value < lo_b.value or (
                    hi_b.value == lo_b.value and not (lo_b.inclusive and hi_b.inclusive)
                ):
                    ctx = _classify_context(act, pkey, txt)
                    span = txt[b1.start : b2.end].strip()
                    lo_op = ">=" if lo_b.inclusive else ">"
                    hi_op = "<=" if hi_b.inclusive else "<"
                    findings.append(
                        IntervalFinding(
                            kind="unsatisfiable_numeric_interval",
                            source_series_id=sid,
                            source_compilation_id=act.compilation_id,
                            source_act_title=act.act_title,
                            source_path=pkey,
                            context=ctx,
                            raw_text=span[:240],
                            sentence_context=txt[:360],
                            unit=lo_b.unit,
                            lo1=(lo_b.value, lo_b.inclusive),
                            hi1=(hi_b.value, hi_b.inclusive),
                            lo2=None,
                            hi2=None,
                            witness=None,
                            evidence=(
                                f"Conjunctive bounds require x {lo_op} {lo_b.display} and "
                                f"x {hi_op} {hi_b.display} ({lo_b.unit}), which has no solution"
                            ),
                        )
                    )

            if (
                len(segs) >= 2
                and segs[-1].kind in (SegmentKind.PARAGRAPH, SegmentKind.SUBPARAGRAPH, SegmentKind.SUBSECTION, SegmentKind.SUBCLAUSE)
                and not any(s.kind == SegmentKind.DEFINITION for s in segs)
            ):
                parent_path = format_path(segs[:-1])
                siblings_by_parent.setdefault(parent_path, []).append((pkey, txt, bounds))

        for parent_path, sibs in siblings_by_parent.items():
            if len(sibs) < 2:
                continue
            sibs.sort(
                key=lambda item: [
                    int(p) if p.isdigit() else p.lower()
                    for p in re.split(r"([0-9]+)", item[0])
                ]
            )
            parent_has_otherwise = any(
                RE_OTHERWISE.search(t) for t in all_siblings_by_parent.get(parent_path, ())
            )

            for idx in range(len(sibs) - 1):
                p1, t1, bs1 = sibs[idx]
                p2, t2, bs2 = sibs[idx + 1]
                if len(bs1) != 1 or len(bs2) != 1:
                    continue
                b1, b2 = bs1[0], bs2[0]
                if b1.unit != b2.unit or b1.value != b2.value:
                    continue
                if b1.side == "hi" and b2.side == "lo":
                    upper_p, upper_t, upper_b = p1, t1, b1
                    lower_p, lower_t, lower_b = p2, t2, b2
                elif b1.side == "lo" and b2.side == "hi":
                    upper_p, upper_t, upper_b = p2, t2, b2
                    lower_p, lower_t, lower_b = p1, t1, b1
                else:
                    continue

                if RE_CONJ_END.search(upper_t) or RE_CONJ_END.search(lower_t):
                    continue
                if not (RE_OUTCOME_MARKER.search(upper_t) and RE_OUTCOME_MARKER.search(lower_t)):
                    continue
                pre1 = _content_words(upper_t[: upper_b.start])
                pre2 = _content_words(lower_t[: lower_b.start])
                if len(pre1 & pre2) < 1 and not (
                    upper_t.lower().lstrip("()0123456789abcdefghijklmnopqrstuvwxyz ").startswith("if ")
                    and lower_t.lower().lstrip("()0123456789abcdefghijklmnopqrstuvwxyz ").startswith("if ")
                ):
                    continue

                w = upper_b.value
                ctx = _classify_context(act, upper_p, f"{upper_t} | {lower_t}")

                if not upper_b.inclusive and not lower_b.inclusive:
                    if parent_has_otherwise:
                        continue
                    covered_elsewhere = False
                    for op, ot, obs in sibs:
                        if op in (upper_p, lower_p):
                            continue
                        for ob in obs:
                            if ob.unit == upper_b.unit and ob.value == w and ob.inclusive:
                                covered_elsewhere = True
                    if covered_elsewhere:
                        continue
                    findings.append(
                        IntervalFinding(
                            kind="numeric_boundary_gap",
                            source_series_id=sid,
                            source_compilation_id=act.compilation_id,
                            source_act_title=act.act_title,
                            source_path=upper_p,
                            context=ctx,
                            raw_text=f"< {upper_b.display} vs > {lower_b.display} (missing {upper_b.display})",
                            sentence_context=f"{upper_t[:170]} || {lower_t[:170]}",
                            unit=upper_b.unit,
                            lo1=None,
                            hi1=(w, False),
                            lo2=(w, False),
                            hi2=None,
                            witness=w,
                            evidence=(
                                f"Sibling clauses {upper_p} (< {upper_b.display}) and {lower_p} "
                                f"(> {lower_b.display}) leave exact boundary value {upper_b.display} uncovered"
                            ),
                        )
                    )
                elif upper_b.inclusive and lower_b.inclusive:
                    after1 = upper_t[upper_b.end :].strip().lower()
                    after2 = lower_t[lower_b.end :].strip().lower()
                    if not after1 or not after2 or after1 == after2:
                        continue
                    findings.append(
                        IntervalFinding(
                            kind="numeric_boundary_overlap",
                            source_series_id=sid,
                            source_compilation_id=act.compilation_id,
                            source_act_title=act.act_title,
                            source_path=upper_p,
                            context=ctx,
                            raw_text=f"<= {upper_b.display} vs >= {lower_b.display} (collides at {upper_b.display})",
                            sentence_context=f"{upper_t[:170]} || {lower_t[:170]}",
                            unit=upper_b.unit,
                            lo1=None,
                            hi1=(w, True),
                            lo2=(w, True),
                            hi2=None,
                            witness=w,
                            evidence=(
                                f"Sibling clauses {upper_p} (<= {upper_b.display}) and {lower_p} "
                                f"(>= {lower_b.display}) both trigger at exact boundary value {upper_b.display}"
                            ),
                        )
                    )

    return findings


def analyze_logical_contradictions(
    parsed_acts: dict[str, ParsedAct],
    title_index: TitleIndex,
) -> LogicAnalysisResult:
    def_entries, def_findings = _analyze_definitions(parsed_acts, title_index)
    interval_findings = _analyze_numeric_intervals(parsed_acts)
    return LogicAnalysisResult(
        def_entries=def_entries,
        def_findings=def_findings,
        interval_findings=interval_findings,
    )
