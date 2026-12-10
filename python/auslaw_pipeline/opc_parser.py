#!/usr/bin/env python3
from concurrent.futures import ProcessPoolExecutor
from html.entities import name2codepoint
from html.parser import HTMLParser
import os
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zipfile

from auslaw_pipeline.models import (
    CompilationRecord,
    DefinitionEntry,
    EndnoteFinding,
    ParsedAct,
    ProvisionNode,
    ProvisionStatus,
    Segment,
    SegmentKind,
    TermUsage,
    format_path,
)

ORDINAL_SCHEDULE_WORDS: dict[str, str] = {
    "first": "1",
    "second": "2",
    "third": "3",
    "fourth": "4",
    "fifth": "5",
    "sixth": "6",
    "seventh": "7",
    "eighth": "8",
    "ninth": "9",
    "tenth": "10",
    "eleventh": "11",
    "twelfth": "12",
}

RE_ENTITY = re.compile(r"&([A-Za-z][A-Za-z0-9]+);")
RE_SCHEDULE = re.compile(
    r"^(?:Schedule\s+([0-9]+[A-Za-z0-9.\-]*)\b|The\s+Schedule\b|Schedule\s*[—–\-]|"
    r"(First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Tenth|Eleventh|Twelfth)\s+Schedule\b)",
    re.IGNORECASE,
)
RE_CHAPTER = re.compile(r"^Chapter\s+([0-9IVXLCDM]+[A-Za-z0-9.\-]*)\b", re.IGNORECASE)
RE_PART = re.compile(r"^Part\s+([0-9IVXLCDM]+[A-Za-z0-9.\-]*)\b", re.IGNORECASE)
RE_DIVISION = re.compile(r"^Division\s+([0-9IVXLCDM]+[A-Za-z0-9.\-]*)\b", re.IGNORECASE)
RE_SUBDIVISION = re.compile(r"^Subdivision\s+([A-Za-z0-9.\-]+)\b", re.IGNORECASE)
RE_CLAUSE_HEAD = re.compile(r"^Clause\s+([0-9]+[A-Za-z0-9.\-]*)\b", re.IGNORECASE)
RE_ITEM_HEAD = re.compile(r"^(?:Item\s+)?([0-9]+[A-Za-z0-9.\-]*)\b", re.IGNORECASE)
RE_LEADING_NUM = re.compile(r"^([0-9]+[A-Za-z0-9.\-]*)(?:\s+|$)")
RE_VALID_SECT_NUM = re.compile(r"^[0-9]+[A-Za-z0-9.\-]*$")
RE_DECIMAL_SUBCLAUSE = re.compile(
    r"^([0-9]+\.[0-9]+(?:\.[0-9]+)?)\s+(?!(?:MHz|GHz|kHz|Hz|km|kg|mg|mm|cm|mL|MW|kW|dB|dBm|ha|m|g|L|V|%)\b)",
)
RE_NUMERIC_PAREN = re.compile(r"^\(([0-9]+[A-Za-z]*)\)\s+\S")
RE_LOWER_LETTER_DESIG = re.compile(r"^[a-z]+$")
RE_REGULATION_STYLE = re.compile(r"\b(?:subregulations?|these\s+regulations)\b", re.IGNORECASE)
RE_RATE_CALC_POINT = re.compile(r"^([0-9]+[A-Za-z]*-[A-Z][0-9]+[A-Za-z]*)\s+")
RE_MODULE_HEAD = re.compile(r"^Module\s+([A-Z][A-Za-z0-9\-]*)\b", re.IGNORECASE)
RE_EMBEDDED_SUBST_INTRO = re.compile(
    r"(?:had\s+been\s+substituted|were\s+substituted|substitute\s+the\s+following|"
    r"insert\s+the\s+following|following\s+(?:section|subsection|paragraph|clause|item)s?\s+(?:is|are|had\s+been)\s+(?:inserted|substituted))[^.]{0,80}:\s*$",
    re.IGNORECASE,
)
RE_PAREN_DESIGNATOR = re.compile(r"^\(([0-9A-Za-z.\-]+)\)(?:\s+|$)")
RE_DEF_FALLBACK = re.compile(
    r'^(?:["\u201c]([^"\u201d]{1,90})["\u201d]|([A-Za-z0-9][A-Za-z0-9 \-/()\']{0,70}?))'
    r"(?:,\s+in\s+relation\s+to[^:;]{1,120})?"
    r"(?:\s*:\s*see\b|\s+means\b|\s+includes\b|\s+has\s+the\s+(?:same\s+)?meaning\b)",
    re.IGNORECASE,
)
RE_EN4_SECTION = re.compile(
    r"^(?:s|sec|section)\.?\s*([0-9]+[A-Za-z0-9.\-]*)(?:\(([0-9A-Za-z]+)\))?$",
    re.IGNORECASE,
)
RE_EN4_PART = re.compile(r"^(?:pt|part)\.?\s*([0-9IVXLCDM]+[A-Za-z0-9.\-]*)$", re.IGNORECASE)
RE_EN4_DIV = re.compile(
    r"^(?:div|division)\.?\s*([0-9IVXLCDM]+[A-Za-z0-9.\-]*)\s+of\s+(?:pt|part)\.?\s*([0-9IVXLCDM]+[A-Za-z0-9.\-]*)$",
    re.IGNORECASE,
)
RE_EN4_SCH = re.compile(r"^(?:sch|schedule)\.?\s*([0-9]+[A-Za-z0-9.\-]*)$", re.IGNORECASE)
RE_EN4_SCH_CHILD = re.compile(
    r"^(?:sch|schedule)\.?\s*([0-9]+[A-Za-z0-9.\-]*),\s*(s|cl|item)\.?\s*([0-9]+[A-Za-z0-9.\-]*)$",
    re.IGNORECASE,
)
RE_EN4_REPEALED = re.compile(r"^(?:rep|exp|disallowed)\b", re.IGNORECASE)
RE_MD_UNINCORP = re.compile(r"\(md\s+not\s+incorp\)", re.IGNORECASE)
RE_MD_INCORP = re.compile(r"\(md\)", re.IGNORECASE)


