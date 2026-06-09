"""
Score career fit: title match, company type (product vs consulting),
career trajectory (no title-chasers), and production-ML exposure.
"""

from config import CONSULTING_FIRMS, TITLE_SCORES, TITLE_BOOST_KEYWORDS, TITLE_PENALTY_KEYWORDS


def _normalize(text: str) -> str:
    return text.lower().strip()


def _title_score(title: str) -> float:
    t = _normalize(title)

    # Exact lookup first
    if t in TITLE_SCORES:
        return TITLE_SCORES[t]

    # Partial match against known titles
    best = 0.0
    for known_title, score in TITLE_SCORES.items():
        if known_title in t or t in known_title:
            best = max(best, score)

    if best > 0:
        return best

    # Keyword-based fallback
    score = 0.20  # baseline for unknown titles
    for kw in TITLE_BOOST_KEYWORDS:
        if kw in t:
            score = max(score, 0.60)
            break
    for kw in TITLE_PENALTY_KEYWORDS:
        if kw in t:
            score *= 0.40
            break
    return score


def _is_consulting(company: str) -> bool:
    c = _normalize(company)
    return any(firm in c for firm in CONSULTING_FIRMS)


def _career_stats(career_history: list[dict]) -> dict:
    """Extract career facts used in scoring."""
    companies = [r.get("company", "") for r in career_history]
    consulting_count = sum(1 for c in companies if _is_consulting(c))
    total = len(career_history)
    consulting_ratio = consulting_count / total if total else 0.0

    # Title-chaser: >= 3 stints under 18 months at different companies
    short_stints = sum(
        1 for r in career_history
        if (r.get("duration_months") or 0) < 18 and not r.get("is_current", False)
    )

    # Check for any current product-company ML role
    ml_titles = ["machine learning", "ml", "ai engineer", "nlp", "search", "ranking",
                 "applied scientist", "data scientist", "recommendation"]
    has_ml_role = any(
        any(kw in _normalize(r.get("title", "")) for kw in ml_titles)
        for r in career_history
    )

    # Production ML signal: career descriptions mention real systems
    production_keywords = [
        "deployed", "production", "shipped", "serving", "inference",
        "real-time", "online", "latency", "throughput", "scale",
        "a/b test", "users", "model serving", "endpoint",
    ]
    total_desc = " ".join(r.get("description", "") for r in career_history).lower()
    prod_signal = sum(1 for kw in production_keywords if kw in total_desc)

    return {
        "consulting_ratio": consulting_ratio,
        "short_stints": short_stints,
        "has_ml_role": has_ml_role,
        "prod_signal": prod_signal,
        "total_jobs": total,
        "consulting_count": consulting_count,
    }


def score(candidate: dict) -> tuple[float, str]:
    """Returns (score 0-1, reasoning_fragment)."""
    profile = candidate.get("profile", {})
    career  = candidate.get("career_history", [])

    current_title = profile.get("current_title", "")
    title_s = _title_score(current_title)

    stats = _career_stats(career)

    # Base score from current title
    base = title_s

    # Consulting penalty: >50% career in consulting → strong penalty
    if stats["consulting_ratio"] >= 1.0:
        base *= 0.30   # entire career is consulting
    elif stats["consulting_ratio"] >= 0.60:
        base *= 0.55
    elif stats["consulting_ratio"] >= 0.30:
        base *= 0.80

    # Title-chaser penalty
    if stats["short_stints"] >= 3:
        base *= 0.70
    elif stats["short_stints"] >= 2:
        base *= 0.85

    # ML role bonus
    if stats["has_ml_role"]:
        base = min(base + 0.05, 1.0)

    # Production ML signal bonus (capped)
    prod_bonus = min(stats["prod_signal"] / 10.0, 0.10)
    base = min(base + prod_bonus, 1.0)

    # Build reasoning
    parts = [f"current title: {current_title}"]
    if stats["consulting_ratio"] >= 0.60:
        parts.append(f"consulting-heavy background ({stats['consulting_count']}/{stats['total_jobs']} roles)")
    if stats["short_stints"] >= 2:
        parts.append(f"{stats['short_stints']} short stints (<18mo)")
    if stats["prod_signal"] >= 5:
        parts.append("strong production ML signals in descriptions")

    return round(base, 4), "; ".join(parts)
