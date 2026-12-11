#!/usr/bin/env python3
from collections import defaultdict
from dataclasses import dataclass
import re

from auslaw_pipeline.citations import (
    _classify_context,
    is_amending_like_title,
    normalize_act_title,
)
from auslaw_pipeline.models import DefinitionEntry, ParsedAct, ProvisionStatus

RE_TOKEN = re.compile(r"[a-z0-9]+(?:['\-/][a-z0-9]+)*")
RE_CASE_TOKEN = re.compile(r"[A-Za-z0-9]+(?:['\-/][A-Za-z0-9]+)*")
RE_LEAD = re.compile(
    r"\b(?:in|for the purposes of)\s+(?:this|these)\s+"
    r"(act|chapter|part|subpart|division|subdivision|section|subsection|schedule|clause|subclause|"
    r"regulations|regulation|subregulation|rules|rule|subrule|instrument|code|item|"
    r"determination|order|law|ordinance|principles|standard|plan|scheme)\b",
    re.IGNORECASE,
)
RE_LEAD_SUB = re.compile(
    r"\bin\s+(?:subsections?|subclauses?|paragraphs?|subregulations?|subrules?|sections?)\s+\(?[0-9]",
    re.IGNORECASE,
)
RE_LEAD_LIMIT = re.compile(
    r"\bin\s+(subsections?|subclauses?|subregulations?|subrules?)\s+"
    r"((?:\(\w+\)(?:\s*(?:,|and|or)\s*)*)+)(\s+to\s+\()?",
    re.IGNORECASE,
)
RE_BRACKET_LABEL = re.compile(r"\((\w+)\)")
RE_LABEL = re.compile(r"\s*(?:\(\w+\)\s*)?")
RE_NOTE_START = re.compile(r"^\s*(?:Notes?|Examples?)(?:\s+\d+[A-Z]?)?\s*:")
RE_NOTE_INLINE = re.compile(r"\s(?:Notes?|Examples?)(?:\s+\d+[A-Z]?)?:\s")
RE_NEXT_UNIT = re.compile(r"[.;]\s+\(\d+[A-Z]*\)\s+[A-Z]")
RE_DEF_START = re.compile(
    r"[.;]\s+[“\"']?([A-Za-z][A-Za-z0-9 \-()]{0,70}?)[”\"']?(?:,[^.;:]{0,80}?,)?\s+"
    r"(?:means|has the meaning|has the same meaning|includes)\b"
)
RE_QUALIFIER = re.compile(
    r"^\s*,?\s*(?:when used\s+)?(?:in relation to|in respect of|for the purposes of|for|of|in)\s+(.+?)"
    r"(?:,|\s+(?:means?|includes?|has|have|does|do|is|are)\b|:|—|\()",
    re.IGNORECASE,
)
RE_LEAD_CONTEXT = re.compile(
    r"\b(?:when\s+used\s+)?(?:in\s+relation\s+to|in\s+respect\s+of)\s+"
    r"([^:;.\n]{1,120}?)(?=\s*(?::|,\s*(?:unless|in|for|the\s+following)\b))",
    re.IGNORECASE,
)
RE_BRACKET_SPAN = re.compile(r"\[[^\]]+\]")
RE_SHORT_FOR = re.compile(r"\(\s*short\s+for\s+[^()]+\)", re.IGNORECASE)
RE_UNIT_GLOSS = re.compile(
    r"\b((?:chapters?|parts?|subparts?|divisions?|subdivisions?|schedules?|sections?|"
    r"subsections?|paragraphs?|subparagraphs?|regulations?|subregulations?|rules?|subrules?|"
    r"clauses?|subclauses?|items?)\s+[0-9IVXLCDMa-z][A-Za-z0-9.\-()]*"
    r"(?:\s*(?:,|and|or|to)\s*\(?[0-9IVXLCDMa-z][A-Za-z0-9.\-()]*\)?)*)"
    r"\s*\((?!(?:except|other\s+than|including|not\s+including|or|and|within\s+the\s+meaning)\b)"
    r"[^()]{3,160}(?:\([^()]{1,40}\)[^()]{0,80})?\)",
    re.IGNORECASE,
)
RE_SIGNPOST_BRANCH = re.compile(
    r"\([a-z0-9]+\)\s+[^.;:()]{1,160}?(?::\s*see\b|"
    r"—\s*(?:[A-Za-z0-9 _\-]+\s+)?has\s+(?:the|a)\s+meaning\b|"
    r"\bhas\s+(?:the|a)\s+meaning\s+(?:given|affected)\s+by\b)[^.;]*[.;]?",
    re.IGNORECASE,
)
RE_DEF_OF_REF = re.compile(
    r"\bdefinitions?\s+of\s+[“\"']?[A-Za-z0-9][A-Za-z0-9 \-/']{0,60}?[”\"']?(?=\s+(?:in|under)\b|\))",
    re.IGNORECASE,
)
RE_ALL_WTMO = re.compile(
    r"(?:[:;]|(?:\([a-z0-9]+\)))\s*[^:;()]{1,320}?"
    r"\(\s*all\s+within\s+the\s+meaning\s+(?:of|given\s+by)\s+"
    r"(?!(?:this|these)\s+(?:act|regulations?|instrument|rules?|law|code|ordinance)\b)[^()]+\)",
    re.IGNORECASE,
)
_WTMO_STOP = (
    r"(?:a|an|the|any|another|each|every|some|no|such|that|this|these|those|"
    r"is|are|was|were|be|been|being|has|have|had|means?|includes?|including|"
    r"by|in|on|at|to|from|with|under|into|over|after|before|between|among|through|during|"
    r"without|within|except|or|and|if|when|where|who|which)"
)
_WTMO_WORD = rf"(?!{_WTMO_STOP}\b)[A-Za-z0-9][A-Za-z0-9'\-/]*"
RE_WTMO_NP = re.compile(
    rf"\b({_WTMO_WORD}(?:\s+{_WTMO_WORD}){{0,4}}(?:\s+of\s+{_WTMO_WORD}(?:\s+{_WTMO_WORD}){{0,2}})?)"
    r"(\s*,?\s*(?:\(\s*)?within\s+the\s+meaning\s+(?:of|given\s+by)\s+"
    r"(?!(?:this|these)\s+(?:act|regulations?|instrument|rules?|law|code|ordinance)\b|"
    r"that\s+expression\b))",
    re.IGNORECASE,
)
RE_SUBSTANTIVE_VERB = re.compile(
    r"\b(?:means?|includes?|do(?:es)?\s+not\s+include|"
    r"(?:is|are)\s+(?:not\s+)?taken\s+(?:not\s+)?to|(?:is|are)\s+deemed\s+to)\b",
    re.IGNORECASE,
)
LEAD_KIND: dict[str, str] = {
    "chapter": "ch",
    "part": "pt",
    "subpart": "subpart",
    "division": "div",
    "subdivision": "sdiv",
    "schedule": "sch",
    "section": "unit",
    "subsection": "unit",
    "clause": "unit",
    "subclause": "unit",
    "regulation": "unit",
    "subregulation": "unit",
    "rule": "unit",
    "subrule": "unit",
    "item": "unit",
}
UNIT_KEEP = frozenset({"sch", "s", "cl", "it", "ch", "pt", "div", "sdiv"})
UNIT_KINDS = frozenset({"s", "cl", "it"})
SUBUNIT_KINDS = frozenset({"ss", "scl"})
SUBUNIT_NOUNS = frozenset({"subsection", "subclause", "subregulation", "subrule"})
BELOW_SUBPART = frozenset({"div", "sdiv"})
QUALIFIER_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("import", re.compile(r"\bha(?:s|ve) the same meaning as\b", re.IGNORECASE)),
    (
        "signpost",
        re.compile(
            r":\s*see\b|\bha(?:s|ve)\s+the\s+meaning\b|"
            r"\b(?:ha(?:s|ve)\s+)?a\s+meaning\s+(?:\([^()]{1,80}\)\s*)?affected\s+by\b|"
            r"\bis\s+defined\s+in\b",
            re.IGNORECASE,
        ),
    ),
    (
        "deemsNeg",
        re.compile(r"\b(?:is|are) taken not to\b|\b(?:is|are) not taken to\b", re.IGNORECASE),
    ),
    ("excludes", re.compile(r"\bdo(?:es)? not include\b", re.IGNORECASE)),
    ("deemsPos", re.compile(r"\b(?:is|are) taken to\b|\b(?:is|are) deemed to\b", re.IGNORECASE)),
    ("means", re.compile(r"\bmeans?\b", re.IGNORECASE)),
    ("includes", re.compile(r"\bincludes?\b", re.IGNORECASE)),
)
REPLACING_QUALIFIERS = frozenset({"means", "import", "signpost", "other"})
NAME_CONNECTIVES = frozenset(
    {"of", "on", "the", "for", "and", "to", "relating", "in", "a", "an", "against", "between", "with", "by"}
)
QUALIFIER_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "the",
        "any",
        "that",
        "this",
        "to",
        "of",
        "in",
        "relation",
        "respect",
        "for",
        "which",
        "who",
        "particular",
        "each",
        "purposes",
    }
)
LOCATING_QUALIFIERS = frozenset(
    {
        "part",
        "division",
        "subdivision",
        "chapter",
        "section",
        "subsection",
        "schedule",
        "regulation",
        "rule",
        "clause",
    }
)
MAX_NGRAM = 10
MAX_SCOPE_TOKENS = 400_000
ASTERISK_MODE_MIN = 50
NAME_RUN_MIN_CAPS = 4
WINDOW = 16
USAGE_WINDOW = 14
BODY_TEXT_LIMIT = 700

