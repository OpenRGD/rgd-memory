"""C.3 control audit on archived public development records; no policy runner."""
from __future__ import annotations

from collections import Counter
import gzip
import json
from itertools import product

from . import mem_chr_01d5b4c1 as e
from . import mem_chr_01d5b4c2 as costs
from . import mem_chr_01d5b4b as cal
from .mem_chr_01d5b3_ipc import strict,wire

PROFILE="mem-chr-01d5b4c3-controls-v1"
RET="research/mem_chr_01d5/methodological-audit/fallback-cost/retention.json"
RET_BLOB="f60a0192fa402767d67d0ffb987dfc3213c8fcab"
ARMS=("M2","M3","M4")
LEVELS=("low","medium","high")
TOPICS=("xy","xz","yz")
CUTS=(4,8,12)
QIDS=("x","y","z","parity_xy")


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def load_cost(root):
    raw=(root/RET).read_bytes()
    require(e.blob(raw)==RET_BLOB,"C.2 retention pin")
    ret=json.loads(raw)
    require(ret["workflow_run"]==47169682866 and ret["attempt"]==1,"C.2 source")
    def read(rec):
        raw=(root/rec["path"]).read_bytes()
        require(len(raw)==rec["bytes"] and e.sha(raw)==rec["sha256"]
                and e.blob(raw)==rec["git_blob_sha1"],"C.2 bytes")
        return raw
    summary=e.json_bytes(read(ret["summary"]))
    require(summary["knowledge_scores_computed"] is False
            and summary["policy_trajectories_reexecuted"] is False,"C.2 scope")
    rows={}
    diag={}
    for level,rec in zip(LEVELS,ret["details"]):
        require(rec["level"]==level,"C.2 level")
        raw=gzip.decompress(read(rec))
        require(len(raw)==rec["raw_bytes"] and e.sha(raw)==rec["raw_sha256"],"C.2 raw digest")
        v=e.json_bytes(raw)
        for phase,dest,n in (("primary",rows,3840),("diagnostic",diag,960)):
            require(len(v[phase])==n,"C.2 detail inventory")
            for r in v[phase]:
                k=cal.row_key(r)
                require(k not in dest and r["level"]==level,"C.2 duplicate/scope")
                dest[k]=r
    require(len(rows)==11520 and len(diag)==2880,"C.2 complete inventory")
    return rows,diag,summary


def weights(window):
    """Independent arithmetic of the documented common adaptive projection."""
    result=dict.fromkeys(QIDS,1)
    for row in window:
        require(row["topic"] in TOPICS and row["q"] in row["topic"]
                and row["outcome"] in ("OK","FAIL"),"window semantics")
        extra=1+2*int(row["outcome"]=="FAIL")
        result[row["q"]]+=1
        for q in row["topic"]:
            result[q]+=extra
        result["parity_xy"]+=extra*int(row["topic"]=="xy")
    return {k:min(100,v) for k,v in result.items()}


def cue(window):
    failure=dict.fromkeys(TOPICS,0)
    for row in window:
        failure[row["topic"]]+=int(row["outcome"]=="FAIL")
    top=max(failure.values())
    tied=[k for k in TOPICS if failure[k]==top]
    return {"topic":tied[0],"unique_nonzero":top>0 and len(tied)==1,
            "zero_failures":top==0,"failure_counts":failure}


def row_of(packet):
    ep=packet["episode"]
    return {"cycle":packet["cycle"],"topic":ep["topic"],"outcome":ep["outcome"],"q":ep["operational_query"]}


def history_windows(packets):
    last=packets[-1]
    full=[row_of(p) for p in packets[-4:]]
    current=[row_of(p) for p in packets if p["scope"]==last["scope"]][-4:]
    return full,current


def window_info(window,full,current):
    require(len(window)<=4 and all(r in current for r in window)
            and [r["cycle"] for r in window]==sorted({r["cycle"] for r in window}),"local window scope")
    c=cue(window)
    scoped=cue(current)
    historical=cue(full)
    return {"length":len(window),"cycles":[r["cycle"] for r in window],
            "weights":weights(window),"cue":c["topic"],"unique_nonzero":c["unique_nonzero"],
            "zero_failures":c["zero_failures"],"complete_scope_window":window==current,
            "complete_historical_window":window==full,"missing_scope_rows":len(current)-len(window),
            "matches_scope_cue":c["topic"]==scoped["topic"],
            "matches_scope_unique_cue":c["unique_nonzero"] and scoped["unique_nonzero"] and c["topic"]==scoped["topic"],
            "matches_historical_cue":c["topic"]==historical["topic"],
            "matches_historical_unique_cue":c["unique_nonzero"] and historical["unique_nonzero"] and c["topic"]==historical["topic"]}


