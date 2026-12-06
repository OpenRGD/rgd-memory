"""Independent declared-ledger replay, standard library only.

This module deliberately imports no policy, meter, candidate or reference
implementation. It consumes immutable archived receipt data and the pinned
tariff JSON. Consistency of declared work is not primitive completeness.
"""
from __future__ import annotations

from collections import Counter
import gzip
import hashlib
import json

ROOT="research/mem_chr_01d5/"
PHASE=ROOT+"phase-metering/"
PIN=PHASE+"nine-life-closure/closure/v1/"
SPEC=PHASE+"nine-life-closure/closure/tariffs-v1.json"
E1=ROOT+"methodological-audit/unified-pipeline/runs/47550190294-1/rows.json.gz"
COST={"read_byte":1,"write_byte":1,"world_predicate_test":4,
      "dependency_ref_check":8,"candidate_evaluation":16,
      "review_artifact_attempt":32,"operation_attempt":16,"scalar_operation":1}
INIT=("HEADER","CONTEXT_INIT","LAYER_INIT","PLAN","COMMIT")
STEP=("PRIOR","PACKET","INGEST","PROPOSAL","LESSON","STATISTICS","PLAN","COMMIT")
CAP=4096
WORK=100000
SCRATCH=65536
FIXED_BOUNDARY={"header","MC1","prior_UP1","packet","ingested_MC1","candidate_UP1"}
STREAM_ARTIFACT={"NC1_PLAN":"NC1","PREFIT_MC1":"prefit_MC1","CURRENT_MC1":"current_MC1",
                 "ML1_LAYER":"ML1","SC1_LAYER":"SC1"}
FAMILY={"hash.bytes":"HASH","emit.bytes":"EMISSION","parse.bytes":"PARSE",
        "e21.compose":"COMPOSITION"}
RATE_FIELDS={"fixed_scalar","unit_scalar","unit_read","unit_write"}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def natural(v):
    return type(v) is int and v>=0


def digest(v):
    return type(v) is str and len(v)==64 and all(c in "0123456789abcdef" for c in v)


def load_spec(root):
    spec=json.loads((root/SPEC).read_text())
    need(spec["primitive_cost"]==COST,"fixed primitive schedule")
    for label,t in spec["model"].items():
        need(type(label) is str and set(t)==RATE_FIELDS and all(natural(v) for v in t.values()),
             "tariff domain")
    # Read every historical table relevant to the selected lineage,
    # including the rejected alternatives whose entries were carried.
    paths=["tariffs-v2.json","envelope-reuse/tariffs-v1.json",
           "envelope-reuse/tariffs-v2.json","envelope-reuse/tariffs-v3.json",
           "lesson-reuse/tariffs-v1.json","lesson-reuse/tariffs-v2.json",
           "lesson-reuse/tariffs-v3.json","commitment-fusion/tariffs-v1.json",
           "commitment-fusion/tariffs-v2.json","commitment-fusion/tariffs-v3.json",
           "final-cut/closure/tariffs-v1.json","final-cut/closure/tariffs-v2.json"]
    pins=[]
    for path in paths:
        raw=(root/(PHASE+path)).read_bytes()
        old=json.loads(raw)
        need(old["primitive_cost"]==COST and all(spec["model"][k]==v for k,v in old["model"].items()),
             "historical tariff changed")
        pins.append({"path":path,"sha256":sha(raw),"labels":len(old["model"])})
    return spec,pins


def read_source(root,artifact):
    manifest=json.loads((root/(PIN+"retention.json")).read_text())
    summary=(artifact/"summary.json").read_bytes()
    packed=(artifact/"rows.json.gz").read_bytes()
    need(len(summary)==manifest["summary_bytes"] and sha(summary)==manifest["summary_sha256"] and
         summary==(root/(PIN+"summary.json")).read_bytes(),"source summary identity")
    need(len(packed)==manifest["detail_gzip_bytes"] and sha(packed)==manifest["detail_gzip_sha256"],
         "source gzip identity")
    raw=gzip.decompress(packed)
    need(len(raw)==manifest["detail_raw_bytes"] and sha(raw)==manifest["detail_raw_sha256"],
         "source raw identity")
    values=json.loads(raw)
    result={(r["life"],r["arm"],r["cycle"]):r for r in values}
    need(len(result)==len(values)==4160,"source unique inventory")
    return result


def read_reference(root):
    packed=(root/E1).read_bytes()
    need(sha(packed)=="824178f07e2d629582bc57f2f5a7c3243e74c32cf20625723ad497efd68effd1","E1 gzip pin")
    raw=gzip.decompress(packed)
    need(sha(raw)=="cc4c7a62b66a3b9bb6dea72ab37bb7e5b1d54bdb3433d2ff559a9231603d2dd8","E1 raw pin")
    rows=json.loads(raw)
    ix={(r["life"],r["arm"],r["cycle"]):r for r in rows}
    need(len(ix)==len(rows)==4160,"E1 unique inventory")
    return ix