def _clean_text(raw: str) -> str:
    txt = raw.replace("\xa0", " ").replace("\u2011", "-").replace("\u200b", "")
    return re.sub(r"\s+", " ", txt).strip()


def _normalize_term(term: str) -> str:
    cleaned = _clean_text(term).strip("*\"'\u201c\u201d.,:; ")
    return cleaned.lower()


def _replace_html_entities(xml_text: str) -> str:
    def _sub(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in ("lt", "gt", "amp", "quot", "apos"):
            return match.group(0)
        cp = name2codepoint.get(name)
        return chr(cp) if cp is not None else match.group(0)

    return RE_ENTITY.sub(_sub, xml_text)


class _FallbackTreeBuilder(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = ET.Element("html")
        self.stack: list[ET.Element] = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrib = {k: (v or "") for k, v in attrs}
        el = ET.SubElement(self.stack[-1], tag, attrib)
        if tag.lower() not in ("br", "img", "hr", "meta", "link", "col"):
            self.stack.append(el)

    def handle_endtag(self, tag: str) -> None:
        for idx in range(len(self.stack) - 1, 0, -1):
            if self.stack[idx].tag.lower() == tag.lower():
                del self.stack[idx:]
                break

    def handle_data(self, data: str) -> None:
        cur = self.stack[-1]
        if len(cur) == 0:
            cur.text = (cur.text or "") + data
        else:
            cur[-1].tail = (cur[-1].tail or "") + data


def _parse_xhtml_bytes(raw: bytes) -> ET.Element:
    text = raw.decode("utf-8", errors="replace")
    cleaned = _replace_html_entities(text)
    try:
        return ET.fromstring(cleaned)
    except ET.ParseError:
        builder = _FallbackTreeBuilder()
        builder.feed(cleaned)
        return builder.root


def _local_tag(el: ET.Element) -> str:
    return el.tag.split("}")[-1].lower()


class _Block:
    __slots__ = ("style", "text", "sect_no", "leading_term", "asterisk_terms", "table_rows", "in_table")

    def __init__(
        self,
        style: str,
        text: str,
        sect_no: str = "",
        leading_term: str = "",
        asterisk_terms: list[str] | None = None,
        table_rows: list[list[list[str]]] | None = None,
        in_table: bool = False,
    ) -> None:
        self.style = style
        self.text = text
        self.sect_no = sect_no
        self.leading_term = leading_term
        self.asterisk_terms = asterisk_terms or []
        self.table_rows = table_rows
        self.in_table = in_table


def _is_italic_span(el: ET.Element) -> bool:
    tag = _local_tag(el)
    if tag in ("i", "em"):
        return True
    cls = el.attrib.get("class", "")
    style = el.attrib.get("style", "").lower()
    if "CharItalic" in cls or "CharBoldItalic" in cls or "Emphasis" in cls:
        return True
    return "font-style:italic" in style.replace(" ", "")


def _is_bold_italic_span(el: ET.Element) -> bool:
    cls = el.attrib.get("class", "")
    style = el.attrib.get("style", "").lower().replace(" ", "")
    if "CharBoldItalic" in cls or "HTMLDefinition" in cls:
        return True
    if "font-weight:bold" in style and "font-style:italic" in style:
        return True
    tag = _local_tag(el)
    if tag in ("b", "strong"):
        return any(_local_tag(c) in ("i", "em") for c in el)
    if tag in ("i", "em"):
        return any(_local_tag(c) in ("b", "strong") for c in el)
    return False


def _extract_p_block(p_el: ET.Element) -> _Block:
    style = (p_el.attrib.get("class") or "").strip()
    full_text = _clean_text("".join(p_el.itertext()))
    sect_no_parts: list[str] = []
    taking_sect = False
    leading_term_parts: list[str] = []
    taking_leading = True
    asterisk_terms: list[str] = []

    prev_ended_star = bool(p_el.text and p_el.text.rstrip(" ").endswith("*"))
    if p_el.text and p_el.text.strip():
        taking_leading = False

    for child in p_el:
        c_cls = child.attrib.get("class", "")
        raw_c = "".join(child.itertext())
        c_txt = _clean_text(raw_c)
        if "CharSectno" in c_cls and c_txt:
            if not sect_no_parts or taking_sect:
                sect_no_parts.append(c_txt)
                taking_sect = True
        elif taking_sect and c_txt in ("-", "\u2011", "."):
            sect_no_parts.append("-")
        elif taking_sect and c_txt:
            taking_sect = False
        if taking_leading:
            if c_txt:
                if _is_bold_italic_span(child):
                    leading_term_parts.append(raw_c)
                else:
                    taking_leading = False
            elif raw_c and leading_term_parts:
                leading_term_parts.append(" ")
        if _is_italic_span(child) and c_txt:
            if prev_ended_star or c_txt.startswith("*"):
                term_clean = c_txt.lstrip("*").strip()
                if 1 < len(term_clean) <= 80 and any(ch.isalpha() for ch in term_clean):
                    asterisk_terms.append(term_clean)
        tail = child.tail or ""
        if taking_leading:
            if tail.strip():
                taking_leading = False
            elif tail and leading_term_parts:
                leading_term_parts.append(" ")
        if taking_sect and tail.strip():
            if tail.strip() in ("-", "\u2011"):
                sect_no_parts.append("-")
            else:
                taking_sect = False
        combined_end = raw_c + tail
        prev_ended_star = combined_end.endswith("*")

    sect_no = "".join(sect_no_parts).replace("\u2011", "-").strip().rstrip(".")
    leading_term = _clean_text("".join(leading_term_parts))
    return _Block(
        style=style,
        text=full_text,
        sect_no=sect_no,
        leading_term=leading_term,
        asterisk_terms=asterisk_terms,
    )


def _iter_xhtml_blocks(root: ET.Element) -> list[_Block]:
    blocks: list[_Block] = []

    def _walk(node: ET.Element) -> None:
        tag = _local_tag(node)
        if tag == "table":
            rows: list[list[list[str]]] = []
            cell_p_blocks: list[_Block] = []
            for tr in node.iter():
                if _local_tag(tr) != "tr":
                    continue
                row_cells: list[list[str]] = []
                for cell in tr:
                    if _local_tag(cell) not in ("td", "th"):
                        continue
                    lines: list[str] = []
                    for sub in cell.iter():
                        if _local_tag(sub) == "p":
                            pb = _extract_p_block(sub)
                            if pb.text:
                                pb.in_table = True
                                lines.append(pb.text)
                                cell_p_blocks.append(pb)
                    if not lines:
                        ct = _clean_text("".join(cell.itertext()))
                        if ct:
                            lines.append(ct)
                    row_cells.append(lines)
                if row_cells:
                    rows.append(row_cells)
            blocks.append(_Block(style="__TABLE__", text="", table_rows=rows))
            blocks.extend(cell_p_blocks)
            return
        if tag in ("p", "h1", "h2", "h3", "h4", "h5", "h6"):
            pb = _extract_p_block(node)
            if not pb.style and tag.startswith("h"):
                pb.style = f"Heading{tag[1:]}"
            blocks.append(pb)
            return
        for child in node:
            _walk(child)

    _walk(root)
    return blocks


def _iter_docx_blocks(raw_xml: bytes) -> list[_Block]:
    ns_w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    root = ET.fromstring(raw_xml)
    blocks: list[_Block] = []

    def _extract_w_p(p_el: ET.Element) -> _Block:
        style = ""
        ppr = p_el.find(f"{ns_w}pPr")
        if ppr is not None:
            pstyle = ppr.find(f"{ns_w}pStyle")
            if pstyle is not None:
                style = pstyle.attrib.get(f"{ns_w}val", "")
        texts: list[str] = []
        sect_no_parts: list[str] = []
        taking_sect = False
        leading_parts: list[str] = []
        taking_leading = True
        asterisk_terms: list[str] = []
        prev_star = False
        for run in p_el.findall(f"{ns_w}r"):
            rpr = run.find(f"{ns_w}rPr")
            rstyle = ""
            is_b = False
            is_i = False
            if rpr is not None:
                rs = rpr.find(f"{ns_w}rStyle")
                if rs is not None:
                    rstyle = rs.attrib.get(f"{ns_w}val", "")
                is_b = rpr.find(f"{ns_w}b") is not None or "Bold" in rstyle
                is_i = rpr.find(f"{ns_w}i") is not None or "Italic" in rstyle
            run_pieces: list[str] = []
            for rchild in run:
                rtag = _local_tag(rchild)
                if rtag == "t":
                    run_pieces.append(rchild.text or "")
                elif rtag == "nobreakhyphen":
                    run_pieces.append("-")
                elif rtag in ("tab", "br"):
                    run_pieces.append(" ")
            rtxt = "".join(run_pieces)
            texts.append(rtxt)
            clean_r = _clean_text(rtxt)
            if rstyle == "CharSectno" and clean_r:
                if not sect_no_parts or taking_sect:
                    sect_no_parts.append(clean_r)
                    taking_sect = True
            elif taking_sect and clean_r in ("-", "\u2011"):
                sect_no_parts.append("-")
            elif taking_sect and clean_r:
                taking_sect = False
            if taking_leading:
                if clean_r:
                    if is_b and is_i:
                        leading_parts.append(rtxt)
                    else:
                        taking_leading = False
                elif rtxt and leading_parts:
                    leading_parts.append(" ")
            if is_i and clean_r and (prev_star or clean_r.startswith("*")):
                tc = clean_r.lstrip("*").strip()
                if 1 < len(tc) <= 80 and any(ch.isalpha() for ch in tc):
                    asterisk_terms.append(tc)
            prev_star = rtxt.endswith("*")
        sect_no = "".join(sect_no_parts).replace("\u2011", "-").strip().rstrip(".")
        return _Block(
            style=style,
            text=_clean_text("".join(texts)),
            sect_no=sect_no,
            leading_term=_clean_text("".join(leading_parts)),
            asterisk_terms=asterisk_terms,
        )

    body = root.find(f"{ns_w}body")
    if body is None:
        return blocks
    for child in body:
        tag = _local_tag(child)
        if tag == "p":
            blocks.append(_extract_w_p(child))
        elif tag == "tbl":
            rows: list[list[list[str]]] = []
            cell_pbs: list[_Block] = []
            for tr in child.findall(f"{ns_w}tr"):
                rcells: list[list[str]] = []
                for tc in tr.findall(f"{ns_w}tc"):
                    lines: list[str] = []
                    for p in tc.findall(f"{ns_w}p"):
                        pb = _extract_w_p(p)
                        if pb.text:
                            pb.in_table = True
                            lines.append(pb.text)
                            cell_pbs.append(pb)
                    rcells.append(lines)
                if rcells:
                    rows.append(rcells)
            blocks.append(_Block(style="__TABLE__", text="", table_rows=rows))
            blocks.extend(cell_pbs)
    return blocks


def _natural_sort_key(name: str) -> list[int | str]:
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"([0-9]+)", name)]


