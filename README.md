# Redrob Candidate Ranker

Intelligent candidate ranking system for the Redrob Hackathon — **Senior AI Engineer** JD.

## Reproduce the submission

```bash
pip install -r requirements.txt
python rank.py --candidates ../candidates.jsonl --out submission.csv
```

Runs in ~30 seconds on CPU. No GPU or network required.

## Validate the output

```bash
python ../validate_submission.py submission.csv
```

## Run the Streamlit demo

```bash
streamlit run app.py
```

## Project structure

```
redrob-ranker/
├── rank.py                    # Main CLI entrypoint
├── config.py                  # All weights & constants (tune here)
├── app.py                     # Streamlit sandbox demo
├── requirements.txt
├── submission_metadata.yaml
└── scorer/
    ├── skill_scorer.py        # JD skill match (proficiency + duration)
    ├── career_scorer.py       # Title fit, consulting penalty, trajectory
    ├── experience_scorer.py   # 5–9 yr sweet spot curve
    ├── location_scorer.py     # India cities + relocation
    ├── education_scorer.py    # Institution tier scoring
    └── signal_scorer.py       # Platform signals + honeypot detection
```

## Scoring formula

```
final_score = (
    skill_score  * 0.35 +
    career_score * 0.25 +
    exp_score    * 0.15 +
    loc_score    * 0.10 +
    sig_score    * 0.10 +
    edu_score    * 0.05
)
```

Honeypot candidates (impossible profiles) are dropped before scoring.
