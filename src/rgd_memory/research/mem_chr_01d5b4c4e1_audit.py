"""UP1 public development mechanism lab; no new comparative score."""
from __future__ import annotations

from collections import Counter
from . import mem_chr_01d5a as protocol
from . import mem_chr_01d5b4c4e1 as up
from . import mem_chr_01d5b4c4d as nc
from . import mem_chr_01d5b4c4c as sc
from . import mem_chr_01d5b4c4b as ml
from . import mem_chr_01d5b4c1 as exposure
from . import mem_chr_01d5b4b as cal
from . import mem_chr_01d5b4a2_audit as baseline
from .mem_chr_01d5b3_ipc import wire


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def verify_receipt(r,prior,expected):
    receipt=r.receipt
    rows=receipt["phases"]
    require([x["phase"] for x in rows]==list(expected),"phase inventory")
    require(all(x["status"]=="OK" for x in rows),"phase status")
    counts={k:sum(x["counts"][k] for x in rows) for k in protocol.WORK_COST}
    require(counts==receipt["observed_counts"] and
            sum(counts[k]*v for k,v in protocol.WORK_COST.items())==receipt["observed_work"]
            ==sum(x["observed_work"] for x in rows),"independent visible tally")
    require(receipt["accepted_bytes"]==len(r.state)<=receipt["capacity"]
            and receipt["accepted_sha256"]==ml.sha(r.state),"exact current bytes")
    require(receipt["prior_bytes"]==(len(prior) if prior is not None else None)
            and not receipt["resource_conformance"] and not receipt["full_accounting_verified"]
            and not receipt["allocation_executed"] and not receipt["recovery_executed"]
            and not receipt["policy_consumption"] and receipt["source_attempts"]==0
            and receipt["source_bytes"]==0,"scope flags")
    require(all(x["scratch_highwater_after"]>=x["scratch_highwater_before"]
                for x in rows),"observed scratch monotonicity")
    require(rows[-1]["artifacts"]["candidate_UP1"]==
            {"bytes":len(r.state),"sha256":ml.sha(r.state)},"commit binding")


def structural(public,cycle,s):
    h=baseline.header(public)
    require(all(s[k]==h[k] for k in h) and s["cycle"]==cycle,"header/cycle")
    if cycle==0:
        require(not s["slots"] and not s["eligible_refs"],"initial slots")
        return
    packets=public["packets"][:cycle]
    expected=baseline.structural_state(h,packets,"full")
    require(s["slots"]==expected["slots"] and
            set(s["eligible_refs"])==set(expected["eligible_refs"]),"complete local slots")
    scope=[p for p in packets if p["scope"]==s["scope"]]
    window=[{"cycle":p["cycle"],"topic":p["episode"]["topic"],
             "outcome":p["episode"]["outcome"],"q":p["episode"]["operational_query"]}
             for p in scope][-4:]
    traces=[exposure.trace_of(p) for p in scope if p["new_factors"]][-4:]
    require(s["window"]==(window if s["arm"] in sc.ADAPTIVE else []),"window")
    require(s["traces"]==(traces if s["arm"] in exposure.ARMS else []),"trace inventory")


def analyze(root):
    lives=cal.read_dev(root)
    rows=[]
    pairs={}
    bases={}
    for public,stratum in lives:
        for arm in protocol.ARMS:
            prior=None
            for c in range(13):
                if c==0:
                    r=up.initialize(arm,wire(baseline.header(public)))
                else:
                    r=up.step(prior,wire(public["packets"][c-1]))
                row={"life":public["life"],"stratum":stratum,"arm":arm,"cycle":c,
                     "status":r.status,"reason":r.reason,"receipt":r.receipt}
                rows.append(row)
                require(r.status=="READY","unpressured transition failed: "+str(row)[:400])
                verify_receipt(r,prior,up.PHASES_INIT if c==0 else up.PHASES_STEP)
                stats,lesson,s,batches=up.unpack(r.state)
                structural(public,c,s)
                p=nc.plan(stats)
                require(ml.digest(p)==r.receipt["plan_sha256"],"plan binding")
                require(all(not b[2] for b in batches),"rotated batch")
                if arm in sc.ADAPTIVE:
                    _,_,codes=sc.open_envelope(stats)
                    k=(public["life"],c)
                    signature=(codes,p["base"])
                    require(k not in bases or bases[k]==signature,"common base")
                    bases[k]=signature
                if arm in exposure.ARMS:
                    # Own provenance hashes remain distinct because arm binds
                    # the commitment. Compare actual content, not hash identity.
                    shape=[(b[0],[(a[0],a[1],a[2],a[3],a[5]) for a in b[3]]) for b in batches]
                    key=(public["life"],c)
                    signature=({k:v for k,v in s.items() if k!="arm"},shape,p["mapping"])
                    require(key not in pairs or pairs[key]==signature,"common producer")
                    pairs[key]=signature
                    require(p["candidate_selected_l1"]==(p["mapping"]["sham_l1"]
                            if arm=="M2" else 0),"fixed candidate mode")
                else:
                    require(not batches and not p["candidates"],"control contamination")
                row["lesson_statuses"]=dict(Counter(x["status"] for x in p["candidates"]))
                row["candidate_map"]=p["mapping"]["aligned"]
                row["state_sha256"]=ml.sha(r.state)
                prior=r.state
    require(len(rows)==4160 and len(bases)==832 and len(pairs)==832,"matrix inventory")
    def group(rs):
        receipts=[r["receipt"] for r in rs]
        return {"rows":len(rs),"ready":sum(r["status"]=="READY" for r in rs),
                "max_accepted_bytes":max(x["accepted_bytes"] for x in receipts),
                "max_observed_work":max(x["observed_work"] for x in receipts),
                "candidate_nonzero_cycles":sum(x["candidate_selected_l1"]>0 for x in receipts),
                "qualified_cycles":sum(x["qualified_candidates"]>0 for x in receipts),
                "lesson_statuses":dict(sum((Counter(r["lesson_statuses"]) for r in rs),Counter()))}
    summary={"profile":"UP1-development-mechanism-v1","lab_capacity":up.LAB_CAP,
             "lives":len(lives),"total":group(rows),
             "by_arm":{a:group([r for r in rows if r["arm"]==a]) for a in protocol.ARMS},
             "matched_adaptive_contexts":len(bases),"matched_reflective_contexts":len(pairs),
             "phase_receipts_reconciled":len(rows),
             "phase_primitives_fully_accounted":False,"allocation_executed":False,
             "recovery_executed":False,"policy_consumption":False,
             "capacities_frozen":False,"knowledge_scores_computed":False,
             "evaluation_cohort_generated":False,"comparative_execution_allowed":False}
    return summary,rows
