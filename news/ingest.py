"""
Ingestion: pull from every enabled source, de-duplicate, and persist new
articles as ``status='pending'`` for the classification stage to pick up.

De-duplication is two-layered:
  1. ``url_hash``  - exact same article (after stripping tracking params).
  2. ``content_hash`` - same headline+lead from a different URL (syndication).
Both are enforced by a UNIQUE index / pre-check so re-running is safe and cheap.
"""

from . import config, db
from .gazetteer import NEPAL_MENTION_TERMS
from .processing.clean import clean_article, is_valid
from .sources import build_sources


def _mentions_nepal(article) -> bool:
    blob = f"{article.title} {article.description} {article.content}".lower()
    return any(term in blob for term in NEPAL_MENTION_TERMS)


def ingest_all(conn=None):
    """Fetch from all sources into the DB. Returns a summary dict.

    Accepts an optional open connection so the pipeline can run ingest inside its
    own run-level transaction; otherwise it opens/closes its own.
    """
    own = conn is None
    conn = conn or db.connect()
    summary = {"fetched": 0, "new": 0, "duplicates": 0, "skipped": 0, "errors": 0,
               "by_source": {}}
    try:
        for source in build_sources():
            src_stat = {"fetched": 0, "new": 0, "error": None}
            try:
                articles = source.fetch()
            except Exception as exc:
                summary["errors"] += 1
                src_stat["error"] = str(exc)[:300]
                summary["by_source"][source.name] = src_stat
                db.log(conn, None, "ingest", "failed",
                       f"{source.name}: {src_stat['error']}")
                conn.commit()
                continue

            source_id = db.get_or_create_source(
                conn, source.name, source.kind, source.ref, source.language)

            for art in articles:
                summary["fetched"] += 1
                src_stat["fetched"] += 1

                if config.REQUIRE_NEPAL_MENTION and not _mentions_nepal(art):
                    summary["skipped"] += 1
                    continue

                cleaned = clean_article({
                    "title": art.title, "description": art.description,
                    "content": art.content})
                if not is_valid(cleaned):
                    summary["skipped"] += 1
                    continue

                if _is_duplicate(conn, art.url_hash, art.content_hash):
                    summary["duplicates"] += 1
                    continue

                _insert_article(conn, source_id, art, cleaned)
                summary["new"] += 1
                src_stat["new"] += 1

            summary["by_source"][source.name] = src_stat
            conn.commit()
    finally:
        if own:
            conn.close()
    return summary


def _is_duplicate(conn, url_hash, content_hash):
    row = conn.execute(
        "SELECT 1 FROM articles WHERE url_hash=? OR (content_hash=? AND ?<>'') "
        "LIMIT 1", (url_hash, content_hash, content_hash)).fetchone()
    return row is not None


def _insert_article(conn, source_id, art, cleaned):
    conn.execute(
        """INSERT INTO articles
           (source_id, url, url_hash, content_hash, title, description, content,
            author, source_name, published_at, image_url, language, raw_json,
            fetched_at, status, retries)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?, 'pending', 0)""",
        (source_id, art.url, art.url_hash, art.content_hash,
         cleaned["title"], cleaned["description"], cleaned["content"],
         art.author, art.source_name, art.published_at, art.image_url,
         art.language, db.jdump(art.raw), db.utcnow()))
    article_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
    db.log(conn, article_id, "ingest", "success", f"from {art.source_name}")


if __name__ == "__main__":
    db.init_db()
    result = ingest_all()
    print("Ingest summary:", result)
