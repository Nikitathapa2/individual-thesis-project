"""
Stage 4 - Preprocess + split.

Takes data/labeled/labeled.csv and produces a stratified train/val/test split
(70/15/15) so every model is trained and judged on the same data. The test set
is the "final exam": it is never looked at until Stage 6 evaluation.

Light text normalisation (a `text_norm` column) is added for the classical
baseline; the transformer uses the raw `text`.

Usage: python src/04_preprocess.py
"""

import os
import re
import sys

import pandas as pd
from sklearn.model_selection import train_test_split

import config

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

WS = re.compile(r"\s+")


def normalise(text):
    """Light normalisation for the classical baseline (lowercase, tidy spaces)."""
    text = str(text).lower()
    text = WS.sub(" ", text).strip()
    return text


def report(name, df):
    n = len(df)
    pro = int((df["label"] == 1).sum())
    print(f"  {name:<7} {n:>5}   protest {pro:>4} ({pro/n*100:4.1f}%)   "
          f"non {n-pro:>4} ({(n-pro)/n*100:4.1f}%)")


def main():
    os.makedirs(config.SPLITS_DIR, exist_ok=True)
    df = pd.read_csv(config.LABELED_CSV)
    df = df.dropna(subset=["text", "label"]).copy()
    df["label"] = df["label"].astype(int)
    df["text_norm"] = df["text"].apply(normalise)

    # First split off train; then split the remainder into val/test.
    rest_frac = config.VAL_FRAC + config.TEST_FRAC
    train, rest = train_test_split(
        df, test_size=rest_frac, stratify=df["label"],
        random_state=config.SPLIT_SEED)
    val, test = train_test_split(
        rest, test_size=config.TEST_FRAC / rest_frac, stratify=rest["label"],
        random_state=config.SPLIT_SEED)

    cols = ["comment_id", "text", "text_norm", "label"]
    val[cols].to_csv(config.VAL_CSV, index=False, encoding="utf-8")
    test[cols].to_csv(config.TEST_CSV, index=False, encoding="utf-8")

    # Optionally augment the TRAIN split with synthetic data (train only - never
    # val/test, so reported metrics stay honest). Disabled if the file is absent.
    synth_path = os.path.join(config.LABELED_DIR, "synthetic_train.csv")
    n_synth = 0
    if os.path.exists(synth_path):
        synth = pd.read_csv(synth_path)
        synth["text_norm"] = synth["text"].apply(normalise)
        train = pd.concat([train[cols], synth[cols]], ignore_index=True)
        n_synth = len(synth)
    train[cols].to_csv(config.TRAIN_CSV, index=False, encoding="utf-8")

    print(f"Split {len(df)} REAL labeled comments (seed {config.SPLIT_SEED}):")
    report("train", train)
    report("val", val)
    report("test", test)
    if n_synth:
        print(f"\n(train includes {n_synth} synthetic rows; val/test are 100% real)")
    print(f"\nSaved to {config.SPLITS_DIR}")


if __name__ == "__main__":
    main()
