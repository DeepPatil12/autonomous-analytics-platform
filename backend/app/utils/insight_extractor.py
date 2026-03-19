"""
Insight Extractor — Deterministic (no LLM)
Pulls concrete, verifiable findings from the analysis result dict.
Returns a flat list of raw insight dicts ready for scoring.
"""

from typing import Any, Dict, List
import math


def _safe(v) -> float:
    if v is None:
        return 0.0
    try:
        f = float(v)
        return 0.0 if math.isnan(f) or math.isinf(f) else f
    except (TypeError, ValueError):
        return 0.0


def extract_insights(analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Pull structured findings from the analysis dict.
    Each insight has: type, title, value, detail, raw_score.
    """
    insights: List[Dict] = []

    overview   = analysis.get("overview", {})
    stats      = analysis.get("statistics", {})
    trends     = analysis.get("trends", {})
    anomalies  = analysis.get("anomalies", {})
    missing    = analysis.get("missing_values", {})
    correlations = analysis.get("correlations", {})
    top_cats   = analysis.get("top_categories", {})
    filename   = analysis.get("filename", "dataset")

    # ── Dataset size ────────────────────────────────────────────────────
    rows = overview.get("total_rows", 0)
    cols = overview.get("total_columns", 0)
    if rows:
        insights.append({
            "type": "overview",
            "title": "Dataset Scale",
            "value": f"{rows:,} records × {cols} columns",
            "detail": f"The dataset '{filename}' contains {rows:,} rows and {cols} columns for analysis.",
            "raw_score": min(rows / 10000, 1.0),  # normalised 0-1
        })

    # ── Missing data ─────────────────────────────────────────────────────
    missing_pct = _safe(missing.get("total_missing_percentage", 0))
    if missing_pct > 0:
        cols_missing = missing.get("columns_with_missing", {})
        worst = sorted(cols_missing.items(), key=lambda x: x[1]["percentage"], reverse=True)[:2]
        worst_str = ", ".join(f"{c} ({v['percentage']}%)" for c, v in worst) if worst else ""
        insights.append({
            "type": "data_quality",
            "title": "Data Quality",
            "value": f"{missing_pct:.1f}% missing values",
            "detail": (
                f"Data completeness is {100 - missing_pct:.1f}%. "
                + (f"Most affected columns: {worst_str}." if worst_str else "")
            ),
            "raw_score": missing_pct / 100,  # higher missing = higher importance to flag
        })

    # ── Statistical highlights ────────────────────────────────────────────
    for col, s in list(stats.items())[:5]:
        col_sum  = _safe(s.get("sum"))
        col_mean = _safe(s.get("mean"))
        col_max  = _safe(s.get("max"))
        col_min  = _safe(s.get("min"))
        skew     = _safe(s.get("skewness"))

        if col_sum > 0:
            insights.append({
                "type": "metric",
                "title": f"{col} Performance",
                "value": f"Total: {col_sum:,.0f}  |  Avg: {col_mean:,.2f}",
                "detail": (
                    f"{col} ranges from {col_min:,.2f} to {col_max:,.2f} "
                    f"with an average of {col_mean:,.2f} and total of {col_sum:,.0f}."
                ),
                "raw_score": 0.7,
            })

        if abs(skew) > 1.5:
            direction = "right-skewed (high outliers)" if skew > 0 else "left-skewed (low outliers)"
            insights.append({
                "type": "distribution",
                "title": f"{col} Distribution",
                "value": f"Skewness: {skew:.2f} ({direction})",
                "detail": f"The distribution of {col} is {direction}, suggesting outliers may be distorting the average.",
                "raw_score": min(abs(skew) / 5, 1.0),
            })

    # ── Trends ────────────────────────────────────────────────────────────
    for col, trend in list(trends.items())[:4]:
        direction = trend.get("direction", "stable")
        pct       = _safe(trend.get("pct_change", 0))
        insights.append({
            "type": "trend",
            "title": f"{col} Trend",
            "value": f"{direction.capitalize()} ({pct:+.1f}%)",
            "detail": (
                f"{col} shows a {direction} trend with a {abs(pct):.1f}% "
                f"{'increase' if pct > 0 else 'decrease'} over the analysis period."
            ),
            "raw_score": min(abs(pct) / 100, 1.0),
        })

    # ── Anomalies ─────────────────────────────────────────────────────────
    for col, anom in list(anomalies.items())[:3]:
        count = anom.get("outlier_count", 0)
        pct   = _safe(anom.get("outlier_percentage", 0))
        insights.append({
            "type": "anomaly",
            "title": f"Anomaly: {col}",
            "value": f"{count} outliers ({pct:.1f}% of records)",
            "detail": (
                f"{count} records in {col} fall outside expected bounds "
                f"[{anom.get('lower_bound', '?'):.1f} – {anom.get('upper_bound', '?'):.1f}]. "
                f"These may represent data errors or exceptional events."
            ),
            "raw_score": min(pct / 20, 1.0),
        })

    # ── Correlations ──────────────────────────────────────────────────────
    strong_corrs = correlations.get("strong_correlations", [])[:3]
    for corr in strong_corrs:
        val      = _safe(corr.get("correlation"))
        strength = corr.get("strength", "moderate")
        c1, c2   = corr.get("column_1", ""), corr.get("column_2", "")
        direction = "positive" if val > 0 else "negative"
        insights.append({
            "type": "correlation",
            "title": f"Relationship: {c1} & {c2}",
            "value": f"r = {val:.3f} ({strength} {direction})",
            "detail": (
                f"A {strength} {direction} correlation (r={val:.3f}) exists between "
                f"{c1} and {c2}. As one increases, the other tends to "
                f"{'increase' if val > 0 else 'decrease'}."
            ),
            "raw_score": abs(val),
        })

    # ── Top categories ────────────────────────────────────────────────────
    for col, counts in list(top_cats.items())[:2]:
        if not counts:
            continue
        top_item  = list(counts.items())[0]
        total_val = sum(counts.values())
        share     = (top_item[1] / total_val * 100) if total_val else 0
        insights.append({
            "type": "category",
            "title": f"Top {col}",
            "value": f"{top_item[0]} leads with {share:.1f}% share",
            "detail": (
                f"'{top_item[0]}' is the dominant {col} with {top_item[1]:,} records "
                f"({share:.1f}% of total). The top 3 categories account for most volume."
            ),
            "raw_score": share / 100,
        })

    return insights
