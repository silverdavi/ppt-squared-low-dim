#!/usr/bin/env python3
"""
Pure-stdlib zero-float exact verifier for the self-contained
dimension-10 two-channel TP pair and dimension-14 single-channel TP square
packaged in data/pair10_and_square14.json.

Zero float literals, zero complex constructors, zero true division (/),
zero third-party or math-module imports.
"""

from hashlib import sha256
from itertools import combinations, combinations_with_replacement
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_square_exact as vse


def lift_exterior_kraus(pencil_matrices):
    """Build the 15 exterior-square Kraus operators F (6x10) and Hodge-dual G (10x6)."""
    sym = list(combinations_with_replacement(range(4), 2))
    alt = list(combinations(range(4), 2))
    star = [1, -1, 1, 1, -1, 1]
    Ms = pencil_matrices

    def entry(r, s, a, b, i, j):
        pairs_kl = [(i, j), (j, i)] if i != j else [(i, i)]
        return sum(Ms[k][r][a] * Ms[l][s][b] - Ms[k][r][b] * Ms[l][s][a] for k, l in pairs_kl)

    F = [
        [[entry(r, s, a, b, i, j) for i, j in sym] for a, b in alt]
        for r, s in combinations(range(6), 2)
    ]
    G = [[[star[a] * K[5 - a][i] for a in range(6)] for i in range(10)] for K in F]
    return F, G


def choi_from_kraus_and_tp_completion(kraus_list, d_in: int, d_out: int):
    """Build exact integer Choi matrix A = sum vec(K)vec(K)^T and exact TP completion D = A + H otimes e0 e0^T."""
    # Here d_in == d_out == d
    assert d_in == d_out
    d = d_in
    N2 = d * d
    A = [[0] * N2 for _ in range(N2)]
    for K in kraus_list:
        v = [K[a][i] for i in range(d) for a in range(d)]
        for r in range(N2):
            vr = v[r]
            if vr == 0:
                continue
            Ar = A[r]
            for c in range(N2):
                Ar[c] += vr * v[c]
    D, N, _, H, min_H_margin = vse.build_choi_completion(A, d)
    props = vse.verify_choi_properties(D, N, d)
    return A, D, N, H, min_H_margin, props


def kraus_apply_with_tp(kraus_list, H, X, d: int):
    """Evaluate unnormalized channel sum K X K^T + Tr(H X) e_0 e_0^T."""
    out = [[0] * d for _ in range(d)]
    for K in kraus_list:
        Kt = vse.transpose_int(K)
        Y = vse.matmul_int(vse.matmul_int(K, X), Kt)
        for a in range(d):
            for b in range(d):
                out[a][b] += Y[a][b]
    tr_hx = sum(H[i][j] * X[j][i] for i in range(d) for j in range(d))
    out[0][0] += tr_hx
    return out


