"""C.1 read-only analysis of retained development states. No policy execution/scoring."""
from __future__ import annotations

from collections import Counter
import gzip
import hashlib
from pathlib import Path

from . import mem_chr_01d5b4b as cal
from .mem_chr_01d5b3_ipc import strict, wire

PROFILE="mem-chr-01d5b4c1-exposure-v1"
RET="research/mem_chr_01d5/calibration/retention.json"
RET_BLOB="9f55f9750548e60bed62fd1acdbcc59d50c8bbcb"
SUMMARY_SHA="8268672d47eb022b0a8e42b4db3bbf9275f89f06db20319c9015a7018640439a"
CAL_SHA="61b6946f39fea0f7f59a6895cf48b1e3faa23011152eda46ea7a3863c26c4e52"
ARMS=("M2","M4")
CUTS=(4,8,12)
LEVELS=("low","medium","high")


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()


def json_bytes(raw):
    require(raw.endswith(b"\n"),"missing final newline")
    return strict(raw[:-1])


def load(root):
    raw=(root/RET).read_bytes()
    require(blob(raw)==RET_BLOB,"retention pin")
    import json
    manifest=json.loads(raw)
    require(manifest["execution_head"]=="1fa26e57990d1ba51839380a8542ea06c08b720d"
            and manifest["workflow_run"]==47164391004 and manifest["attempt"]==1,
            "source execution")
    sr=(root/manifest["summary"]["path"]).read_bytes()
    cr=(root/manifest["calibration"]["path"]).read_bytes()
    require(sha(sr)==SUMMARY_SHA and sha(cr)==CAL_SHA,"summary/calibration pins")
    summary=json_bytes(sr)
    values=[]
    for i,rec in enumerate(manifest["shards"]):
        expected=summary["shards"][i]
        require(rec["shard"]==expected["shard"]==i,"shard index")
        data=(root/rec["path"]).read_bytes()
        require(len(data)==rec["bytes"] and sha(data)==rec["sha256"]
                and blob(data)==rec["git_blob_sha1"]==expected["compressed"]["git_blob_sha1"],
                "compressed pin")
        raw=gzip.decompress(data)
        require(len(raw)==rec["raw_bytes"]==expected["raw"]["bytes"]
                and sha(raw)==expected["raw"]["sha256"]
                and blob(raw)==expected["raw"]["git_blob_sha1"],"decompressed pin")
        values.append(json_bytes(raw))
    require(len(values)==16,"source shards")
    reproduced=cal.aggregate(root,values)
    require(reproduced=={k:v for k,v in summary.items() if k not in ("shards","calibration_sha256")},
            "original aggregation mismatch")
    require(reproduced["development_feasibility_pass"] is True,"source feasibility")
    return values,summary


def trace_of(packet):
    f=packet["new_factors"][0]
    ep=packet["episode"]
    return {"episode":ep["ref"],"cycle":packet["cycle"],"topic":ep["topic"],"outcome":ep["outcome"],
            "q":ep["operational_query"],"refs":sorted({f["ref"],*f["roots"]}),
            "recorded_reason":ep["recorded_reason"]}


