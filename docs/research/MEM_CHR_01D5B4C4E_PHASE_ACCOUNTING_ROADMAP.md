# C.4E — Phase-Resolved Resource Accounting

**Candidate / development only / HOLD comparative execution.** Exact
C.4D parent `abf19763651290d20c92b6adaa078cdba98d25fa` (#21).
All steps require versioned additive work and retained negative evidence.
Do not promote a mechanism check into full resource conformance.

| Increment | Exit criterion |
|---|---|
| E.1 Unified Policy Pipeline | One canonical forward state, shared unshuffled producer and existing lifecycle, SC1 and NC1; exact phase boundaries, partial-meter journal; no allocator substitution |
| E.2 Phase-Resolved Metering | One shared budget/phase ledger with complete precharge/instrumentation of codec, validation, hashes, lifecycle, statistics, planning, attempted/denied work, buffers, serialization; independent tariff specification and tests |
| E.3 Common Allocation & Deterioration | Pressure-aware exact compact-size allocator, bounded deterministic candidates and fallback; preserve mandatory closure; fixed objective and support requalification; all costs included |
| E.4 Evidence Recovery & Lesson Requalification | Bounded authorized source/episode seam, custody and identity checks, independent requalification; reject unsupported or retired lessons; no free reads or silent retries |
| E.5 Independent Resource Reconciliation | Independently replay complete receipts, scope and source traffic, fault/limit behavior; actual isolated worker; reconcile old and new artifacts without retroactive edits |
| F Recalibration & Methodological Acceptance | Development-only common pressure calibration; actual exposure, control separation, feasibility, reviewer/custody gates before any confirmatory run |

## E.1 architecture and scope

UP1 wraps SC1 (which already wraps ML1 and MC1) in a versioned outer
profile to prevent accidental continuation of archived shuffled M4
state. Only an initial header, arm and canonical bytes for one current
public packet enter the mechanism; no full tape, future, source port,
evaluator or caller-supplied proposal. Trusted fixture boundary, not
an authenticated or process-isolated runtime.

Reuse legacy validation, ingest, exact local consistency, existing
unshuffled producer, ML1 support commitment/lifecycle, SC1 sequential
telemetry and NC1 planning. ML1 gains an optional trusted internal
review gate; its default historical behavior is unchanged. For M2/M4,
reuse the M2 path on the arm's own input, restore the actual arm before
making any support digest. No legacy M4 weight rotation. Old absolute
weights remain provenance only; NC1 computes increments against SC1.
The proposed temporary review is staged for ML1 admission, never
stored twice in accepted state. The accepted replay fence equals
the latest admitted batch. Old context/trace window and statistical
telemetry remain explicit; duplication/cost choices for E.2/E.3.

Phase boundaries: PRIOR, PACKET, INGEST, PROPOSAL, LESSON, STATISTICS,
PLAN, COMMIT (initialization has HEADER, CONTEXT_INIT, LAYER_INIT, PLAN,
COMMIT). A single visible legacy Meter records charge deltas by phase,
phase attempt/status, observed scratch high-water and exact boundary
serialized byte/hash artifacts. The ML1 gate uses the same visible
meter for legacy proposal verification. Nested codec/ML1 compatibility
validators use their existing internal meters and are NOT counted in
that visible meter. No claim of exhaustive precharge or scratch.
Receipt names observed counts/work; resource_conformance=false,
full_accounting_verified=false. A phase failure retains the attempted
phase and charges already incurred, accepts no current state, and
never labels prior bytes current. Denied charges are not yet fully
recorded; E.2 must close this gap. Journal and candidate plan are
external lab evidence, not free persistent policy state or next input.
Exact byte capacity is checked on the entire UP1 candidate. Under
pressure return HOLD CAPACITY_REQUIRES_E3. No legacy JSON allocator,
no silent fallback, no recovery. Invalid capacity/limit arguments are
configuration errors before the journal, not accepted transitions.

4096 B is a generous **mechanism lab limit**, not a calibrated candidate
budget. The legacy partial work limit remains a guard, not proof of
total work. The complete pinned 64 public development Lives x 5 arms
x (init + 12 cycles) matrix is a new unpressured transition lab,
not a replay of the archived policy and not a comparative study.
No answer score or held-out cohort. Evaluator-side structural
census reconciles full slots, trace/window and same-input common
base/producer; verify every visible phase tally and exact state hash.
Record candidate selection separately from actual allocation exposure:
none of these vectors is consumed by an allocator in E.1.

## E.1 acceptance

All retained tests plus 16 mechanism methods, normal and optimized
Python. Verify own-input unshuffled production, no old M4 rotation,
scope rollover, provenance, all arms, deterministic replay, atomic
capacity/work stop, malformed/future/foreign/replayed input, old
profile rejection, inconsistency, phase tally, exact layer sizes,
legacy default compatibility and public fixtures. Reconcile all
4,160 complete lab rows and 832 matched contexts per adaptive/
reflective comparison, retain reports with exact digests.
No normative contract, complete resource or isolation acceptance,
runtime adoption, allocation, recovery, capacity freeze or merge.
