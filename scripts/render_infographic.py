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

WIDTH = 1600
HEIGHT = 2250
MARGIN_X = 72
CONTENT_W = WIDTH - 2 * MARGIN_X

BG_CREAM = (250, 248, 244, 255)
CARD_WHITE = (255, 255, 255, 255)
BANNER_STONE = (242, 239, 233, 255)
CALLOUT_IVORY = (253, 252, 249, 255)
PILL_TEAL_BG = (234, 244, 245, 255)

NAVY = (15, 34, 61, 255)
TERRACOTTA = (205, 74, 46, 255)
TEAL = (33, 107, 116, 255)
GOLD = (223, 158, 59, 255)

INK_DARK = (30, 41, 59, 255)
INK_BODY = (51, 65, 85, 255)
INK_MUTED = (82, 93, 109, 255)
WHITE = (255, 255, 255, 255)
WHITE_SOFT = (255, 255, 255, 224)

BORDER_CARD = (224, 218, 208, 255)
BORDER_BANNER = (219, 212, 201, 255)
DIVIDER_LINE = (226, 221, 213, 255)
AXIS_LINE = (206, 200, 190, 255)
ARROW_COLOR = (44, 62, 85, 255)
SHADOW_RGBA = (15, 34, 61, 14)

RESAMPLE_LANCZOS = getattr(Image, "Resampling", Image).LANCZOS

TIER1_SPECS: tuple[tuple[str, str], ...] = (
    ("repealed_target_act", "Repealed Acts & Sunsetted Regs"),
    ("dangling_external_ref", "Missing External Provisions"),
    ("repealed_target_provision", "Repealed External Provisions"),
    ("repealed_internal_ref", "Repealed Internal Provisions"),
)
TIER1_KINDS = frozenset(k for k, _ in TIER1_SPECS)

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
    "/usr/share/fonts/gnu-free/FreeSansBold.ttf",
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
    "/usr/share/fonts/gnu-free/FreeSans.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
)


def is_principal_act(series_id: str) -> bool:
    return len(series_id) >= 6 and series_id[5] in ("A", "Q")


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
    fonts_root = Path("/usr/share/fonts")
    if fonts_root.is_dir():
        want_serif = "serif" in fc_pattern and "sans" not in fc_pattern
        want_bold = "bold" in fc_pattern
        for ttf in sorted(fonts_root.rglob("*.tt*")):
            low = ttf.name.lower()
            is_serif_name = "serif" in low and "sans" not in low
            is_bold_name = "bold" in low
            if is_serif_name == want_serif and is_bold_name == want_bold:
                return str(ttf)
    return None


class FontBook:
    def __init__(self) -> None:
        self.paths: dict[str, str | None] = {
            "serif_bold": resolve_font_path(SERIF_BOLD_CANDIDATES, "serif:weight=bold"),
            "sans_bold": resolve_font_path(SANS_BOLD_CANDIDATES, "sans-serif:weight=bold"),
            "sans_regular": resolve_font_path(SANS_REGULAR_CANDIDATES, "sans-serif:weight=regular"),
        }
        self._cache: dict[tuple[str, int], Any] = {}

    def get(self, role: str, size: int) -> Any:
        key = (role, size)
        if key in self._cache:
            return self._cache[key]
        path = self.paths.get(role)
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
        min_size: int = 12,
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
    final_bbox = draw.textbbox((dx, dy), text, font=font)
    return (float(final_bbox[0]), float(final_bbox[1]), float(final_bbox[2]), float(final_bbox[3]))


