"""
Central configuration for the Nepal protest-detection project.

Edit the values here rather than hard-coding them inside the scripts.
"""

import os


def _load_dotenv():
    """Load KEY=VALUE lines from a .env file at the project root into os.environ,
    without needing the python-dotenv package. Existing env vars win."""
    here = os.path.dirname(os.path.abspath(__file__))
    for candidate in (
        os.path.join(os.path.dirname(here), ".env"),  # project root
        os.path.join(here, ".env"),                   # src/.env fallback
    ):
        if not os.path.exists(candidate):
            continue
        with open(candidate, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                key, value = key.strip(), value.strip().strip('"').strip("'")
                os.environ.setdefault(key, value)


_load_dotenv()

# --- YouTube Data API ---------------------------------------------------------
# Get a free key from https://console.cloud.google.com/  (enable "YouTube Data
# API v3"). Provide it via the YOUTUBE_API_KEY environment variable or a .env
# file at the project root (see .env.example). No secret is committed to source.
YOUTUBE_API_KEY = os.environ.get("YOUTUBE_API_KEY", "")

# --- Collection settings ------------------------------------------------------
# Search terms used to FIND Nepal-protest videos (2020-2024). Tune freely.
# NOTE: these define the ORIGINAL 2020-2024 collection. Do not add 2025 terms
# here; the 2025 Gen-Z wave has its own dedicated settings below so the first
# collection stays reproducible.
SEARCH_QUERIES = [
    "Nepal protest 2020",
    "Nepal Gen Z protest",
    "Enough is Enough Nepal",
    "No Not Again Nepal",
    "Nepal andolan",
    "Maitighar protest",
    "Baluwatar protest Nepal",
]

# Optionally pin specific video IDs (the part after watch?v= in a YouTube URL).
# If this list is non-empty, the collector uses these INSTEAD of searching.
VIDEO_IDS = [
    # "dQw4w9WgXcQ",
]

MAX_VIDEOS_PER_QUERY = 15      # how many videos to pull per search term
MAX_COMMENTS_PER_VIDEO = 500   # cap comments per video (keeps quota in check)
PUBLISHED_AFTER = "2020-01-01T00:00:00Z"
PUBLISHED_BEFORE = "2025-01-01T00:00:00Z"

# --- 2025 Gen-Z protest collection (added extension) --------------------------
# The September 2025 youth-led uprising is collected separately, with its own
# search terms and its own date window (2025 into 2026), then MERGED with the
# original raw file. Keeping it separate means the original collection above is
# untouched and the existing 2,000 labels stay linked to their comments.
SEARCH_QUERIES_2025 = [
    "Nepal Gen Z protest 2025",
    "Nepal Gen Z protest",
    "Nepal protest 2025",
    "Nepal social media ban protest",
    "Nepal Gen Z andolan",
    "Nepal youth protest September 2025",
    "Kathmandu protest 2025",
    "Nepal Gen Z revolution 2025",
]
PUBLISHED_AFTER_2025 = "2025-01-01T00:00:00Z"
PUBLISHED_BEFORE_2025 = "2026-07-14T00:00:00Z"

# --- Cleaning settings (Stage 2) ----------------------------------------------
# A comment must have at least this many characters AFTER cleaning to be kept.
MIN_CHARS = 10
# ...and at least this many alphabetic "words" (filters emoji/number-only spam).
MIN_ALPHA_WORDS = 2

# Videos whose TITLE contains any of these terms are off-topic (the search for
# "Gen Z protest" pulled in Kenya / Bangladesh / Tibet protests). Comments from
# those videos are dropped. Case-insensitive substring match.
OFFTOPIC_TITLE_TERMS = [
    "kenya", "kenyan", "ruto", "gachagua", "raila", "kdf", "owidi",
    "bunge", "financebill", "finance bill", "nairobi",
    "bangladesh", "tibet", "china news", "ukraine", "pakistan",
    # Other countries' 2025 Gen-Z protest waves, kept out so the data stays Nepal-only.
    "indonesia", "jakarta", "madagascar", "philippines", "morocco", "peru",
]

# --- File paths ---------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")
CLEAN_DIR = os.path.join(DATA_DIR, "clean")
LABELED_DIR = os.path.join(DATA_DIR, "labeled")
SPLITS_DIR = os.path.join(DATA_DIR, "splits")

RAW_COMMENTS_CSV = os.path.join(RAW_DIR, "raw_comments.csv")
RAW_COMMENTS_2025_CSV = os.path.join(RAW_DIR, "raw_comments_2025.csv")
CLEAN_COMMENTS_CSV = os.path.join(CLEAN_DIR, "clean_comments.csv")
LABELED_CSV = os.path.join(LABELED_DIR, "labeled.csv")
TRAIN_CSV = os.path.join(SPLITS_DIR, "train.csv")
VAL_CSV = os.path.join(SPLITS_DIR, "val.csv")
TEST_CSV = os.path.join(SPLITS_DIR, "test.csv")

# --- Labeling settings (Stage 3) ----------------------------------------------
TARGET_LABELS = 3000   # how many comments to hand-label
LABEL_SEED = 42        # fixed shuffle so the labeling order is stable on resume

# --- Split settings (Stage 4) -------------------------------------------------
SPLIT_SEED = 42
VAL_FRAC = 0.15        # validation share
TEST_FRAC = 0.15       # test share (locked away until final evaluation)
# train share is the remainder (0.70)

# --- Transformer settings (Stage 6) -------------------------------------------
MURIL_MODEL = "google/muril-base-cased"   # primary (good at Romanized Nepali)
XLMR_MODEL = "xlm-roberta-base"           # secondary / fallback
MAX_LEN = 128          # tweets/comments are short
TRAIN_EPOCHS = 5       # fewer epochs -> less over-confident/saturated probabilities
TRAIN_BATCH = 8        # small batch keeps VRAM + peak power low (laptop GPU safety)
EVAL_BATCH = 16
# NOTE: both MuRIL (110M) and XLM-R (270M) fine-tune on the 6 GB GPU using the
# Adafactor optimizer (see OPTIMIZER below), which needs far less VRAM than AdamW.
INFER_BATCH = 8        # Stage 7 inference batch (small = low, stable VRAM on 6 GB)
LEARNING_RATE = 3e-5   # raised from 2e-5 so it actually learns
WEIGHT_DECAY = 0.01
WARMUP_RATIO = 0.1
# Label smoothing stops the model from collapsing to ~0/1 outputs, so different
# comments get genuinely different (graded) probabilities instead of ~97%/~1%.
LABEL_SMOOTHING = 0.1

# Cap GPU memory use to leave headroom (helps avoid driver "GPU is lost" trips
# on the 6 GB laptop card). 0.7 = use at most ~70% of VRAM.
GPU_MEM_FRACTION = 0.7
# Pause between GPU steps so the card isn't pegged at 100% continuously (keeps
# power draw and temperature down, which is what trips the laptop into a restart).
GPU_BREATHE_SECONDS = 0.05

# Optimizer for transformer fine-tuning. Adafactor is used instead of AdamW
# because AdamW keeps two full-size optimizer states per parameter, which makes
# the 270M XLM-R run out of the 6 GB VRAM. Adafactor stores a tiny factored state
# instead, so XLM-R fits on the GPU. Both models use it so the comparison is fair.
OPTIMIZER = "adafactor"
