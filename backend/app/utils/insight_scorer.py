"""
Insight Scorer — Deterministic (no LLM)
Ranks raw insights by importance and filters to the strongest ones.
Returns at most max_nodes insights in priority order.
"""

from typing import Any, Dict, List

# Priority weights per insight type (higher = more important for storyline)
TYPE_WEIGHTS: Dict[str, float] = {
    "anomaly":      1.0,   # Always surface anomalies
    "trend":        0.9,   # Trends are key for business narrative
    "correlation":  0.85,
    "metric":       0.75,
    "category":     0.7,
    "distribution": 0.6,
    "data_quality": 0.55,
    "overview":     0.4,   # Context-setting — always include at least one
}

# Minimum combined score to include an insight in the storyline
MIN_SCORE_THRESHOLD = 0.3


def score_insights(
    insights: List[Dict[str, Any]],
    max_nodes: int = 7,
) -> List[Dict[str, Any]]:
    """
    Score, filter, and rank insights for the storyline.

    Scoring formula:
        combined_score = (raw_score * 0.5) + (type_weight * 0.5)

    Returns at most `max_nodes` insights sorted by combined_score DESC,
    with at least one 'overview' node always included if available.
    """
    if not insights:
        return []

    # Compute combined score for each insight
    scored = []
    for insight in insights:
        type_weight    = TYPE_WEIGHTS.get(insight.get("type", "metric"), 0.5)
        raw_score      = float(insight.get("raw_score", 0.5))
        combined_score = (raw_score * 0.5) + (type_weight * 0.5)
        scored.append({**insight, "score": round(combined_score, 4)})

    # Always keep at least one 'overview' node for narrative context
    overview_nodes = [s for s in scored if s["type"] == "overview"]
    other_nodes    = [s for s in scored if s["type"] != "overview"]

    # Filter by threshold
    other_nodes = [s for s in other_nodes if s["score"] >= MIN_SCORE_THRESHOLD]

    # Sort by score descending
    other_nodes.sort(key=lambda x: x["score"], reverse=True)

    # Combine: overview first, then top-ranked others
    selected = (overview_nodes[:1] + other_nodes)[: max_nodes]

    # Assign narrative position index (1-based)
    for i, node in enumerate(selected):
        node["position"] = i + 1

    return selected


def classify_severity(score: float) -> str:
    """Map combined score to a severity/importance label for UI display."""
    if score >= 0.8:
        return "critical"
    elif score >= 0.6:
        return "high"
    elif score >= 0.4:
        return "medium"
    else:
        return "low"
