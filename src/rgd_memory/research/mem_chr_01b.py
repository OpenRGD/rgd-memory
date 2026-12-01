"""Finite synthetic query-sufficiency lab. No IO outside explicit local CLI paths.

All identifiers, domains, permissions and constraints are test constructs.
No source, anchor, Life, History, Vault or actuation authority is implemented.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from copy import deepcopy
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re
from time import perf_counter_ns

MAX_WORLDS = 4096
MAX_BYTES = 65536
JOINT_ROW_CAP = 4
FALLBACK_BYTE_CAP = 16384
SEED = 120126
METHODS = ("B0", "B1", "B2", "B3", "B4")
LABEL = {(False,): "PROVED_FALSE", (True,): "PROVED_TRUE",
         (False, True): "UNKNOWN", (): "INCONSISTENT_INPUT"}
TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def digest(value):
    return hashlib.sha256(wire(value)).hexdigest()


def fields(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()), "unexpected fields")


def token(value):
    require(type(value) is str and TOKEN.fullmatch(value) is not None, "invalid identifier")


def integer(value):
    require(type(value) is int and 0 <= value <= 1000000, "invalid bounded integer")


def unique_ids(rows):
    require(type(rows) is list and 1 <= len(rows) <= 64, "invalid list size")
    ids = []
    for row in rows:
        token(row["id"])
        ids.append(row["id"])
    require(len(ids) == len(set(ids)), "duplicate identifiers")
    return set(ids)


def id_subset(values, allowed):
    require(type(values) is list and all(type(x) is str for x in values),
            "invalid reference list")
    require(len(set(values)) == len(values) and set(values) <= allowed, "unknown or duplicate reference")


def validate_case(case):
    fields(case, "id description domains evidence queries snapshots")
    token(case["id"])
    require(type(case["description"]) is str and len(case["description"]) <= 1024, "description")
    domains = case["domains"]
    require(type(domains) is dict and 1 <= len(domains) <= 12, "invalid domains")
    count = 1
    for name, vals in domains.items():
        token(name)
        require(type(vals) is list and 1 <= len(vals) <= 8, "invalid domain size")
        for val in vals:
            integer(val)
        require(vals == sorted(set(vals)), "domain must be sorted unique")
        count *= len(vals)
    require(count <= MAX_WORLDS, "world budget exceeded")
    evidence = case["evidence"]
    require(type(evidence) is list and len(evidence) <= 64, "evidence limit")
    evid_ids = unique_ids(evidence) if evidence else set()
    for e in evidence:
        fields(e, "id vars rows commit")
        integer(e["commit"])
        id_subset(e["vars"], set(domains))
        require(bool(e["vars"]), "empty factor scope")
        require(type(e["rows"]) is list and len(e["rows"]) <= MAX_WORLDS, "factor limit")
        for row in e["rows"]:
            require(type(row) is list and len(row) == len(e["vars"]), "factor arity")
            for var, val in zip(e["vars"], row):
                integer(val)
                require(val in domains[var], "factor value outside domain")
        require(len(set(map(tuple, e["rows"]))) == len(e["rows"]), "duplicate factor row")
    query_ids = unique_ids(case["queries"])
    for q in case["queries"]:
        fields(q, "id clauses")
        clauses = q["clauses"]
        require(type(clauses) is list and 1 <= len(clauses) <= 12, "query size")
        seen = set()
        for pair in clauses:
            require(type(pair) is list and len(pair) == 2, "query clause")
            var, val = pair
            require(type(var) is str and var in domains and var not in seen, "query variable")
            seen.add(var)
            integer(val)
            require(val in domains[var], "query domain")
    unique_ids(case["snapshots"])
    for s in case["snapshots"]:
        fields(s, "id cut revision principal active readable allowed fallback")
        integer(s["cut"])
        token(s["revision"])
        token(s["principal"])
        id_subset(s["active"], evid_ids)
        id_subset(s["readable"], evid_ids)
        id_subset(s["allowed"], query_ids)
        require(type(s["fallback"]) is bool, "fallback policy")
    require(len(wire(case)) <= MAX_BYTES, "fixture byte limit")


def validate_inputs(data, expectations):
    fields(data, "format synthetic_only cases")
    require(data["format"] == "mem-chr-01b-synthetic-fixtures-v1"
            and data["synthetic_only"] is True, "not synthetic fixture profile")
    ids = unique_ids(data["cases"])
    fields(expectations, "format description cases")
    require(expectations["format"] == "mem-chr-01b-hand-reviewed-expectations-v1", "expectation profile")
    require(type(expectations["cases"]) is dict and set(expectations["cases"]) == ids, "expectation coverage")
    for case in data["cases"]:
        validate_case(case)
        expected = expectations["cases"][case["id"]]
        require(set(expected) == {s["id"] for s in case["snapshots"]}, "snapshot coverage")
        for row in expected.values():
            require(set(row) == {q["id"] for q in case["queries"]}, "query coverage")
            require(all(v in set(LABEL.values()) | {"ACCESS_DENIED"} for v in row.values()), "expectation class")


def compile_view(case, snapshot):
    """Only eligible, currently readable, active source factors reach methods.

    Cut is an abstract inclusive, verified-by-fixture commit ordinal. The active
    and readable lists are supplied fixture policies, not calculated permissions.
    Domains/query vocabulary are public synthetic declarations.
    """
    validate_case(case)
    require(snapshot in case["snapshots"], "unknown snapshot")
    eligible = [deepcopy(e) for e in case["evidence"]
                if e["id"] in snapshot["active"] and e["id"] in snapshot["readable"]
                and e["commit"] <= snapshot["cut"]]
    return {"case": case["id"], "snapshot": snapshot["id"],
            "revision": snapshot["revision"], "principal": snapshot["principal"],
            "cut": snapshot["cut"], "domains": deepcopy(case["domains"]),
            "factors": eligible, "queries": [deepcopy(q) for q in case["queries"]
                                             if q["id"] in snapshot["allowed"]],
            "fallback": snapshot["fallback"]}


def lookup_query(view, qid):
    return next((q for q in view["queries"] if q["id"] == qid), None)


def scope_descriptor(view):
    """Trusted-by-fixture query context; no factor tables in projection queries.

    This is not a credential, authorization service or authenticated receipt.
    The local experiment compiler is the only producer.
    """
    return {"case": view["case"], "principal": view["principal"],
            "view_digest": digest(view), "allowed": [q["id"] for q in view["queries"]]}


def result(values, refs=(), work=0, fallback=False, reason=None):
    vals = tuple(sorted(set(values)))
    return {"status": LABEL[vals], "answer_set": list(vals), "support_refs": sorted(refs),
            "query_work": work, "fallback_used": fallback, "fallback_work": 0,
            "fallback_bytes": 0, "reason": reason}


def denied():
    return {"status": "ACCESS_DENIED", "answer_set": [], "support_refs": [],
            "query_work": 0, "fallback_used": False, "fallback_work": 0,
            "fallback_bytes": 0, "reason": "QUERY_NOT_ALLOWED"}


def oracle(view, qid):
    """B0: independent brute Cartesian enumeration; no component solver."""
    query = lookup_query(view, qid)
    if query is None:
        return denied()
    keys = sorted(view["domains"])
    factors = [(tuple(e["vars"]), set(map(tuple, e["rows"]))) for e in view["factors"]]
    values, visited = set(), 0
    for tup in product(*(view["domains"][k] for k in keys)):
        visited += 1
        world = dict(zip(keys, tup))
        if all(tuple(world[k] for k in scope) in rows for scope, rows in factors):
            values.add(all(world[k] == v for k, v in query["clauses"]))
    return result(values, (e["id"] for e in view["factors"]), visited)


def components(view):
    """Connected factor scopes; singleton variables remain explicit."""
    graph = {k: set() for k in view["domains"]}
    for e in view["factors"]:
        for v in e["vars"]:
            graph[v].update(e["vars"])
    unseen = set(graph)
    output = []
    while unseen:
        pending, comp = [min(unseen)], set()
        while pending:
            v = pending.pop()
            if v not in comp:
                comp.add(v)
                pending.extend(sorted(graph[v] - comp))
        unseen -= comp
        output.append(sorted(comp))
    return output


def solve_component(view, keys):
    """Independent incremental backtracking; prune complete factor scopes."""
    relevant = [(tuple(e["vars"]), set(map(tuple, e["rows"])))
                for e in view["factors"] if set(e["vars"]) <= set(keys)]
    rows, visits = [], 0
    partial = {}

    def visit(i):
        nonlocal visits
        if i == len(keys):
            rows.append(tuple(partial[k] for k in keys))
            return
        k = keys[i]
        for v in view["domains"][k]:
            partial[k] = v
            visits += 1
            if all(not all(x in partial for x in scope)
                   or tuple(partial[x] for x in scope) in allowed
                   for scope, allowed in relevant):
                visit(i + 1)
        partial.pop(k, None)

    visit(0)
    return rows, visits


def build_projection(view, relational):
    """B1 exact marginals; B2 bounded component relations plus marginals.

    The projection contains allowed queries and opaque source references only,
    not the raw factor tables. Any impossible component flags global inconsistency.
    """
    groups, visits, inconsistent = [], 0, False
    for keys in components(view):
        rows, used = solve_component(view, keys)
        visits += used
        inconsistent |= not bool(rows)
        if relational and 1 < len(keys) and len(rows) <= JOINT_ROW_CAP:
            groups.append({"vars": keys, "rows": [list(r) for r in rows]})
        else:
            for i, key in enumerate(keys):
                groups.append({"vars": [key], "rows": [[v] for v in sorted({r[i] for r in rows})]})
    projection = {"view_digest": digest(view), "queries": deepcopy(view["queries"]),
                  "refs": sorted(e["id"] for e in view["factors"]), "groups": groups,
                  "inconsistent": inconsistent, "relational": relational}
    require(len(wire(projection)) <= MAX_BYTES, "projection byte budget exceeded")
    return projection, visits


def query_projection(scope, projection, qid):
    """Evaluate only the projection and compiler-supplied scope descriptor."""
    if qid not in scope["allowed"]:
        return denied()
    require(projection["view_digest"] == scope["view_digest"], "projection scope mismatch")
    query = next(q for q in projection["queries"] if q["id"] == qid)
    if projection["inconsistent"]:
        return result((), projection["refs"])
    clauses = dict(query["clauses"])
    relevant = [g for g in projection["groups"] if set(g["vars"]) & set(clauses)]
    values, visited = set(), 0
    for combination in product(*(g["rows"] for g in relevant)):
        visited += 1
        world = {k: v for g, row in zip(relevant, combination) for k, v in zip(g["vars"], row)}
        values.add(all(world[k] == v for k, v in clauses.items()))
    return result(values, projection["refs"], visited)


def query_fallback(view, scope, projection, qid):
    require(scope == scope_descriptor(view), "fallback scope mismatch")
    base = query_projection(scope, projection, qid)
    if base["status"] != "UNKNOWN":
        return base
    if not view["fallback"]:
        base["reason"] = "FALLBACK_DISABLED"
        return base
    if len(wire(view)) > FALLBACK_BYTE_CAP:
        base["reason"] = "FALLBACK_BUDGET"
        return base
    # Reuse the independent exact source enumerator as the authorized fallback;
    # explicitly charge its work. No access to hidden or inactive factors.
    exact = oracle(view, qid)
    exact["fallback_work"] = exact["query_work"]
    exact["query_work"] = base["query_work"]
    exact["fallback_bytes"] = len(wire(view))
    exact["fallback_used"] = True
    exact["reason"] = "EXACT_AUTHORIZED_VIEW"
    return exact


class RevisionCache:
    """One bounded derived projection per fixture/principal; replace on any view change."""
    def __init__(self):
        self._entries = {}

    def lookup(self, scope):
        key = (scope["case"], scope["principal"])
        entry = self._entries.get(key)
        require(entry is not None and entry["view_digest"] == scope["view_digest"],
                "cache entry unavailable or stale")
        return entry

    def get(self, view):
        scope = scope_descriptor(view)
        key = (scope["case"], scope["principal"])
        old = self._entries.get(key)
        if old is not None and old["view_digest"] == scope["view_digest"]:
            return old, 0, "HIT"
        if old is None and len(self._entries) >= 64:
            raise ValueError("cache entry budget")
        new, work = build_projection(view, True)
        self._entries[key] = new
        return new, work, "MISS" if old is None else "REBUILD"


def run_study(data, expectations):
    """Explicit comparative run only. CI never calls this on the frozen corpus."""
    validate_inputs(data, expectations)
    rng = random.Random(SEED)
    cache = RevisionCache()
    rows = []
    for case in data["cases"]:
        for snapshot in case["snapshots"]:
            view = compile_view(case, snapshot)
            scope = scope_descriptor(view)
            # Fixed seeded method-order shuffle per snapshot; chronological snapshot
            # order preserved for the cache. Build work counted once per method/view.
            order = list(METHODS)
            rng.shuffle(order)
            for method in order:
                projection, build, cache_status = None, 0, "N/A"
                t0 = perf_counter_ns()
                if method in {"B1", "B2", "B3"}:
                    projection, build = build_projection(view, method != "B1")
                elif method == "B4":
                    projection, build, cache_status = cache.get(view)
                build_ns = perf_counter_ns() - t0
                for index, query in enumerate(case["queries"]):
                    qid = query["id"]
                    t0 = perf_counter_ns()
                    if method == "B0":
                        answer = oracle(view, qid)
                    elif method == "B3":
                        answer = query_fallback(view, scope, projection, qid)
                    elif method == "B4":
                        if qid not in scope["allowed"]:
                            answer = denied()
                        else:
                            answer = query_projection(scope, cache.lookup(scope), qid)
                    else:
                        answer = query_projection(scope, projection, qid)
                    elapsed = perf_counter_ns() - t0
                    rows.append({"case": case["id"], "snapshot": snapshot["id"],
                                 "method": method, "query": qid, "scope_digest": scope["view_digest"],
                                 "eligible_view_bytes": len(wire(view)),
                                 "projection_bytes": len(wire(projection)) if projection is not None else 0,
                                 "build_work": build if index == 0 else 0,
                                 "build_ns": build_ns if index == 0 else 0,
                                 "query_ns": elapsed, "cache_status": cache_status if index == 0 else
                                 ("HIT" if method == "B4" and qid in scope["allowed"] else "N/A"), **answer})
    # Scoring only after all methods run; expected labels are not consulted
    # by the oracle, projection construction, fallback or query methods.
    by_key = {(r["case"], r["snapshot"], r["query"]): r
              for r in rows if r["method"] == "B0"}
    for row in rows:
        key = (row["case"], row["snapshot"], row["query"])
        reference = by_key[key]
        row["oracle_status"] = reference["status"]
        row["oracle_answer_set"] = reference["answer_set"]
        row["exact_agreement"] = (row["status"], row["answer_set"]) == (reference["status"], reference["answer_set"])
        row["false_certain"] = (row["status"] in {"PROVED_TRUE", "PROVED_FALSE"}
                                and not row["exact_agreement"])
        row["omitted_possible_answer"] = not set(reference["answer_set"]) <= set(row["answer_set"])
        row["denied_leak"] = reference["status"] == "ACCESS_DENIED" and (
            row["status"] != "ACCESS_DENIED" or bool(row["answer_set"] or row["support_refs"]))
        row["oracle_matches_expectation"] = reference["status"] == expectations["cases"][key[0]][key[1]][key[2]]
        row["inconsistency_misclassification"] = (
            (reference["status"] == "INCONSISTENT_INPUT") != (row["status"] == "INCONSISTENT_INPUT"))
        row["unexpected_access_denial"] = (row["status"] == "ACCESS_DENIED"
                                           and reference["status"] != "ACCESS_DENIED")
        row["unnecessary_abstention"] = (row["status"] == "UNKNOWN" and
                                          reference["status"] in {"PROVED_TRUE", "PROVED_FALSE"})
        row["invalid_support_ref"] = not set(row["support_refs"]) <= set(reference["support_refs"])
    errors = ("false_certain", "omitted_possible_answer", "denied_leak",
              "inconsistency_misclassification", "unexpected_access_denial", "invalid_support_ref")
    summaries = {}
    for method in METHODS:
        selected = [r for r in rows if r["method"] == method]
        summaries[method] = {"queries": len(selected),
                             "certain": sum(r["status"] in {"PROVED_TRUE", "PROVED_FALSE"} for r in selected),
                             "exact_agreement": sum(r["exact_agreement"] for r in selected),
                             "unnecessary_abstention": sum(r["unnecessary_abstention"] for r in selected),
                             "fallback_count": sum(r["fallback_used"] for r in selected),
                             "fallback_bytes": sum(r["fallback_bytes"] for r in selected),
                             "rebuild_count": sum(r["cache_status"] == "REBUILD" for r in selected),
                             **{k: sum(r[k] for r in selected) for k in errors}}
    gates = {"oracle_matches_manual_labels": all(r["oracle_matches_expectation"] for r in rows),
             **{"zero_" + k: not any(r[k] for r in rows) for k in errors}}
    # Deliberately wrong, analytically scoped controls. Only permitted synthetic
    # F03/F07 query units; no cached source content or protected evidence emitted.
    negatives = []
    for case in data["cases"]:
        if case["id"] not in {"F03", "F07"}:
            continue
        for snapshot in case["snapshots"]:
            view = compile_view(case, snapshot)
            if case["id"] == "F03" and lookup_query(view, "recorded") is not None:
                status = "PROVED_TRUE" if case["domains"]["claimed_time"][0] <= snapshot["cut"] else "PROVED_FALSE"
                ref = by_key[(case["id"], snapshot["id"], "recorded")]
                negatives.append({"method": "N1_NAIVE_EVENT_TIME", "case": case["id"],
                                  "snapshot": snapshot["id"], "query": "recorded",
                                  "status": status, "oracle_status": ref["status"],
                                  "wrong_certainty": status != ref["status"]})
            elif case["id"] == "F07" and snapshot["id"] != "initial":
                for qid in ("past", "future"):
                    if lookup_query(view, qid) is None:
                        continue
                    status = by_key[("F07", "initial", qid)]["status"]
                    ref = by_key[("F07", snapshot["id"], qid)]
                    negatives.append({"method": "N2_UNVERSIONED_CACHE", "case": case["id"],
                                      "snapshot": snapshot["id"], "query": qid, "status": status,
                                      "oracle_status": ref["status"],
                                      "wrong_certainty": status in {"PROVED_TRUE", "PROVED_FALSE"}
                                      and status != ref["status"]})
    return {"profile": "mem-chr-01b-finite-synthetic-study-v1", "synthetic_only": True,
            "seed": SEED, "rows": rows, "negative_controls": negatives,
            "method_summary": summaries, "gates": gates, "all_gates_pass": all(gates.values())}


def read_json(path):
    raw = path.read_bytes()
    require(len(raw) <= 262144, "input byte budget")
    def pairs(items):
        require(len(dict(items)) == len(items), "duplicate JSON key")
        return dict(items)
    def invalid(_):
        raise ValueError("nonfinite JSON")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=invalid)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--check-fixtures", action="store_true")
    modes.add_argument("--execute", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    folder = args.root / "research/mem_chr_01b"
    data = read_json(folder / "fixtures.json")
    expected = read_json(folder / "oracle_expectations.json")
    validate_inputs(data, expected)
    if args.check_fixtures:
        require(args.output is None, "no output for check")
        print(json.dumps({"status": "FIXTURE_STRUCTURE_VALID", "synthetic_only": True,
                          "cases": len(data["cases"]),
                          "snapshots": sum(len(c["snapshots"]) for c in data["cases"]),
                          "comparative_execution": False}, sort_keys=True))
        return
    require(args.output is not None, "explicit output path required")
    require(not args.output.exists(), "refuse overwrite")
    report = run_study(data, expected)
    report["input_sha256"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                              for p in (folder / "fixtures.json", folder / "oracle_expectations.json")}
    report["engine_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write("\n")
    print(json.dumps({"synthetic_only": True, "all_gates_pass": report["all_gates_pass"],
                      "row_count": len(report["rows"]), "output": str(args.output)}, sort_keys=True))
    if not report["all_gates_pass"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
