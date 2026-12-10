#!/usr/bin/env python3
from dataclasses import asdict, dataclass, field
from enum import StrEnum
import hashlib
from typing import Any


class SegmentKind(StrEnum):
    CHAPTER = "ch"
    PART = "pt"
    DIVISION = "div"
    SUBDIVISION = "sdiv"
    SECTION = "s"
    SUBSECTION = "ss"
    PARAGRAPH = "p"
    SUBPARAGRAPH = "sp"
    SUBSUBPARAGRAPH = "ssp"
    SUBSUBSUBPARAGRAPH = "sssp"
    SCHEDULE = "sch"
    CLAUSE = "cl"
    SUBCLAUSE = "scl"
    ITEM = "it"
    SUBITEM = "sit"
    DEFINITION = "def"


class ActStatus(StrEnum):
    IN_FORCE = "inForce"
    REPEALED = "repealed"
    CEASED = "ceased"
    NEVER_EFFECTIVE = "neverEffective"


class ProvisionStatus(StrEnum):
    ACTIVE = "active"
    REPEALED = "repealed"
    UNCOMMENCED = "uncommenced"


@dataclass(frozen=True, slots=True)
class Segment:
    kind: SegmentKind
    number: str


def format_path(segments: tuple[Segment, ...]) -> str:
    if not segments:
        return "/"
    return "/" + "/".join(f"{seg.kind.value}/{seg.number}" for seg in segments)


def parse_path(path_str: str) -> tuple[Segment, ...]:
    stripped = path_str.strip("/")
    if not stripped:
        return ()
    parts = stripped.split("/")
    if len(parts) % 2 != 0:
        raise ValueError(f"Invalid canonical path: {path_str}")
    out: list[Segment] = []
    for idx in range(0, len(parts), 2):
        out.append(Segment(SegmentKind(parts[idx]), parts[idx + 1]))
    return tuple(out)


@dataclass(frozen=True, slots=True)
class ActRecord:
    series_id: str
    name: str
    collection: str
    series_type: str | None
    is_principal: bool
    status_as_of: ActStatus
    making_date: str | None
    repeal_date: str | None
    repeal_evidence: str
    historical_names: tuple[str, ...]
    has_unincorporated_amendments: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "ActRecord":
        return cls(
            series_id=raw["series_id"],
            name=raw["name"],
            collection=raw["collection"],
            series_type=raw.get("series_type"),
            is_principal=bool(raw["is_principal"]),
            status_as_of=ActStatus(raw["status_as_of"]),
            making_date=raw.get("making_date"),
            repeal_date=raw.get("repeal_date"),
            repeal_evidence=raw.get("repeal_evidence", ""),
            historical_names=tuple(raw.get("historical_names", ())),
            has_unincorporated_amendments=bool(raw.get("has_unincorporated_amendments", False)),
        )


@dataclass(frozen=True, slots=True)
class CompilationDoc:
    volume_number: int
    unique_type_number: int
    rectification_version: int
    format_name: str
    extension: str
    start_date: str
    retrospective_start: str
    size_in_bytes: int
    local_relpath: str
    sha256: str


