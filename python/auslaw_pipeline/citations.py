#!/usr/bin/env python3
from dataclasses import dataclass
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
    r"repeals?|"
    r"statute\s+law\s+revision|"
    r"consequential|"
    r"transitional|"
    r"validation|"
    r"restructuring|"
    r"omnibus|"
    r"abolition|"
    r"reform\s+act|"
    r"applied\s+laws|"
    r"continued\s+laws"
    r")\b",
    re.IGNORECASE,
)

TEXTUAL_MODIFICATION_RE = re.compile(
    r"(?:(?:after|before)\s+(?:section|subsection|paragraph|subparagraph|clause|subclause|item|regulation)\b[^.;]{0,60}\binsert\b|"
    r"\b(?:omit|repeal)\b[^.;]{0,80}\bsubstitute\b|"
    r"\bthe\s+words?\b[^.;]{0,120}\b(?:are|is)\s+(?:replaced\s+with|omitted|substituted)\b|"
    r"\bamendments?\s+as\s+set\s+out\s+in\s+the\s+following\s+table\b|"
    r"\bwith\s+the\s+following\s+modifications\b)",
    re.IGNORECASE,
)

RE_FOUR_DIGIT_YEAR = re.compile(r"\b(?:18|19|20)[0-9]{2}\b")

NODE_EXT_INTRO_RE = re.compile(
    r"(?:defined\s+in\s+the\s+Act|"
    r"same\s+meaning\s+as\s+in\s+the\s+Act|"
    r"provisions?\s+of\s+the\s+[A-Z]|"
    r"API\s+Compendium)",
    re.IGNORECASE,
)

TRANSITIONAL_HEADING_RE = re.compile(
    r"\b(?:"
    r"transitional|"
    r"saving(?:s)?|"
    r"application\s+(?:and\s+transitional|provisions?)|"
    r"consequential|"
    r"repeal(?:s|ed)?|"
    r"old\s+act|"
    r"former\s+|"
    r"pre[-\s]?commencement|"
    r"historical|"
    r"interim\s+period"
    r")\b",
    re.IGNORECASE,
)

HISTORICAL_SENTENCE_RE = re.compile(
    r"\b(?:"
    r"repeal(?:ed|s|ing)?|"
    r"ceas(?:ed|es|ing)\s+to\s+be\s+in\s+force|"
    r"former(?:ly)?|"
    r"prior\s+to|"
    r"immediately\s+before|"
    r"just\s+before|"
    r"before\s+the\s+(?:commencement|repeal|start|transfer|transition|date)|"
    r"as\s+in\s+force\s+(?:on|at|before|immediately|prior)|"
    r"(?:was|were)\s+in\s+force|"
    r"had\s+not\s+been\s+(?:repealed|enacted|amended|omitted)|"
    r"were\s+still\s+in\s+force|"
    r"continu(?:es?|ed|ing)\s+(?:in\s+force|in\s+existence|to\s+apply|to\s+be|to\s+have)|"
    r"remains?\s+valid|"
    r"established\s+by|"
    r"appointed\s+(?:to\s+act\s+)?(?:as\s+[^.;]{1,50}\s+)?under|"
    r"made\s+before|"
    r"old\s+(?:act|vea|law|code|scheme)|"
    r"commencing\s+date|"
    r"amended\s+by|"
    r"enacted\s+by|"
    r"inserted\s+by|"
    r"substituted\s+by|"
    r"omitted\s+by|"
    r"as\s+if\s+"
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
    "of a foreign country",
)

QUOTED_SPAN_RE = re.compile(r'(?:"[^"]{1,800}"|\u201c[^\u201d]{1,800}\u201d)')
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.;])\s+")

EXTERNAL_DOC_WORDS: frozenset[str] = frozenset(
    {
        "act",
        "acts",
        "regulation",
        "regulations",
        "rule",
        "rules",
        "code",
        "codes",
        "instrument",
        "instruments",
        "determination",
        "determinations",
        "order",
        "orders",
        "standard",
        "standards",
        "agreement",
        "convention",
        "treaty",
        "protocol",
        "charter",
        "ordinance",
        "scheme",
        "bill",
        "law",
        "vea",
        "itaa",
        "constitution",
        "compendium",
        "manual",
        "guideline",
        "guidelines",
        "plan",
    }
)

