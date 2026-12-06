"""Independent arithmetic, exact archived-prefix and reference replay audit."""
from __future__ import annotations
from collections import Counter, defaultdict
from copy import deepcopy
import gzip
import hashlib
import json
import statistics
from pathlib import Path
from . import mem_chr_01d5b4c4e27_ledger as ledger
import gc, platform, sys, time, tracemalloc

from . import mem_chr_01d5a as protocol
from . import mem_chr_01d5b4c4e1 as reference
from . import mem_chr_01d5b4c4e26_closure_audit as prev
from . import mem_chr_01d5b4c4e27 as candidate
from . import mem_chr_01d5b4b as cal
from . import mem_chr_01d5b4a2_audit as baseline
from .mem_chr_01d5b3_ipc import wire
from .mem_chr_01d5b4c4e27_observer import OP_LIMIT, DIAG_LIMIT, SCRATCH_LIMIT, CAPACITY, ANCHORS

need=prev.need
ROOT="research/mem_chr_01d5/phase-metering/"
PIN="nine-life-closure/closure/v1/"
PHASES=reference.PHASES_STEP


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_source(root,artifact):
    manifest=json.loads((root/(ROOT+PIN+"retention.json")).read_text())
    summary=(artifact/"summary.json").read_bytes()
    packed=(artifact/"rows.json.gz").read_bytes()
    need(len(summary)==manifest["summary_bytes"] and sha(summary)==manifest["summary_sha256"] and
         summary==(root/(ROOT+PIN+"summary.json")).read_bytes(),"archived summary pin")
    need(len(packed)==manifest["detail_gzip_bytes"] and sha(packed)==manifest["detail_gzip_sha256"],
         "archived gzip pin")
    raw=gzip.decompress(packed)
    need(len(raw)==manifest["detail_raw_bytes"] and sha(raw)==manifest["detail_raw_sha256"],
         "archived raw pin")
    rows=json.loads(raw)
    index={(r["life"],r["arm"],r["cycle"]):r for r in rows}
    need(len(rows)==len(index)==4160,"archive unique inventory")
    del raw,rows
    return index


def selection(r):
    if r["status"]=="HOLD":
        need(r["reason"]=="WORK_BUDGET" and r["arm"] in ("M2","M4") and r["cycle"]==12,
             "unexpected original HOLD")
        return "ORIGINAL_WORK_HOLD"
    need(r["status"]=="READY","archived status")
    if r["cycle"]==12 and r["arm"] in ("M2","M4"):
        return "REFLECTIVE_READY_C12"
    if r["cycle"]==12 and r["arm"]=="M3":
        return "ACTIVE_CONTROL_C12"
    return None


def normalize(row):
    """Compare pre-denial prefix, not exception-unwinding counters."""
    a=deepcopy(row)
    for k in ("status","denials","denied_counts"):
        a.pop(k,None)
    for x in a["model"].values():
        x.pop("failed_after_admission",None)
    return a


def verify_prefix(r,original):
    rows=r["phases"]
    old=original["receipt"]
    crossing=r["first_operational_crossing"]
    if original["status"]=="READY":
        need(r["status"]=="OBSERVED" and crossing is None and
             rows==old["phases"] and r["observed_work"]==old["observed_work"],
             "READY control replay mismatch")
        return
    need(original["reason"]=="WORK_BUDGET" and crossing is not None,
         "original crossing absent")
    n=len(old["phases"])-1
    terminal=old["phases"][n]
    need(len(rows)>n and rows[:n]==old["phases"][:n] and
         terminal["phase"]==crossing["phase"] and terminal["status"]=="FAILED" and
         terminal["denials"]==[crossing["denial"]] and
         old["observed_work"]==crossing["denial"]["work_before"] and
         normalize(terminal)==normalize(crossing["prefix"]),
         "archived first denial/prefix mismatch")


