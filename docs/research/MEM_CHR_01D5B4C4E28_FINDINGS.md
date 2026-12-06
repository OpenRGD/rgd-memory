# E.2.8 — Measurement commissioning, frozen split and target handoff

Exact parent #30 f51d167b36af3086777821ec3d9f5a8dc58354ca. No selected operational source, work tariff,
work limit, logical scratch or capacity changed. Public development only.
No target hardware measurements, no approved physical budget.

## Prospective sample and custody

32 calibration Lives and 32 disjoint validation Lives (4 each per
stratum), all five arms and cuts 1,4,7,8,12 = 800 cases each.
40 smoke cases are a deterministic subset of calibration, one Life per
stratum, cycle 12. Exact split.json from both CI artifacts identical,
3296 B and SHA-256 4b5582864f6971e06fa9d325e2af108e0e792da2a4bd0aac6a83b72e67d083ce.
The canonical no-newline split identity is 0a9584d1ab380271ad9893e0c732f9951aff0a822b05f02ffb5b917b5699749a.
No validation measurements or fit were run. Four residual Lives were
not given special selection weight; the worst pair is in smoke by
the predeclared hash order. No protected cohort or scoring.

## Commissioning outcomes

V1 30f8bd482d05a01396c7d9286c4f8fa1230fccf4,
[run 47673906757](https://github.com/OpenRGD/rgd-memory/actions/runs/47673906757):
393 distinct test methods normal/-O, 40/40 complete diagnostic cases.
Retained as instrumentation caution: identical getrusage initial and
post-plain highwater 125763584 B for all 40 processes; 74 of 200 warm
process CPU intervals exceed wall time. Neither is accepted as a
physical calibration measurement. The V1 archive is retained.

Selected V2 db5d92bda60867e08238fa74dcb6509eec6831d4,
[run 47674262265](https://github.com/OpenRGD/rgd-memory/actions/runs/47674262265):
394 distinct unit methods normal/-O, all three jobs SUCCESS.
40/40 cases complete and all E1 hypothetical digest bindings;
200 warm samples, 40 cold samples, 320 phase timings, 160 parent
process snapshots, nine matching repeat observations per row plus
original cold observation. All 8 sandbox probe checks pass; 32 staged
file blobs including worker; all snapshots single-thread. Zero primary
clock samples over enclosed wall + predeclared tolerance. Secondary
process CPU clock still diverges in 189/240 cold/warm samples. Retained
explicitly, excluded from fit. Primary thread clock and wall passed
the basic consistency check, not hardware clock certification.

| Hosted reference only | V2 observed result |
|---|---:|
| CPU | AMD EPYC 9V74, 4 visible CPUs |
| Python | CPython 3.12.3 |
| Warm thread CPU p95 (200 samples) | 7.247 ms |
| Warm wall p95 (200 samples) | 7.252 ms |
| Warm thread CPU mean (200 samples) | 4.157 ms |
| Cold call wall median (40 cases) | 3.307 ms |
| Worker bootstrap wall median | 94.708 ms |
| Worker post-exec plain VmHWM max | 24240128 B (23.12 MiB) |
| getrusage secondary highwater | 126050304 B (identical) |
| Traced Python peak max | 164087 B |
| Logical scratch max | 57410 B |
| Full modeled work range | 30487–107660 |
| Full diagnostic work >100000 | 2/40 |
| Attributed observer/primary warm CPU ratio median | 1.943 |

The memory snapshots distinguish the worker's post-exec process highwater
from inherited/cumulative getrusage effects; parent reads /proc at
blocked IPC checkpoints, outside timings. VmHWM includes interpreter,
ordinary ledger and receipts; it is not incremental policy RAM. CPU
primary is single-thread time; wall includes scheduler effects.
Different hosted CPU environments on V1/V2: do not compare performance
across these runs. Bootstrap is separate and substantially longer than
one warm invocation; the candidate 50ms objective applies to warm work,
not repeated interpreter launch. No energy measurement, real persistence
or source I/O, controlled physical workload, actual target N150 latency,
full primitive coverage, security or scientific certification.

## Target operator handoff

Use stationary Paky-01, outside safety-critical operation. No services
stopped or deployment, actuator, CAN, governor or package changes.
No direct access to the target in this development session. Operator
must run the exact tested V2 head (not the later evidence commit).
Linux x86_64, CPython >=3.10, git and existing libseccomp.so.2 required.
New checkout and output outside it:

    mkdir -p "$HOME/openrgd"
    git clone --single-branch --branch research/mem-chr-01d5b4c4e28-hardware-calibration https://github.com/OpenRGD/rgd-memory.git "$HOME/openrgd/rgd-memory-e28"
    cd "$HOME/openrgd/rgd-memory-e28"
    git checkout --detach db5d92bda60867e08238fa74dcb6509eec6831d4
    python3 tools/audit_mem_chr_01d5b4c4e28.py --split smoke --out "$HOME/rgd-memory-e28-smoke"

If successful, return summary.json and the complete smoke directory
archive (manifest, split, summary and gzip rows). On failure retain
available evidence and stop. No privilege elevation or automatic
dependency installation. If clone or libseccomp fails, resolve separately.
Only after target smoke review run the same pinned checkout and scheduling:

    python3 tools/audit_mem_chr_01d5b4c4e28.py --split calibration --smoke-dir "$HOME/rgd-memory-e28-smoke" --out "$HOME/rgd-memory-e28-calibration"

No validation yet; require complete reviewed calibration, frozen model,
matching environment/schedule, protocol and tariff hash in lock.
The candidate physical objectives (illustrative 5 updates/s, mean
CPU <=20ms, warm wall p95 <=50ms, process RSS <=64 MiB) are
explicitly proposed, not adopted, and not robot safety constraints.
Review actual service cadence, concurrency, native/process memory,
energy and I/O before any physical envelope decision.

## Status

PASS protocol/split and hosted measurement commissioning; HOLD target
hardware smoke/calibration, fit, validation, owner and external review.
Operational evidence remains 4152/4160 READY and 312/320 actual chains.
100000/65536/4096 remain unchanged. No new limit proposed. E.3 and
comparative execution HOLD. Next action is operator target smoke, not
another software optimization milestone.

## Evidence retention

Both original ZIPs, entry hashes, raw/gzip hashes, 40 unique identities,
40 reference digest/nonacceptance bindings, five warm samples and eight
phase timings per row verified locally. V2 additionally checked all
160 process snapshots single-thread and 40 primary-valid rows.
Git retains exact split bytes, compact log-derived V2 summary, original
artifact pins for both runs, decision status and this report. Full
original summary and detailed archives remain in Actions 90-day
artifacts and verified local ZIPs, not raw Git blobs. Final commit
contains evidence only; execution CI applies to the exact selected V2
source head.
