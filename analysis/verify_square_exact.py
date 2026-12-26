#!/usr/bin/env python3
"""
Pure-stdlib zero-float exact verifier for trace-preserving single-channel
PPT^2 square counterexamples in any dimension d >= 10.

Reads a self-contained JSON certificate with keys:
  dimension, det_shift_exp, weight_exp, frame, matrix, input, output.

Zero float literals, zero complex constructors, zero true division (/),
zero third-party or math-module imports (self-AST-audited on every run).
"""

import ast
from hashlib import sha256
from itertools import combinations, combinations_with_replacement
import json
from pathlib import Path
import sys
import time


def is_exact_int(x) -> bool:
    return type(x) is int


def isqrt_int(n: int) -> int:
    assert is_exact_int(n) and n >= 0, "isqrt_int requires non-negative int"
    if n < 2:
        return n
    x = 1 << ((n.bit_length() + 1) >> 1)
    while True:
        y = (x + n // x) >> 1
        if y >= x:
            return x
        x = y


def factorial_int(n: int) -> int:
    res = 1
    for k in range(2, n + 1):
        res *= k
    return res


def comb_int(n: int, k: int) -> int:
    if k < 0 or k > n:
        return 0
    k = min(k, n - k)
    num = 1
    den = 1
    for i in range(1, k + 1):
        num *= n - k + i
        den *= i
    q, rem = divmod(num, den)
    assert rem == 0
    return q


def self_ast_audit(path: Path) -> None:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            raise AssertionError(f"True division found at line {node.lineno}")
        if isinstance(node, ast.Div):
            raise AssertionError("True division operator found")
        if isinstance(node, ast.Constant):
            if type(node.value).__name__ in ("float", "complex"):
                raise AssertionError(f"Float/complex literal at line {node.lineno}")
        if isinstance(node, (ast.Name, ast.Attribute)):
            label = node.id if isinstance(node, ast.Name) else node.attr
            if label in ("float", "complex", "eval", "exec", "__import__", "from_float", "fromhex"):
                raise AssertionError(f"Forbidden identifier {label} at line {getattr(node, 'lineno', 0)}")


def assert_int_matrix(mat, rows: int, cols: int, label: str) -> None:
    assert type(mat) is list and len(mat) == rows, f"{label}: bad row count"
    for r in mat:
        assert type(r) is list and len(r) == cols, f"{label}: bad col count"
        for x in r:
            assert is_exact_int(x), f"{label}: non-int entry {type(x)}"


def matmul_int(A, B):
    m = len(A)
    k = len(A[0])
    assert len(B) == k
    n = len(B[0])
    Bt = [[B[r][c] for r in range(k)] for c in range(n)]
    out = []
    for i in range(m):
        Ai = A[i]
        out.append([sum(a * b for a, b in zip(Ai, Bt[j])) for j in range(n)])
    return out


def matvec_int(A, v):
    return [sum(a * b for a, b in zip(row, v)) for row in A]


def transpose_int(A):
    return [[A[r][c] for r in range(len(A))] for c in range(len(A[0]))]


def bareiss_det_int(mat) -> int:
    n = len(mat)
    M = [row[:] for row in mat]
    sign = 1
    prev_pivot = 1
    for k in range(n - 1):
        if M[k][k] == 0:
            swap_row = None
            for r in range(k + 1, n):
                if M[r][k] != 0:
                    swap_row = r
                    break
            if swap_row is None:
                return 0
            M[k], M[swap_row] = M[swap_row], M[k]
            sign = -sign
        pivot = M[k][k]
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                num = M[i][j] * pivot - M[i][k] * M[k][j]
                q, rem = divmod(num, prev_pivot)
                assert rem == 0
                M[i][j] = q
        prev_pivot = pivot
    return sign * M[n - 1][n - 1]


def check_choi_conventions() -> dict:
    """Verify Choi, trace-preservation, composition, and complex product-vector conventions at d=3."""
    d = 3
    K1 = [
        [[1, 2, 0], [0, 1, -1], [2, 0, 1]],
        [[0, -1, 1], [2, 1, 0], [-1, 1, 2]],
    ]
    K2 = [
        [[2, 0, -1], [1, 1, 0], [0, 2, 1]],
        [[-1, 1, 0], [0, 2, -1], [1, 0, 2]],
    ]

    def apply_kraus(klist, X):
        out = [[0] * d for _ in range(d)]
        for K in klist:
            Kt = transpose_int(K)
            KXKt = matmul_int(matmul_int(K, X), Kt)
            for a in range(d):
                for b in range(d):
                    out[a][b] += KXKt[a][b]
        return out

    def build_choi(klist):
        J = [[0] * (d * d) for _ in range(d * d)]
        for i in range(d):
            for j in range(d):
                Eij = [[1 if (r == i and c == j) else 0 for c in range(d)] for r in range(d)]
                Y = apply_kraus(klist, Eij)
                for a in range(d):
                    for b in range(d):
                        J[d * i + a][d * j + b] = Y[a][b]
        return J

    def compose_choi(J1, J2):
        K = [[0] * (d * d) for _ in range(d * d)]
        for i in range(d):
            for a in range(d):
                for j in range(d):
                    for b in range(d):
                        acc = 0
                        for k in range(d):
                            for l in range(d):
                                acc += J1[d * i + k][d * j + l] * J2[d * k + a][d * l + b]
                        K[d * i + a][d * j + b] = acc
        return K

    J1 = build_choi(K1)
    J2 = build_choi(K2)
    Tr2_J1 = [[sum(J1[d * i + a][d * j + a] for a in range(d)) for j in range(d)] for i in range(d)]
    KtK = [[0] * d for _ in range(d)]
    for K in K1:
        P = matmul_int(transpose_int(K), K)
        for i in range(d):
            for j in range(d):
                KtK[i][j] += P[i][j]
    assert Tr2_J1 == KtK

    Tr1_J1 = [[sum(J1[d * i + a][d * i + b] for i in range(d)) for b in range(d)] for a in range(d)]
    KKt = [[0] * d for _ in range(d)]
    for K in K1:
        P = matmul_int(K, transpose_int(K))
        for a in range(d):
            for b in range(d):
                KKt[a][b] += P[a][b]
    assert Tr1_J1 == KKt
    assert Tr2_J1 != Tr1_J1

    # Non-IPT check
    assert any(J1[d * i + a][d * j + b] != J1[d * i + b][d * j + a]
               for i in range(d) for a in range(d) for j in range(d) for b in range(d))

    # Composition order check: J(Phi2 o Phi1) vs direct Phi2(Phi1(E_ij))
    J21 = compose_choi(J1, J2)
    J12 = compose_choi(J2, J1)
    assert J21 != J12
    for i in range(d):
        for j in range(d):
            Eij = [[1 if (r == i and c == j) else 0 for c in range(d)] for r in range(d)]
            Y = apply_kraus(K2, apply_kraus(K1, Eij))
            for a in range(d):
                for b in range(d):
                    assert J21[d * i + a][d * j + b] == Y[a][b]

    # Exact square vs adjoint/transpose compositions
    J1_sq = compose_choi(J1, J1)
    J1_adj = [[J1[d * a + i][d * b + j] for j in range(d) for b in range(d)] for i in range(d) for a in range(d)]
    J1_T = [[J1[d * i + b][d * j + a] for j in range(d) for b in range(d)] for i in range(d) for a in range(d)]
    assert J1_sq != compose_choi(J1, J1_adj)
    assert J1_sq != compose_choi(J1_adj, J1)
    assert J1_sq != compose_choi(J1, J1_T)

    # Exact Z[i]^3 product identity: (u otimes v)^* J1_sq (u otimes v) = v^* Phi1^2(u_bar u_bar^*) v
    u_re, u_im = [1, -2, 3], [2, 1, -1]
    v_re, v_im = [-1, 3, 1], [1, -2, 2]
    # Build p = u otimes v in Z[i]^9
    p_re = [u_re[i] * v_re[a] - u_im[i] * v_im[a] for i in range(d) for a in range(d)]
    p_im = [u_re[i] * v_im[a] + u_im[i] * v_re[a] for i in range(d) for a in range(d)]
    # Quadratic form p^* J1_sq p (real J1_sq is symmetric)
    lhs_re = sum((p_re[r] * p_re[c] + p_im[r] * p_im[c]) * J1_sq[r][c] for r in range(d * d) for c in range(d * d))
    lhs_im = sum((p_re[r] * p_im[c] - p_im[r] * p_re[c]) * J1_sq[r][c] for r in range(d * d) for c in range(d * d))
    assert lhs_im == 0
    # X = u_bar u_bar^* => X_{ij} = conj(u_i) u_j
    X_re = [[u_re[i] * u_re[j] + u_im[i] * u_im[j] for j in range(d)] for i in range(d)]
    X_im = [[u_re[i] * u_im[j] - u_im[i] * u_re[j] for j in range(d)] for i in range(d)]
    Y_re = apply_kraus(K1, apply_kraus(K1, X_re))
    Y_im = apply_kraus(K1, apply_kraus(K1, X_im))
    rhs_re = 0
    rhs_im = 0
    for a in range(d):
        for b in range(d):
            # conj(v_a) * Y_{ab} * v_b
            # (v_re[a] - i v_im[a]) * (Y_re + i Y_im) * (v_re[b] + i v_im[b])
            t_re = v_re[a] * Y_re[a][b] + v_im[a] * Y_im[a][b]
            t_im = v_re[a] * Y_im[a][b] - v_im[a] * Y_re[a][b]
            rhs_re += t_re * v_re[b] - t_im * v_im[b]
            rhs_im += t_re * v_im[b] + t_im * v_re[b]
    assert rhs_im == 0 and lhs_re == rhs_re and lhs_re > 0
    return {"passed": True, "sample_complex_product_value": lhs_re}


def verify_frame(frame, det_shift_exp: int, weight_exp: int) -> dict:
    t0 = time.monotonic_ns()
    assert_int_matrix(frame, 19, 10, "frame")
    R = 1 << 160
    max_entry = max(abs(x) for row in frame for x in row)
    assert max_entry <= R, f"Frame entry exceeds R=2^160: bitlen={max_entry.bit_length()}"

    # Cofactor expansion from column 9 down to column 0
    prev = {(): 1}
    for col in range(9, -1, -1):
        k_size = 10 - col
        cur = {}
        for subset in combinations(range(19), k_size):
            acc = 0
            for pos, row_idx in enumerate(subset):
                term = frame[row_idx][col] * prev[subset[:pos] + subset[pos + 1 :]]
                if pos & 1:
                    acc -= term
                else:
                    acc += term
            cur[subset] = acc
        prev = cur

    num_minors = len(prev)
    assert num_minors == comb_int(19, 10) == 92378

    min_subset = None
    min_abs_det = None
    for sub, val in prev.items():
        av = abs(val)
        if min_abs_det is None or av < min_abs_det:
            min_abs_det = av
            min_subset = sub

    assert min_abs_det is not None and min_abs_det > 0, "Zero 10x10 frame minor found"
    R10 = R ** 10
    assert min_abs_det * (1 << det_shift_exp) >= R10, (
        f"min_abs_det bitlen={min_abs_det.bit_length()} failed 2^-{det_shift_exp} * R^10"
    )

    # 201 Bareiss cross-checks (attaining min_subset + 200 pseudo-random subsets)
    all_subsets = list(prev.keys())
    assert bareiss_det_int([frame[r] for r in min_subset]) == prev[min_subset]
    seed = 987654321
    cramer_subsets = [min_subset]
    for idx in range(200):
        seed = (1103515245 * seed + 12345) & 0x7FFFFFFF
        sub = all_subsets[seed % num_minors]
        assert bareiss_det_int([frame[r] for r in sub]) == prev[sub]
        if idx < 19:
            cramer_subsets.append(sub)

    # Exact integer Cramer solves M_S^T c = det(M_S) * R * e_0 on 20 subsets
    w_bound = factorial_int(9) * (1 << det_shift_exp)
    max_obs_w_ceil = 0
    for sub in cramer_subsets:
        M_S = [frame[r] for r in sub]
        det_S = prev[sub]
        abs_det = abs(det_S)
        M_T = transpose_int(M_S)
        c_vec = []
        for col_k in range(10):
            # Replace column col_k of M_T with R * e_0
            rep = [row[:] for row in M_T]
            for r_i in range(10):
                rep[r_i][col_k] = R if r_i == 0 else 0
            c_k = bareiss_det_int(rep)
            c_vec.append(c_k)
            ac = abs(c_k)
            assert ac <= w_bound * abs_det, "Cramer weight exceeded Leibniz bound"
            ceil_w = (ac + abs_det - 1) // abs_det
            if ceil_w > max_obs_w_ceil:
                max_obs_w_ceil = ceil_w
        # Verify M_T @ c_vec == det_S * R * e_0
        prod = matvec_int(M_T, c_vec)
        assert prod[0] == det_S * R
        for r_i in range(1, 10):
            assert prod[r_i] == 0

    # Both tight Leibniz two-side bound and Lean budget=2^102 bound
    factor_tight = 100 * (w_bound ** 2)
    assert factor_tight * factor_tight <= (1 << weight_exp), "Tight adjugate weight bound failed"
    budget_lean = 1 << 102
    assert w_bound * w_bound <= budget_lean, "w_bound^2 exceeds Lean budget 2^102"
    factor_lean = 100 * budget_lean
    assert factor_lean * factor_lean <= (1 << weight_exp), "Lean factor^2 exceeds 2^weight_exp"

    elapsed_ms = (time.monotonic_ns() - t0) // 1000000
    return {
        "passed": True,
        "num_minors": num_minors,
        "bareiss_crosschecks": 201,
        "cramer_exact_checks": len(cramer_subsets),
        "cramer_max_observed_weight_ceil": max_obs_w_ceil,
        "max_entry_bits": max_entry.bit_length(),
        "max_entry_equals_R": (max_entry == R),
        "min_abs_det_bits": min_abs_det.bit_length(),
        "min_subset": list(min_subset),
        "det_shift_exp": det_shift_exp,
        "weight_exp": weight_exp,
        "two_side_weight_tight_bits": (factor_tight * factor_tight).bit_length(),
        "lean_weight_bound_bits": (factor_lean * factor_lean).bit_length(),
        "elapsed_ms": elapsed_ms,
    }


def expand_packed_to_full(B, d: int):
    pairs = list(combinations_with_replacement(range(d), 2))
    m_pack = (d * (d + 1)) // 2
    assert len(pairs) == m_pack
    assert_int_matrix(B, m_pack, m_pack, "matrix")
    pidx = {}
    for idx, (i, j) in enumerate(pairs):
        pidx[(i, j)] = idx
        pidx[(j, i)] = idx
    N2 = d * d
    A = [[0] * N2 for _ in range(N2)]
    for i in range(d):
        for a in range(d):
            row_ia = A[d * i + a]
            for j in range(d):
                pij = pidx[(i, j)]
                Bpij = B[pij]
                base_j = d * j
                for b in range(d):
                    row_ia[base_j + b] = Bpij[pidx[(a, b)]]
    B_sym = all(B[r][c] == B[c][r] for r in range(m_pack) for c in range(r + 1, m_pack))
    return A, m_pack, B_sym


def build_choi_completion(A, d: int):
    T = [[sum(A[d * i + a][d * j + a] for a in range(d)) for j in range(d)] for i in range(d)]
    N = 1 + max(sum(abs(T[i][j]) for j in range(d)) for i in range(d))
    assert N > 0
    H = [[(N if i == j else 0) - T[i][j] for j in range(d)] for i in range(d)]
    min_H_margin = min(H[i][i] - sum(abs(H[i][j]) for j in range(d) if j != i) for i in range(d))
    assert min_H_margin >= 1
    D = [row[:] for row in A]
    for i in range(d):
        for j in range(d):
            D[d * i][d * j] += H[i][j]
    return D, N, T, H, min_H_margin


def verify_choi_properties(D, N: int, d: int) -> dict:
    N2 = d * d
    assert len(D) == N2 and all(len(r) == N2 for r in D)
    for i in range(d):
        for a in range(d):
            row_ia = D[d * i + a]
            for j in range(d):
                for b in range(d):
                    val = row_ia[d * j + b]
                    assert val == D[d * j + b][d * i + a], f"Not symmetric at ({i},{a},{j},{b})"
                    assert val == D[d * j + a][d * i + b], f"Not T_A invariant at ({i},{a},{j},{b})"
                    assert val == D[d * i + b][d * j + a], f"Not T_B invariant at ({i},{a},{j},{b})"
    for i in range(d):
        for j in range(d):
            tr2 = sum(D[d * i + a][d * j + a] for a in range(d))
            exp = N if i == j else 0
            assert tr2 == exp, f"TP violated at ({i},{j})"
    unital = all(
        sum(D[d * i + a][d * i + b] for i in range(d)) == (N if a == b else 0)
        for a in range(d) for b in range(d)
    )
    return {
        "entries_checked": N2 * N2,
        "hermitian_symmetric": True,
        "ipt_TA_exact": True,
        "ipt_TB_exact": True,
        "tp_Tr2_exact": True,
        "unital_Tr1": unital,
    }


def verify_spd_cholesky_slack(M, label: str, shift_bits: int) -> dict:
    n = len(M)
    for i in range(n):
        for j in range(i + 1, n):
            assert M[i][j] == M[j][i], f"{label}: not symmetric"
    S = 1 << shift_bits
    L = [[0] * n for _ in range(n)]
    for i in range(n):
        Li = L[i]
        for j in range(i):
            Lj = L[j]
            dot_ij = sum(Li[k] * Lj[k] for k in range(j))
            num = M[i][j] * S - dot_ij
            piv = Lj[j]
            Li[j] = (num + (piv >> 1)) // piv
        dot_ii = sum(Li[k] * Li[k] for k in range(i))
        diag_target = (M[i][i] - 1) * S - dot_ii
        assert diag_target > 0, f"{label}: Cholesky-slack failed at row {i}"
        Li[i] = isqrt_int(diag_target)
        assert Li[i] > 0

    min_slack = None
    max_off = 0
    for i in range(n):
        Li = L[i]
        diag_r = M[i][i] * S - sum(Li[k] * Li[k] for k in range(i + 1))
        off = 0
        for j in range(n):
            if j == i:
                continue
            m = i if i < j else j
            Lj = L[j]
            off += abs(M[i][j] * S - sum(Li[k] * Lj[k] for k in range(m + 1)))
        slack = diag_r - off
        assert slack > 0, f"{label}: row {i} not strictly diagonally dominant"
        if min_slack is None or slack < min_slack:
            min_slack = slack
        if off > max_off:
            max_off = off

    return {
        "method": "exact_integer_cholesky_slack",
        "order": n,
        "shift_bits": shift_bits,
        "min_diag_L_bits": min(L[i][i].bit_length() for i in range(n)),
        "min_row_slack_bits": min_slack.bit_length(),
        "max_offdiag_row_sum_bits": max_off.bit_length(),
        "strictly_pd_proved": True,
    }


def verify_spd_schur(M, label: str) -> dict:
    n = len(M)
    W = [row[:] for row in M]
    min_piv = None
    min_idx = -1
    for i in range(n):
        p = W[i][i]
        assert p > 0, f"{label}: non-positive Schur pivot at {i}: {p}"
        if min_piv is None or p < min_piv:
            min_piv = p
            min_idx = i
        u = [W[i][j] for j in range(i + 1, n)]
        m = n - 1 - i
        for r_i in range(m):
            r = i + 1 + r_i
            ur = u[r_i]
            Wr = W[r]
            for c_i in range(r_i, m):
                c = i + 1 + c_i
                q, _ = divmod(ur * u[c_i], p)
                Wr[c] -= q
            Wr[r] -= m
            for c_i in range(r_i + 1, m):
                c = i + 1 + c_i
                W[c][r] = Wr[c]
    return {
        "method": "exact_integer_schur_lower_bound",
        "order": n,
        "min_pivot_bits": min_piv.bit_length(),
        "min_pivot_index": min_idx,
        "min_pivot_hex": hex(min_piv),
        "strictly_pd_proved": True,
    }


def apply_choi_map(D, Z, d: int):
    out = [[0] * d for _ in range(d)]
    for a in range(d):
        for b in range(d):
            acc = 0
            for i in range(d):
                row_ia = D[d * i + a]
                Zi = Z[i]
                for j in range(d):
                    acc += row_ia[d * j + b] * Zi[j]
            out[a][b] = acc
    return out


def verify_certificate_dict(data: dict, label: str, check_frame: bool = True, shift_bits=None) -> dict:
    t_start = time.monotonic_ns()
    d = data["dimension"]
    assert is_exact_int(d) and d >= 10, f"{label}: invalid dimension"
    frame = data["frame"]
    B = data["matrix"]
    X = data["input"]
    Y = data["output"]
    det_shift_exp = data["det_shift_exp"]
    weight_exp = data["weight_exp"]
    assert is_exact_int(det_shift_exp) and is_exact_int(weight_exp)

    assert_int_matrix(X, d, 10, "input")
    assert_int_matrix(Y, 10, d, "output")
    x_full_rank = (bareiss_det_int(matmul_int(transpose_int(X), X)) != 0)
    y_full_rank = (bareiss_det_int(matmul_int(Y, transpose_int(Y))) != 0)
    assert x_full_rank and y_full_rank, f"{label}: outer filter X or Y has rank < 10"

    res_frame = verify_frame(frame, det_shift_exp, weight_exp) if check_frame else {"skipped": True}

    A, m_pack, B_sym = expand_packed_to_full(B, d)
    D, N, _, _, min_H_margin = build_choi_completion(A, d)
    choi_D_props = verify_choi_properties(D, N, d)

    N2 = d * d
    if shift_bits is None:
        max_D_bits = max(abs(D[i][j]).bit_length() for i in range(N2) for j in range(N2))
        shift_bits = max(2048, max_D_bits + 800)

    spd_D_chol = verify_spd_cholesky_slack(D, f"D{d}", shift_bits=shift_bits)
    spd_D_schur = verify_spd_schur(D, f"D{d}")
    spd_A_schur = verify_spd_schur(A, f"A{d}")

    # Compose K = N^2 J(Phi^2) via transfer matrix squaring
    M_tr = [[D[d * i + k][d * j + l] for k in range(d) for l in range(d)] for i in range(d) for j in range(d)]
    M_sq = matmul_int(M_tr, M_tr)
    K = [[M_sq[d * i + j][d * a + b] for j in range(d) for b in range(d)] for i in range(d) for a in range(d)]
    N_sq = N * N
    choi_K_props = verify_choi_properties(K, N_sq, d)

    # Direct channel application check Phi_D(Phi_D(Z)) == Phi_K(Z) on asymmetric test matrix Z
    Z_test = [[((i + 2) * (j + 3) + (1 if i < j else -2)) for j in range(d)] for i in range(d)]
    assert apply_choi_map(D, apply_choi_map(D, Z_test, d), d) == apply_choi_map(K, Z_test, d)

    # Witness W and exact 20-probe evaluation
    R = 1 << 160
    Yt = transpose_int(Y)
    r_list = frame + [[R] + [0] * 9]
    probes = []
    p_vecs = []
    for r in r_list:
        xr = matvec_int(X, r)
        ytr = matvec_int(Yt, r)
        p = [xi * ya for xi in xr for ya in ytr]
        p_vecs.append(p)
        Kp = matvec_int(K, p)
        s = sum(pi * kpi for pi, kpi in zip(p, Kp))
        assert s >= 0, f"{label}: negative quadratic probe"
        probes.append(s)

    P = sum(probes[:-1])
    Q = probes[-1]
    assert Q > 0 and P >= 0, f"{label}: invalid probe totals P={P}, Q={Q}"
    assert (P << weight_exp) < Q, f"{label}: witness NOT negative (2^{weight_exp} P >= Q)"
    ratio_bits = (Q // P).bit_length() if P > 0 else 999999

    # Explicit N2 x N2 witness matrix W and full matrix trace Tr(W K)
    W = [[0] * N2 for _ in range(N2)]
    w_coeff = 1 << weight_exp
    for idx, p in enumerate(p_vecs):
        c = w_coeff if idx < 19 else -1
        for r_i in range(N2):
            pr = c * p[r_i]
            Wr = W[r_i]
            for c_i in range(N2):
                Wr[c_i] += pr * p[c_i]

    for r_i in range(N2):
        for c_i in range(r_i + 1, N2):
            assert W[r_i][c_i] == W[c_i][r_i], f"{label}: W not symmetric"

    # 50 deterministic Z[i]^d complex product-vector positivity stress checks on W
    rng = 20261226 + d
    for _ in range(50):
        u_re, u_im, v_re, v_im = [], [], [], []
        for _ in range(d):
            for arr in (u_re, u_im, v_re, v_im):
                rng = (1103515245 * rng + 12345) & 0x7FFFFFFF
                arr.append((rng % 11) - 5)
        pr = [u_re[i] * v_re[a] - u_im[i] * v_im[a] for i in range(d) for a in range(d)]
        pi_v = [u_re[i] * v_im[a] + u_im[i] * v_re[a] for i in range(d) for a in range(d)]
        # (p_re - i p_im)^T W (p_re + i p_im) = p_re^T W p_re + p_im^T W p_im
        val_r = sum(pr[r_i] * sum(W[r_i][c_i] * pr[c_i] for c_i in range(N2)) for r_i in range(N2))
        val_i = sum(pi_v[r_i] * sum(W[r_i][c_i] * pi_v[c_i] for c_i in range(N2)) for r_i in range(N2))
        assert val_r + val_i >= 0, f"{label}: complex product check failed on W"

    tr_WK = sum(W[r][c] * K[c][r] for r in range(N2) for c in range(N2))
    assert tr_WK == (P << weight_exp) - Q and tr_WK < 0, f"{label}: Tr(W K) mismatch or non-negative"

    elapsed_ms = (time.monotonic_ns() - t_start) // 1000000
    return {
        "verdict": f"EXACT_D{d}_TP_PPT2_SQUARE_COUNTEREXAMPLE_VERIFIED",
        "label": label,
        "dimension": d,
        "matrix_order": N2,
        "packed_order": m_pack,
        "B_symmetric": B_sym,
        "X_full_rank_10": x_full_rank,
        "Y_full_rank_10": y_full_rank,
        "N_bits": N.bit_length(),
        "normalizer_hex": hex(N),
        "min_H_margin": min_H_margin,
        "choi_D": choi_D_props,
        "choi_K": choi_K_props,
        "direct_Phi2_test_passed": True,
        "frame": res_frame,
        "spd_D_cholesky_slack": spd_D_chol,
        "spd_D_schur_lower_bound": spd_D_schur,
        "spd_A_schur_lower_bound": spd_A_schur,
        "complex_Zi_W_stress_checks": 50,
        "P_bits": P.bit_length(),
        "Q_bits": Q.bit_length(),
        "ratio_Q_over_P_floor_bits": ratio_bits,
        "weight_exp": weight_exp,
        "margin_above_weight_bits": ratio_bits - weight_exp,
        "tr_WK_negative": True,
        "tr_WK_abs_bits": (-tr_WK).bit_length(),
        "tr_WK_matches_probes": True,
        "scores_hex": [hex(x) for x in probes],
        "total_elapsed_ms": elapsed_ms,
    }


def main():
    assert __debug__, "Do not run with -O"
    self_ast_audit(Path(__file__).resolve())
    args = sys.argv[1:]
    run_conv = False
    if args and args[0] == "--check-conventions":
        run_conv = True
        args = args[1:]
    conv_res = None
    if run_conv:
        conv_res = check_choi_conventions()
        print("CHOI_CONVENTION_CHECK PASS (non-symmetric, non-IPT, non-commuting, Z[i]^3 verified)", flush=True)
    if not args:
        return
    sq_path = Path(args[0])
    raw_bytes = sq_path.read_bytes()
    sq_sha = sha256(raw_bytes).hexdigest()
    data = json.loads(raw_bytes.decode("utf-8"))
    out = verify_certificate_dict(data, sq_path.name)
    out["file"] = sq_path.name
    out["sha256"] = sq_sha
    out["file_bytes"] = len(raw_bytes)
    if conv_res is not None:
        out["convention_check"] = conv_res
    if len(args) > 1:
        out_path = Path(args[1])
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    d = out["dimension"]
    print(
        f"PASS d={d} ({sq_path.name}): N_bits={out['N_bits']} "
        f"schur_D_bits={out['spd_D_schur_lower_bound']['min_pivot_bits']} "
        f"chol_slack_bits={out['spd_D_cholesky_slack']['min_row_slack_bits']} "
        f"P_bits={out['P_bits']} Q_bits={out['Q_bits']} "
        f"ratio_bits={out['ratio_Q_over_P_floor_bits']} (+{out['margin_above_weight_bits']} bits) "
        f"({out['total_elapsed_ms']} ms)",
        flush=True,
    )


if __name__ == "__main__":
    main()
