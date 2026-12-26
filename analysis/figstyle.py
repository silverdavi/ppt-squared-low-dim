"""Shared figure style: warm archival palette, fonts, axis hygiene, and save_fig.

Every plot_*.py imports this module and takes all colours, fonts, and rcParams
from here. See figures/FIGURE_GUIDE.md.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.font_manager as fm  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIGDIR = ROOT / "figures"

# Semantic warm archival palette (colourblind-safe lightness separation, Delta-E >= 12)
C = {
    "SQUARE": "#B4502F",      # terracotta: new unconditional single-channel TP squares (d = 10..13)
    "PRIOR": "#4E7384",       # dusty blue: prior bounds and auxiliary certificates (d = 21, 16, 14; d = 10 pair)
    "PROVED": "#7A945C",      # sage moss: proved PPT^2 dimensions (d = 2, 3)
    "PROVED_INK": "#4E6338",  # deep moss ink: legible text over pale PROVED tint
    "THRESH": "#CBA13C",      # gold: complex block-positivity threshold (2^220) and middle-subspace fill
    "OPEN": "#D8CFC2",        # pale warm grey: open dimensions (d = 4..9) and neutral fills
    "DARK": "#3A1A12",        # dark umber: high-contrast markers and Schur pivot bars
    "MID": "#9B7E5C",         # muted ochre: secondary warm accent
    "TEXT": "#241E18",        # warm ink: axis labels, ticks, body annotations
    "ANNO": "#6B5E50",        # warm grey: secondary labels and reference lines
    "GRID": "#ECE4D8",        # faint background guides
    "PAPER": "#FFFFFF",       # pure white canvas
}

CONTRAST_SETS = {
    "fig1_ladder": ["PROVED", "OPEN", "PRIOR", "SQUARE", "THRESH"],
    "fig2_deform": ["SQUARE", "PRIOR", "THRESH", "DARK", "OPEN"],
}

FONT_SIZE = 8.5
SMALL = 7.5
PANEL_LETTER_SIZE = 11

_FONT_CANDIDATES = (
    "texgyreheros-regular.otf",
    "texgyreheros-bold.otf",
    "texgyreheros-italic.otf",
    "texgyreheros-bolditalic.otf",
)
_FALLBACK = ["Helvetica Neue", "TeX Gyre Heros", "Helvetica", "Arial", "DejaVu Sans"]


def _register_fonts() -> None:
    for name in _FONT_CANDIDATES:
        try:
            path = subprocess.run(["kpsewhich", name], capture_output=True, text=True, check=False).stdout.strip()
        except OSError:
            return
        if path:
            fm.fontManager.addfont(path)


def apply() -> None:
    _register_fonts()
    available = {font.name for font in fm.fontManager.ttflist}
    family = next((name for name in _FALLBACK if name in available), "DejaVu Sans")
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [family],
        "font.size": FONT_SIZE,
        "mathtext.fontset": "custom",
        "mathtext.rm": family,
        "mathtext.it": family + ":italic",
        "mathtext.bf": family + ":bold",
        "mathtext.bfit": family + ":italic:bold",
        "mathtext.sf": family,
        "mathtext.tt": family,
        "mathtext.cal": family,
        "mathtext.fallback": "stixsans",
        "axes.labelsize": FONT_SIZE,
        "axes.titlesize": FONT_SIZE,
        "axes.linewidth": 0.65,
        "axes.edgecolor": C["TEXT"],
        "axes.labelcolor": C["TEXT"],
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": False,
        "axes.facecolor": C["PAPER"],
        "figure.facecolor": C["PAPER"],
        "savefig.facecolor": C["PAPER"],
        "xtick.color": C["TEXT"],
        "ytick.color": C["TEXT"],
        "xtick.labelsize": SMALL,
        "ytick.labelsize": SMALL,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "xtick.major.width": 0.65,
        "ytick.major.width": 0.65,
        "xtick.major.size": 3.0,
        "ytick.major.size": 3.0,
        "text.color": C["TEXT"],
        "legend.frameon": False,
        "legend.fontsize": SMALL,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
    })


def panel_letter(ax, letter: str, x: float = -0.10, y: float = 1.04) -> None:
    ax.text(x, y, letter, transform=ax.transAxes, fontsize=PANEL_LETTER_SIZE, fontweight="bold",
            ha="left", va="bottom", color=C["TEXT"])


def save_fig(fig, stem: str) -> None:
    FIGDIR.mkdir(parents=True, exist_ok=True)
    metadata = {"Creator": None, "Producer": None, "CreationDate": None, "Author": None, "Title": None}
    fig.savefig(FIGDIR / f"{stem}.pdf", bbox_inches="tight", pad_inches=0.04, metadata=metadata)
    fig.savefig(FIGDIR / f"{stem}.png", dpi=300, bbox_inches="tight", pad_inches=0.04, metadata={"Software": None})
    plt.close(fig)


apply()
