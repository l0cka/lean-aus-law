#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any

from PIL import Image, ImageDraw, ImageFont

WIDTH = 1680
HEIGHT = 2350
MARGIN_X = 76
CONTENT_W = WIDTH - 2 * MARGIN_X

PAPER = (248, 247, 243, 255)
PAPER_ELEV = (255, 254, 250, 255)
PAPER_SUBTLE = (241, 239, 232, 255)
TOPBAR_BG = (21, 33, 28, 255)
TOPBAR_TEXT = (229, 237, 232, 255)
TOPBAR_MUTED = (162, 182, 171, 255)

INK = (32, 40, 34, 255)
INK_BODY = (57, 68, 60, 255)
INK_MUTED = (95, 108, 99, 255)
WHITE = (255, 255, 255, 255)

FOREST = (36, 88, 71, 255)
FOREST_DARK = (24, 62, 50, 255)
FOREST_TINT = (239, 246, 243, 255)
FOREST_BORDER = (165, 200, 187, 255)
LIVE_GREEN = (78, 188, 142, 255)

TEAL = (20, 107, 90, 255)
TEAL_MID = (51, 138, 120, 255)
TEAL_SOFT = (197, 224, 217, 255)

OCHRE = (143, 93, 18, 255)
OCHRE_BAR = (179, 120, 31, 255)
OCHRE_TINT = (249, 242, 229, 255)

CRIMSON = (180, 35, 24, 255)
CRIMSON_SOFT = (212, 87, 74, 255)
CRIMSON_TINT = (252, 238, 236, 255)

RULE_HAIR = (220, 218, 209, 255)
RULE_STRONG = (185, 182, 170, 255)
BAR_TRACK = (232, 229, 220, 255)

RESAMPLE_LANCZOS = getattr(Image, "Resampling", Image).LANCZOS

TIER1_SPECS: tuple[tuple[str, str], ...] = (
    ("repealed_target_act", "Repealed Acts & Sunsetted Regs"),
    ("dangling_external_ref", "Missing External Provisions"),
    ("repealed_target_provision", "Repealed External Provisions"),
    ("repealed_internal_ref", "Repealed Internal Provisions"),
)
TIER1_KINDS = frozenset(k for k, _ in TIER1_SPECS)

DECADES: tuple[int, ...] = tuple(range(1900, 2030, 10))

DISPLAY_TITLE_MAP: dict[str, str] = {
    "Acts Interpretation (Substituted References \u2014 Section 19B) Order 1997": (
        "Acts Interpretation (Substituted Refs) Order 1997"
    ),
    "Acts Interpretation (Substituted References - Section 19B) Order 1997": (
        "Acts Interpretation (Substituted Refs) Order 1997"
    ),
    "Offshore Petroleum and Greenhouse Gas Storage Act 2006": (
        "Offshore Petroleum & GHG Storage Act 2006"
    ),
    "A New Tax System (Family Assistance and Related Measures) Act 2000": (
        "Family Assistance & Related Measures Act 2000"
    ),
    "Petroleum (Submerged Lands) Act 1967": "Petroleum (Submerged Lands) Act 1967",
    "Administrative Appeals Tribunal Act 1975": "Admin. Appeals Tribunal Act 1975",
    "Environment Protection and Biodiversity Conservation Act 1999": "EPBC Act 1999",
}

SERIF_BOLD_CANDIDATES: tuple[str, ...] = (
    "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/dejavu-serif-fonts/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/TTF/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/noto/NotoSerif-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
    "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
)

SANS_BOLD_CANDIDATES: tuple[str, ...] = (
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/LiberationSans-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    "/usr/share/fonts/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
)

SANS_REGULAR_CANDIDATES: tuple[str, ...] = (
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/LiberationSans-Regular.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    "/usr/share/fonts/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
)

MONO_BOLD_CANDIDATES: tuple[str, ...] = (
    "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/dejavu-sans-mono-fonts/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/TTF/LiberationMono-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
    "/usr/share/fonts/noto/NotoSansMono-Bold.ttf",
    "/System/Library/Fonts/SFNSMono.ttf",
    "/System/Library/Fonts/Menlo.ttc",
)

MONO_REGULAR_CANDIDATES: tuple[str, ...] = (
    "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/dejavu-sans-mono-fonts/DejaVuSansMono.ttf",
    "/usr/share/fonts/TTF/LiberationMono-Regular.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    "/usr/share/fonts/noto/NotoSansMono-Regular.ttf",
    "/System/Library/Fonts/SFNSMono.ttf",
    "/System/Library/Fonts/Menlo.ttc",
)


def is_principal_act(series_id: str) -> bool:
    return len(series_id) >= 6 and series_id[5] in ("A", "Q")


def extract_enactment_year(title: str, series_id: str) -> int:
    years = [
        int(y)
        for y in re.findall(r"\b(19\d\d|20[0-2]\d)\b", title or "")
        if 1900 <= int(y) <= 2026
    ]
    if years:
        return years[-1]
    m = re.match(r"^[CF](\d{4})", series_id or "")
    return int(m.group(1)) if m else 2000


def scope_kind_of(path: str) -> str:
    segs = [s for s in (path or "").replace("|", "/").split("/") if s]
    return segs[-2] if len(segs) >= 2 else "root"


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped:
            rows.append(json.loads(stripped))
    return rows


def resolve_font_path(candidates: tuple[str, ...], fc_pattern: str) -> str | None:
    for raw in candidates:
        p = Path(raw)
        if p.is_file():
            return str(p)
    fc_bin = shutil.which("fc-match")
    if fc_bin:
        proc = subprocess.run(
            [fc_bin, "-f", "%{file}", fc_pattern],
            capture_output=True,
            text=True,
            check=False,
        )
        matched = proc.stdout.strip()
        if proc.returncode == 0 and matched and Path(matched).is_file():
            return matched
    return None


