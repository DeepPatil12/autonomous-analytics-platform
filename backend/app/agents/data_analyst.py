"""
Data Analyst Agent
Performs automated Exploratory Data Analysis (EDA) on structured datasets.
Produces: summary stats, missing value analysis, correlation, trend detection,
anomaly detection, and chart-ready JSON output.
"""

import logging
import json
import math
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def _safe_value(v: Any) -> Any:
    """Convert numpy types and NaN/Inf to Python-serializable types."""
    if v is None:
        return None
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return float(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if isinstance(v, (np.ndarray,)):
        return [_safe_value(x) for x in v.tolist()]
    if isinstance(v, dict):
        return {k: _safe_value(val) for k, val in v.items()}
    if isinstance(v, list):
        return [_safe_value(x) for x in v]
    return v


class DataAnalystAgent:
    """
    Performs comprehensive automated EDA on a pandas DataFrame.
    Returns a structured analysis result dictionary.
    """

    def analyze(self, df: pd.DataFrame, filename: str) -> Dict[str, Any]:
        """
        Run full EDA pipeline on the given DataFrame.
        Returns a complete analysis dictionary.
        """
        logger.info(f"DataAnalystAgent: Analyzing {filename} ({df.shape})")

        numeric_cols = list(df.select_dtypes(include="number").columns)
        categorical_cols = list(df.select_dtypes(include="object").columns)
        datetime_cols = list(df.select_dtypes(include="datetime").columns)

        result = {
            "filename": filename,
            "overview": self._overview(df, numeric_cols, categorical_cols, datetime_cols),
            "missing_values": self._missing_values(df),
            "statistics": self._statistics(df, numeric_cols),
            "correlations": self._correlations(df, numeric_cols),
            "trends": self._trends(df, numeric_cols, datetime_cols),
            "top_categories": self._top_categories(df, categorical_cols),
            "anomalies": self._anomalies(df, numeric_cols),
            "charts": self._build_charts(df, numeric_cols, categorical_cols, datetime_cols),
        }

        return _safe_value(result)

    # ─── Analysis Methods ─────────────────────────────────────────────────────

    def _overview(self, df, numeric_cols, categorical_cols, datetime_cols) -> Dict:
        return {
            "total_rows": int(df.shape[0]),
            "total_columns": int(df.shape[1]),
            "numeric_columns": numeric_cols,
            "categorical_columns": categorical_cols,
            "datetime_columns": datetime_cols,
            "memory_usage_kb": round(df.memory_usage(deep=True).sum() / 1024, 2),
            "duplicate_rows": int(df.duplicated().sum()),
        }

    def _missing_values(self, df: pd.DataFrame) -> Dict:
        missing = df.isnull().sum()
        missing_pct = (missing / len(df) * 100).round(2)
        cols_with_missing = {
            col: {
                "count": int(missing[col]),
                "percentage": float(missing_pct[col])
            }
            for col in df.columns if missing[col] > 0
        }
        return {
            "total_missing_cells": int(missing.sum()),
            "total_missing_percentage": round(missing.sum() / df.size * 100, 2),
            "columns_with_missing": cols_with_missing,
        }

    def _statistics(self, df: pd.DataFrame, numeric_cols: List[str]) -> Dict:
        if not numeric_cols:
            return {}

        stats = {}
        desc = df[numeric_cols].describe().to_dict()
        for col in numeric_cols:
            col_data = df[col].dropna()
            stats[col] = {
                "count": _safe_value(desc[col].get("count")),
                "mean": _safe_value(desc[col].get("mean")),
                "std": _safe_value(desc[col].get("std")),
                "min": _safe_value(desc[col].get("min")),
                "25%": _safe_value(desc[col].get("25%")),
                "50%": _safe_value(desc[col].get("50%")),
                "75%": _safe_value(desc[col].get("75%")),
                "max": _safe_value(desc[col].get("max")),
                "skewness": _safe_value(col_data.skew()),
                "kurtosis": _safe_value(col_data.kurtosis()),
                "sum": _safe_value(col_data.sum()),
            }
        return stats

    def _correlations(self, df: pd.DataFrame, numeric_cols: List[str]) -> Dict:
        if len(numeric_cols) < 2:
            return {}

        corr_matrix = df[numeric_cols].corr()
        strong_correlations = []
        for i, col1 in enumerate(numeric_cols):
            for col2 in numeric_cols[i + 1:]:
                val = corr_matrix.loc[col1, col2]
                if not math.isnan(val) and abs(val) >= 0.5:
                    strong_correlations.append({
                        "column_1": col1,
                        "column_2": col2,
                        "correlation": round(float(val), 4),
                        "strength": "strong" if abs(val) >= 0.7 else "moderate"
                    })

        return {
            "matrix": {
                col: {c: _safe_value(v) for c, v in row.items()}
                for col, row in corr_matrix.to_dict().items()
            },
            "strong_correlations": sorted(
                strong_correlations, key=lambda x: abs(x["correlation"]), reverse=True
            )
        }

    def _trends(self, df: pd.DataFrame, numeric_cols: List[str], datetime_cols: List[str]) -> Dict:
        if not numeric_cols:
            return {}

        trends = {}

        # Time-based trends if datetime column exists
        if datetime_cols and numeric_cols:
            date_col = datetime_cols[0]
            try:
                df_sorted = df.sort_values(date_col).dropna(subset=[date_col])
                for col in numeric_cols[:3]:  # Limit to 3 numeric cols
                    col_data = df_sorted[col].dropna()
                    if len(col_data) >= 3:
                        first_third = col_data.iloc[: len(col_data) // 3].mean()
                        last_third = col_data.iloc[-len(col_data) // 3:].mean()
                        if first_third != 0 and not math.isnan(first_third):
                            pct_change = ((last_third - first_third) / abs(first_third)) * 100
                            trends[col] = {
                                "direction": "upward" if pct_change > 5 else ("downward" if pct_change < -5 else "stable"),
                                "pct_change": round(float(pct_change), 2),
                                "first_period_avg": _safe_value(first_third),
                                "last_period_avg": _safe_value(last_third),
                            }
            except Exception as e:
                logger.warning(f"Trend analysis error: {e}")

        # Row-based trend (if no datetime)
        if not trends and numeric_cols:
            for col in numeric_cols[:3]:
                col_data = df[col].dropna()
                if len(col_data) >= 10:
                    half = len(col_data) // 2
                    first_half = col_data.iloc[:half].mean()
                    second_half = col_data.iloc[half:].mean()
                    if first_half != 0 and not math.isnan(first_half):
                        pct_change = ((second_half - first_half) / abs(first_half)) * 100
                        trends[col] = {
                            "direction": "upward" if pct_change > 5 else ("downward" if pct_change < -5 else "stable"),
                            "pct_change": round(float(pct_change), 2),
                        }

        return trends

    def _top_categories(self, df: pd.DataFrame, categorical_cols: List[str]) -> Dict:
        top_cats = {}
        for col in categorical_cols[:5]:
            counts = df[col].value_counts().head(10)
            top_cats[col] = {
                str(k): int(v) for k, v in counts.items()
            }
        return top_cats

    def _anomalies(self, df: pd.DataFrame, numeric_cols: List[str]) -> Dict:
        """Detect outliers using IQR method."""
        anomalies = {}
        for col in numeric_cols[:5]:
            col_data = df[col].dropna()
            if len(col_data) < 10:
                continue
            Q1 = col_data.quantile(0.25)
            Q3 = col_data.quantile(0.75)
            IQR = Q3 - Q1
            lower = Q1 - 1.5 * IQR
            upper = Q3 + 1.5 * IQR
            outlier_mask = (col_data < lower) | (col_data > upper)
            outlier_count = int(outlier_mask.sum())
            if outlier_count > 0:
                anomalies[col] = {
                    "outlier_count": outlier_count,
                    "outlier_percentage": round(outlier_count / len(col_data) * 100, 2),
                    "lower_bound": _safe_value(lower),
                    "upper_bound": _safe_value(upper),
                }
        return anomalies

    # ─── Chart Generation ─────────────────────────────────────────────────────

    def _build_charts(
        self,
        df: pd.DataFrame,
        numeric_cols: List[str],
        categorical_cols: List[str],
        datetime_cols: List[str],
    ) -> List[Dict]:
        charts = []

        # 1. Time-series line chart
        if datetime_cols and numeric_cols:
            chart = self._time_series_chart(df, datetime_cols[0], numeric_cols[0])
            if chart:
                charts.append(chart)

        # 2. Bar chart for top categorical column
        if categorical_cols and numeric_cols:
            chart = self._category_bar_chart(df, categorical_cols[0], numeric_cols[0])
            if chart:
                charts.append(chart)

        # 3. Distribution histogram for first numeric column
        if numeric_cols:
            chart = self._distribution_chart(df, numeric_cols[0])
            if chart:
                charts.append(chart)

        # 4. Correlation heatmap data
        if len(numeric_cols) >= 2:
            chart = self._correlation_chart(df, numeric_cols[:8])
            if chart:
                charts.append(chart)

        # 5. Multi-series bar chart if multiple numeric + one categorical
        if categorical_cols and len(numeric_cols) >= 2:
            chart = self._multi_bar_chart(df, categorical_cols[0], numeric_cols[:3])
            if chart:
                charts.append(chart)

        return charts

    def _time_series_chart(self, df, date_col: str, value_col: str) -> Optional[Dict]:
        try:
            df_plot = df[[date_col, value_col]].dropna().sort_values(date_col)
            if len(df_plot) < 3:
                return None

            # Resample to max 50 data points for performance
            if len(df_plot) > 50:
                step = len(df_plot) // 50
                df_plot = df_plot.iloc[::step]

            labels = df_plot[date_col].astype(str).tolist()
            values = [_safe_value(v) for v in df_plot[value_col].tolist()]

            return {
                "type": "line",
                "title": f"{value_col} Over Time",
                "labels": labels,
                "datasets": [{
                    "label": value_col,
                    "data": values,
                    "borderColor": "#3B82F6",
                    "backgroundColor": "rgba(59,130,246,0.1)",
                    "fill": True,
                    "tension": 0.4,
                }]
            }
        except Exception as e:
            logger.warning(f"Time series chart error: {e}")
            return None

    def _category_bar_chart(self, df, cat_col: str, num_col: str) -> Optional[Dict]:
        try:
            grouped = df.groupby(cat_col)[num_col].sum().sort_values(ascending=False).head(10)
            if grouped.empty:
                return None

            labels = [str(k) for k in grouped.index]
            values = [_safe_value(v) for v in grouped.values]

            colors = [
                "#3B82F6", "#6366F1", "#8B5CF6", "#EC4899", "#EF4444",
                "#F97316", "#F59E0B", "#10B981", "#14B8A6", "#06B6D4"
            ]

            return {
                "type": "bar",
                "title": f"{num_col} by {cat_col}",
                "labels": labels,
                "datasets": [{
                    "label": num_col,
                    "data": values,
                    "backgroundColor": colors[:len(labels)],
                    "borderRadius": 6,
                }]
            }
        except Exception as e:
            logger.warning(f"Category bar chart error: {e}")
            return None

    def _distribution_chart(self, df, col: str) -> Optional[Dict]:
        try:
            col_data = df[col].dropna()
            if len(col_data) < 5:
                return None

            hist, bin_edges = np.histogram(col_data, bins=15)
            labels = [f"{bin_edges[i]:.1f}–{bin_edges[i+1]:.1f}" for i in range(len(bin_edges) - 1)]
            values = [int(v) for v in hist]

            return {
                "type": "bar",
                "title": f"Distribution of {col}",
                "labels": labels,
                "datasets": [{
                    "label": "Frequency",
                    "data": values,
                    "backgroundColor": "rgba(99,102,241,0.7)",
                    "borderColor": "#6366F1",
                    "borderWidth": 1,
                    "borderRadius": 3,
                }]
            }
        except Exception as e:
            logger.warning(f"Distribution chart error: {e}")
            return None

    def _correlation_chart(self, df, cols: List[str]) -> Optional[Dict]:
        try:
            corr = df[cols].corr()
            labels = list(corr.columns)
            data = []
            for i, row_label in enumerate(labels):
                for j, col_label in enumerate(labels):
                    val = corr.loc[row_label, col_label]
                    data.append({
                        "x": col_label,
                        "y": row_label,
                        "v": _safe_value(val)
                    })

            return {
                "type": "heatmap",
                "title": "Correlation Matrix",
                "labels": labels,
                "data": data,
            }
        except Exception as e:
            logger.warning(f"Correlation chart error: {e}")
            return None

    def _multi_bar_chart(self, df, cat_col: str, num_cols: List[str]) -> Optional[Dict]:
        try:
            top_cats = df[cat_col].value_counts().head(8).index.tolist()
            df_filtered = df[df[cat_col].isin(top_cats)]
            grouped = df_filtered.groupby(cat_col)[num_cols].mean()

            labels = [str(k) for k in grouped.index]
            colors = ["#3B82F6", "#10B981", "#F59E0B"]
            datasets = [
                {
                    "label": col,
                    "data": [_safe_value(v) for v in grouped[col].tolist()],
                    "backgroundColor": colors[i % len(colors)],
                    "borderRadius": 4,
                }
                for i, col in enumerate(num_cols)
            ]

            return {
                "type": "bar",
                "title": f"Avg {', '.join(num_cols)} by {cat_col}",
                "labels": labels,
                "datasets": datasets,
            }
        except Exception as e:
            logger.warning(f"Multi-bar chart error: {e}")
            return None

    def answer_query(self, df: pd.DataFrame, query: str, analysis: Dict) -> str:
        """
        Attempt to answer a specific query about the dataset using computed analysis.
        Returns a formatted text answer for simple questions.
        """
        q = query.lower()
        stats = analysis.get("statistics", {})
        overview = analysis.get("overview", {})
        trends = analysis.get("trends", {})

        # Handle common query patterns
        if "row" in q or "record" in q or "size" in q:
            return f"The dataset contains **{overview.get('total_rows', 'N/A')}** rows and **{overview.get('total_columns', 'N/A')}** columns."

        if "missing" in q or "null" in q or "empty" in q:
            mv = analysis.get("missing_values", {})
            total_pct = mv.get("total_missing_percentage", 0)
            cols_missing = mv.get("columns_with_missing", {})
            if not cols_missing:
                return "✅ No missing values detected in the dataset."
            col_info = ", ".join([f"{c} ({v['percentage']}%)" for c, v in list(cols_missing.items())[:5]])
            return f"Found **{total_pct}%** missing data overall. Columns with missing values: {col_info}"

        if "correlation" in q or "correlated" in q or "relationship" in q:
            corr_data = analysis.get("correlations", {})
            strong = corr_data.get("strong_correlations", [])
            if strong:
                top = strong[0]
                return (
                    f"Strongest correlation: **{top['column_1']}** ↔ **{top['column_2']}** "
                    f"(r = {top['correlation']}, {top['strength']}). "
                    f"Found {len(strong)} notable correlations total."
                )
            return "No strong correlations (|r| ≥ 0.5) found between numeric columns."

        if "trend" in q or "growth" in q or "decline" in q:
            if trends:
                results = []
                for col, info in list(trends.items())[:3]:
                    direction = info["direction"]
                    pct = info.get("pct_change", 0)
                    results.append(f"**{col}**: {direction} trend ({pct:+.1f}%)")
                return "\n".join(results)
            return "Insufficient time-series data for trend analysis."

        if "forecast" in q or "predict" in q or "future" in q or "next quarter" in q:
            if trends:
                results = ["Based on current trends, here is a simple projection:"]
                for col, info in list(trends.items())[:3]:
                    direction = info["direction"]
                    pct = info.get("pct_change", 0)
                    projection = "increase" if pct > 0 else "decrease"
                    results.append(
                        f"**{col}** is projected to {projection} by approximately **{abs(pct):.1f}%** "
                        f"in the next period, continuing its current **{direction}** trajectory."
                    )
                return "\n".join(results)
            return "Unable to generate forecast — no clear trends detected in the dataset."

        return ""
