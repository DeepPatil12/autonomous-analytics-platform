"""
Presentation Agent
Generates a 10-slide business .pptx from analysis results + storyline.
Uses python-pptx exclusively — no external dependencies.
"""

import io
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# ── Colour constants ─────────────────────────────────────────────────────────
DARK_BG   = "070B14"   # slide background
CARD_BG   = "0D1424"   # card fill
BLUE      = "3B82F6"   # primary accent
GREEN     = "10B981"   # positive
AMBER     = "F59E0B"   # warning
ROSE      = "F43F5E"   # negative / risk
WHITE     = "F1F5F9"   # primary text
GREY      = "94A3B8"   # secondary text
DARK_GREY = "475569"   # muted text


def _hex(h: str):
    from pptx.util import Pt
    from pptx.dml.color import RGBColor
    return RGBColor.from_string(h)


def _set_bg(slide, hex_color: str):
    """Fill slide background with a solid colour."""
    from pptx.util import Emu
    from pptx.dml.color import RGBColor
    from pptx.enum.dml import MSO_THEME_COLOR
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor.from_string(hex_color)


def _add_textbox(slide, text: str, left, top, width, height,
                 font_size=18, bold=False, color=WHITE,
                 font_name="Calibri", wrap=True, align="left"):
    from pptx.util import Pt, Emu
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN

    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf    = txBox.text_frame
    tf.word_wrap = wrap
    p  = tf.paragraphs[0]
    p.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}.get(align, PP_ALIGN.LEFT)
    run = p.add_run()
    run.text = str(text)
    run.font.size  = Pt(font_size)
    run.font.bold  = bold
    run.font.name  = font_name
    run.font.color.rgb = RGBColor.from_string(color)
    return txBox


def _add_rect(slide, left, top, width, height, fill_hex: str, alpha=None):
    from pptx.util import Emu
    from pptx.dml.color import RGBColor
    shape = slide.shapes.add_shape(1, left, top, width, height)  # MSO_SHAPE_TYPE.RECTANGLE
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(fill_hex)
    shape.line.fill.background()  # no border
    return shape


def _bullet_list(slide, items: List[str], left, top, width, height,
                 font_size=14, color=GREY, bullet_color=BLUE):
    from pptx.util import Pt
    from pptx.dml.color import RGBColor

    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf    = txBox.text_frame
    tf.word_wrap = True

    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_before = Pt(4)
        run = p.add_run()
        run.text = f"▸  {item}"
        run.font.size  = Pt(font_size)
        run.font.name  = "Calibri"
        run.font.color.rgb = RGBColor.from_string(color)


# ── Slide builders ───────────────────────────────────────────────────────────

def _slide_title(prs, filename: str, date_str: str):
    """Slide 1 — Title"""
    from pptx.util import Inches, Pt, Emu
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    _set_bg(slide, DARK_BG)

    W = prs.slide_width
    H = prs.slide_height

    # Accent line
    _add_rect(slide, Inches(0), Inches(3.5), W, Emu(4), BLUE)

    _add_textbox(slide, "BUSINESS ANALYTICS REPORT",
                 Inches(0.8), Inches(1.2), W - Inches(1.6), Inches(0.6),
                 font_size=11, color=BLUE, bold=True, align="center")

    _add_textbox(slide, filename,
                 Inches(0.6), Inches(1.9), W - Inches(1.2), Inches(1.2),
                 font_size=32, bold=True, color=WHITE, align="center")

    _add_textbox(slide, f"AI-Generated Report  ·  {date_str}",
                 Inches(0.6), Inches(3.6), W - Inches(1.2), Inches(0.5),
                 font_size=13, color=GREY, align="center")

    _add_textbox(slide, "Powered by Autonomous Analytics AI Platform",
                 Inches(0.6), H - Inches(1.0), W - Inches(1.2), Inches(0.4),
                 font_size=10, color=DARK_GREY, align="center")


