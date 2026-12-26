#!/usr/bin/env bash
# run_all.sh: end-to-end verification, formal Lean audit, SHA-256 check,
# figure rendering, and manuscript compilation from one command.
#
# Usage:
#   ./run_all.sh              # Full verification + Lean (if installed) + plots + LaTeX (if installed)
#   SKIP_VERIFY=1 ./run_all.sh  # Fast paper/figure rebuild from verified snapshot
set -euo pipefail
cd "$(dirname "$0")"

export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export NUMEXPR_NUM_THREADS=1 RAYON_NUM_THREADS=1 LEAN_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
export MPLCONFIGDIR="$PWD/build/mplconfig"

PYTHON="${PYTHON:-python3}"

mkdir -p build/verify build/formal build/paper build/paper_anon build/cover build/mplconfig
LOG=build/run_all.log
: > "$LOG"
stage() { printf '\n== %s ==\n' "$1" | tee -a "$LOG"; }

if [ "${SKIP_VERIFY:-0}" != "1" ]; then
  stage "1 AST audit (5 pure-stdlib zero-float scripts)"
  "$PYTHON" analysis/ast_audit.py --python 2>&1 | tee -a "$LOG"

  stage "2 Exact zero-float verification of single-channel TP squares (d = 10, 11, 12, 13)"
  "$PYTHON" analysis/verify_square_exact.py --check-conventions data/square10.json build/verify/verify_d10.json 2>&1 | tee -a "$LOG"
  "$PYTHON" analysis/verify_square_exact.py data/square11.json build/verify/verify_d11.json 2>&1 | tee -a "$LOG"
  "$PYTHON" analysis/verify_square_exact.py data/square12.json build/verify/verify_d12.json 2>&1 | tee -a "$LOG"
  "$PYTHON" analysis/verify_square_exact.py data/square13.json build/verify/verify_d13.json 2>&1 | tee -a "$LOG"

  stage "3 Exact zero-float verification of d = 10 pair and d = 14 square"
  "$PYTHON" analysis/verify_pair10_square14_exact.py data/pair10_and_square14.json build/verify/verify_pair10_sq14.json 2>&1 | tee -a "$LOG"

  stage "4 End-to-end 14-vector adversarial tamper suite"
  "$PYTHON" analysis/tamper_test.py data/square10.json build/verify/tamper_out.json 2>&1 | tee -a "$LOG"

  stage "5 Standalone Lean 4.36.0 formal verification and axiom audit"
  if command -v lean >/dev/null 2>&1; then
    ./formal/verify_formal.sh 2>&1 | tee -a "$LOG"
  else
    echo "lean not on PATH; running static Lean source and JSON sync checks only" | tee -a "$LOG"
    "$PYTHON" analysis/ast_audit.py --lean-source 2>&1 | tee -a "$LOG"
    "$PYTHON" analysis/verify_lean_sync.py build/formal/lean_sync_out.json 2>&1 | tee -a "$LOG"
  fi
fi

stage "6 SHA-256 manifest verification"
if [ -f SHA256SUMS ]; then
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum -c SHA256SUMS 2>&1 | tee -a "$LOG"
  else
    shasum -a 256 -c SHA256SUMS 2>&1 | tee -a "$LOG"
  fi
else
  echo "SHA256SUMS not yet generated; skipping" | tee -a "$LOG"
fi

stage "7 Metrics aggregation and LaTeX macro/table export"
"$PYTHON" analysis/process_metrics.py 2>&1 | tee -a "$LOG"
"$PYTHON" analysis/export_numbers.py 2>&1 | tee -a "$LOG"
"$PYTHON" analysis/export_tables.py 2>&1 | tee -a "$LOG"

stage "8 Vector figure generation"
if "$PYTHON" -c "import matplotlib, numpy" >/dev/null 2>&1; then
  "$PYTHON" analysis/plot_dimension_ladder.py 2>&1 | tee -a "$LOG"
  "$PYTHON" analysis/plot_pencil_deformation.py 2>&1 | tee -a "$LOG"
else
  echo "matplotlib/numpy not installed in $PYTHON; using committed figures/*.pdf" | tee -a "$LOG"
fi
"$PYTHON" analysis/audit_figures.py 2>&1 | tee -a "$LOG"

stage "9 Manuscript source and reference audit"
"$PYTHON" analysis/audit_sources.py 2>&1 | tee -a "$LOG"
"$PYTHON" analysis/audit_references.py 2>&1 | tee -a "$LOG"

stage "10 LaTeX compilation and build audit"
if command -v latexmk >/dev/null 2>&1; then
  LATEXMK="latexmk -pdf -interaction=nonstopmode -halt-on-error -silent"
  (cd paper_source && $LATEXMK -outdir=../build/paper main.tex) >> "$LOG" 2>&1
  (cd paper_source && $LATEXMK -outdir=../build/paper_anon main_anon.tex) >> "$LOG" 2>&1
  $LATEXMK -outdir=build/cover cover_letter.tex >> "$LOG" 2>&1
  cp build/paper/main.pdf paper_source/main.pdf
  cp build/paper_anon/main_anon.pdf paper_source/main_anon.pdf
  cp build/cover/cover_letter.pdf cover_letter.pdf
  "$PYTHON" analysis/audit_build.py 2>&1 | tee -a "$LOG"
else
  echo "latexmk not on PATH; skipping PDF build stage" | tee -a "$LOG"
fi

stage "done"
echo "run_all.sh: ALL STAGES PASSED" | tee -a "$LOG"
