"""C.2 archived resource analysis. No policy execution or knowledge scoring."""
from __future__ import annotations

from collections import Counter
import gzip
import json

from . import mem_chr_01d5b4c1 as exposure
from . import mem_chr_01d5b4b as cal
from .mem_chr_01d5b3_ipc import strict,wire

PROFILE="mem-chr-01d5b4c2-cost-v1"
RET="research/mem_chr_01d5/methodological-audit/exposure/retention.json"
RET_BLOB="0070041d7071b8c7d7a7bbaa9c3e95ca50f645b8"
LEVELS=("low","medium","high")
ARMS=cal.ARMS
TARIFF={"read_byte":1,"write_byte":1,"world_predicate_test":4,
        "dependency_ref_check":8,"candidate_evaluation":16,
        "review_artifact_attempt":32,"operation_attempt":16,"scalar_operation":1}
EMPTY={"slots":{},"window":[],"traces":[],"review":None}


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def load_exposure(root):
    raw=(root/RET).read_bytes()
    require(exposure.blob(raw)==RET_BLOB,"C.1 retention pin")
    ret=json.loads(raw)
    require(ret["workflow_run"]==47167135708 and ret["attempt"]==1,"C.1 source run")
    s=ret["summary"]
    d=ret["detail"]
    sr=(root/s["path"]).read_bytes()
    dr=(root/d["path"]).read_bytes()
    for data,rec in ((sr,s),(dr,d)):
        require(len(data)==rec["bytes"] and exposure.sha(data)==rec["sha256"]
                and exposure.blob(data)==rec["git_blob_sha1"],"C.1 retained bytes")
    raw=gzip.decompress(dr)
    require(len(raw)==d["raw_bytes"] and exposure.sha(raw)==d["raw_sha256"],"C.1 raw bytes")
    summary=exposure.json_bytes(sr)
    rows=exposure.json_bytes(raw)
    require(len(rows)==4608 and len({cal.row_key(r) for r in rows})==4608
            and summary["total"]["active_review_cycles"]==0
            and summary["policy_trajectories_reexecuted"] is False
            and summary["knowledge_scores_computed"] is False,"C.1 premise")
    return {cal.row_key(r):r for r in rows},summary


def parts(s):
    """Exact additive representation components; not actual heap usage."""
    total=len(wire(s))
    envelope=len(wire({**s,**EMPTY}))
    result={"envelope":envelope}
    for key,value in EMPTY.items():
        result[key]=total-len(wire({**s,key:value}))
    require(all(v>=0 for v in result.values()) and sum(result.values())==total,"byte decomposition")
    return result


def prefit(prior,packet,record=None):
    """C.1 independent intake plus exact arm-specific optional fields."""
    require(prior["review"] is None,"changed C.1 no-retained-review premise")
    s=exposure.ingress(prior,packet)
    if s["arm"] not in ("M2","M3","M4"):
        s["window"]=[]
    if s["arm"] not in ("M2","M4"):
        s["traces"]=[]
        require(record is None,"nonreflective C.1 row")
    else:
        require(record is not None,"missing C.1 row")
        r=exposure.proposal(s)
        require(bool(r)==record["adopted"] and
                len(s["traces"])==record["prefit_trace_count"] and
                len(exposure.exact_traces(s))==record["prefit_exact_trace_count"],"C.1 intake/review")
        if r is not None:
            s={**s,"review":r,"last_review_cycle":s["cycle"]}
    return s


def attribution(events,final,overflow,delivered):
    """Mathematical bounds, not guessed attribution of hidden stages."""
    require(type(events) is int and events>=0 and type(delivered) is int and delivered>=0
            and type(final) is bool and type(overflow) is bool,"attribution input")
    lo=max(0,events-delivered)
    hi=min(events,int(overflow))
    require(lo<=hi and (not final or events>0),"impossible fallback count")
    if not final:
        selected="NONE"
    elif not overflow:
        selected="RECOVERY_FORCED"
    elif delivered==0:
        selected="FIRST_FIT_FORCED"
    else:
        selected="AMBIGUOUS"
    return {"first_min":lo,"first_max":hi,"recovery_min":events-hi,"recovery_max":events-lo,
            "final_origin":selected}


