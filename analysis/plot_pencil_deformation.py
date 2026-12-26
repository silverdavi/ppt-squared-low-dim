#!/usr/bin/env python3
"""Figure 2: Symmetric-block pencil deformation geometry and exact certificate profiles.

Reads all values from analysis/metrics.json. Outputs figures/fig2_pencil_deformation.{pdf,png}.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figstyle as fs  # noqa: E402

C = fs.C


def main() -> None:
    m = json.loads((fs.ROOT / "analysis" / "metrics.json").read_text(encoding="utf-8"))
    sq = m["squares"]
    defm = {r["dimension"]: r for r in m["deformation"]["deformed_solutions"]}
    ref13 = m["deformation"]["d13_reference"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.8, 3.85), gridspec_kw={"width_ratios": [1.05, 1.15]})
    fig.subplots_adjust(wspace=0.38, bottom=0.29, top=0.90)

    # Panel a: Coordinate decomposition O + S + M_mid across d = 13, 12, 11, 10
    dims = [13, 12, 11, 10]
    y_pos = np.arange(len(dims))
    outer = [ref13["outer_O"], defm[12]["outer_O"], defm[11]["outer_O"], defm[10]["outer_O"]]
    shared = [ref13["shared_s"], defm[12]["shared_s"], defm[11]["shared_s"], defm[10]["shared_s"]]
    middle = [ref13["middle_M"], defm[12]["middle_M"], defm[11]["middle_M"], defm[10]["middle_M"]]

    bar_h = 0.54
    ax1.barh(y_pos, outer, height=bar_h, color=C["PRIOR"], edgecolor=C["TEXT"], linewidth=0.55)
    ax1.barh(y_pos, shared, left=outer, height=bar_h, color=C["SQUARE"], edgecolor=C["TEXT"], linewidth=0.55)
    ax1.barh(
        y_pos, middle, left=np.array(outer) + np.array(shared), height=bar_h,
        color=C["THRESH"], edgecolor=C["TEXT"], linewidth=0.55,
    )

    for idx, (d_val, o_v, s_v, m_v) in enumerate(zip(dims, outer, shared, middle)):
        ax1.text(o_v / 2.0, idx, f"{o_v}", ha="center", va="center", fontsize=7.1, color=C["PAPER"], fontweight="bold")
        ax1.text(o_v + s_v / 2.0, idx, f"{s_v}", ha="center", va="center", fontsize=7.1, color=C["PAPER"], fontweight="bold")
        if m_v > 0:
            ax1.text(
                o_v + s_v + m_v / 2.0, idx, f"{m_v}",
                ha="center", va="center", fontsize=6.9, color=C["TEXT"], fontweight="bold",
            )
        if d_val == 13:
            tag = r"fixed $M_0$"
        else:
            r = defm[d_val]
            tag = f"rank {r['jacobian_rank']}/{r['variables_MUA']} ({r['manifold_dim']} dof)"
            if d_val == 10:
                tag = (
                    f"rank {r['jacobian_rank']}/{r['variables_MUA']} ({r['manifold_dim']} dof)\n"
                    + r"$M_{\mathrm{mid}} = \emptyset$"
                )
        ax1.text(d_val + 0.42, idx, tag, ha="left", va="center", fontsize=6.5, color=C["TEXT"])

    ax1.set_yticks(y_pos)
    ax1.set_yticklabels([f"d = {d}" for d in dims])
    ax1.invert_yaxis()
    ax1.set_xlim(0, 24.5)
    ax1.set_xticks([0, 4, 8, 10, 13])
    ax1.spines["bottom"].set_bounds(0, 13)
    ax1.set_xlabel(r"Coordinate count ($d = |O| + s + |M_{\mathrm{mid}}|$)")
    ax1.xaxis.set_label_coords(0.36, -0.14)
    fs.panel_letter(ax1, "a", x=-0.16, y=1.03)

    handles_a = [
        mpatches.Patch(facecolor=C["PRIOR"], edgecolor=C["TEXT"], linewidth=0.5, label="Outer O"),
        mpatches.Patch(facecolor=C["SQUARE"], edgecolor=C["TEXT"], linewidth=0.5, label="Shared S"),
        mpatches.Patch(facecolor=C["THRESH"], edgecolor=C["TEXT"], linewidth=0.5, label=r"Middle $M_{\mathrm{mid}}$"),
    ]
    ax1.legend(
        handles=handles_a, loc="upper center", bbox_to_anchor=(0.42, -0.25), ncol=3,
        frameon=False, columnspacing=0.95, handlelength=1.1, handletextpad=0.38, fontsize=7.2,
    )

    # Panel b: Exact certificate bit-length profile across d = 10, 11, 12, 13
    dims_b = ["10", "11", "12", "13"]
    x = np.arange(len(dims_b))
    w = 0.22
    gap = 0.285
    chol_bits = [sq[d]["cholesky_shift_bits"] for d in dims_b]
    n_bits = [sq[d]["N_bits"] for d in dims_b]
    schur_bits = [sq[d]["schur_D_min_pivot_bits"] for d in dims_b]
    sizes_mb = [sq[d]["file_mb"] for d in dims_b]

    b1 = ax2.bar(x - gap, chol_bits, width=w, color=C["PRIOR"], edgecolor=C["TEXT"], linewidth=0.5)
    b2 = ax2.bar(x, n_bits, width=w, color=C["SQUARE"], edgecolor=C["TEXT"], linewidth=0.5)
    b3 = ax2.bar(x + gap, schur_bits, width=w, color=C["DARK"], edgecolor=C["TEXT"], linewidth=0.5)

    for rect, val in zip(b1, chol_bits):
        ax2.text(
            rect.get_x() + rect.get_width() / 2.0, val + 55, f"{val:,}",
            ha="center", va="bottom", fontsize=5.75, color=C["PRIOR"],
        )
    for rect, val in zip(b2, n_bits):
        ax2.text(
            rect.get_x() + rect.get_width() / 2.0, val + 55, f"{val:,}",
            ha="center", va="bottom", fontsize=5.75, color=C["SQUARE"],
        )
    for rect, val in zip(b3, schur_bits):
        ax2.text(
            rect.get_x() + rect.get_width() / 2.0, val + 55, f"{val:,}",
            ha="center", va="bottom", fontsize=5.75, color=C["DARK"],
        )

    ax2.set_xticks(x)
    ax2.set_xticklabels([f"d = {d}\n({mb:.1f} MB)" for d, mb in zip(dims_b, sizes_mb)])
    ax2.set_xlim(-0.58, 3.58)
    ax2.set_ylim(0, 3560)
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax2.set_ylabel("Exact integer bit length (bits)")
    fs.panel_letter(ax2, "b", x=-0.19, y=1.03)

    handles_b = [
        mpatches.Patch(facecolor=C["PRIOR"], edgecolor=C["TEXT"], linewidth=0.5, label="Cholesky shift"),
        mpatches.Patch(facecolor=C["SQUARE"], edgecolor=C["TEXT"], linewidth=0.5, label="Normalizer N"),
        mpatches.Patch(facecolor=C["DARK"], edgecolor=C["TEXT"], linewidth=0.5, label="Min Schur pivot"),
    ]
    ax2.legend(
        handles=handles_b, loc="upper center", bbox_to_anchor=(0.48, -0.25), ncol=3,
        frameon=False, columnspacing=0.80, handlelength=1.05, handletextpad=0.35, fontsize=7.1,
    )

    fs.save_fig(fig, "fig2_pencil_deformation")
    print("plot_pencil_deformation.py: saved figures/fig2_pencil_deformation.{pdf,png}", flush=True)


if __name__ == "__main__":
    main()