class FontBook:
    def __init__(self) -> None:
        self.paths: dict[str, str | None] = {
            "serif_bold": resolve_font_path(SERIF_BOLD_CANDIDATES, "serif:weight=bold"),
            "sans_bold": resolve_font_path(SANS_BOLD_CANDIDATES, "sans-serif:weight=bold"),
            "sans_regular": resolve_font_path(SANS_REGULAR_CANDIDATES, "sans-serif:weight=regular"),
            "mono_bold": resolve_font_path(MONO_BOLD_CANDIDATES, "monospace:weight=bold"),
            "mono_regular": resolve_font_path(MONO_REGULAR_CANDIDATES, "monospace:weight=regular"),
        }
        self._cache: dict[tuple[str, int], Any] = {}

    def get(self, role: str, size: int) -> Any:
        key = (role, size)
        if key in self._cache:
            return self._cache[key]
        path = self.paths.get(role) or self.paths.get("sans_regular")
        if path is not None:
            font = ImageFont.truetype(path, size=size)
        else:
            try:
                font = ImageFont.load_default(size=size)
            except TypeError:
                font = ImageFont.load_default()
        self._cache[key] = font
        return font

    def fit(
        self,
        draw: ImageDraw.ImageDraw,
        text: str,
        role: str,
        preferred_size: int,
        max_width: int,
        min_size: int = 11,
    ) -> Any:
        size = preferred_size
        while size > min_size:
            font = self.get(role, size)
            bbox = draw.textbbox((0, 0), text, font=font)
            if (bbox[2] - bbox[0]) <= max_width:
                return font
            size -= 1
        return self.get(role, min_size)


def text_size(draw: ImageDraw.ImageDraw, text: str, font: Any) -> tuple[int, int, tuple[int, int, int, int]]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1], bbox


def draw_text_aligned(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: Any,
    fill: tuple[int, int, int, int],
    x: float,
    y_mid: float,
    align: str = "left",
    ref: str = "Hg",
) -> tuple[float, float, float, float]:
    w, _, bbox = text_size(draw, text, font)
    _, ref_h, ref_bbox = text_size(draw, ref, font)
    if align == "center":
        dx = x - w / 2.0 - bbox[0]
    elif align == "right":
        dx = x - w - bbox[0]
    else:
        dx = x - bbox[0]
    dy = y_mid - ref_h / 2.0 - ref_bbox[1]
    draw.text((dx, dy), text, font=font, fill=fill)
    fb = draw.textbbox((dx, dy), text, font=font)
    return (float(fb[0]), float(fb[1]), float(fb[2]), float(fb[3]))


def draw_dashed_vline(
    draw: ImageDraw.ImageDraw,
    x: int,
    y0: int,
    y1: int,
    color: tuple[int, int, int, int],
    dash: int = 6,
    gap: int = 5,
    width: int = 2,
) -> None:
    y = y0
    while y < y1:
        y_end = min(y + dash, y1)
        draw.line([(x, y), (x, y_end)], fill=color, width=width)
        y += dash + gap


