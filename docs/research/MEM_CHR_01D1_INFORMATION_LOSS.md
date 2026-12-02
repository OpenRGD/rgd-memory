# MEM-CHR-01D.1 — Information loss, sufficiency and memory deterioration

**Research candidate / non-normative / synthetic-only.** Builds on [01C evidence analysis](MEM_CHR_01C_ANALYSIS.md) at commit 3f4ae16ae869e6dfed5393acaf8556bd5274557a. No change to frozen 01B or original 01C evidence. No physical Chronon, evidence deletion, authority or production policy. The definitions and elementary proofs below are an original project reconciliation, not a novelty or physical-theory claim.

## 1. Scope and answer semantics

Fix a finite universe U of modeled possibilities, a query family Q and a qualified scope S (principal, permitted query, evidence validity/revision, historical cut and access). Let W(S) be the worlds compatible with the eligible constraints in that scope. For a permitted deterministic query q: U -> Y, let A_q(W) = {q(w): w in W}. The exact answer is an image set, not a probability distribution or an oracle of physical reality.

Empty W means INCONSISTENT_INPUT, not a proof by vacuity. Access denial is a policy outcome outside this image algebra; a denied query is never evaluated or answered. A nonempty image with one value is determinate conditional on the supplied qualified model. More values mean indeterminacy. For Boolean queries these are the two proved labels and UNKNOWN used in 01B. Unknown or absent coverage is not negative evidence. Query identity, predicate meaning, units and scope must be fixed for comparison.

Separate four questions:
- what is represented in the source;
- what is accessible and qualified under S;
- what the derived projection preserves;
- whether the query is sufficiently determined.

In particular, uncertainty already present in the full eligible history is scope-relative (not necessarily permanently irreducible). It is not necessarily a failure of Memory.

## 2. Proposition P1 — sound relaxation and loss

Suppose W is nonempty and a lossy representation describes an overapproximation V with W subseteq V subseteq U. Then for any q, A_q(W) subseteq A_q(V): each witness in W is still a witness in V. If A_q(V) is a singleton, it equals A_q(W). Thus a sound relaxation cannot create an opposite or false certainty relative to a consistent reference. It can only preserve a justified answer or introduce additional possible answers. This proof assumes the predicate and eligible scope do not change.

An arbitrary summary, learned embedding, corrupted record or unqualified decoder is not guaranteed to be an overapproximation. A hash, similarity score or age cannot prove the premise. An approximation that turns an inconsistent input into a nonempty answer loses a distinct status and must not be certified by the nonempty-world proposition.

For W subseteq V subseteq Z, the answer images are nested. The nonnegative width difference |A_q(V)| - |A_q(W)| is additive along this chain, without a probability assumption. For Boolean queries, a certain-to-unknown transition can occur at most once along a monotone weakening chain. Relevance changes, new evidence, revised predicates, changes of scope and actual retrieval can break nesting: do not infer monotonicity solely from elapsed time.

## 3. Proposition P2 — query-relative sufficiency and representation lower bound

Let X be a finite collection of eligible input states (not necessarily individual worlds). For a finite query family Q define its answer signature sigma(x) = (A_q(W_x)) for each q in Q, including the empty/inconsistent case. Compare only authorized scopes with the same query semantics; do not encode denied queries through the signature.

A deterministic representation P admits an exact decoder for Q iff P(x)=P(y) implies sigma(x)=sigma(y).
Necessity: a decoder receiving the same representation must return the same answer signature. Sufficiency: define the decoder on each realized representation by the unique signature on its fiber. This is a set-theoretic existence result, not an efficient algorithm, authority or proof of byte-level integrity.

The coarsest answer-bearing partition is equality of signatures. If there are m distinct signatures among X, a fixed-length binary encoding with no external information needs at least ceil(log2(m)) bits to distinguish them; a code indexing the classes attains this combinatorial bound. It excludes provenance, authorization, representation metadata, query dictionaries and executable decoding costs. It is not a storage benchmark or a universal lower bound on RGD-Memory bytes.

