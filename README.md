<div align="center">

# Sentira &nbsp;·&nbsp; Nepal Gen-Z Protest Detection

**Detecting protest discourse in code-mixed Romanized Nepali–English social
media text — and monitoring Nepali protest news as it breaks.**

</div>

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-2.x-EE4C2C?style=flat-square&logo=pytorch&logoColor=white)
![Transformers](https://img.shields.io/badge/Transformers-MuRIL%20%7C%20XLM--R-FFD21E?style=flat-square)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110-009688?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-Vite-61DAFB?style=flat-square&logo=react&logoColor=black)
![SQLite](https://img.shields.io/badge/SQLite-news%20store-003B57?style=flat-square&logo=sqlite&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-auth-47A248?style=flat-square&logo=mongodb&logoColor=white)

</div>

---

## Overview

Nepali social media is not written in Nepali script. It is written in
**Romanized Nepali mixed with English** — *"desh ma corruption ta hadd nai
vayo yaar"* — which off-the-shelf sentiment and protest classifiers handle
badly, because neither monolingual English models nor Devanagari-trained
models see text like this during pre-training.

This repository is the full working system behind that problem: a hand-built
corpus, three trained classifiers, a statistical comparison of them, and a
dashboard that puts the chosen model in front of a user — both over the
historical comment corpus and over a live news feed.

| | |
|---|---|
| **Corpus** | 18,306 YouTube comments collected → **13,301** after cleaning |
| **Annotation** | **2,500** comments hand-labelled &nbsp;·&nbsp; Cohen's κ = **0.81** on a blind re-annotation |
| **Models** | TF-IDF + Logistic Regression &nbsp;·&nbsp; MuRIL &nbsp;·&nbsp; XLM-R |
| **Deployed** | MuRIL, served to a React dashboard through FastAPI |
| **Live monitor** | RSS + NewsAPI ingested every 20 min, auto-classified, geocoded and mapped |
| **Coverage** | 2020–2024 protest cycles **and** the September 2025 Gen-Z uprising |

## Architecture

```mermaid
flowchart TD
    subgraph S1["1 · Collect"]
        YT["YouTube Data API v3"] --> RAW[("raw_comments.csv<br/>18,306")]
    end

    subgraph S2["2 · Clean & annotate"]
        RAW --> CLN[("clean_comments.csv<br/>13,301")]
        CLN --> LAB[("labeled.csv<br/>2,500")]
        LAB --> SPL[("train / val / test<br/>1,750 / 375 / 375")]
    end

    subgraph S3["3 · Model"]
        SPL --> BASE["TF-IDF + LogReg"]
        SPL --> MUR["MuRIL (fine-tuned)"]
        SPL --> XLM["XLM-R (fine-tuned)"]
        BASE & MUR & XLM --> SIG["McNemar + bootstrap CIs"]
    end

    subgraph S4["4 · Serve"]
        MUR --> API["FastAPI"]
        CLN --> PRED[("all_predictions.csv")]
        PRED --> API
        API --> WEB["React dashboard"]
    end

    subgraph S5["5 · Live news"]
        RSS["RSS / Google News"] --> ING["ingest → dedupe"]
        NAPI["NewsAPI"] --> ING
        ING --> DB[("SQLite")]
        DB --> CLS["MuRIL + lexicon blend"]
        CLS --> EXT["event extraction<br/>location · date · parties · violence"]
        EXT --> DB
        DB --> API
    end
```

## Repository layout

```
nepal-protest/
├── src/                     numbered, run-in-order pipeline
│   ├── config.py            every setting: keys, paths, limits, hyper-parameters
│   ├── 01_collect_youtube.py    2020–2024 comment collection
│   ├── 01b_collect_2025.py      2025 Gen-Z uprising collection + merge
│   ├── 02_clean.py              dedupe, off-topic and emoji-only filtering
│   ├── 03_label.py              resumable CLI annotation helper
│   ├── 04_preprocess.py         normalisation + stratified splits
│   ├── 05_train_baseline.py     TF-IDF + Logistic Regression
│   ├── 06_train_transformer.py  MuRIL / XLM-R fine-tuning
│   ├── 07_analyze.py            corpus-wide inference, timeline, keywords
│   ├── 08_significance.py       McNemar test + bootstrap CIs
│   └── make_figures.py          thesis charts
├── news/                    automated news pipeline (Stage 9)
│   ├── sources/             RSS + NewsAPI providers behind one interface
│   ├── processing/          clean · classify · extract
│   ├── db.py                SQLite schema
│   ├── pipeline.py          ingest → classify → extract orchestration
│   └── scheduler.py         APScheduler background worker
├── app/
│   ├── api/                 FastAPI: predictions, classifier, news, auth
│   ├── web/                 React + Vite dashboard
│   └── app.py               original Streamlit prototype
├── data/                    raw → clean → labelled → splits
├── results/                 metrics, significance tests, figures
└── docs/NEWS_PIPELINE.md    news pipeline architecture reference
```

## Quickstart

```powershell
git clone <your-repo-url> && cd nepal-protest
pip install -r requirements.txt

# CUDA build of torch (needed only to re-train stages 5–6)
pip install torch --index-url https://download.pytorch.org/whl/cu121

copy .env.example .env      # then fill in the values you need
```

Run the dashboard — two terminals, both from `nepal-protest/`:

```powershell
# 1 · backend (loads MuRIL, serves :8000, starts the 20-min news scheduler)
python -m uvicorn app.api.main:app --port 8000

# 2 · frontend (Vite dev server on :5173, proxies /api to :8000)
npm --prefix app/web install
npm --prefix app/web run dev
```

Then open <http://localhost:5173>.

> **Note** &nbsp;`models/` is git-ignored — the two fine-tuned checkpoints are
> ~2 GB and exceed GitHub's 100 MB per-file limit. Re-create them with
> `python src/06_train_transformer.py`, or point `MODEL_DIR` at your own copy.
> Everything else (data, splits, predictions, metrics) is committed, so the
> dashboard's comment views work straight after clone.

## 1 &nbsp;·&nbsp; Data collection & cleaning

```powershell
python src/01_collect_youtube.py    # 2020–2024 window
python src/01b_collect_2025.py      # 2025 Gen-Z uprising, merged into the same file
python src/02_clean.py
```

Comments are pulled from Nepal protest videos with the YouTube Data API. The
2025 wave is collected by a **separate script with its own search terms and
date window**, then merged into the main raw file de-duplicated by
`comment_id` — so the original 2020–2024 collection is never re-pulled and
existing labels stay attached to their comments.

Cleaning drops duplicates, emoji/number-only spam, comments under 10
characters, and anything from off-topic videos. That last filter matters more
than it sounds: searching for *"Gen Z protest"* pulls in the Kenyan,
Bangladeshi, Indonesian, Malagasy and Filipino protest waves, all of which are
excluded by title term so the corpus stays Nepal-only.

**18,306 raw → 13,301 clean.**

## 2 &nbsp;·&nbsp; Annotation & preprocessing

```powershell
python src/03_label.py        # resumable: stop and restart any time
python src/04_preprocess.py
```

`03_label.py` walks a fixed, seeded shuffle of the clean corpus and writes each
decision immediately, so annotation can be stopped and resumed without losing
position or changing which comment comes next.

**2,500 comments** were labelled Protest / Non-Protest. To check the labels are
reproducible rather than arbitrary, 120 were re-annotated blind from the text
alone and compared against the stored labels:

| Reliability check | Value |
|---|---|
| Raw agreement | 0.925 |
| **Cohen's κ** | **0.810** |
| Stored protest rate | 28.3% |
| Re-annotation protest rate | 25.8% |

Preprocessing normalises the text (URLs, repeated characters, casing) and makes
a **stratified** 70/15/15 split — 1,750 train / 375 validation / 375 test —
with the test set untouched until the final evaluation.

## 3 &nbsp;·&nbsp; Models

```powershell
python src/05_train_baseline.py
python src/06_train_transformer.py
python src/08_significance.py
```

Three classifiers, same splits, same metric:

- **Baseline** — TF-IDF (word + char n-grams) + Logistic Regression.
- **MuRIL** (`google/muril-base-cased`) — pre-trained on 17 Indian languages
  *including transliterated text*, which is exactly the register of this corpus.
- **XLM-R** (`xlm-roberta-base`) — 100-language baseline for comparison.

Both transformers fine-tune on a 6 GB laptop GPU: **Adafactor** replaces AdamW
(a fraction of the optimiser state, which is what lets the 270M-parameter XLM-R
fit at all), VRAM is capped at 70%, and label smoothing keeps the model from
collapsing to 0/1 outputs so the dashboard can show *graded* probabilities.

### Results

Protest-class F1 on the held-out test set (375 comments, 118 protest):

| Model | Test F1 | Precision | Recall | Accuracy | 95% CI (bootstrap) |
|---|:--:|:--:|:--:|:--:|:--:|
| **TF-IDF + Logistic Regression** | **0.777** | 0.758 | 0.797 | 0.856 | [0.714, 0.833] |
| MuRIL (deployed) | 0.742 | 0.766 | 0.720 | 0.843 | [0.677, 0.802] |
| XLM-R | 0.721 | 0.698 | 0.746 | 0.819 | [0.652, 0.783] |

**The honest reading:** the classical baseline scores highest, and on a test set
this size the gaps are mostly noise. McNemar's exact test on paired errors gives
p = 0.576 (baseline vs MuRIL) and p = 0.262 (MuRIL vs XLM-R) — neither
significant — while baseline vs XLM-R lands at p = 0.049, barely under the line.
All three bootstrap CIs overlap heavily.

MuRIL is the **deployed** model despite not topping the table: its transliterated
pre-training generalises to unseen Romanized spellings that a TF-IDF vocabulary
simply has no entry for, which is what the live classifier and the news pipeline
actually face. That is a stated engineering trade-off, not a claim of superiority.

| | |
|---|---|
| ![Model comparison](results/model_comparison.png) | ![Dataset funnel](results/dataset_funnel.png) |
| ![Timeline](results/timeline.png) | ![Top keywords](results/top_keywords.png) |

Applied to all 13,301 comments, **30.3%** classify as protest discourse, with
*corruption*, *government*, *social media* and *ban* dominating the protest-side
keyword distribution.

## 4 &nbsp;·&nbsp; Dashboard

A React (Vite) frontend on a FastAPI backend, with MongoDB-backed accounts.

| View | What it shows |
|---|---|
| **Live classifier** | Type any comment, get MuRIL's protest probability in real time |
| **Overview** | Corpus totals, monthly protest timeline, probability distribution |
| **Browse comments** | Search, filter and sort all 13,301 classified comments |
| **Insights** | Per-video breakdowns and protest-keyword analysis |
| **Models** | Full metric reports for all three models, side by side |

Auth is bcrypt-hashed with opaque bearer-token sessions in MongoDB; the seeded
analyst account is configured entirely through `.env` (see
[Configuration](#configuration)). The original Streamlit prototype is kept at
`app/app.py`.

## 5 &nbsp;·&nbsp; Automated news pipeline

The trained classifier is also pointed at live news, turning a static thesis
artefact into a running monitor. Full reference:
[`docs/NEWS_PIPELINE.md`](docs/NEWS_PIPELINE.md).

```powershell
python -m news.pipeline    # one manual pass: ingest → classify → extract
```

| Stage | What happens |
|---|---|
| **Ingest** | RSS / Google News (no key) + NewsAPI (optional key), de-duplicated by URL *and* content hash |
| **Classify** | MuRIL score blended 60/40 with a protest lexicon; falls back to lexicon-only if the model is unavailable |
| **Extract** | Rule + gazetteer extraction of location (with coordinates), date, parties, organisations, participant counts, protest type, main issue and violence level |
| **Store** | SQLite: `articles`, `sources`, `classifications`, `protest_events`, `processing_logs`, `pipeline_runs` |
| **Schedule** | APScheduler runs the whole chain every 20 minutes, auto-started with the API |

13 endpoints under `/api/news/*` (latest, protest, search, events, map,
timeline, stats, sources, logs, runs, refresh) feed four dashboard views:
**News feed**, **Protest map** (Leaflet), **News insights** and **Pipeline**.

## Configuration

All settings live in [`src/config.py`](src/config.py) (thesis pipeline) and
[`news/config.py`](news/config.py) (news pipeline). Secrets never do — they are
read from the environment, loaded from a git-ignored `.env`. Copy
[`.env.example`](.env.example) to get started.

| Variable | Used by | Default |
|---|---|---|
| `YOUTUBE_API_KEY` | Stage 1 collection | *(required to re-collect)* |
| `NEWSAPI_KEY` | News ingestion | *(empty → RSS-only)* |
| `MONGO_URI` | Dashboard auth | `mongodb://localhost:27017` |
| `SENTIRA_DB` | Dashboard auth | `sentira` |
| `SENTIRA_DEFAULT_EMAIL` / `_PASSWORD` / `_NAME` | Seeded analyst account | *(empty → no seed)* |
| `NEWS_FETCH_INTERVAL` | Scheduler | `20` (minutes) |
| `NEWS_PROTEST_THRESHOLD` | Classification | `0.5` |
| `NEWS_MAX_PER_RUN` | Pipeline | `120` |
| `NEWS_AUTOSTART` | API startup | `1` |

## Development history

Built over five sprints, each on its own branch and merged into `main` with
`--no-ff` so the sprint boundaries stay visible in the graph.

| Sprint | Branch | Focus |
|:--:|---|---|
| 1 | `sprint/1-data-collection` | YouTube collection (2020–2024 + 2025 wave), cleaning, off-topic filtering |
| 2 | `sprint/2-annotation` | Resumable annotation tool, 2,500 labels, normalisation, stratified splits |
| 3 | `sprint/3-modelling` | Baseline, MuRIL & XLM-R fine-tuning, significance testing, figures |
| 4 | `sprint/4-dashboard` | FastAPI backend, React dashboard, MongoDB auth |
| 5 | `sprint/5-news-pipeline` | RSS/NewsAPI ingestion, event extraction, scheduler, live news views |

```powershell
git log --oneline --graph --first-parent main    # sprint-level history
git log --oneline sprint/3-modelling             # commits within a sprint
```

## Data & ethics

Comments were collected through the official YouTube Data API from **public**
videos, and are used here for non-commercial academic research into protest
discourse. Files under `data/` retain the `author` display name that the API
returns; no attempt is made to identify, contact or profile any individual, and
no private or restricted content is included. Annotation labels describe
**text**, not people — a comment labelled *Protest* is a statement about that
sentence, not about whoever wrote it.

If you fork this repository for your own work, treat `data/` accordingly.

## License

Released under the MIT License — see [`LICENSE`](LICENSE).

Model weights are **not** included and remain under their original licenses:
[`google/muril-base-cased`](https://huggingface.co/google/muril-base-cased) and
[`xlm-roberta-base`](https://huggingface.co/xlm-roberta-base).
