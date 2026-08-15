"""
Pluggable news sources.

Every provider returns a list of ``RawArticle`` (see ``base``) so the ingest
layer is provider-agnostic. Add a new provider by writing one class that
subclasses ``NewsSource`` and yields ``RawArticle`` objects, then list it in
``build_sources()`` below - nothing else in the pipeline changes.
"""

from .. import config
from .base import NewsSource, RawArticle
from .newsapi import NewsAPISource
from .rss import RSSSource

__all__ = ["NewsSource", "RawArticle", "build_sources"]


def build_sources():
    """Instantiate the enabled sources from config into a flat list."""
    sources = []
    if config.ENABLE_NEWSAPI and config.NEWSAPI_KEY:
        for query in config.NEWSAPI_QUERIES:
            sources.append(NewsAPISource(query))
    if config.ENABLE_RSS:
        for name, url, lang in config.RSS_FEEDS:
            sources.append(RSSSource(name, url, lang))
    return sources
