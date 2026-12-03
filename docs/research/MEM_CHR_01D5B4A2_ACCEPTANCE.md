# MEM-CHR-01D.5B.4A.2 — Acceptance reconciliation

**2026-12-03. GO for development calibration preparation only. HOLD confirmatory comparative execution.** Execution head 2a08c8b2fa8d32d32972294b4ebadad3cb46eb2b, [run 47157901087](https://github.com/OpenRGD/rgd-memory/actions/runs/47157901087), job 144436898874, attempt 1: SUCCESS, 184 unit methods (9 new over B.4A), normal and optimized Python. No held-out evaluation seed/cohort or knowledge scoring.

## 1. Matched matrix

| Run | Planned | READY | HOLD | Not executed |
|---|---:|---:|---:|---:|
| Original B.4A 47128364923 | 210 | 168 | 12 | 30 |
| Initial A.2 47144061901 | 210 | 196 | 5 | 9 |
| Corrected A.2 47157901087 | 210 | 210 | 0 | 0 |

All 210 row identities, 768 census rows and development manifest match across runs; no capacity or scenario changed. 30 initializations plus 180 policy cycles, two fixed public Lives (slots 0 and 8), five arms, 1024/2048/8192 B, six cycles. No avoidable HOLD in this matrix. Mandatory impossible control still HOLD MANDATORY_ENVELOPE. The last five failures were in optional recovery setup, now caught without invalidating a serialized current state; unrelated integrity faults still fail closed.

## 2. Accounting and diagnostic checks

All 210 raw measured and traced states, receipts, reasons and source transcripts agree. Independent offline recomputation of primitive tariffs, successful charge counts, source bytes, exact state bytes and declared limits passed on all 210 rows. Maximum observed declared policy work 90,384 of 100,000, source bytes 548 of 2,048, logical scratch 18,758 of 65,536. Actual worker metrics present for every invocation. No claim that all internal operations are fully metered, or of equivalent CPU/RAM. Twenty-three READY invocations report optional stop WORK_BUDGET; an optional stop is not a failed current state.

| Diagnostic case (slot / cap) | Work | Source bytes | Retained bytes | Scratch | Current lock |
|---|---:|---:|---:|---:|---|
| 0 / 1024 | 13552 | 137 | 817 | 4472 | unchanged |
| 0 / 2048 | 17194 | 137 | 1063 | 4472 | unchanged |
| 8 / 1024 | 15564 | 142 | 1001 | 4079 | unchanged |
| 8 / 2048 | 15564 | 142 | 1001 | 4079 | unchanged |

4/4 READY within diagnostic limits (20,000 units, 1,024 source bytes, assigned persistent cap, 65,536 logical scratch). All stop optional recovery due to work reserve. Diagnostic is a bounded recovery test, not proof all needed retrieval completed. Same four fixed diagnostic resource checks, not full stress coverage.

## 3. Fallback incidence

Denominator is 180 actual non-init policy cycles. Count every fallback event (including abandoned recovery trials), cycles with one or more events, and final selection path separately. Last accepted fit fallback flag does not measure ancestry or all lost knowledge.

| Arm | Cycles with any event / 36 | Events | Final fallback / 36 |
|---|---:|---:|---:|
| M0 | 6 | 10 | 0 |
| M1 | 8 | 14 | 0 |
| M2 | 11 | 16 | 4 |
| M3 | 10 | 18 | 2 |
| M4 | 11 | 16 | 4 |
| Total | 46/180 | 74 | 10/180 |

By cap: 1024 B 39/60 event cycles, 67 events, 3/60 final-selected; 2048 B 7/60, 7 events, 7/60 final-selected; 8192 B 0/60, no events. Overall 25.56% of cycles had a fallback event, 5.56% selected a final fallback. A higher fallback count may reflect optional discarded attempts rather than final loss. M2/M3 final-selected 4/36 vs 2/36 on this tiny engineering probe: no statistical or cognitive inference. B.4C must assess whether fallback policy confounds comparison under calibrated caps and report it, not exclude it.

## 4. Durable evidence

The original baseline ZIP and initial remediation ZIP are retained exactly in [archives](../../research/mem_chr_01d5/resource-audit/archives). The final report is retained as lossless gzip (1,724,096 uncompressed bytes) with exact [summary](../../research/mem_chr_01d5/resource-audit/runs/47157901087-1/summary.json); original final artifact [15750554470](https://github.com/OpenRGD/rgd-memory/actions/runs/47157901087/artifacts/15750554470) also downloaded/verified. All three raw reports and summaries independently checked, including original ZIP SHA-256 and entry hashes. Final gzip independently reconstructed from the verified raw report, with the runner's gzip header, matching exact SHA-256 and decompression. Log chunks independently verified and committed to exact blob identities. [Retention manifest](../../research/mem_chr_01d5/resource-audit/remediation-acceptance-retention.json). Earlier evidence untouched. Git-stored files do not rely on 90-day workflow artifact retention.

## 5. Disposition

All five requested engineering acceptance checks satisfied on this fixed matrix and bounded diagnostic fixtures. Not full accounting certification. No capacity freeze or mandatory policy choice yet; the previously observed 1152/1152/1344 collapse with latest mandatory closure remains. GO to B.4B development calibration and all-cycle feasibility review (including fallback frequencies under actual candidate capacities and explicit mandatory schedule), then B.4C methodological review and B.4D independent audit/custody/freeze. Confirmatory execution remains HOLD; no approval from external independent reviewer/custodian, no knowledge scores, real authority, deployment or merge. This is a versioned correction to the candidate policies, not a normative change.
