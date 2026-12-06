# E.2.8 — Target Hardware Calibration & Prospective Budget Decision

Exact parent #30: f51d167b36af3086777821ec3d9f5a8dc58354ca.
Selected E26 V1 source and 100000/65536/4096 operational limits unchanged.
E.3 and comparative execution HOLD. This increment commissions measurement,
not a new operational resource envelope.

## Prospective design

Use the original 64 public Lives and all eight strata. Rank by
SHA256("E28-HARDWARE-V1|" + Life), then Life, within each stratum.
First four are calibration and last four validation, no outcome or work
based selection. All five arms, fixed cycles 1, 4, 7, 8, 12; 800 independent
reference-prior transitions in each split. The smoke subset is the first
calibration Life of each stratum, all five arms at cycle 12 (40 rows).
Neither smoke nor old four-Life diagnostic is a calibration fit.
Validation data must not be used to fit or choose the scalar mapping.
No protected/evaluation cohort, no comparative knowledge score.
This is engineering resource characterization, not independent samples
of robot behavior or a chain acceptance experiment.

A fresh staged Linux x86_64 process receives only canonical prior and
current packet. Reuse the B.3 seccomp default-deny bootstrap with the
one additional getrusage syscall for peak process accounting; stage
only the exact static import closure from the pinned parent Git blobs
and the worker from the clean execution commit. No generator, oracle,
source port, network, filesystem access after lockdown, fork or exec.
Probe these boundaries before the matrix. This is trusted bootstrap,
not an externally certified adversarial sandbox. Serial worker with
nice +10, optional worker-only affinity, 25ms intercase rest, original
5 CPU-second/256 MiB address-space worker guardrails and 20s IPC deadline.
No sudo, packages, governor changes, CAN, peripherals, services,
deployment or actuation. Run only on a stationary robot / quiescent
lab host, not during safety-critical operation.

Measure each case's first plain non-accepting diagnostic call after
fresh imports/lockdown (cold execution, NOT full startup), separate
bootstrap wall time, one warmup and five warm timings. No shared policy
state, each repetition uses the same prior/packet. Compare all phase
receipts and hypothetical state/plan digests. Measure traced Python
allocation peak separately; record process peak RSS via getrusage
before/after plain samples, after tracing, and after all instruments.
RSS peak is cumulative highwater including interpreter, ordinary ledger
and receipt objects; not incremental policy memory. Separately profile
phase times with sys.setprofile and measure one attributed observer
call; neither instrumented timing enters the fit. Preserve faults,
secondary censors and not-run rows; do not fit incomplete data.
No measured persistent IO (write is logical), no measured source
traffic beyond existing zero counters, no energy attribution. Record
readable energy sensor availability, not joules per operation. Host
CPU model, kernel/Python, CPU affinity, governor/frequency snapshots,
memory and load averages retained. No hostname or credentials.

The parent verifies E1 reference replay and independently reconciles
the declared ledger using E27. Each diagnostic has the fixed 250000
work ceiling solely for non-accepting observation; original operational
100000 remains the gate. Retain all original negative evidence.
Report cold/warm distributions, process RSS and traced peaks,
modeled full work, logical scratch and observer ratio by arm/cycle;
raw sample repetitions and phase profiles remain in evidence.

## Candidate objectives and prospective decision

Propose for owner review (not approved safety or scheduling objectives):
an asynchronous standalone research memory worker at nominal 5 updates/s,
mean warm CPU <=20ms (illustrative 10% of one core), warm wall p95 <=50ms,
plain peak process RSS <=64 MiB. The robot's actual integration cadence,
concurrency, latency/energy/safety constraints must be reviewed before
adoption. Do not equate any diagnostic guardrail with robot safety.
A measured smoke run is commissioning only. CI host is not Paky-01.

Fit a nonnegative affine CPU-time model to the complete 800 calibration
row medians. Preserve coefficient/maximum calibration actual/predicted
ratio (descriptive, not a confidence guarantee). Freeze calibration
archive hashes, split, source and environment before validation; require
an explicit review reference in a lock. This string is custody metadata,
not authenticated external approval. The validation run evaluates the
frozen fit on the other 800 rows, reports errors and envelope violations
by arm/stratum without refitting. No automatic work-ceiling decision,
even if all illustrative objectives pass. Full primitive coverage,
native/RSS/energy/isolation, actual robot workload and external owner/
scientific/resource/security approval still required. If the existing
cap stays, common exact-reference remediation still required. If a
new common resource envelope is supported, version protocol prospectively
and rerun full 4160/320 matrix under explicit approval. Never choose a
ceiling merely above the observed worst residual 107660.

## Target execution

Use a clean detached checkout of the exact tested E28 execution commit.
Requires Linux x86_64, CPython >=3.10, git and existing libseccomp.so.2.
No installation or privilege escalation in runner. Output directory must
be new and outside repo. Smoke first; stop on any fault. Then calibration
only, retain summary/manifest/split/rows and supply archive for review.
Do not run validation until calibration fit and review lock are frozen.

Example (from checkout root):

    python3 tools/audit_mem_chr_01d5b4c4e28.py --split smoke --out "$HOME/rgd-memory-e28-smoke"
    python3 tools/audit_mem_chr_01d5b4c4e28.py --split calibration --out "$HOME/rgd-memory-e28-calibration"

After review (not now), generate a lock with
tools/freeze_mem_chr_01d5b4c4e28.py and use --split validation
--validation-lock <lock>. No approval inferred from the runner's output.

## Commissioning correction before target measurement

Initial run [47673906757](https://github.com/OpenRGD/rgd-memory/actions/runs/47673906757), exact 30f8bd482d05a01396c7d9286c4f8fa1230fccf4: 393 tests normal/-O, 40/40 complete smoke diagnostic rows and all eight sandbox checks. The independent downloaded archive has 74/200 warm process-CPU intervals above enclosed wall time; getrusage peak RSS is identical 125763584 B before and after the plain calls across all 40 workers. These are measurement-quality warnings, not operational resource findings. A Linux fork/exec inherited highwater or clock accounting issue cannot be excluded. Retain the entire first artifact and do not use it as calibration. No target data has been collected.

V2 measures thread CPU as primary (single thread verified), process CPU as secondary, with clock implementation/resolution and an explicit enclosed-wall tolerance. Invalid primary samples block fitting and validation, never dropped or clamped. The parent samples post-exec VmHWM/VmRSS from /proc at IPC pauses before any measurement, after plain, after trace and after all instruments. This is the primary process RSS measure; getrusage remains secondary. Checkpoint IPC is outside timed intervals. Calibration requires a complete, clock-valid same-environment smoke archive. The validation lock binds worker scheduling, protocol and tariff hash in addition to prior pins. No algorithm, tariff, sample split or candidate objective changed. Supersede the target commands above with:

    python3 tools/audit_mem_chr_01d5b4c4e28.py --split smoke --out "$HOME/rgd-memory-e28-smoke"
    python3 tools/audit_mem_chr_01d5b4c4e28.py --split calibration --smoke-dir "$HOME/rgd-memory-e28-smoke" --out "$HOME/rgd-memory-e28-calibration"

Use the same detached execution commit and worker scheduling for both. Validation only after review and a frozen lock.

## Commissioning result and next operator action

[Hosted commissioning findings and exact target handoff](MEM_CHR_01D5B4C4E28_FINDINGS.md). V2 selected. Target N150 not yet measured; no prospective budget decision approved.
