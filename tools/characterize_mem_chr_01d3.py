"""Constructed, deterministic 01D.3 mechanism demonstration, not learning evidence."""
from __future__ import annotations

import base64
from dataclasses import asdict
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

from rgd_memory.research import mem_chr_01d2 as dep
from rgd_memory.research import mem_chr_01d3 as m


def rational(x):
    return {"num": x.numerator, "den": x.denominator}


def demonstrate():
    c = m.Catalog("synthetic:context@1", 8, (
        dep.Factor("A@1", 0xAA, ("raw@1",)),
        dep.Factor("B@1", 0xAA, ("raw@1",)),
        dep.Factor("C@1", 0xCC, ("sensor@1",))), (
        m.Query("trace", 0xAA), m.Query("outcome", 0xCC),
        m.Query("joint", 0x88), m.Query("hypothesis", 0xF0)))
    model = m.ValueModel(c)
    d0 = m.initial_demand(c, (("trace", 2), ("outcome", 5), ("joint", 0), ("hypothesis", 0)))
    ep = m.Episode("episode@1", 20, ("A@1", "raw@1", "C@1", "sensor@1"),
                   "fixture chose a response", "fixture documented the outcome",
                   "fixture trace records the input condition; no causal claim")
    journal = m.new_journal(c, ep)
    r1 = m.Review("review@1", ep.ref, 24, None, "REVIEW_COMPLETED",
                  ("A@1", "raw@1", "C@1", "sensor@1"),
                  (m.Artifact("TAG", "revisit trace", "trace"),
                   m.Artifact("REMINDER", "study trace and outcome together", "joint"),
                   m.Artifact("LESSON_CANDIDATE", "validate alternative explanation", "hypothesis")),
                  (("trace", 8), ("joint", 4), ("hypothesis", 3)))
    journal = m.append_review(c, journal, r1, c.refs)
    d1 = m.adopt_demand(c, d0, journal, m.Decision(d0, r1, 25, r1.suggestions), c.refs)
    r2 = m.Review("review@2", ep.ref, 28, r1.ref, "REVIEW_COMPLETED", r1.evidence,
                  (m.Artifact("RETROSPECTIVE_INTERPRETATION", "candidate: trace alone insufficient to explain outcome", "trace"),
                   m.Artifact("REMINDER", "review joint dependency", "joint"),
                   m.Artifact("HYPOTHESIS", "candidate explanation requires new evidence", "hypothesis")),
                  (("trace", 4), ("joint", 7), ("hypothesis", 5)))
    journal = m.append_review(c, journal, r2, c.refs)
    d2 = m.adopt_demand(c, d1, journal, m.Decision(d1, r2, 29, r2.suggestions), c.refs)

    rows = []
    absent = frozenset({"raw@1"})
    scenarios = (m.Scenario(absent, Fraction(1, 2)), m.Scenario(frozenset(), Fraction(1, 2)))
    for name, demand in (("initial", d0), ("after_review_1", d1), ("after_review_2", d2)):
        # Evaluate all three policies at the SAME hypothetical capture ages,
        # not as empirical change over physical time. Review does not restamp.
        scores = []
        for ref, capture in (("raw@1", 1), ("sensor@1", 20)):
            idx = m.retention_index(model, demand, frozenset(), ref,
                                    captured_step=capture, now_step=32,
                                    half_life_steps=4, initial_salience=2)
            scores.append({"ref": ref, "marginal_loss": idx.marginal_loss,
                           "age_steps": idx.age_steps, "decayed_salience": rational(idx.decayed_salience),
                           "index": rational(idx.index), "mandatory_preservation": idx.mandatory_preservation})
        v = m.expected_retrieval(model, demand, absent, absent, scenarios, 4)
        rows.append({"stage": name, "weights": dict(demand.weights), "adopted": list(demand.adopted),
                     "demand_dependencies": sorted(demand.dependencies),
                     "reference_statuses": dict(model.loss(demand).statuses),
                     "locally_absent_statuses": dict(model.loss(demand, absent).statuses),
                     "retention_indices": scores, "retrieval": {
                         "current_loss": v.current_loss, "expected_residual_loss": rational(v.expected_residual_loss),
                         "expected_gain": rational(v.expected_gain), "cost": v.cost, "net": rational(v.net)}})
    full_same = all(row["reference_statuses"] == rows[0]["reference_statuses"] for row in rows)
    absent_same = all(row["locally_absent_statuses"] == rows[0]["locally_absent_statuses"] for row in rows)
    if not (full_same and absent_same and journal.episode == ep):
        raise RuntimeError("reflection changed evidence or historical fact")
    return {"profile": "mem-chr-01d3-constructed-demo-v1", "synthetic_only": True,
            "oneiric_generator_executed": False, "physical_learning_verified": False,
            "history_committed": False, "grants_authority": False,
            "episode": asdict(ep), "reviews": [asdict(r) for r in journal.reviews],
            "review_provenance": "SUPPLIED_SYNTHETIC_REVIEW_CANDIDATES",
            "comparison_ordinals": {"raw_capture": 1, "sensor_capture": 20, "comparison": 32,
                                    "half_life": 4, "initial_salience": 2},
            "retrieval_assumptions": {"absent": sorted(absent), "recoverable": sorted(absent),
                                      "outcomes": [{"recover": sorted(s.recovered), "p": rational(s.probability)}
                                                   for s in scenarios], "cost": 4},
            "rows": rows, "checks": {"reference_truth_unchanged": full_same,
                                     "absent_truth_unchanged": absent_same, "episode_unchanged": journal.episode == ep,
                                     "hypothesis_still_unknown": all(row["reference_statuses"]["hypothesis"] == "UNKNOWN" for row in rows)}}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: characterize_mem_chr_01d3.py NEW_JSON")
    path = Path(sys.argv[1])
    report = demonstrate()
    with path.open("x", encoding="utf-8") as out:
        json.dump(report, out, sort_keys=True, indent=2)
        out.write("\n")
    raw = path.read_bytes()
    print("MEM01D3_SUMMARY " + json.dumps({"checks": report["checks"],
          "rows": report["rows"]}, sort_keys=True))
    print("MEM01D3_RAW " + json.dumps({"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
          "git_blob_sha1": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()}, sort_keys=True))
    encoded = base64.b64encode(raw).decode("ascii")
    for i in range(0, len(encoded), 4096):
        print(f"MEM01D3_CHUNK {i//4096:05d} {encoded[i:i+4096]}")
    print("MEM01D3_END")
