# MEM-CHR-01D.5B.4A — Baseline audit evidence and disposition

**2026-12-03. Public development resource characterization, no knowledge scoring.** Exact execution head 48404412caf6988e22f91d63afe09cf10a222305; [run 47128364923](https://github.com/OpenRGD/rgd-memory/actions/runs/47128364923), job 144330907875, attempt 1. 175 unit methods (7 new, 168 retained), normal/-O, PASS. The fixed audit completed successfully, including expected resource HOLDs. This does not certify the accounting model or policy readiness.

[Original summary](../../research/mem_chr_01d5/resource-audit/runs/47128364923-1/summary.json) and [retention record](../../research/mem_chr_01d5/resource-audit/retention.json). The original ZIP [artifact 15734701118](https://github.com/OpenRGD/rgd-memory/actions/runs/47128364923/artifacts/15734701118) was downloaded and independently verified: ZIP SHA-256 f05976edd15aed37f9fa509f95afb5052faa4ba0bb91da18c89f92d52eb384cd; report.json 1,351,354 bytes SHA-256 a18754348d2ed1be18d1fef6ac52e4eabfe8188b64701a7b3c679cfb7827059b; summary.json 5,584 bytes SHA-256 ebbb54bc24270de1f5885227168eb0b0e7fdea372cbf849edb4a1de0b12d9ba5. Exact summary retained in Git with matching runner blob ID. The raw report remains in the verified workflow artifact, not duplicated in Git; artifact retention is 90 days. All values below derived from that original report. No rerun or selection of results.

## 1. Structural feasibility census

All 64 public development Lives, 768 cycles, exact policy-tape byte hashes matched B.1 manifest. No reference questions or answers used for retention scoring. Canonical neutral envelope includes common state metadata and exact eligible references, but no optional window/traces/review. The latest factor floor is a hypothetical obligation, not approved retention policy.

| Envelope | Min bytes | Median bytes | Max bytes |
|---|---:|---:|---:|
| Empty slots, common metadata | 464 | 645 | 838 |
| Latest eligible factor and roots | 708 | 891 | 1090 |
| Full exact neutral state | 708 | 1432 | 2096 |

Median full state over checkpoints only = 1600.5 bytes. Diagnostic application of unchanged protocol formula:

| Hypothetical mandatory floor | Low | Medium | High | Strictly increasing? |
|---|---:|---:|---:|---|
| Common metadata only | 896 | 1024 | 1344 | Yes |
| Latest factor + root closure | 1152 | 1152 | 1344 | No |

Both floors fit across all development cycles at their respective low value; all 64 development Lives exhibit pressure at medium. The second formula collapses Low and Medium: cannot accept calibration. First formula is structurally feasible, but not operationally accepted; 1024-byte probe already has multiple computation HOLDs. Values are diagnostic only. Define mandatory schedule and resolve feasibility before B.4B/B.4D. No final capacity selected.

## 2. Fixed pressure probes

Two predeclared public Lives, all five arms, fixed 1024/2048/8192-byte caps, six cycles plus initialization. 210 planned rows (including 30 initializations); 180 executed, 168 READY, 12 HOLD, 30 explicitly not executed after HOLD. No unexplained audit ERROR. All 180 executed rows have exact state/receipt/source agreement between separately instrumented and isolated runs and declared charge/I/O reconciliation. The negative control also failed closed as MANDATORY_ENVELOPE. These are engineering feasibility probes, not a comparative knowledge experiment.

| Cap | READY incl. init | HOLD | Not executed after HOLD |
|---|---:|---:|---:|
| 1024 | 44 | 6 | 20 |
| 2048 | 54 | 6 | 10 |
| 8192 | 70 | 0 | 0 |

All 12 HOLDs are WORK_BUDGET with no accepted current state, despite empty neutral envelope fitting (559–817 bytes). Charged work at arrest ranges 99,543–100,000. Ten last rejected reservations are Meter.size line 92; two are known_answers line 285. At those arrests Meter.size recursive invocation counts range 4,152–5,579; these are function invocations, not full independent state serializations. See original report for each trace.

| Slot / roots | Arm | Cap | Cycle | Minimum envelope | Work at HOLD |
|---|---|---:|---:|---:|---:|
| 0 distinct | M2 | 1024 | 2 | 559 | 99995 |
| 0 distinct | M4 | 1024 | 2 | 559 | 99995 |
| 0 distinct | M1 | 2048 | 5 | 817 | 99990 |
| 0 distinct | M2 | 2048 | 4 | 731 | 99990 |
| 0 distinct | M3 | 2048 | 5 | 817 | 99999 |
| 0 distinct | M4 | 2048 | 4 | 731 | 99749 |
| 8 shared | M1 | 1024 | 3 | 622 | 100000 |
| 8 shared | M2 | 1024 | 3 | 622 | 99996 |
| 8 shared | M3 | 1024 | 3 | 622 | 99543 |
| 8 shared | M4 | 1024 | 3 | 622 | 99996 |
| 8 shared | M2 | 2048 | 4 | 665 | 100000 |
| 8 shared | M4 | 2048 | 4 | 665 | 100000 |

A feasible storage envelope does not prove a feasible algorithm under the current work cap. This failure is not a lost-answer result or evidence for/against Oneiric. M0 had no HOLDs in these probes; M1/M3 each 2, M2/M4 each 4. Unequal completed trajectories preclude direct sum comparisons at tight caps. Do not drop these holds or increase a particular arm budget.

## 3. Physical resources vs modeled tariffs

All 180 invocations have observed per-worker Linux rusage from a fresh trusted parent with one reaped child. CPU range 47.956–61.655 ms, total worker CPU 9.303744 s, peak resident size range 25,476–25,848 KiB. Includes interpreter imports/startup and seccomp; not portable hardware performance or energy. Parent/IPC overhead recorded separately. At 8192 bytes every arm has identical inventory of 14 invocations (2 initializations, 12 cycles):

| Arm | Total modeled units | Largest serialized state bytes | Mean worker CPU ms |
|---|---:|---:|---:|
| M0 | 260184 | 2051 | 49.914 |
| M1 | 260184 | 2051 | 49.677 |
| M2 | 361602 | 4003 | 50.511 |
| M3 | 275504 | 2246 | 49.954 |
| M4 | 362108 | 4002 | 50.448 |

M2 uses 31.25% more modeled units than M3 in this fixed probe inventory, and larger retained metadata. Physical CPU differences are small relative to worker startup; these measurements are not evidence of a calibrated relation between modeled operations and CPU. No statistical inference. Do not compare resource totals of partially completed trajectories or generalize to real robot resource costs.

## 4. Audit disposition and remediation queue

All successful charge events, serialized lower bounds and source bytes reconcile in the instrumented copies. This verifies declared reservations, not complete logical accounting. Static gaps remain: policy add_factor computes expected before predicate charge (248–250), make_review selects trace dependencies before charge (357–358), fit creates/sizes candidate before scratch check (492), metadata/JSON/collection traversal and IPC/bootstrap lack a uniform exact operation ledger. The logical scratch cap is not peak RSS. Diagnostic-phase resource stress coverage was not included in this pressure matrix; prior B.3 diagnostic unit tests remain retained. No full resource certification.

Recommended next **B.4A.2 — Bounded Allocator & Metering Remediation**: preserve this baseline; version common serializer/size accounting with incremental or cached exact size deltas (charge cache and validation), deterministic feasible fallback under work reservation, earlier precharge and scratch admission, identical accounting boundaries for every arm; record all failed attempts and include diagnostic phase stress. Reconcile resource limits and protected-envelope policy with the actual protocol rather than altering the primary endpoint. Re-run the fixed resource probes and independently audit new code, retaining both raw runs. Then B.4B calibrate, B.4C methodological review, B.4D freeze/custody. **HOLD comparative execution**. Independent review, metering completeness, operational feasibility and protected custody remain open. No new normative contracts, held-out data or knowledge scores.