def _slide_overview(prs, overview: Dict, missing: Dict, filename: str):
    """Slide 2 — Dataset Overview"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "DATASET OVERVIEW", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=BLUE, bold=True)
    _add_textbox(slide, filename, Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), BLUE)

    # KPI cards
    kpis = [
        ("Total Records",   f"{overview.get('total_rows', 'N/A'):,}",            GREEN),
        ("Columns",         str(overview.get("total_columns", "N/A")),            BLUE),
        ("Duplicate Rows",  str(overview.get("duplicate_rows", 0)),               AMBER),
        ("Missing Data",    f"{missing.get('total_missing_percentage', 0):.1f}%", ROSE),
    ]

    card_w = Inches(2.2)
    card_h = Inches(1.4)
    gap    = Inches(0.25)
    start  = Inches(0.5)

    for i, (label, value, color) in enumerate(kpis):
        x = start + i * (card_w + gap)
        _add_rect(slide, x, Inches(1.7), card_w, card_h, CARD_BG)
        _add_textbox(slide, value, x + Inches(0.15), Inches(1.85),
                     card_w - Inches(0.3), Inches(0.65),
                     font_size=26, bold=True, color=color, align="center")
        _add_textbox(slide, label, x + Inches(0.15), Inches(2.55),
                     card_w - Inches(0.3), Inches(0.4),
                     font_size=11, color=GREY, align="center")

    # Numeric / categorical columns
    numeric_cols = overview.get("numeric_columns", [])[:6]
    cat_cols     = overview.get("categorical_columns", [])[:6]

    _add_textbox(slide, "Numeric Columns", Inches(0.5), Inches(3.3),
                 Inches(4.5), Inches(0.4), font_size=12, color=GREY, bold=True)
    _bullet_list(slide, numeric_cols or ["None detected"], Inches(0.5), Inches(3.7),
                 Inches(4.5), Inches(1.5), font_size=12)

    _add_textbox(slide, "Categorical Columns", Inches(5.0), Inches(3.3),
                 Inches(4.5), Inches(0.4), font_size=12, color=GREY, bold=True)
    _bullet_list(slide, cat_cols or ["None detected"], Inches(5.0), Inches(3.7),
                 Inches(4.5), Inches(1.5), font_size=12)


def _slide_kpis(prs, statistics: Dict):
    """Slide 3 — Key KPIs"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "KEY PERFORMANCE INDICATORS", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=BLUE, bold=True)
    _add_textbox(slide, "Statistical Summary", Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), BLUE)

    cols = list(statistics.keys())[:4]
    colors = [GREEN, BLUE, AMBER, ROSE]
    card_w = Inches(2.2)
    gap    = Inches(0.25)
    start  = Inches(0.5)

    for i, col in enumerate(cols):
        s   = statistics[col]
        x   = start + i * (card_w + gap)
        clr = colors[i % len(colors)]
        _add_rect(slide, x, Inches(1.7), card_w, Inches(1.8), CARD_BG)

        total = s.get("sum")
        val_str = (f"{total:,.0f}" if total and abs(total) > 100 else f"{total:.2f}") if total else "N/A"
        _add_textbox(slide, val_str, x + Inches(0.1), Inches(1.85),
                     card_w - Inches(0.2), Inches(0.65),
                     font_size=22, bold=True, color=clr, align="center")
        _add_textbox(slide, f"Total {col}", x + Inches(0.1), Inches(2.55),
                     card_w - Inches(0.2), Inches(0.35),
                     font_size=10, color=GREY, align="center")

        mean = s.get("mean")
        if mean is not None:
            _add_textbox(slide, f"Avg: {mean:,.2f}", x + Inches(0.1), Inches(2.9),
                         card_w - Inches(0.2), Inches(0.35),
                         font_size=10, color=DARK_GREY, align="center")

    # Stats table
    _add_textbox(slide, "Column", Inches(0.5), Inches(3.8),
                 Inches(2.5), Inches(0.35), font_size=11, color=GREY, bold=True)
    for j, lbl in enumerate(["Mean", "Std Dev", "Min", "Max"]):
        _add_textbox(slide, lbl, Inches(3.1 + j * 1.4), Inches(3.8),
                     Inches(1.3), Inches(0.35), font_size=11, color=GREY, bold=True)

    for r_i, col in enumerate(list(statistics.keys())[:5]):
        s  = statistics[col]
        y  = Inches(4.2 + r_i * 0.45)
        bg = CARD_BG if r_i % 2 == 0 else DARK_BG
        _add_rect(slide, Inches(0.4), y - Inches(0.04), W - Inches(0.8), Inches(0.42), bg)
        _add_textbox(slide, col,   Inches(0.5), y, Inches(2.5), Inches(0.38), font_size=11, color=WHITE)
        for j, key in enumerate(["mean", "std", "min", "max"]):
            v = s.get(key)
            v_str = f"{v:,.2f}" if v is not None else "—"
            _add_textbox(slide, v_str, Inches(3.1 + j * 1.4), y, Inches(1.3), Inches(0.38),
                         font_size=11, color=GREY)


