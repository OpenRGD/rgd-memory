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
