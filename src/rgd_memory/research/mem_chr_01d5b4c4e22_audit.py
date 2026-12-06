"""E.2.1 separate receipt replay and fixed public reference comparison."""
from __future__ import annotations
from collections import Counter
import json
from . import mem_chr_01d5a as protocol
from . import mem_chr_01d5b4c4e1 as reference
from . import mem_chr_01d5b4c4e2_audit as previous
from . import mem_chr_01d5b4c4e22 as candidate
from . import mem_chr_01d5b4c4e21_audit as envelope_audit
from dataclasses import replace
from . import mem_chr_01d5b4b as cal
from . import mem_chr_01d5b4a2_audit as baseline
from .mem_chr_01d5b3_ipc import wire

need=previous.need


def load_spec(root):
    spec=json.loads((root/"research/mem_chr_01d5/phase-metering/lesson-reuse/tariffs-v2.json").read_text())
    old=json.loads((root/"research/mem_chr_01d5/phase-metering/lesson-reuse/tariffs-v1.json").read_text())
    need(spec["primitive_cost"]==old["primitive_cost"] and
         all(spec["model"][k]==v for k,v in old["model"].items()),"tariff reduction")
    return spec


def verify(result,prior,expected,spec):
    r=result.receipt
    need(r["profile"]=="UP1-E22-phase-ledger-v2" and r["resolved_lesson_metadata"],
         "lesson receipt profile")
    envelope_audit.verify(replace(result,receipt={**r,"profile":"UP1-E21-phase-ledger-v2"}),
                          prior,expected,spec)
    descriptors=set()
    cached={}
    retained=0
    fragments={}
    fragment_bytes=0
    for p in r["phases"]:
        ev=p["lesson_events"]
        need(p["model"].get("e22.event",{}).get("accepted_calls",0)==len(ev),
             "lesson event tariff")
        for e in ev:
            k=(e["cut"],e["q"])
            need(type(e["cycle"]) is int and 0<=e["cut"]<=e["cycle"]<=12 and
                 e["cut"] in (4,8,12) and e["q"] in ("x","y","z"),"lesson identity")
            if e["kind"]=="RESOLVE":
                need(k not in descriptors and len(descriptors)<9 and
                     p["phase"] in ("PRIOR","LESSON"),"duplicate descriptor")
                descriptors.add(k)
                need(e["bytes"]>0,"descriptor bytes")
            else:
                need(k in descriptors,"unknown descriptor")
                if e["kind"]=="DIGEST_STORE":
                    need(k not in cached and e["bytes"]>0 and
                         any(x["kind"]=="ML1_SUPPORT" and x["sha256"]==e["sha256"]
                             for x in p["stream_events"]),"commitment origin")
                    cached[k]=(e["cycle"],e["sha256"],e["bytes"])
                    retained+=e["bytes"]
                    need(retained<=8192 and len(cached)<=9,"snapshot bounds")
                elif e["kind"]=="DIGEST_HIT":
                    oldcycle,h,n=cached[k]
                    need((e["source_cycle"],e["sha256"])==(oldcycle,h) and
                         oldcycle<=e["cycle"] and e["compared_bytes"]>n,
                         "exact reuse receipt")
                elif e["kind"]=="FRAGMENT_STORE":
                    fk=(e["domain"],e["ref"])
                    need(fk not in fragments and e["domain"] in ("slot","trace") and
                         type(e["ref"]) is str and 0<e["snapshot_bytes"]<e["bytes"],
                         "fragment store")
                    fragments[fk]=(e["cycle"],e["snapshot_bytes"])
                    fragment_bytes+=e["bytes"]
                    need(len(fragments)<=16 and fragment_bytes<=8192,"fragment pool limits")
                elif e["kind"]=="FRAGMENT_HIT":
                    oldcycle,n=fragments[(e["domain"],e["ref"])]
                    need(e["source_cycle"]==oldcycle<=e["cycle"] and
                         e["compared_bytes"]>n,"fragment reuse")
                elif e["kind"]=="DIGEST_COMPUTE":
                    need(any(x["kind"]=="ML1_SUPPORT" and x["sha256"]==e["sha256"]
                             for x in p["stream_events"]),"fresh digest receipt")
                else:
                    need(e["kind"] in ("BIND","METADATA_REUSE") and p["phase"]=="LESSON",
                         "lesson event type")
        hits=[e for e in ev if e["kind"]=="DIGEST_HIT"]
        eq=p["model"].get("e22.equal",{})
        need(eq.get("accepted_calls",0)>=len(hits) and eq.get("accepted_units",0)>=
             sum(e["compared_bytes"] for e in hits),"digest equality charge")
        fh=[e for e in ev if e["kind"]=="FRAGMENT_HIT"]
        fc=p["model"].get("e22.row_compare",{})
        need(fc.get("accepted_calls",0)>=len(fh) and fc.get("accepted_units",0)>=
             sum(e["compared_bytes"] for e in fh),"fragment comparison tariff")
        fs=[e for e in ev if e["kind"]=="FRAGMENT_STORE"]
        fo=[e for e in p["envelope_events"] if e["kind"]=="OWN" and
            e["name"]=="resolved_support_fragment"]
        need(sum(e["bytes"] for e in fs)<=sum(e["bytes"] for e in fo),
             "fragment ownership")
        store=[e for e in ev if e["kind"]=="DIGEST_STORE"]
        owns=[e for e in p["envelope_events"] if e["kind"]=="OWN" and
              e["name"]=="commitment_snapshot"]
        need(sum(e["bytes"] for e in store)<=sum(e["bytes"] for e in owns),
             "snapshot ownership")
    if result.status=="READY":
        current=json.loads(result.state)
        batches=current[1][1][2]
        need(descriptors=={(b[0],r[0]) for b in batches for r in b[3]},"final descriptor inventory")


