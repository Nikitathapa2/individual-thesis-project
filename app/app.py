"""
Stage 8 - Dashboard / web app (Streamlit).

A simple web app on top of the fine-tuned MuRIL model:
  - Live classifier: paste any comment -> Protest / Non-Protest + confidence
  - Overview: how much discourse is protest, protest-over-time, top keywords
  - Browse: filter and search every classified comment
  - Models: baseline vs MuRIL comparison

Run from the nepal-protest folder:
    streamlit run app/app.py
"""

import os

os.environ["USE_TF"] = "0"
os.environ["USE_TORCH"] = "1"
os.environ["TRANSFORMERS_NO_ADVISORY_WARNINGS"] = "1"

import sys

import pandas as pd
import streamlit as st
import torch

# Make `import config` work when run via `streamlit run app/app.py`.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
import config  # noqa: E402

from transformers import (AutoModelForSequenceClassification,  # noqa: E402
                          AutoTokenizer)

RESULTS_DIR = os.path.join(config.PROJECT_ROOT, "results")
MODEL_DIR = os.path.join(config.PROJECT_ROOT, "models", "muril")
PRED_CSV = os.path.join(RESULTS_DIR, "all_predictions.csv")

st.set_page_config(page_title="Nepal Protest Monitor", page_icon="🇳🇵",
                   layout="wide")


@st.cache_resource
def load_model():
    tok = AutoTokenizer.from_pretrained(MODEL_DIR)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_DIR)
    model.eval()
    return tok, model


@st.cache_data
def load_predictions():
    if not os.path.exists(PRED_CSV):
        return None
    df = pd.read_csv(PRED_CSV)
    df["month"] = pd.to_datetime(df["published_at"], errors="coerce").dt.to_period("M")
    return df


def classify(text):
    tok, model = load_model()
    enc = tok([text], truncation=True, padding=True, max_length=config.MAX_LEN,
              return_tensors="pt")
    with torch.no_grad():
        logits = model(**enc).logits
    prob = torch.softmax(logits, dim=1)[0, 1].item()
    return prob


st.title("🇳🇵 Nepal Gen-Z Protest Monitor")
st.caption("Detecting protest discourse in code-mixed Nepali–English social media "
           "(fine-tuned MuRIL).")

tab1, tab2, tab3, tab4 = st.tabs(
    ["🔎 Live classifier", "📊 Overview", "🗂 Browse comments", "🤖 Models"])

# --- Live classifier ----------------------------------------------------------
with tab1:
    st.subheader("Classify a comment")
    st.write("Paste a comment (Romanized Nepali, Nepali, English, or a mix):")
    examples = {
        "— pick an example —": "",
        "Anti-government": "Yo chor sarkar lai hataunu parxa, aba youth jagne bela aayo!",
        "Slogan": "No not again, enough is enough!",
        "Not protest": "Wow what a beautiful song, congratulations to all the team",
    }
    pick = st.selectbox("Examples", list(examples.keys()))
    text = st.text_area("Comment", value=examples[pick], height=120,
                        placeholder="Type or paste a comment here...")

    if st.button("Classify", type="primary") and text.strip():
        prob = classify(text)
        label = "PROTEST" if prob >= 0.5 else "NON-PROTEST"
        conf = prob if prob >= 0.5 else 1 - prob
        col1, col2 = st.columns(2)
        if label == "PROTEST":
            col1.error(f"### 🔥 {label}")
        else:
            col1.info(f"### 💬 {label}")
        col2.metric("Protest probability", f"{prob*100:.1f}%")
        st.progress(prob)
        st.caption(f"Model confidence in this label: {conf*100:.1f}%")

# --- Overview -----------------------------------------------------------------
with tab2:
    df = load_predictions()
    if df is None:
        st.warning("Run `python src/07_analyze.py` first to generate predictions.")
    else:
        total = len(df)
        protest = int((df["pred"] == 1).sum())
        c1, c2, c3 = st.columns(3)
        c1.metric("Total comments", f"{total:,}")
        c2.metric("Protest comments", f"{protest:,}")
        c3.metric("Protest share", f"{protest/total*100:.1f}%")

        st.subheader("Protest-related comments over time")
        ts = df.dropna(subset=["month"]).copy()
        grp = ts.groupby(ts["month"].astype(str))["pred"].agg(
            Protest="sum", All="count")
        st.line_chart(grp)

        st.subheader("Top protest keywords")
        kw_png = os.path.join(RESULTS_DIR, "top_keywords.png")
        if os.path.exists(kw_png):
            st.image(kw_png, width=600)

# --- Browse -------------------------------------------------------------------
with tab3:
    df = load_predictions()
    if df is None:
        st.warning("Run `python src/07_analyze.py` first to generate predictions.")
    else:
        c1, c2 = st.columns([1, 2])
        only = c1.radio("Show", ["All", "Protest only", "Non-Protest only"])
        query = c2.text_input("Search text contains")
        view = df.copy()
        if only == "Protest only":
            view = view[view["pred"] == 1]
        elif only == "Non-Protest only":
            view = view[view["pred"] == 0]
        if query.strip():
            view = view[view["text"].str.contains(query, case=False, na=False)]
        view = view.sort_values("protest_prob", ascending=False)
        st.write(f"{len(view):,} comments")
        st.dataframe(
            view[["text", "pred", "protest_prob", "published_at"]]
            .rename(columns={"pred": "is_protest"}),
            use_container_width=True, height=500)

# --- Models -------------------------------------------------------------------
with tab4:
    st.subheader("Model comparison")
    st.write("The fine-tuned transformer is compared against a simple baseline "
             "(tests Hypothesis H1: ML beats keyword/baseline approaches).")
    for name, path in [("Baseline (TF-IDF + Logistic Regression)",
                        os.path.join(RESULTS_DIR, "baseline_metrics.txt")),
                       ("MuRIL (fine-tuned transformer)",
                        os.path.join(RESULTS_DIR, "muril_metrics.txt"))]:
        st.markdown(f"#### {name}")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                st.code(f.read(), language="text")
        else:
            st.info("Not trained yet.")
