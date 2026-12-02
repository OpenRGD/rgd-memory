# MEM-CHR-01D.3 — Reflective information value: characterization

**Constructed finite example, synthetic only, non-normative.** [Execution head](https://github.com/OpenRGD/rgd-memory/tree/4bfc0aa75dd7f2d015e3d5df6252f962275e76fe); [run 46968646733](https://github.com/OpenRGD/rgd-memory/actions/runs/46968646733), job 143776693922, attempt 1. 75 distinct test methods (20 new, 55 retained) PASS in normal and optimized Python. Independent direct set oracle on small deterministic withdrawal subsets; no new cognitive experiment, real-time measurement or 01B comparative rerun. [Original characterization](../../research/mem_chr_01d3/runs/46968646733-1/characterization.json) and [manifest](../../research/mem_chr_01d3/retention.json). Original runner bytes verified through ordered log chunks, separate SHA-256 and exact Git blob identity.

## Constructed mechanism

The catalog has 8 possible worlds and three eligible factors. Two factors A and B have a shared required root raw@1 and support the recorded input condition; C depends on sensor@1 and supports an outcome. The joint query needs both conditions. A fourth query (candidate explanation) is UNKNOWN even with the complete view. Neither the source factor masks nor query semantics change during the demonstration. The supplied episode records action, outcome and original documented reason, not the physical causal mechanism.

The source ordinals are raw=1, sensor=20; episode=20; review 1 at 24, separate fixture decision at 25; review 2 at 28, separate decision at 29. All three weight policies evaluated at the same ordinal 32, with 4-step half-life and initial salience 2 for both. These are abstract fixture ordinals, not measured physical time.

| Policy | Trace weight | Outcome weight | Joint weight | Hypothesis weight | Marginal loss raw | Marginal loss sensor | Index raw | Index sensor |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Initial | 2 | 5 | 0 | 0 | 2 | 5 | 129/64 | 21/4 |
| Review 1 adopted | 8 | 5 | 4 | 3 | 12 | 9 | 769/64 | 37/4 |
| Review 2 adopted | 4 | 5 | 7 | 5 | 11 | 12 | 705/64 | 49/4 |

The old dependency outranks the newer one after the first adoption, and the ordering changes again after the second. Its salience remains 1/64 throughout; the newer dependency's salience stays 1/4. The priority revisions do not increase evidence or reset capture age. The candidate explanation remains UNKNOWN in every full view, regardless of increased query weight. In the hypothetical locally absent raw view, trace and joint remain UNKNOWN at all stages; outcome remains PROVED_TRUE. These are exact conditional labels, not physical proofs.

## Expected restoration

For the same local absence set {raw@1}, the deliberately chosen retrieval scenario distribution is 1/2 full restoration, 1/2 no restoration; attempt cost 4 in declared common utility units.

| Policy | Current weighted loss | Expected residual loss | Expected restored value | Net value |
|---|---:|---:|---:|---:|
| Initial | 2 | 1 | 1 | -3 |
| Review 1 adopted | 12 | 6 | 6 | +2 |
| Review 2 adopted | 11 | 11/2 | 11/2 | +3/2 |

The same hypothetical attempt can become worthwhile because the demand changes, not because the probability of recovering data or the probability of physical truth has changed. No source was fetched, no outcome sampled, and no new certainty acquired. Scenario probabilities, weights, half-life and costs are constructed, not fitted from 01C or measured on a robot. A negative net is not a permanent ban on retrieval; mandatory obligations remain independent.

## Acceptance and limitations

All four demo invariant checks true: original episode unchanged, reference labels unchanged, locally absent labels unchanged, candidate explanation still UNKNOWN. Tests also cover contradictory input, weighted monotonicity, redundancy and complementarity, exact probability normalization, out-of-scope recovery, mandatory-preservation flags, stale/replayed decisions, immutable prior review lineage, absent shared roots and prior adopted dependencies.

The synthetic inputs are trusted, the review artifacts are supplied rather than generated, the decision is a fixture policy choice, and all comparisons assume one fixed catalog and fixed demand per evaluation. Catalog is not an authenticated view; its pure withdrawal scenarios do not model actual scope changes or physical erasure. Adoption rechecks supplied readable lineage and prior dependencies, not an actual owner verifier. Age parameters are supplied externally; no real restamping guard, clock or scheduler is claimed. No learned retention strategy, general optimum, empirical information gain or autonomous self-reflection demonstrated. The next controlled comparison must test erroneous/redundant reviews, unseen future queries, review costs and independent observations, with matched budgets. Existing frozen evidence, owner contracts and runtime remain unchanged.
