# E.2 — Phase-Resolved Metering (candidate v1)

Exact parent #22: 2bff3912e6f89dabaa3d4e320275c93e71a3f9a6.
Development-only additive increment. HOLD comparative execution.

## Contract

- UP1 state bytes and accepted semantics remain unchanged; E2 issues a
  distinct receipt, not a new historical authority. No old-source modification.
- Versioned copies of MC1/ML1/SC1/NC1 share a single scoped ledger; nested
  compatibility validators and support checks use that exact legacy-compatible
  meter. No silent independent meter or runtime monkeypatch. Legacy facade
  requires meter identity and unshuffled producer.
- Existing primitive schedule and 100000 work ceiling, 65536 logical scratch
  ceiling and 4096 unpressured lab persistent cap are unchanged. No per-arm
  uplift. A new conservative supplemental modeled tariff table is explicit in
  the research JSON and Python module. Fixed per-function entries are candidate
  bounded-domain semantic call charges, not measured operation counts or
  certified upper bounds on Python CPU. Traversals, canonical byte sizing,
  parser/serializer bytes and hash bytes have separate precharges. Legacy
  validation/ingress facade charges additional fixed modeled metadata work;
  existing primitive tariffs still apply inside retained calls.
- Canonical JSON sizing occurs before serialization, bounded ASCII strings,
  depth, array/object sizes, integer domain, exact emitted bytes. Parse and hash
  bytes charged before execution. Exact canonical state/hash compatibility is
  checked on READY rows. Rejected malformed input remains HOLD.
- Phase-local aggregate logical staging reserves byte buffers before
  serialization/parse/hash; named boundary buffers conservatively remain
  reserved to transition exit. This may count repeated/intermediate buffers
  conservatively, not measured heap/RSS. Legacy size/encode charges retained.
- Receipt contains per-phase successful primitive counts, legacy/model split,
  model call/unit attempts and admissions, denied requests with work before and
  requested cost, scratch request/denial and highwater, artifact sizes/digests.
  No current state on HOLD; no implicit retry, allocation or source port.
  External receipt observation is not free policy state; it is not included in
  policy tariff and is not supplied as next input.
- Full accounting certification remains false: independent tariff review,
  completeness of legacy scalar primitives, actual Python object allocation,
  receipt observer cost and OS isolation require further work. No claim of
  physical work equivalence or fairness.

## Evidence protocol

Unit tests under normal and optimized Python. Differential characterization on
the fixed public 64 Lives x 5 arms x 13 transitions: use E.1 reference prior
for each independent transition (including after a candidate HOLD), not an
accepted E.2 trajectory. Compare READY state/plan bytes against E.1, reconcile
ledger counts from separate tariff JSON and retained protocol. Preserve every
HOLD and denied reservation; no tuning ceilings or deleting rows. A failed
budget is a result, not a reason to raise per-arm caps. No knowledge scoring,
held-out cohort, allocation, recovery, or freeze. E.3 remains gated on
review of actual ledger feasibility and outstanding accounting gaps.

## First candidate negative result (retained)

Exact first candidate a05604c7eb5efa7e4aea28cb67eb6df58cd7cc31.
[CI 47631846284](https://github.com/OpenRGD/rgd-memory/actions/runs/47631846284):
293 tests attempted, 292 passed, initialization feasibility assertion failed
(0/5 READY). The original matrix was skipped because tests shared one job.
The next commit separates unit jobs from negative-evidence collection, keeps
that exact feasibility assertion, adds phase detail and pins all 4160 E.1
reference hashes. No policy or tariff changes, no budget uplift.

## V1 complete negative resource evidence

Execution 38907baff90299461b5967d65102477b2e318753, [run 47632035647](https://github.com/OpenRGD/rgd-memory/actions/runs/47632035647), normal and optimized 292/293 tests; all 4160 reference hashes and receipts reconciled; 4160 WORK_BUDGET HOLD, 0 READY, no unexpected HOLD. Initialization reaches COMMIT at 99985–100000 units. The exact ZIP, summary and gzip/raw digests were verified locally; summary retained in Git, full raw artifact retained on Actions (90 days, not a durable Git blob).

## V2 candidate: bounded exact-byte codec reuse

No tariff reductions or work, scratch or persistent budget changes. Keep the
original supplemental table; add metered cache lookup, scan, equality, hit,
and insertion operations. Only the pure MC1 encode/decode byte transforms
may be reused. Exact byte equality and transform direction determine identity;
no digest-only match, mutable state, cross-transition reuse, caller cache or
historical authority. A fresh ledger creates a fresh cache. Up to 16 entries
and 16384 logically retained key/output bytes, part of the shared 65536 scratch
envelope. An insertion that cannot fit is explicitly skipped; denied work
remains atomic HOLD. Cache entries are not persistent memory or next input.
Audit independently reconciles cache retention and hit/insert tariffs, checks
READY bytes and plan against all archived E1 references, and retains every
HOLD. This is a versioned public-development remediation, not permission to
run comparative evaluation. Full accounting/OS/resource conformance remain
HOLD; any remaining feasibility failure must be characterized, not hidden.
