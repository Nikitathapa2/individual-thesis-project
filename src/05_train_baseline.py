"""
Stage 5 - Baseline model (TF-IDF + Logistic Regression).

This is the "measuring stick" the transformer must beat (tests hypothesis H1).
It combines word n-grams and character n-grams - char n-grams matter a lot for
noisy, inconsistently-spelled Romanized Nepali.

Trains on the train split, reports Precision/Recall/F1 on val and test, saves the
model to models/baseline.joblib and a metrics report to results/.

Usage: python src/05_train_baseline.py
"""

import os
import sys

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.pipeline import FeatureUnion, Pipeline

import config

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

RESULTS_DIR = os.path.join(config.PROJECT_ROOT, "results")
MODELS_DIR = os.path.join(config.PROJECT_ROOT, "models")


def build_model():
    features = FeatureUnion([
        ("word", TfidfVectorizer(analyzer="word", ngram_range=(1, 2),
                                 min_df=2, sublinear_tf=True)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5),
                                 min_df=2, sublinear_tf=True)),
    ])
    clf = LogisticRegression(max_iter=2000, class_weight="balanced", C=1.0)
    return Pipeline([("tfidf", features), ("clf", clf)])


def evaluate(model, df, name, lines):
    pred = model.predict(df["text_norm"])
    f1 = f1_score(df["label"], pred)
    lines.append(f"\n=== {name} (F1 = {f1:.3f}) ===")
    lines.append(classification_report(df["label"], pred,
                 target_names=["Non-Protest", "Protest"], digits=3))
    lines.append("confusion matrix [rows=true, cols=pred]:")
    lines.append(str(confusion_matrix(df["label"], pred)))
    return f1


def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    os.makedirs(MODELS_DIR, exist_ok=True)

    train = pd.read_csv(config.TRAIN_CSV)
    val = pd.read_csv(config.VAL_CSV)
    test = pd.read_csv(config.TEST_CSV)

    model = build_model()
    model.fit(train["text_norm"], train["label"])

    lines = ["BASELINE: TF-IDF (word 1-2 + char 2-5) + Logistic Regression",
             f"train size = {len(train)}"]
    evaluate(model, val, "VALIDATION", lines)
    test_f1 = evaluate(model, test, "TEST", lines)

    report = "\n".join(lines)
    print(report)

    with open(os.path.join(RESULTS_DIR, "baseline_metrics.txt"), "w",
              encoding="utf-8") as f:
        f.write(report + "\n")
    joblib.dump(model, os.path.join(MODELS_DIR, "baseline.joblib"))
    print(f"\nSaved model -> models/baseline.joblib")
    print(f"Saved metrics -> results/baseline_metrics.txt")
    print(f"\nHeadline: baseline TEST F1 = {test_f1:.3f}")


if __name__ == "__main__":
    main()
