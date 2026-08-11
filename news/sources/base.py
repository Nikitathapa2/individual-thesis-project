"""
Shared types for news sources.

``RawArticle`` is the normalized shape every provider must emit; ingest never
sees provider-specific JSON. ``NewsSource`` is the one-method interface a new
provider implements.
"""

import hashlib
import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit, urlunsplit


def normalize_url(url: str) -> str:
    """Strip tracking params / fragments so the same article dedupes to one row."""
    if not url:
        return ""
    parts = urlsplit(url.strip())
    # drop query (utm_*, etc.) and fragment; lowercase host; drop trailing slash
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, "", ""))


def sha1(text: str) -> str:
    return hashlib.sha1((text or "").encode("utf-8", "ignore")).hexdigest()


@dataclass
class RawArticle:
    """A single article, normalized across providers."""
    url: str
    title: str = ""
    description: str = ""
    content: str = ""
    author: str = ""
    source_name: str = ""            # outlet, e.g. "The Kathmandu Post"
    published_at: str = ""           # ISO8601 UTC if the provider gives it
    image_url: str = ""
    language: str = "en"
    raw: dict = field(default_factory=dict)

    @property
    def url_hash(self) -> str:
        return sha1(normalize_url(self.url))

    @property
    def content_hash(self) -> str:
        # title+description collapsed to alnum, for near-duplicate detection
        blob = f"{self.title} {self.description}".lower()
        blob = re.sub(r"[^a-z0-9ऀ-ॿ]+", "", blob)  # keep Devanagari
        return sha1(blob)


class NewsSource:
    """Interface: a source knows its provenance and can ``fetch()`` articles."""

    #: 'newsapi' | 'rss' - stored on the sources table
    kind = "base"

    @property
    def name(self) -> str:
        raise NotImplementedError

    @property
    def ref(self) -> str:
        """Stable identifier for this source (query text or feed URL)."""
        raise NotImplementedError

    @property
    def language(self) -> str:
        return "en"

    def fetch(self):
        """Return a list[RawArticle]. Must not raise for a single bad item;
        skip and continue so one malformed entry can't sink the whole feed."""
        raise NotImplementedError