def alias_characterization():
    """Exhaustive finite weight-projection characterization; not a policy run."""
    possible=[{"topic":topic,"outcome":outcome,"q":q}
              for topic in TOPICS for outcome in ("OK","FAIL") for q in topic]
    classes={}
    total=unique=0
    witness=None
    for n in range(1,5):
        for window in product(possible,repeat=n):
            total+=1
            c=cue(window)
            if not c["unique_nonzero"]:
                continue
            unique+=1
            signature=(n,*(weights(window)[q] for q in QIDS))
            bucket=classes.setdefault(signature,{})
            bucket.setdefault(c["topic"],list(window))
            if witness is None and len(bucket)>1:
                witness={"length":n,"weights":dict(zip(QIDS,signature[1:])),
                         "windows":dict(bucket)}
    require(total==22620 and witness is not None,"finite alias inventory")
    return {"ordered_windows":total,"unique_nonzero_cue_windows":unique,
            "same_length_weight_classes_with_unique_cues":len(classes),
            "classes_with_multiple_unique_cues":sum(len(b)>1 for b in classes.values()),
            "witness":witness}


def shuffle_info(before,prior_fence,actual):
    """Compare actual proposal with unshuffled mapping on identical own input."""
    if actual is None:
        return {"category":"NO_PROPOSAL","topics":0,"changed_topics":0,"l1":0,
                "negative_increments":0,"zero_increments":0,"positive_increments":0,
                "unshuffled":{},"assigned":{},"base":{}}
    plain=e.proposal({**before,"arm":"M2","last_review_cycle":prior_fence,"review":None})
    require(plain is not None,"missing unshuffled proposal")
    aa=actual["assignments"]
    bb=plain["assignments"]
    require([{k:v for k,v in x.items() if k!="weight"} for x in aa]==
            [{k:v for k,v in x.items() if k!="weight"} for x in bb],"changed attachments")
    a={x["q"]:x["weight"] for x in aa}
    b={x["q"]:x["weight"] for x in bb}
    require(sorted(a.values())==sorted(b.values()),"changed weight multiset")
    base=weights(before["window"])
    d=[a[k]-base[k] for k in a]
    changed=sum(a[k]!=b[k] for k in a)
    if before["arm"]=="M4":
        require(actual["shuffled"] is bool(changed),"shuffle flag")
        category=("SINGLETON" if len(a)==1 else "EQUAL_WEIGHTS" if len(set(b.values()))==1
                  else "NONTRIVIAL" if changed else "UNEXPECTED_NOOP")
        require(category!="UNEXPECTED_NOOP","nontrivial rotation did not change")
    else:
        require(not changed and actual["shuffled"] is False,"M2 unexpectedly shuffled")
        category="UNSHUFFLED"
    return {"category":category,"topics":len(a),"changed_topics":changed,
            "l1":sum(abs(a[k]-b[k]) for k in a),"negative_increments":sum(x<0 for x in d),
            "zero_increments":sum(x==0 for x in d),"positive_increments":sum(x>0 for x in d),
            "unshuffled":b,"assigned":a,"base":{k:base[k] for k in a}}


def check_cost(r,c):
    rec=r["receipt"]
    require(r["state_sha256"]==c["state_sha256"] and r["cap"]==c["cap"]
            and rec["work"]==c["work"] and rec["source_bytes"]==c["source_bytes"]
            and rec["allocator_fallbacks"]==c["fallback_events"]
            and bool(rec["final_selected_fallback"])==c["final_fallback"],"C.2 row join")


def normalize(s):
    return {k:v for k,v in s.items() if k!="arm"}


def state_pair(left,right):
    a,b=(strict(r["state"].encode("ascii")) for r in (left,right))
    return {"normalized_state_equal":normalize(a)==normalize(b),
            "slots_equal":a["slots"]==b["slots"],"window_equal":a["window"]==b["window"],
            "traces_equal":a["traces"]==b["traces"],"replay_fence_equal":a["last_review_cycle"]==b["last_review_cycle"],
            "source_transcript_equal":left["source"]==right["source"],
            "final_fallback_equal":left["receipt"]["final_selected_fallback"]==right["receipt"]["final_selected_fallback"],
            "fallback_events_equal":left["receipt"]["allocator_fallbacks"]==right["receipt"]["allocator_fallbacks"],
            "work_equal":left["receipt"]["work"]==right["receipt"]["work"],
            "work_right_minus_left":right["receipt"]["work"]-left["receipt"]["work"]}


