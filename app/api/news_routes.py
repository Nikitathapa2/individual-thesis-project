"""
FastAPI router for the automated news pipeline (mounted by ``main.py``).

All endpoints are read-only over the SQLite DB except ``POST /api/news/refresh``,
which triggers a pipeline pass in the background. The router also owns starting
the APScheduler job on FastAPI startup, so running the API is enough to keep news
flowing in - no separate worker process required (though ``python -m
news.scheduler`` still works if you'd rather run it out-of-band).
"""

import os
import sys

from fastapi import APIRouter, BackgroundTasks, Query

# make the top-level ``news`` package importable (project root is two levels up)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from news import config as news_config  # noqa: E402
from news import db  # noqa: E402
from news.pipeline import run_pipeline  # noqa: E402

router = APIRouter(prefix="/api/news", tags=["news"])


# --- serialization helpers ----------------------------------------------------
def _row_to_article(r):
    """Flatten an articles JOIN classifications (JOIN protest_events) row."""
    out = {
        "id": r["id"],
        "url": r["url"],
        "title": r["title"],
        "description": r["description"],
        "author": r["author"],
        "source_name": r["source_name"],
        "published_at": r["published_at"],
        "image_url": r["image_url"],
        "language": r["language"],
        "status": r["status"],
    }
    keys = r.keys()
    if "label" in keys and r["label"] is not None:
        out["classification"] = {
            "label": r["label"],
            "protest_prob": r["protest_prob"],
            "confidence": r["confidence"],
            "method": r["method"],
            "keywords": db.jload(r["keywords"], []),
            "reasoning": r["reasoning"],
        }
    if "location" in keys and r["location"] is not None:
        out["event"] = {
            "location": r["location"],
            "latitude": r["latitude"],
            "longitude": r["longitude"],
            "event_date": r["event_date"],
            "organizations": db.jload(r["organizations"], []),
            "parties": db.jload(r["parties"], []),
            "participants": r["participants"],
            "protest_type": r["protest_type"],
            "main_issue": r["main_issue"],
            "violence_level": r["violence_level"],
        }
    return out


_BASE_SELECT = """
    SELECT a.*, c.label, c.protest_prob, c.confidence, c.method, c.keywords,
           c.reasoning, e.location, e.latitude, e.longitude, e.event_date,
           e.organizations, e.parties, e.participants, e.protest_type,
           e.main_issue, e.violence_level
    FROM articles a
    LEFT JOIN classifications c ON c.article_id = a.id
    LEFT JOIN protest_events e ON e.article_id = a.id
"""


def _query_articles(kind=None, q="", location="", source="", date_from="",
                    date_to="", limit=100, offset=0):
    where, params = [], []
    if kind == "protest":
        where.append("c.label = 'protest'")
    elif kind == "non-protest":
        where.append("c.label = 'non-protest'")
    if q.strip():
        where.append("(a.title LIKE ? OR a.description LIKE ? OR a.content LIKE ?)")
        params += [f"%{q}%"] * 3
    if location.strip():
        where.append("e.location LIKE ?")
        params.append(f"%{location}%")
    if source.strip():
        where.append("a.source_name LIKE ?")
        params.append(f"%{source}%")
    if date_from:
        where.append("COALESCE(a.published_at, a.fetched_at) >= ?")
        params.append(date_from)
    if date_to:
        where.append("COALESCE(a.published_at, a.fetched_at) <= ?")
        params.append(date_to)

    sql = _BASE_SELECT
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += (" ORDER BY COALESCE(a.published_at, a.fetched_at) DESC "
            "LIMIT ? OFFSET ?")
    params += [limit, offset]

    with db.cursor() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [_row_to_article(r) for r in rows]


# --- listing / search endpoints ----------------------------------------------
@router.get("/latest")
def latest(limit: int = Query(50, le=500), offset: int = 0):
    return {"articles": _query_articles(limit=limit, offset=offset)}


@router.get("/protest")
def protest(limit: int = Query(50, le=500), offset: int = 0):
    return {"articles": _query_articles(kind="protest", limit=limit, offset=offset)}


@router.get("/non-protest")
def non_protest(limit: int = Query(50, le=500), offset: int = 0):
    return {"articles": _query_articles(kind="non-protest", limit=limit,
                                        offset=offset)}


@router.get("/search")
def search(q: str = "", kind: str = "", location: str = "", source: str = "",
           date_from: str = "", date_to: str = "", limit: int = Query(100, le=500)):
    kind = kind if kind in ("protest", "non-protest") else None
    return {"articles": _query_articles(
        kind=kind, q=q, location=location, source=source,
        date_from=date_from, date_to=date_to, limit=limit)}


@router.get("/article/{article_id}")
def article(article_id: int):
    with db.cursor() as conn:
        r = conn.execute(_BASE_SELECT + " WHERE a.id = ?", (article_id,)).fetchone()
    return _row_to_article(r) if r else {"error": "not found"}


