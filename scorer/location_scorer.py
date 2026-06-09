"""
Score candidate location fit.
JD: Pune/Noida preferred; Hyderabad, Mumbai, Delhi NCR also welcome.
Open to relocation from Tier-1 Indian cities. Outside India: case-by-case.
"""

from config import PREFERRED_CITIES


def _normalize(text: str) -> str:
    return text.lower().strip()


def score(candidate: dict) -> tuple[float, str]:
    """Returns (score 0-1, reasoning_fragment)."""
    profile  = candidate.get("profile", {})
    signals  = candidate.get("redrob_signals", {})

    location = _normalize(profile.get("location", ""))
    country  = _normalize(profile.get("country", ""))
    relocate = signals.get("willing_to_relocate", False)

    # Already in a preferred city
    in_preferred = any(city in location for city in PREFERRED_CITIES)
    in_india = "india" in country or any(city in location for city in PREFERRED_CITIES)

    if in_preferred:
        s = 1.00
        note = f"located in {profile.get('location', '')}"
    elif in_india:
        s = 0.80
        note = f"India-based ({profile.get('location', '')})"
        if relocate:
            s = 0.90
            note += ", willing to relocate"
    else:
        # Outside India
        if relocate:
            s = 0.55
            note = f"international ({profile.get('country', '')}), willing to relocate"
        else:
            s = 0.30
            note = f"international ({profile.get('country', '')}), not open to relocation"

    return round(s, 4), note
