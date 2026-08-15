"""
Automated Nepal protest **news** detection pipeline.

This package extends the existing comment-classification thesis project with a
production-style pipeline that continuously ingests online news, classifies each
article as Protest / Non-Protest, and extracts structured protest-event details.

Sub-modules
-----------
- ``config``      : all tunable settings (feeds, API keys, intervals, thresholds)
- ``db``          : SQLite schema + connection helpers (no ORM, stdlib only)
- ``sources``     : pluggable news providers (NewsAPI, RSS) behind one interface
- ``ingest``      : fetch -> dedupe -> persist raw articles
- ``processing``  : clean, classify, extract
- ``gazetteer``   : Nepal place/party/protest lexicons used by classify + extract
- ``pipeline``    : orchestrates ingest -> classify -> extract, with retry/logging
- ``scheduler``   : APScheduler jobs that run the pipeline on an interval

Everything is importable without side effects; heavy resources (the MuRIL model,
the DB connection) are created lazily.
"""

__all__ = ["config", "db", "gazetteer", "ingest", "pipeline"]