UNIT_CANONICAL: dict[str, str] = {
    "section": "section",
    "sections": "section",
    "subsection": "subsection",
    "subsections": "subsection",
    "paragraph": "paragraph",
    "paragraphs": "paragraph",
    "subparagraph": "subparagraph",
    "subparagraphs": "subparagraph",
    "sub-subparagraph": "subsubparagraph",
    "sub-subparagraphs": "subsubparagraph",
    "clause": "clause",
    "clauses": "clause",
    "subclause": "subclause",
    "subclauses": "subclause",
    "sub-subclause": "subsubclause",
    "sub-subclauses": "subsubclause",
    "schedule": "schedule",
    "schedules": "schedule",
    "regulation": "other_unit",
    "regulations": "other_unit",
    "subregulation": "other_unit",
    "subregulations": "other_unit",
    "rule": "other_unit",
    "rules": "other_unit",
    "subrule": "other_unit",
    "subrules": "other_unit",
    "item": "other_unit",
    "items": "other_unit",
    "subitem": "other_unit",
    "subitems": "other_unit",
    "article": "other_unit",
    "articles": "other_unit",
    "part": "container",
    "parts": "container",
    "division": "container",
    "divisions": "container",
    "subdivision": "container",
    "subdivisions": "container",
    "chapter": "container",
    "chapters": "container",
    "module": "container",
    "step": "other_unit",
}

