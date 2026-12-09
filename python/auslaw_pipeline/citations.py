#!/usr/bin/env python3
import re

from auslaw_pipeline.models import (
    ActRecord,
    ActStatus,
    ParsedAct,
    ProvisionStatus,
    ResolvedCitation,
    Segment,
    SegmentKind,
    format_path,
    parse_path,
)

AMENDING_TITLE_RE = re.compile(
    r"\b(?:"
    r"amendments?|"
    r"repeal|"
    r"statute\s+law\s+revision|"
    r"consequential|"
    r"transitional|"
    r"validation|"
    r"restructuring|"
    r"omnibus"
    r")\b",
    re.IGNORECASE,
)

NON_CTH_MARKERS: tuple[str, ...] = (
    "(nsw)",
    "(vic)",
    "(qld)",
    "(wa)",
    "(sa)",
    "(tas)",
    "(act)",
    "(nt)",
    "(uk)",
    "(imp)",
    "(nz)",
    "of new south wales",
    "of victoria",
    "of queensland",
    "of western australia",
    "of south australia",
    "of tasmania",
    "of the northern territory",
    "of the australian capital territory",
    "of a state",
    "of a territory",
    "of that state",
    "of that territory",
    "of the united kingdom",
)

HISTORICAL_CONTEXT_RE = re.compile(
    r"\b(?:"
    r"repeal(?:ed|s|ing)?|"
    r"ceas(?:ed|es|ing)\s+to\s+be\s+in\s+force|"
    r"former(?:ly)?|"
    r"prior\s+to|"
    r"immediately\s+before|"
    r"as\s+in\s+force\s+(?:on|at|before|immediately)|"
    r"had\s+not\s+been\s+(?:repealed|enacted|amended)|"
    r"were\s+still\s+in\s+force|"
    r"continued?\s+(?:in\s+force|to\s+apply)|"
    r"despite\s+its\s+repeal|"
    r"amended\s+by|"
    r"enacted\s+by|"
    r"inserted\s+by|"
    r"substituted\s+by|"
    r"omitted\s+by|"
    r"as\s+if\s+"
    r")\b",
    re.IGNORECASE,
)

QUOTED_SPAN_RE = re.compile(r'(?:"[^"]{1,600}"|\u201c[^\u201d]{1,600}\u201d)')

SENTENCE_SPLIT_RE = re.compile(r"(?<=[.;:])\s+")

EXTERNAL_DOC_HINT_RE = re.compile(
    r"\b(?:"
    r"Act\s+(?:18|19|20)[0-9]{2}|"
    r"Regulations?\s+(?:19|20)[0-9]{2}|"
    r"Rules?\s+(?:19|20)[0-9]{2}|"
    r"GST\s+Act|Corporations\s+Act|Social\s+Security\s+Act|"
    r"Income\s+Tax\s+Assessment\s+Act|Taxation\s+Administration\s+Act|"
    r"ITAA\s+19(?:36|97)|Family\s+Assistance\s+(?:Administration\s+)?Act|"
    r"Bankruptcy\s+Act|Fair\s+Work\s+Act|ASIC\s+Act|Privacy\s+Act|"
    r"Veterans'\s+Entitlements\s+Act|Aged\s+Care\s+Act|"
    r"Constitution|"
    r"Criminal\s+Code|"
    r"Australian\s+Consumer\s+Law|"
    r"Agreement|Convention|Treaty|Protocol|Charter|Ordinance|Standard|Code\s+of"
    r")\b"
)

EXTERNAL_PROVISION_REF_RE = re.compile(
    r"\b(section|subsection|paragraph|subparagraph|clause|subclause|Schedule)\s+"
    r"([0-9]+[A-Za-z0-9.\-]*(?:\([0-9A-Za-z.\-]+\)){0,4})(?!\()"
    r"(?:\s+(?:of|in)\s+Schedule\s+([0-9]+[A-Za-z0-9.\-]*))?"
    r"\s+(?:of|to)\s+the\s+"
    r"([A-Z][A-Za-z0-9 ,()'\-\u2019]{1,110}?\s+"
    r"(?:Act(?:\s+\(No\.\s*[0-9]+\))?\s+(?:18|19|20)[0-9]{2}"
    r"|Regulations\s+(?:19|20)[0-9]{2}"
    r"|Rules\s+(?:19|20)[0-9]{2})"
    r"|Constitution\b"
    r"|Criminal\s+Code\b"
    r"|Australian\s+Consumer\s+Law\b)"
)