def verify_pair10_and_square14(json_path: Path, out_path=None) -> dict:
    t0 = time.monotonic_ns()
    raw = json_path.read_bytes()
    digest = sha256(raw).hexdigest()
    data = json.loads(raw.decode("utf-8"))

    Ms = data["pencil_matrices"]
    assert len(Ms) == 4
    for idx, M in enumerate(Ms):
        vse.assert_int_matrix(M, 6, 4, f"M{idx}")
    # Verify 36 exact IPT equations M_i^T M_j == M_j^T M_i
    for i in range(4):
        for j in range(i + 1, 4):
            assert vse.matmul_int(vse.transpose_int(Ms[i]), Ms[j]) == vse.matmul_int(vse.transpose_int(Ms[j]), Ms[i])

    F, G = lift_exterior_kraus(Ms)
    det_shift_exp = data["det_shift_exp"]
    weight_exp = data["weight_exp"]
    frame_res = vse.verify_frame(data["frame"], det_shift_exp, weight_exp)

    R = 1 << 160
    r_list = data["frame"] + [[R] + [0] * 9]

    # --- Part A: Dimension 10 two-channel TP pair ---
    c_mat, p_mat, d_mat, q_mat = data["c"], data["p"], data["d"], data["q"]
    x10, y10 = data["x"], data["y"]
    K1_10 = []
    for Kf in F:
        M6x10 = vse.matmul_int(vse.matmul_int(c_mat, Kf), p_mat)
        K1_10.append(M6x10 + [[0] * 10 for _ in range(4)])
    K2_10 = []
    for Kg in G:
        M10x6 = vse.matmul_int(vse.matmul_int(d_mat, Kg), q_mat)
        K2_10.append([row + [0, 0, 0, 0] for row in M10x6])

    _, D1, N1, H1, min_H1, props1 = choi_from_kraus_and_tp_completion(K1_10, 10, 10)
    _, D2, N2_norm, H2, min_H2, props2 = choi_from_kraus_and_tp_completion(K2_10, 10, 10)

    M1_tr = [[D1[10 * i + k][10 * j + l] for k in range(10) for l in range(10)] for i in range(10) for j in range(10)]
    M2_tr = [[D2[10 * i + k][10 * j + l] for k in range(10) for l in range(10)] for i in range(10) for j in range(10)]
    M12 = vse.matmul_int(M1_tr, M2_tr)
    K10 = [[M12[10 * i + j][10 * a + b] for j in range(10) for b in range(10)] for i in range(10) for a in range(10)]
    props_K10 = vse.verify_choi_properties(K10, N1 * N2_norm, 10)

    yt10 = vse.transpose_int(y10)
    probes10 = []
    pvecs10 = []
    for r in r_list:
        xr = vse.matvec_int(x10, r)
        ytr = vse.matvec_int(yt10, r)
        pvec = [xi * ya for xi in xr for ya in ytr]
        pvecs10.append(pvec)
        s = sum(pi * kpi for pi, kpi in zip(pvec, vse.matvec_int(K10, pvec)))
        # Cross-check against direct Kraus-plus-TP channel composition
        Umat = [[xr[i] * xr[j] for j in range(10)] for i in range(10)]
        Ymid = kraus_apply_with_tp(K1_10, H1, Umat, 10)
        Yout = kraus_apply_with_tp(K2_10, H2, Ymid, 10)
        s_dir = sum(ytr[a] * Yout[a][b] * ytr[b] for a in range(10) for b in range(10))
        assert s == s_dir and s >= 0
        probes10.append(s)

    P10 = sum(probes10[:-1])
    Q10 = probes10[-1]
    assert Q10 > 0 and (P10 << weight_exp) < Q10
    ratio10 = (Q10 // P10).bit_length()

    # Explicit 100x100 witness W10 and Tr(W10 K10)
    W10 = [[0] * 100 for _ in range(100)]
    w_coeff = 1 << weight_exp
    for idx, pv in enumerate(pvecs10):
        coeff = w_coeff if idx < 19 else -1
        for r_i in range(100):
            pr = coeff * pv[r_i]
            Wr = W10[r_i]
            for c_i in range(100):
                Wr[c_i] += pr * pv[c_i]
    tr_WK10 = sum(W10[r][c] * K10[c][r] for r in range(100) for c in range(100))
    assert tr_WK10 == (P10 << weight_exp) - Q10 and tr_WK10 < 0

    # --- Part B: Dimension 14 single-channel TP square ---
    C_mat, P_mat, D_mat, Q_mat = data["C"], data["P"], data["D"], data["Q"]
    X14, Y14 = data["X"], data["Y"]
    K_14 = []
    for Kf in F:
        K_14.append(vse.matmul_int(vse.matmul_int(C_mat, Kf), P_mat))
    for Kg in G:
        K_14.append(vse.matmul_int(vse.matmul_int(D_mat, Kg), Q_mat))

    _, D14, N14, H14, min_H14, props14 = choi_from_kraus_and_tp_completion(K_14, 14, 14)

    Yt14 = vse.transpose_int(Y14)
    probes14 = []
    for r in r_list:
        xr = vse.matvec_int(X14, r)
        ytr = vse.matvec_int(Yt14, r)
        Umat = [[xr[i] * xr[j] for j in range(14)] for i in range(14)]
        Y1 = kraus_apply_with_tp(K_14, H14, Umat, 14)
        Y2 = kraus_apply_with_tp(K_14, H14, Y1, 14)
        s_kraus = sum(ytr[a] * Y2[a][b] * ytr[b] for a in range(14) for b in range(14))
        # Independent check via full 196x196 Choi matrix application twice
        C1 = vse.apply_choi_map(D14, Umat, 14)
        C2 = vse.apply_choi_map(D14, C1, 14)
        s_choi = sum(ytr[a] * C2[a][b] * ytr[b] for a in range(14) for b in range(14))
        assert s_kraus == s_choi and s_kraus >= 0
        probes14.append(s_kraus)

    P14 = sum(probes14[:-1])
    Q14 = probes14[-1]
    assert Q14 > 0 and (P14 << weight_exp) < Q14
    ratio14 = (Q14 // P14).bit_length()

    elapsed_ms = (time.monotonic_ns() - t0) // 1000000
    res = {
        "verdict": "EXACT_D10_PAIR_AND_D14_SQUARE_VERIFIED",
        "file": json_path.name,
        "sha256": digest,
        "file_bytes": len(raw),
        "frame": frame_res,
        "d10_pair": {
            "dimension": 10,
            "N1_bits": N1.bit_length(),
            "N2_bits": N2_norm.bit_length(),
            "min_H1_margin": min_H1,
            "min_H2_margin": min_H2,
            "choi_D1": props1,
            "choi_D2": props2,
            "choi_K": props_K10,
            "P_bits": P10.bit_length(),
            "Q_bits": Q10.bit_length(),
            "ratio_Q_over_P_floor_bits": ratio10,
            "weight_exp": weight_exp,
            "margin_above_weight_bits": ratio10 - weight_exp,
            "tr_WK_negative": True,
            "scores_hex": [hex(x) for x in probes10],
        },
        "d14_square": {
            "dimension": 14,
            "N_bits": N14.bit_length(),
            "min_H_margin": min_H14,
            "choi_D": props14,
            "choi_vs_kraus_exact_match": True,
            "P_bits": P14.bit_length(),
            "Q_bits": Q14.bit_length(),
            "ratio_Q_over_P_floor_bits": ratio14,
            "weight_exp": weight_exp,
            "margin_above_weight_bits": ratio14 - weight_exp,
            "tr_WK_negative": True,
            "scores_hex": [hex(x) for x in probes14],
        },
        "total_elapsed_ms": elapsed_ms,
    }
    if out_path is not None:
        out_p = Path(out_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(
        f"PASS d=10 pair (N_bits={N1.bit_length()},{N2_norm.bit_length()} ratio={ratio10} +{ratio10 - weight_exp} bits) "
        f"& d=14 square (N_bits={N14.bit_length()} ratio={ratio14} +{ratio14 - weight_exp} bits) ({elapsed_ms} ms)",
        flush=True,
    )
    return res


def main():
    assert __debug__, "Do not run with -O"
    vse.self_ast_audit(Path(__file__).resolve())
    json_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data").joinpath("pair10_and_square14.json")
    out_path = sys.argv[2] if len(sys.argv) > 2 else None
    verify_pair10_and_square14(json_path, out_path)


if __name__ == "__main__":
    main()