HAZARD_KIND = "definition_binding_hazard"


@dataclass(frozen=True, slots=True)
class ScopedClause:
    term: str
    qualifier: str
    refs: frozenset[str]
    contexts: dict[str, str]
    body: str
    body_words: frozenset[str]
    path: str
    located: bool
    context: tuple[tuple[str, ...], ...]
    within: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class BindingHazardFinding:
    series_id: str
    compilation_id: str
    act_title: str
    context: str
    scope: str
    inherited_scope: str
    inherited_key: str
    inherited_term: str
    inherited_path: str
    inherited_text: str
    inherited_match: str
    changed_key: str
    changed_term: str
    changed_qualifier: str
    changed_path: str
    changed_text: str
    usage_path: str
    usage_text: str


@dataclass(frozen=True, slots=True)
class ActBindingHazards:
    series_id: str
    scope_parents: dict[str, str | None]
    entries: dict[tuple[str, str], tuple[bool, tuple[str, ...]]]
    findings: tuple[BindingHazardFinding, ...]


def _clean(raw: str) -> str:
    return raw.replace("\xa0", " ").replace("‑", "-").replace("’", "'")


def _tokens(raw: str) -> list[str]:
    return RE_TOKEN.findall(_clean(raw).lower())


def _case_tokens(raw: str) -> tuple[list[str], list[bool]]:
    text = _clean(raw)
    low: list[str] = []
    cap: list[bool] = []
    for m in RE_CASE_TOKEN.finditer(text):
        word = m.group(0)
        is_cap = word[0].isupper()
        if is_cap:
            k = m.start() - 1
            while k >= 0 and text[k] in " \t\n\"'“‘(":
                k -= 1
            if k < 0 or text[k] in ".:;—–":
                is_cap = False
        low.append(word.lower())
        cap.append(is_cap)
    return low, cap


