"""Deterministic 01D.2 post-hoc characterization, not 01B engine execution."""
from __future__ import annotations

from collections import Counter
import hashlib
from itertools import product
import json
from pathlib import Path
import sys

from rgd_memory.research import mem_chr_01d2 as lab

FIXTURES = "research/mem_chr_01b/fixtures.json"
RAW = "research/mem_chr_01c/runs/46857098359-1/results.json"
PINS = {
    FIXTURES: "323b357a5a336cf0a8229836870435fc5459e83934905b9799c1101b7c7109a6",
    RAW: "db95dca66dbe0db06e73fe75b16698d8e85a23dbe386099ea1efa4f88641c495",
}


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def wire(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def sha(x):
    return hashlib.sha256(x).hexdigest()


def read(root, rel):
    data = (root / rel).read_bytes()
    check(sha(data) == PINS[rel], "frozen source mismatch: " + rel)
    return json.loads(data)


def mask(worlds, predicate):
    return sum(1 << i for i, world in enumerate(worlds) if predicate(world))


def compile_problem(case, snap, query):
    check(query["id"] in snap["allowed"], "denied query")
    keys = sorted(case["domains"])
    worlds = [dict(zip(keys, row)) for row in product(*(case["domains"][k] for k in keys))]
    truth = mask(worlds, lambda w: all(w[k] == v for k, v in query["clauses"]))
    factors = []
    for e in case["evidence"]:
        if e["id"] not in snap["active"] or e["id"] not in snap["readable"] or e["commit"] > snap["cut"]:
            continue
        allowed = {tuple(row) for row in e["rows"]}
        bitset = mask(worlds, lambda w: tuple(w[k] for k in e["vars"]) in allowed)
        # Exact scoped synthetic ref; not a Chronon ID or external attestation.
        ref = case["id"] + "/" + e["id"] + "@" + sha(wire(e))
        factors.append(lab.Factor(ref, bitset))
    scope = "fixture:" + sha(wire({"case": case["id"], "domains": case["domains"],
                                    "snapshot": snap, "query": query,
                                    "eligible": [(f.ref, f.allowed) for f in factors]}))
    p = lab.Problem(scope, len(worlds), truth, tuple(factors))
    return p


def family_json(family):
    return [sorted(x) for x in family]


def independent_status(p, removed):
    """Direct set-of-world indices implementation, no cover solver."""
    worlds = set(range(p.world_count))
    for f in p.factors:
        if f.requirements.isdisjoint(removed):
            worlds &= {i for i in range(p.world_count) if f.allowed & (1 << i)}
    values = {bool(p.truth & (1 << i)) for i in worlds}
    return {frozenset(): "INCONSISTENT_INPUT", frozenset({True}): "PROVED_TRUE",
            frozenset({False}): "PROVED_FALSE",
            frozenset({False, True}): "UNKNOWN"}[frozenset(values)]


def characterize(root):
    cases = read(root, FIXTURES)["cases"]
    raw = read(root, RAW)
    check(raw["synthetic_only"] is True and raw["all_gates_pass"] is True, "01C retained status")
    old = {(r["case"], r["snapshot"], r["query"]): r["status"] for r in raw["rows"]
           if r["method"] == "B0"}
    check(len(old) == 57, "reference coverage")
    rows, seen = [], set()
    for case in cases:
        for snap in case["snapshots"]:
            for q in case["queries"]:
                key = (case["id"], snap["id"], q["id"])
                check(key not in seen and key in old, "query identity")
                seen.add(key)
                row = dict(zip(("case", "snapshot", "query"), key))
                if q["id"] not in snap["allowed"]:
                    check(old[key] == "ACCESS_DENIED", "denial mismatch")
                    rows.append({**row, "status": "ACCESS_DENIED"})
                    continue
                p = compile_problem(case, snap, q)
                report = lab.analyze(p)
                check(report.status == old[key] == independent_status(p, frozenset()), "reference mismatch")
                checks = 0
                losses = 0
                for d in lab.subsets(p.refs):
                    predicted = lab.after_withdrawal(p, report, d)
                    actual = independent_status(p, d)
                    if report.status == "INCONSISTENT_INPUT":
                        check(predicted == "RECOMPUTE_REQUIRED", "inconsistent reuse")
                    else:
                        check(actual == predicted, "withdrawal prediction mismatch")
                        checks += 1
                        if report.status in lab.CERTAIN:
                            loss = actual == "UNKNOWN"
                            check(loss == any(c <= d for c in report.loss_cuts), "cut dual mismatch")
                            losses += loss
                bundles = report.dependency_witnesses
                rows.append({**row, "status": report.status, "eligible_factor_count": len(p.factors),
                             "world_count": p.world_count, "factor_witnesses": family_json(report.factor_witnesses),
                             "dependency_witnesses": family_json(bundles),
                             "loss_cuts": family_json(report.loss_cuts),
                             "conflict_cores": family_json(report.conflict_cores),
                             "withdrawal_checks": checks, "modeled_loss_subsets": losses})
    check(seen == set(old), "missing reference units")
    certain = [r for r in rows if r["status"] in lab.CERTAIN]
    summary = {
        "query_units": len(rows),
        "status_counts": dict(sorted(Counter(r["status"] for r in rows).items())),
        "certain_units": len(certain),
        "factor_witness_count": sum(len(r["factor_witnesses"]) for r in certain),
        "dependency_bundle_count": sum(len(r["dependency_witnesses"]) for r in certain),
        "multiple_witness_units": sum(len(r["dependency_witnesses"]) > 1 for r in certain),
        "empty_witness_units": sum([] in r["dependency_witnesses"] for r in certain),
        "single_ref_cut_units": sum(any(len(c) == 1 for c in r["loss_cuts"]) for r in certain),
        "minimal_loss_cut_count": sum(len(r["loss_cuts"]) for r in certain),
        "withdrawal_checks": sum(r.get("withdrawal_checks", 0) for r in rows),
        "certain_units_loss_subsets": sum(r["modeled_loss_subsets"] for r in certain),
        "conflict_core_count": sum(len(r.get("conflict_cores", [])) for r in rows),
    }
    return {"profile": "mem-chr-01d2-posthoc-characterization-v1", "synthetic_only": True,
            "source_sha256": PINS, "prior_engine_executed": False, "summary": summary, "rows": rows}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: characterize_mem_chr_01d2.py CHECKOUT NEW_JSON")
    root, output = map(Path, sys.argv[1:])
    report = characterize(root)
    with output.open("x", encoding="utf-8") as f:
        json.dump(report, f, sort_keys=True, indent=2)
        f.write("\n")
    print("MEM01D2_SUMMARY " + json.dumps(report["summary"], sort_keys=True))
    import base64
    data = output.read_bytes()
    print("MEM01D2_RAW " + json.dumps({"bytes": len(data), "sha256": sha(data),
          "git_blob_sha1": hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()}, sort_keys=True))
    payload = base64.b64encode(data).decode("ascii")
    for i in range(0, len(payload), 4096):
        print(f"MEM01D2_CHUNK {i//4096:05d} {payload[i:i+4096]}")
    print("MEM01D2_END")