def common(row):
    r=row["receipt"]
    counts=r["counts"]
    require(set(counts)==set(TARIFF) and all(type(v) is int and v>=0 for v in counts.values()),"tariff keys")
    costs={k:counts[k]*v for k,v in TARIFF.items()}
    require(sum(costs.values())==r["work"],"tariff totals")
    delivered=sum(a["status"]=="DELIVERED" for a in row["source"])
    require(len(row["source"])==r["source_attempts"] and sum(a["bytes"] for a in row["source"])==r["source_bytes"],
            "source transcript")
    return {"work":r["work"],"tariff_cost":costs,"candidate_evaluations":counts["candidate_evaluation"],
            "size_cache_hits":r["size_cache_hits"],"size_cache_misses":r["size_cache_misses"],
            "source_attempts":r["source_attempts"],"source_delivered":delivered,"source_bytes":r["source_bytes"],
            "scratch":r["scratch_peak"],"fallback_events":r["allocator_fallbacks"],
            "final_fallback":bool(r["final_selected_fallback"]),"reason":row["reason"],
            "state_sha256":row["state_sha256"]}


def primary_row(prior,row,packet,record):
    s=strict(row["state"].encode("ascii"))
    before=prefit(prior,packet,record)
    p=parts(prior)
    b=parts(before)
    f=parts(s)
    r=common(row)
    cap=row["cap"]
    n=sum(b.values())
    overflow=n>cap
    bound=attribution(r["fallback_events"],r["final_fallback"],overflow,r["source_delivered"])
    require(sum(f.values())==row["receipt"]["persistent_bytes"]<=cap,"current bytes")
    require(s["last_review_cycle"]==before["last_review_cycle"],"fence")
    if record is not None:
        require(record["locked_state_sha256"]==row["state_sha256"] and record["work"]==r["work"]
                and record["persistent_bytes"]==sum(f.values()) and
                record["fallback_events"]==r["fallback_events"] and
                record["final_selected_fallback"]==r["final_fallback"],"C.1 join")
    if r["final_fallback"]:
        require(not s["window"] and not s["traces"] and s["review"] is None,"fallback optional state")
    return {**{k:row[k] for k in ("life","stratum","arm","level","cap","cycle")},
            **r,**bound,"prior_bytes":sum(p.values()),"prior_parts":p,"prefit_bytes":n,"prefit_parts":b,
            "final_bytes":sum(f.values()),"final_parts":f,
            "prefit_factors":sum(x["kind"]=="factor" for x in before["slots"].values()),
            "prefit_roots":sum(x["kind"]=="root" for x in before["slots"].values()),
            "final_factors":sum(x["kind"]=="factor" for x in s["slots"].values()),
            "final_roots":sum(x["kind"]=="root" for x in s["slots"].values()),
            "prefit_overflow":overflow,
            "reflective_metadata_only_overflow":overflow and n-b["traces"]-b["review"]<=cap,
            "all_optional_metadata_only_overflow":overflow and n-b["traces"]-b["review"]-b["window"]<=cap,
            "review_adopted":before["review"] is not None,
            "nominal_first_fit_ceiling":100000-(6*cap+8192)}


def diagnostic_row(row,primary):
    r=common(row)
    require(not r["fallback_events"] and not r["final_fallback"],"diagnostic fallback")
    require(row["primary_unchanged"] is True and row["primary_sha256"]==primary["state_sha256"],"primary lock")
    n=len(row["state"].encode("ascii"))
    require(n==row["receipt"]["persistent_bytes"]<=row["cap"],"diagnostic bytes")
    return {**{k:row[k] for k in ("life","stratum","arm","level","cap","cycle")},**r,
            "state_changed":r["state_sha256"]!=row["primary_sha256"],
            "primary_bytes":len(primary["state"].encode("ascii")),"final_bytes":n,
            "nominal_work_remaining":20000-r["work"],
            "source_quota_remaining":1024-r["source_bytes"],
            "persistent_headroom":row["cap"]-n}


