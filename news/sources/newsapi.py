"""
NewsAPI (newsapi.org) provider - the /v2/everything endpoint.

Free "Developer" tier notes baked into the config: 100 requests/day, results
delayed ~24h, English-only, non-commercial. We request the most recent matching
articles per query; ingest handles dedupe so overlapping queries are fine.
"""

import requests

from .. import config
from .base import NewsSource, RawArticle


class NewsAPISource(NewsSource):
    kind = "newsapi"

    def __init__(self, query: str):
        self.query = query

    @property
    def name(self):
        return f"NewsAPI: {self.query[:40]}"

    @property
    def ref(self):
        return self.query

    @property
    def language(self):
        return config.NEWSAPI_LANGUAGES[0] if config.NEWSAPI_LANGUAGES else "en"

    def fetch(self):
        params = {
            "q": self.query,
            "language": self.language,
            "sortBy": "publishedAt",
            "pageSize": config.NEWSAPI_PAGE_SIZE,
            "apiKey": config.NEWSAPI_KEY,
        }
        try:
            resp = requests.get(config.NEWSAPI_ENDPOINT, params=params, timeout=20)
        except requests.RequestException as exc:
            raise RuntimeError(f"NewsAPI request failed: {exc}") from exc

        if resp.status_code != 200:
            # surface NewsAPI's own error message (bad key, rate limit, etc.)
            detail = ""
            try:
                detail = resp.json().get("message", "")
            except ValueError:
                pass
            raise RuntimeError(f"NewsAPI {resp.status_code}: {detail}")

        payload = resp.json()
        out = []
        for a in payload.get("articles", []):
            url = a.get("url")
            if not url:
                continue
            src = a.get("source") or {}
            out.append(RawArticle(
                url=url,
                title=a.get("title") or "",
                description=a.get("description") or "",
                content=a.get("content") or a.get("description") or "",
                author=a.get("author") or "",
                source_name=src.get("name") or "",
                published_at=a.get("publishedAt") or "",
                image_url=a.get("urlToImage") or "",
                language=self.language,
                raw=a,
            ))
        return out