def extract_block_streams_from_archive(archive_path: Path) -> list[list[_Block]]:
    suffix = archive_path.suffix.lower()
    with zipfile.ZipFile(archive_path) as zf:
        names = zf.namelist()
        if suffix == ".docx" or "word/document.xml" in names:
            return [_iter_docx_blocks(zf.read("word/document.xml"))]
        html_entries = sorted(
            (
                n
                for n in names
                if n.lower().endswith((".xhtml", ".html", ".htm"))
                and "toc" not in Path(n).name.lower()
                and "nav" not in Path(n).name.lower()
            ),
            key=_natural_sort_key,
        )
        streams: list[list[_Block]] = []
        for entry in html_entries:
            root = _parse_xhtml_bytes(zf.read(entry))
            streams.append(_iter_xhtml_blocks(root))
        return streams


def extract_blocks_from_archive(archive_path: Path) -> list[_Block]:
    out: list[_Block] = []
    for stream in extract_block_streams_from_archive(archive_path):
        out.extend(stream)
    return out


def _map_en4_label_to_path(label: str) -> str | None:
    cleaned = re.sub(r"\.{2,}.*$", "", label).strip().rstrip(".").strip()
    low = cleaned.lower()
    if any(
        skip in low
        for skip in ("heading", "def ", "def.", "defs ", "note", "table", "title", "preamble")
    ):
        return None
    m_sec = RE_EN4_SECTION.match(cleaned)
    if m_sec:
        sec_no, sub_no = m_sec.group(1), m_sec.group(2)
        if sub_no:
            return f"/s/{sec_no}/ss/{sub_no}"
        return f"/s/{sec_no}"
    m_pt = RE_EN4_PART.match(cleaned)
    if m_pt:
        return f"/pt/{m_pt.group(1)}"
    m_div = RE_EN4_DIV.match(cleaned)
    if m_div:
        return f"/pt/{m_div.group(2)}/div/{m_div.group(1)}"
    m_sch = RE_EN4_SCH.match(cleaned)
    if m_sch:
        return f"/sch/{m_sch.group(1)}"
    m_sc = RE_EN4_SCH_CHILD.match(cleaned)
    if m_sc:
        sch_no, kind_raw, num = m_sc.group(1), m_sc.group(2).lower(), m_sc.group(3)
        kind_code = {"s": "s", "cl": "cl", "item": "it"}[kind_raw]
        return f"/sch/{sch_no}/{kind_code}/{num}"
    return None