def _slide_trends(prs, trends: Dict):
    """Slide 4 — Main Trends"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "TREND ANALYSIS", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=BLUE, bold=True)
    _add_textbox(slide, "Main Trends Detected", Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), BLUE)

    if not trends:
        _add_textbox(slide, "No significant trends detected in this dataset.",
                     Inches(0.5), Inches(2.5), W - Inches(1), Inches(1),
                     font_size=16, color=GREY, align="center")
        return

    direction_color = {"upward": GREEN, "downward": ROSE, "stable": AMBER}

    for i, (col, info) in enumerate(list(trends.items())[:5]):
        direction = info.get("direction", "stable")
        pct       = info.get("pct_change", 0) or 0
        clr       = direction_color.get(direction, GREY)
        arrow     = "▲" if direction == "upward" else ("▼" if direction == "downward" else "→")
        y         = Inches(1.7 + i * 1.0)

        _add_rect(slide, Inches(0.5), y, W - Inches(1.0), Inches(0.85), CARD_BG)
        _add_textbox(slide, col, Inches(0.7), y + Inches(0.08),
                     Inches(4.5), Inches(0.38), font_size=14, bold=True, color=WHITE)
        _add_textbox(slide, f"{arrow} {direction.capitalize()}  ({pct:+.1f}%)",
                     Inches(5.5), y + Inches(0.08), Inches(3.5), Inches(0.38),
                     font_size=14, bold=True, color=clr, align="right")
        first_avg = info.get("first_period_avg")
        last_avg  = info.get("last_period_avg")
        if first_avg is not None and last_avg is not None:
            detail = f"Period start avg: {first_avg:,.2f}  →  Period end avg: {last_avg:,.2f}"
        else:
            detail = f"{abs(pct):.1f}% change from first half to second half of dataset"
        _add_textbox(slide, detail, Inches(0.7), y + Inches(0.48),
                     W - Inches(1.4), Inches(0.3), font_size=10, color=GREY)


def _slide_issues(prs, anomalies: Dict, missing: Dict):
    """Slide 5 — Hidden Issues / Data Quality"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "HIDDEN ISSUES", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=ROSE, bold=True)
    _add_textbox(slide, "Anomalies & Data Quality Concerns", Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), ROSE)

    y = Inches(1.7)

    # Missing values section
    missing_cols = missing.get("columns_with_missing", {})
    if missing_cols:
        _add_textbox(slide, "⚠  Missing Values", Inches(0.5), y,
                     W - Inches(1), Inches(0.4), font_size=13, bold=True, color=AMBER)
        y += Inches(0.45)
        items = [f"{col}: {v['count']:,} missing ({v['percentage']:.1f}%)"
                 for col, v in list(missing_cols.items())[:4]]
        _bullet_list(slide, items, Inches(0.7), y, W - Inches(1.4), Inches(1.2),
                     font_size=12, color=GREY, bullet_color=AMBER)
        y += Inches(1.3)

    # Anomalies section
    if anomalies:
        _add_textbox(slide, "⚠  Statistical Outliers", Inches(0.5), y,
                     W - Inches(1), Inches(0.4), font_size=13, bold=True, color=ROSE)
        y += Inches(0.45)
        items = [
            f"{col}: {info['outlier_count']:,} outliers ({info['outlier_percentage']:.1f}%)  "
            f"[bounds: {info.get('lower_bound', '?'):.1f} – {info.get('upper_bound', '?'):.1f}]"
            for col, info in list(anomalies.items())[:4]
        ]
        _bullet_list(slide, items, Inches(0.7), y, W - Inches(1.4), Inches(1.5),
                     font_size=12, color=GREY, bullet_color=ROSE)
    elif not missing_cols:
        _add_textbox(slide, "✓  No significant anomalies or missing data detected.",
                     Inches(0.5), Inches(2.5), W - Inches(1), Inches(1),
                     font_size=16, color=GREEN, align="center")


