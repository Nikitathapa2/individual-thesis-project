"""
Stage 8 backend - FastAPI service for the React dashboard.

Loads the fine-tuned MuRIL model and the precomputed predictions, and exposes
JSON endpoints the React frontend consumes.

Run from the nepal-protest folder:
    uvicorn app.api.main:app --reload --port 8000
"""

import os

os.environ["USE_TF"] = "0"
os.environ["USE_TORCH"] = "1"
os.environ["TRANSFORMERS_NO_ADVISORY_WARNINGS"] = "1"

import re
import sys

import pandas as pd
import torch
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))
import config  # noqa: E402

from transformers import (AutoModelForSequenceClassification,  # noqa: E402
                          AutoTokenizer)

RESULTS_DIR = os.path.join(PROJECT_ROOT, "results")
MODEL_DIR = os.path.join(PROJECT_ROOT, "models", "muril")
PRED_CSV = os.path.join(RESULTS_DIR, "all_predictions.csv")

app = FastAPI(title="Nepal Protest Monitor API")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# --- automated news pipeline (Stage 9) ---------------------------------------
# Mount the news router and start the background scheduler on startup so simply
# running this API keeps ingesting + classifying news. Set NEWS_AUTOSTART=0 to
# run the API without the scheduler (e.g. when running the worker separately).
sys.path.insert(0, HERE)  # so `news_routes` (this dir) is importable
from news_routes import router as news_router  # noqa: E402

app.include_router(news_router)

# --- authentication (MongoDB-backed) -----------------------------------------
from auth_routes import init_auth  # noqa: E402
from auth_routes import router as auth_router  # noqa: E402

app.include_router(auth_router)


@app.on_event("startup")
def _init_auth():
    try:
        init_auth()
    except Exception as exc:  # never let auth setup stop the API booting
        print(f"[auth] init skipped: {exc}")


@app.on_event("startup")
def _start_news_scheduler():
    if os.environ.get("NEWS_AUTOSTART", "1") != "1":
        return
    try:
        from news.scheduler import start_scheduler
        start_scheduler()
    except Exception as exc:  # never let the scheduler stop the API booting
        print(f"[news] scheduler not started: {exc}")


@app.on_event("shutdown")
def _stop_news_scheduler():
    try:
        from news.scheduler import shutdown_scheduler
        shutdown_scheduler()
    except Exception:
        pass

# --- lazy-loaded singletons ---------------------------------------------------
_state = {}


def get_model():
    if "model" not in _state:
        _state["tok"] = AutoTokenizer.from_pretrained(MODEL_DIR)
        _state["model"] = AutoModelForSequenceClassification.from_pretrained(
            MODEL_DIR).eval()
    return _state["tok"], _state["model"]


def get_df():
    if "df" not in _state:
        # skipinitialspace + stripped headers so a space-padded CSV still parses
        # (a padded predictions file used to make this endpoint 500).
        df = pd.read_csv(PRED_CSV, skipinitialspace=True)
        df.columns = [c.strip() for c in df.columns]
        df["text"] = df["text"].astype(str)
        df["month"] = pd.to_datetime(df["published_at"], errors="coerce") \
            .dt.to_period("M").astype(str)
        _state["df"] = df
    return _state["df"]


def read_metrics(name):
    path = os.path.join(RESULTS_DIR, name)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read()
    return "Not available."


# --- endpoints ----------------------------------------------------------------
@app.get("/api/overview")
def overview():
    df = get_df()
    total = len(df)
    protest = int((df["pred"] == 1).sum())

    ts = df[df["month"] != "NaT"]
    grp = ts.groupby("month")["pred"].agg(protest="sum", total="count")
    timeline = [{"month": m, "protest": int(r.protest), "total": int(r.total)}
                for m, r in grp.iterrows()]

    bins = [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.01]
    cats = pd.cut(df["protest_prob"], bins=bins, right=False)
    hist = cats.value_counts().sort_index()
    histogram = [{"bucket": f"{int(iv.left*100)}-{int(min(iv.right,1)*100)}%",
                  "count": int(c)} for iv, c in hist.items()]

    return {"total": total, "protest": protest,
            "protest_pct": round(protest / total * 100, 1),
            "timeline": timeline, "histogram": histogram}


@app.get("/api/keywords")
def keywords():
    path = os.path.join(RESULTS_DIR, "top_keywords.txt")
    items = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            next(f, None)
            for ln in f:
                parts = ln.strip().split("\t")
                if len(parts) == 3:
                    items.append({"word": parts[0], "share": float(parts[1]),
                                  "count": int(parts[2])})
    return {"keywords": items}


@app.get("/api/videos")
def videos(limit: int = 12):
    df = get_df()
    grp = df.groupby("video_title")["pred"].agg(protest="sum", total="count")
    grp = grp[grp["total"] >= 10].sort_values("protest", ascending=False).head(limit)
    return {"videos": [{"title": t[:70], "protest": int(r.protest),
                        "total": int(r.total)} for t, r in grp.iterrows()]}


@app.get("/api/comments")
def comments(kind: str = "all", q: str = "", sort: str = "prob", limit: int = 200):
    df = get_df()
    if kind == "protest":
        df = df[df["pred"] == 1]
    elif kind == "non":
        df = df[df["pred"] == 0]
    if q.strip():
        df = df[df["text"].str.contains(q, case=False, na=False)]
    if sort == "likes":
        df = df.sort_values("like_count", ascending=False)
    else:
        df = df.sort_values("protest_prob", ascending=False)
    rows = df.head(limit)[
        ["text", "pred", "protest_prob", "like_count", "published_at"]]
    return {"count": int(len(df)),
            "comments": rows.to_dict(orient="records")}


def parse_metrics(text, name):
    """Pull the TEST F1 / recall / accuracy out of a metrics report."""
    f1 = re.search(r"=== TEST \(F1 = ([\d.]+)\)", text)
    test_part = text.split("=== TEST")[-1] if "=== TEST" in text else text
    # anchor to a line that STARTS with "Protest" (so it doesn't match "Non-Protest")
    prot = re.search(r"(?m)^\s*Protest\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", test_part)
    acc = re.search(r"accuracy\s+([\d.]+)", test_part)
    return {
        "name": name,
        "f1": f1.group(1) if f1 else "-",
        "recall": prot.group(2) if prot else "-",
        "accuracy": f"{float(acc.group(1)) * 100:.1f}%" if acc else "-",
    }


@app.get("/api/models")
def models():
    base = read_metrics("baseline_metrics.txt")
    muril = read_metrics("muril_metrics.txt")
    xlmr = read_metrics("xlmr_metrics.txt")
    return {
        "summary": [
            parse_metrics(base, "Baseline — TF-IDF + Logistic Regression"),
            parse_metrics(muril, "MuRIL — fine-tuned transformer"),
            parse_metrics(xlmr, "XLM-R — fine-tuned transformer"),
        ],
        "baseline": base, "muril": muril, "xlmr": xlmr,
    }


class ClassifyIn(BaseModel):
    text: str


@app.post("/api/classify")
def classify(body: ClassifyIn):
    tok, model = get_model()
    enc = tok([body.text], truncation=True, padding=True,
              max_length=config.MAX_LEN, return_tensors="pt")
    with torch.no_grad():
        logits = model(**enc).logits
    prob = torch.softmax(logits, dim=1)[0, 1].item()
    return {"protest_prob": round(prob, 4),
            "label": "Protest" if prob >= 0.5 else "Non-Protest"}
