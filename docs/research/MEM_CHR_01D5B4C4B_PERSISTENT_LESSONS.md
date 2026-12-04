# C.4B — Reflective Context & Persistent Lessons

**Candidate / synthetic development only / offline shadow lab / non-normative.**
Exact C.4A parent `1359105719b996652d196a5e316f3c52cbed99a8` (#18).
No prior evidence, policy, budget or codec changed. Comparative execution HOLD.

## Three distinct concepts

1. **Context**: the exact, unchanged MC1 local state; bounded window, traces,
   facts and optional temporary review. It can deteriorate or reset.
2. **Persistent candidate**: past-only deterministic review assignment,
   with origin cut, original scope, topic, original weight, ordered source
   and episode locators, full SHA-256 support commitment, originating
   prefit MC1 digest and original shuffle marker. It is not a new fact or
   a claim of causality. Its labels inherit the existing TEST_CANDIDATE
   contract. No access/authority/skill grant.
3. **Present support**: evaluated against the current exact local state;
   evidence availability is not truth, and a past verified closure is
   not proof of present applicability.

ML1 canonical envelope: ["ML1", MC1-array, ordered-review-batches].
A batch [origin-cut, origin-MC1-SHA256, shuffled, rows] stores each
assignment [q, weight, ordered-ref-codes, ordered-episode-ordinals,
support-SHA256, retirement-or-null]. Local aliases are interpreted under
the **origin** revision, never rebound to the current revision. The Life
and arm are bound by the shared MC1 context and every transition.
Commitments include the exact ordered source rows and episode traces
including recorded reasons, not merely identifiers. No hidden persistent
side table or digest truncation. A digest is not a copy of evidence:
missing raw content cannot be recovered from it or used for certainty.
The trusted-fixture boundary does not authenticate origin or prior bytes;
future integration requires actual owner authorization and replay fences.

## Lifecycle

| Condition | Disposition | Treatment |
|---|---|---|
| Current exact closure matches original commitment | LOCAL_MATCH | Candidate with locally matching support; no truth or policy grant |
| Missing/cold/coarsened slot, missing trace | UNAVAILABLE | Retain candidate; no priority or answer use |
| Exact original closure restored in same scope | LOCAL_MATCH | Recheck commitment; never infer or fetch missing data |
| Revision changed | HISTORICAL | Retain original scoped locators, no transfer of validity |
| Required source no longer eligible in origin scope | DENIED | Sticky retirement |
| Complete exact closure conflicts with original digest or trace semantics | CONFLICT | Sticky retirement |
| Explicit fixture revocation | REVOKED | Sticky retirement |
| New gated same-topic candidate in same scope | SUPERSEDED | Preserve older provenance, no automatic resurrection |

Partial closure cannot verify the digest; it is UNAVAILABLE, not proven
consistent. We do not infer semantic contradiction from a missing source.
A detected exact mismatch is retired conservatively, not an assertion
that the world is false. Retirement carries the cycle and cannot be
reversed by later local restoration. Explicit revocation is synthetic,
not a real privacy erasure contract; actual retention/revocation rules
remain with the owners. Scope reset is historical, not evidence that
historical access is authorized. No cross-scope generalization.
Same-scope supersession retires an older candidate even if the new one
is subsequently unavailable; this is a candidate design choice, not
an experimentally selected policy. Observed denial/conflict takes
precedence over supersession. The old candidate is retained as history.

Begin at cycle 0; each step advances exactly one cycle, same Life/arm/world
count. Admission requires a scheduled cut (4/8/12), exact matching current
context and eligibility set, changed legacy review fence, and reproducible
legacy adopt_review gate on supplied prefit context. No caller-supplied
new weight vector or invented lesson. No new admission for M0/M1/M3.
M4 preserves its original intervention and is not redesigned here.
At most three batches, three assignments per batch, 8192 envelope bytes;
reject overflow, no implicit eviction. Bound is a laboratory guard,
not an accepted memory budget. Whole envelope bytes (including framing,
commitments, tombstones and temporary state) are reported. Work/peak
scratch not independently metered. No new answer evaluator.

## Validation

- Constructed tests: context loss/restoration, cold/missing support,
  trace and factor content conflict, eligibility denial, sticky
  revocation, scope rollover, same-scope supersession, replay/gap,
  cross-Life/arm rejection, forged weight rejection, controls,
  exact ordered provenance and full serialized size.
- Reuse the pinned C.1, B.4B and C.4A archives. Reaudit original 15,360
  states/receipts using existing C.1 loader. Verify C.4A raw/compressed
  digests and per-state MC1 bindings. Shadow every one of the 12,480
  primary archive states, across all arms, without changing any MC1
  bytes or historical transitions. Reconstruct only the 120 actually
  adopted prefit proposals, verify their minimum witness hashes against
  C.4A and pass the existing deterministic adoption gate. Track every
  persistent assignment, status, exact envelope size and immutable
  provenance through the archived remainder of the Life.
- This is a retrospective **overlay**, not an experiment on what would
  happen if lessons affected allocation. Report actual surviving
  candidate identities separately from matching local support; all
  truth_authorized and priority_applied flags must be false. No recovery
  claim, source access, knowledge scores, test seed, policy reexecution,
  or change to old capacities. Constructed restoration is a mechanism
  test, not measured autonomous recovery.

C.4C/D will strengthen controls; C.4E must wire/charge the complete
representation, lifecycle, evidence verification, allocation and
recovery operations; C.4F recalibrates common pressure and tests genuine
treatment exposure. Until then no confirmation of reflective benefit,
no independent review or custody, no comparative execution.
