# C.4E.1 — Verified unified pipeline findings

**Offline unpressured mechanism acceptance only.**
Execution head `1989a671ace857791863fce96c9d133d8e977a6c`.
[Run 47550190294](https://github.com/OpenRGD/rgd-memory/actions/runs/47550190294)
SUCCESS; 281 distinct test methods normal and -O PASS (16 new).
UP1 reuses MC1/ML1/SC1/NC1 and the legacy validation, intake and
unshuffled producer. The explicit trusted internal ML1 review-gate
seam retains its archived default.

## Public development mechanism matrix

64 pinned development lives x 5 arms x (initial + 12 cycles) =
4,160 new transitions. All READY at the 4096-byte lab ceiling.
All 4,160 visible phase receipt tallies reconciled, 832 matched
adaptive contexts and 832 matched reflective contexts. No allocator
or source recovery executed; no selected candidate applied to a
policy. The lab ceiling is not a calibrated memory budget.

| Arm | READY | Max state B | Max observed work | Qualified cycles | Nonzero selected candidate cycles |
|---|---:|---:|---:|---:|---:|
| M0 | 832 | 268 | 11219 | 0 | 0 |
| M1 | 832 | 268 | 11219 | 0 | 0 |
| M2 | 832 | 1470 | 13878 | 254 | 254 |
| M3 | 832 | 360 | 11431 | 0 | 0 |
| M4 | 832 | 1470 | 13878 | 254 | 0 |

M2 and M4 have identical lesson-state observation counts:
403 LOCAL_MATCH, 218 UNAVAILABLE, 660 HISTORICAL and 28 SUPERSEDED
per arm. These are repeated cycle observations, not unique lessons.
Positive support is now observed in an unpressured integrated
mechanism, unlike the accepted legacy states in C.4B–D. This does
not establish nonzero treatment exposure under calibrated pressure.
M2/M4 matched common producer and base do not establish equal actual
computational consumption.

## Phase journal

The following totals are computed from the independently downloaded
original detailed rows. They count only charges on the visible shared
legacy meter. The operation-attempt guard costs 16 even for phases
whose internal implementation is not instrumented.

| Phase | Invocations | Sum observed work | Maximum observed work |
|---|---:|---:|---:|
| HEADER | 320 | 458800 | 1690 |
| CONTEXT_INIT | 320 | 126720 | 592 |
| LAYER_INIT | 320 | 5120 | 16 |
| PRIOR | 3840 | 3436024 | 1988 |
| PACKET | 3840 | 22807000 | 7990 |
| INGEST | 3840 | 3974400 | 1864 |
| PROPOSAL | 3840 | 317440 | 784 |
| LESSON | 3840 | 341072 | 1200 |
| STATISTICS | 3840 | 61440 | 16 |
| PLAN | 4160 | 66560 | 16 |
| COMMIT | 4160 | 1528534 | 1486 |

Maximum observed legacy scratch high-water 3611 B; not actual
Python heap or complete simultaneous live buffers. Exact serialized
boundary bytes and digests retained. Codec, nested validation and
support hashing, statistics, NC1 and other uncertified work remain
explicitly outside full accounting. No equal-cost claim. Constructed
tests check atomic HOLD and failed phases for capacity, work and
invalid input; no current state is accepted on failure.

## Retention and disposition

Original artifact ZIP independently downloaded and checked against
provider SHA-256. Exact summary, compressed detail, decompressed
detail and 4160 distinct row identities verified in the local
container. [Read-only transport run 47550387606](https://github.com/OpenRGD/rgd-memory/actions/runs/47550387606)
recovered the original artifact bytes in 201 ordered chunks;
Git blob identities match independently downloaded files. See
retention.json for exact hashes.

**PASS E.1 integrated mechanism and partial phase journal; GO E.2
design/lab only. HOLD full C.4E and comparative execution.**
E.2 must explicitly meter all internal operations and denied attempts
with shared precharge and buffer accounting. E.3 must implement common
allocation/deterioration on exact compact byte costs; E.4 integrates
authorized recovery and support requalification; E.5 independently
reconciles all receipts and isolation. C.4F recalibrates shared
pressure and measures realized treatment exposure. Review, custody
and protocol freeze remain open. No merge or deployment.