TOKEN_RE = re.compile(
    r"(?P<PARENS>\([0-9A-Za-z.\-]+\))"
    r"|(?P<UNIT_MULTI>\bsub-(?:subparagraphs?|subclauses?)\b)"
    r"|(?P<NUM_DESIG>\b[0-9]+[A-Za-z0-9.\-]*)"
    r"|(?P<WORD>\b[A-Za-z][A-Za-z0-9'\u2019\-]*)"
    r"|(?P<PUNCT>[,;:.()/\-\u2013\u2014])",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class Token:
    kind: str
    text: str
    low: str
    start: int
    end: int


@dataclass(frozen=True, slots=True)
class ParsedDesig:
    base: str | None
    parens: tuple[str, ...]
    start: int
    end: int


def tokenize_sentence(sentence: str) -> list[Token]:
    tokens: list[Token] = []
    for m in TOKEN_RE.finditer(sentence):
        kind = m.lastgroup or "PUNCT"
        txt = m.group(0)
        low = txt.replace("\u2019", "'").replace("\u2011", "-").lower()
        if kind == "NUM_DESIG" and txt.endswith("."):
            stripped = txt.rstrip(".")
            if stripped:
                tokens.append(Token("NUM_DESIG", stripped, stripped.lower(), m.start(), m.start() + len(stripped)))
            tokens.append(Token("PUNCT", ".", ".", m.start() + len(stripped), m.end()))
            continue
        if kind == "WORD" and low in UNIT_CANONICAL:
            kind = "UNIT"
        elif kind == "UNIT_MULTI":
            kind = "UNIT"
        tokens.append(Token(kind, txt, low, m.start(), m.end()))
    return tokens


def normalize_act_title(raw: str) -> str:
    txt = raw.replace("\u2019", "'").replace("\u2011", "-").replace("\xa0", " ")
    txt = re.sub(r"\s+", " ", txt).strip(" ,.;:()")
    return txt.lower()


def _title_word_seq(raw: str) -> tuple[str, ...]:
    cleaned = raw.replace("\u2019", "'").replace("\u2011", "-")
    parts = re.findall(r"[A-Za-z0-9']+|[()]", cleaned.lower())
    return tuple(parts)


def is_amending_like_title(norm_title: str) -> bool:
    return bool(AMENDING_TITLE_RE.search(norm_title))


class TitleIndex:
    def __init__(self, series_records: list[ActRecord]) -> None:
        self.by_id: dict[str, ActRecord] = {r.series_id: r for r in series_records}
        self.current_names: dict[str, ActRecord] = {}
        self.historical_names: dict[str, ActRecord] = {}
        self.shorthand: dict[str, tuple[ActRecord, tuple[Segment, ...]]] = {}
        self._trie: dict[str, object] = {}

        sorted_recs = sorted(
            series_records,
            key=lambda r: (
                0 if r.status_as_of == ActStatus.IN_FORCE else 1,
                0 if r.collection in ("Constitution", "Act") else 1,
                -(int(r.making_date[:4]) if r.making_date and r.making_date[:4].isdigit() else 0),
                r.series_id,
            ),
        )
        for rec in sorted_recs:
            nt = normalize_act_title(rec.name)
            if rec.status_as_of != ActStatus.IN_FORCE and not RE_FOUR_DIGIT_YEAR.search(nt):
                continue
            if nt and nt not in self.current_names:
                self.current_names[nt] = rec
                self._insert_trie(_title_word_seq(rec.name), (rec, False, ()))
            if nt == "commonwealth of australia constitution act":
                self.shorthand["constitution"] = (rec, ())
                self._insert_trie(("constitution",), (rec, False, ()))
            elif nt == "criminal code act 1995":
                pref = (Segment(SegmentKind.SCHEDULE, "1"),)
                self.shorthand["criminal code"] = (rec, pref)
                self._insert_trie(("criminal", "code"), (rec, False, pref))
            elif nt == "competition and consumer act 2010":
                pref = (Segment(SegmentKind.SCHEDULE, "2"),)
                self.shorthand["australian consumer law"] = (rec, pref)
                self._insert_trie(("australian", "consumer", "law"), (rec, False, pref))

        for rec in sorted_recs:
            for hname in rec.historical_names:
                nh = normalize_act_title(hname)
                if rec.status_as_of != ActStatus.IN_FORCE and not RE_FOUR_DIGIT_YEAR.search(nh):
                    continue
                if nh and nh not in self.current_names and nh not in self.historical_names:
                    self.historical_names[nh] = rec
                    self._insert_trie(_title_word_seq(hname), (rec, True, ()))

    def _insert_trie(
        self,
        seq: tuple[str, ...],
        payload: tuple[ActRecord, bool, tuple[Segment, ...]],
    ) -> None:
        if not seq:
            return
        node = self._trie
        for w in seq:
            nxt = node.get(w)
            if nxt is None:
                nxt = {}
                node[w] = nxt
            node = nxt
        if "__VAL__" not in node:
            node["__VAL__"] = payload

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

    def match_tokens(
        self,
        tokens: list[Token],
        start_idx: int,
    ) -> tuple[tuple[ActRecord, bool, tuple[Segment, ...]], int] | None:
        node = self._trie
        best: tuple[tuple[ActRecord, bool, tuple[Segment, ...]], int] | None = None
        i = start_idx
        while i < len(tokens):
            tok = tokens[i]
            if tok.kind == "PUNCT" and tok.text in (",", "-", "\u2013", "\u2014"):
                i += 1
                continue
            pieces = _title_word_seq(tok.text)
            if not pieces:
                break
            advanced = True
            for p in pieces:
                nxt = node.get(p)
                if nxt is None:
                    advanced = False
                    break
                node = nxt
            if not advanced:
                break
            i += 1
            if "__VAL__" in node:
                best = (node["__VAL__"], i)
        return best


def _build_explicit_path(
    unit_canon: str,
    desig: ParsedDesig,
    root_prefix: tuple[Segment, ...],
) -> str | None:
    if desig.base is None:
        return None
    base_num = desig.base.strip().rstrip(".")
    if not base_num:
        return None
    if unit_canon == "schedule":
        return format_path((Segment(SegmentKind.SCHEDULE, base_num),))

    parens = desig.parens
    unit_kind = (
        SegmentKind.CLAUSE
        if unit_canon in ("clause", "subclause", "subsubclause")
        else SegmentKind.SECTION
    )
    sub_kind = SegmentKind.SUBCLAUSE if unit_kind == SegmentKind.CLAUSE else SegmentKind.SUBSECTION

    segs: list[Segment] = list(root_prefix) + [Segment(unit_kind, base_num)]
    if unit_canon in ("section", "clause") and not parens:
        return format_path(tuple(segs))

    if unit_canon in ("subsection", "subclause") or (
        unit_canon in ("section", "clause") and len(parens) == 1
    ):
        if len(parens) != 1:
            return None
        segs.append(Segment(sub_kind, parens[0]))
        return format_path(tuple(segs))

    if unit_canon == "paragraph":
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

    if unit_canon == "subparagraph":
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

    if unit_canon == "subsubparagraph":
        if len(parens) == 3:
            segs.append(Segment(SegmentKind.PARAGRAPH, parens[0]))
            segs.append(Segment(SegmentKind.SUBPARAGRAPH, parens[1]))
            segs.append(Segment(SegmentKind.SUBSUBPARAGRAPH, parens[2]))
            return format_path(tuple(segs))
        if len(parens) == 4:
            segs.append(Segment(sub_kind, parens[0]))
            segs.append(Segment(SegmentKind.PARAGRAPH, parens[1]))
            segs.append(Segment(SegmentKind.SUBPARAGRAPH, parens[2]))
            segs.append(Segment(SegmentKind.SUBSUBPARAGRAPH, parens[3]))
            return format_path(tuple(segs))
        return None

    return None


def _resolve_relative_path(
    source_path: str,
    unit_canon: str,
    parens: tuple[str, ...],
) -> str | None:
    if not parens:
        return None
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
    enclosing_subp: Segment | None = None
    for seg in src_segs[unit_idx + 1 :]:
        if seg.kind in (SegmentKind.SUBSECTION, SegmentKind.SUBCLAUSE):
            enclosing_sub = seg
        elif seg.kind == SegmentKind.PARAGRAPH:
            enclosing_para = seg
        elif seg.kind == SegmentKind.SUBPARAGRAPH:
            enclosing_subp = seg
        elif seg.kind == SegmentKind.DEFINITION:
            return None

    if unit_canon in ("subsection", "subclause"):
        if len(parens) == 1:
            return format_path(unit_prefix + (Segment(sub_kind, parens[0]),))
        return None

    if unit_canon == "paragraph":
        if len(parens) == 1:
            if parens[0].isdigit():
                return None
            if enclosing_sub is not None:
                return format_path(
                    unit_prefix + (enclosing_sub, Segment(SegmentKind.PARAGRAPH, parens[0]))
                )
            return format_path(unit_prefix + (Segment(SegmentKind.PARAGRAPH, parens[0]),))
        if len(parens) == 2:
            if parens[1].isdigit():
                return None
            if parens[0] and parens[0][0].isdigit():
                return format_path(
                    unit_prefix
                    + (
                        Segment(sub_kind, parens[0]),
                        Segment(SegmentKind.PARAGRAPH, parens[1]),
                    )
                )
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
        return None

    if unit_canon == "subparagraph":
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

    if unit_canon == "subsubparagraph":
        if len(parens) == 1 and enclosing_para is not None and enclosing_subp is not None:
            mid = (
                (enclosing_sub, enclosing_para, enclosing_subp)
                if enclosing_sub
                else (enclosing_para, enclosing_subp)
            )
            return format_path(
                unit_prefix + mid + (Segment(SegmentKind.SUBSUBPARAGRAPH, parens[0]),)
            )
        return None

    return None


def _is_raw_heading_present(target_act: ParsedAct, candidate_path: str) -> bool:
    if not target_act.raw_heading_tokens:
        return False
    segs = parse_path(candidate_path)
    if not segs:
        return False
    for seg in segs:
        if seg.kind in (SegmentKind.SECTION, SegmentKind.CLAUSE):
            if seg.number.lower() in target_act.raw_heading_tokens:
                return True
    return False


def _swap_unit_kinds(segs: tuple[Segment, ...], to_section: bool) -> tuple[Segment, ...]:
    out: list[Segment] = []
    for seg in segs:
        if to_section:
            if seg.kind in (SegmentKind.CLAUSE, SegmentKind.ITEM):
                out.append(Segment(SegmentKind.SECTION, seg.number))
            elif seg.kind in (SegmentKind.SUBCLAUSE, SegmentKind.SUBITEM):
                out.append(Segment(SegmentKind.SUBSECTION, seg.number))
            else:
                out.append(seg)
        else:
            if seg.kind == SegmentKind.SECTION:
                out.append(Segment(SegmentKind.CLAUSE, seg.number))
            elif seg.kind == SegmentKind.SUBSECTION:
                out.append(Segment(SegmentKind.SUBCLAUSE, seg.number))
            else:
                out.append(seg)
    return tuple(out)


def _equivalent_segment_variants(segs: tuple[Segment, ...]) -> list[tuple[Segment, ...]]:
    variants: list[tuple[Segment, ...]] = [segs]
    for swapped in (_swap_unit_kinds(segs, True), _swap_unit_kinds(segs, False)):
        if swapped not in variants:
            variants.append(swapped)
    return variants


def reconcile_target_path(
    target_act: ParsedAct | None,
    candidate_path: str | None,
    coverage_gaps: list[dict[str, str]] | None = None,
) -> str | None:
    if candidate_path is None or target_act is None:
        return candidate_path
    if candidate_path in target_act.provisions:
        return candidate_path

    segs = parse_path(candidate_path)
    if not segs:
        return candidate_path

    variants = _equivalent_segment_variants(segs)
    for v_segs in variants:
        v_path = format_path(v_segs)
        if v_path in target_act.provisions:
            return v_path

    if len(segs) >= 2 and segs[0].kind == SegmentKind.SCHEDULE:
        sch_prefix = f"/sch/{segs[0].number}/"
        matches: list[str] = []
        for v_segs in variants:
            suffix = "/" + "/".join(f"{s.kind.value}/{s.number}" for s in v_segs[1:])
            for p in target_act.provisions:
                if p.startswith(sch_prefix) and p.endswith(suffix):
                    if p not in matches:
                        matches.append(p)
        if len(matches) == 1:
            return matches[0]
        if segs[1].kind == SegmentKind.SECTION:
            for v_body in _equivalent_segment_variants(segs[1:]):
                body_equiv = format_path(v_body)
                if body_equiv in target_act.provisions:
                    return body_equiv

    if len(segs) == 1 and segs[0].kind == SegmentKind.SECTION and "-" in segs[0].number:
        left_s, right_s = segs[0].number.split("-", 1)
        if f"/s/{left_s}" in target_act.provisions and f"/s/{right_s}" in target_act.provisions:
            return f"/s/{left_s}"

    if len(segs) == 2 and segs[0].kind in (SegmentKind.SECTION, SegmentKind.CLAUSE) and segs[1].kind == SegmentKind.PARAGRAPH:
        for uk, sk in (("s", "ss"), ("cl", "scl")):
            with_ss1 = f"/{uk}/{segs[0].number}/{sk}/1/p/{segs[1].number}"
            if with_ss1 in target_act.provisions:
                return with_ss1

    for v_segs in variants:
        parent_segs = v_segs[:-1]
        leaf_seg = v_segs[-1]
        if parent_segs:
            parent_path = format_path(parent_segs)
            parent_node = target_act.provisions.get(parent_path)
            if (
                parent_node is not None
                and parent_node.status == ProvisionStatus.ACTIVE
                and f"({leaf_seg.number})" in parent_node.text
            ):
                return parent_path

    if len(segs) == 1 and _is_raw_heading_present(target_act, candidate_path):
        if coverage_gaps is not None:
            coverage_gaps.append(
                {
                    "series_id": target_act.series_id,
                    "act_title": target_act.act_title,
                    "candidate_path": candidate_path,
                    "reason": "raw_heading_token_present_in_source_archive",
                }
            )
        return None

    return candidate_path


def _parse_single_desig(tokens: list[Token], pos: int) -> tuple[ParsedDesig | None, int]:
    if pos >= len(tokens):
        return None, pos
    tok = tokens[pos]
    base: str | None = None
    parens: list[str] = []
    start = tok.start
    end = tok.end
    idx = pos

    if tok.kind == "NUM_DESIG":
        base = tok.text
        idx += 1
        while idx < len(tokens) and tokens[idx].kind == "PARENS" and tokens[idx].start == end and len(parens) < 4:
            p_val = tokens[idx].text[1:-1].strip().rstrip(".")
            if not p_val:
                break
            parens.append(p_val)
            end = tokens[idx].end
            idx += 1
        return ParsedDesig(base=base, parens=tuple(parens), start=start, end=end), idx

    if tok.kind == "PARENS":
        while idx < len(tokens) and tokens[idx].kind == "PARENS" and (idx == pos or tokens[idx].start == end) and len(parens) < 4:
            p_val = tokens[idx].text[1:-1].strip().rstrip(".")
            if not p_val:
                break
            parens.append(p_val)
            end = tokens[idx].end
            idx += 1
        if parens:
            return ParsedDesig(base=None, parens=tuple(parens), start=start, end=end), idx

    return None, pos


def _parse_coordinated_desigs(
    tokens: list[Token],
    pos: int,
) -> tuple[list[ParsedDesig], int]:
    first, idx = _parse_single_desig(tokens, pos)
    if first is None:
        return [], pos
    out: list[ParsedDesig] = [first]
    anchor = first
    while idx < len(tokens):
        sep_idx = idx
        if tokens[sep_idx].kind == "PUNCT" and tokens[sep_idx].text == ",":
            sep_idx += 1
            if sep_idx < len(tokens) and tokens[sep_idx].low in ("and", "or"):
                sep_idx += 1
        elif tokens[sep_idx].low in ("and", "or"):
            sep_idx += 1
        else:
            break
        nxt, after = _parse_single_desig(tokens, sep_idx)
        if nxt is None:
            break
        if (
            nxt.base is None
            and anchor.base is not None
            and 1 <= len(nxt.parens) <= len(anchor.parens)
        ):
            keep_n = len(anchor.parens) - len(nxt.parens)
            nxt = ParsedDesig(
                base=anchor.base,
                parens=anchor.parens[:keep_n] + nxt.parens,
                start=nxt.start,
                end=nxt.end,
            )
        elif (
            nxt.base is None
            and anchor.base is None
            and 1 <= len(nxt.parens) < len(anchor.parens)
        ):
            keep_n = len(anchor.parens) - len(nxt.parens)
            nxt = ParsedDesig(
                base=None,
                parens=anchor.parens[:keep_n] + nxt.parens,
                start=nxt.start,
                end=nxt.end,
            )
        out.append(nxt)
        anchor = nxt
        idx = after
    return out, idx


def _looks_like_external_title_phrase(tokens: list[Token], start_idx: int) -> bool:
    limit = min(len(tokens), start_idx + 18)
    for j in range(start_idx, limit):
        t = tokens[j]
        if t.kind == "PUNCT" and t.text in (".", ";", ":"):
            break
        if t.low in EXTERNAL_DOC_WORDS:
            return True
    return False


def _parse_qualifier(
    tokens: list[Token],
    pos: int,
    title_index: TitleIndex,
) -> tuple[str, str | None, tuple[ActRecord, bool, tuple[Segment, ...]] | None, int]:
    idx = pos
    opt_sch: str | None = None

    if idx + 2 < len(tokens) and tokens[idx].low in ("of", "in", "to") and tokens[idx + 1].low == "schedule" and tokens[idx + 2].kind == "NUM_DESIG":
        opt_sch = tokens[idx + 2].text.rstrip(".")
        idx += 3

    if idx >= len(tokens) or tokens[idx].low not in ("of", "to", "in"):
        if opt_sch is not None:
            return "internal_schedule", opt_sch, None, idx
        return "none", None, None, idx

    prep_idx = idx
    idx += 1
    if idx < len(tokens) and tokens[idx].kind == "PUNCT" and tokens[idx].text == ")":
        idx += 1
    if idx >= len(tokens):
        return ("internal_schedule" if opt_sch else "none"), opt_sch, None, prep_idx

    w1 = tokens[idx].low
    w2 = tokens[idx + 1].low if idx + 1 < len(tokens) else ""

    if w1 == "this":
        if w2 in ("act", "instrument", "ordinance"):
            return "this_act", opt_sch, None, idx + 2
        if w2 in ("section", "subsection", "paragraph", "subparagraph", "clause", "subclause", "schedule"):
            return "this_unit", opt_sch, None, idx + 2
        return "other_ref", opt_sch, None, idx + 1

    if w1 in ("these",) and w2 in ("regulations", "rules"):
        return "this_act", opt_sch, None, idx + 2

    if w1 in ("that", "such", "another", "any", "an", "a", "each", "either", "both"):
        return "other_ref", opt_sch, None, idx + 1

    if tokens[idx].kind == "UNIT":
        return "other_ref", opt_sch, None, idx + 1

    if w1 == "the":
        match = title_index.match_tokens(tokens, idx + 1)
        if match is not None:
            hit, end_i = match
            if (
                end_i < len(tokens)
                and tokens[end_i].low == "act"
                and hit[0].name == "Criminal Code Act 1995"
            ):
                return "external_unknown", opt_sch, None, end_i + 1
            return "external_known", opt_sch, hit, end_i
        if _looks_like_external_title_phrase(tokens, idx + 1):
            return "external_unknown", opt_sch, None, idx + 1
        return "other_ref", opt_sch, None, idx + 1

    match_bare = title_index.match_tokens(tokens, idx)
    if match_bare is not None:
        hit, end_i = match_bare
        return "external_known", opt_sch, hit, end_i

    if tokens[idx].kind == "WORD" and len(tokens[idx].text) >= 2 and tokens[idx].text.isupper():
        return "external_unknown", opt_sch, None, idx + 1

    if tokens[idx].kind == "WORD" and tokens[idx].text[0].isupper() and _looks_like_external_title_phrase(tokens, idx):
        return "external_unknown", opt_sch, None, idx + 1

    return ("internal_schedule" if opt_sch else "none"), opt_sch, None, prep_idx


def _sentence_has_external_doc_hint(tokens: list[Token]) -> bool:
    for i, t in enumerate(tokens):
        if t.low in ("act", "acts", "regulations", "rules", "instrument", "instruments"):
            if i > 0 and tokens[i - 1].low in ("this", "these"):
                continue
            if t.low in ("act", "acts") and not t.text[0].isupper():
                continue
            return True
        if t.low in ("constitution", "vea", "itaa"):
            return True
        if t.low in (
            "code",
            "agreement",
            "convention",
            "treaty",
            "protocol",
            "charter",
            "ordinance",
            "law",
            "compendium",
            "manual",
            "standard",
            "standards",
        ) and (t.text[0].isupper() or (i > 0 and tokens[i - 1].low in ("old", "former", "safety"))):
            return True
    return False


def _ancestor_has_external_chapeau(act: ParsedAct, src_segs: tuple[Segment, ...]) -> bool:
    if len(src_segs) < 2:
        return False
    for cut in range(len(src_segs) - 1, 0, -1):
        anc_segs = src_segs[:cut]
        anc_node = act.provisions.get(format_path(anc_segs))
        if anc_node is None or not anc_node.text:
            continue
        anc_txt = anc_node.text.strip()
        if anc_txt.endswith(":") or NODE_EXT_INTRO_RE.search(anc_txt):
            anc_tokens = tokenize_sentence(anc_txt)
            if _sentence_has_external_doc_hint(anc_tokens):
                return True
        if anc_segs[-1].kind in (SegmentKind.SECTION, SegmentKind.CLAUSE, SegmentKind.ITEM):
            break
    return False


def _sentence_has_foreign_marker(sentence: str) -> bool:
    low = sentence.lower()
    return any(m in low for m in NON_CTH_MARKERS)


def _classify_context(
    act: ParsedAct,
    node_path: str,
    sentence: str,
) -> str:
    if is_amending_like_title(normalize_act_title(act.act_title)):
        return "transitional"
    node = act.provisions.get(node_path)
    if node is not None:
        if node.heading and TRANSITIONAL_HEADING_RE.search(node.heading):
            return "transitional"
        if node.container_path and node.container_path != "/":
            cnode = act.provisions.get(node.container_path)
            if cnode is not None and cnode.heading and TRANSITIONAL_HEADING_RE.search(cnode.heading):
                return "transitional"
    segs = parse_path(node_path)
    if segs:
        sec_path = format_path(segs[:2]) if segs[0].kind == SegmentKind.SCHEDULE and len(segs) >= 2 else format_path(segs[:1])
        snode = act.provisions.get(sec_path)
        if snode is not None and snode.heading:
            if TRANSITIONAL_HEADING_RE.search(snode.heading) or re.search(
                r"\bcommencement\b", snode.heading, re.IGNORECASE
            ):
                return "transitional"
    if HISTORICAL_SENTENCE_RE.search(sentence):
        return "transitional"
    return "operative"


def extract_and_resolve_citations(
    parsed_acts: dict[str, ParsedAct],
    title_index: TitleIndex,
    coverage_gaps: list[dict[str, str]] | None = None,
) -> list[ResolvedCitation]:
    resolved: list[ResolvedCitation] = []

    for series_id in sorted(parsed_acts.keys()):
        act = parsed_acts[series_id]
        src_is_amending = is_amending_like_title(normalize_act_title(act.act_title))

        for path_key in sorted(act.provisions.keys()):
            node = act.provisions[path_key]
            if node.status != ProvisionStatus.ACTIVE or not node.text:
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
            ancestor_ext = _ancestor_has_external_chapeau(act, src_segs)
            node_has_ext_intro = bool(NODE_EXT_INTRO_RE.search(scrubbed))

            for sentence in SENTENCE_SPLIT_RE.split(scrubbed):
                sent_clean = sentence.strip()
                if not sent_clean or _sentence_has_foreign_marker(sent_clean):
                    continue
                sent_is_text_mod = bool(TEXTUAL_MODIFICATION_RE.search(sent_clean))
                tokens = tokenize_sentence(sent_clean)
                if not tokens:
                    continue

                sent_has_ext = _sentence_has_external_doc_hint(tokens)
                sent_has_other_unit = any(
                    t.kind == "UNIT" and UNIT_CANONICAL.get(t.low) in ("section", "clause", "schedule", "other_unit", "container")
                    for t in tokens
                )
                ctx = _classify_context(act, path_key, sent_clean)
                sent_snippet = sent_clean[:360]

                i = 0
                n_toks = len(tokens)
                while i < n_toks:
                    tok = tokens[i]

                    if tok.kind == "UNIT":
                        ucanon = UNIT_CANONICAL.get(tok.low, "")
                        if ucanon in (
                            "section",
                            "subsection",
                            "paragraph",
                            "subparagraph",
                            "subsubparagraph",
                            "clause",
                            "subclause",
                            "schedule",
                        ):
                            desigs, after_d = _parse_coordinated_desigs(tokens, i + 1)
                            if desigs:
                                if (
                                    after_d < n_toks
                                    and tokens[after_d].kind == "PUNCT"
                                    and tokens[after_d].text in ("-", "\u2013", "\u2014")
                                    and after_d + 1 < n_toks
                                    and tokens[after_d + 1].kind == "NUM_DESIG"
                                ):
                                    i = after_d + 2
                                    continue

                                q_kind, opt_sch, ext_hit, after_q = _parse_qualifier(
                                    tokens, after_d, title_index
                                )
                                raw_span = sent_clean[tok.start : tokens[after_q - 1].end].strip()

                                if q_kind == "external_known" and ext_hit is not None:
                                    trec, is_hist, root_pref = ext_hit
                                    if not is_amending_like_title(normalize_act_title(trec.name)):
                                        if opt_sch:
                                            root_pref = (Segment(SegmentKind.SCHEDULE, opt_sch),)
                                        t_parsed = parsed_acts.get(trec.series_id)
                                        cited_title = sent_clean[tokens[after_d].start : tokens[after_q - 1].end].strip()
                                        for d in desigs:
                                            cand = _build_explicit_path(ucanon, d, root_pref)
                                            if cand is None:
                                                continue
                                            final_p = reconcile_target_path(t_parsed, cand, coverage_gaps)
                                            if final_p is None:
                                                continue
                                            resolved.append(
                                                ResolvedCitation(
                                                    source_series_id=act.series_id,
                                                    source_compilation_id=act.compilation_id,
                                                    source_act_title=act.act_title,
                                                    source_path=path_key,
                                                    source_context=ctx,
                                                    raw_text=raw_span,
                                                    sentence_context=sent_snippet,
                                                    target_series_id=trec.series_id,
                                                    target_act_title=trec.name,
                                                    target_path=final_p,
                                                    used_historical_title=is_hist,
                                                    cited_title_text=cited_title,
                                                )
                                            )
                                    i = after_q
                                    continue

                                if q_kind in ("external_unknown", "other_ref"):
                                    i = after_q
                                    continue

                                if src_is_amending and src_segs and src_segs[0].kind == SegmentKind.SCHEDULE:
                                    i = after_q
                                    continue

                                if sent_is_text_mod and q_kind not in ("this_act", "this_unit"):
                                    i = after_q
                                    continue

                                for d in desigs:
                                    if d.base is not None:
                                        if (
                                            act.uses_regulation_style
                                            and ucanon in ("section", "subsection", "paragraph", "subparagraph", "subsubparagraph")
                                            and q_kind not in ("this_act", "internal_schedule")
                                        ):
                                            continue
                                        if (sent_has_ext or ancestor_ext or node_has_ext_intro) and q_kind not in ("this_act", "internal_schedule"):
                                            continue
                                        if (
                                            src_segs
                                            and src_segs[0].kind == SegmentKind.SCHEDULE
                                            and not enclosing_sch
                                            and ucanon not in ("clause", "subclause")
                                            and q_kind not in ("this_act", "internal_schedule")
                                        ):
                                            continue
                                        if opt_sch and q_kind in ("internal_schedule", "this_act"):
                                            root_p = (Segment(SegmentKind.SCHEDULE, opt_sch),)
                                        elif q_kind == "this_act":
                                            root_p = ()
                                        elif src_segs and src_segs[0].kind == SegmentKind.SCHEDULE and ucanon in ("clause", "subclause"):
                                            root_p = (src_segs[0],)
                                        else:
                                            root_p = enclosing_sch
                                        cand = _build_explicit_path(ucanon, d, root_p)
                                    else:
                                        if q_kind != "this_unit" and (sent_has_ext or sent_has_other_unit):
                                            continue
                                        cand = _resolve_relative_path(path_key, ucanon, d.parens)
                                    if cand is None:
                                        continue
                                    final_p = reconcile_target_path(act, cand, coverage_gaps)
                                    if final_p is None:
                                        continue
                                    resolved.append(
                                        ResolvedCitation(
                                            source_series_id=act.series_id,
                                            source_compilation_id=act.compilation_id,
                                            source_act_title=act.act_title,
                                            source_path=path_key,
                                            source_context=ctx,
                                            raw_text=raw_span,
                                            sentence_context=sent_snippet,
                                            target_series_id=act.series_id,
                                            target_act_title=act.act_title,
                                            target_path=final_p,
                                            used_historical_title=False,
                                            cited_title_text=act.act_title,
                                        )
                                    )
                                i = after_q
                                continue

                    if tok.low in ("under", "see") and i + 1 < n_toks and tokens[i + 1].low == "the":
                        match = title_index.match_tokens(tokens, i + 2)
                        if match is not None:
                            (trec, is_hist, _), end_i = match
                            if not is_amending_like_title(normalize_act_title(trec.name)):
                                raw_span = sent_clean[tok.start : tokens[end_i - 1].end].strip()
                                cited_title = sent_clean[tokens[i + 2].start : tokens[end_i - 1].end].strip()
                                resolved.append(
                                    ResolvedCitation(
                                        source_series_id=act.series_id,
                                        source_compilation_id=act.compilation_id,
                                        source_act_title=act.act_title,
                                        source_path=path_key,
                                        source_context=ctx,
                                        raw_text=raw_span,
                                        sentence_context=sent_snippet,
                                        target_series_id=trec.series_id,
                                        target_act_title=trec.name,
                                        target_path=None,
                                        used_historical_title=is_hist,
                                        cited_title_text=cited_title,
                                    )
                                )
                            i = end_i
                            continue

                    if (
                        tok.low == "within"
                        and i + 4 < n_toks
                        and tokens[i + 1].low == "the"
                        and tokens[i + 2].low == "meaning"
                        and tokens[i + 3].low == "of"
                        and tokens[i + 4].low == "the"
                    ):
                        match = title_index.match_tokens(tokens, i + 5)
                        if match is not None:
                            (trec, is_hist, _), end_i = match
                            if not is_amending_like_title(normalize_act_title(trec.name)):
                                raw_span = sent_clean[tok.start : tokens[end_i - 1].end].strip()
                                cited_title = sent_clean[tokens[i + 5].start : tokens[end_i - 1].end].strip()
                                resolved.append(
                                    ResolvedCitation(
                                        source_series_id=act.series_id,
                                        source_compilation_id=act.compilation_id,
                                        source_act_title=act.act_title,
                                        source_path=path_key,
                                        source_context=ctx,
                                        raw_text=raw_span,
                                        sentence_context=sent_snippet,
                                        target_series_id=trec.series_id,
                                        target_act_title=trec.name,
                                        target_path=None,
                                        used_historical_title=is_hist,
                                        cited_title_text=cited_title,
                                    )
                                )
                            i = end_i
                            continue

                    i += 1

    return resolved
