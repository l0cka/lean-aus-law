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
    r"\b(?:in|for the purposes of)\s+(?:this|the|these)\s+"
    r"(act|chapter|part|subpart|division|subdivision|section|subsection|schedule|clause|subclause|"
    r"regulations|regulation|subregulation|rules|rule|subrule|instrument|code|item|"
    r"determination|order|law|ordinance|principles|standard|plan|scheme)\b",
    re.IGNORECASE,
)
RE_LEAD_SUB = re.compile(
    r"\bin\s+(?:subsections?|subclauses?|paragraphs?|subregulations?|subrules?|sections?)\s+\(?[0-9]",
    re.IGNORECASE,
)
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
BELOW_SUBPART = frozenset({"div", "sdiv"})
QUALIFIER_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("import", re.compile(r"\bha(?:s|ve) the same meaning as\b", re.IGNORECASE)),
    (
        "signpost",
        re.compile(r":\s*see\b|\bha(?:s|ve) the meaning\b|\bis defined in\b", re.IGNORECASE),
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
MAX_NGRAM = 6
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
    path: str
    located: bool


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


def _variants(toks: list[str]) -> list[str]:
    out = [" ".join(toks)]
    last = toks[-1]
    if last.endswith("s") and len(last) > 3:
        out.append(" ".join(toks[:-1] + [last[:-1]]))
    elif len(last) > 2:
        out.append(" ".join(toks[:-1] + [last + "s"]))
    return out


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


def _context_qualifier(text: str, term: str) -> str | None:
    body = _clean(text)
    head = _clean(term)
    if not body.lower().startswith(head.lower()):
        return None
    m = RE_QUALIFIER.match(body[len(head) :])
    if not m:
        return None
    for tok in _tokens(m.group(1)):
        if tok not in QUALIFIER_STOPWORDS:
            return tok
    return None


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
    def __init__(self, definitions: list[DefinitionEntry]) -> None:
        self.key_of: dict[str, str] = {}
        self.variant_to_key: dict[str, str] = {}
        self.lowercase_only: dict[str, bool] = {}
        qualifier_tokens: dict[str, set[str]] = defaultdict(set)
        unqualified: set[str] = set()
        for d in definitions:
            toks = _tokens(d.normalized_term)
            if not toks or sum(len(t) for t in toks) < 3 or len(toks) > MAX_NGRAM:
                continue
            key = " ".join(toks)
            self.key_of[d.normalized_term] = key
            for v in _variants(toks):
                self.variant_to_key.setdefault(v, key)
            self.lowercase_only[key] = self.lowercase_only.get(key, True) and d.term == d.term.lower()
            q = _context_qualifier(d.text, d.term)
            if q is None:
                unqualified.add(key)
            else:
                qualifier_tokens[key].add(q)
        for key in set(self.key_of.values()):
            self.variant_to_key[key] = key
        self.required_qualifier: dict[str, set[str]] = {
            k: v for k, v in qualifier_tokens.items() if k not in unqualified
        }

    def hits(
        self,
        low: list[str],
        cap: list[bool],
        start: int,
        head: set[str],
    ) -> dict[str, list[int]]:
        found: dict[str, list[int]] = defaultdict(list)
        i = start
        n = len(low)
        while i < n:
            hit = 0
            for size in range(min(MAX_NGRAM, n - i), 0, -1):
                key = self.variant_to_key.get(" ".join(low[i : i + size]))
                if key is None:
                    continue
                hit = size
                j = i + size
                has_cap = any(cap[i:j])
                need = self.required_qualifier.get(key)
                if has_cap and self.lowercase_only.get(key):
                    pass
                elif has_cap and (
                    (i > 0 and cap[i - 1])
                    or (j < n and cap[j])
                    or (j + 1 < n and low[j] == "of" and cap[j + 1])
                    or (i > 1 and low[i - 1] == "of" and cap[i - 2])
                ):
                    pass
                elif need and not (need & head) and not (need & set(low[max(0, i - WINDOW) : j + WINDOW])):
                    pass
                else:
                    found[key].append(i)
                break
            i += hit or 1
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
    return body


def _is_unit(path: str) -> bool:
    parts = path.strip("/").split("/")
    return any(parts[idx] in UNIT_KINDS for idx in range(0, len(parts) - 1, 2))


def _lead_match(text: str, anchored: bool) -> tuple[str | None, bool]:
    if anchored:
        start = RE_LABEL.match(text).end()
        m = RE_LEAD.match(text, start)
        sub = RE_LEAD_SUB.match(text, start)
    else:
        head = text[:160]
        m = RE_LEAD.search(head)
        sub = RE_LEAD_SUB.search(head)
    if m:
        return m.group(1).lower(), True
    return None, bool(sub)


def _is_lead_in(text: str) -> bool:
    return _lead_match(text, True)[1]


def _definition_scope(act: ParsedAct, d: DefinitionEntry) -> str | None:
    parent_path = d.source_path.rsplit("/def/", 1)[0] if "/def/" in d.source_path else d.source_path
    pnode = act.provisions.get(parent_path)
    unit = _unit_of(d.source_path)
    unode = act.provisions.get(unit)
    container = (pnode.container_path if pnode else None) or (unode.container_path if unode else "/")
    lead = (pnode.text if pnode else "") or (unode.text if unode else "")
    noun, found = _lead_match(lead, False)
    if not found:
        noun, found = _lead_match(d.text, True)
    if not found:
        return None if _is_unit(unit) else d.scope_path
    if noun is None:
        return f"{container}|{unit}"
    lead_kind = LEAD_KIND.get(noun)
    if lead_kind == "unit":
        return f"{container}|{unit}"
    if lead_kind == "subpart":
        parts = container.strip("/").split("/")
        return container if len(parts) >= 2 and parts[-2] in BELOW_SUBPART else None
    if lead_kind is None or lead_kind == "sch":
        return d.scope_path
    return _container_prefix(container, lead_kind) or d.scope_path


def extract_scoped_clauses(act: ParsedAct) -> tuple[_TermIndex, dict[tuple[str, str], list[ScopedClause]]]:
    index = _TermIndex(act.definitions)
    bodies = _definition_bodies(act)
    starred = _starred_refs(act, index)
    asterisk_mode = len(act.asterisked_usages) >= ASTERISK_MODE_MIN
    clauses: dict[tuple[str, str], list[ScopedClause]] = defaultdict(list)
    for d in act.definitions:
        key = index.key_of.get(d.normalized_term)
        if key is None:
            continue
        qualifier = "signpost" if d.is_signpost else _classify_qualifier(d.text, d.term)
        body = _clean_body(bodies.get(d.source_path, [d.text]), key, index)
        low, cap = _case_tokens(body)
        own = _tokens(d.normalized_term)
        skip = len(own) if low[: len(own)] == own else 0
        hits = index.hits(low, cap, skip, set(low[: skip + 20]))
        run_end = _name_run_end(low, cap, skip)
        if run_end:
            hits = {z: [p for p in ps if p >= run_end] for z, ps in hits.items()}
            hits = {z: ps for z, ps in hits.items() if ps}
        hits.pop(key, None)
        if asterisk_mode:
            refs = {
                z for z in starred.get(d.source_path, ()) if z in index.variant_to_key and z != key
            }
        else:
            refs = set(hits)
        scope = _definition_scope(act, d)
        if scope is None:
            continue
        clauses[(scope, key)].append(
            ScopedClause(
                term=d.term,
                qualifier=qualifier,
                refs=frozenset(refs),
                contexts={z: _window(low, ps[0], WINDOW) for z, ps in hits.items()},
                body=body[:BODY_TEXT_LIMIT],
                path=d.source_path,
                located=_context_qualifier(d.text, d.term) in LOCATING_QUALIFIERS,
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


class _ScopeUsage:
    def __init__(self, act: ParsedAct, index: _TermIndex) -> None:
        self._act = act
        self._index = index
        self._cache: dict[str, dict[str, tuple[str, str]] | None] = {}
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

    def of(self, scope: str) -> dict[str, tuple[str, str]] | None:
        if scope in self._cache:
            return self._cache[scope]
        used: dict[str, tuple[str, str]] = {}
        total = 0
        for path, node in self._nodes(scope):
            if not node.text or RE_NOTE_START.match(node.text):
                continue
            if path in self._lead_paths and _is_lead_in(node.text):
                continue
            note = RE_NOTE_INLINE.search(node.text)
            low, cap = _case_tokens(node.text[: note.start()] if note else node.text)
            total += len(low)
            if total > MAX_SCOPE_TOKENS:
                self._cache[scope] = None
                return None
            for key, positions in self._index.hits(low, cap, 0, set()).items():
                if key not in used:
                    used[key] = (path, _window(low, positions[0], USAGE_WINDOW))
        self._cache[scope] = used
        return used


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
            for ancestor in ancestors:
                for x in sorted(users.get((ancestor, z), ())):
                    if x == z or (x, z) in seen:
                        continue
                    if not _inherits_from(clauses, scope, x, ancestor):
                        continue
                    inherited = next(
                        (c for c in clauses[(ancestor, x)] if z in c.refs and not c.located), None
                    )
                    if inherited is None:
                        continue
                    seen.add((x, z))
                    used = usage.of(scope)
                    if used is None or x not in used:
                        continue
                    changed = _strongest(clauses[(scope, z)])
                    usage_path, usage_text = used[x]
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
