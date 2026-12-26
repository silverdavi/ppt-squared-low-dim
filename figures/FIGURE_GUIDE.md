# Figure guide

All figures are generated from `analysis/metrics.json` by `analysis/plot_*.py` using the shared module `analysis/figstyle.py`. No figure script sets an inline hex colour or rcParam. Each figure exports vector `.pdf` and 300-dpi `.png` into `figures/`.

## Semantic palette (warm archival)

| Token | Hex | Meaning |
|---|---|---|
| `SQUARE` | `#B4502F` | New unconditional single-channel TP squares (\(d = 10, 11, 12, 13\)), terracotta |
| `PRIOR` | `#4E7384` | Prior counterexamples and auxiliary certificates (\(d = 21, 16, 14\) squares; \(d = 10\) pair), dusty blue |
| `PROVED` | `#7A945C` | Proved \(\mathrm{PPT}^2\) dimensions (\(d = 2, 3\)), sage moss |
| `PROVED_INK` | `#4E6338` | High-contrast moss text over pale `PROVED` band |
| `THRESH` | `#CBA13C` | Complex block-positivity threshold (\(2^{220}\)) and middle-subspace fill, gold |
| `OPEN` | `#D8CFC2` | Open dimensions (\(d = 4\) to \(9\)) and neutral background fills, pale warm grey |
| `DARK` | `#3A1A12` | High-contrast markers and Schur pivot bars, dark umber |
| `TEXT` | `#241E18` | Axis labels, ticks, and body annotations, warm ink |
| `ANNO` | `#6B5E50` | Secondary labels and reference rules, warm grey |
| `GRID` | `#ECE4D8` | Faint background guides when needed |
| `PAPER` | `#FFFFFF` | Pure white canvas |

## Colour-vision check

Adjacent contrast sets (`SQUARE` terracotta, `PRIOR` dusty blue, `PROVED` sage moss, `THRESH` gold, `OPEN` pale warm grey, `DARK` dark umber) are verified by `analysis/audit_figures.py` to maintain CIELAB \(\Delta E \ge 12\) across Machado 2009 and Vienot 1999 deuteranopia and protanopia simulations as well as normal vision.

## Typography and layout

- Sans-serif body font (`Helvetica Neue` or `TeX Gyre Heros`), 8.5 pt labels and 7.5 pt tick labels.
- Top and right spines removed; ticks point outward; legends sit below the figure.
- Canvas contains data, thresholds, and direct numeric labels only; interpretation lives in the LaTeX caption.
- Panel letters **a**, **b** appear in bold lower case at top left.