def verify(r,spec,original=None,expected=None):
    costs=spec["primitive_cost"]
    need(costs==protocol.WORK_COST,"primitive schedule")
    rows=r["phases"]
    need(r["profile"]=="E27-observation-v1" and r["status"] in
         ("OBSERVED","CENSORED","FAULT") and
         r["operational_work_limit"]==OP_LIMIT and
         OP_LIMIT<=r["diagnostic_work_limit"]<=DIAG_LIMIT and
         r["diagnostic_scratch_limit"]==SCRATCH_LIMIT and r["capacity"]==CAPACITY,
         "diagnostic contract")
    need(not any(r[k] for k in ("accepted_state","chain_continuation","policy_consumption",
         "allocation_executed","recovery_executed","source_attempts","source_bytes",
         "resource_conformance","full_accounting_verified","comparative_execution_allowed")),
         "diagnostic boundary")
    need(bool(rows) and [p["phase"] for p in rows]==list(PHASES[:len(rows)]) and
         all(p["status"]=="OK" for p in rows[:-1]),"phase prefix")
    completed=len(rows)==len(PHASES) and rows[-1]["status"]=="OK"
    need(completed==(r["status"]=="OBSERVED"),"terminal phase")
    need(set(r["groups"])<={p["phase"] for p in rows},"group phase")
    total=dict.fromkeys(costs,0)
    work=peak=retained=0
    for p in rows:
        model=dict.fromkeys(costs,0)
        denied_model=dict.fromkeys(costs,0)
        for label,x in p["model"].items():
            t=spec["model"][label]
            ac,au=x["accepted_calls"],x["accepted_units"]
            tc,tu=x["attempted_calls"],x["attempted_units"]
            need(0<=ac<=tc and 0<=au<=tu and 0<=x["failed_after_admission"]<=ac,
                 "model attempts")
            for target,c,u in ((model,ac,au),(denied_model,tc-ac,tu-au)):
                target["scalar_operation"]+=c*t["fixed_scalar"]+u*t["unit_scalar"]
                target["read_byte"]+=u*t["unit_read"]
                target["write_byte"]+=u*t["unit_write"]
        need(model==p["model_counts"] and
             all(p["counts"][k]==model[k]+p["legacy_counts"][k] for k in costs),
             "primitive partition")
        denied=dict.fromkeys(costs,0)
        denied_modeled=dict.fromkeys(costs,0)
        for d in p["denials"]:
            delta=sum(costs[k]*v for k,v in d["counts"].items())
            need(delta==d["requested_work"] and d["work_before"]+delta>
                 r["diagnostic_work_limit"],"diagnostic denial")
            for k,v in d["counts"].items():
                denied[k]+=v
                if d["origin"]=="model":
                    denied_modeled[k]+=v
        need(denied==p["denied_counts"] and denied_model==denied_modeled,
             "denied partition")
        groups=r["groups"].get(p["phase"],{})
        need(set(groups)<=set(ANCHORS.values())|{"PHASE_OTHER"},"unknown group")
        subtotal=dict.fromkeys(costs,0)
        group_work=0
        for g,b in groups.items():
            need(type(b["charges"]) is int and b["charges"]>0 and
                 set(b["counts"])==set(costs) and
                 all(type(v) is int and v>=0 for v in b["counts"].values()),
                 "group domain")
            n=sum(costs[k]*v for k,v in b["counts"].items())
            need(n==b["work"],"group arithmetic")
            group_work+=n
            for k in costs:
                subtotal[k]+=b["counts"][k]
        w=sum(costs[k]*v for k,v in p["counts"].items())
        need(subtotal==p["counts"] and group_work==w==p["observed_work"],
             "exclusive cost group reconciliation")
        for k in costs:
            total[k]+=p["counts"][k]
        work+=w
        need(p["scratch_highwater_before"]==peak and
             peak<=p["scratch_highwater_after"]<=SCRATCH_LIMIT and
             p["retained_before"]==retained and p["retained_after"]>=retained and
             all(x>SCRATCH_LIMIT for x in p["scratch_denials"]),"scratch chain")
        peak=p["scratch_highwater_after"]
        retained=p["retained_after"]
    need(total==r["counts"] and work==r["observed_work"]<=r["diagnostic_work_limit"] and
         peak==r["scratch_highwater"],"diagnostic total")
    cross=r["first_operational_crossing"]
    if cross is not None:
        d=cross["denial"]
        need(d["work_before"]<=OP_LIMIT<d["work_before"]+d["requested_work"] and
             d["requested_work"]==sum(costs[k]*v for k,v in d["counts"].items()),
             "operational crossing")
    if completed:
        h=r["hypothetical"]
        need(r["reason"] is None and r["full_work"]==work and
             r["excess_work"]==max(0,work-OP_LIMIT) and (cross is not None)==(work>OP_LIMIT)
             and h["state_bytes"]<=CAPACITY and
             rows[-1]["artifacts"]["candidate_UP1"]=={"bytes":h["state_bytes"],
                                                       "sha256":h["state_sha256"]} and
             rows[-2]["artifacts"]["NC1"]["sha256"]==h["plan_sha256"],
             "non-accepting commit binding")
        if expected is not None:
            need(h==expected,"hypothetical reference mismatch")
    else:
        need(r["hypothetical"] is None and r["full_work"] is None and
             r["excess_work"] is None and r["reason"] is not None,"censored no-state")
    if original is not None:
        verify_prefix(r,original)