def counts(v,partial=False):
    need(type(v) is dict and (set(v)<=set(COST) if partial else set(v)==set(COST)) and
         all(natural(x) for x in v.values()),"primitive domain")
    return Counter(v)


def cost(v):
    return sum(COST[k]*x for k,x in v.items())


def charged(t,c,u):
    return Counter(scalar_operation=c*t["fixed_scalar"]+u*t["unit_scalar"],
                   read_byte=u*t["unit_read"],write_byte=u*t["unit_write"])


def bind_hashes(p):
    """Exact inventory of declared SHA byte work on the retained E26 path.

    A prefix fork hashes common bytes once. current_MC1 alias without a
    proposal has no new stream. No digest-only inference about input values.
    """
    streams=p["stream_events"]
    art=p["artifacts"]
    for k,v in art.items():
        need(k in FIXED_BOUNDARY|set(STREAM_ARTIFACT.values()) and
             set(v)=={"bytes","sha256"} and natural(v["bytes"]) and
             0<v["bytes"]<=16384 and digest(v["sha256"]),"artifact domain")
    fork=p["closure_events"]
    shared=0
    if fork:
        need(len(fork)==1 and p["phase"]=="PROPOSAL","hash fork location")
        x=fork[0]
        need(x["kind"]=="HASH_FORK" and natural(x["shared_bytes"]) and
             0<x["shared_bytes"]<min(x["prefit_bytes"],x["current_bytes"]) and
             x["shared_parts"]==3,"hash fork domain")
        shared=x["shared_bytes"]
    total=sum(art[k]["bytes"] for k in art if k in FIXED_BOUNDARY)
    full=total
    calls=len(set(art)&FIXED_BOUNDARY)
    stream_calls=0
    stream_parts=0
    fork_seen=[]
    for e in streams:
        need(e["kind"]=="ML1_SUPPORT" or e["kind"] in STREAM_ARTIFACT,"stream kind")
        need(natural(e["bytes"]) and 0<e["bytes"]<=16384 and
             natural(e["parts"]) and 0<e["parts"]<=256 and digest(e["sha256"]),"stream shape")
        if e["kind"] in STREAM_ARTIFACT:
            need(art.get(STREAM_ARTIFACT[e["kind"]])==
                 {"bytes":e["bytes"],"sha256":e["sha256"]},"stream/artifact identity")
        if "hashed_bytes" in e or "hashed_parts" in e:
            need(bool(fork) and e["kind"] in ("PREFIT_MC1","CURRENT_MC1"),"unbound fork")
            n=shared if e["kind"]=="CURRENT_MC1" else 0
            k=3 if e["kind"]=="CURRENT_MC1" else 0
            need(e["hashed_bytes"]==e["bytes"]-n and
                 e["hashed_parts"]==e["parts"]-k,"fork byte count")
            fork_seen.append(e["kind"])
        else:
            need(e["kind"] not in ("PREFIT_MC1","CURRENT_MC1"),"missing fork metadata")
        total+=e.get("hashed_bytes",e["bytes"])
        full+=e["bytes"]
        stream_parts+=e.get("hashed_parts",e["parts"])
        stream_calls+=1
    if fork:
        need(sorted(fork_seen)==["CURRENT_MC1","PREFIT_MC1"] and
             art["prefit_MC1"]["bytes"]==fork[0]["prefit_bytes"] and
             art["current_MC1"]["bytes"]==fork[0]["current_bytes"],"fork inventory")
    calls+=stream_calls-int(bool(fork))
    h=p["model"].get("hash.bytes",{})
    need(h.get("accepted_units",0)==total and h.get("accepted_calls",0)==calls,
         "exact hash byte/call inventory")
    stream=p["model"].get("e21.stream",{})
    need(stream.get("accepted_units",0)==stream_parts and
         stream.get("accepted_calls",0)==stream_calls-int(bool(fork)),"stream part inventory")
    return {"actual_hash_bytes":total,"canonical_hash_payload_bytes":full,
            "shared_prefix_bytes":shared,"hash_calls":calls}


