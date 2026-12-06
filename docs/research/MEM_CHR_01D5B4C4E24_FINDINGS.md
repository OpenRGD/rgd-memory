# E.2.4 — Final candidate disposition and residual work

Exact parent #26: 241d11d729d6c8db17cd7e2b234396ce01fd8a57. Public synthetic development only.

| Candidate | Unit methods normal/-O | READY | WORK_BUDGET HOLD | Complete actual chains | Actual chain READY | Max logical scratch |
|---|---:|---:|---:|---:|---:|---:|
| E22 v3 | 324 | 3976 | 184 | 202/320 | 3750 | 56448 B |
| E24 v1 | 343 | 4118 | 42 | 278/320 | 4118 | 57111 B |
| E24 v2 | 346 | 4128 | 32 | 288/320 | 4128 | 57771 B |
| E24 v3 | 349 | 4126 | 34 | 286/320 | 4126 | 57566 B |

All E24 candidates reconciled 4160 receipt/reference rows and 262
pinned E23 diagnostic comparisons; all READY state and plan references
match E1; zero unexpected HOLD. Every candidate attempts all 4160
rows on its actual chains; no post-HOLD reference probe is needed,
because all first failures are at cycle 12. No comparative scoring,
allocator, recovery, evaluation cohort or runtime promotion.
Original operational 100000 modeled work, 65536 logical scratch and
4096 unpressured persistent capacity remain unchanged.

## Selected V2

Exact execution head 8df3a525157523f73ffe6c8d36f467c7c4ca6ea9.
[Run 47644213398](https://github.com/OpenRGD/rgd-memory/actions/runs/47644213398).
346 distinct unit methods pass normal and optimized; all three jobs SUCCESS.
320 init READY, 3808 operational READY. M0/M1/M3 each 832/832 READY and
64/64 complete chains; M2/M4 each 816/832 READY and 48/64 complete chains.
32 WORK_BUDGET HOLD, 16 per reflective arm, all at cycle 12.
24 COMMIT and 8 PLAN; no scratch HOLD. Maximum READY work 99828,
maximum logical scratch 57771 B. 152/184 originally held transitions
are recovered (82.61%). All 320 actual chains reach their final cycle;
288 complete. Across the 152 recovered rows, E23 full-work less E24 V2
accepted-work: minimum 14094, maximum 27324, mean 22262.08 units.
This is a matched, conditional engineering comparison of declared
tariffs, not an estimate of speedup or cognitive effectiveness.

The fixed worst row (Life l2e7c198cf60aacc0c395e1f3a7639c94, M2, 12)
remains HOLD. Baseline full work 147156, candidate observed work 99950;
candidate full work unknown, so no claimed total savings or compliance.
The completed phase costs are PRIOR 25183, PACKET 9338, INGEST 9823,
PROPOSAL 9798, LESSON 35928, STATISTICS 3758; PLAN 6122 observed before
denial. COMMIT was not entered. Compared to E23, completed INGEST and
PROPOSAL costs decrease by 5910 and 10469; PRIOR increases by 1248.
These are phase-local observations, not the uncensored total.
The selected implementation keeps the retained deterministic gate and
current evidence qualification, checked immutable aliases/delta, exact
prior canonical slices and fixed canonical NC1 stream. No old scope,
status or authority is used as current. All prior tariff entries pinned.

V3 [run 47644652365](https://github.com/OpenRGD/rgd-memory/actions/runs/47644652365)
has 349/349 tests, 4126 READY, 34 work HOLD and 286 complete actual chains.
Support-record recipe streaming is not selected; marginal regression in
overall feasibility relative to V2. Keep the exact rejected execution
commit b5bcd597fedc4fc1e3501d77367d2011a330db1b, its tariff and evidence manifest. The final selection
commit restores the five modified active code/test blobs to exact V2
and removes the V3-only recipe module from the active tree, without
rewriting historical evidence. This is a source-identical selection,
not a new CI experiment at the final evidence head.

## Next proposed development — E.2.5

**Residual Final-Cut Work Envelope & Commit Closure.**

Use the selected V2 pinned 32 final-cycle holds as a residual diagnostic
inventory, paired with the 96 reflective cycle-12 READY and 64 active M3
controls. Characterize uncensored residual demand with the same separate,
non-accepting diagnostic boundary as E23; preserve original 100000
operational limit, no accepted diagnostic state or chain continuation.
Verify exact archived first-denial prefixes and E1 hypothetical hashes.
Determine whether remaining work is attributable to repeated boundary
materialization/hash/plan bookkeeping or irreducible support demand.
Any subsequent common algorithmic change must preserve every semantic
qualification and exact canonical state/plan/commitment binding, meter
new work and scratch, and demonstrate 4160/4160 READY and 320/320 actual
complete chains. Do not remove observer costs from policy accounting
merely to pass, discount tariffs, raise per-arm budgets, or move into
E.3 until full operational feasibility. Independent tariff coverage,
physical CPU/heap/observer cost and isolation remain uncertified.

## Evidence retention

All three ZIP files downloaded and verified locally: unique 4160 rows,
compressed/raw SHA-256, 262 comparison identities, READY state-hash
bindings and HOLD atomicity. Exact summaries and manifests committed;
full original row reports remain in the CI artifacts (90 days) and
downloaded ZIP copies, not raw Git blobs. Final selection/evidence commit
does not rerun CI; cited execution head is the exact tested source.
