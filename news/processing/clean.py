"""
Text cleaning / normalization for news articles (English + Nepali).

News providers hand back HTML fragments, boilerplate ("[+1234 chars]" from
NewsAPI), collapsed whitespace, and mixed scripts. This module produces a clean
``combined_text`` field the classifier and extractor both read from, while
preserving Devanagari so Nepali articles survive.
"""

import re
import unicodedata

from .. import config

_TAG_RE = re.compile(r"<[^>]+>")
_NEWSAPI_TRUNC_RE = re.compile(r"\[\+\d+\s*chars\]")
_WS_RE = re.compile(r"\s+")
_URL_RE = re.compile(r"https?://\S+")


def normalize_text(text: str) -> str:
    """Unicode-normalize, strip HTML/URLs/provider junk, collapse whitespace.

    Devanagari (Nepali) is intentionally kept - we only normalize form (NFC),
    not transliterate, so Nepali-language articles remain intact for the
    lexicon (which includes Romanized terms) and any future Nepali model.
    """
    if not text:
        return ""
    text = unicodedata.normalize("NFC", str(text))
    text = _TAG_RE.sub(" ", text)
    text = _URL_RE.sub(" ", text)
    text = _NEWSAPI_TRUNC_RE.sub(" ", text)
    text = text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&#39;", "'")
    text = _WS_RE.sub(" ", text)
    return text.strip()


def clean_article(row) -> dict:
    """Given an article dict/Row, return cleaned title/description/content plus a
    single ``combined_text`` used for classification & extraction.

    ``row`` may be a sqlite3.Row or a plain dict; both support ``[]`` access.
    """
    def g(key):
        try:
            return row[key]
        except (KeyError, IndexError, TypeError):
            return ""

    title = normalize_text(g("title"))
    description = normalize_text(g("description"))
    content = normalize_text(g("content"))

    # Prefer the richest text but avoid double-counting when content == description.
    parts = [title, description]
    if content and content != description:
        parts.append(content)
    combined = " ".join(p for p in parts if p).strip()

    return {
        "title": title,
        "description": description,
        "content": content,
        "combined_text": combined,
    }


def is_valid(cleaned: dict) -> bool:
    """Minimal quality gate: enough title + body to be worth classifying."""
    return (len(cleaned["title"]) >= config.MIN_TITLE_CHARS
            and len(cleaned["combined_text"]) >= config.MIN_CONTENT_CHARS)
