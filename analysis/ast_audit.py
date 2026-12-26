#!/usr/bin/env python3
"""
Pure-stdlib zero-float AST, static Lean, and Lean log/axiom auditor.
Zero float literals, zero complex constructors, zero true division (/),
zero third-party or math-module imports.

Modes:
  --python                                 AST-audit all 5 exact Python scripts
  --lean-source                            Static token audit of formal/*.lean
  --lean-logs <log101112> <logLow> <logAx> Verify 0 warnings, all evals true,
                                           and standard axioms on all 47 theorems
"""

import ast
from hashlib import sha256
from pathlib import Path
import sys


EXACT_PY_FILES = [
    "verify_square_exact.py",
    "verify_pair10_square14_exact.py",
    "tamper_test.py",
    "ast_audit.py",
    "verify_lean_sync.py",
]

ALLOWED_IMPORTS = {
    "ast",
    "copy",
    "hashlib",
    "itertools",
    "json",
    "pathlib",
    "re",
    "sys",
    "time",
    "verify_square_exact",
}

FORBIDDEN_LEAN_TOKENS = [
    "sorry",
    "admit",
    "native_decide",
    "axiom ",
    "unsafe",
    "extern",
    "implemented_by",
    "partial ",
    "Mathlib",
    "#eval!",
    "opaque ",
    "constant ",
    "noncomputable",
    "macro ",
    "elab ",
]

ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def audit_python_ast(root: Path) -> None:
    analysis_dir = root.joinpath("analysis")
    for fname in EXACT_PY_FILES:
        p = analysis_dir.joinpath(fname)
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                raise AssertionError(f"{fname}:{node.lineno}: true division (/)")
            if isinstance(node, ast.Div):
                raise AssertionError(f"{fname}: true division operator")
            if isinstance(node, ast.Constant):
                if type(node.value).__name__ in ("float", "complex"):
                    raise AssertionError(f"{fname}:{node.lineno}: float/complex literal")
            if isinstance(node, (ast.Name, ast.Attribute)):
                label = node.id if isinstance(node, ast.Name) else node.attr
                if label in ("eval", "exec", "__import__", "float", "complex", "from_float", "fromhex"):
                    raise AssertionError(f"{fname}:{getattr(node, 'lineno', 0)}: forbidden {label}")
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name in ALLOWED_IMPORTS, f"{fname}: disallowed import {alias.name}"
            if isinstance(node, ast.ImportFrom):
                assert node.module in ALLOWED_IMPORTS, f"{fname}: disallowed import {node.module}"
    print(f"AST_AUDIT PASS ({len(EXACT_PY_FILES)} exact Python files, zero float/complex/true-div/math)", flush=True)


def audit_lean_sources(root: Path) -> None:
    formal_dir = root.joinpath("formal")
    for fname in ("PPT2SquareD10D11D12.lean", "PPT2LowDimCounterexample.lean", "CheckAxioms.lean"):
        p = formal_dir.joinpath(fname)
        txt = p.read_text(encoding="utf-8")
        for tok in FORBIDDEN_LEAN_TOKENS:
            assert tok not in txt, f"{fname}: forbidden Lean token {tok!r}"
        digest = sha256(p.read_bytes()).hexdigest()
        print(f"LEAN_STATIC_AUDIT PASS [{fname}] sha256={digest}", flush=True)