If Q contains every singleton-membership test q_u(w) = [w=u], the possibility of a true answer for each q_u recovers W exactly (empty W is distinct). Therefore exact answers to all these future queries force an injective representation of the modeled world sets. If all 2^|U| sets are possible, the fixed-length answer-bearing bound is |U| bits. Universal sufficiency for arbitrary future queries cannot in general be obtained by a strictly coarser partition. This says nothing about compression of raw sensor data beyond the chosen model.

### Counterexample C1 — same marginals, different joint answers

For U = {(0,0),(0,1),(1,0),(1,1)}, W = {(0,1),(1,0)} and V = U have identical per-coordinate marginals. The query x=1 AND y=1 is impossible in W and possible but not certain in V. Exact marginal retention is sufficient for the two unary membership queries but not for their conjunction. The relation, not higher precision of either coordinate, is what was lost.

Opaque identifiers and content digests can distinguish origins but do not by themselves yield the absent relation. A decoder allowed to dereference external evidence has a different information and cost budget.

## 4. Proposition P3 — weakening evidence versus revalidation

For fixed U, fixed meanings and qualified constraint sets C_e, W(E) = intersection of C_e for e in eligible E (empty E yields U). If E' is a subset of E and nothing else changes, W(E) subseteq W(E'). With both reference sets nonempty, P1 applies. Withdrawal may remove a contradiction from an inconsistent set; never describe that as a transition from proven truth. New evidence or replacement of a calibration, interpretation or model can narrow or change the admissible set in incomparable ways.

Present answer sufficiency is not sufficient for future evidence withdrawal. Consider U={0,1}; evidence slot A restricts x to 1 in both histories. Slot B is unconstraining in history X but independently restricts x to 1 in history Y. Both currently imply W={1}, even for all world queries. Withdraw A: X becomes {0,1}; Y remains {1}. Any cache retaining only the old exact answer signature cannot derive the correct new answer for both without dependencies or authorized reconstruction. Treat this as a constructive counterexample, not a universal minimal-dependency algorithm.

Future sufficiency depends on the admitted update/query family as well as today's query family. For a finite family of modeled future transformations T, an extended signature can collect answers for each applicable (transformation, query). Include applicability explicitly; never treat an unauthorized or undefined transformation as a successful answer. 01D.2 will study dependency-minimal witnesses and selective revalidation.

## 5. Query-relative metrics (not a single memory score)

On the finite set of eligible, consistent Boolean query units with a certain full answer, let L be the count of units rendered UNKNOWN by a sound projection, and D the count of such reference-certain units. L/D (only when D>0) is a loss-of-determinacy rate on that family. The reference UNKNOWN count is reported separately. For non-Boolean predicates use image-set enlargement with declared domains. Compare weights only if predeclared; weighted loss uses nonnegative weights on eligible query units, with the denominator fixed to the reference-certain family. Do not mix changing denominators or infer probabilities of truth from set cardinality.

False certainty, omitted possible answers, inconsistency misclassification and denied disclosure remain independent failure gates, never traded away by an average. Bytes, retrieval/rebuild work, access and uncertainty are separate dimensions. No Shannon entropy claim is made without a probability law. Neither a hash difference nor information loss establishes physical heat or thermodynamic entropy.

Re-expression of the immutable 01C counts (not a rerun or new measurement):
| Method | Reference-certain query units D | Avoidable abstentions L | L/D |
|---|---:|---:|---:|
| B1 | 40 | 3 | 7.5% |
| B2 | 40 | 2 | 5.0% |
| B3 | 40 | 1 | 2.5% |
| B4 | 40 | 2 | 5.0% |

B0 had 12 UNKNOWN, 4 denied, 1 inconsistent in 57 units. B3 recovered one of its two projection-induced opportunities; its remaining avoidable abstention has fallback disabled, not an access-denied query. Ten attempted exact fallbacks remained UNKNOWN relative to the eligible evidence. These small constructed cases are not estimates of real-life frequencies. Equal query agreement does not imply equal proof/retention capability.

