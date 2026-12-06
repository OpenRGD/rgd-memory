"""E.2.1 separate receipt replay and fixed public reference comparison."""
from __future__ import annotations
from collections import Counter
import json
from . import mem_chr_01d5a as protocol
from . import mem_chr_01d5b4c4e1 as reference
from . import mem_chr_01d5b4c4e2_audit as previous
from . import mem_chr_01d5b4c4e26_closure as candidate
from . import mem_chr_01d5b4c4e22_audit as baseline_audit
import gzip, hashlib
from . import mem_chr_01d5b4c4e21_audit as envelope_audit
from dataclasses import replace
from . import mem_chr_01d5b4b as cal
from . import mem_chr_01d5b4a2_audit as baseline
from .mem_chr_01d5b3_ipc import wire

need=previous.need


def load_spec(root):
    spec=json.loads((root/"research/mem_chr_01d5/phase-metering/nine-life-closure/closure/tariffs-v2.json").read_text())
    old=json.loads((root/"research/mem_chr_01d5/phase-metering/nine-life-closure/closure/tariffs-v1.json").read_text())
    need(spec["primitive_cost"]==old["primitive_cost"] and
         all(spec["model"][k]==v for k,v in old["model"].items()),"tariff reduction")
    return spec


def verify_envelope(result,prior,expected,spec):
    previous.verify(result,prior,expected,spec)
    r=result.receipt
    need(r["profile"]=="UP1-E21-phase-ledger-v2" and r["qualified_envelope_reuse"],
         "envelope receipt profile")
    marks=[]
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
            need(e["kind"] in ("ML1_SUPPORT","NC1_PLAN","PREFIT_MC1","CURRENT_MC1","ML1_LAYER","SC1_LAYER") and
                 0<e["parts"]<=256 and 0<e["bytes"]<=16384 and
                 type(e["sha256"]) is str and len(e["sha256"])==64,
                 "stream event")
        forks=p["closure_events"]
        if forks:
            need(len(forks)==1 and p["phase"]=="PROPOSAL","fork event domain")
            f=forks[0]
            need(f["kind"]=="HASH_FORK" and f["cycle"] in (4,8,12) and
                 f["shared_parts"]==3 and 0<f["shared_bytes"]<min(f["prefit_bytes"],f["current_bytes"]),
                 "fork prefix")
            a=[e for e in streams if e["kind"]=="PREFIT_MC1"]
            b=[e for e in streams if e["kind"]=="CURRENT_MC1"]
            need(len(a)==len(b)==1 and a[0]["bytes"]==f["prefit_bytes"] and
                 b[0]["bytes"]==f["current_bytes"] and
                 a[0]["hashed_bytes"]==a[0]["bytes"] and
                 b[0]["hashed_bytes"]+f["shared_bytes"]==b[0]["bytes"] and
                 a[0]["hashed_parts"]==a[0]["parts"] and
                 b[0]["hashed_parts"]+3==b[0]["parts"] and
                 p["model"]["e25.hash_copy"]["accepted_calls"]==1,"fork accounting")
        else:
            need(not any("hashed_bytes" in e or "hashed_parts" in e for e in streams),
                 "unbound shared hash")
        sc=p["model"].get("e21.stream",{})
        need(len(streams)-len(forks)<=sc.get("accepted_calls",0)<=len(streams)-len(forks)+int(p["status"]=="FAILED") and
             sc.get("accepted_units",0)>=sum(e.get("hashed_parts",e["parts"]) for e in streams) and
             p["model"].get("hash.bytes",{}).get("accepted_units",0)>=
                 sum(e.get("hashed_bytes",e["bytes"]) for e in streams),"stream accounting")
        plans=[e for e in streams if e["kind"]=="NC1_PLAN"]
        if plans:
            need(len(plans)==1 and p["phase"]=="PLAN" and
                 p["artifacts"]["NC1"]=={k:plans[0][k] for k in ("bytes","sha256")},
                 "stream plan binding")
        for kind,name in (("PREFIT_MC1","prefit_MC1"),("CURRENT_MC1","current_MC1"),
                          ("ML1_LAYER","ML1"),("SC1_LAYER","SC1")):
            matches=[e for e in streams if e["kind"]==kind]
            if matches:
                need(len(matches)==1 and p["artifacts"].get(name)==
                     {k:matches[0][k] for k in ("bytes","sha256")},"fused layer binding")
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