def _window(low: list[str], pos: int, width: int) -> str:
    return " ".join(low[max(0, pos - width) : pos + width])


def _word_variants(word: str) -> list[str]:
    base = word[:-2] if word.endswith("'s") and len(word) > 3 else word
    forms = [word, base, base + "'s"]
    if base.endswith("ies") and len(base) > 4:
        stem = base[:-3] + "y"
        forms.extend([stem, stem + "'s"])
    elif base.endswith(("ches", "shes", "xes", "zes", "sses")) and len(base) > 4:
        stem = base[:-2]
        forms.extend([stem, stem + "'s"])
    elif base.endswith("s") and not base.endswith("ss") and len(base) > 3:
        stem = base[:-1]
        forms.extend([stem, stem + "'s"])
    if base.endswith("y") and len(base) > 2 and base[-2] not in "aeiou":
        forms.append(base[:-1] + "ies")
    elif base.endswith(("ch", "sh", "x", "z", "ss")) and len(base) > 2:
        forms.append(base + "es")
    elif not base.endswith("s") and len(base) > 2:
        forms.append(base + "s")
    return list(dict.fromkeys(forms))


def _variants(toks: list[str]) -> list[str]:
    out: list[str] = []
    for last_v in _word_variants(toks[-1]):
        out.append(" ".join(toks[:-1] + [last_v]))
    for idx in range(1, len(toks)):
        if toks[idx] in ("of", "in", "for", "to", "on", "under"):
            for head_v in _word_variants(toks[idx - 1]):
                if not head_v.endswith("'s"):
                    out.append(" ".join(toks[: idx - 1] + [head_v] + toks[idx:]))
            break
    return list(dict.fromkeys(out))


def scope_parent(scope: str) -> str | None:
    if "|" in scope:
        return scope.split("|", 1)[0]
    if scope == "/":
        return None
    parts = scope.strip("/").split("/")
    if len(parts) <= 2:
        return "/"
    return "/" + "/".join(parts[:-2])


def scope_path_up(scope: str) -> list[str]:
    out: list[str] = []
    cur: str | None = scope
    while cur is not None:
        out.append(cur)
        cur = scope_parent(cur)
    return out


