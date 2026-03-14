"""
Visualization Agent
Transforms analytical results into Chart.js-compatible JSON
for frontend rendering.
"""

import logging
import math
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# ─── Color Palettes ───────────────────────────────────────────────────────────

BLUE_PALETTE = ["#3B82F6", "#60A5FA", "#93C5FD", "#BFDBFE", "#DBEAFE"]
MULTI_PALETTE = [
    "#3B82F6", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6",
    "#EC4899", "#14B8A6", "#F97316", "#6366F1", "#06B6D4"
]
GRADIENT_BLUE = "rgba(59,130,246,0.8)"
GRADIENT_GREEN = "rgba(16,185,129,0.8)"
GRADIENT_PURPLE = "rgba(139,92,246,0.8)"


def _safe_num(v) -> Optional[float]:
    if v is None:
        return None
    try:
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else round(f, 4)
    except (TypeError, ValueError):
        return None


class VisualizationAgent:
    """
    Converts analysis results into chart configurations for Chart.js.
    All charts follow the Chart.js 4.x dataset format.
    """

    def prepare_charts(self, analysis: Dict[str, Any]) -> List[Dict]:
        """
        Process raw analysis dictionary and return enhanced chart configs.
        """
        raw_charts = analysis.get("charts", [])
        enhanced = []

        for chart in raw_charts:
            chart_type = chart.get("type", "bar")

            if chart_type == "heatmap":
                enhanced_chart = self._prepare_heatmap(chart)
            elif chart_type == "line":
                enhanced_chart = self._prepare_line_chart(chart)
            elif chart_type == "bar":
                enhanced_chart = self._prepare_bar_chart(chart)
            elif chart_type == "doughnut":
                enhanced_chart = self._prepare_doughnut_chart(chart)
            else:
                enhanced_chart = chart

            if enhanced_chart:
                enhanced.append(enhanced_chart)

        # Add KPI summary cards data
        kpi_data = self._build_kpi_cards(analysis)
        if kpi_data:
            enhanced.insert(0, kpi_data)

        return enhanced

    def _prepare_line_chart(self, chart: Dict) -> Dict:
        """Enhance line chart with Chart.js options."""
        datasets = chart.get("datasets", [])
        for ds in datasets:
            ds.setdefault("borderColor", "#3B82F6")
            ds.setdefault("backgroundColor", "rgba(59,130,246,0.1)")
            ds.setdefault("fill", True)
            ds.setdefault("tension", 0.4)
            ds.setdefault("pointRadius", 3)
            ds.setdefault("pointHoverRadius", 6)
            ds["data"] = [_safe_num(v) for v in ds.get("data", [])]

        return {
            "type": "line",
            "title": chart.get("title", "Trend Analysis"),
            "labels": chart.get("labels", []),
            "datasets": datasets,
            "options": {
                "responsive": True,
                "interaction": {"mode": "index", "intersect": False},
                "plugins": {
                    "legend": {"display": True},
                    "tooltip": {"mode": "index"}
                },
                "scales": {
                    "x": {"grid": {"color": "rgba(255,255,255,0.05)"}},
                    "y": {"grid": {"color": "rgba(255,255,255,0.05)"}, "beginAtZero": False}
                }
            }
        }

    def _prepare_bar_chart(self, chart: Dict) -> Dict:
        """Enhance bar chart with Chart.js options and multi-dataset support."""
        datasets = chart.get("datasets", [])
        for i, ds in enumerate(datasets):
            if "backgroundColor" not in ds:
                ds["backgroundColor"] = MULTI_PALETTE[i % len(MULTI_PALETTE)]
            ds.setdefault("borderRadius", 6)
            ds.setdefault("borderWidth", 0)
            ds["data"] = [_safe_num(v) for v in ds.get("data", [])]

        multi = len(datasets) > 1
        return {
            "type": "bar",
            "title": chart.get("title", "Analysis"),
            "labels": chart.get("labels", []),
            "datasets": datasets,
            "options": {
                "responsive": True,
                "plugins": {
                    "legend": {"display": multi}
                },
                "scales": {
                    "x": {
                        "grid": {"display": False},
                        "stacked": False,
                    },
                    "y": {
                        "grid": {"color": "rgba(255,255,255,0.05)"},
                        "beginAtZero": True,
                    }
                }
            }
        }

    def _prepare_doughnut_chart(self, chart: Dict) -> Dict:
        labels = chart.get("labels", [])
        data = [_safe_num(v) for v in chart.get("data", [])]

        return {
            "type": "doughnut",
            "title": chart.get("title", "Distribution"),
            "labels": labels,
            "datasets": [{
                "data": data,
                "backgroundColor": MULTI_PALETTE[:len(labels)],
                "borderColor": "rgba(255,255,255,0.1)",
                "borderWidth": 1,
                "hoverOffset": 8,
            }],
            "options": {
                "responsive": True,
                "cutout": "65%",
                "plugins": {
                    "legend": {"position": "right"},
                }
            }
        }

    def _prepare_heatmap(self, chart: Dict) -> Dict:
        """Format correlation heatmap data for frontend matrix rendering."""
        return {
            "type": "heatmap",
            "title": chart.get("title", "Correlation Matrix"),
            "labels": chart.get("labels", []),
            "data": chart.get("data", []),
        }

    def _build_kpi_cards(self, analysis: Dict) -> Optional[Dict]:
        """Build KPI summary cards from top-level statistics."""
        stats = analysis.get("statistics", {})
        overview = analysis.get("overview", {})
        if not stats and not overview:
            return None

        kpis = []

        # Total rows / dataset size
        total_rows = overview.get("total_rows")
        if total_rows is not None:
            kpis.append({
                "label": "Total Records",
                "value": f"{total_rows:,}",
                "icon": "📊",
                "color": "#3B82F6",
            })

        # Sum of first numeric column
        if stats:
            first_col = list(stats.keys())[0]
            col_stats = stats[first_col]
            total = col_stats.get("sum")
            mean = col_stats.get("mean")
            if total is not None:
                kpis.append({
                    "label": f"Total {first_col}",
                    "value": f"{total:,.0f}" if abs(total) > 100 else f"{total:.2f}",
                    "icon": "💰",
                    "color": "#10B981",
                })
            if mean is not None:
                kpis.append({
                    "label": f"Avg {first_col}",
                    "value": f"{mean:,.2f}",
                    "icon": "📈",
                    "color": "#F59E0B",
                })

        # Missing data
        missing = analysis.get("missing_values", {}).get("total_missing_percentage", 0)
        kpis.append({
            "label": "Data Completeness",
            "value": f"{100 - missing:.1f}%",
            "icon": "✅",
            "color": "#6366F1",
        })

        return {
            "type": "kpi_cards",
            "title": "Dataset Overview",
            "kpis": kpis,
        }

    def generate_query_chart(
        self,
        chart_type: str,
        labels: List[str],
        values: List[float],
        title: str,
    ) -> Dict:
        """
        Generate a simple chart for a specific query response.
        Used by the orchestrator for ad-hoc visualization requests.
        """
        if chart_type == "pie":
            return self._prepare_doughnut_chart({
                "title": title,
                "labels": labels,
                "data": values
            })
        elif chart_type == "line":
            return self._prepare_line_chart({
                "title": title,
                "labels": labels,
                "datasets": [{"label": title, "data": values}]
            })
        else:
            return self._prepare_bar_chart({
                "title": title,
                "labels": labels,
                "datasets": [{"label": title, "data": values}]
            })
