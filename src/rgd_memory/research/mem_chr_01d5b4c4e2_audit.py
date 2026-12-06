"""Independent arithmetic and public transition comparison (no score)."""
from __future__ import annotations
from collections import Counter
import hashlib
import gzip
import json
from pathlib import Path
from . import mem_chr_01d5a as protocol
from . import mem_chr_01d5b4c4e1 as reference
from . import mem_chr_01d5b4c4e2 as candidate
from . import mem_chr_01d5b4b as cal
from . import mem_chr_01d5b4a2_audit as baseline
from .mem_chr_01d5b3_ipc import wire


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def verify(result, prior, expected, spec):
    r=result.receipt
    costs=spec["primitive_cost"]
    need(costs==protocol.WORK_COST,"primitive schedule")
    rows=r["phases"]
    need(bool(rows) and [p["phase"] for p in rows]==list(expected[:len(rows)]),
         "phase prefix")
    need(all(p["status"]=="OK" for p in rows[:-1]),"phase continuation")
    need(result.status in ("READY","HOLD"),"status")
    need((result.status=="READY")==(len(rows)==len(expected) and
         rows[-1]["status"]=="OK"),"phase terminal")
    total=dict.fromkeys(costs,0)
    work=0
    peak=0
    retained=0
    cache_bytes=0
    cache_entries=0
    for p in rows:
        model=dict.fromkeys(costs,0)
        model_denied=dict.fromkeys(costs,0)
        for label,x in p["model"].items():
            t=spec["model"][label]
            ac,au=x["accepted_calls"],x["accepted_units"]
            tc,tu=x["attempted_calls"],x["attempted_units"]
            need(0<=ac<=tc and 0<=au<=tu and
                 0<=x["failed_after_admission"]<=ac,"model attempts")
            for target,c,u in ((model,ac,au),(model_denied,tc-ac,tu-au)):
                target["scalar_operation"]+=c*t["fixed_scalar"]+u*t["unit_scalar"]
                target["read_byte"]+=u*t["unit_read"]
                target["write_byte"]+=u*t["unit_write"]
        need(model==p["model_counts"],"model tariff arithmetic")
        need(all(p["counts"][k]==model[k]+p["legacy_counts"][k] for k in costs),
             "primitive partition")
        denied=dict.fromkeys(costs,0)
        modeled=dict.fromkeys(costs,0)
        for d in p["denials"]:
            delta=sum(costs[k]*v for k,v in d["counts"].items())
            need(delta==d["requested_work"] and d["work_before"]+delta>
                 r["observed_work_limit"],"denied reservation")
            for k,v in d["counts"].items():
                denied[k]+=v
                if d["origin"]=="model":
                    modeled[k]+=v
        need(denied==p["denied_counts"] and modeled==model_denied,"denied partition")
        for k in costs:
            total[k]+=p["counts"][k]
        w=sum(costs[k]*v for k,v in p["counts"].items())
        need(w==p["observed_work"],"phase work")
        work+=w
        need(p["scratch_highwater_before"]==peak and
             peak<=p["scratch_highwater_after"]<=65536,"scratch chain")
        peak=p["scratch_highwater_after"]
        need(p["retained_before"]==retained and p["retained_after"]>=retained,
             "retained chain")
        retained=p["retained_after"]
        need(all(x>65536 for x in p["scratch_denials"]),"scratch denial")
        need(p["cache_bytes_before"]==cache_bytes and
             p["cache_entries_before"]==cache_entries,"cache chain")
        for event in p["cache_events"]:
            need(event["codec"] in ("encode","decode") and
                 event["outcome"] in ("FAILED","HIT","MISS_STORED","MISS_SKIPPED")
                 and 0<event["input_bytes"]<=16384 and
                 0<=event["output_bytes"]<=16384 and
                 0<=event["scans"]<=cache_entries and
                 0<=event["compared_bytes"]<=2*event["input_bytes"]*event["scans"],
                 "cache event")
            if event["outcome"]=="HIT":
                need(event["output_bytes"]>0 and event["compared_bytes"]>=
                     2*event["input_bytes"],"exact cache hit")
            if event["outcome"]=="MISS_STORED":
                cache_entries+=1
                cache_bytes+=event["input_bytes"]+event["output_bytes"]
            need(cache_entries<=16 and cache_bytes<=16384,"cache limits")
        need(p["cache_bytes_after"]==cache_bytes and
             p["cache_entries_after"]==cache_entries and cache_bytes<=retained,
             "cache retention")
        # A failed reservation can terminate an event before charge admission.
        # Successful cache result events still require their explicit tariff.
        hits=[e for e in p["cache_events"] if e["outcome"]=="HIT"]
        inserts=[e for e in p["cache_events"] if e["outcome"]=="MISS_STORED"]
        need(p["model"].get("cache.hit",{}).get("accepted_calls",0)==len(hits)
             and p["model"].get("cache.hit",{}).get("accepted_units",0)==
             sum(e["output_bytes"] for e in hits),"cache hit charge")
        need(p["model"].get("cache.insert",{}).get("accepted_calls",0)==len(inserts)
             and p["model"].get("cache.insert",{}).get("accepted_units",0)==
             sum(e["input_bytes"]+e["output_bytes"] for e in inserts),"cache insertion charge")
    need(total==r["observed_counts"] and work==r["observed_work"]<=
         r["observed_work_limit"] and peak==r["observed_scratch_highwater"],"receipt total")
    need(not any(r[k] for k in ("prior_is_current_on_hold","full_accounting_verified",
         "resource_conformance","policy_consumption","allocation_executed",
         "recovery_executed","comparative_execution_allowed","source_bytes",
         "source_attempts")),"scope")
    need(r["prior_bytes"]==(len(prior) if prior is not None else None),"prior binding")
    if result.status=="READY":
        h=hashlib.sha256(result.state).hexdigest()
        need(r["accepted_sha256"]==h and r["accepted_bytes"]==len(result.state)<=r["capacity"]
             and rows[-1]["artifacts"]["candidate_UP1"]=={"bytes":len(result.state),"sha256":h},
             "accepted bytes")
    else:
        need(result.state is None and r["accepted_bytes"]==0 and
             r["accepted_sha256"] is None,"atomic HOLD")


