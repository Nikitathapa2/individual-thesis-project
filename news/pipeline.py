"""
Pipeline orchestration.

``run_pipeline()`` performs one full pass:
  1. ingest new articles from all sources
  2. classify every ``pending`` (and retry-eligible ``failed``) article
  3. for Protest articles, extract the structured event
  4. record a ``pipeline_runs`` row + per-article ``processing_logs``

It is idempotent and safe to run on a schedule or on demand. Failures on a single
article are caught, logged, and the article's ``retries`` counter is bumped so a
later pass retries it (up to ``config.MAX_RETRIES``) - nothing blocks the batch.
"""

from . import config, db
from .ingest import ingest_all
from .processing.classify import get_classifier
from .processing.clean import clean_article
from .processing.extract import extract_event


def _pending_articles(conn, limit):
    """Articles needing classification: never-classified, or failed under the
    retry cap. Newest first so the dashboard fills with fresh news quickly."""
    return conn.execute(
        """SELECT * FROM articles
           WHERE status='pending'
              OR (status='failed' AND retries < ?)
           ORDER BY COALESCE(published_at, fetched_at) DESC
           LIMIT ?""", (config.MAX_RETRIES, limit)).fetchall()


def classify_pending(conn, limit=None, clf=None):
    """Classify + extract the pending backlog. Returns (classified, protest, errors)."""
    limit = limit or config.MAX_ARTICLES_PER_RUN
    clf = clf or get_classifier()
    rows = _pending_articles(conn, limit)

    classified = protest = errors = 0
    for row in rows:
        aid = row["id"]
        try:
            cleaned = clean_article(row)
            result = clf.classify(cleaned["combined_text"])

            # upsert classification (a retry overwrites the previous verdict)
            conn.execute("DELETE FROM classifications WHERE article_id=?", (aid,))
            conn.execute(
                """INSERT INTO classifications
                   (article_id, label, protest_prob, confidence, method,
                    keywords, reasoning, classified_at)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (aid, result.label, result.protest_prob, result.confidence,
                 result.method, db.jdump(result.keywords), result.reasoning,
                 db.utcnow()))
            db.log(conn, aid, "classify", "success",
                   f"{result.label} p={result.protest_prob}")

            if result.label == "protest":
                _extract_and_store(conn, aid, cleaned["combined_text"],
                                   row["published_at"])
                protest += 1

            conn.execute("UPDATE articles SET status='classified' WHERE id=?", (aid,))
            classified += 1
        except Exception as exc:
            errors += 1
            conn.execute(
                "UPDATE articles SET status='failed', retries=retries+1 WHERE id=?",
                (aid,))
            db.log(conn, aid, "classify", "failed", str(exc)[:300])
        conn.commit()
    return classified, protest, errors


def _extract_and_store(conn, article_id, text, published_at):
    try:
        ev = extract_event(text, published_at)
        conn.execute("DELETE FROM protest_events WHERE article_id=?", (article_id,))
        conn.execute(
            """INSERT INTO protest_events
               (article_id, location, latitude, longitude, event_date,
                organizations, parties, participants, protest_type, main_issue,
                violence_level, extracted_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (article_id, ev.location, ev.latitude, ev.longitude, ev.event_date,
             db.jdump(ev.organizations), db.jdump(ev.parties), ev.participants,
             ev.protest_type, ev.main_issue, ev.violence_level, db.utcnow()))
        db.log(conn, article_id, "extract", "success",
               f"loc={ev.location} type={ev.protest_type} viol={ev.violence_level}")
    except Exception as exc:
        db.log(conn, article_id, "extract", "failed", str(exc)[:300])


def run_pipeline(trigger="manual", limit=None):
    """One full pass: ingest -> classify -> extract, wrapped in a run record."""
    db.init_db()
    conn = db.connect()
    run_id = conn.execute(
        "INSERT INTO pipeline_runs(trigger, started_at) VALUES (?,?)",
        (trigger, db.utcnow())).lastrowid
    conn.commit()

    summary = {"run_id": run_id, "trigger": trigger}
    try:
        ing = ingest_all(conn)
        classified, protest, errors = classify_pending(conn, limit)
        summary.update(fetched=ing["fetched"], new_articles=ing["new"],
                       duplicates=ing["duplicates"], skipped=ing["skipped"],
                       classified=classified, protest_found=protest,
                       errors=errors + ing["errors"], by_source=ing["by_source"])
        conn.execute(
            """UPDATE pipeline_runs SET finished_at=?, fetched=?, new_articles=?,
               classified=?, protest_found=?, errors=?, note=? WHERE id=?""",
            (db.utcnow(), ing["fetched"], ing["new"], classified, protest,
             errors + ing["errors"],
             f"{ing['new']} new, {ing['duplicates']} dup", run_id))
        conn.commit()
    finally:
        conn.close()
    return summary


if __name__ == "__main__":
    import json
    print(json.dumps(run_pipeline("manual"), indent=2, ensure_ascii=False))
