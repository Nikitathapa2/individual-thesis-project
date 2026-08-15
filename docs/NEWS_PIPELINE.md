# Automated Nepal Protest News Pipeline (Stage 9)

This document describes the production-style news pipeline that extends the
original thesis project (which classified **YouTube comments**) with a fully
automated system that continuously ingests **online news**, classifies each
article as **Protest / Non-Protest**, and extracts structured protest-event
details for a live dashboard.

It is designed to run unattended: start the backend and the scheduler fetches,
classifies, and stores news on a timer with no manual steps.

---

## 1. Architecture

```
                 ┌─────────────── news/ (Python package) ───────────────┐
                 │                                                       │
  RSS / NewsAPI  │   sources/ ──▶ ingest.py ──▶ SQLite (db.py)           │
  (the internet) │   (adapters)   dedupe+store      │                    │
                 │                                   ▼                    │
                 │                        processing/                    │
                 │                  clean → classify → extract           │
                 │                  (MuRIL + lexicon)  (gazetteer)        │
                 │                                   │                    │
                 │   pipeline.py orchestrates ───────┘                    │
                 │   scheduler.py runs it every N minutes (APScheduler)   │
                 └───────────────────────┬───────────────────────────────┘
                                         │
                          app/api/news_routes.py (FastAPI)
                                         │  /api/news/*
                                         ▼
                          app/web/  React dashboard
                    News feed · Protest map · Insights · Pipeline
```

**Design principles**

- **Pluggable at every seam.** New source = one class. New classifier = one
  class + one line. Everything is selected via `news/config.py` / env vars.
- **Fail soft.** A bad feed, a malformed article, or a model error is logged and
  skipped; it never sinks the batch. Failed articles are retried on later passes.
- **Zero-config storage.** SQLite single-file DB (stdlib `sqlite3`), right-sized
  for a thesis / single node; no server to run.
- **Free and offline classification.** Uses the existing fine-tuned MuRIL model
  + a protest keyword lexicon. No external API, no cost, no internet needed for
  the classify step.

---

## 2. Folder structure

Everything new lives in a self-contained `news/` package plus additions to the
existing `app/`:

```
news/
├── __init__.py
├── config.py               # all settings (feeds, keys, intervals, thresholds)
├── db.py                   # SQLite schema + helpers (init_db, cursor, log, ...)
├── gazetteer.py            # Nepal places(+coords), parties, protest/violence lexicons
├── ingest.py               # fetch → dedupe → persist
├── pipeline.py             # orchestration: ingest → classify → extract (+ retry)
├── scheduler.py            # APScheduler background job (every N minutes)
├── sources/
│   ├── __init__.py         # build_sources() from config
│   ├── base.py             # RawArticle + NewsSource interface, url/content hashing
│   ├── newsapi.py          # NewsAPI /v2/everything adapter
│   └── rss.py              # RSS / Google News adapter (feedparser)
└── processing/
    ├── __init__.py
    ├── clean.py            # HTML strip, unicode-normalize (keeps Devanagari)
    ├── classify.py         # LocalClassifier (MuRIL+lexicon) | LLMClassifier
    └── extract.py          # rule-based protest-event extraction

app/api/
├── main.py                 # (MODIFIED) mounts news router + starts scheduler
└── news_routes.py          # (NEW) all /api/news/* endpoints

app/web/src/
├── App.jsx                 # (MODIFIED) grouped nav: "Live news" + "Comment study"
├── api.js                  # (MODIFIED) news fetch wrappers
├── index.css               # (MODIFIED) nav-group, grid-4, news-feed, tag, map styles
└── views/
    ├── NewsFeed.jsx        # (NEW) latest / protest / non-protest + search + refresh
    ├── ProtestMap.jsx      # (NEW) Leaflet map + recent-events table
    ├── NewsInsights.jsx    # (NEW) stats, timeline, type/violence charts
    └── Pipeline.jsx        # (NEW) sources, runs, logs, "run now"

data/news/news.db           # created on first run (SQLite)
docs/NEWS_PIPELINE.md        # this file
```

---

## 3. News ingestion pipeline

`ingest.py :: ingest_all()`:

1. `sources.build_sources()` instantiates every **enabled** source from config.
   - **NewsAPI** (`ENABLE_NEWSAPI` + a key): one source per query in
     `NEWSAPI_QUERIES`, hitting `/v2/everything`.
   - **RSS** (`ENABLE_RSS`, no key needed): one source per entry in `RSS_FEEDS`
     — Google News search feeds + direct Nepali/English outlet feeds.
2. Each source `.fetch()` returns a list of normalized `RawArticle` objects, so
   ingest is provider-agnostic.
3. For every article:
   - **Nepal filter** (`REQUIRE_NEPAL_MENTION`): drop items that never mention
     Nepal (Google News search can drift to other countries).
   - **Clean + quality gate**: `clean_article()` then `is_valid()` (min title /
     body length).
   - **De-duplicate** on two keys:
     - `url_hash` — SHA1 of the URL with tracking params/fragments stripped.
     - `content_hash` — SHA1 of `title+description` (catches syndication where
       the same story appears under different URLs).
   - **Insert** as `status='pending'` and write an `ingest` log row.

Re-running is safe and cheap: duplicates are detected and counted, not
re-inserted.

**Adding a source:** write a class in `news/sources/` subclassing `NewsSource`
that yields `RawArticle`, then add it in `sources/__init__.py::build_sources()`.
Nothing else changes.

---

## 4. Classification pipeline

`processing/classify.py` — completely free and offline, no API key needed.

- **MuRIL**: the fine-tuned model from Stage 6 (`models/muril/`) scores the
  article title+lead (truncated to `MURIL_MAX_LEN=128`, matching its training).
  Loaded lazily on the first classification; if the weights are missing it
  degrades to lexicon-only automatically.
- **Lexicon**: transparent keyword scoring using the lists in `gazetteer.py`
  (`PROTEST_KEYWORDS_STRONG/WEAK`, with `NEGATIVE_CONTEXT` terms — sports/market
  "rally" etc. — pulling the score down).
- **Blend**: `protest_prob = 0.6·muril + 0.4·lexicon`.
  Label = `protest` if `protest_prob ≥ 0.5` (tunable via `PROTEST_THRESHOLD`).
  `confidence = |prob − 0.5|·2`. Matched keywords + the component scores are
  stored as the `reasoning` field so the dashboard can show exactly why an
  article was flagged.

---

## 5. Protest-event extraction

`processing/extract.py :: extract_event()` runs only on articles classified
**Protest**. Rule + gazetteer based (no API key), and deliberately conservative
— a field left `null` rather than guessed keeps the map/timeline honest.

| Field            | How it's found |
|------------------|----------------|
| `location` + lat/lon | Longest-match against `NEPAL_LOCATIONS` (coords for the map). Falls back to the Nepal centroid only if nothing specific matches. |
| `event_date`     | Explicit dates in the text (`8 September 2025`, `2025-09-08`, …); else the article's publish date. |
| `parties`        | Alias match against `POLITICAL_PARTIES` (Congress, UML, Maoist, RSP, RPP, royalist, …). |
| `organizations`  | Lightweight NER: capitalized spans ending in Party/Union/Federation/Morcha/… (de-duplicated against parties). |
| `participants`   | Crowd phrases ("thousands of protesters") and explicit counts tied to crowd nouns. |
| `protest_type`   | Best match among strike/bandh, blockade/chakkajam, rally, march, sit-in/dharna, demonstration. |
| `main_issue`     | Keyword hints → corruption, monarchy, federalism, prices, jobs, students, infrastructure, citizenship. |
| `violence_level` | `violent` (clash/arson/gunfire…) › `minor` (teargas/baton/arrest…) › `peaceful` › `unknown`. |

**Swap for an LLM extractor** later by matching the `extract_event(text,
published_at) -> ProtestEvent` signature.

---

## 6. Database schema

SQLite at `data/news/news.db`. `db.init_db()` is idempotent (doubles as the
migration step). WAL mode + foreign keys on.