@dataclass(frozen=True, slots=True)
class CompilationRecord:
    series_id: str
    compilation_id: str
    compilation_number: str
    act_title: str
    start_date: str
    has_unincorporated_amendments: bool
    documents: tuple[CompilationDoc, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "CompilationRecord":
        docs = tuple(CompilationDoc(**d) for d in raw.get("documents", ()))
        return cls(
            series_id=raw["series_id"],
            compilation_id=raw["compilation_id"],
            compilation_number=raw.get("compilation_number", ""),
            act_title=raw["act_title"],
            start_date=raw["start_date"],
            has_unincorporated_amendments=bool(raw.get("has_unincorporated_amendments", False)),
            documents=docs,
        )


@dataclass(slots=True)
class ProvisionNode:
    path: str
    container_path: str
    status: ProvisionStatus
    sibling_count: int = 1
    heading: str = ""
    text: str = ""
    repeal_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "container_path": self.container_path,
            "status": self.status.value,
            "sibling_count": self.sibling_count,
            "heading": self.heading,
            "text": self.text,
            "repeal_note": self.repeal_note,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "ProvisionNode":
        return cls(
            path=raw["path"],
            container_path=raw.get("container_path", "/"),
            status=ProvisionStatus(raw["status"]),
            sibling_count=int(raw.get("sibling_count", 1)),
            heading=raw.get("heading", ""),
            text=raw.get("text", ""),
            repeal_note=raw.get("repeal_note", ""),
        )


@dataclass(frozen=True, slots=True)
class DefinitionEntry:
    term: str
    normalized_term: str
    source_path: str
    scope_path: str
    text: str
    is_signpost: bool


@dataclass(frozen=True, slots=True)
class TermUsage:
    term: str
    normalized_term: str
    source_path: str
    snippet: str


@dataclass(frozen=True, slots=True)
class EndnoteFinding:
    kind: str
    provision_label: str
    canonical_path: str | None
    raw_text: str
    evidence: str


@dataclass(slots=True)
class ParsedAct:
    series_id: str
    compilation_id: str
    act_title: str
    provisions: dict[str, ProvisionNode] = field(default_factory=dict)
    definitions: list[DefinitionEntry] = field(default_factory=list)
    asterisked_usages: list[TermUsage] = field(default_factory=list)
    endnote_findings: list[EndnoteFinding] = field(default_factory=list)
    has_dictionary: bool = False
    uses_regulation_style: bool = False
    schedule_uses_sections: set[str] = field(default_factory=set)
    raw_heading_tokens: set[str] = field(default_factory=set)

    def to_dict(self) -> dict[str, Any]:
        return {
            "series_id": self.series_id,
            "compilation_id": self.compilation_id,
            "act_title": self.act_title,
            "provisions": {k: v.to_dict() for k, v in self.provisions.items()},
            "definitions": [asdict(d) for d in self.definitions],
            "asterisked_usages": [asdict(u) for u in self.asterisked_usages],
            "endnote_findings": [asdict(e) for e in self.endnote_findings],
            "has_dictionary": self.has_dictionary,
            "uses_regulation_style": self.uses_regulation_style,
            "schedule_uses_sections": sorted(self.schedule_uses_sections),
            "raw_heading_tokens": sorted(self.raw_heading_tokens),
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "ParsedAct":
        return cls(
            series_id=raw["series_id"],
            compilation_id=raw["compilation_id"],
            act_title=raw["act_title"],
            provisions={k: ProvisionNode.from_dict(v) for k, v in raw.get("provisions", {}).items()},
            definitions=[DefinitionEntry(**d) for d in raw.get("definitions", ())],
            asterisked_usages=[TermUsage(**u) for u in raw.get("asterisked_usages", ())],
            endnote_findings=[EndnoteFinding(**e) for e in raw.get("endnote_findings", ())],
            has_dictionary=bool(raw.get("has_dictionary", False)),
            uses_regulation_style=bool(raw.get("uses_regulation_style", False)),
            schedule_uses_sections=set(raw.get("schedule_uses_sections", ())),
            raw_heading_tokens=set(raw.get("raw_heading_tokens", ())),
        )


@dataclass(frozen=True, slots=True)
class ResolvedCitation:
    source_series_id: str
    source_compilation_id: str
    source_act_title: str
    source_path: str
    source_context: str
    raw_text: str
    sentence_context: str
    target_series_id: str
    target_act_title: str
    target_path: str | None
    used_historical_title: bool
    cited_title_text: str


SCHEMA_COLUMNS: tuple[str, ...] = (
    "fault_id",
    "snapshot_date",
    "basis",
    "context",
    "family",
    "kind",
    "source_series_id",
    "source_compilation_id",
    "source_act_title",
    "source_path",
    "source_citation",
    "register_url",
    "raw_reference_text",
    "sentence_context",
    "target_series_id",
    "target_act_title",
    "target_path",
    "evidence",
    "lean_theorem",
)


def make_fault_id(
    basis: str,
    kind: str,
    source_series_id: str,
    source_path: str,
    target_series_id: str | None,
    target_path: str | None,
    raw_reference_text: str,
) -> str:
    digest = hashlib.sha256(
        "|".join(
            [
                basis,
                kind,
                source_series_id,
                source_path,
                target_series_id or "",
                target_path or "",
                raw_reference_text.strip(),
            ]
        ).encode("utf-8")
    ).hexdigest()[:12]
    return f"auslaw-{basis}-{digest}"


@dataclass(frozen=True, slots=True)
class FaultRecord:
    fault_id: str
    snapshot_date: str
    basis: str
    context: str
    family: str
    kind: str
    source_series_id: str
    source_compilation_id: str
    source_act_title: str
    source_path: str
    source_citation: str
    register_url: str
    raw_reference_text: str
    sentence_context: str
    target_series_id: str | None
    target_act_title: str | None
    target_path: str | None
    evidence: str
    lean_theorem: str | None

    def to_dict(self) -> dict[str, Any]:
        return {col: getattr(self, col) for col in SCHEMA_COLUMNS}


HAZARD_COLUMNS: tuple[str, ...] = (
    "hazard_id",
    "snapshot_date",
    "kind",
    "context",
    "source_series_id",
    "source_compilation_id",
    "source_act_title",
    "register_url",
    "scope_path",
    "inherited_term",
    "inherited_scope_path",
    "inherited_definition_path",
    "inherited_definition_citation",
    "inherited_definition_text",
    "changed_term",
    "changed_qualifier",
    "changed_definition_path",
    "changed_definition_citation",
    "changed_definition_text",
    "usage_path",
    "usage_citation",
    "usage_text",
    "evidence",
    "lean_theorem",
)


def make_hazard_id(
    kind: str,
    source_series_id: str,
    scope: str,
    inherited_scope: str,
    inherited_key: str,
    changed_key: str,
) -> str:
    digest = hashlib.sha256(
        "|".join([kind, source_series_id, scope, inherited_scope, inherited_key, changed_key]).encode(
            "utf-8"
        )
    ).hexdigest()[:12]
    return f"auslaw-hazard-{digest}"


@dataclass(frozen=True, slots=True)
class HazardRecord:
    hazard_id: str
    snapshot_date: str
    kind: str
    context: str
    source_series_id: str
    source_compilation_id: str
    source_act_title: str
    register_url: str
    scope_path: str
    inherited_term: str
    inherited_scope_path: str
    inherited_definition_path: str
    inherited_definition_citation: str
    inherited_definition_text: str
    changed_term: str
    changed_qualifier: str
    changed_definition_path: str
    changed_definition_citation: str
    changed_definition_text: str
    usage_path: str
    usage_citation: str
    usage_text: str
    evidence: str
    lean_theorem: str

    def to_dict(self) -> dict[str, Any]:
        return {col: getattr(self, col) for col in HAZARD_COLUMNS}


def human_citation(act_title: str, canonical_path: str) -> str:
    if canonical_path == "/" or not canonical_path:
        return f"{act_title} (Cth)"
    segs = parse_path(canonical_path)
    parts: list[str] = []
    idx = 0
    while idx < len(segs):
        seg = segs[idx]
        if seg.kind == SegmentKind.SCHEDULE:
            parts.append(f"sch {seg.number}")
        elif seg.kind == SegmentKind.CHAPTER:
            parts.append(f"ch {seg.number}")
        elif seg.kind == SegmentKind.PART:
            parts.append(f"pt {seg.number}")
        elif seg.kind == SegmentKind.DIVISION:
            parts.append(f"div {seg.number}")
        elif seg.kind == SegmentKind.SUBDIVISION:
            parts.append(f"sdiv {seg.number}")
        elif seg.kind in (SegmentKind.SECTION, SegmentKind.CLAUSE, SegmentKind.ITEM):
            prefix = {"s": "s", "cl": "cl", "it": "item"}[seg.kind.value]
            chain = f"{prefix} {seg.number}"
            while idx + 1 < len(segs) and segs[idx + 1].kind in (
                SegmentKind.DEFINITION,
                SegmentKind.SUBSECTION,
                SegmentKind.SUBCLAUSE,
                SegmentKind.SUBITEM,
                SegmentKind.PARAGRAPH,
                SegmentKind.SUBPARAGRAPH,
                SegmentKind.SUBSUBPARAGRAPH,
                SegmentKind.SUBSUBSUBPARAGRAPH,
            ):
                idx += 1
                if segs[idx].kind == SegmentKind.DEFINITION:
                    chain += f" (def {segs[idx].number})"
                else:
                    chain += f"({segs[idx].number})"
            parts.append(chain)
        else:
            parts.append(f"{seg.kind.value} ({seg.number})")
        idx += 1
    joined = " ".join(parts)
    return f"{act_title} (Cth) {joined}".strip()