STANDALONE_ACT_REF_RE = re.compile(
    r"\b(?:under|within\s+the\s+meaning\s+of|in\s+accordance\s+with|pursuant\s+to|see)\s+the\s+"
    r"([A-Z][A-Za-z0-9 ,()'\-\u2019]{2,110}?\s+"
    r"(?:Act(?:\s+\(No\.\s*[0-9]+\))?\s+(?:18|19|20)[0-9]{2}"
    r"|Regulations\s+(?:19|20)[0-9]{2}))"
)

EXPLICIT_INTERNAL_RE = re.compile(
    r"\b(section|subsection|paragraph|subparagraph)\s+"
    r"([0-9]+[A-Za-z0-9.\-]*(?:\([0-9A-Za-z.\-]+\)){0,4})(?!\()"
    r"(?:\s+(?:of|in)\s+(this\s+Act|Schedule\s+[0-9]+[A-Za-z0-9.\-]*))?"
    r"(?!\s*(?:of|to|in)\s+(?:the\b|that\b|an?\b|any\b|another\b|such\b|each\b|either\b|Part\b|Division\b|Schedule\b))"
    r"(?!\s*[-–—]\s*[0-9])"
)

SCHEDULE_CLAUSE_INTERNAL_RE = re.compile(
    r"\b(clause|subclause|section)\s+"
    r"([0-9]+[A-Za-z0-9.\-]*(?:\([0-9A-Za-z.\-]+\)){0,3})"
    r"\s+of\s+Schedule\s+([0-9]+[A-Za-z0-9.\-]*)"
    r"(?:\s+to\s+this\s+Act)?"
    r"(?!\s+(?:to|of)\s+(?:the\b|that\b|an?\b|another\b))"
)

RELATIVE_INTERNAL_RE = re.compile(
    r"\b(subsection|paragraph|subparagraph)\s+"
    r"(\([0-9A-Za-z.\-]+\)(?:\([0-9A-Za-z.\-]+\)){0,3})"
    r"(?:\s+of\s+(this\s+(?:section|subsection|paragraph|clause)))?"
    r"(?!\s+of\s+(?:section\b|subsection\b|paragraph\b|clause\b|subclause\b|item\b|subitem\b|"
    r"regulation\b|subregulation\b|rule\b|article\b|Part\b|Division\b|Schedule\b|"
    r"that\b|the\b|an?\b|any\b|another\b|such\b|each\b|either\b|both\b))"
)

PAREN_TOKEN_RE = re.compile(r"\(([0-9A-Za-z.\-]+)\)")


def normalize_act_title(raw: str) -> str:
    txt = raw.replace("\u2019", "'").replace("\u2011", "-").replace("\xa0", " ")
    txt = re.sub(r"\s+", " ", txt).strip(" ,.;:()")
    return txt.lower()


def is_amending_like_title(norm_title: str) -> bool:
    return bool(AMENDING_TITLE_RE.search(norm_title))


class TitleIndex:
    def __init__(self, series_records: list[ActRecord]) -> None:
        self.by_id: dict[str, ActRecord] = {r.series_id: r for r in series_records}
        self.current_names: dict[str, ActRecord] = {}
        self.historical_names: dict[str, ActRecord] = {}
        self.shorthand: dict[str, tuple[ActRecord, tuple[Segment, ...]]] = {}

        sorted_recs = sorted(
            series_records,
            key=lambda r: (
                0 if r.status_as_of == ActStatus.IN_FORCE else 1,
                -(int(r.making_date[:4]) if r.making_date and r.making_date[:4].isdigit() else 0),
                r.series_id,
            ),
        )
        for rec in sorted_recs:
            nt = normalize_act_title(rec.name)
            if nt and nt not in self.current_names:
                self.current_names[nt] = rec
            if nt == "commonwealth of australia constitution act":
                self.shorthand["constitution"] = (rec, ())
            elif nt == "criminal code act 1995":
                self.shorthand["criminal code"] = (
                    rec,
                    (Segment(SegmentKind.SCHEDULE, "1"),),
                )
            elif nt == "competition and consumer act 2010":
                self.shorthand["australian consumer law"] = (
                    rec,
                    (Segment(SegmentKind.SCHEDULE, "2"),),
                )

        for rec in sorted_recs:
            for hname in rec.historical_names:
                nh = normalize_act_title(hname)
                if nh and nh not in self.current_names and nh not in self.historical_names:
                    self.historical_names[nh] = rec

    def resolve_title(
        self, raw_title: str
    ) -> tuple[ActRecord, bool, tuple[Segment, ...]] | None:
        nt = normalize_act_title(raw_title)
        if nt in self.shorthand:
            rec, prefix = self.shorthand[nt]
            return rec, False, prefix
        if nt in self.current_names:
            return self.current_names[nt], False, ()
        if nt in self.historical_names:
            return self.historical_names[nt], True, ()
        return None