def _slide_correlations(prs, correlations: Dict):
    """Slide 6 — Causes / Correlation Factors"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "RELATIONSHIP ANALYSIS", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=BLUE, bold=True)
    _add_textbox(slide, "Key Correlations & Influencing Factors", Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), BLUE)

    strong = correlations.get("strong_correlations", [])
    if not strong:
        _add_textbox(slide, "No strong correlations (|r| ≥ 0.5) detected between columns.",
                     Inches(0.5), Inches(2.5), W - Inches(1), Inches(1),
                     font_size=16, color=GREY, align="center")
        return

    for i, corr in enumerate(strong[:6]):
        y   = Inches(1.7 + i * 0.85)
        val = corr.get("correlation", 0)
        clr = GREEN if val > 0 else ROSE
        _add_rect(slide, Inches(0.5), y, W - Inches(1.0), Inches(0.75), CARD_BG)
        label = f"{corr['column_1']}  ↔  {corr['column_2']}"
        _add_textbox(slide, label, Inches(0.7), y + Inches(0.08),
                     Inches(6.0), Inches(0.35), font_size=13, bold=True, color=WHITE)
        r_text = f"r = {val:.3f}  ·  {corr.get('strength','').capitalize()}"
        _add_textbox(slide, r_text, Inches(6.8), y + Inches(0.08),
                     Inches(2.5), Inches(0.35), font_size=13, bold=True, color=clr, align="right")
        direction = "increases" if val > 0 else "decreases"
        detail = f"As {corr['column_1']} rises, {corr['column_2']} tends to {direction}"
        _add_textbox(slide, detail, Inches(0.7), y + Inches(0.44),
                     W - Inches(1.4), Inches(0.27), font_size=10, color=GREY)


def _slide_impact(prs, statistics: Dict, trends: Dict):
    """Slide 7 — Impact Assessment"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "IMPACT ASSESSMENT", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=AMBER, bold=True)
    _add_textbox(slide, "Business Impact of Key Findings", Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), AMBER)

    impact_points = []
    for col, info in list(trends.items())[:3]:
        direction = info.get("direction", "stable")
        pct       = info.get("pct_change", 0) or 0
        if direction == "upward":
            impact_points.append(f"📈 {col} is growing ({pct:+.1f}%) — positive revenue/volume signal")
        elif direction == "downward":
            impact_points.append(f"📉 {col} is declining ({pct:+.1f}%) — requires immediate attention")
        else:
            impact_points.append(f"➡ {col} is stable — monitor for emerging changes")

    for col, s in list(statistics.items())[:3]:
        mean = s.get("mean", 0) or 0
        std  = s.get("std", 0) or 0
        if std > 0 and mean > 0 and (std / mean) > 0.5:
            impact_points.append(f"⚡ High variability in {col} (CV={std/mean:.1%}) — inconsistent performance")

    _bullet_list(slide, impact_points or ["Insufficient trend data for impact assessment."],
                 Inches(0.5), Inches(1.7), W - Inches(1.0), Inches(4.0),
                 font_size=14, color=GREY)


def _slide_opportunities(prs, recommendations: Dict, top_cats: Dict):
    """Slide 8 — Growth Opportunities"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "GROWTH OPPORTUNITIES", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=GREEN, bold=True)
    _add_textbox(slide, "Identified Opportunities for Growth", Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), GREEN)

    opps = []
    if isinstance(recommendations, dict):
        opps = recommendations.get("opportunities", [])[:6]

    if not opps:
        opps = ["Analyse top-performing segments for replication opportunities",
                "Investigate correlated variables for predictive modelling",
                "Focus resources on high-frequency categories identified in data"]

    _bullet_list(slide, opps, Inches(0.5), Inches(1.7),
                 W - Inches(1.0), Inches(3.0), font_size=14, color=GREY, bullet_color=GREEN)

    # Top category highlight
    if top_cats:
        col   = list(top_cats.keys())[0]
        items = list(top_cats[col].items())[:4]
        _add_textbox(slide, f"Top {col} Segments", Inches(0.5), Inches(4.9),
                     W - Inches(1), Inches(0.4), font_size=12, color=GREEN, bold=True)
        items_str = "  |  ".join([f"{k}: {v:,}" for k, v in items])
        _add_textbox(slide, items_str, Inches(0.5), Inches(5.35),
                     W - Inches(1), Inches(0.5), font_size=12, color=GREY)


def _slide_recommendations(prs, recommendations: Dict):
    """Slide 9 — Recommendations"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "RECOMMENDATIONS", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=BLUE, bold=True)
    _add_textbox(slide, "AI-Generated Business Recommendations", Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), BLUE)

    recs = []
    if isinstance(recommendations, dict):
        recs = recommendations.get("recommendations", [])[:6]

    priority_color = {"HIGH": ROSE, "MEDIUM": AMBER, "LOW": GREEN}

    if recs and isinstance(recs[0], dict):
        for i, rec in enumerate(recs[:5]):
            y   = Inches(1.7 + i * 0.95)
            pri = rec.get("priority", "MEDIUM")
            clr = priority_color.get(pri.upper(), GREY)
            _add_rect(slide, Inches(0.5), y, W - Inches(1.0), Inches(0.85), CARD_BG)
            _add_textbox(slide, pri, Inches(0.6), y + Inches(0.08),
                         Inches(0.8), Inches(0.35), font_size=9, bold=True, color=clr)
            _add_textbox(slide, rec.get("action", ""), Inches(1.45), y + Inches(0.08),
                         W - Inches(2.0), Inches(0.35), font_size=12, bold=True, color=WHITE)
            _add_textbox(slide, rec.get("rationale", ""), Inches(1.45), y + Inches(0.48),
                         W - Inches(2.0), Inches(0.3), font_size=10, color=GREY)
    else:
        # plain text fallback
        items = [str(r) for r in recs] if recs else ["Configure LLM API key for AI-powered recommendations"]
        _bullet_list(slide, items, Inches(0.5), Inches(1.7), W - Inches(1.0), Inches(4.0), font_size=13)