def scope_display_path(scope: str) -> str:
    return scope.split("|", 1)[1] if "|" in scope else scope


def _unit_of(path: str) -> str:
    parts = path.strip("/").split("/")
    keep: list[str] = []
    for idx in range(0, len(parts) - 1, 2):
        if parts[idx] not in UNIT_KEEP:
            break
        keep.extend(parts[idx : idx + 2])
    return "/" + "/".join(keep) if keep else "/"


def _container_prefix(container: str, kind: str) -> str | None:
    parts = container.strip("/").split("/")
    last = -1
    for idx in range(0, len(parts) - 1, 2):
        if parts[idx] == kind:
            last = idx
    if last < 0:
        return None
    return "/" + "/".join(parts[: last + 2])


def _classify_qualifier(text: str, term: str) -> str:
    body = text[len(term) :] if _clean(text).lower().startswith(_clean(term).lower()) else text
    head = body[:200]
    best: tuple[str, int] | None = None
    for name, pat in QUALIFIER_PATTERNS:
        m = pat.search(head)
        if m and (best is None or m.start() < best[1]):
            best = (name, m.start())
    return best[0] if best else "other"


def _parse_context_groups(raw_ctx: str) -> tuple[tuple[str, ...], ...]:
    groups: list[list[str]] = [[]]
    for tok in _tokens(raw_ctx):
        if tok == "or":
            groups.append([])
        elif tok not in QUALIFIER_STOPWORDS and tok != "and":
            groups[-1].append(tok)
    return tuple(tuple(dict.fromkeys(g)) for g in groups if g)


def _context_alternatives(text: str, term: str) -> tuple[tuple[str, ...], ...]:
    body = _clean(text)
    head = _clean(term)
    if not body.lower().startswith(head.lower()):
        return ()
    m = RE_QUALIFIER.match(body[len(head) :])
    if not m:
        return ()
    return _parse_context_groups(m.group(1))


def _lead_context(lead: str) -> tuple[tuple[str, ...], ...]:
    m = RE_LEAD_CONTEXT.search(_clean(lead)[:220])
    return _parse_context_groups(m.group(1)) if m else ()


def _is_located(context: tuple[tuple[str, ...], ...]) -> bool:
    return (
        bool(context)
        and context[0][0] in LOCATING_QUALIFIERS
        and all(
            t in LOCATING_QUALIFIERS or t == "to" or len(t) <= 2 or t[0].isdigit()
            for t in context[0]
        )
    )


def _first_qualifier_token(
    groups: tuple[tuple[str, ...], ...], own_tokens: set[str]
) -> str | None:
    if not groups:
        return None
    for tok in groups[0]:
        if tok not in own_tokens:
            return tok
    return groups[0][0]


def _has_word(tok: str, words: set[str] | frozenset[str]) -> bool:
    return bool(set(_word_variants(tok)) & words)


def _shows_context(context: tuple[tuple[str, ...], ...], words: set[str] | frozenset[str]) -> bool:
    return not context or any(all(_has_word(tok, words) for tok in group) for group in context)


def _name_run_end(low: list[str], cap: list[bool], start: int) -> int:
    i = start
    if low[i : i + 1] != ["means"]:
        return 0
    i += 1
    if low[i : i + 1] == ["the"]:
        i += 1
    caps = 0
    n = len(low)
    while i < n and (cap[i] or low[i] in NAME_CONNECTIVES or low[i].isdigit()):
        caps += cap[i]
        i += 1
    return i if caps >= NAME_RUN_MIN_CAPS else 0


def _definition_root(path: str) -> str | None:
    i = path.find("/def/")
    if i < 0:
        return None
    j = path.find("/", i + 5)
    return path if j < 0 else path[:j]


