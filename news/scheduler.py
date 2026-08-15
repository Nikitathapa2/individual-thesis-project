"""
Background scheduler: runs the pipeline every ``FETCH_INTERVAL_MINUTES``.

Uses APScheduler's ``BackgroundScheduler`` so it can either run standalone
(``python -m news.scheduler``) or be started inside the FastAPI process on
startup (see ``app/api/news_routes.py``). ``max_instances=1`` +
``coalesce=True`` guarantee two runs never overlap even if one pass runs long.
"""

import logging

from apscheduler.schedulers.background import BackgroundScheduler

from . import config, db
from .pipeline import run_pipeline

log = logging.getLogger("news.scheduler")

_scheduler = None


def _job():
    log.info("Scheduled pipeline run starting...")
    try:
        summary = run_pipeline(trigger="schedule")
        log.info("Pipeline run %s done: %s new, %s classified, %s protest",
                 summary.get("run_id"), summary.get("new_articles"),
                 summary.get("classified"), summary.get("protest_found"))
    except Exception:
        log.exception("Scheduled pipeline run failed")


def start_scheduler():
    """Start (once) the background scheduler and return it."""
    global _scheduler
    if _scheduler and _scheduler.running:
        return _scheduler

    db.init_db()
    _scheduler = BackgroundScheduler(daemon=True, timezone="UTC")
    _scheduler.add_job(
        _job, "interval", minutes=config.FETCH_INTERVAL_MINUTES,
        id="news_pipeline", max_instances=1, coalesce=True,
        replace_existing=True)
    _scheduler.start()
    log.info("Scheduler started: every %s min", config.FETCH_INTERVAL_MINUTES)

    if config.RUN_ON_START:
        # Kick off an immediate run in the scheduler's own thread pool so app
        # startup isn't blocked by the first (model-loading) pass.
        _scheduler.add_job(_job, id="news_pipeline_boot", replace_existing=True)
    return _scheduler


def shutdown_scheduler():
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        _scheduler = None


if __name__ == "__main__":
    import time

    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    start_scheduler()
    print("News scheduler running. Ctrl+C to stop.")
    try:
        while True:
            time.sleep(60)
    except (KeyboardInterrupt, SystemExit):
        shutdown_scheduler()
        print("Stopped.")
