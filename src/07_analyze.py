"""
Stage 7 - Analysis (crash-resistant, resumable).

Runs the best model (MuRIL) over ALL cleaned comments and produces:
  1. data/clean -> results/all_predictions.csv   (comment_id, pred, protest_prob, ...)
  2. results/proportion.png, timeline.png, top_keywords.png, top_keywords.txt

Built for an UNSTABLE 6 GB laptop GPU (RTX 4050). For stability it:
  - uses a small, FIXED-shape batch (padding to MAX_LEN) so the CUDA allocator
    reuses the same memory blocks instead of re-allocating every batch;
  - does NOT call empty_cache() in the hot loop (that alloc/free churn is a main
    cause of driver resets) - it only clears on the rare recovery path;
  - rests the GPU briefly after each batch and each chunk to keep power and
    temperature down;
  - writes a checkpoint after every chunk and retries a failed batch one item at
    a time, so a hiccup never loses work. If the GPU still trips, just rerun -
    it resumes from the checkpoint.

Predictions are computed in fp32, so results are identical to before.

    python src/07_analyze.py            # uses GPU if available, else CPU

Usage notes:
  - CHUNK = comments classified per checkpoint flush.
  - GPU batch stays small (config.INFER_BATCH); CPU batch larger, all cores.
"""

import os

os.environ["USE_TF"] = "0"
os.environ["USE_TORCH"] = "1"
os.environ["TRANSFORMERS_NO_ADVISORY_WARNINGS"] = "1"
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from sklearn.feature_extraction.text import CountVectorizer
from transformers import AutoModelForSequenceClassification, AutoTokenizer

import config

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

RESULTS_DIR = os.path.join(config.PROJECT_ROOT, "results")
MODEL_DIR = os.path.join(config.PROJECT_ROOT, "models", "muril")
CKPT = os.path.join(RESULTS_DIR, "_pred_checkpoint.csv")

CHUNK = 200            # comments per checkpoint flush
REST_SECONDS = 0.5     # pause between chunks so the GPU isn't pegged

STOPWORDS = {
    "le", "ley", "lai", "hoina", "huncha", "hune", "bhane", "garera",
    "gari", "garne", "aru", "ani", "pani", "tara", "yesto", "sanga", "hudaina",
    "agar", "aba", "kina", "vako", "bhayo", "nai", "hai", "bhai", "haru",
    "vanne", "bhako", "hola", "raicha", "rahecha", "matra", "jasto",
    "the", "and", "for", "you", "are", "this", "that", "with", "not", "but",
    "all", "our", "your", "they", "have", "from", "was", "what", "who",
}


def load_done():
    if os.path.exists(CKPT):
        d = pd.read_csv(CKPT)
        return dict(zip(d["comment_id"].astype(str), zip(d["pred"], d["protest_prob"])))
    return {}


def _predict_probs(model, tok, texts, device):
    """Protest probability for a list of texts. Fixed-shape (max_length) padding
    so every batch is the SAME tensor size - this lets the CUDA caching allocator
    reuse the same memory blocks instead of re-allocating on every batch, which is
    the main cause of fragmentation-driven 'GPU is lost' crashes on a small card.
    Softmax is computed in fp32 so predictions are bit-for-bit the same as before."""
    enc = tok(texts, truncation=True, padding="max_length",
              max_length=config.MAX_LEN, return_tensors="pt").to(device)
    with torch.inference_mode():
        logits = model(**enc).logits
    return torch.softmax(logits.float(), dim=1)[:, 1].detach().cpu().numpy()


def classify_resumable(df):
    """Classify every comment, checkpointing per chunk. Resumes if rerun."""
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda":
        torch.cuda.set_per_process_memory_fraction(config.GPU_MEM_FRACTION, 0)
        # Deterministic, fixed-shape workload: pick algorithms once and reuse them.
        torch.backends.cudnn.benchmark = False
        batch = config.INFER_BATCH
    else:
        torch.set_num_threads(os.cpu_count() or 4)
        batch = 64
    print(f"Device: {device} | chunk={CHUNK} batch={batch}")

    tok = AutoTokenizer.from_pretrained(MODEL_DIR)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_DIR).to(device)
    model.eval()

    done = load_done()
    todo = df[~df["comment_id"].astype(str).isin(done)].reset_index(drop=True)
    print(f"Already done: {len(done)} | remaining: {len(todo)}")

    new_first = not os.path.exists(CKPT)
    for start in range(0, len(todo), CHUNK):
        part = todo.iloc[start:start + CHUNK]
        texts = part["text"].astype(str).tolist()
        ids = part["comment_id"].tolist()
        rows = []
        for i in range(0, len(texts), batch):
            chunk_txt = texts[i:i + batch]
            try:
                probs = _predict_probs(model, tok, chunk_txt, device)
            except RuntimeError as exc:
                # A transient CUDA hiccup or memory spike: rest, clear once, and
                # retry this batch one item at a time so we always make progress.
                print(f"  recovering from GPU error ({str(exc)[:60]}...)", flush=True)
                if device == "cuda":
                    torch.cuda.empty_cache()
                time.sleep(3.0)
                probs = np.concatenate([
                    _predict_probs(model, tok, [t], device) for t in chunk_txt
                ])
            for cid, prob in zip(ids[i:i + batch], probs):
                rows.append({"comment_id": cid, "pred": int(prob >= 0.5),
                             "protest_prob": round(float(prob), 4)})
            if device == "cuda" and config.GPU_BREATHE_SECONDS > 0:
                time.sleep(config.GPU_BREATHE_SECONDS)  # small rest each batch
        # flush this chunk to the checkpoint
        pd.DataFrame(rows).to_csv(CKPT, mode="a", header=new_first,
                                  index=False, encoding="utf-8")
        new_first = False
        n_done = start + len(part) + len(done)
        print(f"  checkpoint: {n_done}/{len(df)} done", flush=True)
        if device == "cuda":
            time.sleep(REST_SECONDS)   # let the GPU breathe between chunks