class _TermIndex:
    def __init__(
        self,
        definitions: list[DefinitionEntry],
        contexts: dict[int, tuple[tuple[str, ...], ...]] | None = None,
    ) -> None:
        self.key_of: dict[str, str] = {}
        self.variant_to_key: dict[str, str] = {}
        self.lowercase_only: dict[str, bool] = {}
        qualifier_tokens: dict[str, set[str]] = defaultdict(set)
        unqualified: set[str] = set()
        for idx, d in enumerate(definitions):
            toks = _tokens(d.normalized_term)
            if not toks or sum(len(t) for t in toks) < 3 or len(toks) > MAX_NGRAM:
                continue
            key = " ".join(toks)
            self.key_of[d.normalized_term] = key
            for v in _variants(toks):
                self.variant_to_key.setdefault(v, key)
            self.lowercase_only[key] = self.lowercase_only.get(key, True) and d.term == d.term.lower()
            ctx = contexts[idx] if contexts is not None and idx in contexts else _context_alternatives(d.text, d.term)
            q = _first_qualifier_token(ctx, set(toks))
            if q is None:
                unqualified.add(key)
            else:
                qualifier_tokens[key].add(q)
        for key in set(self.key_of.values()):
            self.variant_to_key[key] = key
        self.general: frozenset[str] = frozenset(unqualified)
        self.required_qualifier: dict[str, set[str]] = {
            k: v for k, v in qualifier_tokens.items() if k not in unqualified
        }

    def _select_spans(self, low: list[str], start: int) -> list[tuple[int, int, str]]:
        n = len(low)
        candidates: list[tuple[int, int, int, str]] = []
        for i in range(start, n):
            for size in range(min(MAX_NGRAM, n - i), 0, -1):
                key = self.variant_to_key.get(" ".join(low[i : i + size]))
                if key is not None:
                    candidates.append((-size, i, i + size, key))
        if not candidates:
            return []
        candidates.sort()
        occupied = [False] * n
        chosen: list[tuple[int, int, str]] = []
        for _, i, j, key in candidates:
            if any(occupied[i:j]):
                continue
            for pos in range(i, j):
                occupied[pos] = True
            chosen.append((i, j, key))
        chosen.sort()
        return chosen

    def present_keys(self, low: list[str], start: int) -> set[str]:
        return {key for _, _, key in self._select_spans(low, start)}

    def hits(
        self,
        low: list[str],
        cap: list[bool],
        start: int,
        head: set[str],
    ) -> dict[str, list[int]]:
        found: dict[str, list[int]] = defaultdict(list)
        n = len(low)
        for i, j, key in self._select_spans(low, start):
            has_cap = any(cap[i:j])
            need = self.required_qualifier.get(key)
            if has_cap and self.lowercase_only.get(key):
                continue
            if has_cap and (
                (i > 0 and cap[i - 1])
                or (j < n and cap[j])
                or (j + 1 < n and low[j] == "of" and cap[j + 1])
                or (i > 1 and low[i - 1] == "of" and cap[i - 2])
            ):
                continue
            if need and not (need & head) and not (need & set(low[max(0, i - WINDOW) : j + WINDOW])):
                continue
            found[key].append(i)
        return found


def _definition_bodies(act: ParsedAct) -> dict[str, list[str]]:
    bodies: dict[str, list[str]] = defaultdict(list)
    for path, node in act.provisions.items():
        if node.status != ProvisionStatus.ACTIVE or not node.text:
            continue
        root = _definition_root(path)
        if root is None or RE_NOTE_START.match(node.text):
            continue
        bodies[root].append(node.text)
    return bodies


def _starred_refs(act: ParsedAct, index: _TermIndex) -> dict[str, set[str]]:
    starred: dict[str, set[str]] = defaultdict(set)
    for usage in act.asterisked_usages:
        root = _definition_root(usage.source_path)
        if root is None:
            continue
        toks = _tokens(usage.normalized_term)
        if toks:
            joined = " ".join(toks)
            starred[root].add(index.variant_to_key.get(joined, joined))
    return starred


def _clean_body(texts: list[str], key: str, index: _TermIndex) -> str:
    body = _clean(" ".join(texts))
    m = RE_NOTE_INLINE.search(body)
    if m:
        body = body[: m.start()]
    m = RE_NEXT_UNIT.search(body)
    if m:
        body = body[: m.start() + 1]
    for m in RE_DEF_START.finditer(body):
        other = index.variant_to_key.get(" ".join(_tokens(m.group(1))))
        if other is not None and other != key:
            body = body[: m.start() + 1]
            break
    body = RE_BRACKET_SPAN.sub(" ", body)
    return re.sub(r" {2,}", " ", body).strip()


def _strip_ref_spans(body: str) -> str:
    text = RE_SHORT_FOR.sub(" ", body)
    text = RE_UNIT_GLOSS.sub(r"\1", text)
    text = RE_SIGNPOST_BRANCH.sub(" ", text)
    text = RE_ALL_WTMO.sub(" ", text)
    text = RE_DEF_OF_REF.sub(" ", text)
    text = RE_WTMO_NP.sub(r" \2", text)
    return text


def _is_unit(path: str) -> bool:
    parts = path.strip("/").split("/")
    return any(parts[idx] in UNIT_KINDS for idx in range(0, len(parts) - 1, 2))


