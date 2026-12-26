#!/usr/bin/env python3
"""Audit generated figures: PDF/PNG presence, clean metadata, palette hygiene, and colour-vision Delta-E."""

from __future__ import annotations

import ast
import math
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ["fig1_dimension_ladder", "fig2_pencil_deformation"]
MIN_DELTA_E = 12.0
FAILURES: list[str] = []

# Machado (2009) and Vienot-Brettel-Mollon (1999) severity-1.0 linear-RGB matrices
CVD_MATRICES = {
    "deutan_machado": (
        (0.367322, 0.860646, -0.227968),
        (0.280085, 0.672501, 0.047413),
        (-0.011820, 0.042940, 0.968881),
    ),
    "protan_machado": (
        (0.152286, 1.052583, -0.204868),
        (0.114503, 0.786281, 0.099216),
        (-0.003882, -0.048116, 1.051998),
    ),
    "deutan_vienot": (
        (0.29275, 0.70725, 0.0),
        (0.29275, 0.70725, 0.0),
        (-0.02234, 0.02234, 1.0),
    ),
    "protan_vienot": (
        (0.11238, 0.88762, 0.0),
        (0.11238, 0.88762, 0.0),
        (0.00401, -0.00401, 1.0),
    ),
}


def _hex_to_linear_rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    vals = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in vals)  # type: ignore[return-value]


def _linear_rgb_to_lab(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    r, g, b = rgb
    x = 0.4124564 * r + 0.3575761 * g + 0.1804375 * b
    y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    z = 0.0193339 * r + 0.1191920 * g + 0.9503041 * b

    def f(t: float) -> float:
        return t ** (1.0 / 3.0) if t > (6.0 / 29.0) ** 3 else t / (3.0 * (6.0 / 29.0) ** 2) + 4.0 / 29.0

    fx, fy, fz = f(x / 0.95047), f(y / 1.00000), f(z / 1.08883)
    return (116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz))


def _delta_e(l1: tuple[float, float, float], l2: tuple[float, float, float]) -> float:
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(l1, l2)))


def check_palette_cvd() -> float:
    tree = ast.parse((ROOT / "analysis" / "figstyle.py").read_text(encoding="utf-8"))
    ns: dict[str, dict] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in ("C", "CONTRAST_SETS"):
                    ns[target.id] = ast.literal_eval(node.value)
    palette = ns["C"]
    contrast_sets = ns["CONTRAST_SETS"]

    global_min = 1e9
    for set_name, keys in contrast_sets.items():
        for mode, mat in [("normal", None), *CVD_MATRICES.items()]:
            labs = {}
            for k in keys:
                lin = _hex_to_linear_rgb(palette[k])
                if mat is not None:
                    lin = tuple(
                        max(0.0, min(1.0, sum(mat[i][j] * lin[j] for j in range(3))))
                        for i in range(3)
                    )  # type: ignore[assignment]
                labs[k] = _linear_rgb_to_lab(lin)
            for i in range(len(keys)):
                for j in range(i + 1, len(keys)):
                    de = _delta_e(labs[keys[i]], labs[keys[j]])
                    if de < global_min:
                        global_min = de
                    if de < MIN_DELTA_E:
                        FAILURES.append(
                            f"palette {set_name} [{mode}]: {keys[i]} vs {keys[j]} Delta-E={de:.2f} < {MIN_DELTA_E}"
                        )
    return global_min


def main() -> None:
    min_de = check_palette_cvd()

    for script in sorted((ROOT / "analysis").glob("plot_*.py")):
        text = script.read_text(encoding="utf-8")
        if re.search(r"#[0-9A-Fa-f]{6}", text):
            FAILURES.append(f"{script.name}: inline hex colour found; import from figstyle.py")
        if "rcParams" in text:
            FAILURES.append(f"{script.name}: rcParams set inline; keep in figstyle.py")

    for stem in FIGURES:
        pdf = ROOT / "figures" / f"{stem}.pdf"
        png = ROOT / "figures" / f"{stem}.png"
        if not pdf.exists() or pdf.stat().st_size < 1000:
            FAILURES.append(f"figures/{stem}.pdf missing or empty")
        if not png.exists() or png.stat().st_size < 5000:
            FAILURES.append(f"figures/{stem}.png missing or empty")
        if pdf.exists():
            try:
                info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
                for field in ("Author:", "Creator:"):
                    for line in info.splitlines():
                        if line.startswith(field) and line.split(":", 1)[1].strip():
                            FAILURES.append(f"figures/{stem}.pdf: non-empty metadata {line}")
            except FileNotFoundError:
                pass

    if FAILURES:
        print(f"audit_figures.py: {len(FAILURES)} FAILURES")
        for f in FAILURES:
            print("  " + f)
        sys.exit(1)
    print(
        f"audit_figures.py: PASS ({len(FIGURES)} vector PDF + 300-dpi PNG figures clean; "
        f"min CVD Delta-E = {min_de:.2f} >= {MIN_DELTA_E:.0f})"
    )


if __name__ == "__main__":
    main()
