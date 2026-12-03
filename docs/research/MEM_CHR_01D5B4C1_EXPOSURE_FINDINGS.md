# MEM-CHR-01D.5B.4C.1 — Reflective exposure findings

**2026-12-03. Post-hoc public development characterization; HOLD experimental freeze.** Exact execution head 156206345bda8796b6b8f7296a265d99d8810043; [run 47167135708](https://github.com/OpenRGD/rgd-memory/actions/runs/47167135708), job 144470199322, attempt 1, SUCCESS. 196 distinct tests (6 new + 190 retained) normal/-O. Reconciled all 15,360 archived B.4B primary/diagnostic rows and all 16 source compressed/raw shard digests; reproduced original aggregate without running policy trajectories or scoring answers. Unit suite retains its prior small development fixtures. No evaluation seed or cohort.

## 1. Treatment exposure

Each arm/level has 64 Lives, 768 non-init cycles and 192 scheduled review opportunities (cuts 4,8,12). All figures are repeated synthetic observations, not independent samples.

| Arm / level | Scheduled | Adopted | Same-cycle discarded | Active at any accepted state | Direct review tariff units |
|---|---:|---:|---:|---:|---:|
| M2 Low | 192 | 0 | 0 | 0 | 18432 |
| M2 Medium | 192 | 30 | 30 | 0 | 21312 |
| M2 High | 192 | 30 | 30 | 0 | 21312 |
| M4 Low | 192 | 0 | 0 | 0 | 18432 |
| M4 Medium | 192 | 30 | 30 | 0 | 21312 |
| M4 High | 192 | 30 | 30 | 0 | 21312 |
| Total | 1152 | 120 | 120 | 0 | 122112 |

Reconstruction of pre-allocation proposals agrees with every persisted adoption fence and receipt charge count. 3,816 charged topic-attempt operations include the repeated generator check at adoption; they are not 3,816 generated reviews. 120 adopted proposals contain 160 assignments. All were discarded before final serialization. No active review or possible retained priority override at any of the 4,608 accepted reflective non-init states; 0/1,152 active at checkpoints. No later cycle preserves an older review. 30 distinct Life IDs have adoption across the repeated M2/M4 Medium/High conditions. Control rows (7,488 including initialization across M0/M1/M3) contain no reflective traces/reviews, nonzero replay fence or review-attempt charges.

An absent retained review does **not** establish absence of same-cycle influence. Proposals can affect transient allocator priorities before being discarded. The archived reports do not record each candidate's weight vector; no causal estimate of transient effect, knowledge preservation, equivalence or inferiority of any arm is supported.

## 2. Opportunity and minimum representation footprint

For each arm/level there are 144/192 scheduled opportunities with an opposite-outcome pair sharing a unary topic somewhere in the full current-revision prefix; 48/192 have no such pair. The hypothetical full-prefix comparison is evaluator-only and does not provide erased/discarded evidence to policy. Actual local trace context is much more limited: all Low opportunities fail to adopt, Medium/High each adopt 30. Of the 1,152 total, 288 have no contrast even in the full prefix, 366 have no local trace despite a full-prefix contrast, 378 have local traces but no opposite-outcome shared topic in the exact eligible local traces, and 120 adopt. The local-trace categorization is descriptive, not a causal attribution to a particular eviction.

| Cut (each arm/level, 64 Lives) | Full-prefix contrast | Adopted at Medium/High | Retained | Optimistic single-assignment envelope range |
|---|---:|---:|---:|---:|
| 4 | 53 | 0 | 0 | 1882–2148 B |
| 8 | 30 | 30 | 0 | 1753–1988 B |
| 12 | 61 | 0 | 0 | 1971–2242 B |

Every adoption occurs at cycle 8, after the common revision transition at cycle 7; this is not evidence that context reset causes an improvement. The optimistic lower bound includes common metadata, two exact source factor/root bundles, their trace rows, one assignment with minimum one-digit weight, fixed provenance and tags, replay ordinal, empty window; omits all other optional state. The minimum over 864 full-prefix contrast opportunities is 1,753 B, maximum 2,242 B. **All 864 bounds exceed the applicable cap** (896/1024/1344); even the most permissive bound is 409 B above High. Actual adopted minimal full-proposal envelopes range 1,753–2,352 B; all 120 exceed the applicable capacity. These are bounds under the current exact JSON representation and review/dependency semantics, not general lower bounds on reflection or information theory. At cycle 12 a two-digit replay fence is counted.

Low retains a trace in 0/768 cycles per reflective arm; Medium 128/768; High 192/768. Every retained trace-presence cycle has at least one exact trace. This does not imply enough exact context for a review. Costs include repeated reference strings, trace rows, dependency roots and review metadata. Direct review tariff is only a lower bound on processing overhead.

## 3. Comparator preview

M4's permutation is nontrivial in only 2/30 adopted proposals at Medium and 2/30 at High; no retained reviews. Do not equate equal aggregate exposure with identical priority trajectories. C.3 will audit comparator quality and the actual permutation mechanism separately. No additional arm or capacity introduced here.

## 4. Methodological disposition

**HOLD freeze and comparative execution**. Development feasibility passed B.4B, but durable reflective treatment exposure is structurally impossible in this observed corpus with the current representation and capacities. The current design could measure transient reweighting and resource overhead, not the intended persistent reflective consolidation. Do not restrict the primary endpoint to the small subset of adopted proposals or compare it as randomized exposure. Do not silently enlarge only M2 or discard unfavorable observations. Candidate corrective direction for C.4: common compact reference representation/serializer and provenance-linked typed review representation preserving exact source/subject/revision identities; separate measured ephemeral reflection from durable lesson storage; reassess common mandatory envelope and full neutral state with the unchanged protocol formula or explicitly versioned protocol amendment. Any changed implementation/design needs renewed public development resource/exposure characterization and review before a genuinely untouched evaluation cohort. C.2 analyze fallback/allocator cost and C.3 comparator/control quality before selecting corrections. No normative contract, actual memory erasure, learning, deployment or merge.

## 5. Evidence retention

[Summary](../../research/mem_chr_01d5/methodological-audit/exposure/runs/47167135708-1/summary.json), [per-cycle detail gzip](../../research/mem_chr_01d5/methodological-audit/exposure/runs/47167135708-1/exposure-rows.json.gz), [retention manifest](../../research/mem_chr_01d5/methodological-audit/exposure/retention.json). 4,608 detailed rows, 4,451,574 raw bytes compressed to 241,649 bytes. Original ordered log bytes independently checked by SHA-256 and exact Git blob identity, runner confirmed gzip round trip. All original B.4B source shard compressed/raw hashes and aggregate matched; no separate artifact ZIP download claimed. Evidence-only commit skips CI to preserve the original analysis run. Algorithmic reconstruction by same author is not independent scientific review.
