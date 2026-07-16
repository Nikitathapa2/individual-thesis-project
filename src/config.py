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