## 6. Deterioration: distinguish mechanisms, not one clock-driven erase rule

Public contract anchors: [Agent Memory v0.1](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/contracts/agent/v0.1.0/contracts/03_CHRONON_MEMORY_CONTRACT.md) treats forgetting as projection/policy lifecycle, not automatic destruction of historical Chronons; legal erasure is unresolved. [Core-D privacy review](https://github.com/OpenRGD/openrgd/blob/7b15fda5c825f9359ce0045377ec38364de19efb/contracts/temporal-memory/v0.1.0/PRIVACY_AND_THREATS.md) separates availability reports from proof of erasure. [Historical Physics README](https://github.com/RGD-Physics/kernel/blob/265d79839fc3f86b4290f65597be38d40e86d97d/README.md) distinguishes immutable envelope and payload encodings, but does not define an aging/transmutation lifecycle. Historical [thermodynamics implementation](https://github.com/RGD-Physics/kernel/blob/265d79839fc3f86b4290f65597be38d40e86d97d/src/rgd_physics/laws/thermodynamics.py) uses a hash-difference heuristic; it is not evidence of physical entropy, memory degradation or erasure.

The following are proposed independent research axes, not shared wire records or accepted policy:
| Mechanism | What changes | Epistemic consequence / owner |
|---|---|---|
| Salience decay | Ranking weight or attention priority | Can leave W and answer signature unchanged. Never change truth/authorization by age. Memory/Attention. |
| Lossless encoding or tier movement | Storage/latency | Same qualified bytes if recoverable; access still rechecked. Storage/Vault owner. |
| Lossy derived consolidation | Query-bearing projection | May enlarge answers if sound, record scope/loss and source lineage. Memory. |
| Qualification expiry or withdrawal | Current eligible constraints | Scope-specific revalidation, not a rewrite of the past. Source/Chronograf/other authority. |
| Lawful retention/erasure | Availability of original or derived data | May make prior conclusions unrecoverable; owner-controlled invalidation across derivatives and backups. Vault/History/governance. |

One optional ranking-only example is exponential half-life r(t)=r0*2^(-age/half_life), under a qualified nonnegative age and positive duration. This is a hypothetical scheduling parameter, not a truth-decay function, retention schedule or established universal policy. No actual default half-life is selected. Hard gates (current access, required evidence, authorized preservation/erasure) are not ranking scores.

A candidate progressive flow may keep detailed originals, create verified derived representations, reduce their storage/attention priority, and eventually expire authorized source material. The last step is irreversible information loss if no lawful equivalent retained source remains. Never overwrite the original Chronon in place, substitute a digest for deleted content, retain forbidden derivatives, or claim a tombstone proves erasure. Whether a minimal historical marker can be retained is a separate lawful owner decision. Memory can evict/rebuild its own projections under policy, not independently dispose of canonical History or original Vault records. Missing evidence may make reconstruction impossible.

Aion isotope widths/semantics are alternative encodings, not a proven nested hierarchy of information. A smaller isotope is not necessarily a projection of a larger one. No truncation, automatic isotopic degradation or HyperAion reinterpretation is specified here. Any future candidate conversion needs explicit typed semantics, exact provenance, a query/loss model, codec compatibility, and owner review. Retain the original commitment without claiming the original bytes still exist.

## 7. Acceptance and next work

Executable finite conformance checks in 01D.1 use a separately declared four-world universe. They enumerate subsets and Boolean predicates, verify inclusion/chain/refinement properties, demonstrate marginal and withdrawal collisions, characterize answer-signature partitions and recompute prior 01C counts without executing the frozen engine. They are bounded checks of elementary arguments, not a formal proof assistant, statistical experiment, physical test or independent scientific peer review.

Do not implement a production decay clock, erasure service, new normative lifecycle, embedding model or History writer. Next: 01D.2 dependency-minimal witness and revision-sensitive sufficiency analysis; then retrieval value and matched-budget tests. The historical deterioration concept remains subject to further source recovery and operator/owner decisions.
