# E.2.7 — Independent Work Accounting & Four-Life Feasibility Review

Exact parent #29: 5ef1704ea5411ba9e167ce217b4d469822c34f06.
Selected E26 V1 execution 1523f5c93112e9717fa028a5a5773a5561617f17.
Public synthetic development only. No operational algorithm, tariff, budget,
persistent profile or acceptance change. E.3 remains HOLD.

## Independence and inventory

Implement a separate standard-library-only declared-ledger replay (no imports
of candidate, meter, policy, or reference implementation). The input is the
exact original archive, independent E1 archived hashes, and the tariff JSON.
Verify all 4160 identities, all phase prefixes, accepted and denied primitive
and model sums, original limits, scratch/retained continuity, exact SHA byte/
stream-call accounting and actual-chain prior hash binding. Check every
historical tariff table included by the selected lineage, including rejected
alternative rates preserved in the active table. Distinguish an unused
tariff from missing coverage. This is independence of implementation, not
an external human review or exhaustive runtime instrumentation.

For every original COMMIT (READY or final-cut HOLD), derive output bytes
n from SC1 artifact bytes + 8 and fragments f from SC1 stream parts + 2.
Reconstruct declared commit costs from JSON rates: phase operation, up.pack,
closure check, fragments, composition, canonical emission, full SHA-256,
persistent write, final mark. In the retained schedule the identity is
W_commit = 6n + 224 + 8f. Independently validate all 4152 accepted COMMIT
receipts and predict complete demand for all eight censored rows using
completed precommit work plus this exact schedule. This is an identity of
the selected implementation and tariffs, NOT a lower bound across
algorithms or instructions executed. No charge waived. Identify actual
first denied operation, not merely the terminal phase.

## Non-accepting replay

Pin all 8 original HOLD identities and their four paired M3 controls, cycle
12 only. Run exact E26 V1 phase functions with diagnostic ceiling 250000,
original 65536 logical scratch and 4096 capacity. No state acceptance or
continuation; every input prior uses archived E1 reference replay. Original
100000 ceiling unchanged. Require exact original first-denial prefix, full
READY receipt and hypothetical E1 state/plan digest and length for all 12.
Reconcile all 12 full demands and COMMIT charges to the independent predicted
schedule. Retain all original results and all diagnostic results.
Attribution is exclusive nearest semantic ancestor; residual group/label
costs describe declared charges, never safe-to-delete work.

## Exploratory resource relation

Same hosted CI runner, one warmup, five CPU/wall samples per exact row with
a plain non-accepting diagnostic (same ledger, no stack attribution or
crossing snapshot). Validate complete phase receipts, hashes and counts
identical to attributed observer on every repetition. Measure peak Python
tracemalloc separately, without mixing allocation tracing into timings;
one additional full observer timing to identify instrumentation overhead.
Record runtime environment, medians, range, modeled-unit ratios and
descriptive correlation; no regression fit or calibrated physical budget,
no independent sample claim or generalization to robot hardware. In-process
measurements, not fresh isolated worker, RSS or whole-system energy.
Observer and interpreter overhead remain outside modeled policy tariffs.

## Review criteria

PASS only declared arithmetic, exact hash inventory, archived-prefix
replay and measured diagnostic characterization, where verified. Review
scope of legacy semantic tariffs, logical vs physical memory, work
composition vs actual CPU/IO, and explicit uncovered costs. Determine
whether the remaining deficit could plausibly be addressed by a common
algorithm without changing canonical provenance. Do not equate complete
accounting arithmetic with physical conformance. Recommend a prospective
independent review/calibration decision before revising any bound, or a
common verified remediation under unchanged limits. No implicit discount,
budget uplift, skipped digest or write, selective deletion of failures,
score, held-out cohort, allocation, recovery, merge, freeze or deployment.

## Export correction

Initial run [47668516630](https://github.com/OpenRGD/rgd-memory/actions/runs/47668516630) at 66de612aba7ea7564f877b46d1638d0cc92eb963: both unit jobs passed (389 methods), public-diagnostic failed at summary assembly with KeyError source_execution_head (manifest field selected_execution_head). No complete artifact was published, so no result is accepted from that run. Correct only the export field reference, preserve source/tariff/diagnostic and acceptance semantics, and rerun.

## Review result

[Findings and prospective resource decision](MEM_CHR_01D5B4C4E27_FINDINGS.md). Declared arithmetic and residual characterization PASS; complete operational acceptance, physical calibration and independent external review remain HOLD.
