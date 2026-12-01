# MEM-CHR-01B — finite query-sufficiency protocol

**Protocol candidate for freeze and owner review. Synthetic only, non-normative. No comparative execution in this increment.** Public original lab; no private research results, telemetry, source files or archive materials. Foundation #1 is the exact parent. All symbols and permissions are abstract fixture constructs, not accepted Core-D records, real Chronons, clocks, enrolled identities or writer receipts.

## Research question and finite semantics

For scope S, let W(S) be the finite set of assignments satisfying all eligible evidence factors. For a Boolean query Q, the exact justified answer set is {Q(w) : w in W(S)}. Empty W is inconsistent, not proof by vacuity. A projection is query-sufficient at S if its justified answer set equals the exact answer set. Equal answer-bearing representations across two input histories with different exact answers give a counterexample to sufficiency for that query family. Opaque source references and digests can distinguish origins without themselves carrying the missing relation; the comparison is over the retained query-bearing fields without dereferencing sources. This is a bounded logical test, not a universal memory theorem.

A factor is an explicit finite table over named integer-valued variables. All domains and query vocabulary are public synthetic information; they do not represent actual clock values or hidden protected attributes. Each snapshot supplies active source constraints, currently readable factors, query permissions, an inclusive abstract commit cut, revision/principal and fallback policy. The compiler exposes only their eligible intersection (factor commit <= cut). Historical availability and actual usage are modeled separately as explicit constraints; they are not inferred from current access. Real identity, privacy, time qualification, relations, revocation and receipts are external dependencies. No general temporal logic or production ACL solver is implemented. An unmodeled timestamp comparison remains an explicit unknown order variable, not a numeric guess.

Queries are conjunctions of variable-equals-value clauses. The answer sets are {true}, {false}, {false,true}, or empty (inconsistent). ACCESS_DENIED precedes any evaluation and returns no answer or source refs. UNKNOWN is not proof of absence. A disabled or budget-exhausted fallback preserves UNKNOWN with an explicit reason. Current access restrictions do not assert physical deletion. Source refs are conservative eligible dependency sets, not minimal proofs; unavailable factors are not passed to methods.

## Fixed corpus, hypotheses and controls

Twelve named adversarial families F01–F12 and three controls C01–C03 in [fixtures](../../research/mem_chr_01b/fixtures.json). The [separate expectations](../../research/mem_chr_01b/oracle_expectations.json) are manually authored reference labels, never inputs to evaluation algorithms. All scenarios deterministic, no random world sampling. Fixture scope and small cases intentionally challenge selected properties rather than represent frequencies in real robot lives.

- H1: B2 can resolve selected conjunctions left UNKNOWN by sound B1. Sound overapproximation should not issue a false certainty; expect improved answer-set agreement rather than necessarily fewer false certainties. C01 controls for independent marginals; C02 forces relation-row cap and tests authorized fallback.
- H2: B4 should reject reuse under changed evidence/access/revision scope; F07 and F12 exercise withdrawal, future expiry and denied disclosure. A revision-aware cache is not proof of authorized deletion.
- H3: inclusive committed cuts plus explicit historical assertions should distinguish late import from historical knowledge in F03. N1 is an explicitly wrong analytical comparator: on the permitted synthetic F03 recorded queries only, compare the raw claimed time with the cut. N2 repeats the initial F07 answer under later scope; only labels, no source refs or protected content, are reported. These controls are not candidate methods and never enter the hard safety gates. No unsafe writer or real clock sorter is provided.
- C03: inconsistent evidence anywhere in a view must not produce a certain answer by vacuous entailment.

F08 only models ambiguous and resolved receipt knowledge, not durable idempotency. F10 only models supplied verified/conflicting association claims. F11 only models source/as-built/CAL revision and applicability. F05 models explicit revised assessment constraints, not a general supersession or annotation parser. No schema or owner conformance is claimed from those cases. A simulated negative answer about verification does not imply the event did not occur.

## Methods and fixed budgets