def _lead_match(text: str, anchored: bool) -> tuple[str | None, bool, tuple[str, ...]]:
    if anchored:
        start = RE_LABEL.match(text).end()
        m = RE_LEAD.match(text, start)
        sub = RE_LEAD_SUB.match(text, start)
        limit = RE_LEAD_LIMIT.match(text, start)
    else:
        head = text[:160]
        m = RE_LEAD.search(head)
        sub = RE_LEAD_SUB.search(head)
        limit = RE_LEAD_LIMIT.search(head)
    if m:
        return m.group(1).lower(), True, ()
    if not sub:
        return None, False, ()
    if not limit or limit.group(3):
        return None, True, ()
    labels = RE_BRACKET_LABEL.findall(limit.group(2))
    return None, True, tuple(f"{kind}/{label}" for label in labels for kind in sorted(SUBUNIT_KINDS))


def _is_lead_in(text: str) -> bool:
    return _lead_match(text, True)[1]


def _context_group(path: str) -> str:
    sub = _own_subunit(path)
    return sub[0] if sub else _unit_of(path)


def _own_subunit(path: str) -> tuple[str, ...]:
    parts = path.strip("/").split("/")
    for idx in range(0, len(parts) - 1, 2):
        if parts[idx] in SUBUNIT_KINDS:
            return ("/" + "/".join(parts[: idx + 2]),)
        if parts[idx] == "def":
            break
    return ()


def _definition_scope(
    act: ParsedAct, d: DefinitionEntry
) -> tuple[str, tuple[str, ...], tuple[tuple[str, ...], ...]] | None:
    parent_path = d.source_path.rsplit("/def/", 1)[0] if "/def/" in d.source_path else d.source_path
    pnode = act.provisions.get(parent_path)
    unit = _unit_of(d.source_path)
    unode = act.provisions.get(unit)
    container = (pnode.container_path if pnode else None) or (unode.container_path if unode else "/")
    lead = (pnode.text if pnode else "") or (unode.text if unode else "")
    noun, found, limits = _lead_match(lead, False)
    lead_ctx = _lead_context(lead) if found else ()
    if not found:
        noun, found, limits = _lead_match(d.text, True)
    if not found:
        return None if _is_unit(unit) else (d.scope_path, (), ())
    if noun is None:
        return f"{container}|{unit}", tuple(f"{unit}/{limit}" for limit in limits), lead_ctx
    lead_kind = LEAD_KIND.get(noun)
    if lead_kind == "unit":
        within = _own_subunit(d.source_path) if noun in SUBUNIT_NOUNS else ()
        return f"{container}|{unit}", within, lead_ctx
    if lead_kind == "subpart":
        parts = container.strip("/").split("/")
        return (container, (), lead_ctx) if len(parts) >= 2 and parts[-2] in BELOW_SUBPART else None
    if lead_kind is None or lead_kind == "sch":
        return d.scope_path, (), lead_ctx
    return _container_prefix(container, lead_kind) or d.scope_path, (), lead_ctx


def extract_scoped_clauses(act: ParsedAct) -> tuple[_TermIndex, dict[tuple[str, str], list[ScopedClause]]]:
    placed_by_idx: dict[int, tuple[str, tuple[str, ...], tuple[tuple[str, ...], ...]]] = {}
    ctx_by_idx: dict[int, tuple[tuple[str, ...], ...]] = {}
    for idx, d in enumerate(act.definitions):
        placed = _definition_scope(act, d)
        def_ctx = _context_alternatives(d.text, d.term)
        if placed is not None:
            placed_by_idx[idx] = placed
            ctx_by_idx[idx] = def_ctx or placed[2]
        else:
            ctx_by_idx[idx] = def_ctx

    index = _TermIndex(act.definitions, ctx_by_idx)
    bodies = _definition_bodies(act)
    starred = _starred_refs(act, index)
    asterisk_mode = len(act.asterisked_usages) >= ASTERISK_MODE_MIN
    clauses: dict[tuple[str, str], list[ScopedClause]] = defaultdict(list)
    for idx, d in enumerate(act.definitions):
        key = index.key_of.get(d.normalized_term)
        placed = placed_by_idx.get(idx)
        if key is None or placed is None:
            continue
        qualifier = "signpost" if d.is_signpost else _classify_qualifier(d.text, d.term)
        body = _clean_body(bodies.get(d.source_path, [d.text]), key, index)
        clean_term = _clean(d.term)
        if body.lower().startswith(clean_term.lower()):
            ref_body = body[: len(clean_term)] + " " + _strip_ref_spans(body[len(clean_term) :])
        else:
            ref_body = _strip_ref_spans(body)
        low, cap = _case_tokens(ref_body)
        own = _tokens(d.normalized_term)
        skip = len(own) if low[: len(own)] == own else 0
        pure_redirect = qualifier in ("signpost", "import") and not RE_SUBSTANTIVE_VERB.search(
            ref_body[len(clean_term) :] if ref_body.lower().startswith(clean_term.lower()) else ref_body
        )
        if pure_redirect:
            hits: dict[str, list[int]] = {}
            refs: set[str] = set()
        else:
            hits = index.hits(low, cap, skip, set(low[: skip + 20]))
            run_end = _name_run_end(low, cap, skip)
            if run_end:
                hits = {z: [p for p in ps if p >= run_end] for z, ps in hits.items()}
                hits = {z: ps for z, ps in hits.items() if ps}
            hits.pop(key, None)
            if asterisk_mode:
                present = index.present_keys(low, skip)
                refs = {
                    z
                    for z in starred.get(d.source_path, ())
                    if z in index.variant_to_key and z != key and z in present
                }
            else:
                refs = set(hits)
        scope, within, _ = placed
        context = ctx_by_idx[idx]
        clauses[(scope, key)].append(
            ScopedClause(
                term=d.term,
                qualifier=qualifier,
                refs=frozenset(refs),
                contexts={z: _window(low, ps[0], WINDOW) for z, ps in hits.items()},
                body=body[:BODY_TEXT_LIMIT],
                body_words=frozenset(low),
                path=d.source_path,
                located=_is_located(context),
                context=context,
                within=within,
            )
        )
    return index, clauses