def load_spec(root):
    return json.loads((root/"research/mem_chr_01d5/phase-metering/tariffs-v2.json").read_text())


def archived_reference(root):
    p=root/"research/mem_chr_01d5/methodological-audit/unified-pipeline/runs/47550190294-1/rows.json.gz"
    packed=p.read_bytes()
    need(hashlib.sha256(packed).hexdigest()=="824178f07e2d629582bc57f2f5a7c3243e74c32cf20625723ad497efd68effd1","E1 archive gzip pin")
    raw=gzip.decompress(packed)
    need(hashlib.sha256(raw).hexdigest()=="cc4c7a62b66a3b9bb6dea72ab37bb7e5b1d54bdb3433d2ff559a9231603d2dd8","E1 archive raw pin")
    rows=json.loads(raw)
    result={(r["life"],r["arm"],r["cycle"]):r for r in rows}
    need(len(rows)==len(result)==4160,"E1 archive inventory")
    return result


def analyze(root):
    spec=load_spec(root)
    archived=archived_reference(root)
    rows=[]
    for public,stratum in cal.read_dev(root):
        for arm in protocol.ARMS:
            prior=None
            for cycle in range(13):
                if cycle==0:
                    header=wire(baseline.header(public))
                    old=reference.initialize(arm,header)
                    new=candidate.initialize(arm,header)
                    expected=reference.PHASES_INIT
                else:
                    packet=wire(public["packets"][cycle-1])
                    old=reference.step(prior,packet)
                    new=candidate.step(prior,packet)
                    expected=reference.PHASES_STEP
                need(old.status=="READY","E1 reference transition")
                saved=archived.pop((public["life"],arm,cycle))
                need(saved["status"]=="READY" and saved["state_sha256"]==old.receipt["accepted_sha256"] and saved["receipt"]["plan_sha256"]==old.receipt["plan_sha256"],"E1 retained reference binding")
                verify(new,prior,expected,spec)
                if new.status=="READY":
                    need(new.state==old.state and
                         new.receipt["plan_sha256"]==old.receipt["plan_sha256"],
                         "E2 behavior divergence")
                row={"life":public["life"],"stratum":stratum,"arm":arm,"cycle":cycle,
                     "reference_sha256":old.receipt["accepted_sha256"],
                     "status":new.status,"reason":new.reason,"receipt":new.receipt}
                rows.append(row)
                prior=old.state
    need(len(rows)==4160 and not archived,"public inventory")
    def group(rs):
        return {"rows":len(rs),"ready":sum(x["status"]=="READY" for x in rs),
                "holds":dict(Counter(str(x["reason"]) for x in rs if x["status"]=="HOLD")),
                "hold_phases":dict(Counter(x["receipt"]["phases"][-1]["phase"]
                                for x in rs if x["status"]=="HOLD")),
                "max_observed_work":max(x["receipt"]["observed_work"] for x in rs),
                "max_scratch":max(x["receipt"]["observed_scratch_highwater"] for x in rs),
                "cache_events":dict(Counter(e["outcome"] for x in rs for p in x["receipt"]["phases"] for e in p["cache_events"]))}
    return {"profile":"E2-independent-public-transitions-v2","total":group(rows),
            "by_arm":{a:group([x for x in rows if x["arm"]==a]) for a in protocol.ARMS},
            "rows_reconciled":len(rows),"retained_e1_hashes_verified":len(rows),
            "unexpected_holds":sum(x["status"]=="HOLD" and x["reason"] not in ("WORK_BUDGET","SCRATCH_BUDGET") for x in rows),
            "reference_prior_per_transition":True,
            "full_accounting_verified":False,"resource_conformance":False,
            "knowledge_scores_computed":False,"evaluation_cohort_generated":False,
            "comparative_execution_allowed":False},rows
