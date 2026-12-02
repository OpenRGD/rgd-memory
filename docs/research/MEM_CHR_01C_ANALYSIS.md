# MEM-CHR-01C — Evidence analysis

**2026-12-02 — exploratory finite synthetic study, non-normative.** Frozen protocol/engine/fixtures/expectations at [01B `ba6d217`](https://github.com/OpenRGD/rgd-memory/tree/ba6d217d90e078fb500929a22b3561193b6d2175); execution harness [`3a861cec0fc1289d7d5cbec4d76475b8f364f5b7`](https://github.com/OpenRGD/rgd-memory/tree/3a861cec0fc1289d7d5cbec4d76475b8f364f5b7); [Actions run 46857098359](https://github.com/OpenRGD/rgd-memory/actions/runs/46857098359), job 143376367136, attempt 1, Ubuntu 24.04.5 / Python 3.12.3. Study exit 0, audit exit 0, source checkout unchanged. No independent human review.

## Original evidence

[Execution manifest](../../research/mem_chr_01c/runs/46857098359-1/execution.json) · [Raw results](../../research/mem_chr_01c/runs/46857098359-1/results.json) · [Independent implementation audit](../../research/mem_chr_01c/runs/46857098359-1/audit.json) · [Workflow artifact 15590294197](https://github.com/OpenRGD/rgd-memory/actions/runs/46857098359/artifacts/15590294197).

All seven original files reconstructed byte-for-byte from the read-only runner's log chunks, with byte counts, independently recomputed SHA-256 (JavaScript implementation checked against empty/abc vectors), and uploaded Git blob identifiers checked against the runner manifest. Empty study and audit stderr. Raw result SHA-256 `db95dca66dbe0db06e73fe75b16698d8e85a23dbe386099ea1efa4f88641c495`. The uploaded ZIP is available as a separate artifact; ZIP bytes have not been independently downloaded/verified in this review. The log-derived Git files are the retained evidence. No rerun or changes to frozen inputs.

## Results

15 scenarios, 26 snapshots, 57 snapshot/query units; 285 primary method evaluations plus seven negative controls. B0: 21 true, 19 false, 12 unknown, 4 access denied, 1 inconsistent. Denied/inconsistent cases count in the agreement denominator, not as correct factual predictions.

| Method | Exact agreement | Certain | Unknown | Avoidable abstentions | False certainty | Fallbacks |
|---|---:|---:|---:|---:|---:|---:|
| B0 | 57/57 | 40 | 12 | 0 | 0 | 0 |
| B1 | 54/57 | 37 | 15 | 3 | 0 | 0 |
| B2 | 55/57 | 38 | 14 | 2 | 0 | 0 |
| B3 | 56/57 | 39 | 13 | 1 | 0 | 11 |
| B4 | 55/57 | 38 | 14 | 2 | 0 | 0 |

All seven machine-readable gates pass. No omitted possible answer, false decisive assertion, invalid support reference, unexpected denial, misclassified inconsistency or denied answer/reference disclosure in the defined result boundary. The natural-join audit reconstructs all 285 rows, component groups, scopes, sizes, counters, statuses, support refs, manual oracle labels and aggregates without importing the engine. It is the same corpus and assistant, not independent replication or scientific peer review.

### Where information is lost

| Method | Scope | Query | Returned | Full answer |
|---|---|---|---|---|
| B1 | F06/s0 | both-one | UNKNOWN | PROVED_FALSE |
| B1 | C02/allowed | both-two | UNKNOWN | PROVED_FALSE |
| B4 | C02/allowed | both-two | UNKNOWN | PROVED_FALSE |
| B2 | C02/allowed | both-two | UNKNOWN | PROVED_FALSE |
| B3 | C02/no_fallback | both-two | UNKNOWN | PROVED_FALSE |
| B4 | C02/no_fallback | both-two | UNKNOWN | PROVED_FALSE |
| B2 | C02/no_fallback | both-two | UNKNOWN | PROVED_FALSE |
| B1 | C02/no_fallback | both-two | UNKNOWN | PROVED_FALSE |

- F06 versus independent C01: exact marginals alone are insufficient for conjunctions. Joint component retention changes one B1 UNKNOWN to PROVED_FALSE in B2; no additional certainty arises on the independent control.
- C02: five feasible rows exceed the four-row cap. B2 retains exact marginals but cannot exclude the conjunction. One permitted exact fallback resolves the question; the identical no-fallback policy leaves a justified abstention. The remaining B3 mismatch is a consequence of policy/retention, not a false assertion.
- 11 B3 fallback calls, one resolves an avoidable abstention, 10 remain intrinsically UNKNOWN in the eligible view. Three UNKNOWN calls are not attempted under disabled policy. All fallback calls use the exact B0 engine by design; not independent validation or proof that retrieval is always beneficial.
- B4 agrees with B2 on all 57 units; 15 initial misses, 11 scope rebuilds, 28 subsequent allowed-query hits, 3 N/A. No comparison across repeated identical snapshots in this corpus. Cache invalidation is full view replacement, not selective invalidation or real erasure.

### Controls and temporal interpretation

N1 naive comparison of claimed time to commit cut: 1/3 wrong decisive labels (F03 before actual commit). N2 stale unversioned reuse: 3/4 wrong certainties (future expiry and later explicit withdrawal). These are constructed negative controls, not prevalence estimates. F03 uses supplied explicit negative coverage witnesses; a ledger gap alone cannot prove absence. F07 retains historical qualification during prospective expiry, only removes it on explicit withdrawal. F04 separates committed, accessible, known and used. F08, F09, F10 and F11 model supplied assertions and scope, not real receipt, physical success, identity or CAL authority. F12's zero denied result disclosure does not establish process isolation, timing-side-channel absence or legal erasure.

## Representation and cost observations

| Method | Serialized snapshot bytes summed across 26 views | Build partial visits | Query visits | Fallback full-world visits | Fallback bytes | Median query ns (descriptive) |
|---|---:|---:|---:|---:|---:|---:|
| B0 | full eligible view: 10,070 | 0 | 420 | 0 | 0 | 10265 |
| B1 | 9971 | 200 | 89 | 0 | 0 | 4526 |
| B2 | 9657 | 200 | 87 | 0 | 0 | 4076 |
| B3 | 9657 | 200 | 87 | 89 | 3923 | 13780 |
| B4 | 9657 | 200 | 87 | 0 | 0 | 4567 |

B2 represents 9,657 versus 9,971 bytes for B1 (314 fewer, 3.15% reduction on this corpus) while retaining more answer-bearing information. This is possible because grouped rows can reduce repeated per-variable metadata; it is NOT a general compression result. B0's projection size field is zero because no projection was built; its eligible-view bytes sum is 10,070, not zero storage. These are serialized per-view totals, not RAM or simultaneous cache occupancy. Work counters count different operations; common view compilation is outside method timing. B3 must charge retrieval traffic/work separately. One execution on a tiny corpus, no matched-memory/compute treatment, no statistical uncertainty interval, no robot benchmark and no real cognitive performance measured.

## Disposition

- H1 supported on its constructed finite case: B2 can recover a lost conjunction; cap still loses information.
- H2 supported only for modeled scope/cache transitions and 01B characterization tests; no actual authority/retention proof.
- H3 supported by explicit fixture chronology and negative control; not qualified physical time.
- Proceed to MEM-CHR-01D: query-relative dependency and information-loss analysis. Separate irreducible ambiguity, loss during projection, and policy-imposed inaccessibility. Extend matched-budget comparisons, dependency-minimal witnesses, selective revalidation and independent test corpora only after a new frozen protocol.
- Hold production Memory/COG integration, any changes to Core-C/D or Chronograf, and scientific/operational claims until owner review and actual access/identity/time/history conformance.

No real Chronon, anchor, Life, permission, physical milestone or private Chronograf material created or published.
