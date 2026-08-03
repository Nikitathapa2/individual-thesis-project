"""
Generate the extra project figures used in the dissertation, from the real
project data and results. Run after Stage 7 (predictions) and Stage 8b
(significance).

Produces, in results/:
  * dataset_funnel.png     - how the data shrinks through the pipeline
  * model_comparison.png   - test F1 of the three models with bootstrap 95% CI
  * prob_distribution.png  - spread of MuRIL protest probabilities over 5,141

Uses the Agg backend so it runs headless. Usage: python src/make_figures.py
"""

import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import config

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

RESULTS_DIR = os.path.join(config.PROJECT_ROOT, "results")
PRED_CSV = os.path.join(RESULTS_DIR, "all_predictions.csv")

INK = "#111827"
BLUE = "#2563eb"
RED = "#dc2626"
GREY = "#9ca3af"
GRID = "#e5e7eb"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "text.color": INK,
    "axes.edgecolor": GREY, "axes.labelcolor": INK, "xtick.color": INK,
    "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "figure.dpi": 150,
})


def dataset_funnel():
    stages = ["Raw\n18,306", "Clean\n13,301", "Labelled\n2,500",
              "Train\n1,750", "Val\n375", "Test\n375"]
    vals = [18306, 13301, 2500, 1750, 375, 375]
    colors = [GREY, GREY, BLUE, "#3b82f6", "#93c5fd", "#93c5fd"]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    bars = ax.bar(range(len(vals)), vals, color=colors, width=0.62)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 220, f"{v:,}",
                ha="center", va="bottom", fontsize=10, color=INK)
    ax.set_xticks(range(len(stages)))
    ax.set_xticklabels(stages, fontsize=9.5)
    ax.set_ylabel("Number of comments")
    ax.set_ylim(0, 20000)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS_DIR, "dataset_funnel.png"), bbox_inches="tight")
    plt.close(fig)
    print("  wrote dataset_funnel.png")


def model_comparison():
    # Values from results/significance.txt (src/08_significance.py).
    names = ["Baseline\n(TF-IDF + LR)", "MuRIL", "XLM-R"]
    f1 = [0.777, 0.742, 0.721]
    ci_lo = [0.714, 0.677, 0.652]
    ci_hi = [0.833, 0.802, 0.783]
    err = [[f - lo for f, lo in zip(f1, ci_lo)], [hi - f for f, hi in zip(f1, ci_hi)]]
    colors = [GREY, BLUE, "#60a5fa"]
    fig, ax = plt.subplots(figsize=(7, 4))
    bars = ax.bar(range(3), f1, color=colors, width=0.55,
                  yerr=err, capsize=7, ecolor=INK,
                  error_kw={"elinewidth": 1.4})
    for b, v in zip(bars, f1):
        ax.text(b.get_x() + b.get_width() / 2, v - 0.06, f"{v:.3f}",
                ha="center", va="top", color="white", fontsize=11, fontweight="bold")
    ax.set_xticks(range(3))
    ax.set_xticklabels(names)
    ax.set_ylabel("Protest F1 (test set)")
    ax.set_ylim(0.5, 0.85)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_title("Test F1 with bootstrap 95% confidence intervals",
                 fontsize=11.5, color=INK, pad=10)
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS_DIR, "model_comparison.png"), bbox_inches="tight")
    plt.close(fig)
    print("  wrote model_comparison.png")


def prob_distribution():
    df = pd.read_csv(PRED_CSV, skipinitialspace=True)
    df.columns = [c.strip() for c in df.columns]
    p = df["protest_prob"].astype(float)
    fig, ax = plt.subplots(figsize=(7.5, 4))
    bins = [i / 20 for i in range(21)]
    ax.hist(p[p < 0.5], bins=bins, color=BLUE, alpha=0.85, label="Predicted non-protest")
    ax.hist(p[p >= 0.5], bins=bins, color=RED, alpha=0.85, label="Predicted protest")
    ax.axvline(0.5, color=INK, linestyle="--", linewidth=1)
    ax.text(0.5, ax.get_ylim()[1] * 0.94, " decision threshold 0.5",
            fontsize=9, color=INK, va="top")
    ax.set_xlabel("MuRIL protest probability")
    ax.set_ylabel("Number of comments")
    ax.set_xlim(0, 1)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS_DIR, "prob_distribution.png"), bbox_inches="tight")
    plt.close(fig)
    print("  wrote prob_distribution.png")


def main():
    print("Generating figures into results/ ...")
    dataset_funnel()
    model_comparison()
    prob_distribution()
    print("Done.")


if __name__ == "__main__":
    main()
