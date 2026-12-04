"""Archive-only C.4A representation audit; never run new policy trajectories."""
from __future__ import annotations

from collections import defaultdict
from . import mem_chr_01d5b4c4a as codec
from . import mem_chr_01d5b4c1 as exposure
from . import mem_chr_01d5b4c2 as cost
from . import mem_chr_01d5b4b as cal
from .mem_chr_01d5b3_ipc import strict, wire


def require(ok, message):
    if not ok:
        raise ValueError(message)


def measure(raw):
    m = codec.measure(raw)
    require(m["compact_bytes"] < m["legacy_bytes"], "no structural saving")
    return m


def pair_bounds(s, packets):
    """All C.1 optimistic single-assignment witnesses, not policy inputs."""
    full = {**s,"slots":{},"traces":[],"window":[],"review":None}
    for p in packets:
        if p["scope"] != s["scope"]:
            continue
        exposure.arrivals(full["slots"],p,s["world_count"])
        if p["new_factors"]:
            full["traces"].append(exposure.trace_of(p))
    candidates = []
    for i,a in enumerate(full["traces"]):
        for b in full["traces"][i+1:]:
            if a["outcome"] == b["outcome"]:
                continue
            for q in sorted(set(a["topic"]) & set(b["topic"])):
                r = {"scope":s["scope"],"cycle":s["cycle"],
                     "assignments":[exposure.assignment(q,[a,b],0)],"shuffled":False}
                witness = exposure.minimum_review_state(full,r)
                candidates.append(measure(wire(witness)))
    if not candidates:
        return None
    old = min(candidates,key=lambda x:(x["legacy_bytes"],x["legacy_sha256"]))
    new = min(candidates,key=lambda x:(x["compact_bytes"],x["legacy_sha256"]))
    return {"candidates":len(candidates),"legacy_min_witness":old,
            "compact_min_witness":new}


def stats(rows):
    if not rows:
        return {"count":0}
    old = sum(r["legacy_bytes"] for r in rows)
    new = sum(r["compact_bytes"] for r in rows)
    return {"count":len(rows),"legacy_total_bytes":old,"compact_total_bytes":new,
            "saved_bytes":old-new,
            "legacy_range":[min(r["legacy_bytes"] for r in rows),
                            max(r["legacy_bytes"] for r in rows)],
            "compact_range":[min(r["compact_bytes"] for r in rows),
                             max(r["compact_bytes"] for r in rows)]}


def analyze(root):
    values,source_summary=exposure.load(root)
    c1,c1_summary=cost.load_exposure(root)
    primary={}
    rows=[]
    grouped=defaultdict(list)
    for v in values:
        for phase in ("primary","diagnostic"):
            for r in v[phase]:
                require(r["status"]=="READY","unaccepted archive row")
                raw=r["state"].encode("ascii")
                m=measure(raw)
                require(m["legacy_sha256"]==r["state_sha256"] and
                        m["legacy_bytes"]==r["receipt"]["persistent_bytes"],
                        "original receipt binding")
                row={k:r[k] for k in ("life","stratum","arm","level","cycle","cap")}
                row.update(phase=phase,**m)
                require(m["compact_bytes"] <= row["cap"],"same state exceeds prior cap")
                rows.append(row)
                grouped[(phase,r["arm"],r["level"])].append(row)
                if phase=="primary":
                    key=cal.row_key(r)
                    require(key not in primary,"duplicate primary")
                    primary[key]=r
    require(len(rows)==15360 and len(primary)==12480,"archive inventory")
    witnesses=[]
    for public,stratum in cal.read_dev(root):
        life=public["life"]
        packets=tuple(public["packets"])
        for arm in exposure.ARMS:
            for level in exposure.LEVELS:
                cap=cal.EXPECTED[level]
                for cycle in exposure.CUTS:
                    key=(life,arm,level,cycle)
                    previous=primary[(life,arm,level,cycle-1)]
                    current=primary[key]
                    rec=c1[key]
                    require(rec["locked_state_sha256"]==current["state_sha256"],
                            "C.1 locked state binding")
                    prior=strict(previous["state"].encode("ascii"))
                    before=exposure.ingress(prior,packets[cycle-1])
                    review=exposure.proposal(before)
                    require(bool(review)==rec["adopted"],"C.1 adoption mismatch")
                    actual=measure(wire(exposure.minimum_review_state(before,review))) if review else None
                    pair=pair_bounds(before,packets[:cycle])
                    require((actual["legacy_bytes"] if actual else None)==rec["actual_adopted_min_bytes"],
                            "C.1 actual witness size")
                    require((pair["legacy_min_witness"]["legacy_bytes"] if pair else None)
                            ==rec["optimistic_pair_min_bytes"],"C.1 pair witness size")
                    witnesses.append({"life":life,"stratum":stratum,"arm":arm,"level":level,
                        "cycle":cycle,"cap":cap,"actual_proposal":actual,"optimistic_pair":pair})
    actual_rows=[r for r in witnesses if r["actual_proposal"] is not None]
    pair_rows=[r for r in witnesses if r["optimistic_pair"] is not None]
    require(len(witnesses)==1152 and len(actual_rows)==120 and len(pair_rows)==864,
            "C.1 witness inventory")
    require(c1_summary["total"]["adopted"]==len(actual_rows) and
            c1_summary["total"]["full_prefix_pair_opportunities"]==len(pair_rows),
            "C.1 summary binding")
    def fit(subset, field):
        get = (lambda r:r["actual_proposal"]) if field=="actual" else (
               lambda r:r["optimistic_pair"]["compact_min_witness"])
        result=stats([get(r) for r in subset])
        result["fits_legacy_cap"]=sum(get(r)["compact_bytes"]<=r["cap"] for r in subset)
        return result
    summary={"profile":"mem-chr-01d5b4c4a-archive-audit-v1","codec":codec.PROFILE,
        "source_run":47164391004,"source_summary_sha256":exposure.SUMMARY_SHA,
        "exposure_run":47167135708,"source_rows_reaudited":source_summary["ready_reaudited"],
        "round_trips":len(rows),"primary":stats([r for r in rows if r["phase"]=="primary"]),
        "diagnostic":stats([r for r in rows if r["phase"]=="diagnostic"]),
        "by_arm_level":{" / ".join(k):stats(v) for k,v in sorted(grouped.items())},
        "scheduled_witnesses":len(witnesses),
        "actual_proposals":fit(actual_rows,"actual"),
        "optimistic_pairs":fit(pair_rows,"pair"),
        "witnesses_by_arm_level":{a+"/"+l:{
            "actual":fit([r for r in actual_rows if r["arm"]==a and r["level"]==l],"actual"),
            "pair":fit([r for r in pair_rows if r["arm"]==a and r["level"]==l],"pair")}
            for a in exposure.ARMS for l in exposure.LEVELS},
        "legacy_capacity_used_only_as_size_reference":True,
        "policy_trajectories_reexecuted":False,"knowledge_scores_computed":False,
        "evaluation_cohort_generated":False,"capacities_frozen":False,
        "runtime_codec_adopted":False,"full_internal_accounting_verified":False,
        "comparative_execution_allowed":False,"freeze_disposition":"HOLD_METHOD_REVIEW"}
    return summary,{"states":rows,"witnesses":witnesses}