def build_outputs(df):
    ckpt = pd.read_csv(CKPT)
    ckpt["comment_id"] = ckpt["comment_id"].astype(str)
    df["comment_id"] = df["comment_id"].astype(str)
    merged = df.merge(ckpt, on="comment_id", how="inner")
    merged.to_csv(os.path.join(RESULTS_DIR, "all_predictions.csv"),
                  index=False, encoding="utf-8")
    return merged


def plot_proportion(df):
    vals = [int((df["pred"] == 0).sum()), int((df["pred"] == 1).sum())]
    plt.figure(figsize=(5, 5))
    plt.pie(vals, labels=["Non-Protest", "Protest"], autopct="%1.1f%%",
            startangle=90, colors=["#9ec5fe", "#f1746a"])
    plt.title(f"Protest vs Non-Protest discourse (n={len(df)})")
    plt.savefig(os.path.join(RESULTS_DIR, "proportion.png"), dpi=120, bbox_inches="tight")
    plt.close()
    return vals


def plot_timeline(df):
    d = df.dropna(subset=["published_at"]).copy()
    d["month"] = pd.to_datetime(d["published_at"], errors="coerce").dt.to_period("M")
    d = d.dropna(subset=["month"])
    grp = d.groupby("month")["pred"].agg(["sum", "count"])
    grp.index = grp.index.to_timestamp()
    plt.figure(figsize=(11, 4))
    plt.plot(grp.index, grp["sum"], marker="o", color="#d6336c", label="Protest comments")
    plt.plot(grp.index, grp["count"], marker=".", color="#adb5bd", label="All comments", alpha=0.7)
    plt.title("Protest-related comments over time (monthly)")
    plt.xlabel("Month"); plt.ylabel("Number of comments"); plt.legend(); plt.tight_layout()
    plt.savefig(os.path.join(RESULTS_DIR, "timeline.png"), dpi=120)
    plt.close()


def top_keywords(df, k=20):
    texts = df["text"].astype(str).str.lower()
    cv = CountVectorizer(min_df=8, token_pattern=r"[a-z]{3,}", stop_words=list(STOPWORDS))
    X = cv.fit_transform(texts)
    vocab = np.array(cv.get_feature_names_out())
    pro = np.asarray(X[df["pred"].values == 1].sum(axis=0)).ravel()
    tot = np.asarray(X.sum(axis=0)).ravel()
    share = pro / np.maximum(tot, 1)
    mask = (share >= 0.6) & (pro >= 15)
    idx = np.where(mask)[0]
    order = idx[np.argsort(pro[idx])[::-1][:k]]
    words, freqs = vocab[order], pro[order]
    plt.figure(figsize=(8, 7))
    plt.barh(words[::-1], freqs[::-1], color="#f1746a")
    plt.xlabel("Times the word appears in protest comments")
    plt.title("Top distinctive protest keywords"); plt.tight_layout()
    plt.savefig(os.path.join(RESULTS_DIR, "top_keywords.png"), dpi=120)
    plt.close()
    with open(os.path.join(RESULTS_DIR, "top_keywords.txt"), "w", encoding="utf-8") as f:
        f.write("word\tprotest_share\tprotest_count\n")
        for w, fr in zip(words, freqs):
            f.write(f"{w}\t{share[vocab.tolist().index(w)]:.2f}\t{int(fr)}\n")
    return list(words)


def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    df = pd.read_csv(config.CLEAN_COMMENTS_CSV)
    df["text"] = df["text"].astype(str)

    classify_resumable(df)

    # all chunks done -> build final outputs
    merged = build_outputs(df)
    vals = plot_proportion(merged)
    plot_timeline(merged)
    kw = top_keywords(merged)
    n = len(merged)
    print(f"\nProtest: {vals[1]} ({vals[1]/n*100:.1f}%)  Non: {vals[0]} ({vals[0]/n*100:.1f}%)")
    print("Top keywords:", ", ".join(kw[:12]))
    print("Done -> results/all_predictions.csv + charts")
    print("(checkpoint kept at results/_pred_checkpoint.csv; delete it to re-classify)")


if __name__ == "__main__":
    main()
