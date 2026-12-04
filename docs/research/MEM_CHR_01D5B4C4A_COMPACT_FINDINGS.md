# C.4A — Verified representation findings

Execution head `19c6b4f68c3d0f1a94b93c4ba8324b3b521e4ab8`.
[Run 47375417245](https://github.com/OpenRGD/rgd-memory/actions/runs/47375417245)
SUCCESS; 220 distinct unit methods normal and -O PASS. Exact old archive
and C.1 pins reaudited. All 15,360 accepted states round-trip byte for byte,
all smaller than their original representation. No new policy trajectory
or scoring. Original capacity used only as size reference.

| Inventory | Count | Legacy range B | MC1 range B | Legacy total B | MC1 total B |
|---|---:|---:|---:|---:|---:|
| Primary | 12480 | 345–1344 | 71–209 | 11585688 | 1456706 |
| Diagnostic | 2880 | 748–1343 | 88–209 | 2890647 | 353110 |
| Actual adopted minimum proposal | 120 | 1753–2352 | 203–274 | 239416 | 28252 |
| Optimistic pair, compact-minimizing witness | 864 | 1753–2242 | 203–256 | 1764042 | 200550 |

Across primary and diagnostic states: 14,476,335 -> 1,809,816 serialized
bytes (87.50% reduction). This is not a RAM, work, latency, or knowledge
measurement. Of 1,152 scheduled M2/M4 opportunities, 120/120 actual
proposal minima and 864/864 optimistic pair minima fit the old caps
after exact re-encoding (previously zero). The old and MC1 minimizing
witnesses are independently selected and their exact hashes retained;
75/864 differ. All legacy minimum sizes reconcile with C.1. The
optimistic pair total/range in the table corresponds to the
compact-minimizing witnesses, not necessarily the old minimizing witness.

The original ZIP, exact summary, compressed detail, decompressed detail
and 15,360 distinct row identities were separately verified from the
downloaded artifact. The read-only [transport run](https://github.com/OpenRGD/rgd-memory/actions/runs/47375986136)
transferred the exact original detail bytes from the original run; no new
trajectory, evaluator execution or evidence mutation in the transport.
Both Git blob SHA-1 IDs match the downloaded artifact. See the retention
manifest for exact SHA-256, byte sizes, execution and artifact IDs.

**PASS offline codec and structural representation acceptance only.
GO C.4B design/lab. HOLD comparative execution.** No proof of durable
treatment exposure, effective recovery, stronger controls, improved
knowledge, fair pressure, measured conversion cost, live integration,
authority or authentication. C.4B–F, independent review, resource
accounting, custody and freeze remain open. No old protocol, policy,
budget or evidence changed. Keep candidate capacities unfrozen.
