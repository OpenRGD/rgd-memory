# MEM-CHR-01D.5B.1 — Development generator characterization

**Public development only; no arm execution or experimental effect.** [Generator execution head](https://github.com/OpenRGD/rgd-memory/tree/df53f3139ec8cbcc5a1f7f114e0ac2de0f49802a); [run 47103474961](https://github.com/OpenRGD/rgd-memory/actions/runs/47103474961), job 144242995358, attempt 1. 125 distinct unit methods (14 new, 111 retained) PASS with normal and optimized Python. [Original manifest](../../research/mem_chr_01d5/dev/runs/47103474961-1/manifest.json) reconstructed from ordered log chunks, independently checked by SHA-256 and exact Git blob identity. [Retention manifest](../../research/mem_chr_01d5/dev/retention.json). Full development-only dataset exported by runner and [artifact 15717541092](https://github.com/OpenRGD/rgd-memory/actions/runs/47103474961/artifacts/15717541092) reported available; runner verified per-file hashes. ZIP/data files were not independently downloaded or inspected from the artifact in this review. All data reproducible from the exact public generator and seed. No evaluation seed or cohort.

## Input inventory

| Measure | Observed |
|---|---:|
| Development Lives | 64 (8 per stratum) |
| Cycle packets | 768 |
| Checkpoints | 192 |
| Known catalog query units | 768 |
| Development held-out-format query units | 768 |
| Factor records | 640 |
| Repeated-topic Lives | 64 |
| Lives with shared roots | 32 |
| Lives changing x at revision 2 | 25 |
| Lives with unchanged latent assignment despite context revision | 23 |
| Cycles with reduced archive-read opportunity | 256 |
| World sizes 8 / 16 / 32 | 16 / 25 / 23 Lives |
| Serialized full policy-tape files | 740951 bytes |
| Serialized evaluator-tape files | 238930 bytes |

These byte totals cover full exported tapes, **not** per-arm retained state or calibrated capacity. The exporter wrote 128 JSON files and one manifest. Policy receives only the current packet in future execution; full developer export is not a policy input. No current system/OS isolation claim.

## Future-demand construction check

Cue-matching counts exclude the one fixed xy anchor per Life. Each regime has 176 remaining units (16 Lives × 11). The 24-draw rule passed exhaustive probability-table checks; the finite development counts below are descriptive, not an inference test.

| Regime | Cue matches / 176 | Observed fraction |
|---|---:|---:|
| Predictive | 137 | 77.84% |
| Independent | 49 | 27.84% |
| Regime shift | 37 | 21.02% |
| Misleading | 0 | 0% |

All strategies must have access to the same past failure/outcome information; M3 must be free to use observed failure counts and associations in its nonreflective statistics. Do not privilege M2 by giving it the hidden window target or future regime. Changing only demand regime for a fixed slot/dependency structure produces identical policy tape bytes in unit tests. Dependency regimes differ in both root sharing and the logical relation form; they are joint stress strata, not an isolated causal estimate of sharing alone.

## Reference difficulty, not policy performance

| Regime | Certain true | Certain false | Unknown |
|---|---:|---:|---:|
| Predictive | 18 | 112 | 62 |
| Independent | 19 | 92 | 81 |
| Regime shift | 22 | 99 | 71 |
| Misleading | 15 | 103 | 74 |
| Total | 74 | 406 | 288 |

Generator direct finite-set checks: 480 determinate / 768, 288 UNKNOWN, no inconsistent primary view. All 64 fixed anchors determinate; every Life has a nonzero reference-certain denominator. Separate actual 01D.3 catalog/01D.4 exact-frame reference interop passed across 192 checkpoints and all 1,536 query units. This is not a policy test or the independent B.3 oracle.

**Methodological review required:** conjunctive predicates are intrinsically asymmetric in their truth frequencies; in this development corpus 406/480 (84.58%) determinate reference labels are false. The generator must not be tuned after viewing held-out evaluation results. Report true/false-specific preservation rates and the anchor sensitivity descriptively, review the class imbalance, query difficulty and chance/always-false controls in B.4 before any test generation. Always-false would violate hard epistemic gates and is not an eligible strategy. The held-out predicates are distinct from the known catalog and its complements, but come from a public known family of conjunctions, not arbitrary novel concepts. Nuisance bits do not increase semantic complexity proportionally to world count. Reference-known anchors are a deliberately fixed fraction (1/12), not evidence of learned prediction.

## Disposition

GO public development generator characterization only. Exact protocol unchanged, no arm implementation, primary scoring, evaluation cohort, protected seed or capacity calibration. Review #8/owner acceptance and independent custodian still absent. B.2 must implement identical packet/source interfaces and account every byte of retained previous context, provenance, review and auxiliary state; no full tape access. B.3 must implement genuinely separate oracle, process boundary and adversarial tests; B.4 must review and freeze design and budget before test generation. All real authority, Chronon, History, physical learning and deployment remain HOLD. No private research published.
