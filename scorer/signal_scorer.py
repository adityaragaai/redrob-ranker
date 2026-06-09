"""
Score behavioral signals from the Redrob platform.
Also detects honeypot candidates (impossible profiles).

Signal score is additive (0–1), not a multiplier.
Honeypot flag causes the entire candidate score to collapse.
"""

from __future__ import annotations
from datetime import date, datetime
from config import (
    NOTICE_IDEAL_MAX_DAYS, NOTICE_PENALTY_DAYS,
    GITHUB_GOOD_SCORE, LAST_ACTIVE_GOOD_DAYS, LAST_ACTIVE_BAD_DAYS,
    HONEYPOT_MAX_ZERO_DURATION_EXPERT_SKILLS,
)


def _days_since(date_str: str | None) -> int | None:
    if not date_str:
        return None
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d").date()
        return (date.today() - d).days
    except ValueError:
        return None


def _detect_honeypot(candidate: dict) -> tuple[bool, str]:
    """
    Returns (is_honeypot, reason).
    Checks for profile impossibilities the organizers described.
    """
    skills  = candidate.get("skills", [])
    career  = candidate.get("career_history", [])
    profile = candidate.get("profile", {})

    # Check 1: expert/advanced skill with 0 duration_months
    zero_dur_expert = [
        s for s in skills
        if s.get("proficiency") in ("expert", "advanced")
        and (s.get("duration_months") or 0) == 0
    ]
    if len(zero_dur_expert) > HONEYPOT_MAX_ZERO_DURATION_EXPERT_SKILLS:
        return True, f"{len(zero_dur_expert)} expert/advanced skills with 0 months use"

    # Check 2: multiple is_current=True roles
    current_roles = [r for r in career if r.get("is_current", False)]
    if len(current_roles) > 1:
        return True, f"{len(current_roles)} simultaneous current roles"

    # Check 3: career duration mismatch — stated duration vs date diff
    mismatches = 0
    for r in career:
        stated = r.get("duration_months") or 0
        try:
            start = datetime.strptime(r["start_date"], "%Y-%m-%d").date()
            end_s = r.get("end_date")
            end   = datetime.strptime(end_s, "%Y-%m-%d").date() if end_s else date.today()
            calc  = (end.year - start.year) * 12 + (end.month - start.month)
            if abs(calc - stated) > 24:  # more than 2-year discrepancy
                mismatches += 1
        except (KeyError, TypeError, ValueError):
            pass
    if mismatches >= 2:
        return True, f"{mismatches} career entries with large date/duration mismatches"

    # Check 4: total stated experience vs sum of career history
    stated_yoe = profile.get("years_of_experience", 0) or 0
    total_career_months = sum(r.get("duration_months") or 0 for r in career)
    total_career_years = total_career_months / 12.0
    # If stated experience is >5 years more than sum of roles, suspicious
    if stated_yoe > total_career_years + 5 and total_career_years > 0:
        return True, (
            f"stated {stated_yoe:.0f} yrs experience but only "
            f"{total_career_years:.1f} yrs in career history"
        )

    # Check 5: education end_year before start_year
    for edu in candidate.get("education", []):
        sy = edu.get("start_year") or 0
        ey = edu.get("end_year") or 0
        if sy > 0 and ey > 0 and ey < sy:
            return True, f"education end year ({ey}) before start year ({sy})"

    return False, ""


def score(candidate: dict) -> tuple[float, str, bool]:
    """
    Returns (score 0-1, reasoning_fragment, is_honeypot).
    """
    is_honeypot, hp_reason = _detect_honeypot(candidate)
    if is_honeypot:
        return 0.0, f"HONEYPOT: {hp_reason}", True

    sig = candidate.get("redrob_signals", {})
    parts = []
    s = 0.50  # neutral baseline

    # open_to_work (strong signal)
    if sig.get("open_to_work_flag"):
        s += 0.10
        parts.append("open to work")
    else:
        s -= 0.08

    # recruiter_response_rate
    rr = sig.get("recruiter_response_rate", 0.5) or 0.5
    s += (rr - 0.5) * 0.20   # ranges from -0.10 to +0.10
    parts.append(f"response rate {rr:.0%}")

    # notice_period_days
    notice = sig.get("notice_period_days", 60) or 60
    if notice <= NOTICE_IDEAL_MAX_DAYS:
        s += 0.08
        parts.append(f"notice {notice}d")
    elif notice <= NOTICE_PENALTY_DAYS:
        pass  # neutral
    else:
        s -= 0.06
        parts.append(f"long notice {notice}d")

    # last_active_date
    days_inactive = _days_since(sig.get("last_active_date"))
    if days_inactive is not None:
        if days_inactive <= LAST_ACTIVE_GOOD_DAYS:
            s += 0.05
        elif days_inactive >= LAST_ACTIVE_BAD_DAYS:
            s -= 0.08
            parts.append(f"inactive {days_inactive}d")

    # github_activity_score (highly relevant for AI engineers)
    gh = sig.get("github_activity_score", -1)
    if gh == -1:
        pass  # no GitHub linked, neutral
    elif gh >= GITHUB_GOOD_SCORE:
        s += 0.08
        parts.append(f"GitHub score {gh:.0f}")
    elif gh < 20:
        s -= 0.03

    # interview_completion_rate
    icr = sig.get("interview_completion_rate", 0.5) or 0.5
    if icr >= 0.80:
        s += 0.04
    elif icr < 0.40:
        s -= 0.05

    # profile_completeness_score
    pcs = sig.get("profile_completeness_score", 50) or 50
    s += (pcs - 50) / 50 * 0.04  # ±0.04

    # Clamp to [0, 1]
    s = max(0.0, min(1.0, s))

    reasoning = ", ".join(parts) if parts else "standard engagement"
    return round(s, 4), reasoning, False