def measure(values):
    """Integer sums and exact median numerator/denominator."""
    if not values:
        return None
    v=sorted(values)
    n=len(v)
    return {"n":n,"sum":sum(v),"min":v[0],"max":v[-1],
            "median":{"num":v[(n-1)//2]+v[n//2],"den":2}}


def primary_group(rows):
    n=len(rows)
    origins=Counter(r["final_origin"] for r in rows)
    costs={k:sum(r["tariff_cost"][k] for r in rows) for k in TARIFF}
    component={phase:{k:sum(r[phase+"_parts"][k] for r in rows) for k in ("envelope",*EMPTY)}
               for phase in ("prior","prefit","final")}
    return {"cycles":n,"any_fallback_cycles":sum(r["fallback_events"]>0 for r in rows),
            "fallback_events":sum(r["fallback_events"] for r in rows),
            "final_fallback_cycles":sum(r["final_fallback"] for r in rows),
            "final_origin_counts":dict(sorted(origins.items())),
            "event_bounds":{k:sum(r[k] for r in rows) for k in ("first_min","first_max","recovery_min","recovery_max")},
            "prefit_overflow_cycles":sum(r["prefit_overflow"] for r in rows),
            "reflective_metadata_only_overflow_cycles":sum(r["reflective_metadata_only_overflow"] for r in rows),
            "all_optional_metadata_only_overflow_cycles":sum(r["all_optional_metadata_only_overflow"] for r in rows),
            "no_delivery_cycles":sum(r["source_delivered"]==0 for r in rows),
            "work_budget_optional_stop_cycles":sum(r["reason"]=="WORK_BUDGET" for r in rows),
            "measures":{k:measure([r[k] for r in rows]) for k in (
                "work","prefit_bytes","final_bytes","prefit_factors","prefit_roots","final_factors","final_roots",
                "candidate_evaluations","size_cache_hits","size_cache_misses","source_attempts","source_delivered",
                "source_bytes","scratch")},
            "tariff_work":costs,"component_bytes":component}


def diagnostic_group(rows):
    stopped=[r for r in rows if r["reason"]=="WORK_BUDGET"]
    return {"batches":len(rows),"work_budget_optional_stops":len(stopped),
            "state_changed":sum(r["state_changed"] for r in rows),
            "stopped_with_state_changed":sum(r["state_changed"] for r in stopped),
            "stopped_without_delivery":sum(r["source_delivered"]==0 for r in stopped),
            "stopped_with_source_headroom":sum(r["source_quota_remaining"]>0 for r in stopped),
            "stopped_with_persistent_headroom":sum(r["persistent_headroom"]>0 for r in stopped),
            "stopped_remaining_work":measure([r["nominal_work_remaining"] for r in stopped]),
            "measures":{k:measure([r[k] for r in rows]) for k in (
                "work","source_bytes","source_delivered","persistent_headroom","final_bytes","scratch")},
            "tariff_work":{k:sum(r["tariff_cost"][k] for r in rows) for k in TARIFF}}


def paired(left,right,key):
    """Paired descriptive differences, not independent samples or causal effects."""
    a={key(r):r for r in left}
    b={key(r):r for r in right}
    require(len(a)==len(left) and len(b)==len(right) and a.keys()==b.keys(),"pair inventory")
    pairs=[(a[k],b[k]) for k in sorted(a)]
    transitions=Counter(str(int(x["final_fallback"]))+"->"+str(int(y["final_fallback"])) for x,y in pairs)
    overflow=Counter(str(int(x["prefit_overflow"]))+"->"+str(int(y["prefit_overflow"])) for x,y in pairs)
    metrics=("work","prefit_bytes","final_bytes","prefit_factors","prefit_roots",
             "candidate_evaluations","size_cache_hits","size_cache_misses","source_delivered","source_bytes")
    changes={}
    for k in metrics:
        diffs=[y[k]-x[k] for x,y in pairs]
        changes[k]={**measure(diffs),"positive":sum(d>0 for d in diffs),"negative":sum(d<0 for d in diffs),
                    "equal":sum(d==0 for d in diffs)}
    newly=[(x,y) for x,y in pairs if not x["final_fallback"] and y["final_fallback"]]
    return {"pairs":len(pairs),"final_fallback_transitions":dict(sorted(transitions.items())),
            "prefit_overflow_transitions":dict(sorted(overflow.items())),
            "deltas_right_minus_left":changes,
            "new_final_fallback_pairs_more_prefit_factors":sum(y["prefit_factors"]>x["prefit_factors"] for x,y in newly),
            "new_final_fallback_pairs_more_prefit_bytes":sum(y["prefit_bytes"]>x["prefit_bytes"] for x,y in newly),
            "new_final_fallback_pairs_first_fit_forced":sum(y["final_origin"]=="FIRST_FIT_FORCED" for _,y in newly)}


def analyze(root):
    shards,original=exposure.load(root)
    c1,c1summary=load_exposure(root)
    lives=cal.read_dev(root)
    primary={cal.row_key(r):r for v in shards for r in v["primary"]}
    diagnostics={cal.row_key(r):r for v in shards for r in v["diagnostic"]}
    require(len(primary)==12480 and len(diagnostics)==2880,"source inventory")
    rows=[]
    initial=[]
    dr=[]
    for public,stratum in lives:
        life=public["life"]
        packets=tuple(public["packets"])
        for arm in ARMS:
            for level in LEVELS:
                k=(life,arm,level)
                first=primary[k+(0,)]
                initial.append(common(first))
                prior=strict(first["state"].encode("ascii"))
                for c in range(1,13):
                    row=primary[k+(c,)]
                    rows.append(primary_row(prior,row,packets[c-1],c1.get(k+(c,))))
                    prior=strict(row["state"].encode("ascii"))
                    if c in (4,8,12):
                        dr.append(diagnostic_row(diagnostics[k+(c,)],row))
    require(len(rows)==11520 and len(dr)==2880 and len(initial)==960,"derived inventory")
    total=primary_group(rows)
    dtotal=diagnostic_group(dr)
    require(sum(r["work"] for r in rows+initial)==original["primary"]["sum_work"]
            and sum(r["source_bytes"] for r in rows+initial)==original["primary"]["sum_source_bytes"]
            and total["fallback_events"]==original["primary"]["fallback_events"]
            and total["any_fallback_cycles"]==original["primary"]["fallback_event_cycles"]
            and total["final_fallback_cycles"]==original["primary"]["final_selected_fallback_cycles"]
            and sum(r["work"] for r in dr)==original["diagnostic"]["sum_work"]
            and dtotal["work_budget_optional_stops"]==original["diagnostic"]["optional_stop_reasons"]["WORK_BUDGET"],
            "original totals")
    groups={a+"/"+l:primary_group([r for r in rows if r["arm"]==a and r["level"]==l])
            for a in ARMS for l in LEVELS}
    levels={l:primary_group([r for r in rows if r["level"]==l]) for l in LEVELS}
    by_cycle={l+"/"+str(c):primary_group([r for r in rows if r["level"]==l and r["cycle"]==c])
              for l in LEVELS for c in range(1,13)}
    by_stratum={l+"/"+s:primary_group([r for r in rows if r["level"]==l and r["stratum"]==s])
                for l in LEVELS for s in sorted({s for _,s in lives})}
    dg={l:diagnostic_group([r for r in dr if r["level"]==l]) for l in LEVELS}
    comparisons={a+"->"+b:paired([r for r in rows if r["level"]==a],[r for r in rows if r["level"]==b],
                                lambda r:(r["life"],r["arm"],r["cycle"]))
                 for a,b in (("low","medium"),("medium","high"),("low","high"))}
    comparisons["medium:M3->M2"]=paired([r for r in rows if r["level"]=="medium" and r["arm"]=="M3"],
        [r for r in rows if r["level"]=="medium" and r["arm"]=="M2"],lambda r:(r["life"],r["cycle"]))
    return {"profile":PROFILE,"source_run":47164391004,"exposure_source_run":47167135708,
            "source_summary_sha256":exposure.SUMMARY_SHA,"source_rows_reaudited":original["ready_reaudited"],
            "exposure_rows_joined":len(c1),"initializations":len(initial),
            "initialization_work":sum(r["work"] for r in initial),"primary":total,
            "by_arm_level":groups,"by_level":levels,"by_cycle":by_cycle,"by_stratum":by_stratum,
            "diagnostic":dtotal,"diagnostic_by_level":dg,"paired":comparisons,
            "policy_trajectories_reexecuted":False,"knowledge_scores_computed":False,
            "evaluation_cohort_generated":False,"capacities_frozen":False,"comparative_execution_allowed":False,
            "full_internal_accounting_verified":False,"freeze_disposition":"HOLD_METHOD_REVIEW"},rows,dr