def verify(result,prior,expected,spec):
    r=result.receipt
    need(r["profile"]=="UP1-E26-closure-v2" and r["resolved_lesson_metadata"],
         "lesson receipt profile")
    verify_envelope(replace(result,receipt={**r,"profile":"UP1-E21-phase-ledger-v2"}),
                          prior,expected,spec)
    need(r["canonical_commitment_fusion"] and r["final_cut_closure"],"fusion profile")
    for p in r["phases"]:
        ev=p["fusion_events"]
        need(p["model"].get("e24.event",{}).get("accepted_calls",0)==len(ev),
             "fusion event tariff")
        for e in ev:
            need(type(e["cycle"]) is int and 0<=e["cycle"]<=12 and
                 e["kind"] in ("DIRECT_PRIOR","DIRECT_PROJECT","REVIEW_DESCRIPTOR","PRIOR_SLICES","BATCH_SLICE","ROW_SLICE","ROW_RETIRE_DELTA","NEW_ROW_TOKENS"),
                 "fusion event")
            if e["kind"]=="DIRECT_PRIOR":
                need(p["phase"]=="PRIOR","prior projection")
            elif e["kind"]=="DIRECT_PROJECT":
                need(p["phase"] in ("INGEST","CONTEXT_INIT"),"current projection")
            elif e["kind"]=="REVIEW_DESCRIPTOR":
                need(p["phase"]=="LESSON" and e["cut"]==e["cycle"] and
                     e["q"] in ("x","y","z"),"descriptor witness")
            elif e["kind"]=="PRIOR_SLICES":
                need(p["phase"]=="PRIOR" and 0<e["count"]<=12,"prior slice inventory")
            elif e["kind"]=="NEW_ROW_TOKENS":
                need(p["phase"]=="LESSON" and e["cut"]==e["cycle"] and
                     e["q"] in ("x","y","z") and e["bytes"]==66,"new descriptor token")
            else:
                need(p["phase"]=="LESSON" and e["cut"]<e["cycle"] and
                     0<e["bytes"]<=4096,"lesson slice reuse")
    need(r["nine_life_closure"],"nine closure profile")
    for p in r["phases"]:
        ev=p["nine_events"]
        need(p["model"].get("e26.event",{}).get("accepted_calls",0)==len(ev),
             "nine event tariff")
        for e in ev:
            need(type(e["cycle"]) is int and 0<=e["cycle"]<=12 and 0<e["count"]<=32,
                 "owned reuse event domain")
            if e["kind"]=="BORROWED_TOKENS":
                need(p["phase"]=="PRIOR","borrowed token inventory")
            else:
                need(e["kind"]=="COMPACT_ROW_REUSE" and p["phase"]=="INGEST" and
                     e["count"]<=19,"compact row reuse inventory")
    descriptors=set()
    cached={}
    retained=0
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
        store=[e for e in ev if e["kind"]=="DIGEST_STORE"]
        owns=[e for e in p["envelope_events"] if e["kind"]=="OWN" and
              e["name"]=="commitment_snapshot"]
        need(sum(e["bytes"] for e in store)<=sum(e["bytes"] for e in owns),
             "snapshot ownership")
    if result.status=="READY":
        current=json.loads(result.state)
        batches=current[1][1][2]
        need(descriptors=={(b[0],r[0]) for b in batches for r in b[3]},"final descriptor inventory")


def read_diagnostic(root,artifact):
    manifest=json.loads((root/"research/mem_chr_01d5/phase-metering/nine-life-closure/runs/47661783558-1/retention.json").read_text())
    packed=(artifact/"rows.json.gz").read_bytes()
    need(len(packed)==manifest["detail_gzip_bytes"] and hashlib.sha256(packed).hexdigest()==manifest["detail_gzip_sha256"],"E25 gzip pin")
    raw=gzip.decompress(packed)
    need(len(raw)==manifest["detail_raw_bytes"] and hashlib.sha256(raw).hexdigest()==manifest["detail_raw_sha256"],"E25 raw pin")
    rows=json.loads(raw)
    index={(x["life"],x["arm"],x["cycle"]):x for x in rows}
    need(len(rows)==len(index)==27 and all(x["observation"]["status"]=="OBSERVED" and
         not x["observation"]["accepted_state"] for x in rows),"E25 inventory")
    k=("l2e7c198cf60aacc0c395e1f3a7639c94","M2",12)
    need(index[k]["observation"]["full_work"]==112413==max(x["observation"]["full_work"] for x in rows),
         "worst pin")
    return index,k