def row_group(rows):
    scheduled=[r for r in rows if r["scheduled"]]
    result={"cycles":len(rows),"scheduled":len(scheduled),
            "adopted":sum(r["adopted"] for r in rows),"retained_review":sum(r["retained_review"] for r in rows),
            "shuffle_categories":dict(sorted(Counter(r["shuffle"]["category"] for r in scheduled).items())),
            "shuffle_changed_topics":sum(r["shuffle"]["changed_topics"] for r in rows),
            "shuffle_l1":sum(r["shuffle"]["l1"] for r in rows),
            "adopted_negative_increments":sum(r["shuffle"]["negative_increments"] for r in rows),
            "adopted_zero_increments":sum(r["shuffle"]["zero_increments"] for r in rows),
            "adopted_positive_increments":sum(r["shuffle"]["positive_increments"] for r in rows),
            "scope_unique_cue_opportunities":sum(r["scope_unique"] for r in scheduled),
            "historical_unique_cue_opportunities":sum(r["historical_unique"] for r in scheduled),
            "cross_revision_window_opportunities":sum(r["cross_revision"] for r in scheduled)}
    for stage in ("prefit","retained"):
        info=[r[stage] for r in rows]
        at_cut=[r[stage] for r in scheduled]
        result[stage]={"nonempty_cycles":sum(x["length"]>0 for x in info),
                       "complete_scope_cycles":sum(x["complete_scope_window"] for x in info),
                       "total_rows":sum(x["length"] for x in info),
                       "scheduled_nonempty":sum(x["length"]>0 for x in at_cut),
                       "scheduled_complete_scope":sum(x["complete_scope_window"] for x in at_cut),
                       "scheduled_complete_historical":sum(x["complete_historical_window"] for x in at_cut),
                       "scheduled_unique":sum(x["unique_nonzero"] for x in at_cut),
                       "scheduled_zero_failures":sum(x["zero_failures"] for x in at_cut),
                       "scheduled_matches_scope":sum(x["matches_scope_cue"] for x in at_cut),
                       "scheduled_matches_scope_unique":sum(x["matches_scope_unique_cue"] for x in at_cut),
                       "scheduled_matches_historical_unique":sum(x["matches_historical_unique_cue"] for x in at_cut)}
    return result


def pair_group(rows):
    bools=("normalized_state_equal","slots_equal","window_equal","traces_equal","replay_fence_equal",
           "source_transcript_equal","final_fallback_equal","fallback_events_equal","work_equal")
    result={"pairs":len(rows),**{k:sum(r[k] for r in rows) for k in bools},
            "work_right_minus_left":sum(r["work_right_minus_left"] for r in rows)}
    if rows and "prefit_weights_equal" in rows[0]:
        adopted=[r for r in rows if r["M2_adopted"]]
        result.update(prefit_weights_equal=sum(r["prefit_weights_equal"] for r in rows),
                      prefit_window_equal=sum(r["prefit_window_equal"] for r in rows),
                      retained_weights_equal=sum(r["retained_weights_equal"] for r in rows),
                      M2_adopted=len(adopted),
                      M2_adopted_same_base=sum(r["prefit_weights_equal"] for r in adopted),
                      M2_adopted_episodes_in_comparator_window=sum(r["supporting_episodes_visible_to_comparator"] for r in adopted),
                      M2_adopted_same_base_and_episodes_visible=sum(r["supporting_episodes_visible_to_comparator"] and r["prefit_weights_equal"] for r in adopted))
    return result