| Table | Purpose | Key columns |
|-------|---------|-------------|
| `sources` | Provenance of articles | `kind` (newsapi/rss), `ref` (query/url), UNIQUE(kind,ref) |
| `articles` | One row per de-duplicated article | `url_hash` UNIQUE, `content_hash`, `status` (pending/classified/failed), `retries` |
| `classifications` | Verdict per article | `article_id` UNIQUE, `label`, `protest_prob`, `confidence`, `method`, `keywords`, `reasoning` |
| `protest_events` | Structured extraction | `article_id` UNIQUE, `location`, lat/lon, `event_date`, `organizations`, `parties`, `participants`, `protest_type`, `main_issue`, `violence_level` |
| `processing_logs` | Per-article audit trail | `stage` (ingest/classify/extract), `status`, `message` |
| `pipeline_runs` | One row per pipeline pass | `trigger`, timings, `fetched`, `new_articles`, `classified`, `protest_found`, `errors` |

Relationships: `articles.source_id → sources.id`; `classifications`,
`protest_events`, `processing_logs` all reference `articles.id` (cascade delete).

---

## 7. Backend API

All under `/api/news` (mounted by `app/api/main.py`). Read-only except `refresh`.

| Method & path | Description |
|---------------|-------------|
| `GET /api/news/latest?limit&offset` | Newest articles (any label) |
| `GET /api/news/protest` | Protest-only articles |
| `GET /api/news/non-protest` | Non-protest articles |
| `GET /api/news/search?q&kind&location&source&date_from&date_to` | Combined search + filters |
| `GET /api/news/article/{id}` | One article with classification + event |
| `GET /api/news/events?limit` | Extracted protest events (for the table) |
| `GET /api/news/map` | Protest events aggregated per location (lat/lon, count, violent) |
| `GET /api/news/timeline` | Daily protest vs. total counts |
| `GET /api/news/stats` | Totals, protest %, breakdowns, top locations/sources, last run |
| `GET /api/news/sources` | Sources + article counts |
| `GET /api/news/runs?limit` | Recent pipeline runs |
| `GET /api/news/logs?limit&status` | Processing log |
| `POST /api/news/refresh` | Trigger a pipeline pass in the background (returns immediately) |

Interactive docs at `http://localhost:8000/docs` once the backend runs.

---

## 8. Automation / scheduling

`news/scheduler.py` uses APScheduler's `BackgroundScheduler`:

- Runs `run_pipeline("schedule")` every `FETCH_INTERVAL_MINUTES` (default 20).
- `max_instances=1` + `coalesce=True` → runs never overlap.
- `RUN_ON_START=1` kicks off one immediate pass on boot.

It starts automatically inside the FastAPI process (`main.py` startup event), so
**running the API is enough** to keep news flowing. Set `NEWS_AUTOSTART=0` to run
the API without it, and instead run the worker out-of-band:

```
python -m news.scheduler
```

**Reprocessing / retries:** each pipeline pass also picks up `status='failed'`
articles with `retries < MAX_RETRIES` and re-attempts them; every attempt is
logged to `processing_logs`.

---

## 9. Deployment / running

```powershell
# from nepal-protest/
pip install -r requirements.txt
# (GPU torch as per the main README if you want MuRIL on the RTX 4050)

# one-off: create the DB + run a single pass (good first smoke test)
python -m news.db          # create tables
python -m news.pipeline    # ingest + classify + extract once

# Backend (also starts the 20-min scheduler):
python -m uvicorn app.api.main:app --port 8000

# Frontend (proxies /api to :8000):
npm --prefix app/web install
npm --prefix app/web run dev      # http://localhost:5173  → "Live news" section
```

### Configuration (env vars — all optional)
| Var | Default | Meaning |
|-----|---------|---------|
| `NEWSAPI_KEY` | `""` | Enables the NewsAPI source (free key from newsapi.org) |
| `NEWS_ENABLE_RSS` / `NEWS_ENABLE_NEWSAPI` | `1` | Toggle source types |
| `NEWS_FETCH_INTERVAL` | `20` | Scheduler interval (minutes) |
| `NEWS_MAX_PER_RUN` | `120` | Max articles classified per pass |
| `NEWS_PROTEST_THRESHOLD` | `0.5` | Decision threshold |
| `NEWS_AUTOSTART` | `1` | Start scheduler inside the API |
| `NEWS_DB_PATH` | `data/news/news.db` | SQLite location |

### Production notes
- Point `NEWS_DB_PATH` at a persistent volume; back it up (it's one file).
- For higher throughput, migrate the same schema to Postgres and swap `db.connect()`.
- Respect provider terms (NewsAPI free tier = non-commercial, ~24 h delay,
  100 req/day). RSS feeds should be polled politely (the 20-min default is safe).