# --- protest events / map / timeline -----------------------------------------
@router.get("/events")
def events(limit: int = Query(200, le=1000)):
    with db.cursor() as conn:
        rows = conn.execute(
            _BASE_SELECT + " WHERE c.label='protest' AND e.article_id IS NOT NULL"
            " ORDER BY COALESCE(e.event_date, a.published_at) DESC LIMIT ?",
            (limit,)).fetchall()
    return {"events": [_row_to_article(r) for r in rows]}


@router.get("/map")
def map_points():
    """Protest events that have coordinates, aggregated per location for pins."""
    with db.cursor() as conn:
        rows = conn.execute(
            """SELECT e.location, e.latitude, e.longitude,
                      COUNT(*) AS count,
                      SUM(CASE WHEN e.violence_level='violent' THEN 1 ELSE 0 END)
                        AS violent
               FROM protest_events e
               WHERE e.latitude IS NOT NULL
               GROUP BY e.location, e.latitude, e.longitude
               ORDER BY count DESC""").fetchall()
    return {"points": [dict(r) for r in rows]}


@router.get("/timeline")
def timeline():
    """Daily protest vs. total article counts for the trend chart."""
    with db.cursor() as conn:
        rows = conn.execute(
            """SELECT substr(COALESCE(a.published_at, a.fetched_at),1,10) AS day,
                      SUM(CASE WHEN c.label='protest' THEN 1 ELSE 0 END) AS protest,
                      COUNT(*) AS total
               FROM articles a LEFT JOIN classifications c ON c.article_id=a.id
               WHERE c.label IS NOT NULL
               GROUP BY day ORDER BY day""").fetchall()
    return {"timeline": [dict(r) for r in rows]}


# --- stats / dashboard header -------------------------------------------------
@router.get("/stats")
def stats():
    with db.cursor() as conn:
        total = conn.execute("SELECT COUNT(*) c FROM articles").fetchone()["c"]
        classified = conn.execute(
            "SELECT COUNT(*) c FROM classifications").fetchone()["c"]
        protest = conn.execute(
            "SELECT COUNT(*) c FROM classifications WHERE label='protest'"
        ).fetchone()["c"]
        pending = conn.execute(
            "SELECT COUNT(*) c FROM articles WHERE status='pending'").fetchone()["c"]

        by_type = [dict(r) for r in conn.execute(
            "SELECT protest_type, COUNT(*) count FROM protest_events "
            "WHERE protest_type IS NOT NULL GROUP BY protest_type "
            "ORDER BY count DESC").fetchall()]
        by_violence = [dict(r) for r in conn.execute(
            "SELECT violence_level, COUNT(*) count FROM protest_events "
            "GROUP BY violence_level ORDER BY count DESC").fetchall()]
        top_locations = [dict(r) for r in conn.execute(
            "SELECT location, COUNT(*) count FROM protest_events "
            "WHERE location IS NOT NULL GROUP BY location "
            "ORDER BY count DESC LIMIT 10").fetchall()]
        top_sources = [dict(r) for r in conn.execute(
            "SELECT source_name, COUNT(*) count FROM articles "
            "WHERE source_name<>'' GROUP BY source_name "
            "ORDER BY count DESC LIMIT 10").fetchall()]
        last_run = conn.execute(
            "SELECT * FROM pipeline_runs ORDER BY id DESC LIMIT 1").fetchone()

    return {
        "total_articles": total,
        "classified": classified,
        "pending": pending,
        "protest": protest,
        "non_protest": classified - protest,
        "protest_pct": round(protest / classified * 100, 1) if classified else 0,
        "by_type": by_type,
        "by_violence": by_violence,
        "top_locations": top_locations,
        "top_sources": top_sources,
        "backend": getattr(
            news_config, "CLASSIFIER_BACKEND",
            f"muril+lexicon ({news_config.MURIL_WEIGHT:.0%}/{news_config.LEXICON_WEIGHT:.0%})"),
        "last_run": dict(last_run) if last_run else None,
    }


# --- ops: sources, logs, runs -------------------------------------------------
@router.get("/sources")
def sources():
    with db.cursor() as conn:
        rows = conn.execute(
            """SELECT s.*, COUNT(a.id) AS article_count
               FROM sources s LEFT JOIN articles a ON a.source_id=s.id
               GROUP BY s.id ORDER BY article_count DESC""").fetchall()
    return {"sources": [dict(r) for r in rows]}


@router.get("/logs")
def logs(limit: int = Query(100, le=500), status: str = ""):
    sql = "SELECT * FROM processing_logs"
    params = []
    if status:
        sql += " WHERE status=?"
        params.append(status)
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    with db.cursor() as conn:
        rows = conn.execute(sql, params).fetchall()
    return {"logs": [dict(r) for r in rows]}


@router.get("/runs")
def runs(limit: int = Query(20, le=100)):
    with db.cursor() as conn:
        rows = conn.execute(
            "SELECT * FROM pipeline_runs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return {"runs": [dict(r) for r in rows]}


# --- manual refresh -----------------------------------------------------------
@router.post("/refresh")
def refresh(background: BackgroundTasks):
    """Trigger a pipeline pass in the background; returns immediately."""
    background.add_task(run_pipeline, "manual")
    return {"status": "started",
            "message": "Pipeline run scheduled. Poll /api/news/stats for progress."}
