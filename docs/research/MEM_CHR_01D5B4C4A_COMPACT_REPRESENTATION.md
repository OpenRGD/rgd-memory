# C.4A — Compact Memory Representation & Provenance Preservation

**Candidate / development-only / offline / non-normative.** Exact parent
`0f0f00b11bbb10a92002b4e739a64edd90e498b6` (#17). Comparative execution
remains HOLD. C.4A does not implement persistent lessons or change policy
semantics, budgets, source access, oracle, scoring, or any old evidence.

## Design

The C.1/2/3 audits show excessive repetition of Life/scope, root/factor IDs,
episode identifiers and constant labels. MC1 is a versioned canonical
ASCII JSON positional representation of the **same synthetic state**:

    ["MC1",life,arm,world_count,cycle,last_review_cycle,eligible,
     slots,window,traces,review]

The Life ID is stored once. Revision and scope are derived from cycle
using the existing 12-cycle/two-revision fixture contract. Catalog is the
fixed legacy catalog for the stored world count; no external lookup.
Within scope, codes 1..5 denote source roots s-...-1..5 and 6..10 denote
factors f-...-1..5. These are local aliases, not new identities. An episode
is represented by its original absolute cycle, never restamped.

| Component | Representation |
|---|---|
| Root slot | [reference, tier], tier 0 HOT / 1 COLD |
| Factor slot | [reference, tier, width, mask, ordered roots] |
| Window | [cycle, topic, outcome, q] |
| Trace | [cycle, topic, outcome, q, ordered refs, recorded_reason] |
| Review | [cycle, shuffled, ordered assignments], or null |
| Assignment | [q, weight, ordered refs, ordered absolute episode cycles] |

Capture ordinals, fixed tags/reminders/lesson labels and episode identity
are restored only from the verified legacy contract. Retain the actual
mask including leading zeroes, tier, width, order of every list, scope
and replay fence. Distinct slots are sorted by code only in the compact
format, restored to canonical legacy JSON object order. Missing or cold
roots are not created or promoted. All arms use the same representation.
No shared dictionary across Lives or uncharged external side table.
This is domain-specific structural encoding, not lossy deterioration,
not gzip of policy state, not an arbitrary production identifier codec.

For every admitted input L: decode(encode(L)) == L **as bytes**. For every
accepted MC1 C: encode(decode(C)) == C. Unknown versions, duplicate
slots/keys, unsupported references, noncanonical bytes, extra fields,
wrong catalog, nonconstant labels and invalid review closure fail closed.
This adapter admits only bounded canonical legacy states with valid review
closure; transient invalid reviews are not repaired. Both limits are
explicit (legacy 16 KiB, compact 4 KiB). Identity and provenance are
preserved, not authenticated by this codec: an external state hash and
existing owner/evidence checks are still required. No claim that a
syntactically valid reference establishes truth or authority.

## Acceptance and evidence

1. Retained normal and optimized Python unit tests, including all arms,
   world counts, scope transitions, mask/tier, shared roots, ordering,
   distinct Lives, missing roots, full review closure and malformed input.
2. Reaudit pinned B.4B 16 shards via the existing independent-source
   aggregate; verify all 12,480 primary and 2,880 diagnostic original
   states against receipt bytes and SHA-256. Exact state round trips for
   every row; report measured representation bytes and per-arm/cap totals.
3. Reconcile pinned C.1 exposure rows. For the 1,152 scheduled M2/M4
   opportunities, reconstruct 120 actual minimum proposal witnesses and
   the 864 full-prefix optimistic pair opportunities. Enumerate each legal
   pair witness; check original legacy minima against retained C.1, then
   compare compact minima separately. This is evaluator-side structural
   arithmetic only, not an agent receiving the full prefix. Preserve
   candidate counts, exact hashes and separate legacy/compact minimizing
   witnesses. Report size fit at the original 896/1024/1344 B capacities.
4. Keep old evidence unchanged; new report includes exact archive pins and
   per-row hashes/sizes, gzip detail and its raw/compressed digest.
   Workflow artifact is retained 90 days; durable evidence retention is
   a separate gate before accepting this increment.

A size fit does not demonstrate adoption, survival, improved answers or
fairness. MC1 is **not wired into the allocator**, source port, replay,
receipts or any actual worker. Legacy compatibility validation is offline;
the codec's work, scratch and decode/encode costs are not certified.
Do not compare MC1 states at old capacities as if the original pressure
were preserved. C.4B separates temporal context from persistent lessons;
C.4C/D strengthen controls; C.4E instruments conversion, allocation,
recovery and failures; C.4F recalibrates common capacities on development
only and tests actual treatment exposure. Independent reviewer, custody,
protocol freeze, and comparative execution remain HOLD.

No merge, runtime deployment, authority, real data or physical learning.