def _build_explicit_path(
    kind_word: str,
    designator: str,
    root_prefix: tuple[Segment, ...],
) -> str | None:
    kw = kind_word.lower()
    if kw == "schedule":
        base = designator.split("(")[0].strip()
        return format_path((Segment(SegmentKind.SCHEDULE, base),))

    first_paren = designator.find("(")
    if first_paren == -1:
        base_num = designator.strip().rstrip(".")
        parens: list[str] = []
    else:
        base_num = designator[:first_paren].strip().rstrip(".")
        parens = PAREN_TOKEN_RE.findall(designator[first_paren:])

    if not base_num:
        return None

    unit_kind = SegmentKind.CLAUSE if kw in ("clause", "subclause") else SegmentKind.SECTION
    sub_kind = SegmentKind.SUBCLAUSE if unit_kind == SegmentKind.CLAUSE else SegmentKind.SUBSECTION

    segs: list[Segment] = list(root_prefix) + [Segment(unit_kind, base_num)]
    if kw in ("section", "clause") and not parens:
        return format_path(tuple(segs))

    if kw in ("subsection", "subclause") or (kw in ("section", "clause") and len(parens) == 1):
        if len(parens) != 1:
            return None
        segs.append(Segment(sub_kind, parens[0]))
        return format_path(tuple(segs))

    if kw == "paragraph":
        if len(parens) == 1:
            if parens[0].isdigit():
                return None
            segs.append(Segment(SegmentKind.PARAGRAPH, parens[0]))
            return format_path(tuple(segs))
        if len(parens) == 2:
            if parens[1].isdigit():
                return None
            segs.append(Segment(sub_kind, parens[0]))
            segs.append(Segment(SegmentKind.PARAGRAPH, parens[1]))
            return format_path(tuple(segs))
        return None

    if kw == "subparagraph":
        if len(parens) == 2:
            segs.append(Segment(SegmentKind.PARAGRAPH, parens[0]))
            segs.append(Segment(SegmentKind.SUBPARAGRAPH, parens[1]))
            return format_path(tuple(segs))
        if len(parens) == 3:
            segs.append(Segment(sub_kind, parens[0]))
            segs.append(Segment(SegmentKind.PARAGRAPH, parens[1]))
            segs.append(Segment(SegmentKind.SUBPARAGRAPH, parens[2]))
            return format_path(tuple(segs))
        return None

    return None


