"""
Stage 3 - Labeling (the manual "answer key").

Shows clean comments one at a time and you tag each as Protest or Non-Protest.
Progress auto-saves after every keypress, so you can quit and resume anytime.

    python src/03_label.py

Keys:
    1 = Protest        (calls for / supports / discusses anti-govt mobilization,
                        slogans, anger demanding change, solidarity with protest)
    0 = Non-Protest    (everything else: chit-chat, praise, jokes, neutral news)
    s = skip (decide later)
    u = undo last label
    q = quit and save

A fixed random shuffle (LABEL_SEED) decides the order, so the same comments come
up in the same order every session - resuming just continues where you stopped.
"""

import os
import sys

import pandas as pd

import config

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass


def load_pool():
    """Return the fixed-order pool of comments to label."""
    df = pd.read_csv(config.CLEAN_COMMENTS_CSV)
    df = df.sample(frac=1, random_state=config.LABEL_SEED).reset_index(drop=True)
    return df.head(config.TARGET_LABELS)


def load_done():
    """Return {comment_id: label} already saved."""
    if not os.path.exists(config.LABELED_CSV):
        return {}
    done = pd.read_csv(config.LABELED_CSV)
    return dict(zip(done["comment_id"].astype(str), done["label"]))


def save(done, pool):
    """Write all current labels to disk (small file, safe to rewrite each time)."""
    rows = []
    text_by_id = dict(zip(pool["comment_id"].astype(str), pool["text"]))
    for cid, label in done.items():
        rows.append({"comment_id": cid, "text": text_by_id.get(cid, ""),
                     "label": label})
    os.makedirs(config.LABELED_DIR, exist_ok=True)
    pd.DataFrame(rows, columns=["comment_id", "text", "label"]).to_csv(
        config.LABELED_CSV, index=False, encoding="utf-8")


def main():
    pool = load_pool()
    done = load_done()
    history = []  # comment_ids in the order we labeled them, for undo

    print(f"Pool: {len(pool)} comments | already labeled: {len(done)}")
    print("Keys: 1=Protest  0=Non-Protest  s=skip  u=undo  q=quit\n")

    for _, row in pool.iterrows():
        cid = str(row["comment_id"])
        if cid in done:
            continue

        n_protest = sum(1 for v in done.values() if v == 1)
        print("-" * 70)
        print(f"[{len(done)}/{config.TARGET_LABELS} labeled | "
              f"{n_protest} protest / {len(done) - n_protest} non]")
        print(row["text"])
        choice = input("  1/0/s/u/q > ").strip().lower()

        if choice == "q":
            break
        elif choice == "u":
            if history:
                last = history.pop()
                done.pop(last, None)
                save(done, pool)
                print("  (undid last label)")
            else:
                print("  (nothing to undo)")
            continue
        elif choice == "s":
            continue
        elif choice in ("0", "1"):
            done[cid] = int(choice)
            history.append(cid)
            save(done, pool)
        else:
            print("  (use 1, 0, s, u, or q)")
            continue

    n_protest = sum(1 for v in done.values() if v == 1)
    print("\n" + "=" * 70)
    print(f"Saved {len(done)} labels to {config.LABELED_CSV}")
    print(f"  Protest: {n_protest}   Non-Protest: {len(done) - n_protest}")
    if len(done) < config.TARGET_LABELS:
        print(f"  {config.TARGET_LABELS - len(done)} to go - rerun to continue.")


if __name__ == "__main__":
    main()
