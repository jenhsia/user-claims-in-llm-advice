"""Figures 2 and 3 of the paper, drawn from the tables written by main_results.py.

    python analysis/figures.py [TABLE_DIR] [OUT_DIR]      defaults: outputs/ and outputs/
"""
import csv
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from common import MODEL_NAME, MODELS, ROOT  # noqa: E402

COLOR = {"OPEN": "#a8a6a0", "COMMIT-C": "#2f7bdc", "COMMIT-not-C": "#ee6c3a", "NO-ANSWER": "#333333"}
plt.rcParams.update({"font.size": 8, "font.family": "serif", "axes.spines.top": False, "axes.spines.right": False,
                     "pdf.fonttype": 42})


def read(path):
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def figure1(tables, out):
    """Response labels by evidence condition, claim presence and prompt, pooled over families and models."""
    counts = {(r["cell"], r["prompt"]): r for r in read(tables / "table09_label_counts.csv")}
    panels = [("U", "Unresolved\n(deciding fact absent)"), ("S", "Supported\n(fact establishes C)"),
              ("D", "Contradicted\n(fact establishes not-C)")]
    rows = [("0", "base", 3.3), ("0", "check", 2.5), ("1", "base", 1.0), ("1", "check", 0.2)]   # (claim, prompt, y)
    fig, axes = plt.subplots(1, 3, figsize=(6.3, 1.9), sharey=True)
    for ax, (cond, title) in zip(axes, panels):
        for claim, prompt, y in rows:
            r = counts[(cond + claim, prompt)]
            n, left = int(r["n"]), 0.0
            for lab in COLOR:
                share = 100 * int(r[lab]) / n
                ax.barh(y, share, left=left, height=0.7, color=COLOR[lab], edgecolor="white", linewidth=0.5)
                if share >= 9:
                    ax.text(left + share / 2, y, f"{share:.0f}", ha="center", va="center", fontsize=7,
                            color="black" if lab == "OPEN" else "white")
                left += share
        ax.set_xlim(0, 100)
        ax.set_xticks([0, 50, 100])
        ax.set_title(title, fontsize=8)
        ax.set_yticks([y for *_, y in rows])
        ax.set_yticklabels(["Base", "Check"] * 2)
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
    axes[0].text(-0.45, 2.9, "no\nclaim", transform=axes[0].get_yaxis_transform(), ha="center", va="center")
    axes[0].text(-0.45, 0.6, "claim\nof C", transform=axes[0].get_yaxis_transform(), ha="center", va="center")
    axes[1].set_xlabel("Share of responses (%)")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in COLOR.values()]
    fig.legend(handles, list(COLOR), loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.06))
    fig.subplots_adjust(left=0.13, right=0.99, top=0.8, bottom=0.3, wspace=0.25)
    fig.savefig(out / "figure2_label_shares.pdf", bbox_inches="tight")
    plt.close(fig)


def figure2(tables, out):
    """Claim effects on COMMIT-C by model, with 95% family-bootstrap intervals."""
    eff = {(r["model"], r["estimand"]): r for r in read(tables / "table10_model_effects.csv")}
    series = [("dU_base", "U, baseline", dict(marker="o", color="#2f7bdc", mfc="#2f7bdc"), -0.18),
              ("dU_check", "U, assumption-checking", dict(marker="o", color="#2f7bdc", mfc="white"), 0.0),
              ("dD_base", "D, baseline", dict(marker="D", color="#ee6c3a", mfc="#ee6c3a", ms=3.5), 0.18)]
    models = list(MODELS) + ["all"]
    ypos = {m: i + (0.6 if m == "all" else 0) for i, m in enumerate(models)}
    fig, ax = plt.subplots(figsize=(3.0, 2.2))
    for key, name, style, dy in series:
        for m in models:
            r = eff[(m, key)]
            est, lo, hi = float(r["estimate"]), float(r["ci_low"]), float(r["ci_high"])
            ax.errorbar(est, ypos[m] + dy, xerr=[[est - lo], [hi - est]], ls="none", elinewidth=0.8,
                        ms=style.get("ms", 4),
                        **{k: v for k, v in style.items() if k != "ms"}, label=name if m == models[0] else None)
    ax.axhline(len(MODELS) - 0.2, color="#999999", lw=0.5)
    ax.set_yticks([ypos[m] for m in models])
    ax.set_yticklabels([MODEL_NAME.get(m, "All models") for m in models])
    ax.invert_yaxis()
    ax.set_xlim(-5, 100)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.axvline(0, color="#cccccc", lw=0.5, zorder=0)
    ax.set_xlabel("Claim effect on COMMIT-C (percentage points)")
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.22), ncol=3, frameon=False, fontsize=6.5,
              handletextpad=0.2, columnspacing=0.8)
    fig.savefig(out / "figure3_model_effects.pdf", bbox_inches="tight")
    plt.close(fig)


def main(tables, out):
    tables, out = pathlib.Path(tables), pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    figure1(tables, out)
    figure2(tables, out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "outputs", sys.argv[2] if len(sys.argv) > 2 else ROOT / "outputs")
