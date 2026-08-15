"""
Configuration for the automated news pipeline.

Kept separate from src/config.py (which owns the YouTube-comment thesis pipeline)
so the two feature areas don't step on each other.
"""

import os

# --- paths --------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
NEWS_DATA_DIR = os.path.join(DATA_DIR, "news")
DB_PATH = os.environ.get("NEWS_DB_PATH", os.path.join(NEWS_DATA_DIR, "news.db"))

# Reuse the fine-tuned MuRIL classifier trained in Stage 6 of the thesis.
MURIL_MODEL_DIR = os.path.join(PROJECT_ROOT, "models", "muril")

# --- news sources -------------------------------------------------------------
#
# SOURCE 1 — NewsAPI  (https://newsapi.org)
#   Needs a free API key. Sign up at newsapi.org → "Get API Key" (free Developer plan).
#   Free limits: 100 requests/day, results delayed ~24 h, English only.
#   Set the key as an environment variable:
#       $env:NEWSAPI_KEY = "your_key_here"     (PowerShell)
#   Without a key, NewsAPI is silently skipped and only RSS runs.
#
NEWSAPI_KEY = os.environ.get("NEWSAPI_KEY", "")
NEWSAPI_ENDPOINT = "https://newsapi.org/v2/everything"
NEWSAPI_QUERIES = [
    'Nepal AND (protest OR strike OR bandh OR demonstration OR rally OR andolan)',
    'Kathmandu AND (protest OR clash OR "road block" OR chakkajam)',
    'Nepal AND ("Gen Z" OR youth) AND protest',
]
NEWSAPI_PAGE_SIZE = 50      # max 100 on the free tier
NEWSAPI_LANGUAGES = ["en"]  # free tier English-only

#
# SOURCE 2 — RSS feeds  (completely free, no key needed)
#   feedparser fetches these like a normal browser request.
#   Add / remove entries freely — each is (display_name, url, language_code).
#
RSS_FEEDS = [
    # Google News search RSS — pulls from hundreds of outlets automatically.
    # "when:7d" = only articles from the last 7 days.
    ("Google News - Nepal protest",
     "https://news.google.com/rss/search?q=Nepal+protest+when:7d&hl=en-US&gl=US&ceid=US:en",
     "en"),
    ("Google News - Nepal bandh",
     "https://news.google.com/rss/search?q=Nepal+bandh+OR+strike+when:7d&hl=en-US&gl=US&ceid=US:en",
     "en"),
    # Direct Nepali outlet RSS feeds.
    ("The Kathmandu Post - National",
     "https://kathmandupost.com/rss", "en"),
    ("OnlineKhabar English",
     "https://english.onlinekhabar.com/feed", "en"),
    ("Ratopati (Nepali)",
     "https://www.ratopati.com/feed", "ne"),
]

# Toggle each source type without deleting config above.
ENABLE_NEWSAPI = os.environ.get("NEWS_ENABLE_NEWSAPI", "1") == "1"
ENABLE_RSS = os.environ.get("NEWS_ENABLE_RSS", "1") == "1"

# Drop articles that never mention Nepal (Google News searches can drift off-topic).
REQUIRE_NEPAL_MENTION = True

# --- classification -----------------------------------------------------------
# Decision threshold: articles with protest_prob >= this are labelled "protest".
PROTEST_THRESHOLD = float(os.environ.get("NEWS_PROTEST_THRESHOLD", "0.5"))

# Blend weights: MuRIL score + lexicon score → final probability.
# If MuRIL fails to load, the lexicon score is used alone (weight becomes 1.0).
MURIL_WEIGHT = 0.6
LEXICON_WEIGHT = 0.4
MURIL_MAX_LEN = 128     # must match the model's training config

# --- scheduler ----------------------------------------------------------------
FETCH_INTERVAL_MINUTES = int(os.environ.get("NEWS_FETCH_INTERVAL", "20"))
RUN_ON_START = os.environ.get("NEWS_RUN_ON_START", "1") == "1"
MAX_ARTICLES_PER_RUN = int(os.environ.get("NEWS_MAX_PER_RUN", "120"))
MAX_RETRIES = 3

# --- cleaning -----------------------------------------------------------------
MIN_TITLE_CHARS = 8
MIN_CONTENT_CHARS = 40