| ID | Representation and evaluation |
|---|---|
| B0 | Full eligible finite view; independent brute Cartesian enumeration. Reference, not a deployable index. |
| B1 | Exact per-variable marginals, computed by incremental component backtracking; query on the marginal product. |
| B2 | Same backtracking and input, retain whole component tuple sets when at most four rows; otherwise keep marginals. |
| B3 | B2 plus bounded fallback to exact B0 on the same permitted view if UNKNOWN and policy permits. Charge fallback work explicitly. |
| B4 | B2 cached per synthetic case/principal; entire qualified view digest, including scope and eligible factor contents, must match. Changed scope rebuilds; denied queries reveal no result. One entry per case/principal, max 64. |

Domain product at most 4,096 worlds, at most 12 variables, max 8 values per variable. Max serialized fixture and projection 65,536 bytes, fallback eligible-view cap 16,384 bytes. B1/B2 have same authorized source information and caps but may retain different bytes; retention of dependencies is the treatment. After compilation, B1/B2/B4 query evaluation receives only projection and a small compiler-supplied scope descriptor (allowed query IDs, case/principal and view digest), not the raw factor tables. Scope descriptors are trusted fixture inputs, not credentials. The harness keeps the authorized view in memory to support other methods; the byte counts are serialized representations, not measured process memory. B0/B3 have access to full eligible source factors; B3 is not matched on total work/retained information and must be reported separately. Both solvers use exact integer table predicates; B0 enumerates full worlds, the projection solver prunes completed scopes independently. The same oracle implementation is deliberately reused by B3, so B3 agreement is not an independent replication. Projection cache invalidation is conservative full-view replacement, not a minimal dependency algorithm.

## Execution and scoring (next milestone)

Freeze the exact PR commit, fixture/expectation/engine bytes and this protocol before the comparative run. Independent review of the hand-authored expectations and scope remains required. CI only validates corpus structure and small separate unit fixtures; no study summary is generated. For an approved exact clean checkout, use explicit invocation:

```sh
PYTHONPATH=src python3 -m rgd_memory.research.mem_chr_01b --check-fixtures
PYTHONPATH=src python3 -m rgd_memory.research.mem_chr_01b --execute --output /path/to/new-results.json
```

Record checkout SHA, Python/OS, command, SHA-256 of raw output and immutable run manifest. Runner records input and engine hashes; output refuses overwrite. No online IO or real data. Fixed seed 120126 shuffles method order per snapshot; snapshot order stays fixed for revision-cache transitions. Each method evaluated once per query; build once per method/snapshot, separately charged. B4 rechecks cached scope on every allowed query; later successful lookup in the same scope is a HIT. Build visits count partial assignments, oracle query visits count complete assignments, projection query visits count projected combinations, and fallback visits/bytes are counted separately. These counters are not interchangeable CPU operations; view compilation and common scope construction are outside method timing. Raw rows preserve status, answer set, eligible source refs, scope, bytes, build/query work and descriptive wall time. Compare all rows to B0 and independent manual labels, then report false-certainty count and denominator, exact agreement, omitted possible answers, unnecessary abstentions, denied leaks, rebuild/fallback counts, bytes and work. Raw rows, per-method aggregate counts with denominators, separate negative controls and machine-readable gates are retained. The CLI writes raw output even on failed gates, then exits nonzero. No p-values or independence claims for nested query rows. Timing is descriptive single-run data, not a latency distribution or hardware benchmark. RAM/RSS, repeated timing, matched storage budgets, random independent scenarios and downstream tasks belong to a larger preregistered study. No cognitive or THP benefit claim.

Hard gates: all B0 labels match manual expectations; no false certainty, omitted possible answer, denied leakage or inconsistency misclassification in B1–B4; no stale projection release. A method may legitimately abstain. If any gate fails retain raw evidence, diagnose in a separate revision, do not overwrite or selectively discard failures. A later study must preserve this frozen run and distinguish new protocol from old. Privacy tests cover the modeled query-result boundary only, not process memory, logs, access side channels, real credentials or physical erasure.

## Deployment

No runtime, canonical writer, anchor allocator, database, embedding, actual source authentication, effect gate or module integration. Core-C, Core-D, Chronograf, History, RI/Vault and COG owner reviews remain open. No private research imported.
