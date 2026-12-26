#!/usr/bin/env python3
"""Aggregate exact verification outputs and data summaries into analysis/metrics.json.

Single source of truth for paper_source/numbers.tex, paper_source/tables/*.tex,
and figures/*.pdf. Reads build/verify/*.json when present; otherwise falls back
to data/verified_metrics_snapshot.json so manuscript-only rebuilds stay reproducible.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def mb_one_decimal(byte_count: int) -> float:
    return round(byte_count / (1024 * 1024), 1)


def build_metrics_from_verify_dir() -> dict:
    vdir = ROOT / "build" / "verify"
    deform = json.loads((ROOT / "data" / "deformation_summary.json").read_text(encoding="utf-8"))
    small = json.loads((ROOT / "data" / "small_bounds.json").read_text(encoding="utf-8"))

    squares = {}
    for d in (10, 11, 12, 13):
        raw = json.loads((vdir / f"verify_d{d}.json").read_text(encoding="utf-8"))
        squares[str(d)] = {
            "dimension": d,
            "file": raw["file"],
            "sha256": raw["sha256"],
            "file_bytes": raw["file_bytes"],
            "file_mb": mb_one_decimal(raw["file_bytes"]),
            "matrix_order": raw["matrix_order"],
            "packed_order": raw["packed_order"],
            "entries_checked": raw["choi_D"]["entries_checked"],
            "N_bits": raw["N_bits"],
            "min_H_margin": raw["min_H_margin"],
            "B_symmetric": raw["B_symmetric"],
            "unital_Tr1": raw["choi_D"]["unital_Tr1"],
            "cholesky_shift_bits": raw["spd_D_cholesky_slack"]["shift_bits"],
            "cholesky_min_diag_L_bits": raw["spd_D_cholesky_slack"]["min_diag_L_bits"],
            "cholesky_min_slack_bits": raw["spd_D_cholesky_slack"]["min_row_slack_bits"],
            "cholesky_max_offdiag_bits": raw["spd_D_cholesky_slack"]["max_offdiag_row_sum_bits"],
            "schur_D_min_pivot_bits": raw["spd_D_schur_lower_bound"]["min_pivot_bits"],
            "schur_D_min_pivot_index": raw["spd_D_schur_lower_bound"]["min_pivot_index"],
            "schur_A_min_pivot_bits": raw["spd_A_schur_lower_bound"]["min_pivot_bits"],
            "frame_minors": raw["frame"]["num_minors"],
            "frame_bareiss_checks": raw["frame"]["bareiss_crosschecks"],
            "frame_cramer_checks": raw["frame"]["cramer_exact_checks"],
            "frame_cramer_max_w_ceil": raw["frame"]["cramer_max_observed_weight_ceil"],
            "frame_min_det_bits": raw["frame"]["min_abs_det_bits"],
            "det_shift_exp": raw["frame"]["det_shift_exp"],
            "two_side_weight_tight_bits": raw["frame"]["two_side_weight_tight_bits"],
            "lean_weight_bound_bits": raw["frame"]["lean_weight_bound_bits"],
            "weight_exp": raw["weight_exp"],
            "P_bits": raw["P_bits"],
            "Q_bits": raw["Q_bits"],
            "ratio_floor_bits": raw["ratio_Q_over_P_floor_bits"],
            "margin_bits": raw["margin_above_weight_bits"],
            "tr_WK_abs_bits": raw["tr_WK_abs_bits"],
            "complex_Zi_checks": raw["complex_Zi_W_stress_checks"],
            "elapsed_ms": raw["total_elapsed_ms"],
        }

    p14 = json.loads((vdir / "verify_pair10_sq14.json").read_text(encoding="utf-8"))
    tamper = json.loads((vdir / "tamper_out.json").read_text(encoding="utf-8"))

    small_summary = {
        "dimensions": [row["d"] for row in small],
        "total_ordered_pairs": sum(row["ordered"] for row in small),
        "rows": [
            {"d": row["d"], "maps": row["maps"], "ordered": row["ordered"], "bh_min": row["BH"][0]}
            for row in small
        ],
    }

    return {
        "schema_version": "1.0.0",
        "lean_version": "4.36.0",
        "frame_rows": 19,
        "frame_cols": 10,
        "frame_entry_exp": 160,
        "frame_minors": 92378,
        "weight_exp": 220,
        "lean_budget_exp": 102,
        "lean_bound_bits": 218,
        "lean_sq_theorems_total": 23,
        "lean_sq_zero_axiom_theorems": 4,
        "lean_sq_eval_checks": 12,
        "lean_lowdim_theorems_total": 24,
        "lean_lowdim_zero_axiom_theorems": 3,
        "lean_lowdim_eval_checks": 8,
        "lean_total_theorems_audited": 47,
        "lean_total_eval_checks": 20,
        "exact_python_files_audited": 5,
        "prior_openai_square_dim": 21,
        "prior_pullagurla_square_dim": 16,
        "prior_openai_pair_dim": 10,
        "proved_max_dim": 3,
        "open_min_dim": 4,
        "open_max_dim": 9,
        "squares": squares,
        "pair10": {
            "dimension": 10,
            "file": p14["file"],
            "sha256": p14["sha256"],
            "N1_bits": p14["d10_pair"]["N1_bits"],
            "N2_bits": p14["d10_pair"]["N2_bits"],
            "min_H1_margin": p14["d10_pair"]["min_H1_margin"],
            "min_H2_margin": p14["d10_pair"]["min_H2_margin"],
            "P_bits": p14["d10_pair"]["P_bits"],
            "Q_bits": p14["d10_pair"]["Q_bits"],
            "ratio_floor_bits": p14["d10_pair"]["ratio_Q_over_P_floor_bits"],
            "margin_bits": p14["d10_pair"]["margin_above_weight_bits"],
        },
        "square14": {
            "dimension": 14,
            "file": p14["file"],
            "sha256": p14["sha256"],
            "N_bits": p14["d14_square"]["N_bits"],
            "min_H_margin": p14["d14_square"]["min_H_margin"],
            "P_bits": p14["d14_square"]["P_bits"],
            "Q_bits": p14["d14_square"]["Q_bits"],
            "ratio_floor_bits": p14["d14_square"]["ratio_Q_over_P_floor_bits"],
            "margin_bits": p14["d14_square"]["margin_above_weight_bits"],
        },
        "deformation": deform,
        "small_dimensions": small_summary,
        "tamper": {
            "target_file": tamper["target_file"],
            "total_vectors": tamper["total_vectors"],
            "rejected_vectors": tamper["rejected_vectors"],
            "vectors": tamper["vectors"],
        },
    }


def main() -> None:
    save_snapshot = "--save-snapshot" in sys.argv[1:]
    vdir = ROOT / "build" / "verify"
    required = [
        vdir / "verify_d10.json",
        vdir / "verify_d11.json",
        vdir / "verify_d12.json",
        vdir / "verify_d13.json",
        vdir / "verify_pair10_sq14.json",
        vdir / "tamper_out.json",
    ]
    snap_path = ROOT / "data" / "verified_metrics_snapshot.json"
    if all(p.exists() for p in required):
        metrics = build_metrics_from_verify_dir()
        source_msg = "build/verify/*.json"
        if save_snapshot:
            snap_path.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
            print(f"Updated {snap_path.relative_to(ROOT)}", flush=True)
    elif snap_path.exists():
        metrics = json.loads(snap_path.read_text(encoding="utf-8"))
        source_msg = "data/verified_metrics_snapshot.json"
    else:
        raise SystemExit("ERROR: neither build/verify/*.json nor data/verified_metrics_snapshot.json exists.")

    out_path = ROOT / "analysis" / "metrics.json"
    out_path.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print(f"process_metrics.py: wrote {out_path.relative_to(ROOT)} from {source_msg}", flush=True)


if __name__ == "__main__":
    main()
