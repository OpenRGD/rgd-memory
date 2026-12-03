# MEM-CHR-01D.4 — Constructed progressive and reflective characterization

**Finite synthetic conformance; non-normative.** [Execution head](https://github.com/OpenRGD/rgd-memory/tree/8f1b7a73a70628b64223057d4e3c127a3556bdbe); [run 47070587226](https://github.com/OpenRGD/rgd-memory/actions/runs/47070587226), job 144128672776, attempt 1. 97 distinct unit methods (22 new, 75 retained) PASS with normal and optimized Python. 480 nested block/predicate transitions checked against an independent finite-set oracle, 32 pure-eviction subsets compared to actual 01D.3. All 15 demo invariants pass. The original demonstration bytes equal the earlier 96-test run 47070356405; hardening added exact block-source binding, protected root eviction, and rejection of held demand in scoring. This is a designed example, not a population sample or measured learning improvement. [Original report](../../research/mem_chr_01d4/runs/47070587226-1/characterization.json) and [manifest](../../research/mem_chr_01d4/retention.json). Report bytes independently verified from runner logs by length, SHA-256 and exact Git blob identity.

## A — Detail and local availability

Within the same original scope, three queries (trace, outcome, joint) are determinate and a fourth (hypothesis) is intrinsically UNKNOWN in the complete supplied view. The three factors each have an eight-bit exact payload; A and B give alternative support for the trace, sharing a root. Costs of roots and metadata are not represented.

| Stage | Retained payload bits | Local determinate / 3 | Weighted loss (same initial weights) |
|---|---:|---:|---:|
| A0 original | 24 | 3 | 0 |
| A1 outcome factor cold | 24 | 1 | 9 |
| A2 warm same representation | 24 | 3 | 0 |
| A3 coarsen A | 20 | 3 | 0 |
| A4 coarsen A and B | 16 | 1 | 6 |
| A5 explicitly restore A | 20 | 3 | 0 |
| A6 shared root absent | 20 | 1 | 6 |
| A7 explicitly restore shared root | 20 | 3 | 0 |

Cold/warm retains bits, not always online query availability. A first loss of detail need not lose an answer if an alternative remains. Coarsening both alternatives loses the trace and joint query. Restoring one exact factor from the explicitly permitted supplied source recovers them. Shared-root removal eliminates both supports without reducing factor payload bits; the root's byte cost was intentionally not modeled. 16.7% and 33.3% payload reductions are properties of this illustrative block codec, not compression ratios of real Chronons or media. No actual evidence deletion or recovery.

## B — Review applicability can be lost separately from an answer

The first supplied later reflection retains a tag, a reminder and a lesson candidate, and an explicit fixture decision adopts selected weights (trace 8, joint 7, hypothesis 5; outcome unchanged at 5). Original episode and all query labels remain unchanged. When the exact A factor goes cold (B remains coarse), the review context is held; scores use explicit initial weights, not the held priority. Warming A permits local revalidation. A separate unit test shows a subtler case: B can preserve the trace answer while the exact A-dependent review context must still be held. Do not equate correctness of a present answer with validity of a particular previous interpretation.

The separate branch B4 changes the qualified scope by excluding the shared source root and trace/joint queries; the new frame contains only the outcome factor and its root, with new initial demand. Trace is ACCESS_DENIED, not false or UNKNOWN. The new view's zero weighted loss must not be interpreted as better compression or recovery of the previous scope. This is a modeled owner input; old harness objects remain, no actual authorization or erasure.

## C — A later observation, not repeated reflection, can change the modeled evidence

| Stage | Status of explanation query | Candidate disposition |
|---|---|---|
| Before review 1 | UNKNOWN | None |
| After review 1/adoption | UNKNOWN | Candidate only |
| New supplied observation D at ordinal 30 | PROVED_TRUE in new consistent synthetic model | SUPPORTED_IN_FIXTURE |
| Review 2 at ordinal 34 | PROVED_TRUE | Opposite candidate only |
| New supplied observation E at ordinal 40 | PROVED_TRUE in new consistent synthetic model | REFUTED_IN_FIXTURE for the opposite claim |

Original episode ordinal 20 and original documented reason are unchanged. The second episode at ordinal 30 has no documented reason; no later review fills that historical gap. New factors have declared disjoint required roots; this is structural in the fixture, not statistical independence or evidence of actual sensor events. The observation alone must be decisive, and combined full view consistent, to support/refute a candidate. An uninformative new observation does not validate old knowledge; a conflicting view requires recomputation, not arbitrary selection. Previous B remains coarse even as new factors are added. New scopes have explicitly reinitialized demand; no automatic transfer of review authority. All physical/history flags remain false.

## Disposition

GO offline model characterization only. Exact source/projection matching and demand-hold tests are stronger than the initial successful run. Final code uses owner-like supplied data, not authenticated owner receipts; full source is available to the reference harness, never to the local answer function. This is not a secure data decoder, erasure implementation, verified physical cause or measured RAM/compute budget. Next 01D.5 freeze separate comparative study: age-only, static dependency-aware, review-based demand and no-review under equal declared budgets; account for provenance and source/retrieval/review costs, incorrect reviews and unseen queries, independent validation. No real Oneiric generator or learning gain yet. External review and owner conformance remain HOLD.
