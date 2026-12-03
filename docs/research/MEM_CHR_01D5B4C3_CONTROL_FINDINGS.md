# MEM-CHR-01D.5B.4C.3 — Control quality findings

**2026-12-03. Public development post-hoc characterization only; HOLD freeze.** Exact execution head 43df303186bf2f2b102b9dcdd473fdd8850e3b53; [run 47172918555](https://github.com/OpenRGD/rgd-memory/actions/runs/47172918555), job 144490871966, attempt 1: SUCCESS. 210 distinct methods (7 new + 203 retained) normal/-O. Reconciled all 15,360 archived source rows, 4,608 C.1 rows, 11,520 C.2 primary operational and 2,880 diagnostic rows. No policy trajectory reexecution, scoring, evaluation seed/cohort or capacity adjustment. Retained unit tests still exercise their small public fixtures.

## 1. M3 control quality

All arms receive the same public episode opportunities. M2/M3 share the same adaptive numerical weight formula, not necessarily the same retained records. The projection uses unary x/y/z and xy parity weights, not pair-topic failure counts directly. Exhaustive finite arithmetic over 22,620 ordered windows (12 legal topic/outcome/operational-query combinations per row, lengths 1–4) gives 13,938 windows with a unique nonzero maximal failure topic and 793 same-length weight classes among them. 45 of these classes contain distinct unique failure topics. This proves noninjectivity, not measured policy performance. Witness:

| Window | XY | XZ | YZ | Unique failure topic | Weights x,y,z,parity_xy |
|---|---|---|---|---|---|
| A | OK, query y | FAIL, query z | OK, query y | xz | 5,5,6,2 |
| B | OK, query x | OK, query x | FAIL, query z | yz | 5,5,6,2 |

The episode window itself can retain the distinction. An active comparator could use explicitly charged pair statistics, given actual available history, rather than relying solely on this weight map. This does not justify free access to discarded observations or cross-revision data.

Each arm/level has 768 cycles and 192 scheduled review cuts. At each level 118/192 full current-scope windows have a unique nonzero failure cue; 123/192 full historical windows have such a cue. 64/192 historical windows cross the revision boundary, so they are not the same information opportunity after the common reset. Agreement of computed past cue is not a forecast or held-out accuracy. Ties and zero failures not counted as unique matches.

| M3 level | Prefit complete current-scope window /192 | Retained nonempty /192 | Retained complete current-scope /192 | Prefit unique scope cue agreement /118 | Retained unique scope cue agreement /118 |
|---|---:|---:|---:|---:|---:|
| Low | 64 | 64 | 0 | 71 | 19 |
| Medium | 64 | 72 | 22 | 71 | 26 |
| High | 64 | 96 | 64 | 76 | 41 |

No M3 scheduled prefit or retained window is the complete historical four-cycle window. At Medium the retained local cue matches the same unique historical cue in 22/123 opportunities. Not all missing records are attributable to a particular eviction; scope reset is distinct. The numerical priority mechanism and the retained statistics both need review. Strengthening M3 is necessary before claiming advantage beyond simple statistical adaptation.

## 2. Numerical commonality M2/M3

| Level (768 pairs) | Same prefit base weights | Same accepted window | Same slots | Normalized same accepted state | M2 adopted proposals with same base and supporting episode ordinals present in M3 prefit window |
|---|---:|---:|---:|---:|---:|
| Low | 768 | 768 | 768 | 768 | 0 (no adoption) |
| Medium | 768 | 768 | 692 | 431 | 30/30 |
| High | 748 | 748 | 704 | 375 | 30/30 |

All 60 M2 adopted proposals have the same base vector and their selected episode ordinals in the corresponding M3 prefit window. Original tape/row audit binds topic, outcome and operational query; this is availability of the numerical ingredients given the supporting membership set, not proof that M3 has the exact trace closure or can reproduce qualified admission. The boost rule adds bounded counts of FAIL among exact contrasting traces to the base weights. It does not interpret recorded reason, infer a causal explanation, or learn a general skill. M2 is a deterministic evidence-linked priority/metadata heuristic, not general autonomous dreaming. No review survives, and equal numerical base does not imply equal accepted slots or phase costs. In Low, all 768 normalized accepted M2/M3 states are identical but only 742 final fallback flags and 584 event counts agree. Do not equate state identity with identical execution.

## 3. M4 shuffled control

The actual M4 intervention rotates absolute weights on its own admissible topics, not the increment above base. Attachments and absolute-weight multiset verified on every adopted proposal. Across 576 scheduled M4 opportunities:

| Disposition | Low | Medium | High | Total |
|---|---:|---:|---:|---:|
| No proposal | 192 | 162 | 162 | 516 |
| Singleton, cannot permute | 0 | 20 | 20 | 40 |
| Multi-topic equal weights | 0 | 8 | 8 | 16 |
| Nontrivial permutation | 0 | 2 | 2 | 4 |

4/60 adopted proposals change the mapping (6.67%), 4/576 scheduled opportunities (0.694%). At each of Medium/High four topic assignments change, L1 distance sum 8; two of 40 shuffled assignments have zero increment over their own base (none negative in these observed proposals). A permutation of absolute weights is not necessarily a permutation of boost increments; the observed control barely manipulates the intended treatment. No retained review in any arm/level. The exact same-state unshuffled reconstruction is arithmetic, not counterfactual execution.

M2/M4: 2,304/2,304 paired accepted states identical after removing **only** the arm identifier, including slots, window, traces, replay fence, all other fields. All 2,304 source transcripts, final fallback flags and event counts agree. Work equal on 2,284/2,304 pairs; M4 consumes 2,761 more units at Medium and 5,120 more at High, 7,881 total; Low equal. All 576 paired diagnostic states (same normalization), source transcripts and work agree. Thus this control produces no observed final-state distinction in the audited development matrix, despite four transient nontrivial mappings. No universal equivalence, effect estimate, significance test or causal claim. An arm name is not evidence that an intervention differs.

## 4. Disposition and next step

C.1, C.2, C.3 findings jointly block freeze. C.4 must reconcile (a) representation enabling evidence-linked durable reflective exposure, (b) common allocation/recovery and phase-resolved metering, (c) genuinely informative and charged M3 statistics at the pair-topic level and explicit scope behavior, (d) a negative control with measurable intervention separation without unsupported provenance, or a separately named cost-matched sham/no-op contrast if permutation cannot be made meaningful. Preserve the original protocols and version any changed intervention or estimand before freeze. A useful negative control is not obliged to invent unsupported topics. Report singleton/equal/no-proposal and nontrivial coverage, base and boost semantics, and accepted state/priority distinction; do not drop null treatment cases or select by answer performance. Recalibrate common representation and re-audit public development exposure, allocator/diagnostic feasibility and control quality before untouched evaluation. No implementation corrections chosen in C.3. Independent reviewer/custodian and full accounting certification remain open; comparative execution HOLD.

## 5. Evidence retention

[Summary](../../research/mem_chr_01d5/methodological-audit/control-quality/runs/47172918555-1/summary.json), [full derived rows](../../research/mem_chr_01d5/methodological-audit/control-quality/runs/47172918555-1/), [retention](../../research/mem_chr_01d5/methodological-audit/control-quality/retention.json). 6,912 control rows, 4,608 paired primary rows and 576 paired diagnostic rows; 11258196 raw bytes, 442943 compressed bytes across three capacity files plus exact summary. Original log chunks independently checked by SHA-256 and exact Git blob identity; runner verified raw source hashes and gzip round trips. No separate artifact ZIP download or new execution during retention. Evidence-only commit [skip ci] preserves original executed code. Same-author separate implementation is not independent scientific review.
