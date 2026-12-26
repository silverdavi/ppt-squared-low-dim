#!/usr/bin/env python3
"""Figure 1: Dimension status ladder of the PPT^2 conjecture and exact witness margins.

Reads all values from analysis/metrics.json. Outputs figures/fig1_dimension_ladder.{pdf,png}.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figstyle as fs  # noqa: E402

C = fs.C


def main() -> None:
    m = json.loads((fs.ROOT / "analysis" / "metrics.json").read_text(encoding="utf-8"))
    sq = m["squares"]
    p10 = m["pair10"]
    s14 = m["square14"]
    w_exp = m["weight_exp"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 3.75), gridspec_kw={"width_ratios": [1.20, 1.02]})
    fig.subplots_adjust(wspace=0.38, bottom=0.28, top=0.90)

    # Panel a: Dimension ladder from d = 2 to d = 21
    ax1.axvspan(0.95, 3.62, color=C["PROVED"], alpha=0.17, zorder=0)
    ax1.axvspan(3.82, 9.50, color=C["OPEN"], alpha=0.44, zorder=0)
    ax1.axvline(10.0, color=C["THRESH"], linestyle="--", linewidth=1.05, zorder=1)

    ax1.text(
        2.285, 3.74, "Proved\nd = 2, 3",
        ha="center", va="top", fontsize=5.85, color=C["PROVED_INK"], fontweight="bold",
    )
    ax1.text(
        6.66, 3.74, "Open\nd = 4 to 9",
        ha="center", va="top", fontsize=5.95, color=C["ANNO"], fontweight="bold",
    )
    ax1.text(
        10.35, 0.16, r"$M_{10}$ to $M_6$ to $M_{10}$" + "\nfloor (d = 10)",
        ha="left", va="bottom", fontsize=6.4, color=C["ANNO"],
    )

    # Proved true markers (y = 0.62)
    ax1.scatter([2, 3], [0.62, 0.62], s=44, color=C["PROVED"], edgecolor=C["TEXT"], linewidth=0.55, zorder=3)

    # Two-channel pair marker (y = 1.45)
    ax1.scatter([10], [1.45], s=52, marker="D", color=C["PRIOR"], edgecolor=C["TEXT"], linewidth=0.55, zorder=4)
    ax1.text(10.65, 1.45, "d = 10 pair\n(OpenAI 2026; exact here)", va="center", ha="left", fontsize=6.5, color=C["TEXT"])

    # Prior single-channel squares (y = 2.28)
    prior_dims = [m["prior_openai_square_dim"], m["prior_pullagurla_square_dim"]]
    ax1.plot(prior_dims, [2.28, 2.28], color=C["PRIOR"], linewidth=0.95, alpha=0.75, zorder=2)
    ax1.scatter([prior_dims[0]], [2.28], s=48, marker="s", color=C["PRIOR"], edgecolor=C["TEXT"], linewidth=0.55, zorder=4)
    ax1.scatter([prior_dims[1]], [2.28], s=48, marker="s", facecolor=C["PAPER"], edgecolor=C["PRIOR"], linewidth=1.25, zorder=4)
    ax1.text(prior_dims[0], 2.52, f"{prior_dims[0]}\n(OpenAI)", ha="center", va="bottom", fontsize=6.5, color=C["PRIOR"])
    ax1.text(prior_dims[1], 2.52, f"{prior_dims[1]}*\n(Pullagurla)", ha="center", va="bottom", fontsize=6.5, color=C["PRIOR"])

    # New unconditional single-channel TP squares (y = 3.05)
    new_dims = [10, 11, 12, 13]
    ax1.plot([10, 14], [3.05, 3.05], color=C["SQUARE"], linewidth=1.1, alpha=0.75, zorder=2)
    ax1.scatter([14], [3.05], s=42, marker="o", color=C["PRIOR"], edgecolor=C["TEXT"], linewidth=0.55, zorder=4)
    ax1.scatter(new_dims, [3.05] * 4, s=52, marker="o", color=C["SQUARE"], edgecolor=C["TEXT"], linewidth=0.55, zorder=5)
    # Stagger labels above and below the row so consecutive integers never touch
    for d_val in [10, 12, 14]:
        ax1.text(
            d_val, 3.27, str(d_val), ha="center", va="bottom", fontsize=6.7,
            color=C["SQUARE"] if d_val <= 13 else C["PRIOR"],
            fontweight="bold" if d_val == 10 else "normal",
        )
    for d_val in [11, 13]:
        ax1.text(d_val, 2.81, str(d_val), ha="center", va="top", fontsize=6.7, color=C["SQUARE"])

    ax1.set_yticks([0.62, 1.45, 2.28, 3.05])
    ax1.set_yticklabels(["Proved", "2-map pair", "Prior sq.", "This work"])
    ax1.set_xticks([2, 4, 6, 8, 10, 12, 14, 16, 18, 21])
    ax1.set_xlim(0.62, 22.6)
    ax1.set_ylim(0.0, 3.85)
    ax1.set_xlabel(r"Local dimension $d$")
    fs.panel_letter(ax1, "a", x=-0.16, y=1.03)

    # Panel b: Exact witness separation floor(log2(Q/P)) vs 220-bit threshold
    labels = ["d=10\nsq.", "d=11\nsq.", "d=12\nsq.", "d=13\nsq.", "d=14\nsq.", "d=10\npair"]
    ratios = [
        sq["10"]["ratio_floor_bits"],
        sq["11"]["ratio_floor_bits"],
        sq["12"]["ratio_floor_bits"],
        sq["13"]["ratio_floor_bits"],
        s14["ratio_floor_bits"],
        p10["ratio_floor_bits"],
    ]
    margins = [
        sq["10"]["margin_bits"],
        sq["11"]["margin_bits"],
        sq["12"]["margin_bits"],
        sq["13"]["margin_bits"],
        s14["margin_bits"],
        p10["margin_bits"],
    ]
    colors = [C["SQUARE"], C["SQUARE"], C["SQUARE"], C["SQUARE"], C["PRIOR"], C["PRIOR"]]
    x_pos = np.arange(len(labels))
    bar_right = 5.44

    ax2.fill_between([-0.55, bar_right], 160, w_exp, color=C["OPEN"], alpha=0.30, zorder=0)
    ax2.plot([-0.55, bar_right], [w_exp, w_exp], color=C["THRESH"], linewidth=1.45, linestyle="-", zorder=4)

    bars = ax2.bar(x_pos, ratios, width=0.58, color=colors, edgecolor=C["TEXT"], linewidth=0.55, zorder=3)
    for rect, r_val, m_val in zip(bars, ratios, margins):
        cx = rect.get_x() + rect.get_width() / 2.0
        ax2.text(
            cx, r_val + 4.0, f"{r_val}\n(+{m_val})",
            ha="center", va="bottom", fontsize=6.5, color=C["TEXT"],
        )

    # Direct annotation cleanly past the bar span and threshold rule
    ax2.text(
        bar_right + 0.12, w_exp, f"{w_exp}-bit\nlimit",
        ha="left", va="center", fontsize=6.8, color=C["TEXT"], fontweight="bold",
    )

    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(labels, fontsize=7.3)
    ax2.set_xlim(-0.55, 6.65)
    ax2.spines["bottom"].set_bounds(-0.55, bar_right)
    ax2.set_ylim(160, 344)
    ax2.set_ylabel(r"Ratio floor $\lfloor \log_2(Q / P) \rfloor$ (bits)")
    fs.panel_letter(ax2, "b", x=-0.18, y=1.03)

    handles = [
        mpatches.Patch(facecolor=C["SQUARE"], edgecolor=C["TEXT"], linewidth=0.5, label="New TP square (d = 10 to 13)"),
        mpatches.Patch(
            facecolor=C["PRIOR"], edgecolor=C["TEXT"], linewidth=0.5,
            label=f"Prior / auxiliary (d = 14, {prior_dims[1]}*, {prior_dims[0]}; d = 10 pair)",
        ),
        mpatches.Patch(facecolor=C["PROVED"], edgecolor=C["TEXT"], linewidth=0.5, label=r"Proved $\mathrm{PPT}^2$ (d = 2, 3)"),
        plt.Line2D([0], [0], color=C["THRESH"], linewidth=1.45, label=f"d = 10 floor (a) / {w_exp}-bit limit (b)"),
    ]
    fig.legend(
        handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.00), ncol=2,
        columnspacing=1.5, handlelength=1.2, handletextpad=0.45,
    )

    fs.save_fig(fig, "fig1_dimension_ladder")
    print("plot_dimension_ladder.py: saved figures/fig1_dimension_ladder.{pdf,png}", flush=True)


if __name__ == "__main__":
    main()