def audit_single_lean_log(log_path: Path, prefix: str, expected_trues: int, expected_terms: set, zero_axiom_terms: set) -> None:
    lines = [ln.strip() for ln in log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    trues = 0
    found_terms = set()
    for line in lines:
        if line == "true":
            trues += 1
            continue
        assert line.startswith(f"'{prefix}."), f"{log_path.name}: unexpected line: {line[:120]}"
        term = line.split("'")[1].split(".")[-1]
        found_terms.add(term)
        if line.endswith("does not depend on any axioms"):
            continue
        assert term not in zero_axiom_terms, f"{log_path.name}: {term} unexpectedly used axioms: {line}"
        assert "depends on axioms: [" in line and line.endswith("]"), f"{log_path.name}: bad axiom line: {line}"
        ax_list = line.split("[")[-1][:-1].split(", ")
        assert set(ax_list) <= ALLOWED_AXIOMS, f"{log_path.name}: disallowed axioms in {term}: {ax_list}"
    assert trues == expected_trues, f"{log_path.name}: expected {expected_trues} true outputs, got {trues}"
    assert found_terms == expected_terms, f"{log_path.name}: terms mismatch: {found_terms ^ expected_terms}"
    print(f"LEAN_LOG_AUDIT PASS [{log_path.name}]: {trues} evals true, {len(found_terms)} theorems audited, 0 warnings", flush=True)


def audit_all_axioms_log(log_path: Path) -> None:
    lines = [ln.strip() for ln in log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    expected_sq = {
        "coefficient_check", "partition", "nat_lt", "sum_le", "sum_const", "sum_add", "sum_mul",
        "square_sum", "pos_power", "pos_ref", "peak", "ten", "overlap", "item_le",
        "block_positive", "separates", "exclude",
        "signed10", "excluded10", "signed11", "excluded11", "signed12", "excluded12",
    }
    expected_ld = {
        "coefficient_check", "partition", "nat_lt", "sum_le", "sum_const", "sum_add", "sum_mul",
        "square_sum", "pos_power", "pos_ref", "peak", "ten", "overlap", "item_le",
        "block_positive", "separates", "exclude", "baseOK",
        "signed10", "excluded10", "signed13", "excluded13", "signed14", "excluded14",
    }
    expected_full = {f"PPT2SquareLowDim.{t}" for t in expected_sq} | {f"PPT2LowDim.{t}" for t in expected_ld}
    zero_ax_full = {
        "PPT2SquareLowDim.coefficient_check",
        "PPT2SquareLowDim.signed10",
        "PPT2SquareLowDim.signed11",
        "PPT2SquareLowDim.signed12",
        "PPT2LowDim.signed10",
        "PPT2LowDim.signed13",
        "PPT2LowDim.signed14",
    }
    found = set()
    for line in lines:
        assert line.startswith("'PPT2SquareLowDim.") or line.startswith("'PPT2LowDim."), (
            f"{log_path.name}: unexpected line: {line[:120]}"
        )
        full_name = line.split("'")[1]
        found.add(full_name)
        if line.endswith("does not depend on any axioms"):
            continue
        assert full_name not in zero_ax_full, f"{log_path.name}: {full_name} unexpectedly used axioms: {line}"
        assert "depends on axioms: [" in line and line.endswith("]"), f"{log_path.name}: bad axiom line: {line}"
        ax_list = line.split("[")[-1][:-1].split(", ")
        assert set(ax_list) <= ALLOWED_AXIOMS, f"{log_path.name}: disallowed axioms in {full_name}: {ax_list}"
    assert found == expected_full, f"{log_path.name}: theorem set mismatch: {found ^ expected_full}"
    print(f"LEAN_AXIOM_AUDIT PASS [{log_path.name}]: all {len(found)} theorems audited (standard axioms only, 0 warnings)", flush=True)


def main() -> None:
    assert __debug__, "Do not run with -O"
    root = Path(__file__).resolve().parents[1]
    mode = sys.argv[1] if len(sys.argv) > 1 else "--python"
    if mode == "--python":
        audit_python_ast(root)
    elif mode == "--lean-source":
        audit_lean_sources(root)
    elif mode == "--lean-logs":
        log_101112 = Path(sys.argv[2])
        log_lowdim = Path(sys.argv[3])
        log_axioms = Path(sys.argv[4])
        audit_single_lean_log(
            log_101112,
            "PPT2SquareLowDim",
            expected_trues=12,
            expected_terms={
                "signed10", "excluded10",
                "signed11", "excluded11",
                "signed12", "excluded12",
                "coefficient_check", "block_positive", "ten", "overlap", "separates", "exclude",
            },
            zero_axiom_terms={"signed10", "signed11", "signed12", "coefficient_check"},
        )
        audit_single_lean_log(
            log_lowdim,
            "PPT2LowDim",
            expected_trues=8,
            expected_terms={
                "excluded10", "excluded13", "excluded14",
                "signed10", "signed13", "signed14",
                "baseOK", "block_positive", "ten", "overlap", "separates", "exclude",
            },
            zero_axiom_terms={"signed10", "signed13", "signed14"},
        )
        audit_all_axioms_log(log_axioms)
    else:
        raise SystemExit(f"Unknown mode: {mode}")


if __name__ == "__main__":
    main()