class _ActBuilder:
    def __init__(self, series_id: str, compilation_id: str, act_title: str) -> None:
        self.parsed = ParsedAct(
            series_id=series_id,
            compilation_id=compilation_id,
            act_title=act_title,
        )
        self.container_stack: list[Segment] = []
        self.unit_base: tuple[Segment, ...] | None = None
        self.sub_stack: list[Segment] = []
        self.current_path: str = "/"
        self.is_constitution = series_id == "C2004Q00685" or (
            act_title == "Commonwealth of Australia Constitution Act"
        )
        self.in_constitution_proper = False
        self.seen_en4_rows: set[tuple[str, str]] = set()
        self.en4_repealed_candidates: dict[str, str] = {}

    def _schedule_root(self) -> tuple[Segment, ...]:
        if self.container_stack and self.container_stack[0].kind == SegmentKind.SCHEDULE:
            return (self.container_stack[0],)
        return ()

    def _pop_containers_to(self, keep_kinds: set[SegmentKind]) -> None:
        while self.container_stack and self.container_stack[-1].kind not in keep_kinds:
            self.container_stack.pop()

    def _register_node(
        self,
        path: str,
        heading: str = "",
        text: str = "",
        count_duplicate: bool = True,
    ) -> ProvisionNode:
        cpath = format_path(tuple(self.container_stack))
        existing = self.parsed.provisions.get(path)
        if existing is not None:
            if count_duplicate and existing.status == ProvisionStatus.ACTIVE:
                existing.sibling_count += 1
            if heading and not existing.heading:
                existing.heading = heading
            if text:
                existing.text = f"{existing.text} {text}".strip() if existing.text else text
            return existing
        node = ProvisionNode(
            path=path,
            container_path=cpath,
            status=ProvisionStatus.ACTIVE,
            sibling_count=1,
            heading=heading,
            text=text,
        )
        self.parsed.provisions[path] = node
        return node

    def _append_text_to_current(self, text: str, asterisk_terms: list[str]) -> None:
        if not text:
            return
        target = self.parsed.provisions.get(self.current_path)
        if target is not None:
            target.text = f"{target.text} {text}".strip() if target.text else text
        for term in asterisk_terms:
            self.parsed.asterisked_usages.append(
                TermUsage(
                    term=term,
                    normalized_term=_normalize_term(term),
                    source_path=self.current_path,
                    snippet=text[:240],
                )
            )

    def _handle_definition(self, block: _Block) -> None:
        term = block.leading_term
        if not term:
            m = RE_DEF_FALLBACK.match(block.text)
            if m:
                term = (m.group(1) or m.group(2) or "").strip()
        if not term:
            return
        norm = _normalize_term(term)
        if not norm or len(norm) > 80:
            return
        is_signpost = bool(re.search(r":\s*see\b", block.text, re.IGNORECASE))
        scope = format_path(self._schedule_root())
        base_path = format_path(self.unit_base) if self.unit_base else self.current_path
        if "dictionary" in (
            self.parsed.provisions.get(
                base_path, ProvisionNode("/", "/", ProvisionStatus.ACTIVE)
            ).heading.lower()
        ):
            self.parsed.has_dictionary = True
        def_slug = re.sub(r"[^a-z0-9]+", "_", norm).strip("_")[:48] or "term"
        if self.unit_base is not None:
            keep_sub = [
                s
                for s in self.sub_stack
                if s.kind in (SegmentKind.SUBSECTION, SegmentKind.SUBCLAUSE, SegmentKind.SUBITEM)
            ]
            self.sub_stack = keep_sub + [Segment(SegmentKind.DEFINITION, def_slug)]
            def_path = format_path(self.unit_base + tuple(self.sub_stack))
            self._register_node(def_path, text=block.text, count_duplicate=False)
            self.current_path = def_path
            for term_u in block.asterisk_terms:
                self.parsed.asterisked_usages.append(
                    TermUsage(
                        term=term_u,
                        normalized_term=_normalize_term(term_u),
                        source_path=self.current_path,
                        snippet=block.text[:240],
                    )
                )
        else:
            def_path = self.current_path
            self._append_text_to_current(block.text, block.asterisk_terms)
        self.parsed.definitions.append(
            DefinitionEntry(
                term=term,
                normalized_term=norm,
                source_path=def_path,
                scope_path=scope,
                text=block.text,
                is_signpost=is_signpost,
            )
        )

    def _is_valid_sect_num(self, raw: str) -> bool:
        cleaned = raw.strip().rstrip(".")
        return bool(cleaned and len(cleaned) <= 24 and RE_VALID_SECT_NUM.match(cleaned))

    def _in_definition_context(self) -> bool:
        if any(s.kind == SegmentKind.DEFINITION for s in self.sub_stack):
            return True
        if self.unit_base is not None:
            upath = format_path(self.unit_base)
            unode = self.parsed.provisions.get(upath)
            if unode is not None and unode.heading:
                hlow = unode.heading.lower()
                if any(w in hlow for w in ("definition", "dictionary", "interpretation")):
                    return True
        return False

    def _is_heading_style(self, style_low: str) -> bool:
        if not style_low:
            return False
        if style_low in ("subsectionhead", "tableheading", "enotetableheading"):
            return False
        if style_low.startswith(
            (
                "acthead",
                "heading",
                "sectionhead",
                "secthead",
                "parthead",
                "divhead",
                "chapterhead",
                "schedulehead",
                "clausehead",
                "reghead",
                "rulehead",
                "itemhead",
                "subpart",
            )
        ):
            return True
        return style_low in ("section", "divisionmigration", "subdivisionmigration")

    def _handle_heading(self, block: _Block) -> bool:
        txt = block.text
        style = block.style
        style_low = style.lower()
        if not txt:
            return False

        if self.is_constitution and "the constitution" in txt.lower() and (
            txt.lower().startswith("9 ") or txt.lower() == "the constitution"
        ):
            self.in_constitution_proper = True

        m_sch = RE_SCHEDULE.match(txt)
        if m_sch:
            num = m_sch.group(1)
            if not num:
                word = (m_sch.group(2) or "").lower()
                num = ORDINAL_SCHEDULE_WORDS.get(word, "1")
            self.container_stack = [Segment(SegmentKind.SCHEDULE, num)]
            self.unit_base = None
            self.sub_stack = []
            cpath = format_path(tuple(self.container_stack))
            self._register_node(cpath, heading=txt, count_duplicate=False)
            self.current_path = cpath
            return True

        m_ch = RE_CHAPTER.match(txt)
        if m_ch:
            if self.is_constitution:
                self.in_constitution_proper = True
            self._pop_containers_to({SegmentKind.SCHEDULE})
            self.container_stack.append(Segment(SegmentKind.CHAPTER, m_ch.group(1)))
            self.unit_base = None
            self.sub_stack = []
            cpath = format_path(tuple(self.container_stack))
            self._register_node(cpath, heading=txt, count_duplicate=False)
            self.current_path = cpath
            return True

        m_pt = RE_PART.match(txt)
        if m_pt:
            self._pop_containers_to({SegmentKind.SCHEDULE, SegmentKind.CHAPTER})
            self.container_stack.append(Segment(SegmentKind.PART, m_pt.group(1)))
            self.unit_base = None
            self.sub_stack = []
            cpath = format_path(tuple(self.container_stack))
            self._register_node(cpath, heading=txt, count_duplicate=False)
            self.current_path = cpath
            return True

        m_div = RE_DIVISION.match(txt)
        if m_div or style == "DivisionMigration":
            num = m_div.group(1) if m_div else (block.sect_no or txt.split()[0])
            self._pop_containers_to(
                {SegmentKind.SCHEDULE, SegmentKind.CHAPTER, SegmentKind.PART}
            )
            self.container_stack.append(Segment(SegmentKind.DIVISION, num))
            self.unit_base = None
            self.sub_stack = []
            cpath = format_path(tuple(self.container_stack))
            self._register_node(cpath, heading=txt, count_duplicate=False)
            self.current_path = cpath
            return True

        m_sdiv = RE_SUBDIVISION.match(txt)
        if m_sdiv or style == "SubDivisionMigration":
            num = m_sdiv.group(1) if m_sdiv else (block.sect_no or txt.split()[0])
            self._pop_containers_to(
                {
                    SegmentKind.SCHEDULE,
                    SegmentKind.CHAPTER,
                    SegmentKind.PART,
                    SegmentKind.DIVISION,
                }
            )
            self.container_stack.append(Segment(SegmentKind.SUBDIVISION, num))
            self.unit_base = None
            self.sub_stack = []
            cpath = format_path(tuple(self.container_stack))
            self._register_node(cpath, heading=txt, count_duplicate=False)
            self.current_path = cpath
            return True

        sch_root = self._schedule_root()
        if style in ("ItemHead", "Item"):
            m_it = RE_ITEM_HEAD.match(txt)
            num = block.sect_no or (m_it.group(1) if m_it else "")
            if num:
                base_prefix = tuple(self.container_stack) if sch_root else ()
                self.unit_base = base_prefix + (Segment(SegmentKind.ITEM, num),)
                self.sub_stack = []
                upath = format_path(self.unit_base)
                self._register_node(upath, heading=txt, count_duplicate=True)
                self.current_path = upath
                return True

        m_cl = RE_CLAUSE_HEAD.match(txt)
        if m_cl or (style == "ActHead9" and (block.sect_no or RE_LEADING_NUM.match(txt))):
            num = m_cl.group(1) if m_cl else (block.sect_no or RE_LEADING_NUM.match(txt).group(1))
            base_prefix = tuple(self.container_stack) if len(self.container_stack) > 1 and sch_root else sch_root
            self.unit_base = base_prefix + (Segment(SegmentKind.CLAUSE, num),)
            self.sub_stack = []
            upath = format_path(self.unit_base)
            self._register_node(upath, heading=txt, count_duplicate=True)
            self.current_path = upath
            return True

        m_mod = RE_MODULE_HEAD.match(txt)
        if m_mod:
            self._pop_containers_to({SegmentKind.SCHEDULE, SegmentKind.CHAPTER, SegmentKind.PART, SegmentKind.DIVISION})
            self.container_stack.append(Segment(SegmentKind.SUBDIVISION, f"Mod{m_mod.group(1)}"))
            self.unit_base = None
            self.sub_stack = []
            cpath = format_path(tuple(self.container_stack))
            self._register_node(cpath, heading=txt, count_duplicate=False)
            self.current_path = cpath
            return True

        m_rc = RE_RATE_CALC_POINT.match(txt)
        if m_rc:
            pt_id = m_rc.group(1)
            self.parsed.raw_heading_tokens.add(pt_id.lower())
            self.unit_base = sch_root + (Segment(SegmentKind.SECTION, pt_id),)
            self.sub_stack = []
            upath = format_path(self.unit_base)
            self._register_node(upath, heading=txt, count_duplicate=True)
            self.current_path = upath
            return True

        sec_num = block.sect_no.strip().rstrip(".") if self._is_valid_sect_num(block.sect_no) else ""
        m_lead = RE_LEADING_NUM.match(txt)
        if m_lead:
            lead_num = m_lead.group(1).rstrip(".")
            if self._is_valid_sect_num(lead_num):
                self.parsed.raw_heading_tokens.add(lead_num.lower())
                if not sec_num and (
                    style_low
                    in (
                        "acthead5",
                        "acthead50",
                        "secthead",
                        "section",
                        "sectionheading",
                        "heading2",
                        "heading3",
                        "heading4",
                        "heading5",
                        "clausehead",
                        "reghead",
                        "rulehead",
                    )
                    or style_low.startswith("acthead5")
                ):
                    sec_num = lead_num
                elif sec_num and lead_num.startswith(sec_num + "-"):
                    sec_num = lead_num
        if sec_num and self._is_valid_sect_num(sec_num):
            sec_num = sec_num.rstrip(".")
            self.parsed.raw_heading_tokens.add(sec_num.lower())
            if self.is_constitution and not self.in_constitution_proper and not sch_root:
                self.unit_base = (Segment(SegmentKind.CLAUSE, sec_num),)
            else:
                cand_base = sch_root + (Segment(SegmentKind.SECTION, sec_num),)
                cand_path = format_path(cand_base)
                if (
                    sch_root
                    and len(self.container_stack) > 1
                    and cand_path in self.parsed.provisions
                    and self.parsed.provisions[cand_path].container_path != format_path(tuple(self.container_stack))
                ):
                    self.unit_base = tuple(self.container_stack) + (Segment(SegmentKind.CLAUSE, sec_num),)
                else:
                    self.unit_base = cand_base
                if sch_root:
                    self.parsed.schedule_uses_sections.add(sch_root[0].number)
            self.sub_stack = []
            upath = format_path(self.unit_base)
            if "dictionary" in txt.lower():
                self.parsed.has_dictionary = True
            self._register_node(upath, heading=txt, count_duplicate=True)
            self.current_path = upath
            return True

        return False

    def _set_sub_level(self, kind: SegmentKind, designator: str, text: str, stars: list[str]) -> None:
        if self.unit_base is None:
            self._append_text_to_current(text, stars)
            return
        order = {
            SegmentKind.SUBSECTION: 1,
            SegmentKind.SUBCLAUSE: 1,
            SegmentKind.SUBITEM: 1,
            SegmentKind.DEFINITION: 2,
            SegmentKind.PARAGRAPH: 3,
            SegmentKind.SUBPARAGRAPH: 4,
            SegmentKind.SUBSUBPARAGRAPH: 5,
            SegmentKind.SUBSUBSUBPARAGRAPH: 6,
        }
        target_rank = order[kind]
        while self.sub_stack and order.get(self.sub_stack[-1].kind, 99) >= target_rank:
            self.sub_stack.pop()
        self.sub_stack.append(Segment(kind, designator))
        full_path = format_path(self.unit_base + tuple(self.sub_stack))
        allow_dup = True
        if kind in (
            SegmentKind.PARAGRAPH,
            SegmentKind.SUBPARAGRAPH,
            SegmentKind.SUBSUBPARAGRAPH,
            SegmentKind.SUBSUBSUBPARAGRAPH,
        ) and self._in_definition_context():
            allow_dup = False
        self._register_node(full_path, text=text, count_duplicate=allow_dup)
        self.current_path = full_path
        for term in stars:
            self.parsed.asterisked_usages.append(
                TermUsage(
                    term=term,
                    normalized_term=_normalize_term(term),
                    source_path=self.current_path,
                    snippet=text[:240],
                )
            )

    def _process_endnote4_table(self, rows: list[list[list[str]]]) -> None:
        grouped: list[tuple[str, list[str]]] = []
        for row in rows:
            if len(row) < 2:
                continue
            left_txt = " ".join(row[0]).strip()
            right_lines = [ln.strip() for ln in row[1] if ln.strip()]
            if not left_txt and not right_lines:
                continue
            if left_txt.lower() == "provision affected":
                continue
            if left_txt:
                grouped.append((left_txt, list(right_lines)))
            elif grouped and right_lines:
                grouped[-1][1].extend(right_lines)

        for left_txt, right_lines in grouped:
            if not right_lines:
                continue
            joined_right = " | ".join(right_lines)
            dedup_key = (left_txt, joined_right)
            if dedup_key in self.seen_en4_rows:
                continue
            self.seen_en4_rows.add(dedup_key)

            cpath = _map_en4_label_to_path(left_txt)
            clean_label = re.sub(r"\.{2,}.*$", "", left_txt).strip()
            for rline in right_lines:
                if RE_MD_UNINCORP.search(rline):
                    self.parsed.endnote_findings.append(
                        EndnoteFinding(
                            kind="opc_misdescribed_amendment_unincorporated",
                            provision_label=clean_label,
                            canonical_path=cpath,
                            raw_text=f"{clean_label}: {rline}",
                            evidence=f"OPC Endnote 4 records unincorporable misdescribed amendment: {rline}",
                        )
                    )
                elif RE_MD_INCORP.search(rline):
                    self.parsed.endnote_findings.append(
                        EndnoteFinding(
                            kind="opc_misdescribed_amendment",
                            provision_label=clean_label,
                            canonical_path=cpath,
                            raw_text=f"{clean_label}: {rline}",
                            evidence=f"OPC Endnote 4 records misdescribed amendment given editorial effect: {rline}",
                        )
                    )

            last_line = right_lines[-1]
            if cpath and RE_EN4_REPEALED.match(last_line):
                self.en4_repealed_candidates[cpath] = f"{clean_label}: {last_line}"

    def consume_blocks(self, blocks: list[_Block]) -> None:
        in_body = False
        in_endnotes = False
        in_endnote_4 = False
        in_quoted_amendment = False
        in_penalty = False
        in_specials = False
        in_embedded_subst = False

        for block in blocks:
            style = block.style
            style_low = style.lower()
            txt = block.text

            if style == "__TABLE__":
                if in_endnote_4 and block.table_rows:
                    self._process_endnote4_table(block.table_rows)
                continue

            if style_low.startswith(("toc", "tofsects")) or style in (
                "Header",
                "Footer",
                "ShortT",
                "CompiledActNo",
                "Portfolio",
            ):
                continue

            if style.startswith("ENotesHeading") or style in ("NotesHeading1", "NotesHeading2"):
                in_endnotes = True
                in_penalty = False
                in_specials = False
                in_embedded_subst = False
                low_t = txt.lower()
                if "endnote 4" in low_t or "amendment history" in low_t or "table of amendments" in low_t:
                    in_endnote_4 = True
                elif low_t.startswith("endnote "):
                    in_endnote_4 = False
                continue

            if in_endnotes:
                continue

            if not in_body:
                if (
                    style in ("LongT", "Preamble", "ItemHead")
                    or self._is_heading_style(style_low)
                ):
                    in_body = True
                else:
                    continue

            if block.in_table:
                self._append_text_to_current(txt, block.asterisk_terms)
                continue

            if (
                not self.parsed.uses_regulation_style
                and self.parsed.series_id.startswith("F")
                and "act" not in re.findall(r"[a-z]+", self.parsed.act_title.lower())
                and txt
                and RE_REGULATION_STYLE.search(txt)
            ):
                self.parsed.uses_regulation_style = True

            if style in ("ParlAmend", "noteParlAmend", "Blocks", "Quote", "IntenseQuote"):
                in_quoted_amendment = True
                continue
            in_quoted_amendment = False

            if style == "Specials":
                in_specials = True
                self._append_text_to_current(txt, block.asterisk_terms)
                continue

            if style == "Penalty":
                in_penalty = True
                self._append_text_to_current(txt, block.asterisk_terms)
                continue

            if self._is_heading_style(style_low) or (
                self._is_valid_sect_num(block.sect_no)
                and not style_low.startswith(("note", "table", "enote"))
            ):
                in_penalty = False
                in_specials = False
                in_embedded_subst = False
                if self._handle_heading(block):
                    continue

            if txt:
                m_rc_inline = RE_RATE_CALC_POINT.match(txt)
                if m_rc_inline and style not in ("notetext", "noteToPara", "notepara"):
                    in_penalty = False
                    in_embedded_subst = False
                    pt_id = m_rc_inline.group(1)
                    self.parsed.raw_heading_tokens.add(pt_id.lower())
                    self.unit_base = self._schedule_root() + (Segment(SegmentKind.SECTION, pt_id),)
                    self.sub_stack = []
                    upath = format_path(self.unit_base)
                    self._register_node(upath, text=txt, count_duplicate=True)
                    self.current_path = upath
                    continue

                m_dec = RE_DECIMAL_SUBCLAUSE.match(txt)
                if m_dec and style_low in ("subsection", "subsect", "subsectiontext", "clause"):
                    in_penalty = False
                    in_embedded_subst = False
                    dec_id = m_dec.group(1)
                    self.parsed.raw_heading_tokens.add(dec_id.lower())
                    self._set_sub_level(SegmentKind.SUBSECTION, dec_id, txt, block.asterisk_terms)
                    continue

            if in_specials or in_embedded_subst:
                self._append_text_to_current(txt, block.asterisk_terms)
                continue

            if style_low in ("definition", "definitiontext"):
                in_penalty = False
                self._handle_definition(block)
                continue

            if (
                style_low in ("subsection", "subsect", "subsectiontext", "ss2a", "sshssh0", "r1", "zr1")
                and not in_quoted_amendment
            ):
                in_penalty = False
                m_des = RE_PAREN_DESIGNATOR.match(txt)
                if m_des:
                    des_val = m_des.group(1).rstrip(".")
                    if RE_LOWER_LETTER_DESIG.match(des_val):
                        self._set_sub_level(SegmentKind.PARAGRAPH, des_val, txt, block.asterisk_terms)
                    else:
                        sub_kind = (
                            SegmentKind.SUBCLAUSE
                            if self.unit_base and self.unit_base[-1].kind == SegmentKind.CLAUSE
                            else (
                                SegmentKind.SUBITEM
                                if self.unit_base and self.unit_base[-1].kind == SegmentKind.ITEM
                                else SegmentKind.SUBSECTION
                            )
                        )
                        self._set_sub_level(sub_kind, des_val, txt, block.asterisk_terms)
                else:
                    if self.unit_base is not None and not self.sub_stack:
                        self.current_path = format_path(self.unit_base)
                    self._append_text_to_current(txt, block.asterisk_terms)
                if RE_EMBEDDED_SUBST_INTRO.search(txt):
                    in_embedded_subst = True
                continue

            if style == "Subitem" and not in_quoted_amendment:
                in_penalty = False
                m_des = RE_PAREN_DESIGNATOR.match(txt)
                if m_des:
                    self._set_sub_level(SegmentKind.SUBITEM, m_des.group(1).rstrip("."), txt, block.asterisk_terms)
                else:
                    self._append_text_to_current(txt, block.asterisk_terms)
                continue

            if style_low == "subsection2":
                in_penalty = False
                if self.unit_base is not None:
                    keep = [
                        s
                        for s in self.sub_stack
                        if s.kind
                        in (
                            SegmentKind.SUBSECTION,
                            SegmentKind.SUBCLAUSE,
                            SegmentKind.SUBITEM,
                            SegmentKind.DEFINITION,
                        )
                    ]
                    self.sub_stack = keep
                    self.current_path = format_path(self.unit_base + tuple(self.sub_stack))
                self._append_text_to_current(txt, block.asterisk_terms)
                continue

            if in_penalty:
                self._append_text_to_current(txt, block.asterisk_terms)
                continue

            if style_low in ("paragraph", "para", "paragraphtext", "schedulepara", "p1", "r2", "zr2") and not in_quoted_amendment:
                m_des = RE_PAREN_DESIGNATOR.match(txt)
                if m_des:
                    self._set_sub_level(SegmentKind.PARAGRAPH, m_des.group(1).rstrip("."), txt, block.asterisk_terms)
                else:
                    self._append_text_to_current(txt, block.asterisk_terms)
                continue

            if style_low in ("paragraphsub", "subpara", "subparagraphtext") and not in_quoted_amendment:
                m_des = RE_PAREN_DESIGNATOR.match(txt)
                if m_des:
                    self._set_sub_level(
                        SegmentKind.SUBPARAGRAPH, m_des.group(1).rstrip("."), txt, block.asterisk_terms
                    )
                else:
                    self._append_text_to_current(txt, block.asterisk_terms)
                continue

            if style_low == "paragraphsub-sub" and not in_quoted_amendment:
                m_des = RE_PAREN_DESIGNATOR.match(txt)
                if m_des:
                    self._set_sub_level(
                        SegmentKind.SUBSUBPARAGRAPH, m_des.group(1).rstrip("."), txt, block.asterisk_terms
                    )
                else:
                    self._append_text_to_current(txt, block.asterisk_terms)
                continue

            if style_low == "paragraphsub-sub-sub" and not in_quoted_amendment:
                m_des = RE_PAREN_DESIGNATOR.match(txt)
                if m_des:
                    self._set_sub_level(
                        SegmentKind.SUBSUBSUBPARAGRAPH, m_des.group(1).rstrip("."), txt, block.asterisk_terms
                    )
                else:
                    self._append_text_to_current(txt, block.asterisk_terms)
                continue

            if (
                style_low in ("", "bodytext", "normal", "text", "sectiontext", "listparagraph")
                and not in_quoted_amendment
            ):
                m_num_p = RE_NUMERIC_PAREN.match(txt)
                if m_num_p:
                    sub_kind = (
                        SegmentKind.SUBCLAUSE
                        if self.unit_base and self.unit_base[-1].kind == SegmentKind.CLAUSE
                        else (
                            SegmentKind.SUBITEM
                            if self.unit_base and self.unit_base[-1].kind == SegmentKind.ITEM
                            else SegmentKind.SUBSECTION
                        )
                    )
                    self._set_sub_level(sub_kind, m_num_p.group(1).rstrip("."), txt, block.asterisk_terms)
                    continue

            self._append_text_to_current(txt, block.asterisk_terms)

    def finalize(self) -> ParsedAct:
        for cpath, note in sorted(self.en4_repealed_candidates.items()):
            if cpath not in self.parsed.provisions:
                self.parsed.provisions[cpath] = ProvisionNode(
                    path=cpath,
                    container_path="/",
                    status=ProvisionStatus.REPEALED,
                    sibling_count=1,
                    heading="",
                    text="",
                    repeal_note=note,
                )
        return self.parsed


