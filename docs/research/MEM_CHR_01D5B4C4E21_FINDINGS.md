# E.2.1 — Final disposition (development only)

All three candidate runs used the same public 4160-row inventory, retained
E1 reference hashes, 100000 modeled work, 65536 logical scratch, and 4096
unpressured persistent byte ceiling. All earlier tariff entries preserved.
No comparative scoring, protected evaluation, allocation or recovery.

| Candidate | Unit methods normal/-O | READY init | READY steps (including independent probes) | READY all | HOLD work | Complete actual chains |
|---|---:|---:|---:|---:|---:|---:|
| E2 v2 | 295 | 320 | 0 | 320 | 3840 | 0 |
| E21 v1 | 308 | 320 | 3396 | 3716 | 444 | 192 |
| E21 v2 | 313 | 320 | 3579 | 3899 | 261 | 198 |
| E21 v3 | 316 | 320 | 3436 | 3756 | 404 | 192 |

All E21 READY outputs and plans match E1 exactly; every row reconciled;
zero unexpected HOLD. V2 is selected for continuation, not accepted as
operationally complete. V3 is a retained negative engineering result:
its finite token emitter, extra part/lookup costs and deferred composition
did not jointly improve modeled feasibility. Do not select only on control
cost or unit-test count; no claim about measured CPU speed. V3 code and tests
are reproducible at exact commit 8f53691e5097b00b00063d2dbe7baffea236ffde; no historical rewrite.

## Selected v2

Execution head dec251aa1c752dfdcd567b70ea71cae4104066f7, [run 47636307079](https://github.com/OpenRGD/rgd-memory/actions/runs/47636307079).
313 distinct methods pass in both modes. All 4160 receipts/reference
hashes reconciled; 320 init, 3579 independent operational READY rows;
3662 actual chain attempts, 3540 accepted actual chain rows,
498 independent probes after first chain HOLD, 198/320 complete chains.
M0/M1/M3 each 832/832 READY and 64/64 chains; M2 700/832 READY,
M4 703/832 READY, each 3/64 complete chains. 132 and 129 WORK_BUDGET HOLD
respectively. Maximum READY work 99999, max scratch 52814 B.
Every accepted state and plan identical to E1. No scratch HOLD.

V3 result [run 47636954921](https://github.com/OpenRGD/rgd-memory/actions/runs/47636954921):
316/316 tests normal/-O; 4160 rows reconciled, 3756 READY, 404 work HOLD,
192 complete chains. Original artifact, both entries and decompressed
digest/inventory independently checked in local container. Summary and
manifest retained in Git; complete ZIP/detail only in 90-day Actions
artifact and local downloaded copy. V1 and V2 likewise retained.
The final selection commit restores the five active code/test files to
the exact v2 blobs and removes the v3-only emitter from the active tree;
the v3 commit, tariff table, report and artifact reference remain. No CI
rerun is needed to duplicate the identical active source experiment;
the cited CI applies to the exact execution head, not a fresh final-head run.

## Proposed next increment — E.2.2

Resolved Lesson Metadata & Support Commitment Reuse. Avoid repeated
resolution/shape checks for unchanged immutable lesson descriptors.
Requalify exact local scope, eligibility, roots, traces and terminal
status on every current context. Only reuse a pure commitment digest
when all bound input values and exact canonical content are verified
equal; never reuse an old evidence status, authority or digest-only
identity. Charge lookup, equality, storage, recomputation and invalidation
in the same ledger. Characterize hold concentration by review cut
(especially 4 and 12), retain full public matrix and actual chain
inventory; no per-arm budget uplift, no tariff reduction, no score.
Require all 320 actual chains complete before E.3. Independent tariff,
heap, observer and OS/isolation review remains HOLD for E.5.