def _slide_action_plan(prs, recommendations: Dict):
    """Slide 10 — Action Plan"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "ACTION PLAN", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=GREEN, bold=True)
    _add_textbox(slide, "Immediate Next Steps", Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), GREEN)

    steps = []
    if isinstance(recommendations, dict):
        steps = recommendations.get("next_steps", [])[:6]
    if not steps:
        steps = [
            "Review anomalies and outliers flagged in the analysis",
            "Address data quality issues in columns with missing values",
            "Focus on segments showing strong upward trends",
            "Monitor declining metrics and initiate root-cause analysis",
            "Share this report with relevant stakeholders",
        ]

    for i, step in enumerate(steps):
        y   = Inches(1.7 + i * 0.85)
        clr_map = [GREEN, BLUE, AMBER, GREEN, BLUE, AMBER]
        clr = clr_map[i % len(clr_map)]
        _add_rect(slide, Inches(0.5), y, W - Inches(1.0), Inches(0.75), CARD_BG)
        _add_textbox(slide, str(i + 1), Inches(0.6), y + Inches(0.12),
                     Inches(0.5), Inches(0.5), font_size=18, bold=True, color=clr, align="center")
        _add_textbox(slide, step, Inches(1.2), y + Inches(0.18),
                     W - Inches(1.8), Inches(0.5), font_size=13, color=WHITE)

    # Footer
    _add_textbox(slide, "Generated by Autonomous Analytics AI Platform",
                 Inches(0.5), Inches(6.8), W - Inches(1.0), Inches(0.3),
                 font_size=9, color=DARK_GREY, align="center")


# ── Main entry point ─────────────────────────────────────────────────────────

def generate_ppt(
    analysis: Dict[str, Any],
    storyline: Optional[Dict[str, Any]] = None,
    filename: Optional[str] = None,
) -> bytes:
    """
    Generate a 10-slide .pptx and return as bytes (for HTTP response).

    Args:
        analysis:  full analysis dict from orchestrator/data_analyst
        storyline: optional storyline dict (used for narrative context)
        filename:  original uploaded filename (for slide title)

    Returns:
        bytes: .pptx file content
    """
    try:
        from pptx import Presentation
        from pptx.util import Inches
    except ImportError:
        raise ImportError("Run: pip install python-pptx")

    prs = Presentation()
    prs.slide_width  = Inches(10)
    prs.slide_height = Inches(7.5)

    src_filename    = filename or analysis.get("filename", "Business Data")
    date_str        = datetime.now().strftime("%B %d, %Y")
    overview        = analysis.get("overview", {}) or analysis.get("summary", {})
    statistics      = analysis.get("statistics", {})
    trends          = analysis.get("trends", {})
    anomalies       = analysis.get("anomalies", {})
    missing         = analysis.get("missing_values", {})
    correlations    = analysis.get("correlations", {})
    top_cats        = analysis.get("top_categories", {})
    recommendations = analysis.get("recommendations", {})

    logger.info(f"PresentationAgent: Building 10-slide deck for '{src_filename}'")

    _slide_title(prs, src_filename, date_str)
    _slide_overview(prs, overview, missing, src_filename)
    _slide_kpis(prs, statistics)
    _slide_trends(prs, trends)
    _slide_issues(prs, anomalies, missing)
    _slide_correlations(prs, correlations)
    _slide_impact(prs, statistics, trends)
    _slide_opportunities(prs, recommendations, top_cats)
    _slide_recommendations(prs, recommendations)
    _slide_action_plan(prs, recommendations)

    buf = io.BytesIO()
    prs.save(buf)
    buf.seek(0)
    return buf.getvalue()


# ═══════════════════════════════════════════════════════════════════════════════
# DOCUMENT PPT (unstructured: PDF / DOCX / TXT)
# All functions below are NEW additions. Existing code above is untouched.
# ═══════════════════════════════════════════════════════════════════════════════

def _doc_slide_overview(prs, doc_data: Dict):
    """Slide 2 — Document Overview"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    overview = doc_data.get("document_overview", {})
    _add_textbox(slide, "DOCUMENT OVERVIEW", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=BLUE, bold=True)
    _add_textbox(slide, doc_data.get("filename", "Document"), Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), BLUE)

    kpis = [
        ("File Type",   overview.get("file_type", "DOC"),                     BLUE),
        ("Est. Words",  f"{overview.get('word_estimate', 0):,}",               GREEN),
        ("Est. Pages",  str(overview.get("page_estimate", 1)),                 AMBER),
        ("Text Chunks", str(overview.get("chunks_indexed", 0)),                ROSE),
    ]
    card_w = Inches(2.2)
    gap    = Inches(0.25)
    start  = Inches(0.5)
    for i, (label, value, color) in enumerate(kpis):
        x = start + i * (card_w + gap)
        _add_rect(slide, x, Inches(1.7), card_w, Inches(1.4), CARD_BG)
        _add_textbox(slide, value, x + Inches(0.15), Inches(1.85),
                     card_w - Inches(0.3), Inches(0.65),
                     font_size=26, bold=True, color=color, align="center")
        _add_textbox(slide, label, x + Inches(0.15), Inches(2.55),
                     card_w - Inches(0.3), Inches(0.4),
                     font_size=11, color=GREY, align="center")

    # Executive summary below cards
    summary = doc_data.get("executive_summary", "")
    if summary:
        _add_textbox(slide, "Executive Summary", Inches(0.5), Inches(3.3),
                     W - Inches(1), Inches(0.4), font_size=12, color=GREY, bold=True)
        _add_rect(slide, Inches(0.5), Inches(3.75), W - Inches(1.0), Inches(2.5), CARD_BG)
        _add_textbox(slide, summary, Inches(0.7), Inches(3.85),
                     W - Inches(1.4), Inches(2.3), font_size=13, color=WHITE, wrap=True)