def parse_compilation_archives(
    series_id: str,
    compilation_id: str,
    act_title: str,
    archive_paths: list[Path],
) -> ParsedAct:
    builder = _ActBuilder(
        series_id=series_id,
        compilation_id=compilation_id,
        act_title=act_title,
    )
    for archive_path in archive_paths:
        for stream in extract_block_streams_from_archive(archive_path):
            builder.consume_blocks(stream)
    return builder.finalize()


def _parse_worker(
    args: tuple[str, str, str, list[str]],
) -> tuple[str, ParsedAct]:
    sid, cid, title, raw_paths = args
    return sid, parse_compilation_archives(sid, cid, title, [Path(p) for p in raw_paths])


def parse_snapshot_compilations(
    root_dir: Path,
    as_of_date: str,
    compilations: list[CompilationRecord],
    workers: int | None = None,
) -> dict[str, ParsedAct]:
    docs_dir = root_dir / "data" / "snapshots" / as_of_date / "docs"
    jobs: list[tuple[str, str, str, list[str]]] = []
    for comp in compilations:
        ordered_docs = sorted(
            comp.documents,
            key=lambda d: (d.unique_type_number, d.volume_number),
        )
        paths = [
            str(docs_dir / d.local_relpath)
            for d in ordered_docs
            if (docs_dir / d.local_relpath).exists()
        ]
        if paths:
            jobs.append((comp.series_id, comp.compilation_id, comp.act_title, paths))

    parsed_by_id: dict[str, ParsedAct] = {}
    total = len(jobs)
    max_workers = workers if workers is not None else min(max(1, (os.cpu_count() or 2) - 1), 12)
    if max_workers <= 1 or total < 16:
        for idx, job in enumerate(jobs, start=1):
            sid, pa = _parse_worker(job)
            parsed_by_id[sid] = pa
            if idx % 100 == 0 or idx == total:
                print(f"[parse] {idx}/{total} compilations parsed", flush=True)
        return parsed_by_id

    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        for idx, (sid, pa) in enumerate(pool.map(_parse_worker, jobs, chunksize=8), start=1):
            parsed_by_id[sid] = pa
            if idx % 200 == 0 or idx == total:
                print(f"[parse] {idx}/{total} compilations parsed", flush=True)
    return parsed_by_id
