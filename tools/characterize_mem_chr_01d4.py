"""Deterministic designed 01D.4 scenario, not a comparative learning run."""
from dataclasses import asdict
import base64
import hashlib
import json
from pathlib import Path
import sys

from rgd_memory.research import mem_chr_01d2 as dep
from rgd_memory.research import mem_chr_01d3 as v
from rgd_memory.research import mem_chr_01d4 as m


def demonstrate():
    c = v.Catalog("synthetic:lab@1", 8, (
        dep.Factor("A@1", 0xAA, ("raw@1",)),
        dep.Factor("B@1", 0xAA, ("raw@1",)),
        dep.Factor("C@1", 0xCC, ("sensor@1",))), (
        v.Query("trace", 0xAA), v.Query("outcome", 0xCC),
        v.Query("joint", 0x88), v.Query("hypothesis", 0xF0)))
    baseline = v.initial_demand(c, (("trace", 2), ("outcome", 5), ("joint", 4), ("hypothesis", 0)))
    initial = m.exact_frame(c)
    rows = []

    def record(stage, source, frame, demand, review_status="INITIAL"):
        rows.append({"stage": stage, "scope": source.scope, "review_status": review_status,
                     "weights": dict(demand.weights), **m.assess(source, frame, demand)})

    record("A0_exact", c, initial, baseline)
    cold = m.move(initial, "C@1", "COLD")
    record("A1_cold_outcome", c, cold, baseline)
    warm = m.move(cold, "C@1", "HOT")
    record("A2_warm_same_payload", c, warm, baseline)
    one = m.coarsen(warm, "A@1", 2)
    record("A3_coarsen_one_alternative", c, one, baseline)
    both = m.coarsen(one, "B@1", 2)
    record("A4_coarsen_both", c, both, baseline)
    repair = m.restore(c, both, "A@1", c.refs)
    record("A5_explicit_source_restore", c, repair, baseline)
    missing = m.evict(repair, "raw@1")
    record("A6_shared_root_absent", c, missing, baseline)
    restored = m.restore(c, missing, "raw@1", frozenset({"raw@1"}))
    record("A7_shared_root_restored", c, restored, baseline)

    # B: only A, C and roots are needed by original trace; B stays coarse.
    ep = v.Episode("episode@1", 20, ("A@1", "raw@1", "C@1", "sensor@1"),
                   "first fixture action", "first recorded outcome", "recorded reason, not causal fact")
    j0 = v.new_journal(c, ep)
    r1 = v.Review("review@1", ep.ref, 24, None, "REVIEW_COMPLETED", ep.trace_refs,
                  (v.Artifact("TAG", "revisit input", "trace"),
                   v.Artifact("REMINDER", "inspect joint dependency", "joint"),
                   v.Artifact("LESSON_CANDIDATE", "test proposed explanation", "hypothesis")),
                  (("trace", 8), ("joint", 7), ("hypothesis", 5)))
    j1 = m.append_review(c, restored, j0, r1)
    adopted = m.adopt_review(c, restored, baseline, j1, v.Decision(baseline, r1, 25, r1.suggestions))
    effective, status = m.effective_demand(c, restored, baseline, adopted)
    record("B1_reflective_candidate_adopted", c, restored, effective, status)
    degraded = m.move(restored, "A@1", "COLD")
    effective, status = m.effective_demand(c, degraded, baseline, adopted)
    record("B2_review_context_held", c, degraded, effective, status)
    revived = m.move(degraded, "A@1", "HOT")
    effective, status = m.effective_demand(c, revived, baseline, adopted)
    record("B3_context_restored", c, revived, effective, status)
    # Branch: current scope withdrawn; no previous demand reused.
    qualified, local = m.requalify(c, revived, "synthetic:held@2", c.refs - {"raw@1"},
                                   frozenset({"outcome", "hypothesis"}))
    fresh = v.initial_demand(qualified, (("outcome", 5), ("hypothesis", 0)))
    record("B4_separate_requalified_branch", qualified, local, fresh, "FRESH_SCOPE")
    denied_trace = m.answer(local, "trace")

    # C: independent synthetic observations on the original lawful branch.
    obs1 = m.Observation(revived.context, 30, dep.Factor("D@1", 0xF0, ("new-root@1",)))
    c2, f2, result1 = m.validate_with_observation(c, revived, j1, "hypothesis", True, obs1, "synthetic:lab@2")
    d2 = v.initial_demand(c2, (("trace", 2), ("outcome", 5), ("joint", 4), ("hypothesis", 5)))
    record("C1_new_observation", c2, f2, d2, "FRESH_SCOPE")
    ep2 = v.Episode("episode@2", 30, ("D@1", "new-root@1"), "second fixture action",
                    "second recorded outcome", None)
    j2 = v.new_journal(c2, ep2)
    r2 = v.Review("review@2", ep2.ref, 34, None, "REVIEW_COMPLETED", ep2.trace_refs,
                  (v.Artifact("RETROSPECTIVE_INTERPRETATION", "candidate competing account", "hypothesis"),
                   v.Artifact("HYPOTHESIS", "test opposite claim", "hypothesis")), (("hypothesis", 7),))
    j2 = m.append_review(c2, f2, j2, r2)
    d2r = m.adopt_review(c2, f2, d2, j2, v.Decision(d2, r2, 35, r2.suggestions))
    record("C2_second_reflection", c2, f2, d2r, "CURRENT_LOCAL_CANDIDATE")
    obs2 = m.Observation(f2.context, 40, dep.Factor("E@1", 0xF0, ("other-root@1",)))
    c3, f3, result2 = m.validate_with_observation(c2, f2, j2, "hypothesis", False, obs2, "synthetic:lab@3")
    d3 = v.initial_demand(c3, (("trace", 2), ("outcome", 5), ("joint", 4), ("hypothesis", 5)))
    record("C3_later_independent_observation", c3, f3, d3, "FRESH_SCOPE")
    checks = {
        "original_frame_unchanged": initial == m.exact_frame(c),
        "cold_retains_bits": rows[0]["payload_bits"] == rows[1]["payload_bits"],
        "warm_recovers_same_view": warm == initial,
        "coarsening_loses_trace_only_after_both": rows[3]["online"]["trace"] == "PROVED_TRUE"
                                                  and rows[4]["online"]["trace"] == "UNKNOWN",
        "shared_root_loss_visible": rows[6]["online"]["trace"] == "UNKNOWN",
        "review_does_not_change_truth": rows[7]["online"] == rows[8]["online"],
        "review_context_hold": rows[9]["review_status"] == "HOLD_REVALIDATION",
        "review_revalidation_after_local_restore": rows[10]["review_status"] == "CURRENT_LOCAL_CANDIDATE",
        "new_scope_denies_removed_query": denied_trace == "ACCESS_DENIED",
        "hypothesis_unknown_before_observation": rows[10]["online"]["hypothesis"] == "UNKNOWN",
        "new_observation_supports": result1.outcome == "SUPPORTED_IN_FIXTURE",
        "later_candidate_refuted": result2.outcome == "REFUTED_IN_FIXTURE",
        "old_reason_and_new_gap_preserved": j1.episode == ep and j2.episode.recorded_reason is None,
        "old_coarse_factor_not_hydrated": m.get_slot(f3, "B@1") == m.get_slot(revived, "B@1"),
        "no_physical_or_history_promotion": not any(x.physical_verified or x.history_committed for x in (result1, result2)),
    }
    if not all(checks.values()):
        raise RuntimeError("constructed demo invariant failed")
    return {"profile": "mem-chr-01d4-constructed-demo-v1", "synthetic_only": True,
            "oneiric_generator_executed": False, "actual_erasures": 0, "physical_learning_verified": False,
            "history_committed": False, "rows": rows, "checks": checks,
            "episodes": [asdict(ep), asdict(ep2)], "reviews": [asdict(r1), asdict(r2)],
            "validations": [asdict(result1), asdict(result2)], "branch_denied_trace": denied_trace,
            "notes": "Constructed ordinals, masks, demand and independent-by-fixture roots. Payload bits exclude metadata/root costs. B4 is a separate scope branch, not causal continuation."}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: characterize_mem_chr_01d4.py NEW_JSON")
    path = Path(sys.argv[1])
    report = demonstrate()
    with path.open("x", encoding="utf-8") as out:
        json.dump(report, out, sort_keys=True, indent=2)
        out.write("\n")
    raw = path.read_bytes()
    print("MEM01D4_SUMMARY " + json.dumps({"checks": report["checks"],
          "rows": report["rows"], "validations": report["validations"]}, sort_keys=True))
    print("MEM01D4_RAW " + json.dumps({"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
          "git_blob_sha1": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()}, sort_keys=True))
    encoded = base64.b64encode(raw).decode("ascii")
    for i in range(0, len(encoded), 4096):
        print(f"MEM01D4_CHUNK {i//4096:05d} {encoded[i:i+4096]}")
    print("MEM01D4_END")