def _resolve_relative_path(
    source_path: str,
    kind_word: str,
    parens_raw: str,
) -> str | None:
    src_segs = parse_path(source_path)
    if not src_segs:
        return None
    unit_idx = -1
    for i, seg in enumerate(src_segs):
        if seg.kind in (SegmentKind.SECTION, SegmentKind.CLAUSE):
            unit_idx = i
    if unit_idx == -1:
        return None

    unit_prefix = src_segs[: unit_idx + 1]
    unit_kind = src_segs[unit_idx].kind
    sub_kind = SegmentKind.SUBCLAUSE if unit_kind == SegmentKind.CLAUSE else SegmentKind.SUBSECTION

    enclosing_sub: Segment | None = None
    enclosing_para: Segment | None = None
    for seg in src_segs[unit_idx + 1 :]:
        if seg.kind in (SegmentKind.SUBSECTION, SegmentKind.SUBCLAUSE):
            enclosing_sub = seg
        elif seg.kind == SegmentKind.PARAGRAPH:
            enclosing_para = seg
        elif seg.kind == SegmentKind.DEFINITION:
            return None

    parens = PAREN_TOKEN_RE.findall(parens_raw)
    if not parens:
        return None
    kw = kind_word.lower()

    if kw == "subsection":
        if len(parens) == 1:
            return format_path(unit_prefix + (Segment(sub_kind, parens[0]),))
        return None

    if kw == "paragraph":
        if len(parens) == 1:
            if enclosing_sub is not None:
                return format_path(unit_prefix + (enclosing_sub, Segment(SegmentKind.PARAGRAPH, parens[0])))
            return format_path(unit_prefix + (Segment(SegmentKind.PARAGRAPH, parens[0]),))
        if len(parens) == 2:
            return format_path(
                unit_prefix
                + (
                    Segment(sub_kind, parens[0]),
                    Segment(SegmentKind.PARAGRAPH, parens[1]),
                )
            )
        return None

    if kw == "subparagraph":
        if len(parens) == 1:
            if enclosing_para is None:
                return None
            mid = (enclosing_sub, enclosing_para) if enclosing_sub else (enclosing_para,)
            return format_path(unit_prefix + mid + (Segment(SegmentKind.SUBPARAGRAPH, parens[0]),))
        if len(parens) == 2:
            if enclosing_sub is not None:
                return format_path(
                    unit_prefix
                    + (
                        enclosing_sub,
                        Segment(SegmentKind.PARAGRAPH, parens[0]),
                        Segment(SegmentKind.SUBPARAGRAPH, parens[1]),
                    )
                )
            return format_path(
                unit_prefix
                + (
                    Segment(SegmentKind.PARAGRAPH, parens[0]),
                    Segment(SegmentKind.SUBPARAGRAPH, parens[1]),
                )
            )
        if len(parens) == 3:
            return format_path(
                unit_prefix
                + (
                    Segment(sub_kind, parens[0]),
                    Segment(SegmentKind.PARAGRAPH, parens[1]),
                    Segment(SegmentKind.SUBPARAGRAPH, parens[2]),
                )
            )
    return None


def reconcile_target_path(target_act: ParsedAct | None, candidate_path: str | None) -> str | None:
    if candidate_path is None or target_act is None:
        return candidate_path
    if candidate_path in target_act.provisions:
        return candidate_path

    segs = parse_path(candidate_path)
    if not segs:
        return candidate_path

    if len(segs) >= 2 and segs[0].kind == SegmentKind.SCHEDULE:
        sch_prefix = f"/sch/{segs[0].number}/"
        leaf = segs[-1]
        alt_kinds = [leaf.kind.value]
        if leaf.kind == SegmentKind.CLAUSE:
            alt_kinds.append("s")
        elif leaf.kind == SegmentKind.SECTION:
            alt_kinds.append("cl")
        matches: list[str] = []
        for ak in alt_kinds:
            direct = f"/sch/{segs[0].number}/{ak}/{segs[1].number}"
            if len(segs) > 2:
                tail = "/".join(f"{s.kind.value}/{s.number}" for s in segs[2:])
                direct = f"{direct}/{tail}"
            if direct in target_act.provisions:
                return direct
            suffix = "/" + "/".join(
                [f"{ak}/{segs[1].number}"] + [f"{s.kind.value}/{s.number}" for s in segs[2:]]
            )
            for p in target_act.provisions:
                if p.startswith(sch_prefix) and p.endswith(suffix):
                    matches.append(p)
        if len(matches) == 1:
            return matches[0]
        if segs[1].kind == SegmentKind.SECTION:
            body_equiv = format_path(segs[1:])
            if body_equiv in target_act.provisions:
                return body_equiv

    if len(segs) == 1 and segs[0].kind == SegmentKind.SECTION and "-" in segs[0].number:
        left_s, right_s = segs[0].number.split("-", 1)
        if f"/s/{left_s}" in target_act.provisions and f"/s/{right_s}" in target_act.provisions:
            return f"/s/{left_s}"

    if len(segs) == 2 and segs[0].kind == SegmentKind.SECTION and segs[1].kind == SegmentKind.PARAGRAPH:
        with_ss1 = f"/s/{segs[0].number}/ss/1/p/{segs[1].number}"
        if with_ss1 in target_act.provisions:
            return with_ss1

    parent_segs = segs[:-1]
    leaf_seg = segs[-1]
    if parent_segs:
        parent_path = format_path(parent_segs)
        parent_node = target_act.provisions.get(parent_path)
        if (
            parent_node is not None
            and parent_node.status == ProvisionStatus.ACTIVE
            and f"({leaf_seg.number})" in parent_node.text
        ):
            return parent_path

    return candidate_path