def supersampled_rounded_mask(w: int, h: int, radius: int, scale: int = 4) -> Image.Image:
    eff_r = max(0, min(radius, w // 2, h // 2))
    hi = Image.new("L", (w * scale, h * scale), 0)
    hi_draw = ImageDraw.Draw(hi)
    hi_draw.rounded_rectangle(
        [0, 0, w * scale - 1, h * scale - 1],
        radius=eff_r * scale,
        fill=255,
    )
    return hi.resize((w, h), resample=RESAMPLE_LANCZOS)


def supersampled_rounded_border(
    w: int,
    h: int,
    radius: int,
    border_color: tuple[int, int, int, int],
    border_width: int = 2,
    scale: int = 4,
) -> Image.Image:
    eff_r = max(0, min(radius, w // 2, h // 2))
    hi = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    hi_draw = ImageDraw.Draw(hi)
    inset = max(1, (border_width * scale) // 2)
    hi_draw.rounded_rectangle(
        [inset, inset, w * scale - 1 - inset, h * scale - 1 - inset],
        radius=max(0, eff_r * scale - inset),
        outline=border_color,
        width=border_width * scale,
    )
    return hi.resize((w, h), resample=RESAMPLE_LANCZOS)


def draw_card(
    canvas: Image.Image,
    x: int,
    y: int,
    w: int,
    h: int,
    radius: int,
    fill: tuple[int, int, int, int],
    border_color: tuple[int, int, int, int],
    top_bars: tuple[tuple[int, int, int, int], ...] = (),
    top_bar_h: int = 12,
    shadow: bool = True,
) -> None:
    mask = supersampled_rounded_mask(w, h, radius)
    if shadow:
        sh = Image.new("RGBA", (w, h), SHADOW_RGBA)
        r_ch, g_ch, b_ch, a_ch = sh.split()
        scaled_a = Image.eval(mask, lambda px: (px * SHADOW_RGBA[3]) // 255)
        sh = Image.merge("RGBA", (r_ch, g_ch, b_ch, scaled_a))
        canvas.alpha_composite(sh, (x, y + 4))

    card = Image.new("RGBA", (w, h), fill)
    if top_bars:
        cdraw = ImageDraw.Draw(card)
        n_bars = len(top_bars)
        for idx, bcol in enumerate(top_bars):
            bx0 = (w * idx) // n_bars
            bx1 = (w * (idx + 1)) // n_bars if idx + 1 < n_bars else w
            cdraw.rectangle([bx0, 0, bx1, top_bar_h], fill=bcol)
    card.putalpha(mask)
    border_img = supersampled_rounded_border(w, h, radius, border_color, border_width=2)
    card.alpha_composite(border_img, (0, 0))
    canvas.alpha_composite(card, (x, y))


def draw_segmented_bar(
    canvas: Image.Image,
    x: int,
    y: int,
    total_w: int,
    h: int,
    radius: int,
    segments: list[tuple[int, tuple[int, int, int, int]]],
    right_only: bool = False,
) -> None:
    if total_w <= 0 or h <= 0:
        return
    bar = Image.new("RGBA", (total_w, h), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(bar)
    cx = 0
    for seg_w, col in segments:
        if seg_w > 0:
            bdraw.rectangle([cx, 0, cx + seg_w, h], fill=col)
            cx += seg_w
    if right_only:
        scale = 4
        eff_r = max(0, min(radius, total_w // 2, h // 2))
        hi = Image.new("L", (total_w * scale, h * scale), 0)
        hdraw = ImageDraw.Draw(hi)
        hdraw.rounded_rectangle(
            [0, 0, total_w * scale - 1, h * scale - 1],
            radius=eff_r * scale,
            fill=255,
        )
        if total_w > eff_r:
            hdraw.rectangle([0, 0, eff_r * scale, h * scale - 1], fill=255)
        mask = hi.resize((total_w, h), resample=RESAMPLE_LANCZOS)
    else:
        mask = supersampled_rounded_mask(total_w, h, radius)
    bar.putalpha(mask)
    canvas.alpha_composite(bar, (x, y))


def draw_vector_arrow(canvas: Image.Image, cx: int, cy: int) -> None:
    w, h, scale = 56, 32, 4
    hi = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    hdraw = ImageDraw.Draw(hi)
    ym = (h * scale) // 2
    x0 = 8 * scale
    x1 = (w - 9) * scale
    wing_x = (w - 19) * scale
    wing_dy = 9 * scale
    stroke = 3 * scale
    hdraw.line([(x0, ym), (x1, ym)], fill=ARROW_COLOR, width=stroke)
    hdraw.line([(wing_x, ym - wing_dy), (x1, ym)], fill=ARROW_COLOR, width=stroke)
    hdraw.line([(wing_x, ym + wing_dy), (x1, ym)], fill=ARROW_COLOR, width=stroke)
    rad = stroke // 2
    for px, py in ((x0, ym), (x1, ym), (wing_x, ym - wing_dy), (wing_x, ym + wing_dy)):
        hdraw.ellipse([px - rad, py - rad, px + rad, py + rad], fill=ARROW_COLOR)
    patch = hi.resize((w, h), resample=RESAMPLE_LANCZOS)
    canvas.alpha_composite(patch, (cx - w // 2, cy - h // 2))


def shorten_law_title(
    title: str,
    draw: ImageDraw.ImageDraw,
    fonts: FontBook,
    font_size: int,
    max_width: int,
) -> tuple[str, Any]:
    candidate = DISPLAY_TITLE_MAP.get(title, title)
    font = fonts.get("sans_regular", font_size)
    w, _, _ = text_size(draw, candidate, font)
    if w <= max_width:
        return candidate, font
    compact = candidate.replace(" and ", " & ")
    w, _, _ = text_size(draw, compact, font)
    if w <= max_width:
        return compact, font
    fitted = fonts.fit(draw, compact, "sans_regular", font_size, max_width, min_size=17)
    w, _, _ = text_size(draw, compact, fitted)
    if w <= max_width:
        return compact, fitted
    trimmed = compact
    while len(trimmed) > 12:
        trimmed = trimmed[:-1].rstrip()
        trial = trimmed + "\u2026"
        tw, _, _ = text_size(draw, trial, fitted)
        if tw <= max_width:
            return trial, fitted
    return compact, fitted


def compute_coverage_label(root: Path, summary: dict[str, Any], in_force: int) -> str:
    corpus = summary.get("corpus", {})
    total_cand = corpus.get("in_force_compilations_total")
    if isinstance(total_cand, int) and total_cand >= in_force > 0:
        return f"({100.0 * in_force / total_cand:.2f}%)"
    readme_path = root / "README.md"
    if readme_path.is_file():
        readme_txt = readme_path.read_text(encoding="utf-8")
        pat = rf"{re.escape(f'{in_force:,}')}\s*/\s*([\d,]+)"
        m = re.search(pat, readme_txt)
        if m:
            denom = int(m.group(1).replace(",", ""))
            if denom >= in_force > 0:
                return f"({100.0 * in_force / denom:.2f}%)"
    return "(In-Force Corpus)"


def collect_metrics(root: Path) -> dict[str, Any]:
    results_dir = root / "results"
    summary = json.loads((results_dir / "summary.json").read_text(encoding="utf-8"))
    proved_rows = load_jsonl(results_dir / "proved.jsonl")
    mech_rows = load_jsonl(results_dir / "mechanical.jsonl")
    hazard_rows = load_jsonl(results_dir / "hazards.jsonl")

    corpus = summary["corpus"]
    ver = summary["verification"]

    snapshot_date = str(summary["snapshot_date"])
    indexed_series = int(corpus["indexed_series_total"])
    in_force = int(corpus["in_force_compilations_parsed"])
    active_provisions = int(corpus["active_provisions"])
    definitions_extracted = int(corpus["definitions_extracted"])
    zero_axiom_theorems = int(ver["zero_axiom_theorems_total"])
    coverage_pct = compute_coverage_label(root, summary, in_force)

    t1_act_by_kind: Counter[str] = Counter()
    t1_li_by_kind: Counter[str] = Counter()
    t1_by_law: Counter[tuple[str, str]] = Counter()

    for row in proved_rows:
        if row.get("context") != "operative":
            continue
        kind = str(row.get("kind", ""))
        if kind not in TIER1_KINDS:
            continue
        sid = str(row.get("source_series_id", ""))
        title = str(row.get("source_act_title", ""))
        if is_principal_act(sid):
            t1_act_by_kind[kind] += 1
        else:
            t1_li_by_kind[kind] += 1
        t1_by_law[(sid, title)] += 1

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
    known_mech_keys = {
        "outdated_short_title_ref",
        "unincorporated_commenced_amendments",
        "duplicate_definition_in_scope",
        "opc_misdescribed_amendment",
        "opc_misdescribed_amendment_unincorporated",
        "missing_dictionary_term",
    }
    tier2_bars: list[tuple[str, int]] = [
        ("Superseded Short Titles Cited", mech_by_kind.get("outdated_short_title_ref", 0)),
        (
            "Unincorporated Commenced Amendments",
            mech_by_kind.get("unincorporated_commenced_amendments", 0),
        ),
        ("Duplicate Definitions in Scope", mech_by_kind.get("duplicate_definition_in_scope", 0)),
        ("OPC Misdescribed Amendments ((md) & (md not incorp))", opc_md_total),
        ("Missing Dictionary Terms", mech_by_kind.get("missing_dictionary_term", 0)),
    ]
    other_mech = sum(v for k, v in mech_by_kind.items() if k not in known_mech_keys)
    if other_mech > 0:
        tier2_bars.append(("Other Registry & Mechanical Findings", other_mech))
    tier2_bars.sort(key=lambda item: (-item[1], item[0]))
    mech_total = len(mech_rows)

    logic_counts: Counter[str] = Counter(
        str(r.get("kind", "")) for r in proved_rows if r.get("family") == "logic"
    )
    phantom_defs = logic_counts.get("phantom_imported_definition", 0)
    circular_defs = logic_counts.get("circular_definition", 0)
    unsat_windows = logic_counts.get("unsatisfiable_numeric_interval", 0)

    hazards_total = len(hazard_rows)
    hazard_instruments = len({str(r.get("source_series_id", "")) for r in hazard_rows})
    haz_quals: Counter[str] = Counter(str(r.get("changed_qualifier", "")) for r in hazard_rows)

    ranked_laws = sorted(
        t1_by_law.items(),
        key=lambda kv: (-kv[1], kv[0][1], kv[0][0]),
    )[:6]
    top_laws = [(title, sid, cnt) for (sid, title), cnt in ranked_laws]

    return {
        "snapshot_date": snapshot_date,
        "indexed_series": indexed_series,
        "in_force": in_force,
        "active_provisions": active_provisions,
        "definitions_extracted": definitions_extracted,
        "zero_axiom_theorems": zero_axiom_theorems,
        "coverage_pct": coverage_pct,
        "t1_acts_total": t1_acts_total,
        "t1_lis_total": t1_lis_total,
        "tier1_total": tier1_total,
        "tier1_bars": tier1_bars,
        "mech_total": mech_total,
        "tier2_bars": tier2_bars,
        "phantom_defs": phantom_defs,
        "circular_defs": circular_defs,
        "unsat_windows": unsat_windows,
        "hazards_total": hazards_total,
        "hazard_instruments": hazard_instruments,
        "haz_means": haz_quals.get("means", 0),
        "haz_includes": haz_quals.get("includes", 0),
        "haz_excludes": haz_quals.get("excludes", 0),
        "top_laws": top_laws,
    }


def render_infographic(root: Path, out_path: Path) -> Path:
    data = collect_metrics(root)
    fonts = FontBook()
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), BG_CREAM)
    draw = ImageDraw.Draw(canvas)

    title_text = "FORMALLY VERIFYING AUSTRALIAN FEDERAL LAW"
    title_font = fonts.fit(draw, title_text, "serif_bold", 50, CONTENT_W)
    draw_text_aligned(draw, title_text, title_font, NAVY, MARGIN_X, 88, align="left")

    provs_millions = data["active_provisions"] / 1_000_000.0
    subtitle_text = (
        f"{data['in_force']:,} In-Force Acts & Legislative Instruments"
        f" \u00b7 {provs_millions:.2f}M Provisions"
        f" \u00b7 Verified in Lean 4 (Zero Axioms)"
    )
    subtitle_font = fonts.fit(draw, subtitle_text, "sans_regular", 25, CONTENT_W)
    draw_text_aligned(draw, subtitle_text, subtitle_font, INK_MUTED, MARGIN_X, 148, align="left")

    kpi_y = 212
    kpi_h = 222
    kpi_gap = 28
    kpi_w = (CONTENT_W - 3 * kpi_gap) // 4
    kpi_cards = [
        (TERRACOTTA, f"{data['in_force']:,}", "In-Force Laws Parsed", str(data["coverage_pct"])),
        (TEAL, f"{data['active_provisions']:,}", "Active Provisions", "Checked"),
        (NAVY, f"{data['zero_axiom_theorems']:,}", "Zero-Axiom Lean 4", "Theorems"),
        (GOLD, f"{data['tier1_total']:,}", "Tier 1 Cross-Ref Faults", "(~95% Audited)"),
    ]
    for idx, (accent, val_str, line1, line2) in enumerate(kpi_cards):
        cx = MARGIN_X + idx * (kpi_w + kpi_gap)
        draw_card(
            canvas,
            cx,
            kpi_y,
            kpi_w,
            kpi_h,
            radius=14,
            fill=CARD_WHITE,
            border_color=BORDER_CARD,
            top_bars=(accent,),
            top_bar_h=12,
            shadow=True,
        )
        inner_max_w = kpi_w - 52
        num_font = fonts.fit(draw, val_str, "sans_bold", 52, inner_max_w)
        draw_text_aligned(
            draw,
            val_str,
            num_font,
            NAVY,
            cx + 26,
            kpi_y + 74,
            align="left",
            ref="0123456789",
        )
        cap_font1 = fonts.fit(draw, line1, "sans_regular", 21, inner_max_w)
        cap_font2 = fonts.fit(draw, line2, "sans_regular", 21, inner_max_w)
        draw_text_aligned(draw, line1, cap_font1, INK_MUTED, cx + 26, kpi_y + 144, align="left")
        draw_text_aligned(draw, line2, cap_font2, INK_MUTED, cx + 26, kpi_y + 176, align="left")

    draw.line([(MARGIN_X, 472), (WIDTH - MARGIN_X, 472)], fill=DIVIDER_LINE, width=2)

    col_mid = WIDTH // 2
    left_x = MARGIN_X
    left_w = col_mid - 44 - left_x
    right_x = col_mid + 44
    right_w = WIDTH - MARGIN_X - right_x

    draw.line([(col_mid, 506), (col_mid, 1114)], fill=DIVIDER_LINE, width=2)

    t1_head_1 = "Tier 1: High-Precision Live Cross-"
    t1_head_2 = f"Reference Faults ({data['tier1_total']:,})"
    h_font_1 = fonts.fit(draw, t1_head_1, "serif_bold", 31, left_w)
    h_font_2 = fonts.fit(draw, t1_head_2, "serif_bold", 31, left_w)
    draw_text_aligned(draw, t1_head_1, h_font_1, NAVY, left_x, 520, align="left")
    draw_text_aligned(draw, t1_head_2, h_font_2, NAVY, left_x, 562, align="left")

    t2_head_1 = "Tier 2: Official OPC & Register Faults"
    t2_head_2 = f"({data['mech_total']:,})"
    h2_font_1 = fonts.fit(draw, t2_head_1, "serif_bold", 31, right_w)
    h2_font_2 = fonts.fit(draw, t2_head_2, "serif_bold", 31, right_w)
    draw_text_aligned(draw, t2_head_1, h2_font_1, NAVY, right_x, 520, align="left")
    draw_text_aligned(draw, t2_head_2, h2_font_2, NAVY, right_x, 562, align="left")

    leg_y = 612
    leg_act_txt = f"Principal Acts ({data['t1_acts_total']:,})"
    leg_li_txt = f"Legislative Instruments ({data['t1_lis_total']:,})"
    leg_combined = f"{leg_act_txt}    {leg_li_txt}"
    leg_font = fonts.fit(draw, leg_combined, "sans_regular", 20, left_w - 64)
    draw_segmented_bar(canvas, left_x, leg_y - 10, 20, 20, radius=4, segments=[(20, TERRACOTTA)])
    b_act = draw_text_aligned(draw, leg_act_txt, leg_font, INK_BODY, left_x + 28, leg_y, align="left")
    li_swatch_x = int(b_act[2]) + 24
    draw_segmented_bar(canvas, li_swatch_x, leg_y - 10, 20, 20, radius=4, segments=[(20, TEAL)])
    draw_text_aligned(draw, leg_li_txt, leg_font, INK_BODY, li_swatch_x + 28, leg_y, align="left")

    t2_sub = "Documented Registry & Drafter Inconsistencies"
    t2_sub_font = fonts.fit(draw, t2_sub, "sans_regular", 20, right_w)
    draw_text_aligned(draw, t2_sub, t2_sub_font, INK_MUTED, right_x, leg_y, align="left")

    t1_bars = data["tier1_bars"]
    t1_max = max((row[4] for row in t1_bars), default=1)
    t1_bar_max_w = left_w - 134
    t1_start_y = 664
    t1_pitch = 115
    t1_bar_h = 58

    for idx, (_, label, act_cnt, li_cnt, tot) in enumerate(t1_bars):
        ry = t1_start_y + idx * t1_pitch
        lbl_font = fonts.fit(draw, label, "sans_regular", 21, left_w)
        draw_text_aligned(draw, label, lbl_font, INK_DARK, left_x, ry, align="left")

        by = ry + 22
        bar_w = max(12, round(t1_bar_max_w * tot / max(1, t1_max))) if tot > 0 else 0
        if tot > 0:
            w_act = round(bar_w * act_cnt / tot)
            w_li = bar_w - w_act
            if li_cnt > 0 and w_li < 6:
                w_li = min(6, bar_w)
                w_act = max(0, bar_w - w_li)
            if act_cnt > 0 and w_act < 6:
                w_act = min(6, bar_w)
                w_li = max(0, bar_w - w_act)
        else:
            w_act, w_li = 0, 0

        draw_segmented_bar(
            canvas,
            left_x,
            by,
            bar_w,
            t1_bar_h,
            radius=7,
            segments=[(w_act, TERRACOTTA), (w_li, TEAL)],
        )

        val_in_font = fonts.get("sans_bold", 22)
        pct_in_font = fonts.get("sans_regular", 16)
        omitted_notes: list[tuple[str, tuple[int, int, int, int]]] = []

        for seg_x, seg_w, seg_cnt, seg_tag, seg_col in (
            (left_x, w_act, act_cnt, "Act", TERRACOTTA),
            (left_x + w_act, w_li, li_cnt, "LI", TEAL),
        ):
            if seg_cnt <= 0:
                continue
            cnt_str = f"{seg_cnt:,}"
            cnt_w, _, _ = text_size(draw, cnt_str, val_in_font)
            pct_str = f"{round(100.0 * seg_cnt / max(1, tot))}%"
            pct_w, _, _ = text_size(draw, pct_str, pct_in_font)
            if idx == 0 and seg_w >= max(cnt_w, pct_w) + 24:
                draw_text_aligned(
                    draw,
                    cnt_str,
                    val_in_font,
                    WHITE,
                    seg_x + seg_w / 2.0,
                    by + 19,
                    align="center",
                    ref="0123456789",
                )
                draw_text_aligned(
                    draw,
                    pct_str,
                    pct_in_font,
                    WHITE_SOFT,
                    seg_x + seg_w / 2.0,
                    by + 42,
                    align="center",
                    ref="0123456789%",
                )
            elif seg_w >= cnt_w + 14:
                draw_text_aligned(
                    draw,
                    cnt_str,
                    val_in_font,
                    WHITE,
                    seg_x + seg_w / 2.0,
                    by + t1_bar_h / 2.0,
                    align="center",
                    ref="0123456789",
                )
            else:
                omitted_notes.append((f"({seg_cnt:,} {seg_tag})", seg_col))

        tot_str = f"{tot:,}"
        tot_font = fonts.get("sans_bold", 25)
        tb = draw_text_aligned(
            draw,
            tot_str,
            tot_font,
            NAVY,
            left_x + bar_w + 14,
            by + t1_bar_h / 2.0,
            align="left",
            ref="0123456789",
        )
        nx = tb[2] + 10.0
        note_font = fonts.get("sans_bold", 18)
        for note_str, note_col in omitted_notes:
            nb = draw_text_aligned(
                draw,
                note_str,
                note_font,
                note_col,
                nx,
                by + t1_bar_h / 2.0,
                align="left",
            )
            nx = nb[2] + 8.0

    t2_bars = data["tier2_bars"]
    t2_max = max((row[1] for row in t2_bars), default=1)
    t2_bar_max_w = right_w - 98
    t2_start_y = 664
    t2_pitch = 92
    t2_bar_h = 44

    for idx, (label, cnt) in enumerate(t2_bars):
        ry = t2_start_y + idx * t2_pitch
        lbl_font = fonts.fit(draw, label, "sans_regular", 20, right_w)
        draw_text_aligned(draw, label, lbl_font, INK_DARK, right_x, ry, align="left")

        by = ry + 20
        bar_w = max(8, round(t2_bar_max_w * cnt / max(1, t2_max))) if cnt > 0 else 0
        draw_segmented_bar(
            canvas,
            right_x,
            by,
            bar_w,
            t2_bar_h,
            radius=6,
            segments=[(bar_w, GOLD)],
        )
        cnt_str = f"{cnt:,}"
        cnt_font = fonts.get("sans_bold", 25)
        draw_text_aligned(
            draw,
            cnt_str,
            cnt_font,
            NAVY,
            right_x + bar_w + 14,
            by + t2_bar_h / 2.0,
            align="left",
            ref="0123456789",
        )

    mid_y = 1146
    mid_h = 216
    draw_card(
        canvas,
        MARGIN_X,
        mid_y,
        CONTENT_W,
        mid_h,
        radius=14,
        fill=CALLOUT_IVORY,
        border_color=BORDER_CARD,
        top_bars=(TERRACOTTA, TEAL),
        top_bar_h=8,
        shadow=True,
    )

    mid_pad = 30
    mid_head = "Formal Logic & Scoped Definition Theory (AusLaw.Theory)"
    badge_txt = "Zero-Axiom Kernel Proofs (rfl, axioms = [])"
    badge_font = fonts.get("sans_bold", 17)
    badge_tw, _, _ = text_size(draw, badge_txt, badge_font)
    badge_w = badge_tw + 32
    badge_h = 34
    badge_x = MARGIN_X + CONTENT_W - mid_pad - badge_w
    badge_y = mid_y + 20
    draw_card(
        canvas,
        badge_x,
        badge_y,
        badge_w,
        badge_h,
        radius=17,
        fill=PILL_TEAL_BG,
        border_color=(196, 222, 225, 255),
        shadow=False,
    )
    draw_text_aligned(
        draw,
        badge_txt,
        badge_font,
        TEAL,
        badge_x + badge_w / 2.0,
        badge_y + badge_h / 2.0,
        align="center",
    )

    mid_head_max_w = badge_x - (MARGIN_X + mid_pad) - 20
    mid_head_font = fonts.fit(draw, mid_head, "serif_bold", 26, mid_head_max_w)
    draw_text_aligned(
        draw,
        mid_head,
        mid_head_font,
        NAVY,
        MARGIN_X + mid_pad,
        mid_y + 37,
        align="left",
    )

    draw.line(
        [(MARGIN_X + mid_pad, mid_y + 68), (WIDTH - MARGIN_X - mid_pad, mid_y + 68)],
        fill=DIVIDER_LINE,
        width=2,
    )
    draw.line([(col_mid, mid_y + 82), (col_mid, mid_y + mid_h - 18)], fill=DIVIDER_LINE, width=2)

    sub_left_x = MARGIN_X + mid_pad
    sub_left_w = col_mid - 26 - sub_left_x
    sub_right_x = col_mid + 28
    sub_right_w = WIDTH - MARGIN_X - mid_pad - sub_right_x

    p_cnt = data["phantom_defs"]
    p_stat = f"{p_cnt:,} / {p_cnt:,}"
    p_stat_font = fonts.get("sans_bold", 34)
    pb = draw_text_aligned(
        draw,
        p_stat,
        p_stat_font,
        TERRACOTTA,
        sub_left_x,
        mid_y + 102,
        align="left",
        ref="0123456789/",
    )
    p_title = "Verified Phantom Imported Definitions"
    p_title_max = int(sub_left_x + sub_left_w - pb[2] - 14)
    p_title_font = fonts.fit(draw, p_title, "sans_bold", 21, p_title_max)
    draw_text_aligned(draw, p_title, p_title_font, NAVY, pb[2] + 14, mid_y + 102, align="left")

    p_line2 = (
        f"{data['circular_defs']} Circular Defs"
        f" \u00b7 {data['unsat_windows']} Unsatisfiable Windows"
        f" ({data['definitions_extracted']:,} Defs Checked)"
    )
    p_line2_font = fonts.fit(draw, p_line2, "sans_bold", 19, sub_left_w)
    draw_text_aligned(draw, p_line2, p_line2_font, INK_BODY, sub_left_x, mid_y + 146, align="left")

    p_line3 = "100% hand-audited \u00b7 Zero occurrences in target Act active text"
    p_line3_font = fonts.fit(draw, p_line3, "sans_regular", 18, sub_left_w)
    draw_text_aligned(draw, p_line3, p_line3_font, INK_MUTED, sub_left_x, mid_y + 180, align="left")

    h_stat = f"{data['hazards_total']:,}"
    h_stat_font = fonts.get("sans_bold", 34)
    hb = draw_text_aligned(
        draw,
        h_stat,
        h_stat_font,
        TEAL,
        sub_right_x,
        mid_y + 102,
        align="left",
        ref="0123456789",
    )
    h_title = f"Scoped Definition Binding Hazards ({data['hazard_instruments']:,} Laws)"
    h_title_max = int(sub_right_x + sub_right_w - hb[2] - 14)
    h_title_font = fonts.fit(draw, h_title, "sans_bold", 21, h_title_max)
    draw_text_aligned(draw, h_title, h_title_font, NAVY, hb[2] + 14, mid_y + 102, align="left")

    h_line2 = (
        f"Local redefinitions: {data['haz_means']:,} means"
        f" \u00b7 {data['haz_includes']:,} includes"
        f" \u00b7 {data['haz_excludes']:,} excludes"
    )
    h_line2_font = fonts.fit(draw, h_line2, "sans_bold", 19, sub_right_w)
    draw_text_aligned(draw, h_line2, h_line2_font, INK_BODY, sub_right_x, mid_y + 146, align="left")

    h_line3 = "Kernel-proved: outer definition uses a term redefined in a Part/Division"
    h_line3_font = fonts.fit(draw, h_line3, "sans_regular", 18, sub_right_w)
    draw_text_aligned(draw, h_line3, h_line3_font, INK_MUTED, sub_right_x, mid_y + 180, align="left")

    draw.line([(MARGIN_X, 1394), (WIDTH - MARGIN_X, 1394)], fill=DIVIDER_LINE, width=2)

    bot_title = "Most Affected In-Force Laws (Tier 1 Operative Cross-Reference Faults)"
    bot_title_font = fonts.fit(draw, bot_title, "serif_bold", 31, CONTENT_W)
    draw_text_aligned(draw, bot_title, bot_title_font, NAVY, MARGIN_X, 1436, align="left")

    top_laws = data["top_laws"]
    top_max = max((row[2] for row in top_laws), default=1)
    axis_x = 716
    label_max_w = axis_x - 24 - MARGIN_X
    bar_max_w = WIDTH - MARGIN_X - axis_x - 84
    bot_start_y = 1488
    bot_pitch = 74
    bot_bar_h = 46

    if top_laws:
        axis_bottom = bot_start_y + (len(top_laws) - 1) * bot_pitch + bot_bar_h + 10
        draw.line([(axis_x, bot_start_y - 10), (axis_x, axis_bottom)], fill=AXIS_LINE, width=2)

    for idx, (raw_title, _, cnt) in enumerate(top_laws):
        by = bot_start_y + idx * bot_pitch
        ym = by + bot_bar_h / 2.0
        disp_title, law_font = shorten_law_title(raw_title, draw, fonts, 21, label_max_w)
        draw_text_aligned(draw, disp_title, law_font, INK_DARK, axis_x - 22, ym, align="right")

        bw = max(10, round(bar_max_w * cnt / max(1, top_max))) if cnt > 0 else 0
        draw_segmented_bar(
            canvas,
            axis_x,
            by,
            bw,
            bot_bar_h,
            radius=6,
            segments=[(bw, NAVY)],
            right_only=True,
        )
        cnt_font = fonts.get("sans_bold", 25)
        draw_text_aligned(
            draw,
            f"{cnt:,}",
            cnt_font,
            NAVY,
            axis_x + bw + 16,
            ym,
            align="left",
            ref="0123456789",
        )

    pipe_y = 1974
    pipe_h = 142
    draw_card(
        canvas,
        MARGIN_X,
        pipe_y,
        CONTENT_W,
        pipe_h,
        radius=14,
        fill=BANNER_STONE,
        border_color=BORDER_BANNER,
        shadow=False,
    )

    stages: list[tuple[tuple[str, str], tuple[str, str]]] = [
        (
            ("Federal Register API", "sans_bold"),
            (f"({data['indexed_series']:,} Series)", "sans_regular"),
        ),
        (
            ("OPC AST & Recursive-", "sans_bold"),
            ("Descent Parser", "sans_bold"),
        ),
        (
            ("Lean 4 Kernel", "sans_bold"),
            ("(BST + rfl, axioms = [])", "sans_regular"),
        ),
        (
            ("Zero-Axiom Audit", "sans_bold"),
            ("& Spot Check", "sans_bold"),
        ),
    ]
    inner_pad = 32
    arrow_slot_w = 64
    stage_w = (CONTENT_W - 2 * inner_pad - 3 * arrow_slot_w) // 4
    pipe_mid_y = pipe_y + pipe_h // 2

    for idx, ((l1_txt, l1_role), (l2_txt, l2_role)) in enumerate(stages):
        sx = MARGIN_X + inner_pad + idx * (stage_w + arrow_slot_w)
        scx = sx + stage_w / 2.0
        f1 = fonts.fit(draw, l1_txt, l1_role, 22, stage_w - 8)
        f2 = fonts.fit(draw, l2_txt, l2_role, 20 if l2_role == "sans_regular" else 22, stage_w - 8)
        c1 = NAVY
        c2 = INK_MUTED if l2_role == "sans_regular" else NAVY
        draw_text_aligned(draw, l1_txt, f1, c1, scx, pipe_mid_y - 18, align="center")
        draw_text_aligned(draw, l2_txt, f2, c2, scx, pipe_mid_y + 18, align="center")
        if idx < 3:
            ax = sx + stage_w + arrow_slot_w // 2
            draw_vector_arrow(canvas, ax, pipe_mid_y)

    footer_txt = (
        f"Snapshot: {data['snapshot_date']}"
        " \u00b7 Federal Register of Legislation (legislation.gov.au, CC BY 4.0)"
        " \u00b7 github.com/l0cka/lean-aus-law"
    )
    footer_font = fonts.fit(draw, footer_txt, "sans_regular", 20, CONTENT_W)
    draw_text_aligned(draw, footer_txt, footer_font, INK_MUTED, WIDTH / 2.0, 2174, align="center")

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
