# E.2.1 — Validated Envelope Reuse & Canonicalization Deduplication

Exact parent #23: cc9a61106b21bb44048f42cf6216c4824fec331c.
Development-only, non-normative. HOLD comparative execution.

## Design

E2 v2 initialized all 320 public arms/Lives but accepted zero of 3840
operational rows at the original 100000 modeled work ceiling. The codec
cache could not avoid repeated nested envelope reopening. E2.1 uses no
codec cache. One outer canonical parse validates nested UP1/SC1/ML1/MC1
profiles, bounds, round-trip compact shape, lesson closure/fence and SC1
codes. The transition owns the parsed objects. No validation token is
accepted from callers. Only canonical bytes escape as current state.

Ingest invalidates previous qualification; the newly constructed context
is validated with retained MC1 packing and a type-strict structural round
trip (not Python bool/int-coercing equality). When a proposal is absent,
reuse the exact compact bytes and receipt digest; when present, retain
the deterministic unshuffled gate, qualify the prefit, change the fence
copy-on-write and discard the temporary review from the current compact.
The legacy E2 ML1 admission function shadows the shared current() name
with its current-state argument; that path is not invoked here. The
retained E1 reference and original gate semantics remain unchanged.

Lesson rows are rebuilt copy-on-write; current scope/support is evaluated
once for each old active row. Denial/conflict outranks supersession.
Retired status is sticky. A new row's exact support commitment is computed
on qualified prefit context, equal to current context except review (which
support does not read). No status from the previous context is used as
current evidence. ML1 batch/fence validation and SC1 signal validation
remain explicit. NC1 planning consumes only the same transition's
qualified status inventory and exact SC1 hash; no allocator use.
Serialize canonical leaf fragments once and compose the exact outer
array bytes with separately charged input/framing and output tariffs.
No runtime patch of retained modules.

## Accounting and limits

Preserve every E2 v2 tariff unchanged, all 100000 work, 65536 logical
scratch and 4096 lab capacity limits. Add explicit tariffs for type-strict
comparison, logical ownership, copy-on-write, canonical composition,
qualification events and exact artifact reuse. All existing metered
semantic helpers use the same E2-compatible ledger. New phase event
inventory identifies current generation and invalidation. Fixed bounded
semantic charges are modeled, not CPU instruction upper bounds. Logical
expanded buffers reserve 8192 bytes for generated contexts and 16384 for
untrusted prior expansion. The finite schema has at most 10 scoped
references of <=41 ASCII bytes, 5 factors with <=5 roots, 4 traces with
<=6 refs, 4 window rows, 3 review assignments with <=10 refs and <=4
episodes; the generated expanded-state JSON domain fits 8192. The
reservation models logical staging, not Python object overhead. Prior
raw input, parsed tree, generated compact trees, boundary byte buffers
and phase staging are separately charged/reserved. External observer
cost and complete internal primitive/heap bounds remain uncertified.
No increased per-arm limit or lower historical tariff.

## Acceptance

Retained unit suite plus new tests, normal and optimized Python. Fixed
4160 public rows with exact retained E1 state/plan hashes, full arithmetic
receipt reconciliation and qualification event/ownership audit. Run the
candidate's actual accepted prior until HOLD; after a HOLD, subsequent
reference-prior probes are explicitly marked, never claimed as candidate
trajectory continuation. Preserve every negative outcome, no hidden cohort
or scoring. Require 320 complete actual candidate chains (4160 READY)
for operational feasibility. Any residual HOLD remains a blocker.
Full resource certification, independent review, E.3 allocation, E.4
recovery and E.5 isolation still require separate acceptance. No freeze.

## V1 complete audit (retained)

[Run 47635467153](https://github.com/OpenRGD/rgd-memory/actions/runs/47635467153), exact head acae2f2ef58e0b55b896d0f1fef4ed59797c55f1.
308/308 tests normal/-O, 4160/4160 receipt/reference rows reconciled,
3716 READY (320 init, 3396 operational), 192 actual complete chains.
444 WORK_BUDGET HOLD confined to M2/M4 (222 each), zero unexpected HOLD.
Max scratch 48004 B. Exact ZIP/entry/raw hashes and inventory verified
outside runner; summary and retention manifest committed, full raw ZIP
in the Actions artifact (90 days). No comparative execution.

## V2 candidate: bounded canonical fragments

Retain all prior rates and limits. The array-only UP1 ingress has a bounded
lexical canonicality scan and JSON grammar parse: native canonical ASCII
atoms, no objects, whitespace, escapes or noncanonical numbers. Semantic
shape/provenance/alias validation remains unchanged. Constructed contexts
use a direct inverse check of every retained field and every omitted field
rather than constructing a second expanded dictionary; the original
complete MC1.pack validator is still invoked. The catalog masks are already
recomputed by that validator and exact native types are checked. Aliases
are resolved once from the same exact scope.

For a new review, the same deterministic gate and complete legacy-state
and review-closure validators run. Reconstruct only new review fields;
verify direct bounded episode inverse/future fence. Splice two fields
(fence and review) in the exact already-qualified canonical compact bytes.
Check the previous fence and null review binding. No changed underlying
context or review authority can enter through a caller token.

Support view is read-only and generation-local: exact refs and immutable
canonical slot/trace fragments computed on demand (max 16 entries and
8192 logical bytes), all cache lookup/ownership and emission charged.
Prior and current support never share a view. Requalify each current
lesson, including exact support digest over streamed canonical fragments.
Hash bytes and stream-call costs charged; no materialized whole support
payload. NC1 top-level hash likewise streams canonical fragments, reuses
only identical owned objects, and retains exact byte/hash evidence. All
new rates are explicit additions; no historical rate reduced. The
semantic checks, byte equality of READY results, real candidate chain
inventory and negative evidence remain mandatory. No CPU/heap certification.
