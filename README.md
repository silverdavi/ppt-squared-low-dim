# Exact rational trace-preserving \(\mathrm{PPT}^2\) counterexamples in dimensions 10 through 13

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25665809.svg)](https://doi.org/10.5281/zenodo.25665809)

Self-contained integer certificates, pure-stdlib zero-float Python verifiers, a 14-vector end-to-end adversarial tamper suite, standalone Lean 4.36.0 proofs, and modular LaTeX manuscript source proving the existence of exact rational, strictly positive-definite, trace-preserving, non-unital single-channel \(\mathrm{PPT}^2\) counterexamples on \(M_d(\mathbb{C})\) for \(d \in \{10, 11, 12, 13\}\).

- GitHub repository: https://github.com/silverdavi/ppt-squared-low-dim
- Zenodo archive (concept DOI): https://doi.org/10.5281/zenodo.25665809

At \(d = 10\), a single squared trace-preserving \(\mathrm{PPT}\) channel matches the local dimension of the September 2026 two-channel pair and attains the geometric floor of the \(M_{10} \to M_6 \to M_{10}\) exterior-square architecture.
Self-contained integer certificates for the dimension 14 single-channel square and dimension 10 two-channel pair are included in `data/pair10_and_square14.json`.
Global minimality of \(d = 10\) is not claimed; dimensions \(4 \le d \le 9\) remain open.

## One-command reproduction

```bash
./run_all.sh
```

Running `./run_all.sh` from the repository root executes:

1. Pure-stdlib AST audit (`analysis/ast_audit.py --python`) confirming zero floating-point literals, zero complex constructors, zero true division (`/`), and zero third-party or `math` imports across all 5 exact verification scripts.
2. Exact zero-float verification of all four single-channel squares (`data/square10.json` through `data/square13.json`), including a non-symmetric, non-IPT, non-commuting \(d = 3\) Choi convention check, all 92,378 frame minors plus 201 Bareiss and 20 Cramer checks, exact IPT and trace preservation, dual strict positive-definiteness proofs (integer Cholesky-slack and conservative Schur elimination), 50 deterministic \(\mathbb{Z}[i]^d\) complex product checks, and explicit matrix trace \(\operatorname{Tr}(W_d K_d) < 0\).
3. Exact zero-float verification of `data/pair10_and_square14.json` (dimension 10 pair and dimension 14 square).
4. End-to-end adversarial tamper suite (`analysis/tamper_test.py`) testing 14 corruption vectors directly through `analysis/verify_square_exact.py`.
5. Standalone Lean 4.36.0 verification (`./formal/verify_formal.sh`, when `lean` is installed) compiling `PPT2SquareD10D11D12.lean`, `PPT2LowDimCounterexample.lean`, and `CheckAxioms.lean` (`lean -j 1 -M 4096`), checking all 20 `#eval` outputs equal `true`, auditing all 47 theorems for standard axioms only, and confirming exact bit-for-bit Lean-vs-JSON synchronization.
6. SHA-256 integrity check against `SHA256SUMS`.
7. Metrics aggregation (`analysis/metrics.json`), LaTeX macro and table export (`paper_source/numbers.tex`, `paper_source/tables/*.tex`), vector figure rendering (`figures/*.pdf`, `*.png`, when `matplotlib` is installed), and manuscript plus cover letter compilation and build audits (`paper_source/main.pdf`, `paper_source/main_anon.pdf`, `cover_letter.pdf`, when `latexmk` is installed).

Pass `SKIP_VERIFY=1 ./run_all.sh` to rebuild only the manuscript, tables, and figures from the committed `data/verified_metrics_snapshot.json` without replaying the ~2-minute exact verification and Lean stages.

## Summary of exact certificates

| Certificate | Order \(d^2\) | Normalizer \(N\) (bits) | Cholesky shift / slack (bits) | Min Schur pivot (bits) | Frame min \(|\det|\) (bits) / \(s_{\det}\) | \(P\) (bits) | \(Q\) (bits) | \(\lfloor Q/P \rfloor\) (bits) | Margin above \(2^{220}\) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `data/square10.json` (\(d=10\) sq.) | 100 | 1,601 | 2,400 / 2,400 | 309 | 1,571 / 30 | 5,436 | 5,709 | 273 | +53 bits |
| `data/square11.json` (\(d=11\) sq.) | 121 | 2,301 | 3,100 / 3,100 | 305 | 1,571 / 30 | 6,332 | 6,608 | 277 | +57 bits |
| `data/square12.json` (\(d=12\) sq.) | 144 | 2,301 | 3,100 / 3,100 | 331 | 1,569 / 32 | 6,333 | 6,612 | 279 | +59 bits |
| `data/square13.json` (\(d=13\) sq.) | 169 | 1,421 | 2,220 / 2,220 | 366 | 1,570 / 32 | 5,672 | 5,981 | 309 | +89 bits |
| `data/pair10_and_square14.json` (\(d=14\) sq.) | 196 | 6,401 | Kraus Gram | PSD exact | 1,570 / 32 | 19,586 | 19,832 | 246 | +26 bits |
| `data/pair10_and_square14.json` (\(d=10\) pair) | 100 | 1,681 | Kraus Gram | PSD exact | 1,570 / 32 | 5,395 | 5,704 | 309 | +89 bits |

## Verification and trust boundary

| Layer | Exact scope |
|---|---|
| **Zero-float pure-stdlib Python** | Checks all \(d^4\) IPT equalities, exact TP, dual strict positive-definiteness proofs (integer Cholesky-slack and conservative Schur elimination), all 92,378 frame minors + 201 Bareiss + 20 Cramer solves, explicit \(\operatorname{Tr}(W_d K_d) < 0\), 50 \(\mathbb{Z}[i]^d\) complex product checks, and 14/14 fail-closed tamper rejections. |
| **Lean 4.36.0 kernel proofs** | Proves `coefficient_check`, ordered-field complex witness block-positivity and 19-point pigeonhole exclusion (`block_positive`, `separates`, `exclude`), concrete sign inequalities (`signed10` through `signed14`), and concrete `ProductCone` exclusions across 47 audited theorems using only standard axioms (`propext`, `Classical.choice`, `Quot.sound`), with zero external imports (`Mathlib` unused) and 7 zero-axiom theorems. |
| **Lean 4.36.0 `#eval` checks (outside kernel)** | Replays 20 finite evaluator checks (`frameCheck`, `checkD`, `elimD`, `conD` for \(d=10,11,12\); `iptOK`, `channelOK`, `frameOK`, `check13`, `elim`, `agrees10`, `agrees13`, `agrees14`), all returning `true` and synchronized bit-for-bit with `data/*.json`. |
| **Classical mathematical bridges (outside Lean)** | Adjugate/Cramer reconstruction linking minor bounds to `Fits`, Schur/Gershgorin theorems linking integer elimination to \(D_d \succ 0\) over \(\mathbb{C}^{d^2}\), Choi composition identity, and Horodecki-Shor-Ruskai equivalence linking separability to `ProductCone`. All numeric steps are audited in zero-float Python. |

## Repository layout

- `data/`: Self-contained integer certificates (`square10.json` through `square13.json`, `pair10_and_square14.json`), supplementary summaries (`deformation_summary.json`, `small_bounds.json`, `verified_metrics_snapshot.json`), and `DATA_SOURCES_AND_METHODOLOGY.md`.
- `analysis/`: Five AST-audited pure-stdlib exact verifiers (`verify_square_exact.py`, `verify_pair10_square14_exact.py`, `tamper_test.py`, `ast_audit.py`, `verify_lean_sync.py`), metrics/export pipeline (`process_metrics.py`, `export_numbers.py`, `export_tables.py`, `metrics.json`), figure scripts (`figstyle.py`, `plot_dimension_ladder.py`, `plot_pencil_deformation.py`), and source/reference/figure/build audits (`audit_sources.py`, `audit_references.py`, `audit_figures.py`, `audit_build.py`).
- `formal/`: Standalone Lean 4.36.0 files (`PPT2SquareD10D11D12.lean`, `PPT2LowDimCounterexample.lean`, `CheckAxioms.lean`, `lean-toolchain`, `verify_formal.sh`).
- `figures/`: Vector `.pdf` and 300-dpi `.png` figures plus `FIGURE_GUIDE.md`.
- `paper_source/`: Modular LaTeX source (`main.tex`, `main_anon.tex`, `macros.tex`, `numbers.tex`, `references.bib`, `sections/`, `tables/`) and compiled `main.pdf` and `main_anon.pdf`.
- `cover_letter.tex`, `cover_letter.pdf`: One-page cover letter embedding Figure 1.
- `CLAIM.md`, `CITATION.cff`, `.zenodo.json`, `LICENSE`, `SHA256SUMS`, `requirements.txt`, `run_all.sh`.

## AI assistance disclosure

Automated AI coding and mathematical search assistants were used during numerical exploration of the symmetric-block pencil deformation, script scaffolding, and drafting of the verification and Lean 4.36.0 files.
No mathematical claim depends on any unverified AI output.
Every certificate is independently checked by AST-audited pure-stdlib zero-float big-integer arithmetic and standalone Lean 4.36.0 kernel proofs.

## Author and license

David H. Silver, Remiza, Poughkeepsie, NY, USA (`david@remiza.ai`, ORCID `0000-0002-3071-304X`).
The author received no funding for this work.
The author declares no competing interests.
Released under the MIT License (`LICENSE`).
