"""E.2.1 separate receipt replay and fixed public reference comparison."""
from __future__ import annotations
from collections import Counter
import json
from . import mem_chr_01d5a as protocol
from . import mem_chr_01d5b4c4e1 as reference
from . import mem_chr_01d5b4c4e2_audit as previous
from . import mem_chr_01d5b4c4e21 as candidate
from . import mem_chr_01d5b4b as cal
from . import mem_chr_01d5b4a2_audit as baseline
from .mem_chr_01d5b3_ipc import wire

need=previous.need


def load_spec(root):
    spec=json.loads((root/"research/mem_chr_01d5/phase-metering/envelope-reuse/tariffs-v3.json").read_text())
    old=json.loads((root/"research/mem_chr_01d5/phase-metering/envelope-reuse/tariffs-v2.json").read_text())
    need(spec["primitive_cost"]==old["primitive_cost"] and
         all(spec["model"][k]==v for k,v in old["model"].items()),"tariff reduction")
    return spec


def verify(result,prior,expected,spec):
    previous.verify(result,prior,expected,spec)
    r=result.receipt
    need(r["profile"]=="UP1-E21-phase-ledger-v3" and r["qualified_envelope_reuse"],
         "envelope receipt profile")
    marks=[]
    atom_bytes=atom_entries=0
    for p in r["phases"]:
        need(not p["cache_events"] and p["cache_entries_after"]==0,"hidden codec cache")
        need(not any(k in p["model"] for k in ("mc.encode","mc.decode","ml.state")),
             "redundant byte reopening")
        events=p["envelope_events"]
        owned=[e for e in events if e["kind"]=="OWN"]
        other=[e for e in events if e["kind"]!="OWN"]
        for e in events:
            need(type(e["generation"]) is int and 0<=e["generation"]<=12,
                 "event generation")
        for e in owned:
            need(type(e["bytes"]) is int and 0<e["bytes"]<=16384,"owned size")
        need(sum(e["bytes"] for e in owned)<=p["retained_after"]-p["retained_before"],
             "owned reservation chain")
        need(p["model"].get("e21.event",{}).get("accepted_calls",0)==len(other),
             "event tariff")
        count=p["model"].get("e21.own",{}).get("accepted_calls",0)
        need(len(owned)<=count<=len(owned)+int(bool(p["scratch_denials"])),
             "ownership tariff")
        streams=p["stream_events"]
        for e in streams:
            need(e["kind"] in ("ML1_SUPPORT","NC1_PLAN","ML1_LAYER","SC1_LAYER") and
                 0<e["parts"]<=256 and 0<e["bytes"]<=16384 and
                 type(e["sha256"]) is str and len(e["sha256"])==64,
                 "stream event")
        sc=p["model"].get("e21.stream",{})
        need(len(streams)<=sc.get("accepted_calls",0)<=len(streams)+int(p["status"]=="FAILED") and
             sc.get("accepted_units",0)>=sum(e["parts"] for e in streams) and
             p["model"].get("hash.bytes",{}).get("accepted_units",0)>=
                 sum(e["bytes"] for e in streams),"stream accounting")
        plans=[e for e in streams if e["kind"]=="NC1_PLAN"]
        if plans:
            need(len(plans)==1 and p["phase"]=="PLAN" and
                 p["artifacts"]["NC1"]=={k:plans[0][k] for k in ("bytes","sha256")},
                 "stream plan binding")
        for kind,name,phases in (("ML1_LAYER","ML1",("LESSON","LAYER_INIT")),
                                  ("SC1_LAYER","SC1",("STATISTICS","LAYER_INIT"))):
            matched=[e for e in streams if e["kind"]==kind]
            if name in p["artifacts"]:
                need(len(matched)==1 and p["phase"] in phases and
                     p["artifacts"][name]=={k:matched[0][k] for k in ("bytes","sha256")},
                     "deferred layer binding")
        need(p["atom_bytes_before"]==atom_bytes and
             p["atom_entries_before"]==atom_entries,"atom cache chain")
        hits=[]
        stores=[]
        for e in p["atom_events"]:
            need(e["kind"] in ("HIT","STORE") and 2<=e["bytes"]<=258,"atom event")
            if e["kind"]=="HIT":
                hits.append(e)
            else:
                need(e["retained"]==2*e["bytes"]-2,"atom retained size")
                stores.append(e)
                atom_entries+=1
                atom_bytes+=e["retained"]
        need(p["atom_bytes_after"]==atom_bytes<=4096 and
             p["atom_entries_after"]==atom_entries<=64 and
             atom_bytes<=p["retained_after"],"atom limits")
        need(p["model"].get("e21.atom_hit",{}).get("accepted_calls",0)==len(hits) and
             p["model"].get("e21.atom_hit",{}).get("accepted_units",0)==
             sum(e["bytes"] for e in hits),"atom hit charge")
        need(sum(e["retained"] for e in stores)==sum(e["bytes"] for e in owned
                 if e["name"]=="canonical_atom"),"atom retention binding")
        for e in p["fragment_events"]:
            need(e["kind"] in ("REUSE","STORE") and e["domain"] in ("slot","trace") and
                 0<e["bytes"]<=16384 and 0<=e["to_generation"]<=12,"fragment event")
            if e["kind"]=="REUSE":
                need(0<=e["from_generation"]<=e["to_generation"],"fragment generation")
        marks.extend((e["kind"],e["generation"],p["phase"]) for e in other)
    kinds=[x[0] for x in marks]
    if prior is None:
        target=["CONTEXT_QUALIFIED","LESSONS_QUALIFIED","STATS_QUALIFIED","PLAN_BOUND","COMMIT"]
        cycle=0
    else:
        # Derive previous cycle independently from canonical reference bytes
        # or reject the malformed input outside accepted-path assertions.
        cycle=None
        if marks and marks[0][0]=="PRIOR_QUALIFIED":
            cycle=marks[0][1]+1
        prop=(["PREFIT_QUALIFIED","FENCE_CHANGED"] if "PREFIT_QUALIFIED" in kinds
              else ["COMPACT_REUSED"])
        target=["PRIOR_QUALIFIED","INVALIDATE_PRIOR","CONTEXT_QUALIFIED",*prop,
                "LESSONS_QUALIFIED","STATS_QUALIFIED","PLAN_BOUND","COMMIT"]
    need(kinds==target[:len(kinds)],"event order")
    if cycle is not None:
        for name,generation,phase in marks:
            need(generation==(cycle-1 if name in ("PRIOR_QUALIFIED","INVALIDATE_PRIOR") else cycle),
                 "stale qualification generation")
            permitted={"PRIOR_QUALIFIED":("PRIOR",),"INVALIDATE_PRIOR":("INGEST",),
                       "CONTEXT_QUALIFIED":("INGEST","CONTEXT_INIT"),
                       "PREFIT_QUALIFIED":("PROPOSAL",),"FENCE_CHANGED":("PROPOSAL",),
                       "COMPACT_REUSED":("PROPOSAL",),
                       "LESSONS_QUALIFIED":("LESSON","LAYER_INIT"),
                       "STATS_QUALIFIED":("STATISTICS","LAYER_INIT"),
                       "PLAN_BOUND":("PLAN",),"COMMIT":("COMMIT",)}
            need(phase in permitted[name],"qualification phase")
    if result.status=="READY":
        need(kinds==target and cycle is not None,"complete qualification inventory")
        if prior is not None:
            need(json.loads(prior)[1][1][1][4]+1==cycle,"prior generation binding")
        need(json.loads(result.state)[1][1][1][4]==cycle,"current generation binding")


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
                "atom_events":dict(Counter(e["kind"] for x in rs for p in
                    x["receipt"]["phases"] for e in p["atom_events"])),
                "fragment_events":dict(Counter(e["kind"] for x in rs for p in
                    x["receipt"]["phases"] for e in p["fragment_events"]))}
    return {"profile":"E21-public-transition-and-chain-v3","total":group(rows),
            "by_arm":{a:group([x for x in rows if x["arm"]==a]) for a in protocol.ARMS},
            "rows_reconciled":len(rows),"retained_e1_hashes_verified":len(rows),
            "complete_candidate_chains":completed_chains,
            "unexpected_holds":sum(x["status"]=="HOLD" and x["reason"] not in
                                   ("WORK_BUDGET","SCRATCH_BUDGET") for x in rows),
            "probe_after_chain_hold":True,
            "full_accounting_verified":False,"resource_conformance":False,
            "knowledge_scores_computed":False,"evaluation_cohort_generated":False,
            "comparative_execution_allowed":False},rows
