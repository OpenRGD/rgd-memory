# E.2.3 — Diagnostic findings and remediation boundary

Exact parent #25: 746ce3578bea5ae8455c7af9f5dfe7046ca08473; exact execution head 99c9015eaabcf9129564cb5fe901a20d23f596ca.
[Run 47642206707](https://github.com/OpenRGD/rgd-memory/actions/runs/47642206707).
All three jobs SUCCESS; 332 distinct test methods pass normal and optimized.
Original E22 V3 artifact and all 4160 identities pinned and reconciled to
E1. 262 fixed diagnostics complete; 184 original work HOLD, 14 other
reflective cycle-12 READY and 64 active M3 cycle-12 READY. Every original
HOLD first denial/prefix and every READY full receipt matches, and all
262 hypothetical state/plan digests and byte lengths match E1.
Independent local verification of downloaded archive: 184 HOLD prefixes,
78 READY full receipts, 262 exclusive group partitions, 262 digest
bindings, 262 non-accepting boundaries. Zero unexpected faults, secondary
censors, accepted states or chain continuations. Original operational
100000 / 65536 / 4096 unchanged; diagnostic work ceiling 250000 only.
Max diagnostic logical scratch 59613 B.

## Uncensored modeled work (fixed original HOLD cohort)

| Cycle | Rows | Min | Median | Mean | Max |
|---|---:|---:|---:|---:|---:|
| 4 | 36 | 100063 | 102615.5 | 104330.22 | 112275 |
| 5 | 16 | 100234 | 105093.5 | 104970.75 | 110279 |
| 10 | 10 | 101661 | 103510.5 | 103362.5 | 104225 |
| 11 | 8 | 100106 | 101341.5 | 101114.50 | 101669 |
| 12 | 114 | 101365 | 120473.5 | 120648.32 | 147156 |
| Total | 184 | 100063 | 112274.5 | 114303.64 | 147156 |

Total 21,031,870 work units vs a summed 18,400,000 envelope: 2,631,870
excess, but savings must meet each individual transition, not just mean.
P90 131179, P95 133960. Worst needs 47156 fewer units (32.0449% of full
modeled work). Median held cycle 12 needs 20473.5 fewer (16.99%).
All 114 cycle-12 failures have qualified new proposals; none of the 14
reflective READY controls at cycle 12 have a qualified proposal. This
is descriptive, not isolated causal identification. All 128 reflective
cycle-12 observations averaged 115780.61 vs 46506.47 in 64 M3 controls;
matched by Life, 128 reflective-minus-M3 differences mean 69274.14,
median 72575, min 18456, max 99253. These include different retained
context and artifact burdens, not pure intervention cost or benefit.

## Exclusive cost groups: conditional on the 114 cycle-12 HOLD rows

| Phase | Mean units | Share of total work |
|---|---:|---:|
| PRIOR | 18612.54 | 15.43% |
| PACKET | 8562.35 | 7.10% |
| INGEST | 15284.09 | 12.67% |
| PROPOSAL | 17876.23 | 14.82% |
| LESSON | 33099.28 | 27.43% |
| STATISTICS | 5851.54 | 4.85% |
| PLAN | 14565.24 | 12.07% |
| COMMIT | 6797.05 | 5.63% |

LESSON + PROPOSAL mean 50975.51 (42.25% of total).
Exclusive nearest-ancestor groups across phases: PLAN_FRAMING 13247.62,
BOUNDARY_HASH 13217.72, PRIOR_ENVELOPE 12654.91, SUPPORT_COMMITMENT
10318.79, CONTEXT_PACK 8861.09, LESSON_SERIALIZATION 8063.02,
LESSON_METADATA 7452.53, SUPPORT_RECORD_ENCODING 7245.12,
REVIEW_DELTA_INVERSE 6179.32, REVIEW_FRAMING 6087.53.
REVIEW_PRODUCTION 896 and REVIEW_GATE 1302.04 together 2198.04.
These are exclusive stack attribution groups (nested calls mapped to
the nearest named ancestor); NOT the full inclusive gate cost, causal
effect or safely removable cost. At worst, LESSON 43544 and PROPOSAL
20267, PLAN 17747 and PRIOR 23935. Worst total 147156. Crossing in PLAN
framing does not mean PLAN alone caused the excess.

All modeled charges remain subject to the same operational tariffs.
No claim of measured CPU, heap/RSS equivalence or complete primitive
coverage. All 262 diagnostics are independent non-accepting observations;
the prior comes from E1, never a diagnostic output. 118 first actual
chain failures remain in the original operational evidence, including
80 at cycle 12. E.3 and comparative execution remain HOLD.

## Next proposed development

**E.2.4 — Review-Admission & Canonical Commitment Fusion.**

Concentrate on a bounded, shared representation of qualified review
deltas, resolved support records, lesson metadata and plan artifact inputs.
Predeclare a cost-remediation hypothesis using exclusive groups and
exact worst-case row identities. Prove byte identity of MC1/ML1/SC1/UP1,
support/plan hashes and exact lifecycle, scope, fence and requalification
behavior; retain deterministic producer/gate and all provenance. Use
canonical fragments only when exact immutable input identity is
established, stream the same hash bytes, avoid repeated materialization
and exact reconstruction of unchanged fields through an explicit owned
internal witness, not a bypass. No reuse of an old status or grant, no
tariff discount or work-cap uplift. Meter all new operations and scratch.
Diagnose the worst-case (47156-unit reduction required) before claiming
a solution; arithmetic group size is not a savings guarantee. Test the
fixed 4160 public operational rows at original 100000 work ceiling and
require 320/320 actual chains, exact references and no unexpected faults
before E.3. No held-out evaluation or knowledge scores.

## Evidence retention

Original ZIP, two entries, raw gzip digests, all 262 unique records,
prefix/receipt and exclusive group partitions verified outside runner.
The exact full summary and raw detail are in the 90-day original CI
artifact and local downloaded ZIP. Git retains a compact derived summary
from original log plus local audit, exact original hashes/lengths and
this findings document, not the original 88861-byte summary or raw
detail blobs. The final evidence-only commit does not rerun or modify
the executed diagnostic source/tests.