def _doc_slide_executive_summary(prs, doc_data: Dict):
    """Slide 3 — Executive Summary (full)"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "EXECUTIVE SUMMARY", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=BLUE, bold=True)
    _add_textbox(slide, "What This Document Covers", Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), BLUE)

    summary = doc_data.get("executive_summary", "No summary available.")
    _add_rect(slide, Inches(0.5), Inches(1.6), W - Inches(1.0), Inches(1.6), CARD_BG)
    _add_textbox(slide, summary, Inches(0.7), Inches(1.72),
                 W - Inches(1.4), Inches(1.4), font_size=15, color=WHITE, wrap=True)

    # Key data/numbers
    numbers = doc_data.get("key_data_and_numbers", [])
    if numbers:
        _add_textbox(slide, "📊 Key Data & Figures Mentioned", Inches(0.5), Inches(3.4),
                     W - Inches(1), Inches(0.4), font_size=12, color=AMBER, bold=True)
        _bullet_list(slide, numbers[:5], Inches(0.5), Inches(3.85),
                     W - Inches(1.0), Inches(2.5), font_size=13, color=GREY, bullet_color=AMBER)
    else:
        _add_textbox(slide, "No specific numeric data identified in this document.",
                     Inches(0.5), Inches(3.7), W - Inches(1), Inches(0.5),
                     font_size=12, color=DARK_GREY)


def _doc_slide_key_themes(prs, doc_data: Dict):
    """Slide 4 — Key Themes"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "KEY THEMES", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=BLUE, bold=True)
    _add_textbox(slide, "Core Topics Identified in Document", Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), BLUE)

    themes = doc_data.get("key_themes", [])
    if not themes:
        _add_textbox(slide, "No distinct themes could be identified in this document.",
                     Inches(0.5), Inches(2.5), W - Inches(1), Inches(1),
                     font_size=16, color=GREY, align="center")
        return

    theme_colors = [BLUE, GREEN, AMBER, ROSE, BLUE]
    for i, theme in enumerate(themes[:5]):
        y   = Inches(1.7 + i * 1.0)
        clr = theme_colors[i % len(theme_colors)]
        _add_rect(slide, Inches(0.5), y, W - Inches(1.0), Inches(0.88), CARD_BG)
        _add_rect(slide, Inches(0.5), y, Inches(0.04), Inches(0.88), clr)
        _add_textbox(slide, theme.get("title", f"Theme {i+1}"),
                     Inches(0.65), y + Inches(0.08),
                     Inches(4.0), Inches(0.35), font_size=13, bold=True, color=WHITE)
        desc = theme.get("description", "")[:200]
        _add_textbox(slide, desc, Inches(0.65), y + Inches(0.46),
                     W - Inches(1.2), Inches(0.35), font_size=11, color=GREY)