def arrivals(slots,packet,n):
    for f in packet["new_factors"]:
        slots[f["ref"]]={"kind":"factor","capture":f["capture_cycle"],"roots":list(f["roots"]),
                         "tier":"HOT","width":1,"mask":format(f["allowed"],"0"+str((n+3)//4)+"x")}
        for r in f["roots"]:
            capture=(packet["revision"]-1)*6+int(r.rsplit("-",1)[1])
            slots[r]={"kind":"root","capture":capture,"tier":"HOT"}


def ingress(prior,packet):
    """Independent reconstruction of review-relevant public intake only."""
    same=prior["revision"]==packet["revision"]
    eligible=set(packet["eligible_refs"])
    slots={r:row for r,row in prior["slots"].items() if same and r in eligible
           and (row["kind"]=="root" or set(row["roots"])<=eligible)}
    arrivals(slots,packet,prior["world_count"])
    ep=packet["episode"]
    window=(list(prior["window"]) if same else [])+[{
        "cycle":packet["cycle"],"topic":ep["topic"],"outcome":ep["outcome"],"q":ep["operational_query"]}]
    traces=list(prior["traces"]) if same else []
    if packet["new_factors"]:
        traces.append(trace_of(packet))
    return {**prior,"slots":slots,"window":window[-4:],"traces":traces[-4:],
            "scope":packet["scope"],"revision":packet["revision"],"cycle":packet["cycle"],
            "eligible_refs":packet["eligible_refs"],"review":prior["review"] if same else None}


def exact_refs(s):
    slots=s["slots"]
    roots={r for r,row in slots.items() if row["kind"]=="root" and row["tier"]=="HOT"}
    return roots|{r for r,row in slots.items() if row["kind"]=="factor" and row["tier"]=="HOT"
                  and row["width"]==1 and set(row["roots"])<=roots}


def exact_traces(s):
    exact=exact_refs(s)
    return [r for r in s["traces"] if set(r["refs"])<=exact]


def weights(s):
    w=dict.fromkeys(("x","y","z","parity_xy"),1)
    for r in s["window"]:
        w[r["q"]]+=1
        extra=3 if r["outcome"]=="FAIL" else 1
        for q in r["topic"]:
            w[q]+=extra
        if r["topic"]=="xy":
            w["parity_xy"]+=extra
    return {q:min(100,v) for q,v in w.items()}


def assignment(q,selected,weight):
    return {"q":q,"weight":weight,"refs":sorted({r for t in selected for r in t["refs"]}),
            "episodes":[r["episode"] for r in selected],"tag":"REVISIT",
            "reminder":"CHECK_CONTEXT","lesson":"TEST_CANDIDATE"}


def proposal(s):
    if s["cycle"] not in CUTS or s["last_review_cycle"]>=s["cycle"]:
        return None
    traces=exact_traces(s)
    base=weights(s)
    selected=[]
    for q in "xyz":
        rows=[r for r in traces if q in r["topic"]]
        if {r["outcome"] for r in rows}=={"OK","FAIL"}:
            n=sum(r["outcome"]=="FAIL" for r in rows)
            selected.append(assignment(q,rows,min(100,base[q]+min(6,2*n))))
    if not selected:
        return None
    shuffled=False
    if s["arm"]=="M4" and len(selected)>1:
        seed=hashlib.sha256((s["life"]+":"+str(s["cycle"])+":M4").encode("ascii")).digest()
        shift=1+seed[0]%(len(selected)-1)
        original=[a["weight"] for a in selected]
        moved=original[shift:]+original[:shift]
        shuffled=moved!=original
        for a,w in zip(selected,moved):
            a["weight"]=w
    return {"scope":s["scope"],"cycle":s["cycle"],"assignments":selected,"shuffled":shuffled}


def minimum_review_state(s,review):
    """Keep exactly the review dependencies and trace rows; no optional window."""
    refs={r for a in review["assignments"] for r in a["refs"]}
    episodes={e for a in review["assignments"] for e in a["episodes"]}
    traces=[r for r in s["traces"] if r["episode"] in episodes]
    require({r["episode"] for r in traces}==episodes and refs<=exact_refs(s),"minimum closure")
    return {**s,"slots":{r:s["slots"][r] for r in sorted(refs)},"traces":traces,
            "window":[],"review":review,"last_review_cycle":review["cycle"]}


def full_pair_bound(s,packets):
    """Optimistic lower bound, evaluator only, never delivered to agent.

    All delivered factor episodes in current scope, even those discarded by
    the actual four-trace retention policy. One legal-shape assignment, one
    digit weight, exact supporting factors/roots, two traces, no window.
    """
    full={**s,"slots":{},"traces":[],"window":[],"review":None}
    for p in packets:
        if p["scope"]!=s["scope"]:
            continue
        arrivals(full["slots"],p,s["world_count"])
        if p["new_factors"]:
            full["traces"].append(trace_of(p))
    sizes=[]
    for i,a in enumerate(full["traces"]):
        for b in full["traces"][i+1:]:
            if a["outcome"]==b["outcome"]:
                continue
            for q in sorted(set(a["topic"])&set(b["topic"])):
                r={"scope":s["scope"],"cycle":s["cycle"],"assignments":[assignment(q,[a,b],0)],
                   "shuffled":False}
                sizes.append(len(wire(minimum_review_state(full,r))))
    return min(sizes) if sizes else None


def analyze_step(prior,current,receipt,packet,packets,cap):
    before=ingress(prior,packet)
    review=proposal(before)
    scheduled=current["cycle"] in CUTS
    adopted=review is not None
    expected_fence=current["cycle"] if adopted else prior["last_review_cycle"]
    require(current["last_review_cycle"]==expected_fence,"review adoption fence mismatch")
    attempts=receipt["counts"]["review_artifact_attempt"]
    require(attempts==(3*(1+int(adopted)) if scheduled else 0),"review charge count mismatch")
    after=current["review"]
    prior_review=prior["review"]
    if after is not None:
        require(after==(review if adopted else prior_review),"retained review differs or resurrected")
        require(all(set(a["refs"])<=exact_refs(current) for a in after["assignments"]),"review dependency closure")
        require(all({t["episode"] for t in current["traces"]}>=set(a["episodes"]) for a in after["assignments"]),
                "review trace closure")
    bound=full_pair_bound(before,packets) if scheduled else None
    minimum=len(wire(minimum_review_state(before,review))) if adopted else None
    if adopted:
        require(bound is not None and bound<=minimum,"optimistic bound inconsistent with actual proposal")
        if after is not None:
            require(minimum<=cap,"retained impossible proposal")
    if prior_review is None:
        departure="NONE"
    elif after==prior_review:
        departure="SURVIVED"
    elif adopted:
        departure="REPLACED_BY_ADOPTION"
    elif current["scope"]!=prior["scope"]:
        departure="CONTEXT_RESET"
    else:
        departure="DISAPPEARED_CAUSE_UNOBSERVED"
    if not scheduled:
        blocked="NOT_SCHEDULED"
    elif adopted:
        blocked="ADOPTED"
    elif bound is None:
        blocked="NO_CONTRAST_IN_FULL_PREFIX"
    elif not before["traces"]:
        blocked="NO_LOCAL_TRACE"
    elif not exact_traces(before):
        blocked="NO_EXACT_LOCAL_TRACE"
    else:
        blocked="NO_OPPOSITE_OUTCOMES_WITH_SHARED_TOPIC_IN_EXACT_TRACES"
    bw=weights(current)
    diff=sum(a["weight"]!=bw[a["q"]] for a in after["assignments"]) if after else 0
    return {"scheduled":scheduled,"adopted":adopted,
            "adopted_assignments":len(review["assignments"]) if review else 0,
            "adopted_nontrivial_shuffle":bool(review and review["shuffled"]),
            "review_check_charges":attempts,"direct_review_tariff":32*attempts,
            "prefit_trace_count":len(before["traces"]),"prefit_exact_trace_count":len(exact_traces(before)),
            "retained_trace_count":len(current["traces"]),
            "retained_exact_trace_count":len(exact_traces(current)),
            "active_review":after is not None,
            "active_assignments":len(after["assignments"]) if after else 0,
            "active_weight_differences":diff,
            "same_cycle_retained":adopted and after is not None,
            "same_cycle_discarded":adopted and after is None,
            "older_review_retained":after is not None and after["cycle"]<current["cycle"],
            "review_age":current["cycle"]-after["cycle"] if after else None,
            "prior_review_disposition":departure,
            "opportunity_disposition":blocked,
            "optimistic_pair_min_bytes":bound,
            "actual_adopted_min_bytes":minimum,
            "structural_pair_over_cap":bound is not None and bound>cap,
            "actual_proposal_over_cap":minimum is not None and minimum>cap,
            "final_selected_fallback":bool(receipt["final_selected_fallback"]),
            "fallback_events":receipt["allocator_fallbacks"],
            "work":receipt["work"],"persistent_bytes":receipt["persistent_bytes"]}


def group(rows):
    scheduled=[r for r in rows if r["scheduled"]]
    bounds=[r["optimistic_pair_min_bytes"] for r in scheduled if r["optimistic_pair_min_bytes"] is not None]
    actual=[r["actual_adopted_min_bytes"] for r in scheduled if r["actual_adopted_min_bytes"] is not None]
    def rng(values):
        return {"min":min(values),"max":max(values)} if values else None
    return {"cycles":len(rows),"lives":len({r["life"] for r in rows}),
            "scheduled":len(scheduled),"opportunity_dispositions":dict(sorted(Counter(
                r["opportunity_disposition"] for r in scheduled).items())),
            "full_prefix_pair_opportunities":len(bounds),
            "optimistic_pair_min_bytes_range":rng(bounds),"actual_proposal_min_bytes_range":rng(actual),
            "structural_pair_over_cap":sum(r["structural_pair_over_cap"] for r in scheduled),
            "actual_proposal_over_cap":sum(r["actual_proposal_over_cap"] for r in scheduled),
            "adopted":sum(r["adopted"] for r in scheduled),
            "adopted_assignments":sum(r["adopted_assignments"] for r in scheduled),
            "adopted_nontrivial_shuffle":sum(r["adopted_nontrivial_shuffle"] for r in scheduled),
            "same_cycle_retained":sum(r["same_cycle_retained"] for r in scheduled),
            "same_cycle_discarded":sum(r["same_cycle_discarded"] for r in scheduled),
            "active_review_cycles":sum(r["active_review"] for r in rows),
            "active_review_at_checkpoint":sum(r["active_review"] for r in scheduled),
            "active_override_cycles":sum(r["active_weight_differences"]>0 for r in rows),
            "older_review_cycles":sum(r["older_review_retained"] for r in rows),
            "ever_adopted_lives":len({r["life"] for r in rows if r["adopted"]}),
            "ever_active_lives":len({r["life"] for r in rows if r["active_review"]}),
            "prefit_no_trace_opportunities":sum(r["prefit_trace_count"]==0 for r in scheduled),
            "prefit_no_exact_trace_opportunities":sum(r["prefit_exact_trace_count"]==0 for r in scheduled),
            "retained_trace_cycles":sum(r["retained_trace_count"]>0 for r in rows),
            "retained_exact_trace_cycles":sum(r["retained_exact_trace_count"]>0 for r in rows),
            "review_check_charges":sum(r["review_check_charges"] for r in rows),
            "direct_review_tariff":sum(r["direct_review_tariff"] for r in rows),
            "prior_review_dispositions":dict(sorted(Counter(r["prior_review_disposition"] for r in rows).items()))}


def analyze(root):
    values,summary=load(root)
    lives=cal.read_dev(root)
    primary={cal.row_key(r):r for v in values for r in v["primary"]}
    require(len(primary)==12480,"primary inventory")
    rows=[]
    for public,stratum in lives:
        life=public["life"]
        packets=tuple(public["packets"])
        for arm in ARMS:
            for level in LEVELS:
                cap=cal.EXPECTED[level]
                initial=primary[(life,arm,level,0)]
                prior=strict(initial["state"].encode("ascii"))
                for c in range(1,13):
                    r=primary[(life,arm,level,c)]
                    current=strict(r["state"].encode("ascii"))
                    require(sha(wire(current))==r["state_sha256"],"locked state")
                    data=analyze_step(prior,current,r["receipt"],packets[c-1],packets[:c],cap)
                    rows.append({"life":life,"stratum":stratum,"arm":arm,"level":level,"cap":cap,
                                 "cycle":c,"locked_state_sha256":r["state_sha256"],**data})
                    prior=current
    require(len(rows)==4608 and sum(r["scheduled"] for r in rows)==1152,"exposure inventory")
    controls=[r for r in primary.values() if r["arm"] not in ARMS]
    require(len(controls)==7488 and all(
        strict(r["state"].encode("ascii"))["review"] is None and
        not strict(r["state"].encode("ascii"))["traces"] and
        strict(r["state"].encode("ascii"))["last_review_cycle"]==0 and
        r["receipt"]["counts"]["review_artifact_attempt"]==0 for r in controls),"control reflection")
    groups={a+"/"+l:group([r for r in rows if r["arm"]==a and r["level"]==l])
            for a in ARMS for l in LEVELS}
    require(all(g["cycles"]==768 and g["scheduled"]==192 and
                g["same_cycle_retained"]+g["same_cycle_discarded"]==g["adopted"] for g in groups.values()),"group inventory")
    by_cut={a+"/"+l+"/"+str(c):group([r for r in rows if r["arm"]==a and r["level"]==l and r["cycle"]==c])
            for a in ARMS for l in LEVELS for c in CUTS}
    by_stratum={a+"/"+l+"/"+s:group([r for r in rows if r["arm"]==a and r["level"]==l and r["stratum"]==s])
                for a in ARMS for l in LEVELS for s in sorted({s for _,s in lives})}
    result={"profile":PROFILE,"source_run":47164391004,"source_summary_sha256":SUMMARY_SHA,
            "calibration_sha256":CAL_SHA,"source_rows_reaudited":summary["ready_reaudited"],
            "nonreflective_control_rows_checked":len(controls),"policy_trajectories_reexecuted":False,
            "knowledge_scores_computed":False,"evaluation_cohort_generated":False,
            "comparative_execution_allowed":False,"capacities_frozen":False,
            "groups":groups,"by_cut":by_cut,"by_stratum":by_stratum,
            "total":group(rows),"freeze_disposition":"HOLD_METHOD_REVIEW"}
    return result,rows
