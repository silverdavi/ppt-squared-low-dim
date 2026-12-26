#!/usr/bin/env bash
# Verify all standalone Lean 4.36.0 certificates and audit every declared theorem's axioms.
# Run from the repository root: ./formal/verify_formal.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

export LEAN_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
PYTHON="${PYTHON:-python3}"

mkdir -p build/formal

echo "=== Lean version ==="
lean --version | tee build/formal/lean_version.log

echo "=== Static Lean source audit ==="
"$PYTHON" analysis/ast_audit.py --lean-source

echo "=== Compiling PPT2SquareD10D11D12.lean (d = 10, 11, 12) ==="
lean -j 1 -M 4096 -o build/formal/PPT2SquareD10D11D12.olean formal/PPT2SquareD10D11D12.lean \
  > build/formal/lean_d10_d11_d12.log 2>&1

echo "=== Compiling PPT2LowDimCounterexample.lean (d = 10 pair, d = 13, 14 squares) ==="
lean -j 1 -M 4096 -o build/formal/PPT2LowDimCounterexample.olean formal/PPT2LowDimCounterexample.lean \
  > build/formal/lean_lowdim.log 2>&1

echo "=== Running exhaustive axiom audit (CheckAxioms.lean, all 47 theorems) ==="
LEAN_PATH="$ROOT/build/formal" lean -j 1 -M 4096 formal/CheckAxioms.lean \
  > build/formal/lean_axioms.log 2>&1

echo "=== Auditing Lean logs and axioms ==="
"$PYTHON" analysis/ast_audit.py --lean-logs \
  build/formal/lean_d10_d11_d12.log \
  build/formal/lean_lowdim.log \
  build/formal/lean_axioms.log

echo "=== Checking exact bit-for-bit Lean-vs-JSON synchronization ==="
"$PYTHON" analysis/verify_lean_sync.py build/formal/lean_sync_out.json

echo "PASS formal/verify_formal.sh (0 errors, 0 warnings, 20 evals true, 47 theorems audited)"