def _has_historical_or_foreign_guard(text: str, start: int, end: int) -> bool:
    window_before = text[max(0, start - 90) : start]
    window_around = text[max(0, start - 90) : min(len(text), end + 70)]
    low_around = window_around.lower()
    if any(marker in low_around for marker in NON_CTH_MARKERS):
        return True
    if HISTORICAL_CONTEXT_RE.search(window_before):
        return True
    window_after = text[end : min(len(text), end + 65)]
    if HISTORICAL_CONTEXT_RE.search(window_after):
        return True
    return False


def extract_and_resolve_citations(
    parsed_acts: dict[str, ParsedAct],
    title_index: TitleIndex,
) -> list[ResolvedCitation]:
    resolved: list[ResolvedCitation] = []

    for series_id in sorted(parsed_acts.keys()):
        act = parsed_acts[series_id]
        src_is_amending_act = is_amending_like_title(normalize_act_title(act.act_title)) or (
            "reform act" in normalize_act_title(act.act_title)
        )
        for path_key in sorted(act.provisions.keys()):
            node = act.provisions[path_key]
            if node.status != ProvisionStatus.ACTIVE or not node.text:
                continue
            if "/def/" in path_key and not node.text:
                continue

            scrubbed = QUOTED_SPAN_RE.sub(" ", node.text)
            src_segs = parse_path(path_key)
            enclosing_sch: tuple[Segment, ...] = ()
            if (
                src_segs
                and src_segs[0].kind == SegmentKind.SCHEDULE
                and src_segs[0].number in act.schedule_uses_sections
            ):
                enclosing_sch = (src_segs[0],)

            for sentence in SENTENCE_SPLIT_RE.split(scrubbed):
                if not sentence.strip():
                    continue
                consumed_spans: list[tuple[int, int]] = []

                for m in EXTERNAL_PROVISION_REF_RE.finditer(sentence):
                    s_idx, e_idx = m.span()
                    consumed_spans.append((s_idx, e_idx))
                    if _has_historical_or_foreign_guard(sentence, s_idx, e_idx):
                        continue
                    kind_w, desig, opt_sch, raw_title = (
                        m.group(1),
                        m.group(2),
                        m.group(3),
                        m.group(4),
                    )
                    if is_amending_like_title(normalize_act_title(raw_title)):
                        continue
                    hit = title_index.resolve_title(raw_title)
                    if hit is None:
                        continue
                    target_rec, is_hist, root_pref = hit
                    if opt_sch:
                        root_pref = (Segment(SegmentKind.SCHEDULE, opt_sch.rstrip(".")),)
                    t_parsed = parsed_acts.get(target_rec.series_id)
                    cand_path = _build_explicit_path(kind_w, desig, root_pref)
                    final_path = reconcile_target_path(t_parsed, cand_path)
                    resolved.append(
                        ResolvedCitation(
                            source_series_id=act.series_id,
                            source_compilation_id=act.compilation_id,
                            source_act_title=act.act_title,
                            source_path=path_key,
                            raw_text=m.group(0).strip(),
                            target_series_id=target_rec.series_id,
                            target_act_title=target_rec.name,
                            target_path=final_path,
                            used_historical_title=is_hist,
                            cited_title_text=raw_title.strip(),
                        )
                    )

                for m in STANDALONE_ACT_REF_RE.finditer(sentence):
                    s_idx, e_idx = m.span()
                    if any(not (e_idx <= cs or s_idx >= ce) for cs, ce in consumed_spans):
                        continue
                    consumed_spans.append((s_idx, e_idx))
                    if _has_historical_or_foreign_guard(sentence, s_idx, e_idx):
                        continue
                    raw_title = m.group(1)
                    if is_amending_like_title(normalize_act_title(raw_title)):
                        continue
                    hit = title_index.resolve_title(raw_title)
                    if hit is None:
                        continue
                    target_rec, is_hist, _ = hit
                    resolved.append(
                        ResolvedCitation(
                            source_series_id=act.series_id,
                            source_compilation_id=act.compilation_id,
                            source_act_title=act.act_title,
                            source_path=path_key,
                            raw_text=m.group(0).strip(),
                            target_series_id=target_rec.series_id,
                            target_act_title=target_rec.name,
                            target_path=None,
                            used_historical_title=is_hist,
                            cited_title_text=raw_title.strip(),
                        )
                    )

                sentence_has_external = bool(EXTERNAL_DOC_HINT_RE.search(sentence))

                if src_is_amending_act and src_segs and src_segs[0].kind == SegmentKind.SCHEDULE:
                    continue

                for m in SCHEDULE_CLAUSE_INTERNAL_RE.finditer(sentence):
                    s_idx, e_idx = m.span()
                    if any(not (e_idx <= cs or s_idx >= ce) for cs, ce in consumed_spans):
                        continue
                    consumed_spans.append((s_idx, e_idx))
                    if sentence_has_external and "this act" not in m.group(0).lower():
                        continue
                    if _has_historical_or_foreign_guard(sentence, s_idx, e_idx):
                        continue
                    kind_w, desig, sch_no = m.group(1), m.group(2), m.group(3).rstrip(".")
                    cand_path = _build_explicit_path(
                        kind_w,
                        desig,
                        (Segment(SegmentKind.SCHEDULE, sch_no),),
                    )
                    final_path = reconcile_target_path(act, cand_path)
                    if final_path:
                        resolved.append(
                            ResolvedCitation(
                                source_series_id=act.series_id,
                                source_compilation_id=act.compilation_id,
                                source_act_title=act.act_title,
                                source_path=path_key,
                                raw_text=m.group(0).strip(),
                                target_series_id=act.series_id,
                                target_act_title=act.act_title,
                                target_path=final_path,
                                used_historical_title=False,
                                cited_title_text=act.act_title,
                            )
                        )

                for m in EXPLICIT_INTERNAL_RE.finditer(sentence):
                    s_idx, e_idx = m.span()
                    if any(not (e_idx <= cs or s_idx >= ce) for cs, ce in consumed_spans):
                        continue
                    consumed_spans.append((s_idx, e_idx))
                    qualifier = (m.group(3) or "").strip()
                    if sentence_has_external and qualifier.lower() != "this act":
                        continue
                    if _has_historical_or_foreign_guard(sentence, s_idx, e_idx):
                        continue
                    if src_segs and src_segs[0].kind == SegmentKind.SCHEDULE and not enclosing_sch and qualifier.lower() != "this act":
                        continue
                    root_pref: tuple[Segment, ...] = ()
                    if qualifier.lower().startswith("schedule "):
                        sch_n = qualifier.split()[1].rstrip(".")
                        root_pref = (Segment(SegmentKind.SCHEDULE, sch_n),)
                    elif qualifier.lower() == "this act":
                        root_pref = ()
                    else:
                        root_pref = enclosing_sch
                    cand_path = _build_explicit_path(m.group(1), m.group(2), root_pref)
                    final_path = reconcile_target_path(act, cand_path)
                    if final_path:
                        resolved.append(
                            ResolvedCitation(
                                source_series_id=act.series_id,
                                source_compilation_id=act.compilation_id,
                                source_act_title=act.act_title,
                                source_path=path_key,
                                raw_text=m.group(0).strip(),
                                target_series_id=act.series_id,
                                target_act_title=act.act_title,
                                target_path=final_path,
                                used_historical_title=False,
                                cited_title_text=act.act_title,
                            )
                        )

                has_other_unit_word = bool(
                    re.search(
                        r"\b(?:section|sections|clause|clauses|item|items|regulation|rule|article|Schedule|Part|Division)\b",
                        sentence,
                    )
                )
                for m in RELATIVE_INTERNAL_RE.finditer(sentence):
                    s_idx, e_idx = m.span()
                    if any(not (e_idx <= cs or s_idx >= ce) for cs, ce in consumed_spans):
                        continue
                    anchor = (m.group(3) or "").strip().lower()
                    if not anchor and (sentence_has_external or has_other_unit_word):
                        continue
                    if _has_historical_or_foreign_guard(sentence, s_idx, e_idx):
                        continue
                    cand_path = _resolve_relative_path(path_key, m.group(1), m.group(2))
                    final_path = reconcile_target_path(act, cand_path)
                    if final_path:
                        resolved.append(
                            ResolvedCitation(
                                source_series_id=act.series_id,
                                source_compilation_id=act.compilation_id,
                                source_act_title=act.act_title,
                                source_path=path_key,
                                raw_text=m.group(0).strip(),
                                target_series_id=act.series_id,
                                target_act_title=act.act_title,
                                target_path=final_path,
                                used_historical_title=False,
                                cited_title_text=act.act_title,
                            )
                        )

    return resolved
