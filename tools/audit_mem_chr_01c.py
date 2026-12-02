"""Independent finite-table audit for the frozen synthetic MEM-CHR-01B corpus.

Does not import the study implementation. Reconstructs admissible assignments
by natural joins of evidence tables, then independent component projections.
This is a second implementation by the same research assistant, not external
peer review, physical validation, or an independent data sample.
"""
from __future__ import annotations

from collections import Counter
import hashlib
from itertools import product
import json
from math import prod
from pathlib import Path
import statistics
import sys

METHODS = ("B0", "B1", "B2", "B3", "B4")
LABEL = {(): "INCONSISTENT_INPUT", (False,): "PROVED_FALSE",
         (True,): "PROVED_TRUE", (False, True): "UNKNOWN"}
CERTAIN = {"PROVED_TRUE", "PROVED_FALSE"}
ERRORS = ("false_certain", "omitted_possible_answer", "denied_leak",
          "inconsistency_misclassification", "unexpected_access_denial",
          "invalid_support_ref")


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def wire(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def natural_join(domains, factors):
    """Join explicit relations first; expand unconstrained variables last."""
    records = [{}]
    for f in factors:
        joined = []
        for partial in records:
            for row in f["rows"]:
                binding = dict(zip(f["vars"], row))
                if all(k not in partial or partial[k] == v for k, v in binding.items()):
                    joined.append({**partial, **binding})
        records = joined
    worlds = set()
    keys = sorted(domains)
    for partial in records:
        missing = [k for k in keys if k not in partial]
        for values in product(*(domains[k] for k in missing)):
            full = {**partial, **dict(zip(missing, values))}
            worlds.add(tuple(full[k] for k in keys))
    return [dict(zip(keys, row)) for row in sorted(worlds)]


def partition(domains, factors):
    # Independent union-by-set implementation.
    sets = [{k} for k in sorted(domains)]
    for f in factors:
        scope = set(f["vars"])
        touched = [g for g in sets if g & scope]
        sets = [g for g in sets if not g & scope] + [set().union(*touched)]
    return sorted(map(sorted, sets))


def prefix_count(domains, keys, factors):
    # Count attempted extensions of admissible prefixes, no recursive solver.
    total = 0
    for i, key in enumerate(keys):
        prefix = keys[:i]
        completed = [f for f in factors if set(f["vars"]) <= set(prefix)]
        prefixes = natural_join({k: domains[k] for k in prefix}, completed)
        total += len(prefixes) * len(domains[key])
    return total


def project(view, relational, digest):
    groups, bad, build = [], False, 0
    for keys in partition(view["domains"], view["factors"]):
        factors = [f for f in view["factors"] if set(f["vars"]) <= set(keys)]
        domains = {k: view["domains"][k] for k in keys}
        worlds = natural_join(domains, factors)
        bad = bad or not worlds
        build += prefix_count(domains, keys, factors)
        if relational and len(keys) > 1 and len(worlds) <= 4:
            groups.append({"vars": keys, "rows": [[w[k] for k in keys] for w in worlds]})
        else:
            for k in keys:
                groups.append({"vars": [k], "rows": [[x] for x in sorted({w[k] for w in worlds})]})
    p = {"view_digest": digest, "queries": view["queries"],
         "refs": sorted(f["id"] for f in view["factors"]),
         "groups": groups, "inconsistent": bad, "relational": relational}
    return p, build


def truth(worlds, clauses):
    return sorted({all(w[k] == v for k, v in clauses) for w in worlds})


def projected_truth(p, clauses):
    if p["inconsistent"]:
        return [], 0
    names = {k for k, v in clauses}
    # Treat each retained group as an independent explicit relation.
    groups = [g for g in p["groups"] if names.intersection(g["vars"])]
    worlds = []
    for combination in product(*(g["rows"] for g in groups)):
        world = {}
        for group, row in zip(groups, combination):
            world.update(zip(group["vars"], row))
        worlds.append(world)
    return truth(worlds, clauses), len(worlds)


def view_for(case, snap):
    factors = [f for f in case["evidence"]
               if f["commit"] <= snap["cut"] and f["id"] in snap["readable"]
               and f["id"] in snap["active"]]
    return {"case": case["id"], "snapshot": snap["id"],
            "revision": snap["revision"], "principal": snap["principal"],
            "cut": snap["cut"], "domains": case["domains"], "factors": factors,
            "queries": [q for q in case["queries"] if q["id"] in snap["allowed"]],
            "fallback": snap["fallback"]}


def audit(frozen, result_path):
    fixture_path = frozen / "research/mem_chr_01b/fixtures.json"
    expectation_path = frozen / "research/mem_chr_01b/oracle_expectations.json"
    cases = json.loads(fixture_path.read_bytes())["cases"]
    manual = json.loads(expectation_path.read_bytes())["cases"]
    report = json.loads(result_path.read_bytes())
    check(report["synthetic_only"] is True and report["seed"] == 120126, "study identity")
    check(report["engine_sha256"] == sha(frozen / "src/rgd_memory/research/mem_chr_01b.py"), "engine hash")
    check(report["input_sha256"] == {p.name: sha(p) for p in (fixture_path, expectation_path)}, "input hashes")
    rows = report["rows"]
    indexed = {(r["case"], r["snapshot"], r["query"], r["method"]): r for r in rows}
    check(len(indexed) == len(rows), "duplicate result row")
    seen = set()
    scope_seen = set()
    negatives = []
    exact_status = {}
    view_sizes = {}
    for case in cases:
        for snap in case["snapshots"]:
            view = view_for(case, snap)
            digest = hashlib.sha256(wire(view)).hexdigest()
            view_bytes = len(wire(view))
            worlds = natural_join(view["domains"], view["factors"])
            refs = sorted(f["id"] for f in view["factors"])
            full_work = prod(map(len, view["domains"].values()))
            flat, flat_build = project(view, False, digest)
            rel, rel_build = project(view, True, digest)
            cache_key = (case["id"], snap["principal"])
            cache_first = "REBUILD" if cache_key in scope_seen else "MISS"
            scope_seen.add(cache_key)
            view_sizes[(case["id"], snap["id"])] = (view_bytes, len(wire(flat)), len(wire(rel)))
            for i, q in enumerate(case["queries"]):
                key3 = (case["id"], snap["id"], q["id"])
                allowed = q["id"] in snap["allowed"]
                exact = truth(worlds, q["clauses"]) if allowed else []
                os = LABEL[tuple(exact)] if allowed else "ACCESS_DENIED"
                exact_status[key3] = os
                check(manual[case["id"]][snap["id"]][q["id"]] == os, f"manual {key3}")
                for method in METHODS:
                    key = (*key3, method)
                    check(key in indexed, f"missing {key}")
                    seen.add(key)
                    r = indexed[key]
                    p = flat if method == "B1" else rel
                    size = 0 if method == "B0" else len(wire(p))
                    build = 0 if method == "B0" or i else (flat_build if method == "B1" else rel_build)
                    cache_status = "N/A"
                    if method == "B4":
                        cache_status = cache_first if i == 0 else ("HIT" if allowed else "N/A")
                    fallback_used, fallback_work, fallback_bytes = False, 0, 0
                    reason = None
                    if not allowed:
                        vals, work, status, support = [], 0, "ACCESS_DENIED", []
                        reason = "QUERY_NOT_ALLOWED"
                    else:
                        support = refs
                        if method == "B0":
                            vals, work = exact, full_work
                        else:
                            vals, work = projected_truth(p, q["clauses"])
                        if method == "B3" and vals == [False, True]:
                            if not snap["fallback"]:
                                reason = "FALLBACK_DISABLED"
                            elif view_bytes > 16384:
                                reason = "FALLBACK_BUDGET"
                            else:
                                vals = exact
                                fallback_used, fallback_work, fallback_bytes = True, full_work, view_bytes
                                reason = "EXACT_AUTHORIZED_VIEW"
                        status = LABEL[tuple(vals)]
                    same = (status, vals) == (os, exact)
                    want = {"status": status, "answer_set": vals, "support_refs": support,
                            "scope_digest": digest, "eligible_view_bytes": view_bytes,
                            "projection_bytes": size, "build_work": build, "query_work": work,
                            "fallback_used": fallback_used, "fallback_work": fallback_work,
                            "fallback_bytes": fallback_bytes, "reason": reason, "cache_status": cache_status,
                            "oracle_status": os, "oracle_answer_set": exact, "exact_agreement": same,
                            "false_certain": status in CERTAIN and not same,
                            "omitted_possible_answer": not set(exact) <= set(vals),
                            "denied_leak": os == "ACCESS_DENIED" and (status != os or bool(vals or support)),
                            "oracle_matches_expectation": True,
                            "inconsistency_misclassification": (os == "INCONSISTENT_INPUT") != (status == "INCONSISTENT_INPUT"),
                            "unexpected_access_denial": status == "ACCESS_DENIED" and os != "ACCESS_DENIED",
                            "unnecessary_abstention": status == "UNKNOWN" and os in CERTAIN,
                            "invalid_support_ref": not set(support) <= set(refs if allowed else [])}
                    for field, value in want.items():
                        check(r[field] == value, f"{key} {field}: {r[field]!r} != {value!r}")
                    for field in ("build_ns", "query_ns"):
                        check(type(r[field]) is int and r[field] >= 0, f"{key} timing")
                    check(i == 0 or r["build_ns"] == 0, f"{key} duplicate build timing")
            if case["id"] == "F03" and "recorded" in snap["allowed"]:
                status = "PROVED_TRUE" if case["domains"]["claimed_time"][0] <= snap["cut"] else "PROVED_FALSE"
                ref = exact_status[(case["id"], snap["id"], "recorded")]
                negatives.append({"method": "N1_NAIVE_EVENT_TIME", "case": case["id"], "snapshot": snap["id"],
                                  "query": "recorded", "status": status, "oracle_status": ref,
                                  "wrong_certainty": status != ref})
            if case["id"] == "F07" and snap["id"] != "initial":
                for qid in ("past", "future"):
                    if qid not in snap["allowed"]:
                        continue
                    status = exact_status[("F07", "initial", qid)]
                    ref = exact_status[("F07", snap["id"], qid)]
                    negatives.append({"method": "N2_UNVERSIONED_CACHE", "case": case["id"], "snapshot": snap["id"],
                                      "query": qid, "status": status, "oracle_status": ref,
                                      "wrong_certainty": status in CERTAIN and status != ref})
    check(seen == set(indexed), "extra rows")
    check(len(view_sizes) == 26 and len(exact_status) == 57 and len(rows) == 285, "coverage")
    check(negatives == report["negative_controls"], "negative controls")
    summary, costs = {}, {}
    for method in METHODS:
        selected = [r for r in rows if r["method"] == method]
        summary[method] = {"queries": len(selected),
                           "certain": sum(r["status"] in CERTAIN for r in selected),
                           "exact_agreement": sum(r["exact_agreement"] for r in selected),
                           "unnecessary_abstention": sum(r["unnecessary_abstention"] for r in selected),
                           "fallback_count": sum(r["fallback_used"] for r in selected),
                           "fallback_bytes": sum(r["fallback_bytes"] for r in selected),
                           "rebuild_count": sum(r["cache_status"] == "REBUILD" for r in selected),
                           **{k: sum(r[k] for r in selected) for k in ERRORS}}
        check(summary[method] == report["method_summary"][method], f"aggregate {method}")
        sizes = {(r["case"], r["snapshot"]): r["projection_bytes"] for r in selected}
        costs[method] = {
            "status_counts": dict(Counter(r["status"] for r in selected)),
            "snapshot_projection_bytes_sum": sum(sizes.values()),
            "snapshot_projection_bytes_min": min(sizes.values()),
            "snapshot_projection_bytes_max": max(sizes.values()),
            "build_partial_visits": sum(r["build_work"] for r in selected),
            "query_visits": sum(r["query_work"] for r in selected),
            "fallback_full_world_visits": sum(r["fallback_work"] for r in selected),
            "fallback_still_unknown": sum(r["fallback_used"] and r["status"] == "UNKNOWN" for r in selected),
            "fallback_resolved": sum(r["fallback_used"] and r["status"] in CERTAIN for r in selected),
            "cache_states": dict(Counter(r["cache_status"] for r in selected)),
            "query_ns_median_descriptive": statistics.median(r["query_ns"] for r in selected),
            "query_ns_max_descriptive": max(r["query_ns"] for r in selected),
        }
    gates = {"oracle_matches_manual_labels": True,
             **{"zero_" + k: not any(r[k] for r in rows) for k in ERRORS}}
    check(gates == report["gates"] and all(gates.values()) == report["all_gates_pass"], "gate flags")
    def contrast(old, new):
        return [{"case": key[0], "snapshot": key[1], "query": key[2],
                 "before": indexed[(*key, old)]["status"], "after": indexed[(*key, new)]["status"]}
                for key in exact_status if indexed[(*key, old)]["status"] != indexed[(*key, new)]["status"]]
    return {"audit": "PASS", "synthetic_only": True, "rows_checked": len(rows),
            "snapshots_checked": len(view_sizes), "oracle_units": len(exact_status),
            "result_sha256": sha(result_path), "method_summary": summary, "costs": costs,
            "eligible_snapshot_view_bytes_sum": sum(v[0] for v in view_sizes.values()),
            "scope_size_rows": [{"case": k[0], "snapshot": k[1], "eligible_bytes": v[0],
                                 "flat_bytes": v[1], "relational_bytes": v[2]}
                                for k, v in view_sizes.items()],
            "B1_to_B2": contrast("B1", "B2"), "B2_to_B3": contrast("B2", "B3"),
            "B2_to_B4": contrast("B2", "B4"),
            "negative_controls": negatives, "gates": gates,
            "limits": "Same finite corpus and assistant; no peer review, statistical inference or measured robot performance."}


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: audit_mem_chr_01c.py FROZEN_CHECKOUT RESULTS_JSON NEW_AUDIT_JSON")
    frozen, raw, output = map(Path, sys.argv[1:])
    report = audit(frozen, raw)
    with output.open("x", encoding="utf-8") as f:
        json.dump(report, f, sort_keys=True, indent=2)
        f.write("\n")
    print(json.dumps({k: v for k, v in report.items() if k != "scope_size_rows"}, sort_keys=True))