def artifacts_equal(actual,expected,ready):
    by_phase={p["phase"]:p["artifacts"] for p in expected}
    for p in actual:
        need(p["phase"] in by_phase,"unexpected phase artifact")
        target=by_phase[p["phase"]]
        need(all(k in target and v==target[k] for k,v in p["artifacts"].items()),
             "boundary artifact divergence")
        if ready or p["status"]=="OK":
            need(p["artifacts"]==target,"complete boundary inventory")


def analyze(root,artifact,source_artifact):
    spec=load_spec(root)
    diagnostic,worst=read_diagnostic(root,artifact)
    from .mem_chr_01d5b4c4e26_audit import read_source
    original=read_source(root,source_artifact)
    comparisons=[]
    artifact_rows=0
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
                k=(public["life"],arm,cycle)
                orig=original.pop(k)
                expected_phases=diagnostic[k]["observation"]["phases"] if k in diagnostic else orig["receipt"]["phases"]
                need(orig["reference_sha256"]==saved["state_sha256"],"source reference")
                artifacts_equal(new.receipt["phases"],expected_phases,new.status=="READY")
                artifact_rows+=1
                if k in diagnostic:
                    d=diagnostic.pop(k)
                    need(d["reference"]["state_sha256"]==saved["state_sha256"] and
                         d["reference"]["plan_sha256"]==saved["receipt"]["plan_sha256"],
                         "E23 reference binding")
                    comparison={"life":k[0],"arm":arm,"cycle":cycle,
                        "original_cohort":d["cohort"],"baseline_full_work":d["observation"]["full_work"],
                        "candidate_status":new.status,
                        "candidate_full_work":new.receipt["observed_work"] if new.status=="READY" else None,
                        "candidate_observed_work":new.receipt["observed_work"],
                        "candidate_phase_work":{p["phase"]:p["observed_work"] for p in new.receipt["phases"]},
                        "baseline_phase_work":{p["phase"]:p["observed_work"] for p in d["observation"]["phases"]},
                        "candidate_scratch":new.receipt["observed_scratch_highwater"]}
                    comparison["saved_work"]=(comparison["baseline_full_work"]-comparison["candidate_full_work"]
                                               if new.status=="READY" else None)
                    comparisons.append(comparison)
                    row["diagnostic_comparison"]=comparison
                rows.append(row)
                if chain_open:
                    if new.status=="READY":
                        candidate_prior=new.state
                    else:
                        chain_open=False
                        candidate_prior=None
                prior=old.state
            completed_chains+=int(chain_open)
    need(len(rows)==4160 and not archived and not diagnostic and len(comparisons)==27 and not original and artifact_rows==4160,"public inventory")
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
    return {"profile":"E26-closure-public-v2","total":group(rows),
            "by_arm":{a:group([x for x in rows if x["arm"]==a]) for a in protocol.ARMS},
            "rows_reconciled":len(rows),"retained_e1_hashes_verified":len(rows),
            "complete_candidate_chains":completed_chains,
            "diagnostic_comparisons":len(comparisons),
            "boundary_artifact_rows_verified":artifact_rows,
            "original_hold_ready":sum(x["original_cohort"]=="ORIGINAL_WORK_HOLD" and
                                       x["candidate_status"]=="READY" for x in comparisons),
            "worst_comparison":next(x for x in comparisons if (x["life"],x["arm"],x["cycle"])==worst),
            "unexpected_holds":sum(x["status"]=="HOLD" and x["reason"] not in
                                   ("WORK_BUDGET","SCRATCH_BUDGET") for x in rows),
            "probe_after_chain_hold":True,
            "full_accounting_verified":False,"resource_conformance":False,
            "knowledge_scores_computed":False,"evaluation_cohort_generated":False,
            "comparative_execution_allowed":False},rows
