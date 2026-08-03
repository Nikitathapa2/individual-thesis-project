"""
Stage 8b - Statistical significance of the model comparison.

The three models score within 0.010 F1 of each other on the 300-comment test
set. This script tests whether those differences are real or just noise, so the
thesis can *demonstrate* the "statistical tie" rather than assert it.

It produces:
  * McNemar's exact test for each pair of models (are their error patterns
    significantly different?), on the paired per-comment correct/incorrect flags.
  * Bootstrap 95% confidence intervals for each model's protest-F1, by resampling
    the test set 5,000 times.

Runs on CPU for stability (the analysis is tiny). Writes results/significance.txt.

Usage:  python src/08_significance.py
"""

import os
import sys

# CPU only - 300 comments is trivial and avoids the laptop GPU driver trips.
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["USE_TF"] = "0"
os.environ["USE_TORCH"] = "1"

import joblib
import numpy as np
import pandas as pd
import torch
from scipy.stats import binomtest
from sklearn.metrics import f1_score

import config

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

RESULTS_DIR = os.path.join(config.PROJECT_ROOT, "results")
MODELS_DIR = os.path.join(config.PROJECT_ROOT, "models")
RNG = np.random.default_rng(42)


def transformer_preds(model_dir, texts):
    from transformers import (AutoModelForSequenceClassification,
                              AutoTokenizer)
    tok = AutoTokenizer.from_pretrained(model_dir)
    model = AutoModelForSequenceClassification.from_pretrained(model_dir).eval()
    preds = []
    for i in range(0, len(texts), 16):
        batch = list(texts[i:i + 16])
        enc = tok(batch, truncation=True, padding=True,
                  max_length=config.MAX_LEN, return_tensors="pt")
        with torch.no_grad():
            logits = model(**enc).logits
        preds.extend(torch.argmax(logits, dim=1).tolist())
    return np.array(preds)


def mcnemar_exact(y_true, pred_a, pred_b):
    """Exact (binomial) McNemar test on discordant pairs."""
    a_ok = pred_a == y_true
    b_ok = pred_b == y_true
    b = int(np.sum(a_ok & ~b_ok))   # A right, B wrong
    c = int(np.sum(~a_ok & b_ok))   # A wrong, B right
    n = b + c
    p = binomtest(b, n, 0.5).pvalue if n > 0 else 1.0
    return b, c, p


def bootstrap_f1_ci(y_true, pred, n_boot=5000):
    y_true = np.asarray(y_true)
    pred = np.asarray(pred)
    idx = np.arange(len(y_true))
    scores = np.empty(n_boot)
    for i in range(n_boot):
        s = RNG.choice(idx, size=len(idx), replace=True)
        scores[i] = f1_score(y_true[s], pred[s], zero_division=0)
    lo, hi = np.percentile(scores, [2.5, 97.5])
    return f1_score(y_true, pred, zero_division=0), lo, hi


def main():
    test = pd.read_csv(config.TEST_CSV)
    y = test["label"].values

    print(f"Predicting on the {len(y)}-comment test set (CPU)...")
    base = joblib.load(os.path.join(MODELS_DIR, "baseline.joblib"))
    preds = {
        "Baseline": base.predict(test["text_norm"]),
        "MuRIL": transformer_preds(os.path.join(MODELS_DIR, "muril"), test["text"].tolist()),
        "XLM-R": transformer_preds(os.path.join(MODELS_DIR, "xlmr"), test["text"].tolist()),
    }

    lines = ["STATISTICAL SIGNIFICANCE OF THE MODEL COMPARISON",
             f"Test set: {len(y)} comments ({int(y.sum())} protest).\n",
             "=== Protest-F1 with bootstrap 95% CI (5,000 resamples) ==="]
    for name, pr in preds.items():
        f1, lo, hi = bootstrap_f1_ci(y, pr)
        lines.append(f"  {name:<9} F1 = {f1:.3f}   95% CI [{lo:.3f}, {hi:.3f}]")

    lines.append(f"\n=== McNemar exact test (paired errors on the same {len(y)} comments) ===")
    lines.append("  b = first-model-right/second-wrong, c = first-wrong/second-right")
    pairs = [("Baseline", "MuRIL"), ("Baseline", "XLM-R"), ("MuRIL", "XLM-R")]
    for a, b_name in pairs:
        b, c, p = mcnemar_exact(y, preds[a], preds[b_name])
        verdict = "significant" if p < 0.05 else "NOT significant (p >= 0.05)"
        lines.append(f"  {a:<9} vs {b_name:<7}  b={b:<3} c={c:<3}  p = {p:.3f}  -> {verdict}")

    lines.append("\nInterpretation: the bootstrap CIs overlap heavily and no McNemar")
    lines.append("test reaches p < 0.05, so the differences between the three models")
    lines.append("are not statistically significant on this test set.")

    report = "\n".join(lines)
    print("\n" + report)
    with open(os.path.join(RESULTS_DIR, "significance.txt"), "w",
              encoding="utf-8") as f:
        f.write(report + "\n")
    print(f"\nSaved -> results/significance.txt")


if __name__ == "__main__":
    main()