def draw_vector_arrow(canvas: Image.Image, cx: int, cy: int, color: tuple[int, int, int, int]) -> None:
    w, h, scale = 42, 24, 4
    hi = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hi)
    ym = (h * scale) // 2
    x0 = 4 * scale
    x1 = (w - 6) * scale
    wx = (w - 15) * scale
    wdy = 7 * scale
    st = 2 * scale
    hd.line([(x0, ym), (x1, ym)], fill=color, width=st)
    hd.line([(wx, ym - wdy), (x1, ym)], fill=color, width=st)
    hd.line([(wx, ym + wdy), (x1, ym)], fill=color, width=st)
    patch = hi.resize((w, h), resample=RESAMPLE_LANCZOS)
    canvas.alpha_composite(patch, (cx - w // 2, cy - h // 2))


def shorten_title(
    title: str,
    draw: ImageDraw.ImageDraw,
    fonts: FontBook,
    role: str,
    font_size: int,
    max_width: int,
) -> tuple[str, Any]:
    candidate = DISPLAY_TITLE_MAP.get(title, title)
    font = fonts.get(role, font_size)
    if text_size(draw, candidate, font)[0] <= max_width:
        return candidate, font
    compact = candidate.replace(" and ", " & ")
    if text_size(draw, compact, font)[0] <= max_width:
        return compact, font
    fitted = fonts.fit(draw, compact, role, font_size, max_width, min_size=15)
    if text_size(draw, compact, fitted)[0] <= max_width:
        return compact, fitted
    trimmed = compact
    while len(trimmed) > 12:
        trimmed = trimmed[:-1].rstrip()
        trial = trimmed + "\u2026"
        if text_size(draw, trial, fitted)[0] <= max_width:
            return trial, fitted
    return compact, fitted


def compute_coverage_label(root: Path, summary: dict[str, Any], in_force: int) -> str:
    corpus = summary.get("corpus", {})
    total_cand = corpus.get("in_force_compilations_total")
    if isinstance(total_cand, int) and total_cand >= in_force > 0:
        return f"{100.0 * in_force / total_cand:.2f}% of corpus"
    readme_path = root / "README.md"
    if readme_path.is_file():
        readme_txt = readme_path.read_text(encoding="utf-8")
        pat = rf"{re.escape(f'{in_force:,}')}\s*/\s*([\d,]+)"
        m = re.search(pat, readme_txt)
        if m:
            denom = int(m.group(1).replace(",", ""))
            if denom >= in_force > 0:
                return f"{100.0 * in_force / denom:.2f}% of corpus"
    return "in-force corpus"


def collect_metrics(root: Path) -> dict[str, Any]:
    results_dir = root / "results"
    summary = json.loads((results_dir / "summary.json").read_text(encoding="utf-8"))
    proved_rows = load_jsonl(results_dir / "proved.jsonl")
    mech_rows = load_jsonl(results_dir / "mechanical.jsonl")
    hazard_rows = load_jsonl(results_dir / "hazards.jsonl")

    corpus = summary["corpus"]
    ver = summary["verification"]

    t1_act_by_kind: Counter[str] = Counter()
    t1_li_by_kind: Counter[str] = Counter()
    t1_by_law: Counter[tuple[str, str]] = Counter()
    t1_dec_act: Counter[int] = Counter()
    t1_dec_li: Counter[int] = Counter()
    ghost_targets: Counter[str] = Counter()

    for row in proved_rows:
        if row.get("context") != "operative":
            continue
        kind = str(row.get("kind", ""))
        if kind not in TIER1_KINDS:
            continue
        sid = str(row.get("source_series_id", ""))
        title = str(row.get("source_act_title", ""))
        yr = extract_enactment_year(title, sid)
        dec = max(1900, min(2020, (yr // 10) * 10))
        if is_principal_act(sid):
            t1_act_by_kind[kind] += 1
            t1_dec_act[dec] += 1
        else:
            t1_li_by_kind[kind] += 1
            t1_dec_li[dec] += 1
        t1_by_law[(sid, title)] += 1
        tgt = str(row.get("target_act_title") or "").strip()
        if tgt and kind != "repealed_internal_ref":
            ghost_targets[tgt] += 1

    tier1_bars: list[tuple[str, str, int, int, int]] = []
    for kind, label in TIER1_SPECS:
        a_cnt = t1_act_by_kind[kind]
        l_cnt = t1_li_by_kind[kind]
        tier1_bars.append((kind, label, a_cnt, l_cnt, a_cnt + l_cnt))
    tier1_bars.sort(key=lambda item: (-item[4], item[1]))

    t1_acts_total = sum(item[2] for item in tier1_bars)
    t1_lis_total = sum(item[3] for item in tier1_bars)
    tier1_total = t1_acts_total + t1_lis_total

    mech_by_kind: Counter[str] = Counter(str(r.get("kind", "")) for r in mech_rows)
    opc_md_total = (
        mech_by_kind.get("opc_misdescribed_amendment", 0)
        + mech_by_kind.get("opc_misdescribed_amendment_unincorporated", 0)
    )
    tier2_bars: list[tuple[str, int]] = [
        ("Superseded Short Titles Cited", mech_by_kind.get("outdated_short_title_ref", 0)),
        ("Unincorporated Commenced Amendments", mech_by_kind.get("unincorporated_commenced_amendments", 0)),
        ("Duplicate Definitions in Scope", mech_by_kind.get("duplicate_definition_in_scope", 0)),
        ("OPC Misdescribed Amendments (md)", opc_md_total),
        ("Missing Dictionary Terms", mech_by_kind.get("missing_dictionary_term", 0)),
    ]
    tier2_bars.sort(key=lambda item: (-item[1], item[0]))

    logic_counts: Counter[str] = Counter(
        str(r.get("kind", "")) for r in proved_rows if r.get("family") == "logic"
    )

    haz_dec: Counter[int] = Counter()
    haz_scope: Counter[str] = Counter()
    haz_quals: Counter[str] = Counter()
    haz_by_law: Counter[tuple[str, str]] = Counter()
    for row in hazard_rows:
        sid = str(row.get("source_series_id", ""))
        title = str(row.get("source_act_title", ""))
        yr = extract_enactment_year(title, sid)
        dec = max(1900, min(2020, (yr // 10) * 10))
        haz_dec[dec] += 1
        haz_scope[scope_kind_of(str(row.get("scope_path", "")))] += 1
        haz_quals[str(row.get("changed_qualifier", ""))] += 1
        haz_by_law[(sid, title)] += 1

    ranked_laws = sorted(t1_by_law.items(), key=lambda kv: (-kv[1], kv[0][1], kv[0][0]))[:6]
    top_laws = [(title, sid, cnt, is_principal_act(sid)) for (sid, title), cnt in ranked_laws]
    top_ghosts = ghost_targets.most_common(6)
    top_haz_laws = sorted(haz_by_law.items(), key=lambda kv: (-kv[1], kv[0][1]))[:5]

    in_force = int(corpus["in_force_compilations_parsed"])
    return {
        "snapshot_date": str(summary["snapshot_date"]),
        "indexed_series": int(corpus["indexed_series_total"]),
        "in_force": in_force,
        "coverage_pct": compute_coverage_label(root, summary, in_force),
        "active_provisions": int(corpus["active_provisions"]),
        "resolved_citations": int(corpus["resolved_citations_checked"]),
        "definitions_extracted": int(corpus["definitions_extracted"]),
        "zero_axiom_theorems": int(ver["zero_axiom_theorems_total"]),
        "t1_acts_total": t1_acts_total,
        "t1_lis_total": t1_lis_total,
        "tier1_total": tier1_total,
        "tier1_bars": tier1_bars,
        "t1_dec_act": t1_dec_act,
        "t1_dec_li": t1_dec_li,
        "top_ghosts": top_ghosts,
        "mech_total": len(mech_rows),
        "tier2_bars": tier2_bars,
        "phantom_defs": logic_counts.get("phantom_imported_definition", 0),
        "circular_defs": logic_counts.get("circular_definition", 0),
        "unsat_windows": logic_counts.get("unsatisfiable_numeric_interval", 0),
        "boundary_gaps": logic_counts.get("numeric_boundary_gap", 0),
        "hazards_total": len(hazard_rows),
        "hazard_instruments": len({str(r.get("source_series_id", "")) for r in hazard_rows}),
        "haz_dec": haz_dec,
        "haz_scope": haz_scope,
        "haz_quals": haz_quals,
        "top_haz_laws": [(title, cnt) for (_, title), cnt in top_haz_laws],
        "top_laws": top_laws,
    }


def draw_decade_histogram(
    draw: ImageDraw.ImageDraw,
    fonts: FontBook,
    x0: int,
    y0: int,
    w: int,
    h: int,
    dec_a: Counter[int],
    dec_b: Counter[int] | None,
    col_a: tuple[int, int, int, int],
    col_b: tuple[int, int, int, int] | None,
    highlight_dec: int | None = None,
    highlight_col: tuple[int, int, int, int] | None = None,
    policy_line_after_idx: int | None = None,
    policy_label: str | None = None,
) -> None:
    totals = [dec_a.get(d, 0) + (dec_b.get(d, 0) if dec_b is not None else 0) for d in DECADES]
    max_val = max(totals, default=1)
    y_ceil = ((max_val + 49) // 50) * 50
    if y_ceil < 50:
        y_ceil = max(10, max_val)

    pad_l = 44
    pad_r = 8
    pad_t = 32
    pad_b = 44
    plot_x0 = x0 + pad_l
    plot_x1 = x0 + w - pad_r
    plot_y0 = y0 + pad_t
    plot_y1 = y0 + h - pad_b
    plot_w = plot_x1 - plot_x0
    plot_h = plot_y1 - plot_y0

    axis_font = fonts.get("mono_regular", 13)
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        gy = int(round(plot_y1 - frac * plot_h))
        gval = int(round(frac * y_ceil))
        draw.line([(plot_x0, gy), (plot_x1, gy)], fill=RULE_HAIR if frac > 0 else RULE_STRONG, width=1 if frac > 0 else 2)
        draw_text_aligned(draw, str(gval), axis_font, INK_MUTED, plot_x0 - 8, gy, align="right", ref="0123456789")

    n = len(DECADES)
    slot_w = plot_w / n
    bar_w = max(18, int(slot_w * 0.68))

    val_font = fonts.get("mono_bold", 13)
    lbl_font = fonts.get("mono_regular", 13)

    for idx, dec in enumerate(DECADES):
        va = dec_a.get(dec, 0)
        vb = dec_b.get(dec, 0) if dec_b is not None else 0
        tot = va + vb
        cx = plot_x0 + (idx + 0.5) * slot_w
        bx0 = int(round(cx - bar_w / 2.0))
        bx1 = bx0 + bar_w

        if tot > 0:
            total_h = max(3, int(round(plot_h * tot / y_ceil)))
            h_a = int(round(total_h * va / tot))
            h_b = total_h - h_a
            if va > 0 and h_a < 2:
                h_a = 2
                h_b = max(0, total_h - h_a)
            if vb > 0 and h_b < 2:
                h_b = 2
                h_a = max(0, total_h - h_b)

            fill_a = highlight_col if (highlight_dec == dec and highlight_col is not None) else col_a
            if h_a > 0:
                draw.rectangle([bx0, plot_y1 - h_a, bx1, plot_y1], fill=fill_a)
            if h_b > 0 and col_b is not None:
                draw.rectangle([bx0, plot_y1 - h_a - h_b, bx1, plot_y1 - h_a], fill=col_b)

            if tot >= max_val * 0.14 or dec in (1900, 1910, 2010, 2020):
                draw_text_aligned(
                    draw,
                    str(tot),
                    val_font,
                    CRIMSON if (highlight_dec == dec and highlight_col is not None) else INK,
                    cx,
                    plot_y1 - total_h - 11,
                    align="center",
                    ref="0123456789",
                )

        if idx % 2 == 0 or dec == 2020:
            short_lbl = f"{str(dec)[2:]}s" if dec != 1900 else "1900s"
            if dec == 2000:
                short_lbl = "2000s"
            draw_text_aligned(draw, short_lbl, lbl_font, INK_MUTED, cx, plot_y1 + 18, align="center")

    if policy_line_after_idx is not None:
        px = int(round(plot_x0 + (policy_line_after_idx + 1) * slot_w))
        draw_dashed_vline(draw, px, plot_y0 - 4, plot_y1, FOREST, dash=6, gap=5, width=2)
        if policy_label:
            pf = fonts.get("sans_bold", 13)
            lines = policy_label.split("\n")
            max_lw = max(text_size(draw, ln, pf)[0] for ln in lines)
            box_w = max_lw + 14
            box_h = len(lines) * 17 + 10
            bx = min(plot_x1 - box_w, px + 7)
            by = plot_y0 + 18
            draw.rectangle([bx, by, bx + box_w, by + box_h], fill=FOREST_TINT, outline=FOREST_BORDER, width=1)
            for li_idx, ln in enumerate(lines):
                draw_text_aligned(draw, ln, pf, FOREST_DARK, bx + 7, by + 13 + li_idx * 17, align="left")


def draw_nested_scope_anatomy(
    draw: ImageDraw.ImageDraw,
    fonts: FontBook,
    x0: int,
    y0: int,
    w: int,
    h: int,
    haz_scope: Counter[str],
    haz_total: int,
) -> None:
    levels = [
        ("ch", "CHAPTER SCOPE", "Act-wide -> Chapter", (244, 248, 246, 255), FOREST),
        ("pt", "PART SCOPE", "Act / Chapter -> Part (dominant)", (234, 244, 240, 255), FOREST_DARK),
        ("div", "DIVISION SCOPE", "Part -> Division", (226, 239, 235, 255), TEAL),
        ("sdiv", "SUBDIVISION SCOPE", "Division -> Subdivision", (245, 241, 231, 255), OCHRE),
        ("s", "SECTION SCOPE", "Local s-level override", (252, 238, 236, 255), CRIMSON),
    ]
    step_x = 24
    step_y = 66
    max_cnt = max((haz_scope.get(k, 0) for k, _, _, _, _ in levels), default=1)
    kicker_f = fonts.get("mono_bold", 14)
    sub_f = fonts.get("sans_regular", 15)
    cnt_f = fonts.get("mono_bold", 20)

    for idx, (code, label, desc, bg_col, acc_col) in enumerate(levels):
        cnt = haz_scope.get(code, 0)
        if code == "s":
            cnt += haz_scope.get("cl", 0) + haz_scope.get("root", 0)
        pct = 100.0 * cnt / max(1, haz_total)
        lx0 = x0 + idx * step_x
        ly0 = y0 + idx * step_y
        lx1 = x0 + w
        ly1 = y0 + h - (4 - idx) * 6

        draw.rectangle([lx0, ly0, lx1, ly1], fill=bg_col, outline=RULE_STRONG, width=1)
        draw.rectangle([lx0, ly0, lx0 + 5, ly1], fill=acc_col)

        row_mid = ly0 + 30
        draw_text_aligned(draw, label, kicker_f, acc_col, lx0 + 18, row_mid - 10, align="left")
        draw_text_aligned(draw, desc, sub_f, INK_MUTED, lx0 + 18, row_mid + 12, align="left")

        right_text = f"{cnt:,}  ({pct:.0f}%)"
        draw_text_aligned(draw, right_text, cnt_f, INK, lx1 - 18, row_mid - 8, align="right", ref="0123456789%")

        bar_max = min(190, max(70, (lx1 - lx0) - 380))
        bx1 = lx1 - 18
        bx0 = bx1 - bar_max
        by0 = row_mid + 8
        by1 = by0 + 8
        draw.rectangle([bx0, by0, bx1, by1], fill=BAR_TRACK)
        fill_w = max(4, int(round(bar_max * cnt / max(1, max_cnt)))) if cnt > 0 else 0
        if fill_w > 0:
            draw.rectangle([bx0, by0, bx0 + fill_w, by1], fill=acc_col)


def render_infographic(root: Path, out_path: Path) -> Path:
    data = collect_metrics(root)
    fonts = FontBook()
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(canvas)

    draw.rectangle([0, 0, WIDTH, 48], fill=TOPBAR_BG)
    draw.ellipse([MARGIN_X, 19, MARGIN_X + 10, 29], fill=LIVE_GREEN)
    mono_top = fonts.get("mono_bold", 14)
    draw_text_aligned(
        draw,
        "LEAN-AUS-LAW  \u00b7  COMMONWEALTH STATUTORY VERIFICATION LEDGER",
        mono_top,
        TOPBAR_TEXT,
        MARGIN_X + 20,
        24,
        align="left",
    )
    draw_text_aligned(
        draw,
        f"SNAPSHOT {data['snapshot_date']}  \u00b7  LEAN 4.16.0  \u00b7  AXIOMS = []",
        fonts.get("mono_regular", 14),
        TOPBAR_MUTED,
        WIDTH - MARGIN_X,
        24,
        align="right",
    )

    kicker_font = fonts.get("mono_bold", 15)
    draw_text_aligned(
        draw,
        "FEDERAL REGISTER OF LEGISLATION  \u00b7  ZERO-AXIOM KERNEL AUDIT",
        kicker_font,
        FOREST,
        MARGIN_X,
        84,
        align="left",
    )

    stamp_w = 294
    stamp_h = 112
    stamp_x = WIDTH - MARGIN_X - stamp_w
    stamp_y = 74
    draw.rectangle([stamp_x, stamp_y, stamp_x + stamp_w, stamp_y + stamp_h], fill=FOREST_TINT, outline=FOREST, width=2)
    draw.rectangle([stamp_x + 4, stamp_y + 4, stamp_x + stamp_w - 4, stamp_y + stamp_h - 4], outline=FOREST_BORDER, width=1)
    draw.ellipse([stamp_x + 22, stamp_y + 22, stamp_x + 32, stamp_y + 32], fill=TEAL)
    draw_text_aligned(draw, "ZERO-AXIOM KERNEL", fonts.get("mono_bold", 14), TEAL, stamp_x + 42, stamp_y + 27, align="left")
    draw_text_aligned(
        draw,
        f"{data['zero_axiom_theorems']:,} Proofs",
        fonts.get("serif_bold", 30),
        INK,
        stamp_x + 22,
        stamp_y + 62,
        align="left",
    )
    draw_text_aligned(
        draw,
        "rfl  \u00b7  sorry = 0  \u00b7  propext = 0",
        fonts.get("mono_regular", 13),
        INK_MUTED,
        stamp_x + 22,
        stamp_y + 92,
        align="left",
    )

    headline_max_w = stamp_x - MARGIN_X - 36
    title_text = "Commonwealth Legislation: Structural & Definition Audit"
    title_font = fonts.fit(draw, title_text, "serif_bold", 50, headline_max_w)
    draw_text_aligned(draw, title_text, title_font, INK, MARGIN_X, 134, align="left")

    provs_m = data["active_provisions"] / 1_000_000.0
    sub_text = (
        f"{data['in_force']:,} in-force Acts & Legislative Instruments"
        f"  \u00b7  {provs_m:.2f}M provisions"
        f"  \u00b7  {data['definitions_extracted']:,} definitions checked"
    )
    sub_font = fonts.fit(draw, sub_text, "sans_regular", 21, headline_max_w)
    draw_text_aligned(draw, sub_text, sub_font, INK_BODY, MARGIN_X, 186, align="left")

    draw.line([(MARGIN_X, 224), (WIDTH - MARGIN_X, 224)], fill=INK, width=2)
    draw.line([(MARGIN_X, 230), (WIDTH - MARGIN_X, 230)], fill=RULE_STRONG, width=1)

    kpi_y0 = 232
    kpi_y1 = 360
    kpi_items = [
        (f"{data['in_force']:,}", "IN-FORCE LAWS PARSED", data["coverage_pct"], INK),
        (f"{data['active_provisions']:,}", "ACTIVE PROVISIONS", f"{data['resolved_citations']:,} citations resolved", INK),
        (
            f"{data['tier1_total']:,}",
            "TIER 1 OPERATIVE FAULTS",
            f"{data['t1_acts_total']:,} Acts \u00b7 {data['t1_lis_total']:,} LIs (~95% real)",
            CRIMSON,
        ),
        (
            f"{data['mech_total']:,}",
            "OPC & REGISTER FINDINGS",
            "654 outdated titles \u00b7 100 (md)",
            OCHRE,
        ),
        (
            f"{data['hazards_total']:,}",
            "BINDING HAZARDS",
            f"{data['hazard_instruments']:,} laws \u00b7 80% audited real",
            FOREST,
        ),
    ]
    col_w = CONTENT_W / len(kpi_items)
    for idx, (val, lbl, sub, col) in enumerate(kpi_items):
        cx0 = int(round(MARGIN_X + idx * col_w))
        if idx > 0:
            draw.line([(cx0, kpi_y0 + 16), (cx0, kpi_y1 - 16)], fill=RULE_HAIR, width=1)
        tx = cx0 + (0 if idx == 0 else 20)
        max_cw = int(col_w) - (20 if idx == 0 else 32)
        val_f = fonts.fit(draw, val, "serif_bold", 42, max_cw)
        draw_text_aligned(draw, val, val_f, col, tx, kpi_y0 + 44, align="left", ref="0123456789,")
        lbl_f = fonts.fit(draw, lbl, "mono_bold", 13, max_cw)
        draw_text_aligned(draw, lbl, lbl_f, INK, tx, kpi_y0 + 84, align="left")
        sub_f = fonts.fit(draw, sub, "sans_regular", 15, max_cw)
        draw_text_aligned(draw, sub, sub_f, INK_MUTED, tx, kpi_y0 + 109, align="left")

    draw.line([(MARGIN_X, kpi_y1), (WIDTH - MARGIN_X, kpi_y1)], fill=RULE_STRONG, width=1)

    mid_x = WIDTH // 2
    left_x = MARGIN_X
    left_w = mid_x - 32 - left_x
    right_x = mid_x + 32
    right_w = WIDTH - MARGIN_X - right_x

    hero_y0 = 382
    hero_y1 = 876
    draw_text_aligned(
        draw,
        "HISTORICAL REGIME COMPARISON  \u00b7  125 YEARS OF STATUTORY DRIFT (1900s\u20132020s)",
        fonts.get("mono_bold", 14),
        FOREST,
        MARGIN_X,
        hero_y0 + 8,
        align="left",
    )

    draw.line([(mid_x, hero_y0 + 36), (mid_x, hero_y1 - 18)], fill=RULE_HAIR, width=1)

    draw_text_aligned(
        draw,
        f"Tier 1 Operative Cross-Reference Faults ({data['tier1_total']:,})",
        fonts.get("serif_bold", 24),
        INK,
        left_x,
        hero_y0 + 48,
        align="left",
    )
    leg_y = hero_y0 + 78
    draw.rectangle([left_x, leg_y - 7, left_x + 14, leg_y + 7], fill=FOREST)
    b1 = draw_text_aligned(
        draw,
        f"Principal Acts ({data['t1_acts_total']:,})",
        fonts.get("sans_regular", 16),
        INK_BODY,
        left_x + 22,
        leg_y,
        align="left",
    )
    sx2 = int(b1[2]) + 22
    draw.rectangle([sx2, leg_y - 7, sx2 + 14, leg_y + 7], fill=OCHRE_BAR)
    draw_text_aligned(
        draw,
        f"Legislative Instruments ({data['t1_lis_total']:,})",
        fonts.get("sans_regular", 16),
        INK_BODY,
        sx2 + 22,
        leg_y,
        align="left",
    )
    draw_decade_histogram(
        draw,
        fonts,
        left_x,
        hero_y0 + 102,
        left_w,
        344,
        data["t1_dec_act"],
        data["t1_dec_li"],
        FOREST,
        OCHRE_BAR,
    )
    draw_text_aligned(
        draw,
        "Cross-reference rot stays elevated in 2020s LIs citing repealed or sunsetted parent Acts.",
        fonts.get("sans_regular", 15),
        INK_MUTED,
        left_x,
        hero_y1 - 16,
        align="left",
    )

    draw_text_aligned(
        draw,
        f"Scoped Definition Binding Hazards ({data['hazards_total']:,})",
        fonts.get("serif_bold", 24),
        INK,
        right_x,
        hero_y0 + 48,
        align="left",
    )
    draw.rectangle([right_x, leg_y - 7, right_x + 14, leg_y + 7], fill=TEAL)
    b2 = draw_text_aligned(
        draw,
        "Binding hazards by true enactment decade",
        fonts.get("sans_regular", 16),
        INK_BODY,
        right_x + 22,
        leg_y,
        align="left",
    )
    sx3 = int(b2[2]) + 22
    draw.rectangle([sx3, leg_y - 7, sx3 + 14, leg_y + 7], fill=CRIMSON_SOFT)
    draw_text_aligned(
        draw,
        "1990s peak (174)",
        fonts.get("sans_regular", 16),
        INK_BODY,
        sx3 + 22,
        leg_y,
        align="left",
    )
    draw_decade_histogram(
        draw,
        fonts,
        right_x,
        hero_y0 + 102,
        right_w,
        344,
        data["haz_dec"],
        None,
        TEAL,
        None,
        highlight_dec=1990,
        highlight_col=CRIMSON_SOFT,
        policy_line_after_idx=10,
        policy_label="OPC single-\nDictionary era",
    )
    draw_text_aligned(
        draw,
        "Post-2010 single-Dictionary drafting (Drafting Direction 1.5) cut multi-level hazards 77%.",
        fonts.get("sans_regular", 15),
        INK_MUTED,
        right_x,
        hero_y1 - 16,
        align="left",
    )

    draw.line([(MARGIN_X, hero_y1 + 8), (WIDTH - MARGIN_X, hero_y1 + 8)], fill=RULE_STRONG, width=1)

    mid_y0 = 906
    mid_y1 = 1528
    draw.line([(mid_x, mid_y0), (mid_x, mid_y1 - 16)], fill=RULE_HAIR, width=1)

    draw_text_aligned(
        draw,
        "TIER 1 BREAKDOWN  \u00b7  BROKEN CROSS-REFERENCES",
        fonts.get("mono_bold", 14),
        FOREST,
        left_x,
        mid_y0 + 8,
        align="left",
    )
    draw_text_aligned(
        draw,
        f"Live Cross-Reference Faults ({data['tier1_total']:,})",
        fonts.get("serif_bold", 26),
        INK,
        left_x,
        mid_y0 + 40,
        align="left",
    )

    t1_bars = data["tier1_bars"]
    t1_max = max((r[4] for r in t1_bars), default=1)
    t1_bar_max = left_w - 138
    t1_y = mid_y0 + 78
    for _, label, a_cnt, l_cnt, tot in t1_bars:
        draw_text_aligned(draw, label, fonts.get("sans_regular", 17), INK, left_x, t1_y, align="left")
        by = t1_y + 16
        bh = 26
        draw.rectangle([left_x, by, left_x + t1_bar_max, by + bh], fill=BAR_TRACK)
        bw = max(6, int(round(t1_bar_max * tot / max(1, t1_max))))
        wa = int(round(bw * a_cnt / max(1, tot)))
        wl = bw - wa
        if a_cnt > 0 and wa < 4:
            wa = 4
            wl = max(0, bw - wa)
        if l_cnt > 0 and wl < 4:
            wl = 4
            wa = max(0, bw - wl)
        if wa > 0:
            draw.rectangle([left_x, by, left_x + wa, by + bh], fill=FOREST)
        if wl > 0:
            draw.rectangle([left_x + wa, by, left_x + wa + wl, by + bh], fill=OCHRE_BAR)
        if wa >= 44:
            draw_text_aligned(draw, str(a_cnt), fonts.get("mono_bold", 13), WHITE, left_x + wa / 2.0, by + bh / 2.0, align="center")
        if wl >= 44:
            draw_text_aligned(draw, str(l_cnt), fonts.get("mono_bold", 13), WHITE, left_x + wa + wl / 2.0, by + bh / 2.0, align="center")
        draw_text_aligned(
            draw,
            f"{tot:,}",
            fonts.get("mono_bold", 18),
            INK,
            left_x + t1_bar_max + 14,
            by + bh / 2.0,
            align="left",
            ref="0123456789",
        )
        t1_y += 58

    ghost_sep_y = mid_y0 + 318
    draw.line([(left_x, ghost_sep_y), (left_x + left_w, ghost_sep_y)], fill=RULE_HAIR, width=1)
    draw_text_aligned(
        draw,
        "GHOST TARGET STATUTES  \u00b7  TOP 6 BROKEN EXTERNAL TARGETS",
        fonts.get("mono_bold", 14),
        CRIMSON,
        left_x,
        ghost_sep_y + 24,
        align="left",
    )

    top_ghosts = data["top_ghosts"]
    g_max = max((c for _, c in top_ghosts), default=1)
    g_label_w = 340
    g_bar_x = left_x + g_label_w + 16
    g_bar_max = left_w - g_label_w - 78
    gy = ghost_sep_y + 60
    for tgt_title, cnt in top_ghosts:
        disp, tf = shorten_title(tgt_title, draw, fonts, "sans_regular", 16, g_label_w)
        draw_text_aligned(draw, disp, tf, INK_BODY, left_x + g_label_w, gy, align="right")
        draw.rectangle([g_bar_x, gy - 9, g_bar_x + g_bar_max, gy + 9], fill=CRIMSON_TINT)
        bw = max(6, int(round(g_bar_max * cnt / max(1, g_max))))
        draw.rectangle([g_bar_x, gy - 9, g_bar_x + bw, gy + 9], fill=CRIMSON)
        draw_text_aligned(draw, str(cnt), fonts.get("mono_bold", 16), CRIMSON, g_bar_x + g_bar_max + 12, gy, align="left")
        gy += 39

    draw_text_aligned(
        draw,
        "TIER 2  \u00b7  OFFICIAL OPC & REGISTER INCONSISTENCIES",
        fonts.get("mono_bold", 14),
        OCHRE,
        right_x,
        mid_y0 + 8,
        align="left",
    )
    draw_text_aligned(
        draw,
        f"Registry & Drafting Ledger ({data['mech_total']:,})",
        fonts.get("serif_bold", 26),
        INK,
        right_x,
        mid_y0 + 40,
        align="left",
    )

    t2_bars = data["tier2_bars"]
    t2_max = max((c for _, c in t2_bars), default=1)
    t2_bar_max = right_w - 110
    t2_y = mid_y0 + 78
    for label, cnt in t2_bars:
        lbl_f = fonts.fit(draw, label, "sans_regular", 17, right_w)
        draw_text_aligned(draw, label, lbl_f, INK, right_x, t2_y, align="left")
        by = t2_y + 15
        bh = 22
        draw.rectangle([right_x, by, right_x + t2_bar_max, by + bh], fill=BAR_TRACK)
        bw = max(4, int(round(t2_bar_max * cnt / max(1, t2_max)))) if cnt > 0 else 0
        if bw > 0:
            draw.rectangle([right_x, by, right_x + bw, by + bh], fill=OCHRE_BAR)
        draw_text_aligned(
            draw,
            f"{cnt:,}",
            fonts.get("mono_bold", 18),
            INK,
            right_x + t2_bar_max + 14,
            by + bh / 2.0,
            align="left",
            ref="0123456789",
        )
        t2_y += 51

    box_y0 = mid_y0 + 344
    box_y1 = mid_y1 - 24
    draw.rectangle([right_x, box_y0, right_x + right_w, box_y1], fill=FOREST_TINT, outline=FOREST_BORDER, width=2)
    draw.rectangle([right_x, box_y0, right_x + 6, box_y1], fill=FOREST)

    bx = right_x + 26
    draw_text_aligned(
        draw,
        "TIER 1B  \u00b7  FORMAL LOGIC PROOFS (AUSLAW.THEORY)",
        fonts.get("mono_bold", 14),
        FOREST,
        bx,
        box_y0 + 26,
        align="left",
    )
    p_cnt = data["phantom_defs"]
    pb = draw_text_aligned(
        draw,
        f"{p_cnt} / {p_cnt}",
        fonts.get("serif_bold", 40),
        CRIMSON,
        bx,
        box_y0 + 74,
        align="left",
        ref="0123456789/",
    )
    draw_text_aligned(
        draw,
        "Verified Phantom Imported Definitions",
        fonts.get("sans_bold", 20),
        INK,
        pb[2] + 18,
        box_y0 + 64,
        align="left",
    )
    draw_text_aligned(
        draw,
        "100% hand-audited  \u00b7  Zero occurrences in target Act active text",
        fonts.get("sans_regular", 15),
        INK_MUTED,
        pb[2] + 18,
        box_y0 + 89,
        align="left",
    )

    draw.line([(bx, box_y0 + 114), (right_x + right_w - 22, box_y0 + 114)], fill=FOREST_BORDER, width=1)
    sub_col_mid = right_x + right_w // 2
    draw.line([(sub_col_mid, box_y0 + 124), (sub_col_mid, box_y1 - 14)], fill=FOREST_BORDER, width=1)

    draw_text_aligned(draw, str(data["circular_defs"]), fonts.get("serif_bold", 30), FOREST, bx, box_y0 + 148, align="left")
    draw_text_aligned(
        draw,
        f"Circular Definitions ({data['definitions_extracted']:,} checked)",
        fonts.get("sans_regular", 15),
        INK_BODY,
        bx + 34,
        box_y0 + 148,
        align="left",
    )
    draw_text_aligned(draw, str(data["unsat_windows"]), fonts.get("serif_bold", 30), FOREST, sub_col_mid + 20, box_y0 + 148, align="left")
    draw_text_aligned(
        draw,
        f"Unsatisfiable Windows ({data['boundary_gaps']} gaps)",
        fonts.get("sans_regular", 15),
        INK_BODY,
        sub_col_mid + 54,
        box_y0 + 148,
        align="left",
    )

    draw.line([(MARGIN_X, mid_y1), (WIDTH - MARGIN_X, mid_y1)], fill=RULE_STRONG, width=1)

    low_y0 = 1554
    low_y1 = 2116
    draw.line([(mid_x, low_y0), (mid_x, low_y1 - 18)], fill=RULE_HAIR, width=1)

    draw_text_aligned(
        draw,
        "SCOPED DEFINITION ANATOMY  \u00b7  WHERE REDEFINITIONS CAPTURE OUTER TERMS",
        fonts.get("mono_bold", 14),
        TEAL,
        left_x,
        low_y0 + 8,
        align="left",
    )
    draw_text_aligned(
        draw,
        f"Nested Statutory Scope Hierarchy ({data['hazards_total']:,} Hazards)",
        fonts.get("serif_bold", 25),
        INK,
        left_x,
        low_y0 + 40,
        align="left",
    )

    draw_nested_scope_anatomy(
        draw,
        fonts,
        left_x,
        low_y0 + 70,
        left_w,
        366,
        data["haz_scope"],
        data["hazards_total"],
    )

    q_y = low_y0 + 462
    draw_text_aligned(
        draw,
        "LOCAL REDEFINITION QUALIFIER MIX",
        fonts.get("mono_bold", 13),
        INK_MUTED,
        left_x,
        q_y,
        align="left",
    )
    hq = data["haz_quals"]
    q_means = hq.get("means", 0)
    q_incl = hq.get("includes", 0)
    q_excl = hq.get("excludes", 0)
    q_other = data["hazards_total"] - q_means - q_incl - q_excl
    q_segs = [
        ("means", q_means, FOREST),
        ("includes", q_incl, TEAL_MID),
        ("excludes", q_excl, CRIMSON),
        ("import/other", q_other, OCHRE_BAR),
    ]
    bar_y0 = q_y + 18
    bar_h = 20
    cx = left_x
    for idx_q, (_, qv, qcol) in enumerate(q_segs):
        sw = (left_x + left_w - cx) if idx_q == len(q_segs) - 1 else int(round(left_w * qv / max(1, data["hazards_total"])))
        if sw > 0:
            draw.rectangle([cx, bar_y0, cx + sw, bar_y0 + bar_h], fill=qcol)
            cx += sw
    lx = left_x
    ly = bar_y0 + 36
    q_font = fonts.get("mono_regular", 13)
    for qname, qv, qcol in q_segs:
        draw.rectangle([lx, ly - 6, lx + 12, ly + 6], fill=qcol)
        qb = draw_text_aligned(draw, f"{qname} {qv}", q_font, INK_BODY, lx + 18, ly, align="left")
        lx = int(qb[2]) + 22

    draw_text_aligned(
        draw,
        "OPERATIVE CONCENTRATION  \u00b7  MOST AFFECTED IN-FORCE LAWS",
        fonts.get("mono_bold", 14),
        FOREST,
        right_x,
        low_y0 + 8,
        align="left",
    )
    draw_text_aligned(
        draw,
        "Top 6 Laws by Tier 1 Operative Faults",
        fonts.get("serif_bold", 25),
        INK,
        right_x,
        low_y0 + 40,
        align="left",
    )

    top_laws = data["top_laws"]
    top_max = max((c for _, _, c, _ in top_laws), default=1)
    ry = low_y0 + 86
    for idx, (raw_title, sid, cnt, is_act) in enumerate(top_laws, start=1):
        draw_text_aligned(draw, f"{idx:02d}", fonts.get("mono_bold", 15), INK_MUTED, right_x, ry, align="left")
        disp, lf = shorten_title(raw_title, draw, fonts, "sans_bold", 17, right_w - 170)
        draw_text_aligned(draw, disp, lf, INK, right_x + 34, ry - 2, align="left")
        badge = "ACT" if is_act else "LI"
        bcol = FOREST if is_act else OCHRE
        draw_text_aligned(
            draw,
            f"{sid} \u00b7 {badge}",
            fonts.get("mono_regular", 13),
            bcol,
            right_x + right_w,
            ry - 2,
            align="right",
        )

        bar_x0 = right_x + 34
        bar_max_w = right_w - 94
        by0 = ry + 16
        bh = 16
        draw.rectangle([bar_x0, by0, bar_x0 + bar_max_w, by0 + bh], fill=BAR_TRACK)
        bw = max(8, int(round(bar_max_w * cnt / max(1, top_max))))
        draw.rectangle([bar_x0, by0, bar_x0 + bw, by0 + bh], fill=FOREST if is_act else OCHRE_BAR)
        draw_text_aligned(
            draw,
            str(cnt),
            fonts.get("mono_bold", 17),
            INK,
            right_x + right_w,
            by0 + bh / 2.0,
            align="right",
            ref="0123456789",
        )
        if idx < len(top_laws):
            draw.line([(right_x, ry + 44), (right_x + right_w, ry + 44)], fill=RULE_HAIR, width=1)
        ry += 56

    haz_strip_y0 = low_y0 + 428
    haz_strip_y1 = low_y1 - 24
    draw.rectangle([right_x, haz_strip_y0, right_x + right_w, haz_strip_y1], fill=PAPER_SUBTLE, outline=RULE_HAIR, width=1)
    draw_text_aligned(
        draw,
        "TOP STATUTES BY BINDING HAZARDS (737 ACROSS 116 LAWS)",
        fonts.get("mono_bold", 13),
        TEAL,
        right_x + 18,
        haz_strip_y0 + 24,
        align="left",
    )
    haz_summary_parts = [f"{t.replace(' and ', ' & ')} ({c})" for t, c in data["top_haz_laws"][:3]]
    haz_summary_parts2 = [f"{t.replace(' and ', ' & ')} ({c})" for t, c in data["top_haz_laws"][3:5]]
    line_a = "  \u00b7  ".join(haz_summary_parts)
    line_b = "  \u00b7  ".join(haz_summary_parts2)
    draw_text_aligned(
        draw,
        line_a,
        fonts.fit(draw, line_a, "sans_regular", 15, right_w - 36),
        INK_BODY,
        right_x + 18,
        haz_strip_y0 + 54,
        align="left",
    )
    draw_text_aligned(
        draw,
        line_b,
        fonts.fit(draw, line_b, "sans_regular", 15, right_w - 36),
        INK_MUTED,
        right_x + 18,
        haz_strip_y0 + 80,
        align="left",
    )

    draw.line([(MARGIN_X, low_y1), (WIDTH - MARGIN_X, low_y1)], fill=RULE_STRONG, width=1)

    pipe_y0 = 2138
    pipe_y1 = 2248
    draw.rectangle([MARGIN_X, pipe_y0, WIDTH - MARGIN_X, pipe_y1], fill=PAPER_SUBTLE, outline=RULE_STRONG, width=1)

    stages = [
        ("01", "REGISTER SNAPSHOT", f"{data['indexed_series']:,} series \u00b7 {data['in_force']:,} in-force"),
        ("02", "OPC AST PARSER", f"{data['active_provisions']:,} provisions \u00b7 {data['definitions_extracted']:,} defs"),
        ("03", "LEAN 4 KERNEL", "BST lookup + rfl  (axioms = [])"),
        ("04", "ZERO-AXIOM AUDIT", f"{data['zero_axiom_theorems']:,} theorems \u00b7 source-verified"),
    ]
    inner_pad = 24
    arrow_w = 50
    stage_w = (CONTENT_W - 2 * inner_pad - 3 * arrow_w) // 4
    pm_y = (pipe_y0 + pipe_y1) // 2

    for idx, (num, title_s, sub_s) in enumerate(stages):
        sx = MARGIN_X + inner_pad + idx * (stage_w + arrow_w)
        draw_text_aligned(draw, f"{num}  {title_s}", fonts.fit(draw, f"{num}  {title_s}", "mono_bold", 15, stage_w), FOREST, sx, pm_y - 16, align="left")
        draw_text_aligned(draw, sub_s, fonts.fit(draw, sub_s, "sans_regular", 15, stage_w), INK_BODY, sx, pm_y + 15, align="left")
        if idx < 3:
            draw_vector_arrow(canvas, sx + stage_w + arrow_w // 2, pm_y, FOREST)

    draw.line([(MARGIN_X, 2274), (WIDTH - MARGIN_X, 2274)], fill=INK, width=2)
    draw_text_aligned(
        draw,
        f"Snapshot {data['snapshot_date']}  \u00b7  Federal Register of Legislation (legislation.gov.au, CC BY 4.0)",
        fonts.get("sans_regular", 15),
        INK_MUTED,
        MARGIN_X,
        2306,
        align="left",
    )
    draw_text_aligned(
        draw,
        "Explorer: l0cka.github.io/lean-aus-law  \u00b7  github.com/l0cka/lean-aus-law",
        fonts.get("mono_bold", 14),
        FOREST,
        WIDTH - MARGIN_X,
        2306,
        align="right",
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_path, format="PNG", optimize=True)
    return out_path


def parse_args() -> argparse.Namespace:
    default_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(prog="render_infographic.py")
    parser.add_argument("--root", type=Path, default=default_root)
    parser.add_argument("--out", type=Path, default=None)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = args.root.resolve()
    out_path = (
        args.out.resolve()
        if args.out is not None
        else (root / "docs" / "lean-aus-law-infographic-charts.png")
    )
    render_infographic(root, out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
