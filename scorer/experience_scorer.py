"""
Score years of experience against the JD sweet spot (5–9 years).
JD note: "some hit senior judgment at 4 years; some never hit it after 15"
— so we don't hard-cutoff, just curve down outside the band.
"""

from config import EXP_IDEAL_MIN, EXP_IDEAL_MAX


def score(candidate: dict) -> tuple[float, str]:
    """Returns (score 0-1, reasoning_fragment)."""
    yoe = candidate.get("profile", {}).get("years_of_experience", 0) or 0

    if EXP_IDEAL_MIN <= yoe <= EXP_IDEAL_MAX:
        s = 1.00
    elif yoe < EXP_IDEAL_MIN:
        # Ramp up: 0 yrs → 0.20, 4 yrs → 0.82
        s = max(0.20, 0.20 + (yoe / EXP_IDEAL_MIN) * 0.80)
    else:
        # Ramp down gently above 9 yrs: 12 yrs → 0.75, 15+ → 0.55
        over = yoe - EXP_IDEAL_MAX
        s = max(0.55, 1.00 - over * 0.08)

    reasoning = f"{yoe:.1f} yrs experience"
    if EXP_IDEAL_MIN <= yoe <= EXP_IDEAL_MAX:
        reasoning += " (ideal range)"
    elif yoe < EXP_IDEAL_MIN:
        reasoning += " (below ideal 5–9 band)"
    else:
        reasoning += " (above ideal 5–9 band)"

    return round(s, 4), reasoning
