# C.4D — Verified negative-control redesign findings

**Offline mechanism / retrospective shadow acceptance only.**
Execution head `3a0002e22f6713c4069c32f28f500b59df8f67fb`.
[Run 47521120757](https://github.com/OpenRGD/rgd-memory/actions/runs/47521120757)
SUCCESS; 265 distinct unit methods normal and -O PASS (15 new).
NC1 introduces no additional persistent state. MC1, ML1 and SC1 bytes
and prior reports are unchanged.

## Finite mechanism

All 64 presence/increment vectors over three unary topics with
increments 0/2/4/6 were examined. Among the 63 nonempty vectors,
42 support a nonidentity permutation, 12 have equal multiple
increments and 9 are singletons. Fixed sham separates aligned and
zero-increment candidate vectors for 63/63 nonempty vectors.
Permutations preserve supported target set and increment multiset.
No evidence is reassigned. These are arithmetic properties, not
estimated frequencies or effects.

## Archive-only shadow

12,480 primary states reaudited, 2,880 diagnostic source rows
reconciled, 4,992 reflective accepted states and 1,152 scheduled
opportunities retained. Exact SC1 hashes and bases verified;
576 matched M2/M4 own-input scheduled contexts agree in candidate
increment maps. Each arm has 576 opportunities and 60 historically
adopted prefit proposals (80 assignments), all 60 sham-separable
at the prefit candidate-vector level.

| Level (per reflective arm) | Scheduled | Adopted | Singleton | Equal increments | Permutable | Sham distinct |
|---|---:|---:|---:|---:|---:|---:|
| Low | 192 | 0 | 0 | 0 | 0 | 0 |
| Medium | 192 | 30 | 20 | 10 | 0 | 30 |
| High | 192 | 30 | 20 | 10 | 0 | 30 |
| Total | 576 | 60 | 40 | 20 | 0 | 60 |

The original M4 absolute-weight rotation had four nontrivial
cases (C.3); the isolated positive increments have none in these
historical witnesses. Sum of aligned-to-sham L1 distances is
160 per reflective arm; permutation L1 is zero. All 516 null
opportunities per arm remain included. M2 selects a nonzero
candidate on 60 prefit witnesses; M4 selects base only. None of
these witness vectors was delivered to the historical policy.

Every one of 800 accepted historical lesson observations is
UNAVAILABLE. Zero selected nonzero candidate in accepted states;
no actual treatment exposure, recovery or knowledge benefit
demonstrated. 7,488 nonreflective states checked with no lessons.
Constructed tests cover supported, partially supported, restored,
conflicting, revoked and historical candidates. No trajectory
reexecution, answer scoring or evaluation cohort.

## Retention and disposition

Original artifact ZIP independently downloaded and checked against
provider SHA-256. Exact summary, compressed and decompressed
detail, both row inventories and reported separation counts verified
in the local container. The 41 ordered chunks from the original
CI job were reassembled; Git blob identities match independently
downloaded files. See retention.json. No separate transport run or
reexecution was needed.

**PASS offline mechanism and shadow evidence; GO C.4E design/lab.
HOLD comparative execution.** Fixed M4-SHAM and its bounded
failure-count increment rule are candidate design choices, not
frozen protocol. M2/M4 share the planned qualification mechanism,
not proven identical consumed resources. Sham suppresses boosts;
it does not isolate a specifically semantic effect from an
arbitrary alternative boost. M2 vs M3 remains the sole confirmatory
contrast. Permutation remains diagnostic. C.4E must unify the
unshuffled producer and meter all operations, integrate common
allocation/recovery and enforce support checks. C.4F must recalibrate
and test nondegenerate realized exposure, including null cases.
Independent review, protected custody and protocol freeze remain
open. No runtime adoption, main merge or deployment.