def replay(phases,spec,limit,expected,complete):
    need(type(phases) is list and bool(phases) and
         tuple(p["phase"] for p in phases)==tuple(expected[:len(phases)]) and
         all(p["status"]=="OK" for p in phases[:-1]),"phase sequence")
    need(complete==(len(phases)==len(expected) and phases[-1]["status"]=="OK"),"phase terminal")
    total=Counter()
    families=Counter()
    labels=Counter()
    used=Counter()
    hashes=Counter()
    peak=retained=work=denials=0
    for p in phases:
        admitted=Counter()
        denied_model=Counter()
        for label,x in p["model"].items():
            t=spec["model"][label]
            ac,au,tc,tu,fail=(x[k] for k in ("accepted_calls","accepted_units",
                                              "attempted_calls","attempted_units","failed_after_admission"))
            need(all(natural(v) for v in (ac,au,tc,tu,fail)) and ac<=tc and au<=tu and fail<=ac,
                 "model call domain")
            a=charged(t,ac,au)
            admitted.update(a)
            denied_model.update(charged(t,tc-ac,tu-au))
            v=cost(a)
            labels[label]+=v
            used[label]+=ac
            families[FAMILY.get(label,"OTHER_MODELED")]+=v
        legacy=counts(p["legacy_counts"])
        c=counts(p["counts"])
        need(admitted==counts(p["model_counts"]) and admitted+legacy==c,"model/primitive partition")
        denied=Counter()
        modeled=Counter()
        w=cost(c)
        need(w==p["observed_work"],"phase work")
        for r in p["denials"]:
            dd=counts(r["counts"],True)
            request=cost(dd)
            need(r["origin"] in ("model","legacy") and r["requested_work"]==request and
                 r["work_before"]==work+w and work+w<=limit<work+w+request,
                 "denied reservation prefix")
            denied.update(dd)
            if r["origin"]=="model":
                modeled.update(dd)
            denials+=1
        need(denied==counts(p["denied_counts"]) and denied_model==modeled,"denied partition")
        need(not p["cache_events"] and all(p[k]==0 for k in ("cache_bytes_before","cache_bytes_after",
             "cache_entries_before","cache_entries_after")),"no hidden legacy cache")
        need(p["scratch_highwater_before"]==peak and peak<=p["scratch_highwater_after"]<=SCRATCH and
             p["retained_before"]==retained and retained<=p["retained_after"]<=p["scratch_highwater_after"] and
             all(x>SCRATCH for x in p["scratch_denials"]),"logical scratch chain")
        peak=p["scratch_highwater_after"]
        retained=p["retained_after"]
        need(p["scratch_max_requested"]<=peak or bool(p["scratch_denials"]),"scratch requests")
        hashes.update(bind_hashes(p))
        families["LEGACY_DECLARED"]+=cost(legacy)
        total.update(c)
        work+=w
    need(work<=limit and cost(total)==work and sum(families.values())==work,"work total")
    return {"work":work,"counts":dict(total),"scratch":peak,"families":dict(families),
            "label_work":dict(labels),"accepted_calls":dict(used),"hashes":dict(hashes),
            "denials":denials,"phases":len(phases)}


def commit_schedule(spec,bytes_,fragments):
    """Reconstruct exact declared schedule, not an algorithm-independent lower bound."""
    need(type(bytes_) is int and 0<bytes_<=CAP and type(fragments) is int and 2<fragments<=96,
         "commit domain")
    calls=(("up.pack",1),("e25.closure_check",fragments),("e24.fragments",fragments),
           ("e21.compose",bytes_),("emit.bytes",bytes_),("hash.bytes",bytes_),("e21.event",1))
    phases={label:cost(charged(spec["model"][label],1,units)) for label,units in calls}
    phases["phase_entry"]=COST["operation_attempt"]
    phases["final_persistent_write"]=bytes_*COST["write_byte"]
    return {"state_bytes":bytes_,"fragments":fragments,"commit_work":sum(phases.values()),
            "components":phases}


def predicted_full(row,spec):
    ps=row["receipt"]["phases"]
    need(ps[-1]["phase"]=="COMMIT" and all(p["status"]=="OK" for p in ps[:-1]),"final-cut prefix")
    sc=[e for p in ps[:-1] for e in p["stream_events"] if e["kind"]=="SC1_LAYER"]
    need(len(sc)==1,"one SC1 commitment")
    # UP1 wraps SC1 as ["UP1",<SC1>] = 8 fixed additional bytes;
    # materialization uses two extra fragments (prefix and closing bracket).
    n=sc[0]["bytes"]+8
    fragments=sc[0]["parts"]+2
    commit=commit_schedule(spec,n,fragments)
    before=sum(p["observed_work"] for p in ps[:-1])
    return {"precommit_work":before,**commit,"predicted_full_work":before+commit["commit_work"]}


