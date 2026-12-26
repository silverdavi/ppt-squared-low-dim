#!/usr/bin/env python3
"""
Pure-stdlib zero-float end-to-end adversarial tamper-rejection suite for
analysis/verify_square_exact.py on data/square10.json.

Every tamper vector invokes verify_square_exact's real verification functions
directly (no inline assertion lambdas in the test harness), covering 14 distinct
fail-closed corruption vectors across frame bounds, determinant shifts, witness
weights, trace preservation, partial-transpose invariance, SPD (negative pivot
and interior positive-diagonal non-SPD), witness sign flips, zero filters, and
added depolarizing noise.
"""

import copy
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_square_exact as vse


def expect_fail(name: str, category: str, fn) -> dict:
    try:
        fn()
    except AssertionError as exc:
        msg = str(exc)
        short_msg = msg if len(msg) <= 120 else msg[:117] + "..."
        print(f"  TAMPER_REJECTED [{name}]: {short_msg}", flush=True)
        return {"name": name, "category": category, "rejected": True, "reason": short_msg}
    raise RuntimeError(f"TAMPER FAILED TO REJECT: {name}")


def run_tamper_suite(sq_path: Path, out_path=None) -> dict:
    t0 = time.monotonic_ns()
    data = json.loads(sq_path.read_text(encoding="utf-8"))
    d = data["dimension"]
    ds_exp = data["det_shift_exp"]
    w_exp = data["weight_exp"]

    A, _, _ = vse.expand_packed_to_full(data["matrix"], d)
    D, N, _, _, _ = vse.build_choi_completion(A, d)
    results = []

    # T01: Duplicated frame row -> zero 10x10 minor
    def t01():
        bad = [row[:] for row in data["frame"]]
        bad[1] = bad[0][:]
        vse.verify_frame(bad, ds_exp, w_exp)
    results.append(expect_fail("T01_duplicate_frame_row", "frame_minor", t01))

    # T02: Scale row 0 by 2 -> all minors double, but breaks |entry| <= 2^160
    def t02():
        bad = [row[:] for row in data["frame"]]
        bad[0] = [2 * x for x in bad[0]]
        vse.verify_frame(bad, ds_exp, w_exp)
    results.append(expect_fail("T02_frame_row0_scaled_2x_exceeds_R", "frame_entry_bound", t02))

    # T03: Tighten det_shift_exp from 30 to 28 -> minors nonzero but violate 2^{-28} R^10
    def t03():
        vse.verify_frame(data["frame"], ds_exp - 2, w_exp)
    results.append(expect_fail("T03_det_shift_exp_too_tight", "frame_minor_margin", t03))

    # T04: Lower weight_exp from 220 to 215 -> fails block-positivity weight bound
    def t04():
        vse.verify_frame(data["frame"], ds_exp, 215)
    results.append(expect_fail("T04_weight_exp_below_block_pos_bound", "witness_weight", t04))

    # T05: Shift normalizer N down by 1 -> breaks exact TP Tr_2(D) == N I_d
    def t05():
        vse.verify_choi_properties(D, N - 1, d)
    results.append(expect_fail("T05_shift_N_down_breaks_TP", "trace_preservation", t05))

    # T06: Add +1 to D[0][0] -> preserves symmetry, IPT, SPD, breaks TP only
    def t06():
        bad_D = [row[:] for row in D]
        bad_D[0][0] += 1
        vse.verify_choi_properties(bad_D, N, d)
    results.append(expect_fail("T06_diag_plus1_breaks_TP_only", "trace_preservation", t06))

    # T07: Off-diagonal d-block entry +1 symmetrically -> preserves symmetry and TP, breaks IPT
    def t07():
        bad_D = [row[:] for row in D]
        bad_D[d * 0 + 1][d * 1 + 2] += 1
        bad_D[d * 1 + 2][d * 0 + 1] += 1
        vse.verify_choi_properties(bad_D, N, d)
    results.append(expect_fail("T07_offdiag_d_block_breaks_IPT", "partial_transpose", t07))

    # T08a/T08b: Negative diagonal entry A[0][0] = -1 -> rejected by both Schur and Cholesky-slack
    def t08a():
        bad_A = [row[:] for row in A]
        bad_A[0][0] = -1
        vse.verify_spd_schur(bad_A, "bad_A_neg")
    def t08b():
        bad_A = [row[:] for row in A]
        bad_A[0][0] = -1
        vse.verify_spd_cholesky_slack(bad_A, "bad_A_neg", 2400)
    results.append(expect_fail("T08a_negative_pivot_schur", "spd_schur", t08a))
    results.append(expect_fail("T08b_negative_pivot_cholesky", "spd_cholesky", t08b))

    # T09a/T09b: Positive-diagonal interior non-SPD corruption (D[50][50] = 1 > 0)
    def t09a():
        bad_D = [row[:] for row in D]
        bad_D[50][50] = 1
        vse.verify_spd_schur(bad_D, "bad_D_int")
    def t09b():
        bad_D = [row[:] for row in D]
        bad_D[50][50] = 1
        vse.verify_spd_cholesky_slack(bad_D, "bad_D_int", 2400)
    results.append(expect_fail("T09a_interior_pos_diag_non_SPD_schur", "spd_schur", t09a))
    results.append(expect_fail("T09b_interior_pos_diag_non_SPD_cholesky", "spd_cholesky", t09b))

    # T10: Flip sign of frame[0][0] -> end-to-end verify_certificate_dict rejection
    def t10():
        bad_data = copy.deepcopy(data)
        bad_data["frame"][0][0] = -bad_data["frame"][0][0]
        vse.verify_certificate_dict(bad_data, "tamper_flip_frame00", check_frame=False, shift_bits=2400)
    results.append(expect_fail("T10_flip_frame00_sign_breaks_witness", "witness_sign_e2e", t10))

    # T11: Zero input filter X = 0 -> end-to-end verify_certificate_dict rejection
    def t11():
        bad_data = copy.deepcopy(data)
        bad_data["input"] = [[0] * 10 for _ in range(d)]
        vse.verify_certificate_dict(bad_data, "tamper_zero_X", check_frame=False, shift_bits=2400)
    results.append(expect_fail("T11_zero_input_filter_end_to_end", "outer_filter_e2e", t11))

    # T12: Add depolarizing noise c * I to Choi matrix via packed matrix B
    #      Preserves symmetry, exact IPT, SPD, and exact TP, but destroys Tr(W K) < 0!
    def t12():
        bad_data = copy.deepcopy(data)
        # Adding c to every B[(i,i),(a,a)] adds c * I_{d^2} to A (and shifts N by d*c),
        # which is an exact CPTP + IPT depolarizing mixture!
        from itertools import combinations_with_replacement
        pairs = list(combinations_with_replacement(range(d), 2))
        diag_indices = [idx for idx, (i, j) in enumerate(pairs) if i == j]
        c_noise = 1 << (N.bit_length() - 10)
        for p_idx in diag_indices:
            for q_idx in diag_indices:
                bad_data["matrix"][p_idx][q_idx] += c_noise
        vse.verify_certificate_dict(bad_data, "tamper_depolarizing_B", check_frame=False, shift_bits=2400)
    results.append(expect_fail("T12_depolarizing_noise_on_B_end_to_end", "witness_sign_e2e", t12))

    elapsed_ms = (time.monotonic_ns() - t0) // 1000000
    summary = {
        "verdict": "ALL_TAMPER_VECTORS_REJECTED",
        "target_file": sq_path.name,
        "total_vectors": len(results),
        "rejected_vectors": sum(1 for r in results if r["rejected"]),
        "elapsed_ms": elapsed_ms,
        "vectors": results,
    }
    assert summary["rejected_vectors"] == summary["total_vectors"] == 14
    if out_path is not None:
        out_p = Path(out_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"PASS TAMPER_SUITE ({sq_path.name}: {summary['rejected_vectors']}/{summary['total_vectors']} fail-closed, {elapsed_ms} ms)", flush=True)
    return summary


def main():
    assert __debug__, "Do not run with -O"
    vse.self_ast_audit(Path(__file__).resolve())
    sq_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data").joinpath("square10.json")
    out_path = sys.argv[2] if len(sys.argv) > 2 else None
    run_tamper_suite(sq_path, out_path)


if __name__ == "__main__":
    main()
