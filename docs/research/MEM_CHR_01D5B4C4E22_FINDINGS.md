# E.2.2 — Acceptance and remaining reflective work envelope

Exact parent #24: 88801d9801fbc0b70925a70766ada1ce53157ef6. Public synthetic development only.

| Candidate | Unit methods normal/-O | READY (all) | WORK_BUDGET HOLD | Complete actual chains | Actual chain READY | Max logical scratch |
|---|---:|---:|---:|---:|---:|---:|
| E21 v2 | 313 | 3899 | 261 | 198/320 | 3540 | 52814 B |
| E22 v1 | 321 | 3941 | 219 | 200/320 | 3504 | 62319 B |
| E22 v2 | 324 | 3806 | 354 | 192/320 | 3200 | 57241 B |
| E22 v3 | 324 | 3976 | 184 | 202/320 | 3750 | 56448 B |

All E22 runs reconcile all 4160 receipts and retained E1 state/plan
references; all READY states and plans match E1 exactly, zero unexpected
HOLD. No knowledge score, actual policy allocation, recovery or held-out
evaluation. Do not equate independent post-HOLD reference probes with
actual candidate continuation. The v1 actual chain READY count decreased
relative to E21 despite more independent READY rows. The v2 shared row
pool regressed further: additional token/compose work dominated the
scratch savings. Retain both negative results and their exact commits.

## Selected V3

Execution head be3c3e665c078c5c43f5ea2c29d44c83a1dc37e4; [run 47639711622](https://github.com/OpenRGD/rgd-memory/actions/runs/47639711622).
324 distinct unit methods normal/-O. All three CI jobs SUCCESS.
320 init READY, 3656 operational READY including probes; 3868 actual
chain attempts, 3750 actual accepted chain rows and 292 independent probes
after first chain HOLD. 202 complete actual chains. All 64 chains for each
M0/M1/M3 complete; M2/M4 each 740/832 READY and 5/64 complete chains.
184 WORK_BUDGET HOLD: 92 per reflective arm; no scratch HOLD. Maximum
READY work 99781, maximum logical scratch 56448 B. 2618 descriptor
resolutions, 2618 metadata reuse events, 538 new commitment bindings,
568 digest stores, 538 fresh digest computations and 268 digest hits.
These are event counts, not independent samples or demonstrated benefit.

All old tariff entries remain unchanged and extra modeled rates are
explicit. Original work/scratch/persistent limits 100000/65536/4096 remain.
Prior and current support qualification is independent of pure digest
reuse. Historical and retired metadata still validated before lazy
materialization; reject null prior commitments. Fixed support grammar
emits exact canonical bytes in one pass. No cross-transition cache,
runtime authority or persistent profile change.

### Residual concentration (locally reconstructed from exact v3 archive)

| Cycle | All independent HOLD | First actual chain HOLD |
|---|---:|---:|
| 4 | 36 | 36 |
| 5 | 16 | 0 |
| 10 | 10 | 2 |
| 11 | 8 | 0 |
| 12 | 114 | 80 |
| Total | 184 | 118 |

At cycle 12, 114/128 reflective probes HOLD: LESSON 22,
STATISTICS 26, PLAN 60, COMMIT 6. All 114 reached PROPOSAL,
with average observed phase work PRIOR 18613, PACKET 8562, INGEST
15284, PROPOSAL 17876; LESSON 32171 (censored if stopped there).
These are descriptive conditional means of failing rows, not
uncensored phase cost estimates or real CPU measurements. The 114
cut-12 HOLD count is unchanged across E21 v2 and all E22 candidates.
This is a residual structural work-envelope blocker, not evidence that
reflection is inferior.

## Next proposed increment

**E.2.3 — Censored Work Envelope & Review-Admission Cost Decomposition.**

Before changing the allocator, use a separately labeled public-development
diagnostic observer to characterize the full would-be phase work for the
fixed rows that hit the operational ceiling. The diagnostic must never
accept a candidate state, continue a failed chain, or change the 100000
operational limit. Bound diagnostic work and scratch independently,
record failure/overshoot evidence, retain exact E1 state/plan
comparison only as observational evidence, no score or new cohort.
Disaggregate prior, changed-review qualification, repeated support,
historical metadata, plan framing and commit. Quantify complete work
demand and structural duplication; evaluate common algorithmic
remediation only against the original operational ceiling.
No per-arm budget uplift, retrospective tariff discount or protocol freeze.
Full accounting, observer/heap/CPU and isolation certification remain
open. E.3 remains HOLD until operational feasibility is demonstrated.

## Evidence retention

All three original ZIPs, entry hashes, raw gzip digests and complete unique
inventories were checked in a local container. Exact summaries/manifests
are committed; full raw reports are retained in Actions artifacts (90
days) and separately downloaded ZIP copies, not raw Git blobs.
Final evidence-only commit does not change executed source/tests or
rerun the experiment; cited CI applies to the exact execution head.
