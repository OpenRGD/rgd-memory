# MEM-CHR-01D.2 — Characterization and evidence analysis

**Finite synthetic conformance, non-normative.** Source [01D.2 execution head](https://github.com/OpenRGD/rgd-memory/tree/3adba22c5b94e78c41e1d164b6865596ed1b3dfc); [run 46958878215](https://github.com/OpenRGD/rgd-memory/actions/runs/46958878215), job 143740879280, attempt 1. Normal and optimized Python: 55 distinct test methods (12 new, 43 retained) PASS. The exhaustive test covers 4,096 combinations of three-world constraints and Boolean predicates, with 32,768 withdrawal checks including explicit recomputation requests for inconsistent baselines. These are exhaustive finite logical cases, not statistical samples or performance measurements.

## Reused corpus

[Original report](../../research/mem_chr_01d2/runs/46958878215-1/characterization.json) was reconstructed from ordered original runner log chunks and independently verified by length, SHA-256 and exact Git blob identity. [Retention manifest](../../research/mem_chr_01d2/retention.json). The original frozen 01B engine was **not run**. Fixture and retained 01C B0 results are byte-pinned; the new compiler and solver reconstruct all 57 labels and compare pure-withdrawal predictions against direct set intersection.

| Measure | Count |
|---|---:|
| Query units | 57 |
| Certain in full eligible view | 40 (21 true, 19 false) |
| UNKNOWN in full eligible view | 12 |
| Access denied before evaluation | 4 |
| Inconsistent input | 1 |
| Minimal factor witnesses / dependency bundles for the 40 certain units | 40 / 40 |
| Units with more than one minimal bundle | 0 |
| Units with empty witness | 2 |
| Certain units with a single-reference loss cut | 38 |
| Minimal loss cuts | 38 |
| Pure-withdrawal comparisons on consistent permitted scopes | 142 |
| Withdrawal subsets losing a previously certain answer | 57 (across scopes, not distinct observations) |
| Minimal conflict cores | 1 |

No mismatch. The 2 empty witnesses are F11/cal/historical-cal, F11/mutation/historical-cal. Their answer is already determined by the synthetic universe; no evidence citation or physical truth is inferred. The remaining 38 have one singleton sufficient factor and a one-reference loss cut. This is a property of the constructed 01B corpus, which intentionally did not model provenance alternatives or common roots, not an estimate of real memory fragility. The 142 checks include certain and UNKNOWN baselines but exclude inconsistent baseline recomputation and denied queries; the original report preserves all per-query families. The 57 modeled loss subsets are not 57 distinct lost questions or probabilities.

## New structural counterexamples

The additional unit fixtures distinguish joint support {A,B} versus alternative {C} (minimal cuts {A,C} and {B,C}); two individually sufficient factors with a shared required source S (minimal dependency cuts {S} and {A,B}); and two distinct supplied roots (two-reference cuts only, not a statistical independence proof). All shared-root withdrawal subsets checked against direct recomputation. Inconsistent input returns separate conflict cores and requires recomputation, not a truth witness. A scope, query, revision or constraint change cannot reuse the old withdrawal analysis.

## Consequence for adaptive deterioration

Minimizing a single proof is not the same as maximizing retention robustness. Retaining only one minimum-cardinality support can destroy resilience to subsequent evidence withdrawal, even when today's answers are identical. A future selection policy needs to preserve enough alternative supports and their actual shared dependencies, subject to owner-controlled access and mandatory retention/erasure constraints. The smallest hitting set is a diagnostic of logical vulnerability; it is not deletion permission or a physical risk estimate. Use 01D.3 for information value and adaptive decay; no universal weight or half-life selected. The finite solver's exponential enumeration is bounded, not an implementation to scale to a whole Life. External scientific review and actual time/evidence/History authorization remain HOLD.