def analyze(root):
    spec=load_spec(root)
    archived=previous.archived_reference(root)
    rows=[]
    completed_chains=0
    for public,stratum in cal.read_dev(root):
        for arm in protocol.ARMS:
            prior=None
            candidate_prior=None
            chain_open=True
            for cycle in range(13):
                if cycle==0:
                    header=wire(baseline.header(public))
                    old=reference.initialize(arm,header)
                    new=candidate.initialize(arm,header)
                    expected=reference.PHASES_INIT
                    used_prior=None
                else:
                    packet=wire(public["packets"][cycle-1])
                    old=reference.step(prior,packet)
                    used_prior=candidate_prior if chain_open else prior
                    need(used_prior==prior,"candidate/reference prior divergence")
                    new=candidate.step(used_prior,packet)
                    expected=reference.PHASES_STEP
                saved=archived.pop((public["life"],arm,cycle))
                need(old.status=="READY" and saved["status"]=="READY" and
                     saved["state_sha256"]==old.receipt["accepted_sha256"] and
                     saved["receipt"]["plan_sha256"]==old.receipt["plan_sha256"],
                     "retained E1 reference binding")
                verify(new,used_prior,expected,spec)
                if new.status=="READY":
                    need(new.state==old.state and
                         new.receipt["plan_sha256"]==old.receipt["plan_sha256"],
                         "candidate behavior divergence")
                row={"life":public["life"],"stratum":stratum,"arm":arm,"cycle":cycle,
                     "reference_sha256":old.receipt["accepted_sha256"],
                     "status":new.status,"reason":new.reason,"receipt":new.receipt,
                     "chain_attempted":chain_open,
                     "chain_ready":chain_open and new.status=="READY"}
                rows.append(row)
                if chain_open:
                    if new.status=="READY":
                        candidate_prior=new.state
                    else:
                        chain_open=False
                        candidate_prior=None
                prior=old.state
            completed_chains+=int(chain_open)
    need(len(rows)==4160 and not archived,"public inventory")
    def group(rs):
        ready=[x for x in rs if x["status"]=="READY"]
        work=[x["receipt"]["observed_work"] for x in ready]
        return {"rows":len(rs),"ready":len(ready),
                "init_ready":sum(x["cycle"]==0 for x in ready),
                "step_ready":sum(x["cycle"]>0 for x in ready),
                "chain_attempted":sum(x["chain_attempted"] for x in rs),
                "chain_ready":sum(x["chain_ready"] for x in rs),
                "holds":dict(Counter(str(x["reason"]) for x in rs if x["status"]=="HOLD")),
                "hold_phases":dict(Counter(x["receipt"]["phases"][-1]["phase"]
                                for x in rs if x["status"]=="HOLD")),
                "max_observed_work":max(x["receipt"]["observed_work"] for x in rs),
                "min_ready_work":min(work) if work else None,
                "max_ready_work":max(work) if work else None,
                "max_scratch":max(x["receipt"]["observed_scratch_highwater"] for x in rs),
                "qualification_events":dict(Counter(e["kind"] for x in rs for p in
                    x["receipt"]["phases"] for e in p["envelope_events"])),
                "stream_events":dict(Counter(e["kind"] for x in rs for p in
                    x["receipt"]["phases"] for e in p["stream_events"])),
                "lesson_events":dict(Counter(e["kind"] for x in rs for p in
                    x["receipt"]["phases"] for e in p["lesson_events"])),
                "hold_cycles":dict(Counter(x["cycle"] for x in rs if x["status"]=="HOLD"))}
    return {"profile":"E22-public-transition-and-chain-v2","total":group(rows),
            "by_arm":{a:group([x for x in rows if x["arm"]==a]) for a in protocol.ARMS},
            "rows_reconciled":len(rows),"retained_e1_hashes_verified":len(rows),
            "complete_candidate_chains":completed_chains,
            "unexpected_holds":sum(x["status"]=="HOLD" and x["reason"] not in
                                   ("WORK_BUDGET","SCRATCH_BUDGET") for x in rows),
            "probe_after_chain_hold":True,
            "full_accounting_verified":False,"resource_conformance":False,
            "knowledge_scores_computed":False,"evaluation_cohort_generated":False,
            "comparative_execution_allowed":False},rows
