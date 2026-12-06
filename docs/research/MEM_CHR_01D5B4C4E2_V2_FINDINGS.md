# E.2 — V2 acceptance and residual blockers

Exact execution head: 549931c21046ae30890545b2457b0301580d97a3.
[Run 47632368105](https://github.com/OpenRGD/rgd-memory/actions/runs/47632368105).
All three jobs SUCCESS; this is test/audit execution success, not operational
feasibility acceptance.

| Evidence | V1 | V2 |
|---|---:|---:|
| Independent reference-prior rows reconciled | 4160 | 4160 |
| Retained E.1 hashes verified | 4160 | 4160 |
| READY initialization rows | 0 | 320 |
| READY operational steps | 0 | 0 |
| WORK_BUDGET HOLD | 4160 | 3840 |
| Unexpected HOLD | 0 | 0 |

All 320 READY state and plan hashes match E.1; initialized states require
74617–78770 modeled work units. V2 cache events: 7546 hits, 5968 stored
misses and 1599 failed (interrupted) attempts. These are aggregate events,
not independent samples or evidence of cognitive improvement. Maximum
logical scratch 36274 B; unchanged limits. All 3840 operational rows remain
HOLD: INGEST 1220, PRIOR 1022, LESSON 671, PACKET 424, PROPOSAL 334,
STATISTICS 169. No comparative scoring, actual candidate trajectory, or
held-out evaluation.

The original ZIPs, entry SHA-256, raw gzip digests and distinct inventories
were checked outside the runner. Exact summaries and manifests are retained
in Git. Raw ZIPs are in Actions artifacts (90-day retention), not durable
raw Git blobs. No retroactive modification of original evidence.

## Next candidate (proposed)

E.2.1 — Validated Envelope Reuse & Canonicalization Deduplication.
Profile repeated UP1/SC1/ML1 envelope opening, parsing, state validation,
support qualification and canonicalization. Carry a bounded internal
validated representation and exact immutable byte binding only within one
transition. Account for validation, reuse, mutations/copies, invalidation,
serialization and scratch; no free validation token, authority promotion,
digest-only identity or cross-transition cache. Preserve state/plan bytes,
verify the same fixed public inventory, retain every HOLD; no per-arm budget
increase or tariff discount. Require actual operational READY evidence
before declaring E.2 feasible, and independently review tariff coverage and
isolation in E.5. E.3 remains HOLD until the E.2 blocker is resolved.
