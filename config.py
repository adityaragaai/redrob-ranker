# All tunable constants derived from reading the JD carefully.
# Tweak weights here without touching scorer logic.

# ── Scoring component weights (must sum to 1.0) ──────────────────────────────
WEIGHTS = {
    "skill":      0.35,
    "career":     0.25,
    "experience": 0.15,
    "location":   0.10,
    "education":  0.05,
    "signals":    0.10,  # additive bonus/penalty, not a multiplier
}

# ── Experience sweet spot (years) ────────────────────────────────────────────
EXP_IDEAL_MIN = 5
EXP_IDEAL_MAX = 9

# ── JD Required skills (must-haves) ──────────────────────────────────────────
# Each entry: (canonical_name, [keyword variants])
SKILLS_REQUIRED = [
    ("embeddings",        ["embedding", "embeddings", "sentence-transformer", "sentence_transformer",
                           "sentence transformers", "bge", "e5", "openai embeddings", "dense retrieval",
                           "semantic search", "vector embedding", "text embedding", "ada", "instructor"]),
    ("vector_db",         ["vector database", "vector db", "faiss", "pinecone", "weaviate", "qdrant",
                           "milvus", "opensearch", "elasticsearch", "pgvector", "chroma", "annoy",
                           "hnswlib", "approximate nearest neighbor", "ann", "vector index", "vector store"]),
    ("python",            ["python"]),
    ("ranking_retrieval", ["ranking", "retrieval", "information retrieval", "search ranking",
                           "bm25", "hybrid search", "hybrid retrieval", "reranking", "re-ranking",
                           "learning to rank", "ltr", "reciprocal rank fusion", "rrf",
                           "sparse retrieval", "dense retrieval", "colbert", "splade"]),
    ("eval_frameworks",   ["ndcg", "mrr", "map", "mean average precision", "mean reciprocal rank",
                           "precision@", "recall@", "evaluation framework", "offline evaluation",
                           "a/b test", "ab test", "online evaluation", "ranking evaluation"]),
    ("nlp_ir",            ["nlp", "natural language processing", "information retrieval", "ir",
                           "text mining", "language model", "transformer", "bert", "roberta",
                           "language understanding", "named entity"]),
]

# ── JD Nice-to-have skills ────────────────────────────────────────────────────
SKILLS_BONUS = [
    ("llm_finetuning",    ["fine-tuning", "finetuning", "fine tuning", "lora", "qlora", "peft",
                           "rlhf", "sft", "instruction tuning", "llm training", "model training"]),
    ("ltr_models",        ["xgboost", "lightgbm", "learning to rank", "ltr", "lambdamart",
                           "ranknet", "listwise", "pairwise", "pointwise"]),
    ("distributed",       ["distributed systems", "kafka", "spark", "flink", "ray", "dask",
                           "large scale", "high throughput", "low latency", "scalable"]),
    ("open_source",       ["open source", "open-source", "github", "contributor", "maintainer",
                           "published", "paper", "arxiv", "conference"]),
]

# ── Penalized skill patterns (LangChain-only, shallow AI) ────────────────────
# If a candidate's ONLY AI skills are these with < 24 months experience, penalize
SHALLOW_AI_KEYWORDS = [
    "langchain", "llamaindex", "llama index", "chatgpt api", "openai api",
    "gpt wrapper", "prompt engineering", "chatbot",
]

# ── Title scoring map ─────────────────────────────────────────────────────────
# Score 0.0-1.0 based on how well the title matches the JD role
TITLE_SCORES = {
    # Exact / near-exact matches
    "senior ai engineer":               1.00,
    "ai engineer":                      0.95,
    "senior machine learning engineer": 0.95,
    "machine learning engineer":        0.90,
    "ml engineer":                      0.90,
    "applied scientist":                0.88,
    "applied ml engineer":              0.88,
    "senior ml engineer":               0.93,
    "staff ml engineer":                0.92,
    "principal ml engineer":            0.88,
    "nlp engineer":                     0.85,
    "search engineer":                  0.90,
    "ranking engineer":                 0.90,
    "recommendation engineer":          0.85,
    "data scientist":                   0.70,
    "senior data scientist":            0.72,
    "research engineer":                0.65,
    "ml research engineer":             0.68,
    # Adjacent but weaker
    "backend engineer":                 0.35,
    "software engineer":                0.30,
    "data engineer":                    0.40,
    "analytics engineer":               0.38,
    "full stack engineer":              0.25,
    "frontend engineer":                0.15,
    "devops engineer":                  0.20,
    "product manager":                  0.10,
}

# Title keywords that boost score even if not exact match
TITLE_BOOST_KEYWORDS = [
    "machine learning", "ml", "ai", "artificial intelligence",
    "nlp", "search", "ranking", "retrieval", "recommendation",
    "deep learning", "neural", "language model",
]

TITLE_PENALTY_KEYWORDS = [
    "intern", "junior", "fresher", "trainee",
]

# ── Consulting firm blacklist (from JD) ──────────────────────────────────────
CONSULTING_FIRMS = {
    "tcs", "tata consultancy", "infosys", "wipro", "accenture",
    "cognizant", "capgemini", "hcl", "hcl technologies", "hexaware",
    "mphasis", "mindtree", "l&t infotech", "ltimindtree", "tech mahindra",
    "niit technologies", "mastech", "zensar", "persistent systems",
    "cyient", "birlasoft", "mphasis", "sonata software",
}

# ── India cities that match the JD ───────────────────────────────────────────
PREFERRED_CITIES = {
    "pune", "noida", "hyderabad", "mumbai", "bangalore", "bengaluru",
    "delhi", "gurugram", "gurgaon", "chennai", "kolkata", "india",
}

# ── Education tier weights ────────────────────────────────────────────────────
EDUCATION_TIER_SCORES = {
    "tier_1": 1.00,
    "tier_2": 0.80,
    "tier_3": 0.55,
    "tier_4": 0.25,
    "unknown": 0.45,
}

# ── Relevant CS/ML fields of study ───────────────────────────────────────────
RELEVANT_FIELDS = [
    "computer science", "cs", "artificial intelligence", "machine learning",
    "data science", "information technology", "software engineering",
    "electronics", "mathematics", "statistics", "computational",
    "information systems", "engineering",
]

# ── Behavioural signal thresholds ────────────────────────────────────────────
NOTICE_IDEAL_MAX_DAYS   = 30   # prefer candidates who can join fast
NOTICE_PENALTY_DAYS     = 90   # notice > 90 days is a concern
GITHUB_GOOD_SCORE       = 50   # github_activity_score >= this is good
LAST_ACTIVE_GOOD_DAYS   = 90   # active within last 90 days is good
LAST_ACTIVE_BAD_DAYS    = 365  # inactive > 1 year is a red flag

# ── Honeypot detection thresholds ────────────────────────────────────────────
# Expert/advanced skill claimed with 0 months of use
HONEYPOT_SKILL_PROFICIENCY_THRESHOLD = "advanced"
HONEYPOT_MAX_ZERO_DURATION_EXPERT_SKILLS = 3  # more than this → likely honeypot

# Duration mismatch: stated duration vs calculated from dates (months tolerance)
HONEYPOT_DURATION_MISMATCH_MONTHS = 24
