"""Public development feasibility audit. Never supplies future queries to agents."""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
from time import perf_counter_ns

from rgd_memory.research import mem_chr_01d5b4a2_audit as audit
from rgd_memory.research import mem_chr_01d5b1 as gen
from rgd_memory.research import mem_chr_01d5b4a2_isolation as iso
from rgd_memory.research.mem_chr_01d5b3_ipc import strict,wire

ROOT=Path(__file__).resolve().parents[1]


def micros(value):
    return round(value*1000000)


def measure(request):
    """Fresh trusted measurement parent, exactly one isolated worker child."""
    if sys.platform!="linux":
        raise RuntimeError("Linux rusage required")
    before=resource.getrusage(resource.RUSAGE_CHILDREN)
    if before.ru_utime or before.ru_stime or before.ru_maxrss:
        raise RuntimeError("measurement parent already used a child")
    own0=resource.getrusage(resource.RUSAGE_SELF)
    t0=perf_counter_ns()
    report={}
    try:
        if request["mode"]=="init":
            raw,info=iso.initialize(request["arm"],request["header"],request["cap"])
            report={"status":"READY","state":raw.decode("ascii"),"receipt":info["receipt"],
                    "reason":None,"source":[],"worker_pid":info["worker_pid"]}
        else:
            lock,info=iso.advance(request["prior"].encode("ascii"),request["header"],request["arm"],
                                  tuple(request["packets"]),request["cap"],
                                  frozenset(request.get("mandatory",[])))
            if lock is None:
                r=info["result"]
                report={"status":"HOLD","state":None,"receipt":r["receipt"],"reason":r["reason"],
                        "source":info["source"],"worker_pid":info["worker_pid"]}
            else:
                report={"status":"READY","state":lock.raw.decode("ascii"),"receipt":info["receipt"],
                        "reason":info.get("reason"),"source":info["source"],"worker_pid":info["worker_pid"]}
    except Exception as exc:
        report={"status":"ERROR","reason":type(exc).__name__+":"+str(exc)[:240]}
    child=resource.getrusage(resource.RUSAGE_CHILDREN)
    own1=resource.getrusage(resource.RUSAGE_SELF)
    report["metrics"]={"worker_usage_observed":child.ru_maxrss>0,
                       "worker_user_us":micros(child.ru_utime),
                       "worker_system_us":micros(child.ru_stime),
                       "worker_peak_rss_kib":child.ru_maxrss,
                       "parent_user_us":micros(own1.ru_utime-own0.ru_utime),
                       "parent_system_us":micros(own1.ru_stime-own0.ru_stime),
                       "supervised_wall_ns":perf_counter_ns()-t0}
    return report


def measured_call(request):
    # This process is trusted evaluator instrumentation, not the policy worker.
    try:
        p=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--measure"],
                         input=wire(request),stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                         timeout=30,check=False)
        if p.returncode!=0:
            return {"status":"ERROR","reason":"measurement_parent_exit_"+str(p.returncode)}
        return strict(p.stdout)
    except (subprocess.TimeoutExpired,ValueError) as exc:
        return {"status":"ERROR","reason":type(exc).__name__}


def trace_call(request):
    try:
        return audit.ChargeTrace().execute(request)
    except Exception as exc:
        return {"status":"ERROR","reason":type(exc).__name__+":"+str(exc)[:240]}


def inspect_step(request):
    measured=measured_call(request)
    traced=trace_call(request)
    verdict=audit.combine(request,measured,traced)
    # Store every raw observation; no knowledge-quality answers.
    return verdict,measured,traced


