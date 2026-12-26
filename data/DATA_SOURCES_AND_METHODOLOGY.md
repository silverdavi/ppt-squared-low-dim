# Data sources and certificate schemas

Every integer certificate in `data/` is self-contained and read-only. No verification script modifies any file in `data/`.

## Single-channel trace-preserving square certificates

The four files `square10.json`, `square11.json`, `square12.json`, and `square13.json` share a single JSON schema defining an exact rational trace-preserving channel \(\Phi_d : M_d(\mathbb{C}) \to M_d(\mathbb{C})\) and its integer entanglement witness \(W_d\):

- `dimension`: local dimension \(d \in \{10, 11, 12, 13\}\).
- `det_shift_exp`: integer exponent \(s\) (`30` for \(d = 10, 11\); `32` for \(d = 12, 13\)) certifying that every \(10 \times 10\) minor of `frame` has magnitude at least \(2^{-s} R^{10}\) with \(R = 2^{160}\).
- `weight_exp`: integer exponent `220` used in \(W_d = 2^{220} \sum_{k=0}^{18} p(r_k) p(r_k)^T - p(r_*) p(r_*)^T\).
- `frame`: \(19 \times 10\) integer matrix whose rows \(r_0, \dots, r_{18}\) satisfy \(|(r_k)_c| \le 2^{160}\). The reference vector is \(r_* = (2^{160}, 0, \dots, 0)^T\).
- `matrix`: \(\binom{d+1}{2} \times \binom{d+1}{2}\) integer matrix \(B\) indexed by sorted pairs \(0 \le i \le j < d\) in lexicographic order. Expanding \(A_{ia,jb} = B_{[ij],[ab]}\) defines an integer Choi block fixed by both partial transposes; the exact trace-preserving completion is \(D = A + H \otimes e_0 e_0^T\) with \(T_{ij} = \sum_a A_{ia,ja}\), \(N = 1 + \max_i \sum_j |T_{ij}|\), and \(H = N I_d - T\), defining \(\Phi_d(E_{ij})_{ab} = D_{ia,jb} / N\).
- `input` and `output`: integer outer filter matrices \(X \in \mathbb{Z}^{d \times 10}\) and \(Y \in \mathbb{Z}^{10 \times d}\) defining product vectors \(p(r) = (X r) \otimes (Y^T r) \in \mathbb{Z}^{d^2}\).
- `meta` (present in `square10.json`, `square11.json`, `square12.json`): construction parameters from the multi-precision refinement stage; ignored by exact verifiers.

## Two-channel pair and dimension 14 square certificate

The file `pair10_and_square14.json` packages the four integer \(6 \times 4\) base pencil matrices (`pencil_matrices`, originating from the September 2026 OpenAI preprint) together with the integer filter matrices (`c`, `p`, `d`, `q`, `x`, `y` for the dimension 10 pair and `C`, `P`, `D`, `Q`, `X`, `Y` for the dimension 14 square) and the \(19 \times 10\) integer `frame`. No external script is required to reconstruct the exterior-square Kraus operators \(F\) and \(G\).

## Supplementary summary files

- `deformation_summary.json`: Jacobian ranks, equation and variable counts, relative Frobenius perturbations \(\|M^* - M_{\mathrm{base}}\|_F / \|M_{\mathrm{base}}\|_F\), and surviving real rank-loss counts for the symmetric-block pencil deformation at \(d = 12, 11, 10\) (`s = 4, 5, 6`), together with the fixed-pencil obstruction at \(s = 4\).
- `small_bounds.json`: exact rational minimum scores across 1,048 ordered pairs of trace-preserving PPT maps in dimensions \(d = 5, 6, 7, 8, 9\) under the Breuer-Hall witness and restricted frame witness. These lower bounds are negative search results and do not prove separability in dimensions \(5 \le d \le 9\).

## Reliability tiers

1. **Exact zero-float certificates** (`square10.json` through `square13.json`, `pair10_and_square14.json`, `small_bounds.json`): verified in pure-stdlib big-integer Python with zero floating-point operations.
2. **Standalone formal verification** (`formal/PPT2SquareD10D11D12.lean`, `formal/PPT2LowDimCounterexample.lean`, `formal/CheckAxioms.lean`): kernel-checked witness inequalities, cone exclusion, and integer sign theorems in Lean 4.36.0, paired with `#eval` evaluator replays of the finite minor, Schur, and probe checks.
3. **Numerical discovery diagnostics** (`deformation_summary.json`): floating-point Jacobian rank and perturbation norms describing how the starting points for exact integer rounding were found; none of the exact channel proofs depend on them.
