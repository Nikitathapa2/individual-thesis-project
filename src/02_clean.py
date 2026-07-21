"""
Stage 2 - Cleaning.

Turns data/raw/raw_comments.csv into data/clean/clean_comments.csv by removing
the noise we saw in the raw data: HTML entities, URLs, duplicates, emoji-only
comments, foreign-script comments, and off-topic (e.g. Kenya) videos.

Keeps Latin (Romanized Nepali + English) and Devanagari (Nepali) text - the two
scripts the project actually cares about.

Usage (from the nepal-protest folder):
    python src/02_clean.py
"""

import html
import os
import re
import sys
import unicodedata

import pandas as pd

import config

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

URL_RE = re.compile(r"https?://\S+|www\.\S+")
WHITESPACE_RE = re.compile(r"\s+")
DEVANAGARI = (0x0900, 0x097F)

# Emoji, pictographs, dingbats, flags, symbols, and the joiners/variation
# selectors that glue them together. Removed from the comment text.
EMOJI_RE = re.compile(
    "["
    "\U0001F000-\U0001FAFF"   # emoji, pictographs, transport, symbols-extended
    "\U00002600-\U000026FF"   # miscellaneous symbols (sun, umbrella, fist...)
    "\U00002700-\U000027BF"   # dingbats (scissors, plane, heart, check...)
    "\U00002B00-\U00002BFF"   # stars, misc symbols & arrows
    "\U00002190-\U000021FF"   # arrows
    "\U0001F1E6-\U0001F1FF"   # regional indicator (flags)
    "\U0000FE00-\U0000FE0F"   # variation selectors
    "\U00002122\U00002139\U00002328\U00003030\U0000303D"
    "\U00002000-\U0000200D"   # spaces + zero-width joiner
    "\U0000FE0F\U0000200D"
    "]+",
    flags=re.UNICODE,
)


def normalise_text(text):
    """Decode HTML entities, strip URLs, remove emojis, collapse whitespace."""
    text = html.unescape(str(text))
    text = URL_RE.sub(" ", text)
    text = EMOJI_RE.sub(" ", text)
    text = WHITESPACE_RE.sub(" ", text).strip()
    return text


def script_counts(text):
    """Count letters by script: (latin, devanagari, other)."""
    latin = deva = other = 0
    for ch in text:
        if not unicodedata.category(ch).startswith("L"):
            continue  # skip emoji, digits, punctuation, spaces
        code = ord(ch)
        if ("a" <= ch.lower() <= "z"):
            latin += 1
        elif DEVANAGARI[0] <= code <= DEVANAGARI[1]:
            deva += 1
        else:
            other += 1
    return latin, deva, other


def count_alpha_words(text):
    return sum(1 for w in text.split() if any(c.isalpha() for c in w))


def is_offtopic(title):
    t = str(title).lower()
    return any(term in t for term in config.OFFTOPIC_TITLE_TERMS)


def main():
    os.makedirs(config.CLEAN_DIR, exist_ok=True)
    df = pd.read_csv(config.RAW_COMMENTS_CSV)
    start = len(df)
    report = []

    def drop(mask, reason):
        nonlocal df
        removed = mask.sum()
        df = df[~mask].copy()
        report.append((reason, int(removed)))

    # 1. Off-topic videos (Kenya / Bangladesh / etc.)
    drop(df["video_title"].apply(is_offtopic), "off-topic video")

    # 2. Normalise text
    df["text"] = df["text"].apply(normalise_text)

    # 3. Empty after normalising
    drop(df["text"].str.strip() == "", "empty after clean")

    # 4. Too short
    drop(df["text"].str.len() < config.MIN_CHARS, f"under {config.MIN_CHARS} chars")
    drop(df["text"].apply(count_alpha_words) < config.MIN_ALPHA_WORDS,
         f"under {config.MIN_ALPHA_WORDS} words")

    # 5. Script filter: drop emoji-only and foreign-script comments.
    # Store counts as columns so they stay aligned with rows across drops.
    df[["_latin", "_deva", "_other"]] = df["text"].apply(
        lambda t: pd.Series(script_counts(t))
    )
    drop((df["_latin"] + df["_deva"]) == 0, "no Latin/Devanagari letters")
    drop(df["_other"] > (df["_latin"] + df["_deva"]), "mostly foreign script")
    df = df.drop(columns=["_latin", "_deva", "_other"])

    # 6. Duplicate text (keep first)
    drop(df["text"].duplicated(), "duplicate text")

    df.to_csv(config.CLEAN_COMMENTS_CSV, index=False, encoding="utf-8")

    print("Cleaning report")
    print("-" * 34)
    print(f"{'started with':<28}{start:>6}")
    for reason, n in report:
        print(f"  - {reason:<24}{n:>6}")
    print("-" * 34)
    print(f"{'kept':<28}{len(df):>6}")
    print(f"\nSaved to {config.CLEAN_COMMENTS_CSV}")


if __name__ == "__main__":
    main()
