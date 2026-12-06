# E.2.2 — Resolved Lesson Metadata & Support Commitment Reuse

Exact parent #24: 88801d9801fbc0b70925a70766ada1ce53157ef6 (selected E21 v2).
Public synthetic development only. HOLD comparative execution.

## Design

Resolve immutable lesson metadata once per transition. A bounded catalog
contains life/arm, origin cut/scope/digest, query, weight, ordered reference
codes and episodes, resolved scoped identities, and support commitment.
Prior metadata is validated using the existing finite domain; new metadata
is resolved after the retained admission gate. Final batch validation
checks order, fence, identity and immutable fields, retirement and
active-topic uniqueness. No caller-supplied descriptor or reuse across
transitions. No prior qualification/status is accepted as current.

Each prior/current evidence view independently checks scope, eligibility,
exact locally readable roots/factors, trace membership, contrasting
outcomes and exact support union. Only after these checks may the pure
support SHA-256 calculation reuse an earlier result. The bounded cache
contains a type-tagged immutable snapshot of every canonical digest input
(including every slot and trace field, in order) plus its computed digest.
Exact equality, not hash identity, is required. Any changed data is
recomputed; missing/denied/historical/retired evidence never bypasses
qualification. Store at most 9 entries/8192 logical snapshot bytes within
one transition. Descriptor count at most 9. Use exact canonical fixed
ML1 row and NC1 candidate-row framing for resolved fields; the general
E21 codec and non-lesson planning remain unchanged. The UP1 persistent
bytes and NC1 plan digest must match E1 exactly on every READY row.

All E21 v2 and historical v3 tariff entries remain unchanged; additive
tariffs cover resolution, snapshot, equality, lookup, typed token and
framing work, receipt events and logical ownership. Conservative modeled
scratch reservations include snapshots, descriptors and token buffers,
not measured Python heap. Full primitive coverage, physical resource
equivalence and independent review remain uncertified. Work ceiling
100000, scratch 65536, lab cap 4096 unchanged for all arms.

## Acceptance

Retained unit suite and new adversarial checks under normal and optimized
Python. Fixed 4160 public rows with exact E1 state/plan hashes, full
receipt replay and lesson events, actual candidate chains until first
HOLD; later reference-prior probes explicitly identified. No knowledge
scores, allocation, recovery, held-out cohort or freeze. Preserve every
HOLD. Require 320/320 actual chains for full operational feasibility.

## V1 complete audit (retained)

[Run 47638983190](https://github.com/OpenRGD/rgd-memory/actions/runs/47638983190), execution d3434d1878a3cccb4a5cf0a03846bb42ca9ef63b. 321/321 tests normal/-O, 4160/4160 rows reconciled, 3941 READY (320 init, 3621 steps including reference probes), 219 work HOLD, 200 complete actual chains. 268 digest hits, 2584 metadata reuse events, max scratch 62319 B. No unexpected HOLD. ZIP, entry and raw digests plus unique inventory independently checked outside runner; summary/manifest committed; full detail in Actions 90-day artifact.

## V2 candidate: shared exact canonical support records

Reject missing prior commitment even on historical/retired rows. Use fixed
qualified slot and trace schemas to emit exact canonical support fragments.
A bounded transition-local pool contains a typed snapshot of every row
field plus its exact bytes. Fresh views recheck current scope/eligibility/
closure; fragments are reused across views only after exact typed equality.
Within one owned read-only view an identity has one row. The recipe cache
stores every canonical input fragment, not a status. Only PRIOR can store a
recipe; current/final admission does not allocate unused commitment snapshots.
A digest hit requires exact equality of the complete ordered canonical
recipe. No cross-transition storage or hash-only matching. Bound fragment
pool to 16 entries/8192 logical bytes and recipe pool to 9/8192, all within
unchanged shared scratch. Use the retained deterministic review gate, which
already recomputes proposal and exact review closure; after verifying all
base fields unchanged, validate only the new review/fence fields, including
full field shapes and inverse reconstruction. No duplicate whole-state
validation of unchanged fields. All earlier rates remain unchanged; new
rates explicitly meter typed row snapshot/comparison, recipe and changed
review validation. No general codec change, capacity uplift or score.

## V2 complete audit (retained; not selected)

[Run 47639376196](https://github.com/OpenRGD/rgd-memory/actions/runs/47639376196), execution 1229cb056723159bb383a8c3a676fb9c8763cc70. 324/324 tests normal/-O, 4160/4160 rows reconciled, 3806 READY, 354 work HOLD, 192 complete actual chains. 268 digest hits, 1456 fragment hits; max scratch 57241 B. More nested token emissions and compositions increased modeled work. No unexpected HOLD. ZIP, entry and raw digests plus unique inventory independently checked outside runner; summary/manifest committed; full detail in Actions 90-day artifact.

## V3 candidate: single-emission support records and lazy metadata

Return to V1 pure typed snapshot design, not V2 cross-view fragment pool.
For qualified slot/trace schemas, prepare literal delimiter/typed scalar
parts, precharge exact bounded scan/length/ASCII validation and materialize
one canonical record with one emit tariff. No intermediate token/vector
serialization. The existing per-view immutable fragment cache remains.
Prior support snapshots are retained only if a later context can reuse
them; a new/current commitment without an existing snapshot has no reason
to allocate one. Requalify all current support before exact comparison.
Historical/retired descriptor code/ordinal domains still fully validated,
but do not materialize unused expanded reference/episode strings. Missing
prior commitment rejection retained. Retain the V2 changed-review-only
validation after the exact deterministic gate. Current context constructed
by copy-on-write from the qualified prefit with only review removed;
check shared owned identity of every unchanged field before admission.
All prior tariff entries retained, additive single-record scan/emission
and lazy descriptor charges; fixed public matrix unchanged. No general
codec replacement, hidden resource uplift, status/authority reuse or score.

## Final candidate disposition

See [E22 findings and remaining HOLD](MEM_CHR_01D5B4C4E22_FINDINGS.md). V3 is selected for continuation; V2 is not selected.
