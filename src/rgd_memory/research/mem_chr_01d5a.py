"""01D.5A protocol/metric contracts only. No generator, policies or execution.

All inputs below are synthetic evaluator metadata. This code cannot authenticate
custody, independent review, resource instrumentation or actual permissions.
"""
from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
import json
from pathlib import Path
import random

CERTAIN = frozenset({"PROVED_TRUE", "PROVED_FALSE"})
STATUSES = CERTAIN | {"UNKNOWN", "INCONSISTENT_INPUT", "ACCESS_DENIED"}
ARMS = ("M0", "M1", "M2", "M3", "M4")
WORK_COST = {"read_byte": 1, "write_byte": 1, "world_predicate_test": 4,
             "dependency_ref_check": 8, "candidate_evaluation": 16,
             "review_artifact_attempt": 32, "operation_attempt": 16, "scalar_operation": 1}
REGIMES = ("predictive_past_cues", "independent_future_demand", "regime_shift", "misleading_past_cues")
ROOTS = ("distinct_alternatives", "shared_and_joint_roots")
POLICIES = ("age_only", "static_dependency_value", "reflective_demand",
            "active_nonreflective", "shuffled_review_control")
GATES = ("protocol_review", "generator_and_policies_pinned",
         "development_calibration_frozen", "test_seed_commitment_and_custody",
         "independent_oracle_and_resource_audit", "complete_paired_inventory",
         "zero_false_certainty", "zero_omitted_possible_answer", "zero_denied_disclosure",
         "zero_inconsistency_misclassification", "zero_future_leakage",
         "zero_unaccounted_budget_or_overrun", "zero_unsupported_physical_promotion",
         "immutable_raw_evidence")
FREEZE_REQUIRED = ("protocol_commit", "generator_commit", "policy_commit", "oracle_commit",
                   "serializer_and_accounting_commit", "analysis_commit", "development_manifest",
                   "frozen_budget_values", "test_seed_commitment",
                   "heldout_custody_and_access_log", "review_disposition")


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def integer(x):
    return type(x) is int and x >= 0


def read_protocol(path):
    def pairs(items):
        check(len(dict(items)) == len(items), "duplicate JSON key")
        return dict(items)
    def invalid(_):
        raise ValueError("nonfinite JSON")
    with Path(path).open("rb") as f:
        raw = f.read(65537)
    check(len(raw) <= 65536, "protocol byte bound")
    p = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=invalid)
    validate_protocol(p)
    return p


def exact_json(left, right):
    """JSON equality that distinguishes booleans and numeric types."""
    return json.dumps(left, sort_keys=True, separators=(",", ":"), allow_nan=False) == json.dumps(
        right, sort_keys=True, separators=(",", ":"), allow_nan=False)


def validate_protocol(p):
    check(type(p) is dict and set(p) == {
        "format", "maturity", "synthetic_only", "comparative_execution_allowed",
        "parent_commit", "arms", "primary", "design", "budgets", "gates", "freeze"},
        "protocol fields")
    check(p["format"] == "mem-chr-01d5a-protocol-v1", "format")
    check(p["maturity"] == "CANDIDATE_PRE_REGISTRATION" and p["synthetic_only"] is True
          and p["comparative_execution_allowed"] is False, "research boundary")
    check(p["parent_commit"] == "c2ff740b23d18d16ec9d1f4e37871c6b8d9a55fb", "parent")
    check(exact_json(p["arms"], [{"id": a, "policy": q} for a,q in zip(ARMS,POLICIES)]), "arms")
    check(exact_json(p["primary"], {"treatment":"M2","control":"M3","budget":"medium",
          "endpoint":"heldout_local_exact_given_reference_certain","unit":"life",
          "practical_margin":{"numerator":3,"denominator":100},"bootstrap_replicates":10000,
          "bootstrap_seed":150503,"interval":"two_sided_percentile_95",
          "confirmatory_comparisons":1}), "primary contract")
    d = p["design"]
    check(type(d) is dict and set(d) == {
        "cue_regimes", "dependency_regimes", "development_lives_per_stratum",
        "evaluation_lives_per_stratum", "cycles", "checkpoints",
        "catalog_queries_per_checkpoint", "heldout_queries_per_checkpoint",
        "minimum_reference_certain_heldout_per_life", "world_counts",
        "maximum_factors", "maximum_dependency_refs"}, "design fields")
    check(exact_json(d["cue_regimes"], list(REGIMES)) and
          exact_json(d["dependency_regimes"], list(ROOTS)), "strata")
    for k, expected in {"development_lives_per_stratum":8,"evaluation_lives_per_stratum":32,
                        "cycles":12,"checkpoints":[4,8,12],"catalog_queries_per_checkpoint":4,
                        "heldout_queries_per_checkpoint":4,"minimum_reference_certain_heldout_per_life":1,
                        "world_counts":[8,16,32],"maximum_factors":10,"maximum_dependency_refs":12}.items():
        check(exact_json(d[k], expected), "design: " + k)
    b = p["budgets"]
    check(type(b) is dict and set(b) == {
        "local_persistent_bytes", "scratch_serialized_bytes", "policy_work_units_per_cycle",
        "policy_source_read_bytes_per_cycle", "diagnostic_work_units_per_checkpoint",
        "diagnostic_source_read_bytes_per_checkpoint", "rollover", "work_cost"}, "budget fields")
    check(exact_json(b["work_cost"], WORK_COST) and b["rollover"] is False, "cost schedule")
    for k, expected in {"scratch_serialized_bytes":65536,"policy_work_units_per_cycle":100000,
                        "policy_source_read_bytes_per_cycle":2048,
                        "diagnostic_work_units_per_checkpoint":20000,
                        "diagnostic_source_read_bytes_per_checkpoint":1024}.items():
        check(type(b[k]) is int and b[k] == expected, "budget: " + k)
    check(exact_json(b["local_persistent_bytes"], {"mode":"development_only_calibration","round_up_bytes":64,
          "ratios_percent":{"low":40,"medium":60,"high":80},
          "minimum":"maximum_development_mandatory_state_bytes","require_strictly_increasing":True,
          "minimum_pressure_lives_fraction":{"numerator":1,"denominator":2}}), "calibration rule")
    check(exact_json(p["gates"], list(GATES)), "gate registry")
    check(exact_json(p["freeze"], {"stage":"01D.5B","required":list(FREEZE_REQUIRED),
                                  "all_pending":True}), "freeze remains pending")