def analyze(root):
    shards,original=e.load(root)
    c1,c1summary=costs.load_exposure(root)
    c2,d2,c2summary=load_cost(root)
    primary={cal.row_key(r):r for v in shards for r in v["primary"]}
    diagnostics={cal.row_key(r):r for v in shards for r in v["diagnostic"]}
    require(len(primary)==12480 and len(diagnostics)==2880,"original inventory")
    for k,r in primary.items():
        if k[-1]:
            check_cost(r,c2[k])
    for k,r in diagnostics.items():
        check_cost(r,d2[k])
    require(c2summary["primary"]["cycles"]==11520 and c1summary["total"]["adopted"]==120,"prior findings")
    rows=[]
    pairs=[]
    dpairs=[]
    for public,stratum in cal.read_dev(root):
        life=public["life"]
        packets=tuple(public["packets"])
        for level in LEVELS:
            prior={a:strict(primary[(life,a,level,0)]["state"].encode("ascii")) for a in ARMS}
            for cycle in range(1,13):
                full,scoped=history_windows(packets[:cycle])
                key={"life":life,"stratum":stratum,"level":level,"cycle":cycle}
                states={}
                before={}
                original_rows={}
                details={}
                for a in ARMS:
                    k=(life,a,level,cycle)
                    r=primary[k]
                    current=strict(r["state"].encode("ascii"))
                    b=costs.prefit(prior[a],packets[cycle-1],c1.get(k))
                    require(len(wire(b))==c2[k]["prefit_bytes"] and current["review"] is None,"prefit/C.1 premise")
                    require(weights(b["window"])==e.weights(b) and weights(current["window"])==e.weights(current),"weight reconstruction")
                    adopted=b["review"] is not None
                    if a in ("M2","M4"):
                        require(adopted==c1[k]["adopted"] and bool(b["review"] and b["review"]["shuffled"])==c1[k]["adopted_nontrivial_shuffle"],"C.1 adoption/shuffle")
                    data={**key,"arm":a,"locked_state_sha256":r["state_sha256"],"scheduled":cycle in CUTS,
                          "scope_unique":cue(scoped)["unique_nonzero"],"historical_unique":cue(full)["unique_nonzero"],
                          "cross_revision":full!=scoped,"adopted":adopted,"retained_review":current["review"] is not None,
                          "prefit":window_info(b["window"],full,scoped),"retained":window_info(current["window"],full,scoped),
                          "shuffle":shuffle_info(b,prior[a]["last_review_cycle"],b["review"])}
                    rows.append(data)
                    before[a]=b
                    states[a]=current
                    original_rows[a]=r
                    details[a]=data
                for comparator in ("M3","M4"):
                    # left comparator, right M2: positive work means M2 more.
                    x,y=details[comparator],details["M2"]
                    proposal=before["M2"]["review"]
                    ids={t for p in proposal["assignments"] for t in p["episodes"]} if proposal else set()
                    available={f'e-{life}-{r["cycle"]}' for r in before[comparator]["window"]}
                    pair={**key,"contrast":comparator+"->M2",**state_pair(original_rows[comparator],original_rows["M2"]),
                          "prefit_weights_equal":x["prefit"]["weights"]==y["prefit"]["weights"],
                          "prefit_window_equal":before[comparator]["window"]==before["M2"]["window"],
                          "retained_weights_equal":x["retained"]["weights"]==y["retained"]["weights"],
                          "M2_adopted":proposal is not None,"supporting_episodes_visible_to_comparator":bool(proposal) and ids<=available}
                    pairs.append(pair)
                if cycle in CUTS:
                    a=diagnostics[(life,"M4",level,cycle)]
                    b=diagnostics[(life,"M2",level,cycle)]
                    dpairs.append({**key,**state_pair(a,b)})
                prior=states
    require(len(rows)==6912 and len(pairs)==4608 and len(dpairs)==576,"control inventory")
    groups={a+"/"+l:row_group([r for r in rows if r["arm"]==a and r["level"]==l])
            for a in ARMS for l in LEVELS}
    require(all(g["cycles"]==768 and g["scheduled"]==192 for g in groups.values()),"group inventory")
    require(sum(g["adopted"] for g in groups.values())==120,"adoption total")
    pair_groups={a+"/"+l:pair_group([r for r in pairs if r["contrast"]==a and r["level"]==l])
                 for a in ("M3->M2","M4->M2") for l in LEVELS}
    diag_groups={l:pair_group([r for r in dpairs if r["level"]==l]) for l in LEVELS}
    by_cut={a+"/"+l+"/"+str(c):row_group([r for r in rows if r["arm"]==a and r["level"]==l and r["cycle"]==c])
            for a in ARMS for l in LEVELS for c in CUTS}
    by_stratum={a+"/"+l+"/"+s:row_group([r for r in rows if r["arm"]==a and r["level"]==l and r["stratum"]==s])
                for a in ARMS for l in LEVELS for s in sorted({r["stratum"] for r in rows})}
    result={"profile":PROFILE,"source_runs":[47164391004,47167135708,47169682866],
            "source_rows_reaudited":original["ready_reaudited"],"exposure_rows_joined":len(c1),
            "cost_primary_rows_joined":len(c2),"cost_diagnostic_rows_joined":len(d2),
            "groups":groups,"paired":pair_groups,"diagnostic_M4_to_M2":diag_groups,"by_cut":by_cut,
            "by_stratum":by_stratum,"finite_weight_aliasing":alias_characterization(),
            "policy_trajectories_reexecuted":False,"knowledge_scores_computed":False,
            "evaluation_cohort_generated":False,"comparative_execution_allowed":False,
            "capacities_frozen":False,"freeze_disposition":"HOLD_METHOD_REVIEW"}
    return result,rows,pairs,dpairs