def run(output):
    output.mkdir(parents=False,exist_ok=False)
    census=audit.census(ROOT)
    rows=[]
    raw=[]
    for slot,kind in audit.SLOTS:
        public,_=gen.build_development_life(slot,gen.KINDS[0],kind)
        h=audit.header(public)
        packets=public["packets"]
        for cap in audit.CAPS:
            for arm in audit.ARMS:
                prior=None
                stopped=False
                for cycle in range(7):
                    key={"slot":slot,"dependency_regime":kind,"arm":arm,"cap":cap,"cycle":cycle}
                    if stopped:
                        rows.append({**key,"status":"NOT_EXECUTED_AFTER_HOLD"})
                        continue
                    request={"mode":"init" if cycle==0 else "step","arm":arm,"header":h,"cap":cap}
                    if cycle:
                        request.update(prior=prior,packets=packets[:cycle],mandatory=[])
                    verdict,measured,traced=inspect_step(request)
                    min_bytes=(len(wire(audit.structural_state(h,packets[:cycle],"empty")))
                               if cycle else (len(measured["state"].encode("ascii")) if measured.get("state") else None))
                    row={**key,**verdict,"minimum_envelope_bytes":min_bytes,
                         "receipt":measured.get("receipt"),"metrics":measured.get("metrics"),
                         "trace_opcodes":traced.get("trace",{}).get("opcode_dispatches"),
                         "rejected_charge_calls":traced.get("trace",{}).get("rejected_charge_calls")}
                    rows.append(row)
                    raw.append({"identity":key,"measured":measured,"traced":traced,"verdict":verdict})
                    if verdict["status"]=="READY":
                        prior=measured["state"]
                    else:
                        stopped=True
    # Deliberately impossible mandatory envelope; must fail closed.
    public,_=gen.build_development_life(0,gen.KINDS[0],gen.protocol.ROOTS[0])
    h=audit.header(public)
    initial=measured_call({"mode":"init","arm":"M1","header":h,"cap":8192})
    if initial["status"]!="READY":
        raise RuntimeError("negative-control initialization failed")
    cap=len(initial["state"].encode("ascii"))
    first=public["packets"][0]
    control={"mode":"step","arm":"M1","header":h,"cap":cap,"prior":initial["state"],
             "packets":[first],"mandatory":[first["new_factors"][0]["ref"]]}
    verdict,measured,traced=inspect_step(control)
    if verdict["status"]!="HOLD" or measured.get("state") is not None:
        raise RuntimeError("mandatory negative control failed")
    counts={}
    for row in rows:
        counts[row["status"]]=counts.get(row["status"],0)+1
    # Matched baseline inventory, no outcome-based selection of cases.
    base_summary=strict((ROOT/"research/mem_chr_01d5/resource-audit/runs/47128364923-1/summary.json").read_bytes().rstrip(b"\n"))
    diagnostics=[]
    # Resource-only retrieval stress, fixed local absence from each public
    # prefix; known predicates only, no held-out labels or quality scores.
    for slot,kind in audit.SLOTS:
        public,_=gen.build_development_life(slot,gen.KINDS[0],kind)
        h=audit.header(public)
        ps=tuple(public["packets"][:5])
        for cap in (1024,2048):
            # Construct an evaluator-audited empty local frame, no policy result
            # or access to the evaluator during worker execution.
            state=audit.structural_state(h,ps,"empty")
            raw_state=wire(state)
            from rgd_memory.research import mem_chr_01d5b3_oracle as oracle
            broker=oracle.Broker(ps,diagnostic=True)
            verified=oracle.audit_state(raw_state,raw_state,h,broker,"M1")
            locked=oracle.lock_audited(raw_state,verified)
            try:
                result=iso.diagnose(locked,h,"M1",ps,cap,
                                    [{"id":q["id"],"truth":q["truth"],"permitted":True} for q in h["catalog"]])
                diagnostics.append({"slot":slot,"cap":cap,"status":"READY","receipt":result["receipt"],
                                    "source":result["source"],"optional_stop":result["optional_stop"],
                                    "primary_unchanged":locked.raw==raw_state})
            except Exception as exc:
                diagnostics.append({"slot":slot,"cap":cap,"status":"ERROR","reason":type(exc).__name__+":"+str(exc)[:240]})
    summary={"profile":"mem-chr-01d5b4a2-resource-audit-v1","development_only":True,
             "comparative_execution_allowed":False,"knowledge_scores_computed":False,
             "full_internal_accounting_verified":False,"evaluation_cohort_generated":False,
             "census":{k:v for k,v in census.items() if k!="rows"},
             "planned_probe_rows":len(rows),"probe_status_counts":counts,
             "feasibility":audit.feasibility_summary(rows),
             "mandatory_negative_control":verdict,
             "allocator_fallback_invocations":sum(bool(r["receipt"]["allocator_fallbacks"]) for r in rows if r.get("receipt")),
             "allocator_fallback_events":sum(r["receipt"]["allocator_fallbacks"] for r in rows if r.get("receipt")),
             "final_selected_fallback_invocations":sum(r["receipt"]["final_selected_fallback"] for r in rows if r.get("receipt")),
             "fallback_breakdown":{arm+"/"+str(cap):{
                 "executed_cycles":sum(r["cycle"]>0 and bool(r.get("receipt")) for r in rows if r["arm"]==arm and r["cap"]==cap),
                 "fallback_event_cycles":sum(bool(r["receipt"]["allocator_fallbacks"]) for r in rows if r["arm"]==arm and r["cap"]==cap and r.get("receipt")),
                 "fallback_events":sum(r["receipt"]["allocator_fallbacks"] for r in rows if r["arm"]==arm and r["cap"]==cap and r.get("receipt")),
                 "final_selected_fallback_cycles":sum(r["receipt"]["final_selected_fallback"] for r in rows if r["arm"]==arm and r["cap"]==cap and r.get("receipt"))
             } for cap in audit.CAPS for arm in audit.ARMS},
             "baseline_probe_status_counts":base_summary["probe_status_counts"],
             "diagnostic_resource_checks":diagnostics,
             "resource_measurement":"Linux fresh parent, one worker, wait/reaped RUSAGE_CHILDREN; includes worker startup; not tariff"}
    report={"summary":summary,"census_rows":census["rows"],"probe_rows":rows,"raw_observations":raw,
            "mandatory_control":{"measured":measured,"traced":traced},
            "source_manifest_sha256":audit.MANIFEST_SHA}
    for name,value in (("report.json",report),("summary.json",summary)):
        payload=wire(value)+b"\n"
        with (output/name).open("xb") as f:
            f.write(payload)
    payload=(output/"summary.json").read_bytes()
    print("MEM01D5B4A2_SUMMARY "+json.dumps(summary,sort_keys=True),flush=True)
    print("MEM01D5B4A2_RAW "+json.dumps({"bytes":len(payload),"sha256":hashlib.sha256(payload).hexdigest(),
        "git_blob_sha1":hashlib.sha1(b"blob "+str(len(payload)).encode("ascii")+b"\0"+payload).hexdigest(),
        "report_sha256":audit.sha((output/"report.json").read_bytes())},sort_keys=True),flush=True)
    encoded=base64.b64encode(payload).decode("ascii")
    for i in range(0,len(encoded),4096):
        print(f"MEM01D5B4A2_CHUNK {i//4096:05d} {encoded[i:i+4096]}",flush=True)
    print("MEM01D5B4A2_END",flush=True)
    # A discovered resource HOLD is evidence; unexplained audit ERROR is an
    # unsuccessful execution and must remain visible with retained artifacts.
    return 2 if counts.get("ERROR",0) or any(r["status"]=="ERROR" for r in diagnostics) else 0


if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="--measure":
        request=strict(sys.stdin.buffer.read(200000))
        sys.stdout.buffer.write(wire(measure(request)))
    elif len(sys.argv)==2:
        raise SystemExit(run(Path(sys.argv[1])))
    else:
        raise SystemExit("usage: audit_mem_chr_01d5b4a.py NEW_OUTPUT_DIRECTORY")