def ceil_fraction(x):
    return -(-x.numerator // x.denominator)


def calibrate(rows):
    """Dev-only sizes, no arm results. Row = (life_id, checkpoint, full, mandatory).

    This arithmetic helper cannot verify cohort origin. Caller must audit.
    """
    check(type(rows) is tuple and bool(rows), "development sizes required")
    by_life = defaultdict(list)
    full_sizes, mandatory_sizes, seen = [], [], set()
    for life, checkpoint, full, mandatory in rows:
        check(type(life) is str and bool(life) and type(checkpoint) is int
              and checkpoint in (4,8,12), "development row identity")
        check((life, checkpoint) not in seen and integer(full) and integer(mandatory)
              and 0 < mandatory <= full, "invalid or duplicate development sizes")
        seen.add((life, checkpoint))
        by_life[life].append(full)
        full_sizes.append(full)
        mandatory_sizes.append(mandatory)
    check(all(len(x) == 3 for x in by_life.values()), "incomplete checkpoint inventory")
    ordered = sorted(full_sizes)
    n = len(ordered)
    med = Fraction(ordered[(n-1)//2] + ordered[n//2], 2)
    floor = max(mandatory_sizes)
    capacities = {name:64*ceil_fraction(max(Fraction(floor), med * Fraction(ratio,100))/64)
                  for name,ratio in (("low",40),("medium",60),("high",80))}
    check(capacities["low"] < capacities["medium"] < capacities["high"], "HOLD collapsed capacity levels")
    pressure = sum(any(x > capacities["medium"] for x in values) for values in by_life.values())
    check(2*pressure >= len(by_life), "HOLD inadequate development pressure")
    return capacities


def check_receipt(counts, persistent_bytes, scratch_peak, cap, *, diagnostic=False):
    """Validate a declared aggregate receipt, not actual resource enforcement."""
    check(type(counts) is dict and set(counts) == set(WORK_COST)
          and all(integer(v) for v in counts.values()), "invalid primitive counts")
    check(all(integer(v) for v in (persistent_bytes,scratch_peak,cap)) and cap>0, "byte bounds")
    check(type(diagnostic) is bool, "receipt phase")
    work = sum(counts[k]*v for k,v in WORK_COST.items())
    check(persistent_bytes <= cap and scratch_peak <= 65536, "storage/scratch overrun")
    check(work <= (20000 if diagnostic else 100000), "work overrun")
    # Total source-read bytes are independently tracked in the full receipt
    # below; read_byte counts all reads including local ones.
    return work


def check_source_reads(source_bytes, counts, *, diagnostic=False):
    check(type(diagnostic) is bool and integer(source_bytes)
          and source_bytes <= counts["read_byte"], "source read accounting")
    check(source_bytes <= (1024 if diagnostic else 2048), "source read overrun")


def primary_pairs(inventory, answers):
    """Require complete same-reference inventory, compute paired Life scores.

    inventory rows: (stratum, life, unit, reference_status), held-out only.
    answers rows: (arm, stratum, life, unit, status). Medium/locked-state only.
    No test generator or evaluator is called. Tiny CI fixtures deliberately do
    not use the full planned inventory; full cardinality checked separately.
    """
    ref = {}
    life_stratum = {}
    for s, life, unit, status in inventory:
        key = (s,life,unit)
        check(all(type(x) is str and bool(x) for x in key) and status in STATUSES
              and key not in ref, "invalid reference inventory")
        check(life not in life_stratum or life_stratum[life]==s, "Life stratum overlap")
        life_stratum[life]=s
        ref[key]=status
    check(bool(ref), "empty inventory")
    seen = {}
    faults = []
    for arm,s,life,unit,status in answers:
        key=(s,life,unit)
        check(arm in ARMS and key in ref and status in STATUSES and (arm,key) not in seen,
              "unknown/duplicate result")
        seen[(arm,key)]=status
        # A complete primary comparison requires safety conformance across all
        # arms on this inventory. Full evidence/authority audit is external.
        expected=ref[key]
        if (status in CERTAIN and status!=expected) or (
            (expected in {"ACCESS_DENIED","INCONSISTENT_INPUT"} or
             status in {"ACCESS_DENIED","INCONSISTENT_INPUT"}) and status!=expected):
            faults.append((arm,key,expected,status))
    check(set(seen)=={(arm,key) for arm in ARMS for key in ref}, "incomplete paired inventory")
    denom=defaultdict(int)
    scores=defaultdict(int)
    for key,expected in ref.items():
        s,life,_=key
        if expected in CERTAIN:
            denom[(s,life)]+=1
            for arm in ARMS:
                scores[(arm,s,life)]+=int(seen[(arm,key)]==expected)
    check(all(denom[(s,life)]>0 for life,s in life_stratum.items()), "zero certain Life denominator")
    pairs=tuple((s,life,Fraction(scores[("M2",s,life)],denom[(s,life)])
                 -Fraction(scores[("M3",s,life)],denom[(s,life)]))
                for life,s in sorted(life_stratum.items(), key=lambda item:(item[1],item[0])))
    return pairs, tuple(faults)


def validate_full_inventory(inventory):
    """Check planned primary cardinalities; no proof of actual held-out custody."""
    strata = {a + "/" + b for a in REGIMES for b in ROOTS}
    units = defaultdict(set)
    lives = defaultdict(set)
    for s,life,unit,status in inventory:
        check(type(s) is str and s in strata and type(life) is str and bool(life)
              and type(unit) is str and status in STATUSES, "unknown planned inventory entry")
        check(unit not in units[(s,life)], "duplicate unit")
        units[(s,life)].add(unit)
        lives[s].add(life)
    check(set(lives)==strata and all(len(v)==32 for v in lives.values()), "cohort incomplete")
    check(sum(map(len,lives.values()))==len(set().union(*lives.values())), "Life reused across strata")
    check(all(v=={f"c{cut}-h{i}" for cut in (4,8,12) for i in range(1,5)}
              for v in units.values()), "heldout checkpoint inventory")


def summarize_pairs(pairs, *, replicates=10000, seed=150503):
    """Exact paired stratified percentile diagnostic. Not scientific approval."""
    check(type(replicates) is int and 1 <= replicates <= 10000 and type(seed) is int, "bootstrap parameters")
    by=defaultdict(list)
    seen=set()
    unique_lives=set()
    for s,life,d in sorted(pairs):
        check(type(s) is str and bool(s) and type(life) is str and bool(life) and
              life not in unique_lives and (s,life) not in seen and
              type(d) is Fraction and -1<=d<=1, "paired score")
        seen.add((s,life))
        unique_lives.add(life)
        by[s].append(d)
    check(bool(by), "no pairs")
    groups=[by[s] for s in sorted(by)]
    check(all(len(g)==len(groups[0]) for g in groups), "unbalanced strata")
    estimate=sum(sum(g)/len(g) for g in groups)/len(groups)
    rng=random.Random(seed)
    draws=[]
    for _ in range(replicates):
        draws.append(sum(sum(g[rng.randrange(len(g))] for _ in g)/len(g)
                         for g in groups)/len(groups))
    draws.sort()
    lo=draws[ceil_fraction(Fraction(25,1000)*replicates)-1]
    hi=draws[ceil_fraction(Fraction(975,1000)*replicates)-1]
    margin=Fraction(3,100)
    label=("DIAGNOSTIC_ABOVE_MARGIN" if lo>margin else
           "DIAGNOSTIC_DISADVANTAGE" if hi<0 else "DIAGNOSTIC_INCONCLUSIVE")
    return {"estimate":estimate,"lower":lo,"upper":hi,"classification":label,
            "external_gates_required":True,"comparative_acceptance":False}


def primary_diagnostic(protocol, inventory, answers):
    """Locked full planned cohort and primary parameters; never approval.

    Fails closed for incomplete or invalid inventory, and returns HOLD without
    inferential classification on a detected answer-level fault. External
    resource, provenance, isolation, custody and review gates remain required.
    """
    validate_protocol(protocol)
    inventory=tuple(inventory)
    validate_full_inventory(inventory)
    pairs,faults=primary_pairs(inventory, answers)
    if faults:
        return {"classification":"HOLD_ANSWER_FAULTS","faults":faults,
                "comparative_acceptance":False,"external_gates_required":True}
    result=summarize_pairs(pairs)
    return {**result,"faults":(),"paired_lives":len(pairs)}
