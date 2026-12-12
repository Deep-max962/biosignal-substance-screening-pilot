"""Draw the two headline result figures from the final result tables.

Input : lakehouse/reports/nb04_pairs_tests.csv
        (written by notebook 04 in the final project run)
Output: results/figures/paired_effects_any_drink.png
        results/figures/heart_rate_change_by_drink.png

Run from the repository root:  python src/make_result_figures.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "lakehouse" / "reports"
OUT = ROOT / "results" / "figures"


def paired_effects() -> Path:
    df = pd.read_csv(REPORTS / "nb04_pairs_tests.csv")
    df = df[df.scope == "any drink (15 pairs)"].sort_values("hedges_gz")
    fig, ax = plt.subplots(figsize=(8, 5.5))
    colors = ["#2b8cbe" if g > 0 else "#e6550d" for g in df.hedges_gz]
    ax.barh(df.measure, df.hedges_gz, color=colors)
    ax.axvline(0, color="black", lw=0.8)
    for y, (g, p, ph) in enumerate(zip(df.hedges_gz, df.p_exact, df.p_holm)):
        ax.text(g + (0.02 if g >= 0 else -0.02), y, f"p={p:.3f} | Holm {ph:.2f}",
                va="center", ha="left" if g >= 0 else "right", fontsize=8)
    ax.set_xlabel("Hedges g_z (after − before), 15 within-person pairs")
    ax.set_title("Change after drinking (any drink), exact permutation tests")
    ax.set_xlim(-0.9, 1.2)
    fig.tight_layout()
    path = OUT / "paired_effects_any_drink.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def heart_rate_by_drink() -> Path:
    df = pd.read_csv(REPORTS / "nb04_pairs_tests.csv")
    df = df[df.measure == "Heart rate (bpm)"].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    y = range(len(df))
    ax.errorbar(df.mean_change, y, xerr=[df.mean_change - df.ci95_low, df.ci95_high - df.mean_change],
                fmt="o", color="#542788", capsize=4)
    ax.set_yticks(list(y), df.scope)
    ax.axvline(0, color="black", lw=0.8)
    for i, r in df.iterrows():
        ax.text(r.ci95_high + 0.2, i, f"{r.mean_change:+.1f} bpm, {r.pairs_up}/{r.n_pairs} up, p={r.p_exact:.3f}",
                va="center", fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(min(df.ci95_low.min() - 1, -2), df.ci95_high.max() + 7)
    ax.set_xlabel("Heart-rate change after − before (bpm, mean with 95% bootstrap CI)")
    ax.set_title("Heart rate rose after tea and after the mint-water control alike")
    fig.tight_layout()
    path = OUT / "heart_rate_change_by_drink.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for p in (paired_effects(), heart_rate_by_drink()):
        print("wrote", p.relative_to(ROOT))