def _doc_slide_main_points_1(prs, doc_data: Dict):
    """Slide 5 — Main Points (first half)"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "MAIN POINTS — PART 1", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=GREEN, bold=True)
    _add_textbox(slide, "Key Points From the Document", Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), GREEN)

    points = doc_data.get("main_points", [])
    half   = max(1, len(points) // 2)
    first_half = points[:half] if points else ["No main points extracted from document."]
    _bullet_list(slide, first_half, Inches(0.5), Inches(1.7),
                 W - Inches(1.0), Inches(5.5), font_size=14, color=GREY, bullet_color=GREEN)


def _doc_slide_main_points_2(prs, doc_data: Dict):
    """Slide 6 — Main Points (second half)"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "MAIN POINTS — PART 2", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=GREEN, bold=True)
    _add_textbox(slide, "Additional Key Points", Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), GREEN)

    points   = doc_data.get("main_points", [])
    half     = max(1, len(points) // 2)
    second_half = points[half:] if len(points) > half else ["See Part 1 for all key points."]
    _bullet_list(slide, second_half, Inches(0.5), Inches(1.7),
                 W - Inches(1.0), Inches(5.5), font_size=14, color=GREY, bullet_color=GREEN)


def _doc_slide_key_data(prs, doc_data: Dict):
    """Slide 7 — Key Data & Numbers"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "KEY DATA & NUMBERS", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=AMBER, bold=True)
    _add_textbox(slide, "Specific Figures Mentioned in Document", Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), AMBER)

    numbers = doc_data.get("key_data_and_numbers", [])
    if numbers:
        for i, item in enumerate(numbers[:6]):
            y = Inches(1.7 + i * 0.85)
            _add_rect(slide, Inches(0.5), y, W - Inches(1.0), Inches(0.75), CARD_BG)
            _add_textbox(slide, f"#{i+1}", Inches(0.6), y + Inches(0.18),
                         Inches(0.5), Inches(0.4), font_size=13, bold=True,
                         color=AMBER, align="center")
            _add_textbox(slide, item, Inches(1.2), y + Inches(0.18),
                         W - Inches(1.8), Inches(0.4), font_size=13, color=WHITE)
    else:
        _add_textbox(slide, "No specific numeric data was identified in this document.",
                     Inches(0.5), Inches(3.0), W - Inches(1), Inches(1),
                     font_size=16, color=GREY, align="center")


def _doc_slide_conclusions(prs, doc_data: Dict):
    """Slide 8 — Conclusions"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "CONCLUSIONS & FINDINGS", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=ROSE, bold=True)
    _add_textbox(slide, "What the Document Concludes", Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), ROSE)

    conclusions = doc_data.get("conclusions", [])
    if not conclusions:
        conclusions = ["No explicit conclusions were identified. Review document directly."]
    _bullet_list(slide, conclusions[:6], Inches(0.5), Inches(1.7),
                 W - Inches(1.0), Inches(4.5), font_size=14, color=GREY, bullet_color=ROSE)


