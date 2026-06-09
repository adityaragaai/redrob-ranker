"""
Score education quality based on institution tier and field of study relevance.
"""

from config import EDUCATION_TIER_SCORES, RELEVANT_FIELDS


def _normalize(text: str) -> str:
    return text.lower().strip()


def _field_is_relevant(field: str) -> bool:
    f = _normalize(field)
    return any(kw in f for kw in RELEVANT_FIELDS)


def score(candidate: dict) -> tuple[float, str]:
    """Returns (score 0-1, reasoning_fragment)."""
    education = candidate.get("education", [])

    if not education:
        return 0.30, "no education listed"

    # Score each degree; take the best
    best_score = 0.0
    best_note  = ""

    for edu in education:
        tier    = edu.get("tier", "unknown")
        field   = edu.get("field_of_study", "")
        degree  = edu.get("degree", "")
        inst    = edu.get("institution", "")

        tier_s = EDUCATION_TIER_SCORES.get(tier, 0.45)

        # Relevant field gives a small boost
        field_bonus = 0.10 if _field_is_relevant(field) else 0.0

        s = min(tier_s + field_bonus, 1.0)

        if s > best_score:
            best_score = s
            best_note  = f"{degree} in {field} from {inst} ({tier})"

    return round(best_score, 4), best_note
