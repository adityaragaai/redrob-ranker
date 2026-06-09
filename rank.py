#!/usr/bin/env python3
"""
Redrob Candidate Ranker
Usage: python rank.py --candidates ./candidates.jsonl --out ./submission.csv

Streams candidates one-by-one (no full-file load), scores each against the
Senior AI Engineer JD, and writes the top-100 as a valid submission CSV.
"""

from __future__ import annotations
import argparse
import csv
import json
import sys
from pathlib import Path

import scorer.skill_scorer       as skill_mod
import scorer.career_scorer      as career_mod
import scorer.experience_scorer  as exp_mod
import scorer.location_scorer    as loc_mod
import scorer.education_scorer   as edu_mod
import scorer.signal_scorer      as sig_mod
from config import WEIGHTS


def score_candidate(candidate: dict) -> dict | None:
    """
    Score one candidate. Returns None if flagged as honeypot.
    Returns a dict with all score components and the final score.
    """
    sig_score, sig_note, is_honeypot = sig_mod.score(candidate)
    if is_honeypot:
        return None  # drop honeypots entirely

    skill_score,  skill_note  = skill_mod.score(candidate)
    career_score, career_note = career_mod.score(candidate)
    exp_score,    exp_note    = exp_mod.score(candidate)
    loc_score,    loc_note    = loc_mod.score(candidate)
    edu_score,    edu_note    = edu_mod.score(candidate)

    final = (
        skill_score  * WEIGHTS["skill"]      +
        career_score * WEIGHTS["career"]     +
        exp_score    * WEIGHTS["experience"] +
        loc_score    * WEIGHTS["location"]   +
        edu_score    * WEIGHTS["education"]  +
        sig_score    * WEIGHTS["signals"]
    )

    # Build a rich, specific reasoning string (required for Stage 4 review)
    profile  = candidate.get("profile", {})
    signals  = candidate.get("redrob_signals", {})
    title = profile.get("current_title", "unknown title")
    yoe   = profile.get("years_of_experience", 0)
    gh    = signals.get("github_activity_score", -1)

    reasoning_parts = [
        f"{title}, {yoe:.1f} yrs",
        skill_note,
        career_note,
        loc_note,
    ]
    if gh != -1:
        reasoning_parts.append(f"GitHub {gh:.0f}")
    if sig_note and sig_note != "standard engagement":
        reasoning_parts.append(sig_note)
    if edu_score < 0.50:
        reasoning_parts.append(edu_note)

    reasoning = "; ".join(p for p in reasoning_parts if p)
    # Cap reasoning at 300 chars for readability
    if len(reasoning) > 300:
        reasoning = reasoning[:297] + "..."

    return {
        "candidate_id": candidate["candidate_id"],
        "final_score":  round(final, 6),
        "reasoning":    reasoning,
        # Component scores (useful for debugging)
        "_skill":    skill_score,
        "_career":   career_score,
        "_exp":      exp_score,
        "_loc":      loc_score,
        "_edu":      edu_score,
        "_signals":  sig_score,
    }


def stream_candidates(path: Path):
    """Yield parsed candidate dicts one at a time from a JSONL or JSON array file."""
    with open(path, "r", encoding="utf-8") as f:
        first_char = f.read(1)
        f.seek(0)
        if first_char == "[":
            # JSON array — load whole file (used for small sample files)
            for candidate in json.load(f):
                yield candidate
        else:
            # JSONL — stream line by line (used for large candidates.jsonl)
            for line in f:
                line = line.strip()
                if line:
                    yield json.loads(line)


def rank(candidates_path: Path, out_path: Path, top_n: int = 100) -> list[dict]:
    """
    Score all candidates, return top_n sorted by score descending.
    Writes the submission CSV to out_path.
    """
    print(f"Scoring candidates from {candidates_path} …", file=sys.stderr)

    scored = []
    skipped_honeypots = 0
    total = 0

    for i, candidate in enumerate(stream_candidates(candidates_path)):
        total += 1
        result = score_candidate(candidate)
        if result is None:
            skipped_honeypots += 1
            continue
        scored.append(result)

        if (i + 1) % 10_000 == 0:
            print(f"  processed {i+1:,} candidates …", file=sys.stderr)

    print(
        f"Done. {total:,} processed, {skipped_honeypots} honeypots dropped, "
        f"{len(scored):,} valid candidates scored.",
        file=sys.stderr,
    )

    # Sort using the rounded score (4dp) to match what's written to CSV,
    # so tie-breaking on candidate_id is consistent with the output file.
    scored.sort(key=lambda r: (-round(r["final_score"], 4), r["candidate_id"]))
    top = scored[:top_n]

    _write_csv(top, out_path)
    print(f"Submission written to {out_path}", file=sys.stderr)
    return top


def _write_csv(top: list[dict], out_path: Path) -> None:
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        for rank_pos, row in enumerate(top, start=1):
            writer.writerow([
                row["candidate_id"],
                rank_pos,
                f"{row['final_score']:.4f}",
                row["reasoning"],
            ])


def main():
    parser = argparse.ArgumentParser(description="Redrob candidate ranker")
    parser.add_argument("--candidates", required=True, help="Path to candidates.jsonl")
    parser.add_argument("--out",        required=True, help="Output CSV path")
    parser.add_argument("--top",        type=int, default=100, help="Top N to output (default 100)")
    args = parser.parse_args()

    candidates_path = Path(args.candidates)
    out_path        = Path(args.out)

    if not candidates_path.exists():
        print(f"ERROR: {candidates_path} not found", file=sys.stderr)
        sys.exit(1)

    rank(candidates_path, out_path, top_n=args.top)


if __name__ == "__main__":
    main()
