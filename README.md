<div align="center">

# Sentira &nbsp;·&nbsp; Nepal Gen-Z Protest Detection

**Detecting protest discourse in code-mixed Romanized Nepali–English social
media text — and monitoring Nepali protest news as it breaks.**

</div>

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