CHANGE_ORDER: tuple[str, ...] = (
    "means",
    "excludes",
    "deemsNeg",
    "includes",
    "deemsPos",
    "import",
    "signpost",
    "other",
)


def _strongest(group: list[ScopedClause]) -> ScopedClause:
    return min(group, key=lambda c: CHANGE_ORDER.index(c.qualifier))


def _replaces(group: list[ScopedClause]) -> bool:
    return any(c.qualifier in REPLACING_QUALIFIERS for c in group)


def _is_root_scope(scope: str) -> bool:
    return scope_parent(scope) is None or (scope.startswith("/sch/") and scope.count("/") == 2)


@dataclass(frozen=True, slots=True)
class _Usage:
    uses: dict[str, list[tuple[str, str]]]
    words: dict[str, set[str]]

    def first(
        self, key: str, context: tuple[tuple[str, ...], ...], within: tuple[str, ...]
    ) -> tuple[str, str] | None:
        for path, text in self.uses.get(key, ()):
            if within and not any(path == p or path.startswith(p + "/") for p in within):
                continue
            if _shows_context(context, self.words[_context_group(path)]):
                return path, text
        return None


def _usage_limits(group: list[ScopedClause]) -> tuple[str, ...]:
    if any(not c.within for c in group):
        return ()
    return tuple(sorted({p for c in group for p in c.within}))


def _pick_use(
    candidates: list[ScopedClause],
    used: _Usage,
    key: str,
    within: tuple[str, ...],
    has_general: bool,
) -> tuple[ScopedClause, tuple[str, str]] | None:
    for clause in candidates:
        use = used.first(key, clause.context if has_general else (), within)
        if use is not None:
            return clause, use
    return None


class _ScopeUsage:
    def __init__(self, act: ParsedAct, index: _TermIndex) -> None:
        self._act = act
        self._index = index
        self._cache: dict[str, _Usage | None] = {}
        self._lead_paths = {
            d.source_path.rsplit("/def/", 1)[0] for d in act.definitions if "/def/" in d.source_path
        }

    def _nodes(self, scope: str):
        if "|" in scope:
            unit = scope.split("|", 1)[1]
            prefix = unit + "/"
            for path, node in self._act.provisions.items():
                if "/def/" in path or node.status != ProvisionStatus.ACTIVE:
                    continue
                if path == unit or path.startswith(prefix):
                    yield path, node
        else:
            prefix = scope + "/"
            for path, node in self._act.provisions.items():
                if "/def/" in path or node.status != ProvisionStatus.ACTIVE:
                    continue
                if node.container_path == scope or node.container_path.startswith(prefix):
                    yield path, node

    def of(self, scope: str) -> _Usage | None:
        if scope in self._cache:
            return self._cache[scope]
        uses: dict[str, list[tuple[str, str]]] = defaultdict(list)
        words: dict[str, set[str]] = defaultdict(set)
        total = 0
        for path, node in self._nodes(scope):
            if not node.text or RE_NOTE_START.match(node.text):
                continue
            if path in self._lead_paths and _is_lead_in(node.text):
                continue
            note = RE_NOTE_INLINE.search(node.text)
            raw_text = node.text[: note.start()] if note else node.text
            low, cap = _case_tokens(RE_BRACKET_SPAN.sub(" ", raw_text))
            total += len(low)
            if total > MAX_SCOPE_TOKENS:
                self._cache[scope] = None
                return None
            words[_context_group(path)].update(low)
            for key, positions in self._index.hits(low, cap, 0, set()).items():
                uses[key].append((path, _window(low, positions[0], USAGE_WINDOW)))
        result = _Usage(uses=dict(uses), words=dict(words))
        self._cache[scope] = result
        return result