def verify_archive(root,artifact):
    spec,pins=load_spec(root)
    rows=read_source(root,artifact)
    refs=read_reference(root)
    need(set(rows)==set(refs),"reference identity inventory")
    lives={k[0] for k in rows}
    need(len(lives)==64 and set(rows)=={(l,a,c) for l in lives
         for a in ("M0","M1","M2","M3","M4") for c in range(13)},"fixed public matrix")
    total=Counter(); labels=Counter(); calls=Counter(); hashes=Counter()
    denials=Counter()
    phase_count=accepted_work=complete_chains=0
    predictions=[]
    for life in sorted(lives):
        for arm in ("M0","M1","M2","M3","M4"):
            prev=None
            for cycle in range(13):
                k=(life,arm,cycle); row=rows[k]; r=row["receipt"]; ref=refs[k]
                ready=row["status"]=="READY"
                need(row["status"] in ("READY","HOLD") and row["chain_attempted"] is True and
                     row["chain_ready"] is ready and r["profile"]=="UP1-E26-closure-v1" and
                     r["observed_work_limit"]==WORK and r["capacity"]==CAP,"operational scope")
                need(not any(r[k] for k in ("prior_is_current_on_hold","full_accounting_verified",
                     "resource_conformance","policy_consumption","allocation_executed",
                     "recovery_executed","comparative_execution_allowed","source_bytes","source_attempts")),
                     "operational boundary")
                a=replay(r["phases"],spec,WORK,INIT if cycle==0 else STEP,ready)
                need(a["work"]==r["observed_work"] and counts(a["counts"])==counts(r["observed_counts"]) and
                     a["scratch"]==r["observed_scratch_highwater"],"receipt total")
                need(ref["status"]=="READY" and row["reference_sha256"]==ref["state_sha256"],"E1 state pin")
                if cycle:
                    need(prev is not None and r["prior_bytes"]==prev["bytes"] and
                         r["phases"][0]["artifacts"]["prior_UP1"]==prev,"actual chain prior binding")
                else:
                    need(r["prior_bytes"] is None,"initial prior")
                predicted=predicted_full(row,spec)
                final=r["phases"][-1]
                if ready:
                    need(row["reason"] is None and a["denials"]==0 and
                         r["accepted_sha256"]==ref["state_sha256"] and
                         r["plan_sha256"]==ref["receipt"]["plan_sha256"] and
                         r["accepted_bytes"]==predicted["state_bytes"] and
                         predicted["commit_work"]==final["observed_work"] and
                         predicted["predicted_full_work"]==a["work"],"accepted closure")
                    prev={"bytes":r["accepted_bytes"],"sha256":r["accepted_sha256"]}
                    need(final["artifacts"]["candidate_UP1"]==prev and
                         final["legacy_counts"]["write_byte"]==prev["bytes"],"accepted write binding")
                    accepted_work+=a["work"]
                else:
                    need(cycle==12 and row["reason"]=="WORK_BUDGET" and a["denials"]==1 and
                         r["accepted_bytes"]==0 and r["accepted_sha256"] is None and r["plan_sha256"] is None and
                         final["status"]=="FAILED" and predicted["predicted_full_work"]>WORK,
                         "atomic residual HOLD")
                    deny=final["denials"][0]
                    denials[deny["origin"]]+=1
                    # Reconstruct the one denied operation from the declared
                    # delta and terminal attempted model entries, not a guess.
                    pending=[k for k,v in final["model"].items() if v["attempted_calls"]>v["accepted_calls"]]
                    label=pending[0] if deny["origin"]=="model" and len(pending)==1 else "FINAL_PERSISTENT_WRITE"
                    need((deny["origin"]=="legacy" and not pending and
                          deny["counts"]=={"write_byte":predicted["state_bytes"]}) or
                         (deny["origin"]=="model" and len(pending)==1 and label in ("hash.bytes","e21.compose")),
                         "residual denial identity")
                    predictions.append({"life":life,"arm":arm,"cycle":cycle,**predicted,
                                        "observed_work":a["work"],"denied_operation":label,
                                        "denied_work":deny["requested_work"],
                                        "remaining_work":predicted["predicted_full_work"]-a["work"],
                                        "excess":predicted["predicted_full_work"]-WORK})
                    prev=None
                total.update(a["families"]);labels.update(a["label_work"]);calls.update(a["accepted_calls"])
                hashes.update(a["hashes"]);phase_count+=a["phases"]
            complete_chains+=int(prev is not None)
    need(len(predictions)==8 and complete_chains==312 and phase_count==32320 and
         accepted_work==153238799,"retained acceptance inventory")
    return {"profile":"E27-stdlib-accounting-replay-v1","rows":len(rows),"phases":phase_count,
            "ready":4152,"holds":8,"complete_chains":complete_chains,
            "accepted_work":accepted_work,"all_observed_work":sum(total.values()),
            "families":dict(total),"label_work":dict(labels),"accepted_calls":dict(calls),
            "hash_inventory":dict(hashes),"denials_by_origin":dict(denials),
            "tariff_labels":len(spec["model"]),"used_labels":sum(v>0 for v in calls.values()),
            "unused_labels":sorted(k for k in spec["model"] if calls[k]==0),
            "historical_tariff_pins":pins,"residual_predictions":predictions,
            "independent_implementation":True,"independent_human_review":False,
            "full_accounting_verified":False,"physical_resource_equivalence":False}