def describe(values):
    if not values:
        return None
    v=sorted(values)
    rank=lambda q:v[max(0,(len(v)*q+99)//100-1)]
    return {"n":len(v),"min":v[0],"median":statistics.median(v),
            "p90":rank(90),"p95":rank(95),"max":v[-1],
            "mean":round(sum(v)/len(v),2)}


def summarize(rows):
    observed=[x for x in rows if x["observation"]["status"]=="OBSERVED"]
    phase=defaultdict(list)
    groups=Counter()
    labels=Counter()
    for x in observed:
        r=x["observation"]
        for p in r["phases"]:
            phase[p["phase"]].append(p["observed_work"])
            for name,b in r["groups"].get(p["phase"],{}).items():
                groups[p["phase"]+"/"+name]+=b["work"]
            for name,stat in p["model"].items():
                # Label counts and cost totals remain descriptive; tariff
                # sums are independently checked in verify.
                labels[p["phase"]+"/"+name]+=stat["accepted_calls"]
    return {"rows":len(rows),"observed":len(observed),
         "censored":dict(Counter(x["observation"]["reason"] for x in rows if
                            x["observation"]["status"]!="OBSERVED")),
         "full_work":describe([x["observation"]["full_work"] for x in observed]),
         "excess_work":describe([x["observation"]["excess_work"] for x in observed]),
         "work_after_archived_stop":describe([x["observation"]["full_work"]-x["original_work"]
             for x in observed if x["cohort"]=="ORIGINAL_WORK_HOLD"]),
         "scratch_highwater":describe([x["observation"]["scratch_highwater"] for x in rows]),
         "phase_work_completed_only":{k:describe(v) for k,v in phase.items()},
         "exclusive_group_work_completed_only":dict(groups),
         "model_calls_completed_only":dict(labels),
         "first_crossing_groups":dict(Counter(x["observation"]["first_operational_crossing"]["group"]
             for x in rows if x["observation"]["first_operational_crossing"] is not None))}


def same_plain(plain,observed):
    need(plain["status"]=="OBSERVED" and plain["phases"]==observed["phases"] and
         plain["hypothetical"]==observed["hypothetical"] and
         plain["counts"]==observed["counts"] and plain["full_work"]==observed["full_work"] and
         plain["scratch_highwater"]==observed["scratch_highwater"] and
         not plain["accepted_state"] and not plain["chain_continuation"],
         "plain diagnostic path divergence")


def profile_case(prior,packet,observed):
    """Exploratory same-runner measurement; observer outside policy work.

    Exact non-accepting result on every repetition. Warm once, collect five
    CPU/wall observations with no tracemalloc or stack attribution. Trace
    Python allocations in one separate run; not RSS, not heap bound.
    """
    same_plain(candidate.observe_plain(prior,packet).report,observed)
    cpu=[];wall=[]
    for _ in range(5):
        gc.collect()
        t=time.perf_counter_ns(); c=time.process_time_ns()
        plain=candidate.observe_plain(prior,packet).report
        cpu.append(time.process_time_ns()-c);wall.append(time.perf_counter_ns()-t)
        same_plain(plain,observed)
        del plain
    gc.collect()
    tracemalloc.start()
    try:
        plain=candidate.observe_plain(prior,packet).report
        _,peak=tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    same_plain(plain,observed)
    del plain
    # One separate full-attribution timing; cannot be used to charge policy
    # or derive a reliable overhead factor from one observation.
    gc.collect()
    t=time.perf_counter_ns(); c=time.process_time_ns()
    full=candidate.observe(prior,packet).report
    observer_cpu=time.process_time_ns()-c;observer_wall=time.perf_counter_ns()-t
    need(full==observed,"attribution replay")
    return {"cpu_ns":cpu,"wall_ns":wall,"median_cpu_ns":statistics.median(cpu),
            "median_wall_ns":statistics.median(wall),"python_traced_peak_bytes":peak,
            "observer_cpu_ns_single":observer_cpu,"observer_wall_ns_single":observer_wall,
            "repetitions":5,"accepted_state":False}


def summarize_runtime(rows):
    import os
    from math import sqrt
    def corr(x,y):
        mx=statistics.mean(x);my=statistics.mean(y)
        a=sum((v-mx)*(w-my) for v,w in zip(x,y))
        b=sqrt(sum((v-mx)**2 for v in x)*sum((w-my)**2 for w in y))
        return a/b if b else None
    def group(rs):
        return {"rows":len(rs),"median_cpu_ns":describe([r["runtime_observation"]["median_cpu_ns"] for r in rs]),
                "median_wall_ns":describe([r["runtime_observation"]["median_wall_ns"] for r in rs]),
                "python_traced_peak_bytes":describe([r["runtime_observation"]["python_traced_peak_bytes"] for r in rs]),
                "median_ns_per_modeled_unit":describe([r["runtime_observation"]["median_cpu_ns"]/
                                                         r["observation"]["full_work"] for r in rs]),
                "pearson_work_cpu_descriptive":corr([r["observation"]["full_work"] for r in rs],
                                      [r["runtime_observation"]["median_cpu_ns"] for r in rs]),
                "observer_cpu_ratio_single":describe([r["runtime_observation"]["observer_cpu_ns_single"]/
                                                r["runtime_observation"]["median_cpu_ns"] for r in rs])}
    cpu="unknown"
    path=Path("/proc/cpuinfo")
    if path.exists():
        for line in path.read_text().splitlines():
            if line.startswith("model name"):
                cpu=line.split(":",1)[1].strip()
                break
    return {"environment":{"python":sys.version.split()[0],"implementation":platform.python_implementation(),
             "platform":platform.platform(),"machine":platform.machine(),"cpu_model":cpu,
             "visible_cpu_count":os.cpu_count(),"runner_only":True},
            "total":group(rows),
            "by_cohort":{k:group([r for r in rows if r["cohort"]==k])
                         for k in sorted({r["cohort"] for r in rows})},
            "measurements_per_row":5,"tracemalloc_separate":True,"full_observer_timing_single":True,
            "fresh_process_per_sample":False,"isolated_worker_certified":False,
            "robot_measured":False,"calibration_validated":False,"no_cpu_budget_inference":True}


def analyze(root,artifact):
    spec,_=ledger.load_spec(root)
    independent=ledger.verify_archive(root,artifact)
    predictions={(x['life'],x['arm'],x['cycle']):x for x in independent['residual_predictions']}
    manifest=json.loads((root/(ROOT+"accounting-review/protocol-v1.json")).read_text())
    archived=read_source(root,artifact)
    e1=prev.previous.archived_reference(root)
    need(set(archived)==set(e1),"source/E1 inventory correspondence")
    for k,r in archived.items():
        expected=e1[k]
        rr=r["receipt"]
        need(r["reference_sha256"]==expected["state_sha256"] and expected["status"]=="READY",
             "archived E1 binding")
        if r["status"]=="READY":
            need(rr["accepted_sha256"]==expected["state_sha256"] and
                 rr["plan_sha256"]==expected["receipt"]["plan_sha256"],
                 "archived READY binding")
        else:
            need(rr["accepted_bytes"]==0 and rr["accepted_sha256"] is None and
                 rr["plan_sha256"] is None,"archived HOLD atomicity")
    need(all(r["chain_attempted"] for r in archived.values()),"actual E26 chain inventory")
    pinned=json.loads((root/(ROOT+"nine-life-closure/closure/residual-four-life.json")).read_text())
    holds={(x["life"],x["arm"],x["cycle"]):x for x in pinned["rows"]}
    actual={k for k,r in archived.items() if r["status"]=="HOLD"}
    need(set(holds)==actual and len(holds)==8,"frozen residual identities")
    for k,x in holds.items():
        r=archived[k]
        need(r["reason"]=="WORK_BUDGET" and r["chain_attempted"] and
             r["receipt"]["observed_work"]==x["observed_work"] and
             r["receipt"]["phases"][-1]["phase"]==x["stop_phase"],"frozen stop")
    paired={k[0] for k in holds}
    need(len(paired)==4 and all((life,a,12) in holds for life in paired for a in ("M2","M4")),
         "paired residual inventory")
    selected={k:"ORIGINAL_WORK_HOLD" for k in holds}
    for life in paired:
        k=(life,"M3",12)
        need(archived[k]["status"]=="READY","matched control")
        selected[k]="ACTIVE_CONTROL_C12"
    cohorts=Counter(selected.values())
    need(cohorts=={"ORIGINAL_WORK_HOLD":8,"ACTIVE_CONTROL_C12":4} and len(selected)==12,
         "frozen diagnostic inventory")
    lives=cal.read_dev(root)
    need({(public["life"],arm,c) for public,_ in lives for arm in protocol.ARMS for c in range(13)}
         ==set(archived),"public inventory")
    rows=[]
    for public,stratum in lives:
        if public["life"] not in paired:
            continue
        for arm in ("M2","M3","M4"):
            life=public["life"]
            old=reference.initialize(arm,wire(baseline.header(public)))
            need(old.status=="READY" and old.receipt["accepted_sha256"]==e1[(life,arm,0)]["state_sha256"],
                 "reference initialization")
            prior=old.state
            for c in range(1,13):
                k=(life,arm,c)
                packet=wire(public["packets"][c-1])
                old=reference.step(prior,packet)
                expected=e1[k]
                need(old.status=="READY" and
                     old.receipt["accepted_sha256"]==expected["state_sha256"] and
                     old.receipt["plan_sha256"]==expected["receipt"]["plan_sha256"],
                     "retained E1 reference replay")
                if k in selected:
                    orig=archived[k]
                    obs=candidate.observe(prior,packet).report
                    binding={"state_bytes":len(old.state),
                             "state_sha256":old.receipt["accepted_sha256"],
                             "plan_sha256":old.receipt["plan_sha256"]}
                    verify(obs,spec,orig,binding)
                    a=ledger.replay(obs["phases"],spec,DIAG_LIMIT,PHASES,obs["status"]=="OBSERVED")
                    need(obs["status"]=="OBSERVED" and a["work"]==obs["full_work"] and
                         a["scratch"]==obs["scratch_highwater"],"independent diagnostic ledger")
                    prediction=ledger.predicted_full(orig,spec)
                    need(prediction["predicted_full_work"]==obs["full_work"] and
                         prediction["commit_work"]==obs["phases"][-1]["observed_work"] and
                         prediction["state_bytes"]==binding["state_bytes"],
                         "independent COMMIT schedule reconciliation")
                    if k in predictions:
                        need(predictions[k]["predicted_full_work"]==obs["full_work"],"residual forecast")
                    timing=profile_case(prior,packet,obs)
                    rows.append({"life":life,"arm":arm,"cycle":c,"stratum":stratum,
                        "cohort":selected.pop(k),"original_status":orig["status"],
                        "original_work":orig["receipt"]["observed_work"],
                        "original_first_chain_hold":orig["status"]=="HOLD" and orig["chain_attempted"],
                        "original_hold_phase":orig["receipt"]["phases"][-1]["phase"] if
                             orig["status"]=="HOLD" else None,
                        "reference":binding,"prefix_reconciled":True,"observation":obs,
                        "independent_replay":a,"commit_prediction":prediction,"runtime_observation":timing})
                # Never consume a diagnostic result; reference bytes only.
                prior=old.state
    need(not selected and len(rows)==12 and len({(x["life"],x["arm"],x["cycle"]) for x in rows})==12,
         "diagnostic inventory")
    holds=[x for x in rows if x["cohort"]=="ORIGINAL_WORK_HOLD"]
    summary={"profile":"E27-four-life-diagnostic-v1","source_rows_verified":4160,
        "diagnostic_rows":len(rows),"archived_prefix_reconciled":len(rows),
        "source_execution_head":manifest["selected_execution_head"],
        "limits":{"operational_work":OP_LIMIT,"diagnostic_work":DIAG_LIMIT,
                  "diagnostic_scratch":SCRATCH_LIMIT,"capacity":CAPACITY},
        "independent_archive_replay":independent,
        "runtime_observation":summarize_runtime(rows),
        "total":summarize(rows),"by_cohort":{k:summarize([x for x in rows if x["cohort"]==k])
                                            for k in cohorts},
        "hold_by_cycle":{str(c):summarize([x for x in holds if x["cycle"]==c])
                         for c in sorted({x["cycle"] for x in holds})},
        "first_chain_hold":summarize([x for x in holds if x["original_first_chain_hold"]]),
        "by_original_hold_phase":{p:summarize([x for x in holds if x["original_hold_phase"]==p])
                                 for p in ("PLAN","COMMIT")},
        "worst_full":max(({"life":x["life"],"arm":x["arm"],"cycle":x["cycle"],
                          "full_work":x["observation"]["full_work"],
                          "phase_work":{p["phase"]:p["observed_work"] for p in x["observation"]["phases"]}}
                         for x in holds if x["observation"]["status"]=="OBSERVED"),
                         key=lambda x:x["full_work"],default=None),
        "unexpected_faults":sum(x["observation"]["status"]=="FAULT" for x in rows),
        "hypothetical_hash_matches":sum(x["observation"]["status"]=="OBSERVED" for x in rows),
        "accepted_candidate_states":0,"chain_continuations":0,"operational_budget_changed":False,
        "knowledge_scores_computed":False,"evaluation_cohort_generated":False,
        "full_accounting_verified":False,"resource_conformance":False,
        "comparative_execution_allowed":False}
    return summary,rows