def _inherits_from(
    clauses: dict[tuple[str, str], list[ScopedClause]],
    scope: str,
    key: str,
    ancestor: str,
) -> bool:
    cur: str | None = scope
    while cur is not None:
        group = clauses.get((cur, key))
        if cur == ancestor:
            return bool(group)
        if group and _replaces(group):
            return False
        cur = scope_parent(cur)
    return False


def analyze_act_binding_hazards(act: ParsedAct) -> ActBindingHazards | None:
    if not act.definitions or is_amending_like_title(normalize_act_title(act.act_title)):
        return None
    index, clauses = extract_scoped_clauses(act)
    if not clauses:
        return None

    terms_at: dict[str, set[str]] = defaultdict(set)
    users: dict[tuple[str, str], set[str]] = defaultdict(set)
    for (scope, key), group in clauses.items():
        terms_at[scope].add(key)
        for clause in group:
            for z in clause.refs:
                users[(scope, z)].add(key)

    usage = _ScopeUsage(act, index)
    findings: list[BindingHazardFinding] = []
    for scope in sorted(s for s in terms_at if not _is_root_scope(s)):
        ancestors = scope_path_up(scope)[1:]
        seen: set[tuple[str, str]] = set()
        for z in sorted(terms_at[scope]):
            z_group = clauses[(scope, z)]
            z_contexts = [c.context for c in z_group if not c.located]
            require_z_ctx = len(z_contexts) == len(z_group) and all(z_contexts)
            for ancestor in ancestors:
                for x in sorted(users.get((ancestor, z), ())):
                    if x == z or (x, z) in seen:
                        continue
                    if not _inherits_from(clauses, scope, x, ancestor):
                        continue
                    candidates = sorted(
                        (
                            c
                            for c in clauses[(ancestor, x)]
                            if z in c.refs
                            and not c.located
                            and (
                                not require_z_ctx
                                or any(_shows_context(z_ctx, c.body_words) for z_ctx in z_contexts)
                            )
                        ),
                        key=lambda c: len(c.context),
                    )
                    if not candidates:
                        continue
                    seen.add((x, z))
                    used = usage.of(scope)
                    if used is None:
                        continue
                    picked = _pick_use(
                        candidates, used, x, _usage_limits(clauses[(scope, z)]), x in index.general
                    )
                    if picked is None:
                        continue
                    inherited, (usage_path, usage_text) = picked
                    changed = _strongest(clauses[(scope, z)])
                    findings.append(
                        BindingHazardFinding(
                            series_id=act.series_id,
                            compilation_id=act.compilation_id,
                            act_title=act.act_title,
                            context=_classify_context(act, changed.path, changed.body),
                            scope=scope,
                            inherited_scope=ancestor,
                            inherited_key=x,
                            inherited_term=inherited.term,
                            inherited_path=inherited.path,
                            inherited_text=inherited.body,
                            inherited_match=inherited.contexts.get(z, ""),
                            changed_key=z,
                            changed_term=changed.term,
                            changed_qualifier=changed.qualifier,
                            changed_path=changed.path,
                            changed_text=changed.body,
                            usage_path=usage_path,
                            usage_text=usage_text,
                        )
                    )
    if not findings:
        return None

    scope_parents: dict[str, str | None] = {}
    for scope in terms_at:
        for s in scope_path_up(scope):
            scope_parents.setdefault(s, scope_parent(s))
    entries = {
        node: (_replaces(group), tuple(sorted(set().union(*(c.refs for c in group)))))
        for node, group in clauses.items()
    }
    return ActBindingHazards(
        series_id=act.series_id,
        scope_parents=scope_parents,
        entries=entries,
        findings=tuple(findings),
    )


def analyze_binding_hazards(parsed_acts: dict[str, ParsedAct]) -> list[ActBindingHazards]:
    out: list[ActBindingHazards] = []
    for sid in sorted(parsed_acts):
        result = analyze_act_binding_hazards(parsed_acts[sid])
        if result is not None:
            out.append(result)
    return out
