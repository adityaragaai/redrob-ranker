"""
Score how well a candidate's skills match the JD requirements.

Strategy:
- Required skills each scored 0-1 based on: has skill + proficiency level + duration
- Bonus skills add fractional points
- Shallow-AI-only profiles are penalized (LangChain wrapper builders)
- Final score normalized to 0-1
"""

from config import (
    SKILLS_REQUIRED, SKILLS_BONUS,
    SHALLOW_AI_KEYWORDS,
)

_PROFICIENCY_WEIGHT = {
    "beginner":     0.25,
    "intermediate": 0.55,
    "advanced":     0.80,
    "expert":       1.00,
}


def _normalize(text: str) -> str:
    return text.lower().strip()


def _skill_matches(skill_name: str, keywords: list[str]) -> bool:
    name = _normalize(skill_name)
    return any(kw in name or name in kw for kw in keywords)


def _score_single_skill(candidate_skills: list[dict], keywords: list[str]) -> float:
    """Return 0-1 score for one JD skill group against the candidate's skill list."""
    best = 0.0
    for s in candidate_skills:
        name = _normalize(s.get("name", ""))
        if not any(kw in name or name in kw for kw in keywords):
            continue
        prof  = _PROFICIENCY_WEIGHT.get(s.get("proficiency", "beginner"), 0.25)
        dur   = s.get("duration_months", 0) or 0
        # Duration bonus: caps at 48 months (4 years of active use)
        dur_factor = min(dur / 48.0, 1.0)
        # Proficiency carries 70%, duration 30%
        score = prof * 0.70 + dur_factor * 0.30
        best = max(best, score)
    return best


def _is_shallow_ai_only(candidate_skills: list[dict]) -> bool:
    """
    Returns True if ALL apparent AI skills are shallow-framework-only
    with < 24 months experience — the keyword-stuffer trap from the JD.
    """
    ai_skills = [
        s for s in candidate_skills
        if any(kw in _normalize(s.get("name", ""))
               for kw in ["machine learning", "deep learning", "ai", "nlp",
                          "llm", "gpt", "bert", "transformer", "neural",
                          "langchain", "llamaindex", "openai"])
    ]
    if not ai_skills:
        return False
    shallow = [
        s for s in ai_skills
        if any(kw in _normalize(s.get("name", "")) for kw in SHALLOW_AI_KEYWORDS)
        and (s.get("duration_months") or 0) < 24
    ]
    # Shallow if more than 80% of ai skills are shallow wrappers
    return len(shallow) > 0 and (len(shallow) / len(ai_skills)) >= 0.80


def score(candidate: dict) -> tuple[float, str]:
    """
    Returns (score 0-1, reasoning_fragment).
    """
    skills = candidate.get("skills", [])

    required_scores = []
    matched_names = []
    for canon, keywords in SKILLS_REQUIRED:
        s = _score_single_skill(skills, keywords)
        required_scores.append(s)
        if s >= 0.40:
            matched_names.append(canon.replace("_", " "))

    # Average required score (each skill equally weighted)
    required_avg = sum(required_scores) / len(required_scores) if required_scores else 0.0

    # Bonus skills add up to 0.15 to the raw score
    bonus_total = 0.0
    bonus_names = []
    for canon, keywords in SKILLS_BONUS:
        s = _score_single_skill(skills, keywords)
        if s >= 0.30:
            bonus_total += s * (0.15 / len(SKILLS_BONUS))
            bonus_names.append(canon.replace("_", " "))

    raw = min(required_avg + bonus_total, 1.0)

    # Penalize shallow-AI-only profiles
    if _is_shallow_ai_only(skills):
        raw *= 0.55

    count_required = len(matched_names)
    reasoning = f"{count_required}/{len(SKILLS_REQUIRED)} core JD skills matched"
    if matched_names:
        reasoning += f" ({', '.join(matched_names[:3])}{'...' if len(matched_names) > 3 else ''})"
    if bonus_names:
        reasoning += f"; bonus: {', '.join(bonus_names[:2])}"

    return round(raw, 4), reasoning
