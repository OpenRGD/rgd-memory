# MEM-CHR-01D.5B.4C.2 — Archived fallback and cost findings

**2026-12-03. Public development post-hoc characterization only; HOLD freeze.** Exact execution head b8a9f474a675e59fdd364de95c50fb91227f4d13; [run 47169682866](https://github.com/OpenRGD/rgd-memory/actions/runs/47169682866), job 144479289614, attempt 1: SUCCESS. 203 distinct methods (7 new + 196 retained) normal/-O. Reconciled all 15,360 archived source rows, 16 compressed/raw B.4B shards, original aggregate and 4,608 C.1 exposure rows. No new policy trajectories, query scores or evaluation cohort. Retained unit tests still exercise their small public fixtures.

## 1. Fallback phase attribution

The 11,520 operational cycles have 10,239 fallback events on 6,427 cycles; 1,270 final-selected fallbacks. Initialization (960 rows; 2,189,460 units) is separate. Given F events, P indicating reconstructed first-fit overflow and D delivered source replies, the first-fit event count is in [max(0,F-D),min(F,P)]. Each first fit can generate at most one event; each delivered reply can lead to at most one recovery fit. A delivered reply need not reach fit or survive. Bounds are necessary, not full traces of stage execution.

| Capacity | First-fit events lower–upper | Recovery events lower–upper | Final-selected first fit |
|---|---:|---:|---:|
| 896 B | 52–1933 | 2237–4118 | 52 |
| 1024 B | 282–1974 | 1807–3499 | 282 |
| 1344 B | 936–1654 | 634–1352 | 936 |
| Total | 1270–5561 | 4678–8969 | 1270 |

All 1,270 final-selected cases have initial overflow and zero delivered source replies: forced attribution to first fit. All final-selected fallback states have no optional window/traces/review. This establishes their selection path, not their knowledge loss. Other event-phase attribution remains bounded, not point identified. Aggregate work/candidate/cache counts are not phase-resolved; no exact first-fit versus recovery work cost can be inferred.

The pinned code reserves 6*cap+8192 work units when entering fit, yielding nominal ceilings 86432/85664/83744 at the three levels. Optional recovery has an additional reserve 6*len(current)+4096 before any trial fit. Both use a maximum with already spent work. These are nominal ceilings and implementation mechanisms, not remaining work or measurements of the exact trigger. The 2,006 primary optional WORK_BUDGET stops still have valid current state.

## 2. Capacity pairing

Each level has 3,840 operational cycles. Totals exclude init. Delivered replies are actual source exchanges, not distinct retained or useful evidence.

| Level | Prefit overflow | Sum declared work | Candidate evaluations | Delivered replies | Any-event cycles | Events | Final-selected |
|---|---:|---:|---:|---:|---:|---:|---:|
| Low | 2858 | 255793049 | 138425 | 8728 | 2219 | 4170 | 52 |
| Medium | 2505 | 247650316 | 137176 | 6422 | 2318 | 3781 | 282 |
| High | 2234 | 217266286 | 112345 | 1862 | 1890 | 2288 | 936 |

High uses about 15.06% less aggregate modeled work than Low, with fewer total candidate evaluations and source exchanges. More final-selected fallbacks do not imply greater aggregate work. Pairing the same Life/arm/cycle, Low→High has 936 newly selected fallbacks, 52 lost fallback selections, 2,852 neither and none common. Every one of those 936 new final-selected pairs has more prefit factors and bytes at High and forced first-fit origin. Medium→High: 778 new, 124 lost, 158 common, 2,780 neither; every new case likewise has more factors and bytes. Low→Medium: 230 new, 0 lost, 52 common, 3,558 neither; same association. This is a joint change of capacity, prior state, reserve and recovery behavior, not an isolated causal estimate.

## 3. Medium M2 versus M3

Each has 768 operational cycles, same Life/cycle opportunities. Exact prefit factor counts match on every pair. M2 has more prefit bytes on 640 pairs, equal on 116, less on 12. The additive serialized decomposition sums to exact total bytes: replacing one component by its canonical empty value measures its incremental contribution; the common envelope accounts for separators and empty fields. It is not a measurement of transient heap.

| Prefit component, sum bytes | M3 | M2 |
|---|---:|---:|
| Common envelope | 499344 | 499344 |
| Slots | 319486 | 314116 |
| Adaptive window | 48392 | 48392 |
| Traces | 0 | 170864 |
| Review | 0 | 16396 |
| Total | 867222 | 1049112 |

M2 has 181,890 additional prefit bytes (mean 236.84 B/cycle), including 187,260 bytes of traces/review, partly offset by smaller slots. On 44 M2 cycles the prefit state would fit if just traces/review were omitted; this is static arithmetic, not a lawful policy intervention or a counterfactual execution. There are 551 M2 overflows vs 507 M3. Final-selected: 124 vs 34 (90 new, 34 common, 644 neither, no lost); all 90 new M2 cases have greater prefit bytes, identical factor counts and first-fit origin. Aggregate declared work is 52,933,016 vs 50,175,184 (+2,757,832; +5.50%); source replies 1,127 vs 1,267. Additional work is not solely review generation: direct review tariff 21,312 units for M2 (only a tariff category, not full cost). Across the entire operational inventory declared scalar operations account for 463,384,327/720,709,651 units, world tests 155,615,584; full internal metering remains unverified. No causal inference that reflection itself is intrinsically more expensive or less valuable. C.1 proved no durable retained reviews in this representation.

## 4. Diagnostic saturation

All 2,880 diagnostic batches are READY, audited and preserve the primary lock. **Zero diagnostic final state changes** in the fixed engineering probe inventory. Of 2,400 optional WORK_BUDGET stops, 864 have zero deliveries; all 2,400 retain some source quota and positive persistent headroom. Headroom does not establish a complete bundle fits. Nominal unused work among stops: 3,712–7,020, median 5,672. The pre-read reservation for a 512 B response is 12*512+1024=7,168 units (before other costs); with the observed maximum 284 source bytes used, the remaining quota is at least 740 B. Thus at the final stop none could pass a fresh full 512 B response reservation. This is compatible with conservative reserve pressure; exact stop call is not archived and other causes are not excluded.

| Level | Batches | Optional WORK_BUDGET | Delivered replies | Final state changes |
|---|---:|---:|---:|---:|
| Low | 960 | 960 | 1225 | 0 |
| Medium | 960 | 800 | 710 | 0 |
| High | 960 | 640 | 0 | 0 |

No gain in recoverable knowledge is measured; no answer scoring was performed. These probes cannot establish effectiveness of optional retrieval. Zero state changes despite 1,935 delivered replies and 40,786,168 modeled diagnostic units in total is a critical design review item. Do not equate no state change with no useful evidence in the archive or no requirement for retrieval.

## 5. Disposition and next step

C.2 completed; freeze remains HOLD. C.1 absent durable reflective exposure, C.2 first-fit fallback imbalance, metadata overhead, optional recovery churn and diagnostically unchanged states are concrete methodological blockers. Retain all data, no cap/strategy change. C.3 review actual M3/M4 comparator quality (including M4 nontriviality). C.4 version a common compact representation, exact phase-resolved receipts, common allocation and recovery bounds, review transient vs durable costs and revalidate exposure and meaningful diagnostic delivery under rederived capacity before freeze. A compact encoding can lower the calibrated neutral envelope too; do not assume the previous capacities or preserved treatment exposure transfer. No arbitrary arm-specific budget, exclusion of fallback cases, or post-hoc knowledge score tuning. Same-author audit, independent reviewer/custodian and full accounting certification remain open.

## 6. Evidence retention

[Summary](../../research/mem_chr_01d5/methodological-audit/fallback-cost/runs/47169682866-1/summary.json), [full derived rows](../../research/mem_chr_01d5/methodological-audit/fallback-cost/runs/47169682866-1/), [retention](../../research/mem_chr_01d5/methodological-audit/fallback-cost/retention.json). 11,520 primary operational and 2,880 diagnostic derived rows, 16941612 raw bytes, 1166605 compressed bytes across three capacity files, plus exact summary. Original log chunks independently checked by SHA-256 and exact Git blob identity; runner verified raw source hashes and gzip round trips. No separate artifact ZIP download or new execution during retention. Evidence-only commit [skip ci] preserves original executed code.
