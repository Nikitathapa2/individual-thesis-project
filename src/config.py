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

# --- File paths ---------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")
CLEAN_DIR = os.path.join(DATA_DIR, "clean")

RAW_COMMENTS_CSV = os.path.join(RAW_DIR, "raw_comments.csv")
RAW_COMMENTS_2025_CSV = os.path.join(RAW_DIR, "raw_comments_2025.csv")
CLEAN_COMMENTS_CSV = os.path.join(CLEAN_DIR, "clean_comments.csv")