def _doc_slide_recommendations(prs, doc_data: Dict):
    """Slide 9 — Recommendations"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "RECOMMENDATIONS", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=BLUE, bold=True)
    _add_textbox(slide, "Recommended Actions", Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), BLUE)

    recs = doc_data.get("recommendations", [])
    colors = [BLUE, GREEN, AMBER, ROSE, BLUE, GREEN]
    if not recs:
        recs = ["Configure LLM API key for AI-powered recommendations."]

    for i, rec in enumerate(recs[:5]):
        y   = Inches(1.7 + i * 0.95)
        clr = colors[i % len(colors)]
        _add_rect(slide, Inches(0.5), y, W - Inches(1.0), Inches(0.85), CARD_BG)
        _add_rect(slide, Inches(0.5), y, Inches(0.04), Inches(0.85), clr)
        _add_textbox(slide, rec, Inches(0.7), y + Inches(0.22),
                     W - Inches(1.3), Inches(0.5), font_size=13, color=WHITE)


def _doc_slide_action_plan(prs, doc_data: Dict):
    """Slide 10 — Action Plan"""
    from pptx.util import Inches, Pt
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, DARK_BG)
    W = prs.slide_width

    _add_textbox(slide, "ACTION PLAN", Inches(0.5), Inches(0.3),
                 W - Inches(1), Inches(0.4), font_size=11, color=GREEN, bold=True)
    _add_textbox(slide, "Immediate Next Steps", Inches(0.5), Inches(0.7),
                 W - Inches(1), Inches(0.6), font_size=22, bold=True, color=WHITE)
    _add_rect(slide, Inches(0.5), Inches(1.4), W - Inches(1), Pt(1), GREEN)

    steps = doc_data.get("next_steps", [])
    if not steps:
        steps = [
            "Review full document for additional context",
            "Share key findings with relevant stakeholders",
            "Implement recommendations identified in the document",
            "Monitor outcomes and revisit document periodically",
        ]

    for i, step in enumerate(steps[:6]):
        y   = Inches(1.7 + i * 0.85)
        clr_map = [GREEN, BLUE, AMBER, GREEN, BLUE, AMBER]
        clr = clr_map[i % len(clr_map)]
        _add_rect(slide, Inches(0.5), y, W - Inches(1.0), Inches(0.75), CARD_BG)
        _add_textbox(slide, str(i + 1), Inches(0.6), y + Inches(0.12),
                     Inches(0.5), Inches(0.5), font_size=18, bold=True, color=clr, align="center")
        _add_textbox(slide, step, Inches(1.2), y + Inches(0.18),
                     W - Inches(1.8), Inches(0.5), font_size=13, color=WHITE)

    _add_textbox(slide, "Generated by Autonomous Analytics AI Platform",
                 Inches(0.5), Inches(6.8), W - Inches(1.0), Inches(0.3),
                 font_size=9, color=DARK_GREY, align="center")


def generate_document_ppt(
    doc_data: Dict[str, Any],
    filename: Optional[str] = None,
) -> bytes:
    """
    Generate a 10-slide .pptx for an unstructured document.
    Uses the same helper functions (_add_textbox, _set_bg, etc.) as generate_ppt.

    Args:
        doc_data: output from document_insight_extractor.extract_document_insights()
        filename: original uploaded filename (for slide title)

    Returns:
        bytes: .pptx file content
    """
    try:
        from pptx import Presentation
        from pptx.util import Inches
    except ImportError:
        raise ImportError("Run: pip install python-pptx")

    prs = Presentation()
    prs.slide_width  = Inches(10)
    prs.slide_height = Inches(7.5)

    src_filename = filename or doc_data.get("filename", "Document")
    date_str     = datetime.now().strftime("%B %d, %Y")

    logger.info(f"PresentationAgent (doc): Building 10-slide deck for '{src_filename}'")

    _slide_title(prs, src_filename, date_str)           # Slide 1  — Title (reuses structured fn)
    _doc_slide_overview(prs, doc_data)                  # Slide 2  — Document Overview
    _doc_slide_executive_summary(prs, doc_data)         # Slide 3  — Executive Summary
    _doc_slide_key_themes(prs, doc_data)                # Slide 4  — Key Themes
    _doc_slide_main_points_1(prs, doc_data)             # Slide 5  — Main Points Part 1
    _doc_slide_main_points_2(prs, doc_data)             # Slide 6  — Main Points Part 2
    _doc_slide_key_data(prs, doc_data)                  # Slide 7  — Key Data & Numbers
    _doc_slide_conclusions(prs, doc_data)               # Slide 8  — Conclusions
    _doc_slide_recommendations(prs, doc_data)           # Slide 9  — Recommendations
    _doc_slide_action_plan(prs, doc_data)               # Slide 10 — Action Plan

    buf = io.BytesIO()
    prs.save(buf)
    buf.seek(0)
    return buf.getvalue()
