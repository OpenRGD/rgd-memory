"""Development-only budget calibration and resource-feasibility evidence.

No policy answers are scored. No evaluation generator, seed or cohort.
All bytes from source/worker are synthetic; authority is not established.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from fractions import Fraction
import gzip
import hashlib
import json
from pathlib import Path
import zipfile

from . import mem_chr_01d5a as protocol
from . import mem_chr_01d5b1 as gen
from . import mem_chr_01d5b4a2_audit as baseline
from . import mem_chr_01d5b4a2_isolation as iso
from . import mem_chr_01d5b3_oracle as oracle
from .mem_chr_01d5b3_ipc import strict,wire

PROFILE="mem-chr-01d5b4b-development-v1"
SHARDS=16
ARMS=protocol.ARMS
CUTS=(4,8,12)
EXPECTED={"low":896,"medium":1024,"high":1344}
BASE_ARCHIVE="research/mem_chr_01d5/resource-audit/archives/baseline.zip"
BASE_SHA="f05976edd15aed37f9fa509f95afb5052faa4ba0bb91da18c89f92d52eb384cd"
MAX_RAW_SHARD=16*1024*1024


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_dev(root):
    """Only public tapes and factorial stratum metadata leave the generator."""
    protocol.read_protocol(root/"research/mem_chr_01d5/protocol.json")
    raw=(root/baseline.MANIFEST).read_bytes()
    require(sha(raw)==baseline.MANIFEST_SHA,"dev manifest pin")
    manifest=json.loads(raw)
    expected={f["life"]:f["policy_sha256"] for f in manifest["files"]}
    out=[]
    for public,metadata in gen.development_cohort():
        life=public["life"]
        require(life in expected and sha(gen.wire(public)+b"\n")==expected[life],"public tape bytes")
        out.append((public,metadata["stratum"]))
    out.sort(key=lambda pair:pair[0]["life"])
    require(len(out)==64 and len({p["life"] for p,_ in out})==64 and
            set(Counter(s for _,s in out).values())=={8},"development inventory")
    return tuple(out)


def derive(root,lives):
    """Select solely from structural bytes before any policy invocation."""
    rows=[]
    for public,stratum in lives:
        h=baseline.header(public)
        ps=tuple(public["packets"])
        for cycle in range(1,13):
            r={"life":public["life"],"cycle":cycle}
            for kind in ("empty","latest","full"):
                r[kind+"_bytes"]=len(wire(baseline.structural_state(h,ps[:cycle],kind)))
            # Actual replay fence retained even after dropping a review.
            empty=baseline.structural_state(h,ps[:cycle],"empty")
            empty["last_review_cycle"]=4*(cycle//4)
            r["mandatory_bytes"]=len(wire(empty))
            require(r["empty_bytes"]<=r["mandatory_bytes"]<=r["latest_bytes"]<=r["full_bytes"],
                    "structural envelope")
            rows.append(r)
    require(len(rows)==768,"census")
    # Verify the original neutral census, not just its published summary.
    raw=(root/BASE_ARCHIVE).read_bytes()
    require(sha(raw)==BASE_SHA,"baseline archive pin")
    with zipfile.ZipFile(root/BASE_ARCHIVE) as z:
        old=json.loads(z.read("report.json"))["census_rows"]
    def neutral(r):
        return {k:v for k,v in r.items() if k!="mandatory_bytes"}
    require(sorted(map(neutral,rows),key=lambda r:(r["life"],r["cycle"]))==
            sorted(old,key=lambda r:(r["life"],r["cycle"])),"census changed")
    cp=[r for r in rows if r["cycle"] in CUTS]
    require(len(cp)==192,"checkpoint census")
    caps=protocol.calibrate(tuple((r["life"],r["cycle"],r["full_bytes"],r["mandatory_bytes"]) for r in cp))
    require(caps==EXPECTED,"unexpected capacities; no alternative chosen")
    require(max(r["mandatory_bytes"] for r in rows)<=caps["low"],"all-cycle floor")
    preview=baseline.preview(rows,"latest_bytes")
    require(not preview["strictly_increasing"],"latest-factor sensitivity changed")
    f=baseline.median([r["full_bytes"] for r in cp])
    pressure={name:{
        "checkpoint_rows_over_capacity":sum(r["full_bytes"]>cap for r in cp),
        "lives_with_checkpoint_pressure":len({r["life"] for r in cp if r["full_bytes"]>cap}),
        "all_cycle_rows_over_capacity":sum(r["full_bytes"]>cap for r in rows)
    } for name,cap in caps.items()}
    return {"profile":PROFILE,"development_manifest_sha256":baseline.MANIFEST_SHA,
            "mandatory_schedule":"COMMON_ENVELOPE_ONLY_EMPTY_FACTOR_SET",
            "mandatory_factor_refs_per_cycle":0,"replay_ordinal_upper_bound_included":True,
            "candidate_capacities":caps,"capacities_frozen":False,"calibration_accepted":False,
            "checkpoint_median_full":baseline.rational(f),
            "checkpoint_max_mandatory":max(r["mandatory_bytes"] for r in cp),
            "all_cycle_max_mandatory":max(r["mandatory_bytes"] for r in rows),
            "latest_factor_sensitivity_not_adopted":preview,
            "pressure":pressure,"census_rows":rows,"comparative_execution_allowed":False}


def shard_lives(lives,index):
    require(type(index) is int and 0<=index<SHARDS and len(lives)==64,"shard index")
    return lives[index*4:(index+1)*4]


def probes(header):
    # Fixed public engineering questions; not the generated held-out set.
    n=header["world_count"]
    q=[{"id":x["id"],"truth":x["truth"]} for x in header["catalog"]]
    for x in (0,1):
        for y in (0,1):
            q.append({"id":f"probe-xy-{x}{y}","truth":sum(1<<w for w in range(n)
                       if w&1==x and (w>>1)&1==y)})
    require(len(q)==8 and len({x["id"] for x in q})==8,"diagnostic query inventory")
    return q


def diagnostic_input(h,broker):
    p={k:broker.packet[k] for k in ("cycle","scope","revision","eligible_refs","source_readable_refs")}
    return p,probes(h)


def replay(broker,source):
    """Reconstruct exact observed source exchanges, not a score."""
    require(type(source) is list and len(source)<=32,"source transcript")
    for item in source:
        broker.request(item["ref"],item["limit"])
        require(broker.transcript[-1]==item,"source transcript mismatch")
    return broker


def initial_expected(arm,h):
    return {"profile":"mem-chr-01d5b2-state-v1","arm":arm,**h,"cycle":0,"revision":0,"scope":None,
            "slots":{},"window":[],"traces":[],"review":None,"eligible_refs":[],"last_review_cycle":0}


def check_initial(raw,receipt,arm,h,cap):
    require(strict(raw)==initial_expected(arm,h),"initial envelope")
    return iso.check_receipt(receipt,raw,0,len(wire(h)),cap,None)


def check_diagnostic(raw,prior,h,broker,arm,cap,receipt):
    p,q=diagnostic_input(h,broker)
    iso.check_receipt(receipt,raw,len(prior),len(wire(p))+len(wire(q)),cap,broker,diagnostic=True)
    s=oracle.audit_state(raw,prior,h,broker,arm)
    prev=strict(prior)
    require(all(s[k]==prev[k] for k in ("window","traces","last_review_cycle"))
            and (s["review"] is None or s["review"]==prev["review"]),"diagnostic changed cognition")
    return s


def diagnose_resources(locked,h,arm,packets,cap):
    """Use the exact isolated diagnostic worker, without computing scores."""
    broker=oracle.Broker(packets,diagnostic=True)
    p,q=diagnostic_input(h,broker)
    original=locked.raw
    result,_=iso.exchange({"mode":"diagnostic","prior":original.decode("ascii"),
                           "packet":p,"queries":q,"capacity":cap},broker)
    require(result["status"]=="READY" and type(result["state"]) is str,"diagnostic not ready")
    raw=result["state"].encode("ascii")
    check_diagnostic(raw,original,h,broker,arm,cap,result["receipt"])
    require(locked.raw==original and sha(original)==locked.sha256,"primary mutated")
    return {"status":"READY","state":result["state"],"state_sha256":sha(raw),
            "primary_sha256":locked.sha256,"primary_unchanged":True,
            "receipt":result["receipt"],"source":broker.transcript,"reason":result["optional_stop"]}


def error(exc):
    return {"status":"ERROR","reason":type(exc).__name__+":"+str(exc)[:240]}


def trajectory(public,stratum,arm,level,cap):
    h=baseline.header(public)
    packets=tuple(public["packets"])
    primary=[]
    diagnostics=[]
    prior=None
    stopped=False
    for cycle in range(13):
        key={"life":public["life"],"stratum":stratum,"arm":arm,"level":level,"cap":cap,"cycle":cycle}
        locked=None
        if stopped:
            row={**key,"status":"NOT_EXECUTED_AFTER_FAILURE"}
        else:
            before=sha(prior) if prior is not None else None
            try:
                if cycle==0:
                    raw,info=iso.initialize(arm,h,cap)
                    check_initial(raw,info["receipt"],arm,h,cap)
                    detail={"status":"READY","state":raw.decode("ascii"),"receipt":info["receipt"],
                            "source":[],"reason":None,"state_sha256":sha(raw)}
                else:
                    locked,info=iso.advance(prior,h,arm,packets[:cycle],cap,frozenset())
                    if locked is None:
                        detail={"status":"HOLD","result":info["result"],"source":info["source"],
                                "reason":info["result"]["reason"]}
                    else:
                        raw=locked.raw
                        detail={"status":"READY","state":raw.decode("ascii"),"receipt":info["receipt"],
                                "source":info["source"],"reason":info.get("reason"),
                                "state_sha256":locked.sha256}
                row={**key,"prior_sha256":before,**detail}
                if row["status"]=="READY":
                    prior=raw
                else:
                    stopped=True
            except Exception as exc:
                row={**key,"prior_sha256":before,**error(exc)}
                stopped=True
        primary.append(row)
        if cycle in CUTS:
            if row["status"]!="READY":
                diag={**key,"status":"NOT_EXECUTED_PRIMARY_UNAVAILABLE"}
            else:
                try:
                    diag={**key,**diagnose_resources(locked,h,arm,packets[:cycle],cap)}
                except Exception as exc:
                    diag={**key,**error(exc)}
            diagnostics.append(diag)
    return primary,diagnostics


def run_shard(root,index):
    lives=read_dev(root)
    cal=derive(root,lives)
    primary=[]
    diagnostic=[]
    for public,stratum in shard_lives(lives,index):
        for level,cap in cal["candidate_capacities"].items():
            for arm in ARMS:
                a,b=trajectory(public,stratum,arm,level,cap)
                primary.extend(a)
                diagnostic.extend(b)
    require(len(primary)==780 and len(diagnostic)==180,"shard rows")
    return {"profile":PROFILE,"shard":index,"calibration_sha256":sha(wire(cal)+b"\n"),
            "primary":primary,"diagnostic":diagnostic,"knowledge_scores_computed":False,
            "evaluation_cohort_generated":False}


def summary_group(rows,phase):
    statuses=Counter(r["status"] for r in rows)
    ready=[r for r in rows if r["status"]=="READY"]
    operational=[r for r in ready if r["cycle"]>0]
    receipts=[r["receipt"] for r in ready]
    return {"planned":len(rows),"statuses":dict(sorted(statuses.items())),
            "ready":len(ready),"non_init_ready":len(operational),
            "fallback_event_cycles":sum(bool(r["receipt"]["allocator_fallbacks"]) for r in operational),
            "fallback_events":sum(r["receipt"]["allocator_fallbacks"] for r in operational),
            "final_selected_fallback_cycles":sum(r["receipt"]["final_selected_fallback"] for r in operational),
            "optional_stop_reasons":dict(sorted(Counter(r["reason"] for r in ready if r["reason"] is not None).items())),
            "max_work":max((r["work"] for r in receipts),default=0),
            "sum_work":sum(r["work"] for r in receipts),
            "max_source_bytes":max((r["source_bytes"] for r in receipts),default=0),
            "sum_source_bytes":sum(r["source_bytes"] for r in receipts),
            "max_scratch":max((r["scratch_peak"] for r in receipts),default=0),
            "max_persistent_bytes":max((r["persistent_bytes"] for r in receipts),default=0),
            "phase":phase}


def row_key(row):
    return (row["life"],row["arm"],row["level"],row["cycle"])


def verify_shard(value,index,cal,lives):
    require(type(value) is dict and value["profile"]==PROFILE and value["shard"]==index
            and value["calibration_sha256"]==sha(wire(cal)+b"\n")
            and value["knowledge_scores_computed"] is False
            and value["evaluation_cohort_generated"] is False,"shard binding")
    by_phase=[]
    for phase,cycles in (("primary",range(13)),("diagnostic",CUTS)):
        rows=value[phase]
        expected={(p["life"],arm,level,c) for p,_ in shard_lives(lives,index) for arm in ARMS
                  for level in EXPECTED for c in cycles}
        require(len(rows)==len(expected) and {row_key(r) for r in rows}==expected,"shard inventory")
        by_phase.append(rows)
    return by_phase


def reconcile_trajectory(public,stratum,arm,level,cap,primary,diagnostic):
    """Independent parent-side replay of complete accepted state and receipts."""
    h=baseline.header(public)
    packets=tuple(public["packets"])
    prior=None
    stopped=False
    audited=0
    diag_audited=0
    for cycle in range(13):
        key=(h["life"],arm,level,cycle)
        row=primary[key]
        require(row["stratum"]==stratum and row["cap"]==cap,"row scope")
        status=row["status"]
        if stopped:
            require(status=="NOT_EXECUTED_AFTER_FAILURE","restarted trajectory")
        else:
            require(row["prior_sha256"]==(sha(prior) if prior is not None else None),"prior chain")
            require(status in ("READY","HOLD","ERROR"),"primary status")
            if status=="READY":
                raw=row["state"].encode("ascii")
                require(sha(raw)==row["state_sha256"],"state hash")
                if cycle==0:
                    require(row["source"]==[],"init source")
                    check_initial(raw,row["receipt"],arm,h,cap)
                else:
                    broker=replay(oracle.Broker(packets[:cycle]),row["source"])
                    iso.check_receipt(row["receipt"],raw,len(prior),len(wire(broker.packet)),cap,broker)
                    oracle.audit_state(raw,prior,h,broker,arm,frozenset())
                audited+=1
                prior=raw
            else:
                stopped=True
        if cycle not in CUTS:
            continue
        d=diagnostic[key]
        require(d["stratum"]==stratum and d["cap"]==cap,"diag row scope")
        if status!="READY":
            require(d["status"]=="NOT_EXECUTED_PRIMARY_UNAVAILABLE","diag on missing primary")
        elif d["status"]=="READY":
            require(d["primary_sha256"]==sha(prior) and d["primary_unchanged"] is True,"diagnostic primary lock")
            raw=d["state"].encode("ascii")
            require(sha(raw)==d["state_sha256"],"diagnostic state hash")
            broker=replay(oracle.Broker(packets[:cycle],diagnostic=True),d["source"])
            check_diagnostic(raw,prior,h,broker,arm,cap,d["receipt"])
            diag_audited+=1
        else:
            require(d["status"]=="ERROR","diagnostic status")
    return audited,diag_audited


def aggregate(root,values):
    lives=read_dev(root)
    cal=derive(root,lives)
    require(len(values)==SHARDS,"shards missing")
    primary=[]
    diagnostic=[]
    for index,value in enumerate(values):
        a,b=verify_shard(value,index,cal,lives)
        primary.extend(a)
        diagnostic.extend(b)
    pmap={row_key(r):r for r in primary}
    dmap={row_key(r):r for r in diagnostic}
    require(len(primary)==len(pmap)==12480 and len(diagnostic)==len(dmap)==2880,"full inventory")
    audits=[0,0]
    for public,stratum in lives:
        for level,cap in cal["candidate_capacities"].items():
            for arm in ARMS:
                a,b=reconcile_trajectory(public,stratum,arm,level,cap,pmap,dmap)
                audits[0]+=a
                audits[1]+=b
    by_arm={}
    by_stratum={}
    for phase,rows in (("primary",primary),("diagnostic",diagnostic)):
        by_arm[phase]={arm+"/"+level:summary_group([r for r in rows if r["arm"]==arm and r["level"]==level],phase)
                       for arm in ARMS for level in EXPECTED}
        by_stratum[phase]={s:summary_group([r for r in rows if r["stratum"]==s],phase)
                           for s in sorted({s for _,s in lives})}
    all_ready=audits==[12480,2880]
    return {"profile":PROFILE,"calibration":{k:v for k,v in cal.items() if k!="census_rows"},
            "primary":summary_group(primary,"primary"),"diagnostic":summary_group(diagnostic,"diagnostic"),
            "ready_reaudited":{"primary":audits[0],"diagnostic":audits[1]},
            "by_arm_and_level":by_arm,"by_stratum":by_stratum,
            "development_feasibility_pass":all_ready,
            "calibration_accepted":False,"capacities_frozen":False,
            "comparative_execution_allowed":False,"full_internal_accounting_verified":False,
            "knowledge_scores_computed":False,"evaluation_cohort_generated":False}
