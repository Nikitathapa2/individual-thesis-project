"""
RSS provider - free, no API key. Covers Google News search feeds and direct
outlet feeds (including Nepali-language ones NewsAPI's free tier can't reach).

Uses ``feedparser`` for robust feed parsing and strips HTML from summaries so
the stored text is clean. Publish dates are normalized to ISO8601 UTC.
"""

import calendar
import re
from datetime import datetime, timezone

import feedparser

from .base import NewsSource, RawArticle

_TAG_RE = re.compile(r"<[^>]+>")


def _strip_html(text: str) -> str:
    if not text:
        return ""
    text = _TAG_RE.sub(" ", text)
    text = text.replace("&nbsp;", " ").replace("&amp;", "&")
    return re.sub(r"\s+", " ", text).strip()


def _to_iso(entry) -> str:
    tm = entry.get("published_parsed") or entry.get("updated_parsed")
    if not tm:
        return ""
    dt = datetime.fromtimestamp(calendar.timegm(tm), tz=timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


class RSSSource(NewsSource):
    kind = "rss"

    def __init__(self, name: str, url: str, language: str = "en"):
        self._name = name
        self._url = url
        self._language = language

    @property
    def name(self):
        return self._name

    @property
    def ref(self):
        return self._url

    @property
    def language(self):
        return self._language

    def fetch(self):
        feed = feedparser.parse(self._url)
        # feedparser sets .bozo on malformed feeds but still returns entries;
        # only treat a total lack of entries + an exception as a hard failure.
        if feed.get("bozo") and not feed.entries:
            raise RuntimeError(
                f"RSS parse failed for {self._url}: {feed.get('bozo_exception')}")

        feed_title = _strip_html(feed.feed.get("title", "")) if feed.feed else ""
        out = []
        for e in feed.entries:
            link = e.get("link")
            if not link:
                continue
            summary = _strip_html(e.get("summary", "") or e.get("description", ""))
            # Google News titles look like "Headline - Outlet"; split the outlet out.
            title = _strip_html(e.get("title", ""))
            outlet = feed_title
            if " - " in title and self.kind == "rss" and "news.google" in self._url:
                head, _, tail = title.rpartition(" - ")
                title, outlet = head, tail

            image = ""
            if e.get("media_content"):
                image = e["media_content"][0].get("url", "")
            elif e.get("links"):
                for lk in e["links"]:
                    if lk.get("type", "").startswith("image"):
                        image = lk.get("href", "")
                        break

            out.append(RawArticle(
                url=link,
                title=title,
                description=summary,
                content=summary,
                author=_strip_html(e.get("author", "")),
                source_name=outlet or self._name,
                published_at=_to_iso(e),
                image_url=image,
                language=self._language,
                raw={"id": e.get("id", ""), "feed": self._url},
            ))
        return out
