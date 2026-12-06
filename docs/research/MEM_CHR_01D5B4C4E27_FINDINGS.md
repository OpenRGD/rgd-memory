# E.2.7 — Independent declared accounting and four-Life feasibility review

Exact parent #29: 5ef1704ea5411ba9e167ce217b4d469822c34f06; selected operational E26 V1 unchanged.
Execution 3c5c42ab514c4171b1de7a87bcaf98c7a9630456, [run 47668658562](https://github.com/OpenRGD/rgd-memory/actions/runs/47668658562).
389 distinct unit methods normal/-O, all three jobs SUCCESS. Initial run
47668516630 failed only in summary assembly (manifest key mismatch); both
unit jobs passed, no artifact published. The correction changes only
the export field and documentation, not the policy, tariffs or checks.

## Independent arithmetic

A standard-library-only verifier (no policy/meter/candidate import)
replays all 4160 archived receipt identities and 32320 phases, accepted
and denied reservations, primitive/model sums, scratch continuity,
archived E1 state/plan pins and actual-chain prior digest/length binding.
All 4152 READY and eight final-COMMIT HOLD agree; 312/320 actual chains.
153238799 accepted-row units, 154026467 all observed units (including
censored prefixes). All 12 historical tariff JSON tables checked:
132 selected labels, 97 exercised with accepted calls, 35 unused.
The unused entries are retained historical labels, not evidence that
unexercised algorithms or missing coverage have been certified.
Every declared SHA byte/call and stream-part inventory reconciles:
16148169 processed byte units, 16252959 full canonical payload byte
units, 104790 shared prefix bytes, 30180 hash tariff admissions.
These numbers are declared/receipt-reconciled byte work, not separately
instrumented OpenSSL reads or hardware I/O. Complete primitive coverage
remains unverified. Independence of implementation, not external human
review.

## Exact commit schedule and non-accepting observations

For the selected path, SC1 length plus 8 determines UP1 length n, SC1
stream part count plus 2 determines final f. Declared schedule:
phase entry 16, up.pack 16, closure check 64+4f, fragments 32+4f,
compose 32+n, emit 16+2n, hash 32+2n, final write n, mark 16.
Therefore W_commit = 6n + 224 + 8f. All 4152 accepted COMMITs match
exactly. Predicted full work on all eight held rows matches the complete
non-accepting diagnostic. Independent local reproduction from original
archive confirms the same 4152 accepted formulas and all 32320 phase
hash/stream inventories.

| Life (prefix) | n | f | M2 full work | M4 full work | First denied operation |
|---|---:|---:|---:|---:|---|
| l0c4bbd3 | 1388 | 47 | 102147 | 102138 | hash.bytes |
| l2e7c198 | 1470 | 52 | 107660 | 107649 | e21.compose |
| l41eeb61 | 1391 | 47 | 101231 | 101222 | final persistent write |
| l853d613 | 1318 | 48 | 101354 | 101341 | hash.bytes |

8/8 held rows complete in diagnostic, 4/4 paired M3 controls complete,
12 original prefixes/full receipts and E1 hypothetical digest/length
bindings reconciled. The 12 plain diagnostic paths match the attributed
paths on each timed and traced repetition. No accepted state or chain
continuation. No changes to 100000 operational work, 65536 logical
scratch, 4096 lab cap; 250000 is diagnostic only. Full held work:
min 101222, median 101746, mean 103092.75, max 107660; total excess
24742, max excess 7660 (7.115% of the worst full cost). Six cases have
excess <=2147; the worst pair belongs to one Life. M3 control work
min 36817, median 37637, mean 37639, max 38465.
Local verification of the downloaded diagnostic ZIP checked all eight
exact denial prefixes, four complete READY receipts, 96 phase group
partitions, 12 commit predictions and reference/nonacceptance bindings.

## Necessary work vs engineering opportunity

Mean held declared family costs (exclusive, not safely removable):

| Family | Mean units |
|---|---:|
| Other modeled | 52717.25 |
| Hash | 27137.25 |
| Emission | 10091.00 |
| Legacy declared | 7457.00 |
| Parse | 4266.50 |
| Composition | 1423.75 |
| Total | 103092.75 |

Worst fixed row: precommit 98200, commit 9460, of which compose 1502,
emit 2956, hash 2972, final write 1470, all other structural/phase
charges 560. At the retained exact emission/hash/write path those three
byte operations alone cost 7398. Even hypothetically removing all 2062
other COMMIT charges (not authorized, not assumed redundant) leaves
105598 total, 5598 over the current limit. Reducing fragment count
52 to 3 alone would save just 392 declared units at the current schedule.
The final denial does not prove that commit logic caused all excess.
This is a constrained cost identity, not a proof of an irreducible
lower bound for alternative algorithms. Earlier representation and
support costs must still be examined if the current hard engineering
cap remains mandatory. Different SHA payload prefixes are distinct
commitments: identical nested content alone does not permit skipping
a full hash. No waiver of digest or final write.

## Exploratory physical measurement, not calibration

One hosted runner: Intel Xeon 6975P-C, x86_64, CPython 3.12.3, Linux,
4 visible CPUs. For each of 12 exact rows one warmup, five CPU/wall
samples without stack attribution or allocation tracing, then a separate
tracemalloc observation and one full-attribution timing. Every repetition
is non-accepting and has identical phase receipts and hypothetical
hashes. Timing includes Python policy and ordinary ledger/receipt work;
the observer-stack sample is separate. No fresh subprocess per sample,
CPU pinning/frequency control, whole-system RSS or energy measurement.

| Quantity (median of per-row medians unless noted) | Eight reflective residuals | Four M3 controls |
|---|---:|---:|
| Modeled full work median | 101746 | 37637 |
| CPU median | 6.306 ms | 2.829 ms |
| Wall median | 6.311 ms | 2.834 ms |
| CPU range of row medians | 6.226–6.673 ms | 2.824–2.839 ms |
| Traced Python peak median | 157571 B | 94063.5 B |
| Traced peak max | 163215 B | 94407 B |
| Median ns per modeled unit | 61.997 | 75.176 |
| Single full-attribution / plain CPU median ratio | 1.960 | 1.904 |

Ratios of cohort means: modeled work 2.739x, observed CPU 2.255x.
This selected small matched development sample shows an association
but not a validated universal conversion. The pooled descriptive
Pearson coefficient 0.99978 is dominated by separated cohorts;
within four M3 controls it is -0.147. Do not fit or infer a calibrated
CPU budget from these values. Maximum logical scratch in the held
diagnostics 57410 B is not an actual memory maximum. Tracemalloc tracks
Python allocations during the traced path (including ledger/receipt
objects), excludes already allocated inputs and nontracked native
memory; 163215 B is not process RSS or a policy scratch failure. Full
observer measurement is nearly 2x on this runner, but only a single
sample per row. No measurement on Paky-01 or robot hardware.

## Scientific accounting review

1. **Declared arithmetic — PASS.** Every historical rate remains
   unchanged, every declared admission/denial and SHA inventory
   reconciled. The result supports reproducibility of modeled work
   under a fixed implementation and tariff version.
2. **Completeness — HOLD.** The original E2 specification explicitly
   describes the supplemental table as candidate bounded-domain call
   tariffs, not certified CPU bounds. The legacy facade meters named
   wrappers and selected primitive charges inside the retained
   validator, not each actual Python operation. Native JSON, sorting,
   dict/hash lookups and SHA library operations have modeled proxies;
   there is no independently instrumented full primitive/call-site
   coverage. Unused labels do not imply a missing operation or prove
   all operations are metered.
3. **Physical equivalence — HOLD.** The sum combines semantic scalar,
   dependency and byte rates; read/write units are logical traffic,
   and final write is a modeled persistent byte charge, not measured
   disk I/O or fsync. The phase meter reserve/retain accounts logical
   buffers, conservatively including some duplicated ownership; it
   does not account for all Python/allocator/native/observer heap.
   Scratch 65536 is not a physical RSS ceiling.
4. **Protocol fitness — HOLD.** 100000 was retained from earlier
   synthetic development; the present evidence does not establish a
   physical or application-latency target for that number. Fixed
   equal numerical limits are meaningful for engineering comparisons
   within a locked tariff version, but do not alone prove equal actual
   compute or energy. Eight holds are all reflective (four paired
   Lives, 60/64 complete M2 and M4 chains versus 64/64 M3).
   Complete-case selection would introduce treatment-dependent
   missingness; no omission or conditional comparative score allowed.
5. **Independent external review — HOLD.** Separate verifier source
   and replay are independent of policy implementation. They were
   developed in the same project and task; no external human scientific,
   resource or security reviewer has approved this result.

Relevant retained sources: [E2 contract](MEM_CHR_01D5B4C4E2_PHASE_METERING.md);
`mem_chr_01d5b4c4e2_meter.py` (PhaseMeter.model/charge/scratch/reserve/retain);
`mem_chr_01d5b4c4e2_legacy.py` (retained semantic facade);
`mem_chr_01d5b4c4e26_closure_reuse.py` (bounded canonical ingress and
borrowed spans); `mem_chr_01d5b4c4e26_closure.py` (_finish logical write).
None is changed by this increment.

## Prospective decision and target-hardware calibration

Keep current operational acceptance HOLD at 4152/4160, 312/320.
Do not start E.3 or another blind codec loop. Recommend
**E.2.8 — Target Hardware Calibration & Prospective Budget Decision**.
First predeclare common resource objectives (latency/CPU-time percentile,
memory/energy and safety constraints appropriate to the target robot),
fixture selection/measurement repetitions and validation protocol.
Measure on Paky-01 (Intel N150) and a controlled reference environment:
pinned source/runtime, isolated worker, cold/warm repetitions, separate
phase/observer timing, process RSS/native and traced allocations,
source traffic and persistence where implemented. Include all five arms
and representative public-development complexity, separate calibration
and validation subsets selected prospectively, no protected cohort,
no new comparative scores. Review mapping from declared primitive
classes and actual bottlenecks; preserve resource-specific ceilings
rather than assume one scalar captures them. Record OS/environment,
CPU frequency/governor and instrumentation overhead. Validate held
and non-held cases without tuning to the four residual Lives.

Two paths after owner and independent scientific/resource/security
review:
A) retain 100000 as hard engineering gate; one common proven structural
remediation must satisfy 4160/320 and all exact references.
B) if the calibrated workload calls for a different common envelope,
propose a versioned prospective protocol amendment with documented
physical basis, reviewer approval and full public-matrix rerun. Never
set a new ceiling just above 107660 to erase the failures. Retain all
prior negative evidence and existing caps until explicitly authorized.
No new numerical limit proposed, no tariff rate changed, no waiver.
E.3 and comparative execution remain HOLD under current protocol.

## Retention

Original selected E26 source archive and successful E27 ZIP downloaded,
SHA-256 and exact entries/unique inventories checked locally. Git
retains a compact derived summary, exact original hashes/lengths and
decision gates. Original full summary (78578 B) and raw detailed
archive remain in the 90-day Actions artifact and the verified
downloaded ZIP; not raw Git blobs. Final evidence-only commit does not
change executed diagnostic source/tests or rerun CI.
