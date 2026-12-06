# E.2.5 — Residual final-cut diagnostic and operational closure disposition

Exact parent #27: dae2faf2899337d2892259acc68d95332194734a. Public synthetic development only.

## Diagnostic characterization (PASS)

[Run 47658699440](https://github.com/OpenRGD/rgd-memory/actions/runs/47658699440), exact head f7949d9d1f094ec147433623a57add523d53ffad.
354 distinct tests normal/-O. All 192 observations complete: 32 original
E24 V2 WORK_BUDGET HOLD, 96 other reflective final-cut READY rows and
64 M3 final-cut READY controls. All 4160 source identities reconciled,
32 original denial prefixes and 160 complete READY receipts match.
Hypothetical E1 state/plan digest and length matches: 192/192.
No secondary censoring, fault, state acceptance or diagnostic continuation.
Diagnostic work ceiling 250000 only; original scratch 65536, lab cap
4096 and operational work 100000 unchanged.

| Original stop | Rows | Min full | Median full | Mean full | Max full |
|---|---:|---:|---:|---:|---:|
| PLAN | 8 | 109286 | 110525 | 111764.25 | 116720 |
| COMMIT | 24 | 100034 | 102749 | 102837.17 | 105519 |
| All HOLD | 32 | 100034 | 104428.5 | 105068.94 | 116720 |

Fixed worst E23 Life l2e7c198cf60aacc0c395e1f3a7639c94 / M2 / 12 now
requires 116720 complete E24 V2 work, versus 147156 in E23. Need
16720 fewer units (14.32% of this full demand) for original feasibility.
Worst phase costs: PRIOR 25183, PACKET 9338, INGEST 9823, PROPOSAL 9798,
LESSON 35928, STATISTICS 3758, PLAN 13780, COMMIT 9112. Mean final-cut
HOLD phase costs: LESSON 30717.44, PRIOR 22754.62, PLAN 12281.31,
INGEST 9819.75, PROPOSAL 9182.81, PACKET 8947.50, COMMIT 8015.12,
STATISTICS 3350.38. The final stop is not proof the final phase caused
the entire gap. Local verification of both original downloaded artifacts:
192 exact prefix/full receipt matches and exclusive primitive group
partitions; original hashes and inventories pinned in manifests.
These are modeled work costs, not measured CPU or safely removable cost.

## Operational remediation

| Candidate | Unit methods normal/-O | READY | Work HOLD | Actual complete chains | Max logical scratch |
|---|---:|---:|---:|---:|---:|
| E24 V2 | 346 | 4128 | 32 | 288/320 | 57771 |
| E25 closure v1 | 361 | 4140 | 20 | 300/320 | 59035 |
| E25 closure v2 | 364 | 4142 | 18 | 302/320 | 57686 |

V1 [47659593578](https://github.com/OpenRGD/rgd-memory/actions/runs/47659593578):
minimum-spelling canonical ingress, reused exact descriptor strings,
fixed support-row emission, actual SHA prefix fork and capacity closure
before final materialization. Recovers 12 original residual rows;
mean matched reduction 2789 declared units. V2 additionally splices only
terminal retirement change, reuses already qualified digest tokens in
new lesson rows, and makes fork reservations and completed artifact
publication atomic. Adds tests for partial proposal denial.
No old rate changed, all new operations charged; no change to gate,
current qualification, persistent bytes, digest or final write semantics.

## Selected V2

Exact execution head 3df6dac88aabe05cff8483741244f8b2849757d6.
[Run 47660063586](https://github.com/OpenRGD/rgd-memory/actions/runs/47660063586):
all three jobs SUCCESS; 364 distinct unit methods normal/-O.
4160/4160 reference and receipt rows, 4160/4160 boundary-artifact row
comparisons, all 192 diagnostic comparisons reconciled. Every accepted
state/plan matches E1. All emitted phase artifacts match E24 V2 or its
completed E25 diagnostic receipts. For HOLD, check only the emitted
artifacts and full completed phases; do not claim absent artifact match.
All 320 actual chains reach cycle 12; 302 complete, 4142 actual accepted
rows (320 init, 3822 operational), no post-HOLD reference probes.
M0/M1/M3 each 832/832 READY and 64/64 complete chains; M2/M4 each
823/832 READY and 55/64 complete chains. 18 WORK_BUDGET HOLD at cycle 12,
16 COMMIT and 2 PLAN. Exactly nine paired Lives fail for both M2/M4.
14/32 E24 residual failures recovered; matched work savings on recovered
rows min 3150, max 3680, mean 3433.714285714286 units. No v1 READY
regression. 280 complete SHA fork events. Max READY work 99798 and
max logical scratch 57686 B. No scratch HOLD or unexpected fault.
Original limits 100000/65536/4096 remain unchanged.

Worst fixed row still HOLD: 97483 accepted charges before denial, NOT
full work. Completed phase costs PRIOR 23690, PACKET 8823, INGEST 9823,
PROPOSAL 8982, LESSON 33869, STATISTICS 3986; PLAN 8310 censored,
COMMIT not entered. The remaining uncensored candidate work is unknown.
The 18 exact identities and observed stops are frozen in
closure/residual-final-cut.json. This is not a second comparative cohort.

## Disposition and next development

PASS diagnostic characterization, canonical closure mechanisms, atomic
fork/retirement conformance and reference/boundary checks.
HOLD complete operational feasibility (18 rows, nine paired Lives),
E.3 and comparative execution. No inference of policy quality or real
CPU/RAM efficiency, no allocator, recovery, scores, held-out cohort,
freeze, merge or deployment. Full tariff, observer, heap and independent
isolation review remain uncertified.

**E.2.6 — Residual Nine-Life Work Closure & Final Operational Acceptance.**
Use the pinned 18 residual rows and paired controls to identify the
remaining complete demand, without broad speculative codec rewrites.
Distinguish exact semantic closure from repeated commitment serialization;
any candidate must preserve the gate and every digest and final write.
Do not discount tariffs, omit boundary hashes or transfer work outside
accounting to pass. Use a single bounded non-accepting diagnostic of the
residual path if needed; then run the same full 4160-row operational matrix
and require all 320 actual complete chains before E.3. No expansion of
the frozen development universe.

## Evidence retention

Original E24 source, E25 diagnostic, v1 and v2 ZIPs locally downloaded,
SHA-256 and exact unique inventories verified. On both closure runs
all phase artifact comparisons independently repeated against the
original and diagnostic artifacts, accepted hash/plan bindings checked,
and HOLD atomicity verified. Exact closure summaries/manifests in Git;
diagnostic compact derived summary and pinned full original hashes in
Git. Full row archives and original full diagnostic summary remain
in 90-day Actions artifacts and downloaded ZIP copies, not raw Git
blobs. Final evidence-only commit does not change executed sources/tests
or rerun the experiment; cited CI applies to the exact execution head.
