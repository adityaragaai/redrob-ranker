"""
Streamlit sandbox demo for the Redrob Candidate Ranker.
Accepts a small JSON/JSONL candidate sample, runs the ranker, shows results.
"""

import json
import io
import csv
import sys
import os
import tempfile
from pathlib import Path

import streamlit as st
import pandas as pd

# Make sure scorer modules are importable when running from this file's dir
sys.path.insert(0, os.path.dirname(__file__))

from rank import score_candidate, _write_csv


st.set_page_config(
    page_title="Redrob Candidate Ranker",
    page_icon="🎯",
    layout="wide",
)

st.title("🎯 Redrob Candidate Ranker")
st.caption("Senior AI Engineer — Founding Team @ Redrob AI (Series A)")

st.markdown("""
Upload a candidate file (`.jsonl` or `.json` array, ≤500 candidates) and the ranker
will score and rank them against the JD in seconds.
""")

# ── Sidebar: weight controls ──────────────────────────────────────────────────
with st.sidebar:
    st.header("Scoring Weights")
    st.caption("Adjust and re-run to experiment with different weight sets.")
    w_skill  = st.slider("Skills match",   0.0, 1.0, 0.35, 0.05)
    w_career = st.slider("Career fit",     0.0, 1.0, 0.25, 0.05)
    w_exp    = st.slider("Experience",     0.0, 1.0, 0.15, 0.05)
    w_loc    = st.slider("Location",       0.0, 1.0, 0.10, 0.05)
    w_edu    = st.slider("Education",      0.0, 1.0, 0.05, 0.05)
    w_sig    = st.slider("Platform signals", 0.0, 1.0, 0.10, 0.05)

    total = w_skill + w_career + w_exp + w_loc + w_edu + w_sig
    if abs(total - 1.0) > 0.01:
        st.warning(f"Weights sum to {total:.2f} — they will be auto-normalized.")


# ── File upload ───────────────────────────────────────────────────────────────
uploaded = st.file_uploader(
    "Upload candidates (.jsonl or .json)",
    type=["jsonl", "json"],
)

use_sample = st.checkbox("Use built-in sample (sample_candidates.json)", value=not bool(uploaded))

# ── Load candidates ───────────────────────────────────────────────────────────
def load_candidates(file_bytes: bytes, filename: str) -> list[dict]:
    text = file_bytes.decode("utf-8")
    if filename.endswith(".jsonl"):
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    else:
        data = json.loads(text)
        return data if isinstance(data, list) else [data]


candidates = []
error = None

if use_sample:
    sample_path = Path(__file__).parent.parent / "sample_candidates.json"
    if sample_path.exists():
        with open(sample_path) as f:
            candidates = json.load(f)
        st.info(f"Loaded {len(candidates)} sample candidates.")
    else:
        st.warning("sample_candidates.json not found. Please upload a file.")
elif uploaded:
    try:
        candidates = load_candidates(uploaded.read(), uploaded.name)
        st.success(f"Loaded {len(candidates)} candidates from {uploaded.name}.")
    except Exception as e:
        error = str(e)
        st.error(f"Failed to parse file: {e}")

# ── Run ranker ────────────────────────────────────────────────────────────────
if candidates and not error:
    if st.button("▶ Run Ranker", type="primary"):
        # Normalize weights
        weights = {
            "skill": w_skill, "career": w_career, "experience": w_exp,
            "location": w_loc, "education": w_edu, "signals": w_sig,
        }
        total = sum(weights.values()) or 1.0
        weights = {k: v / total for k, v in weights.items()}

        # Monkey-patch config weights for this run
        import config
        config.WEIGHTS.update(weights)

        with st.spinner("Scoring candidates …"):
            results = []
            honeypots_dropped = 0
            for c in candidates:
                r = score_candidate(c)
                if r is None:
                    honeypots_dropped += 1
                else:
                    results.append(r)

            results.sort(key=lambda r: (-r["final_score"], r["candidate_id"]))
            top100 = results[:100]

        st.success(
            f"Ranked {len(results)} candidates "
            f"({honeypots_dropped} honeypot(s) dropped). "
            f"Showing top {min(len(top100), len(results))}."
        )

        # ── Results table ─────────────────────────────────────────────────────
        rows = []
        for i, row in enumerate(top100, 1):
            rows.append({
                "Rank":         i,
                "Candidate ID": row["candidate_id"],
                "Score":        f"{row['final_score']:.4f}",
                "Skills":       f"{row['_skill']:.2f}",
                "Career":       f"{row['_career']:.2f}",
                "Exp":          f"{row['_exp']:.2f}",
                "Loc":          f"{row['_loc']:.2f}",
                "Edu":          f"{row['_edu']:.2f}",
                "Signals":      f"{row['_signals']:.2f}",
                "Reasoning":    row["reasoning"],
            })

        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)

        # ── Download button ───────────────────────────────────────────────────
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        for i, row in enumerate(top100, 1):
            writer.writerow([
                row["candidate_id"], i,
                f"{row['final_score']:.4f}",
                row["reasoning"],
            ])

        st.download_button(
            label="⬇ Download submission.csv",
            data=buf.getvalue(),
            file_name="submission.csv",
            mime="text/csv",
        )

        # ── Score distribution ────────────────────────────────────────────────
        st.subheader("Score distribution (top results)")
        score_df = pd.DataFrame({
            "Rank":  range(1, len(top100) + 1),
            "Score": [r["final_score"] for r in top100],
        })
        st.line_chart(score_df.set_index("Rank"))
