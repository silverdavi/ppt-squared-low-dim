# Claim and figure ledger

## Load-bearing claim

For each local dimension \(d \in \{10, 11, 12, 13\}\), there exists an explicit rational, trace-preserving, non-unital quantum channel \(\Phi_d : M_d(\mathbb{C}) \to M_d(\mathbb{C})\) whose Choi matrix \(J(\Phi_d) = D_d / N_d\) is strictly positive definite over \(\mathbb{C}^{d^2}\) and invariant under both partial transposes, yet whose square \(\Phi_d \circ \Phi_d\) is not entanglement-breaking.
In particular, \(\Phi_{10}\) matches the local dimension \(d = 10\) of the two-channel pair in the September 2026 OpenAI preprint with a single squared trace-preserving channel, reaching the geometric floor of the \(M_{10} \to M_6 \to M_{10}\) exterior-square architecture.

Each channel is certified by a self-contained integer JSON file (`data/square10.json` through `data/square13.json`), verified from scratch in pure-stdlib big-integer Python with zero floating-point operations, and paired with standalone Lean 4.36.0 certificates (`formal/PPT2SquareD10D11D12.lean`, `formal/PPT2LowDimCounterexample.lean`, `formal/CheckAxioms.lean`).
Self-contained integer certificates for the dimension 14 single-channel square and the dimension 10 two-channel pair (`data/pair10_and_square14.json`) are included for completeness.

## What this work does not claim

- Global minimality of \(d = 10\) is not claimed. Dimensions \(4 \le d \le 9\) remain open for both single-channel squares and two-channel pairs.
- Exact lower bounds on 1,048 ordered pairs in dimensions \(5 \le d \le 9\) (`data/small_bounds.json`) are negative search results and do not prove separability.
- The Lean 4.36.0 formalization is a mixed certificate. The witness inequality over any ordered field, cone exclusion, and concrete integer sign inequalities are kernel-proved using only standard Lean axioms (`propext`, `Classical.choice`, `Quot.sound`), whereas the finite minor tables, conservative Schur eliminations, and Choi probe replays execute as Lean `#eval` checks alongside independent zero-float Python verification. The Cramer/adjugate bound, Schur/Cholesky-slack positivity bridge, Choi composition identity, and Horodecki-Shor-Ruskai equivalence remain classical mathematical bridges audited in zero-float Python and are not formalized end-to-end inside the Lean kernel.

## Figure slate (one claim per figure)

1. `figures/fig1_dimension_ladder.{pdf,png}`: Single-channel trace-preserving \(\mathrm{PPT}^2\) counterexamples descend from dimension 21 to dimension 10, with exact witness bit margins of +53 to +89 bits above the 220-bit complex block-positivity threshold.
   - Panel **a**: Dimension status ladder from \(d = 2\) to \(d = 21\) (proved \(d = 2, 3\), open \(d = 4\) to \(9\), two-channel pair at \(d = 10\), single-channel squares at \(d = 21, 16, 14, 13, 12, 11, 10\)).
   - Panel **b**: Exact witness separation \(\lfloor \log_2(Q/P) \rfloor\) versus the 220-bit block-positivity limit across \(d = 10, 11, 12, 13, 14\) squares and the \(d = 10\) pair.
2. `figures/fig2_pencil_deformation.{pdf,png}`: Deforming the \(6 \times 4\) pencil on the 36-equation IPT variety produces shared-block symmetry at \(s = 4, 5, 6\) and eliminates the middle subspace at \(d = 10\).
   - Panel **a**: Coordinate-space decomposition \(\mathbb{C}^d = O \oplus S \oplus M_{\mathrm{mid}}\) and Jacobian rank with remaining degrees of freedom (35 dof at \(d = 12\), 32 dof at \(d = 11, 10\)) for \(d = 13, 12, 11, 10\).
   - Panel **b**: Exact integer certificate bit-length profiles (Cholesky shift, normalizer \(N\), minimum Schur pivot) and JSON size drop when \(M_{\mathrm{mid}} = \emptyset\) at \(d = 10\).
