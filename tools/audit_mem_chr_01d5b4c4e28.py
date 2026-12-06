#!/usr/bin/env python3
"""Read-only public synthetic hardware calibration; no robot service changes.

Exact pinned historical dependency staging, retained seccomp worker, one
fresh process per case. Parent owns public fixture/reference replay.
No diagnostic output can become the next state or change a work limit.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import selectors
import shutil
import struct
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from rgd_memory.research import mem_chr_01d5b4b as cal
from rgd_memory.research import mem_chr_01d5b4a2_audit as baseline
from rgd_memory.research import mem_chr_01d5b4c4e1 as reference
from rgd_memory.research import mem_chr_01d5b4c4e27_ledger as ledger
from rgd_memory.research import mem_chr_01d5b4c4e28_protocol as protocol
from rgd_memory.research.mem_chr_01d5b3_ipc import MAX_FRAME,frame,strict,wire

PARENT="f51d167b36af3086777821ec3d9f5a8dc58354ca"
PROTOCOL="research/mem_chr_01d5/phase-metering/hardware-calibration/protocol-v1.json"
WORKER="tools/mem_chr_01d5b4c4e28_worker.py"
PREFIX="rgd_memory/research/"
MAX_WALL=20
NEED=protocol.need


def sha(b):
    return hashlib.sha256(b).hexdigest()


def git(*args):
    return subprocess.check_output(["git","-C",str(ROOT),*args],stderr=subprocess.PIPE,timeout=30)


def commit_identity():
    head=git("rev-parse","HEAD").decode().strip()
    NEED(not git("status","--porcelain","--untracked-files=no").strip(),"tracked checkout not clean")
    changes=git("diff","--name-status",PARENT,head).decode().splitlines()
    NEED(bool(changes) and all(line.startswith("A\t") for line in changes),
         "historical files changed relative to review parent")
    return head


def stage(folder,head):
    """Compute exact static import closure from immutable Git blobs.

    Same trusted bootstrap approach as B.3. Never stage generator, oracle,
    audit or whole repo. All historical modules come from PARENT; worker
    comes from the clean execution commit.
    """
    pins={}
    todo={"rgd_memory/__init__.py",PREFIX+"__init__.py",
          PREFIX+"mem_chr_01d5b4c4e27.py",PREFIX+"mem_chr_01d5b3_ipc.py"}
    while todo:
        rel=sorted(todo)[0]; todo.remove(rel)
        if rel in pins:
            continue
        NEED(len(pins)<64 and (rel in ("rgd_memory/__init__.py",PREFIX+"__init__.py") or
             rel.startswith(PREFIX+"mem_chr_") and rel.endswith(".py") and
             all(c not in rel for c in ("_audit","_oracle","_isolation","_worker","../")) and
             rel!=PREFIX+"mem_chr_01d5b1.py"),"forbidden staged dependency")
        path="src/"+rel
        blob=git("rev-parse",PARENT+":"+path).decode().strip()
        data=git("cat-file","blob",blob)
        NEED(hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==blob,
             "staged blob identity")
        NEED((ROOT/path).read_bytes()==data,"historical dependency mismatch")
        dest=folder/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        pins[rel]=blob
        for node in ast.walk(ast.parse(data)):
            if isinstance(node,ast.ImportFrom):
                if node.level==1:
                    if node.module:
                        todo.add(PREFIX+node.module.replace(".","/")+".py")
                    else:
                        for alias in node.names:
                            todo.add(PREFIX+alias.name+".py")
                elif node.level or (node.module or "").startswith("rgd_memory"):
                    raise ValueError("unexpected project import")
            if isinstance(node,ast.Import) and any(x.name.startswith("rgd_memory") for x in node.names):
                raise ValueError("unexpected project import")
    blob=git("rev-parse",head+":"+WORKER).decode().strip()
    data=git("cat-file","blob",blob)
    NEED((ROOT/WORKER).read_bytes()==data,"worker checkout mismatch")
    (folder/"worker.py").write_bytes(data)
    pins["worker.py"]=blob
    (folder/"sentinel.txt").write_text("public synthetic isolation probe\n")
    return pins


def process_status(pid):
    """Linux post-exec address-space highwater, read while child is blocked."""
    fields={}
    for line in Path("/proc",str(pid),"status").read_text().splitlines():
        if line.startswith(("VmHWM:","VmRSS:","Threads:")):
            key,value=line.split(":",1)
            parts=value.split()
            if key=="Threads":
                fields["threads"]=int(parts[0])
            else:
                NEED(len(parts)==2 and parts[1]=="kB","proc memory units")
                fields["vm_hwm_bytes" if key=="VmHWM" else "vm_rss_bytes"]=int(parts[0])*1024
    NEED(set(fields)=={"threads","vm_hwm_bytes","vm_rss_bytes"} and fields["threads"]==1 and
         0<fields["vm_rss_bytes"]<=fields["vm_hwm_bytes"],"worker process snapshot")
    return fields


def exchange(folder,request,cpu,nice):
    """Bounded two-frame IPC, deadline and clean worker exit required."""
    start=time.perf_counter_ns()
    deadline=time.monotonic()+MAX_WALL
    proc=subprocess.Popen([sys.executable,"-I","-S","-B",str(folder/"worker.py"),
                           str(cpu),str(nice)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL,cwd=folder,close_fds=True,
                          env={"LANG":"C.UTF-8","LC_ALL":"C.UTF-8"},start_new_session=True)
    infd,outfd=proc.stdout.fileno(),proc.stdin.fileno()
    os.set_blocking(infd,False);os.set_blocking(outfd,False)
    try:
        with selectors.DefaultSelector() as sel:
            def ready(fd,event):
                left=deadline-time.monotonic()
                if left<=0:
                    raise TimeoutError("worker deadline")
                sel.register(fd,event)
                try:
                    if not sel.select(left):
                        raise TimeoutError("worker deadline")
                finally:
                    sel.unregister(fd)
            def read(n):
                b=bytearray()
                while len(b)<n:
                    ready(infd,selectors.EVENT_READ)
                    x=os.read(infd,n-len(b))
                    NEED(bool(x),"worker IPC EOF")
                    b.extend(x)
                return bytes(b)
            def recv():
                size=struct.unpack(">I",read(4))[0]
                NEED(0<size<=MAX_FRAME,"bounded reply")
                return strict(read(size))
            hello=recv()
            NEED(hello.get("kind")=="ready" and hello.get("pid")==proc.pid and
                 hello.get("sandbox")=="linux-x86_64-seccomp-e28-v1" and
                 (cpu<0 or hello["affinity"]==[cpu]) and hello["nice"]>=nice,
                 "worker isolation handshake")
            bootstrap=time.perf_counter_ns()-start
            snapshots={"bootstrap":process_status(proc.pid)}
            def send_message(message):
                data=memoryview(frame(message))
                while data:
                    ready(outfd,selectors.EVENT_WRITE)
                    size=os.write(outfd,data)
                    NEED(size>0,"worker write")
                    data=data[size:]
            send_message(request)
            reply=recv()
            stages=("after_plain","after_trace","after_all")
            index=0
            while reply.get("kind")=="checkpoint":
                NEED(request["mode"]=="measure" and index<len(stages) and
                     set(reply)=={"kind","stage"} and reply["stage"]==stages[index],
                     "checkpoint sequence")
                name=stages[index]
                snapshots[name]=process_status(proc.pid)
                send_message({"kind":"ack","stage":name})
                index+=1
                reply=recv()
            if reply.get("kind")=="result" and request["mode"]=="measure" and \
                    reply["result"]["measurement_status"]=="COMPLETE":
                NEED(index==3,"complete memory checkpoints")
            NEED(index<=3,"checkpoint inventory")
            if reply.get("kind")=="fault":
                raise ValueError("worker: "+reply.get("error_type","fault")+" "+reply.get("detail",""))
            NEED(set(reply)=={"kind","result"} and reply["kind"]=="result","worker result")
            proc.stdin.close()
            NEED(proc.wait(timeout=max(.01,deadline-time.monotonic()))==0,"worker exit")
            NEED(os.read(infd,1)==b"","extra worker output")
            return reply["result"],{"bootstrap_wall_ns":bootstrap,
                "whole_process_wall_ns":time.perf_counter_ns()-start,
                "worker_affinity":hello["affinity"],"worker_nice":hello["nice"],
                "clocks":hello["clocks"],"process_snapshots":snapshots}
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
        if not proc.stdin.closed:
            proc.stdin.close()
        proc.stdout.close()


def read_optional(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def environment():
    cpuinfo=read_optional("/proc/cpuinfo") or ""
    model=next((x.split(":",1)[1].strip() for x in cpuinfo.splitlines()
                if x.startswith("model name")),"unknown")
    affinity=sorted(os.sched_getaffinity(0))
    frequency={}
    for c in affinity:
        p=Path("/sys/devices/system/cpu")/("cpu"+str(c))/"cpufreq"
        frequency[str(c)]={k:read_optional(p/k) for k in
                           ("scaling_governor","scaling_cur_freq","scaling_min_freq","scaling_max_freq")}
    mem=next((x.split(":",1)[1].strip() for x in (read_optional("/proc/meminfo") or "").splitlines()
              if x.startswith("MemTotal:")),None)
    sensors=[]
    for p in sorted(Path("/sys/class/powercap").glob("intel-rapl:*")):
        v=read_optional(p/"energy_uj")
        if v is not None:
            sensors.append({"domain":read_optional(p/"name"),"readable":True})
    return {"cpu_model":model,"machine":platform.machine(),"kernel":platform.release(),
            "python":platform.python_version(),"implementation":platform.python_implementation(),
            "visible_cpu_count":os.cpu_count(),"affinity":affinity,"frequency_snapshot":frequency,
            "memory_total":mem,"load_average":list(os.getloadavg()),
            "energy_sensor_availability":sensors,"energy_measured":False}


def verify_report(result,expected,spec,process):
    r=result["report"]
    NEED(not any(r[k] for k in ("accepted_state","chain_continuation","policy_consumption",
           "allocation_executed","recovery_executed","source_attempts","source_bytes",
           "resource_conformance","comparative_execution_allowed")),"non-accepting diagnostic boundary")
    NEED(r["operational_work_limit"]==100000 and r["diagnostic_work_limit"]==250000 and
         r["diagnostic_scratch_limit"]==65536 and r["capacity"]==4096,"original limits")
    complete=r["status"]=="OBSERVED"
    a=ledger.replay(r["phases"],spec,250000,ledger.STEP,complete)
    NEED(a["work"]==r["observed_work"] and a["scratch"]==r["scratch_highwater"] and
         Counter(a["counts"])==Counter(r["counts"]),"declared ledger")
    if not complete:
        NEED(result["measurement_status"]=="CENSORED_OR_FAULT" and
             r["hypothetical"] is None and r["full_work"] is None,"secondary censor")
        return False
    NEED(result["measurement_status"]=="COMPLETE" and result["equal_repetitions"]==9 and
         r["hypothetical"]==expected and r["full_work"]==a["work"],"reference binding")
    NEED(len(result["warm"])==5 and all(s["cpu_ns"]>0 and s["wall_ns"]>0
         for s in [result["cold"],*result["warm"],result["profiled_elapsed"],result["attributed_elapsed"]]) and
         [s["phase"] for s in result["phase_profile"]]==list(ledger.STEP),
         "timing inventory")
    NEED(result["usage_before"]["peak_rss_bytes"]<=result["usage_after_plain"]["peak_rss_bytes"]
         <=result["usage_after_trace"]["peak_rss_bytes"]<=result["usage_after_all"]["peak_rss_bytes"],
         "process peak monotonic")
    snapshots=process["process_snapshots"]
    NEED(set(snapshots)=={"bootstrap","after_plain","after_trace","after_all"} and
         all(s["threads"]==1 for s in snapshots.values()),"single-thread process snapshots")
    hwm=[snapshots[k]["vm_hwm_bytes"] for k in ("bootstrap","after_plain","after_trace","after_all")]
    NEED(hwm==sorted(hwm),"post-exec RSS highwater monotonic")
    return True


def clock_quality(result,process):
    c=process["clocks"]
    NEED(set(c)=={"perf_counter","process_time","thread_time"} and
         all(v["monotonic"] is True and type(v["resolution_ns"]) is int and
             v["resolution_ns"]>0 for v in c.values()),"clock metadata")
    # Primary single-thread CPU interval is contained inside wall time.
    # Allow timestamp/clock-resolution noise, but do not use a primary
    # inconsistent sample in a calibration fit. Preserve process-clock
    # anomalies separately; do not silently clamp or discard samples.
    tol=max(100000,4*max(c[k]["resolution_ns"] for k in ("thread_time","perf_counter")))
    samples=[result["cold"],*result["warm"]]
    NEED(all(type(s["cpu_ns"]) is int and s["cpu_ns"]>0 and
             type(s["process_cpu_ns"]) is int and s["process_cpu_ns"]>0 for s in samples),
         "raw CPU sample domain")
    bad=sum(s["cpu_ns"]>s["wall_ns"]+tol for s in samples)
    process_bad=sum(s["process_cpu_ns"]>s["wall_ns"]+tol for s in samples)
    divergence=sum(abs(s["process_cpu_ns"]-s["cpu_ns"])>tol for s in samples)
    return {"primary":"thread_time_ns","tolerance_ns":tol,"samples":len(samples),
            "primary_over_wall":bad,"process_over_wall":process_bad,
            "process_thread_divergence":divergence,"valid":bad==0}


def cases(lives,partitions,mode):
    """Independent E1 replay outside measured worker; no full tape in child."""
    chosen=set(protocol.inventory(partitions,mode))
    refs=ledger.read_reference(ROOT)
    for public,stratum in lives:
        life=public["life"]
        for arm in protocol.ARMS:
            wanted={c for l,a,c in chosen if l==life and a==arm}
            if not wanted:
                continue
            h=reference.initialize(arm,wire(baseline.header(public)))
            NEED(h.status=="READY" and h.receipt["accepted_sha256"]==refs[(life,arm,0)]["state_sha256"],
                 "E1 init binding")
            prior=h.state
            for c in range(1,max(wanted)+1):
                packet=wire(public["packets"][c-1])
                old=reference.step(prior,packet)
                saved=refs[(life,arm,c)]
                NEED(old.status=="READY" and old.receipt["accepted_sha256"]==saved["state_sha256"] and
                     old.receipt["plan_sha256"]==saved["receipt"]["plan_sha256"],"E1 reference replay")
                if c in wanted:
                    yield {"life":life,"arm":arm,"cycle":c,"stratum":stratum,"split":mode},prior,packet,{
                        "state_bytes":len(old.state),"state_sha256":saved["state_sha256"],
                        "plan_sha256":saved["receipt"]["plan_sha256"]}
                prior=old.state


def summarize(rows,mode):
    ok=[r for r in rows if r["status"]=="COMPLETE"]
    def group(rs):
        m=[r["measurement"] for r in rs]
        return {"rows":len(rs),"modeled_full_work":protocol.describe([x["report"]["full_work"] for x in m]),
                "cold_cpu_ns":protocol.describe([x["cold"]["cpu_ns"] for x in m]),
                "cold_wall_ns":protocol.describe([x["cold"]["wall_ns"] for x in m]),
                "warm_cpu_median_ns":protocol.describe([x["warm_cpu_median_ns"] for x in m]),
                "warm_wall_median_ns":protocol.describe([x["warm_wall_median_ns"] for x in m]),
                "all_warm_cpu_ns":protocol.describe([s["cpu_ns"] for x in m for s in x["warm"]]),
                "all_warm_wall_ns":protocol.describe([s["wall_ns"] for x in m for s in x["warm"]]),
                "plain_process_peak_rss_bytes":protocol.describe([r["process"]["process_snapshots"]["after_plain"]["vm_hwm_bytes"] for r in rs]),
                "bootstrap_process_rss_bytes":protocol.describe([r["process"]["process_snapshots"]["bootstrap"]["vm_rss_bytes"] for r in rs]),
                "plain_rusage_peak_bytes_secondary":protocol.describe([x["usage_after_plain"]["peak_rss_bytes"] for x in m]),
                "primary_clock_inconsistent_samples":sum(r["clock_quality"]["primary_over_wall"] for r in rs),
                "secondary_process_clock_inconsistent_samples":sum(r["clock_quality"]["process_over_wall"] for r in rs),
                "process_thread_divergent_samples":sum(r["clock_quality"]["process_thread_divergence"] for r in rs),
                "traced_python_peak_bytes":protocol.describe([x["python_traced_peak_bytes"] for x in m]),
                "logical_scratch_bytes":protocol.describe([x["report"]["scratch_highwater"] for x in m]),
                "bootstrap_wall_ns":protocol.describe([r["process"]["bootstrap_wall_ns"] for r in rs]),
                "observer_cpu_ratio":protocol.describe([x["attributed_elapsed"]["cpu_ns"]/x["warm_cpu_median_ns"] for x in m])}
    return {"split":mode,"rows":len(rows),"complete":len(ok),"statuses":dict(Counter(r["status"] for r in rows)),
            "full_work_over_100000":sum(r["measurement"]["report"]["full_work"]>100000 for r in ok),
            "total":group(ok),"by_arm":{a:group([r for r in ok if r["arm"]==a]) for a in protocol.ARMS},
            "by_cycle":{str(c):group([r for r in ok if r["cycle"]==c])
                        for c in sorted({r["cycle"] for r in ok})}}


def validation_model(path,partitions,host,head,schedule):
    """Freeze is a custody pin, not authentication of reviewer signatures."""
    lock=json.loads(path.read_text())
    NEED(set(lock)=={"profile","calibration_summary_sha256","calibration_rows_sha256",
                    "model","split_sha256","measurement_head","environment_identity",
                    "review_reference","worker_schedule","protocol_sha256","tariff_sha256"} and lock["profile"]=="E28-validation-lock-v1" and
         type(lock["review_reference"]) is str and bool(lock["review_reference"].strip()),
         "prospective review lock")
    NEED(lock["split_sha256"]==sha(wire(partitions)) and lock["measurement_head"]==head and
         lock["environment_identity"]==identity(host) and lock["worker_schedule"]==schedule and
         lock["protocol_sha256"]==sha((ROOT/PROTOCOL).read_bytes()) and
         lock["tariff_sha256"]==sha((ROOT/ledger.SPEC).read_bytes()),"locked environment/split/source/schedule")
    NEED(all(ledger.digest(lock[k]) for k in ("calibration_summary_sha256","calibration_rows_sha256")),
         "calibration archive pins")
    return lock


def identity(host):
    return {k:host[k] for k in ("cpu_model","machine","kernel","python","implementation",
                                "visible_cpu_count","affinity")}


def verify_smoke(directory,parts,host,head,schedule):
    sraw=(directory/"summary.json").read_bytes()
    s=json.loads(sraw)
    m=json.loads((directory/"manifest.json").read_text())
    packed=(directory/"rows.json.gz").read_bytes()
    raw=gzip.decompress(packed)
    NEED(s["profile"]=="E28-hardware-measurement-v2" and s["split"]=="smoke" and
         s["complete"]==s["rows"]==40 and s["measurement_complete"] is True and
         s["primary_clock_quality_pass"] is True and
         s["execution_head"]==head and s["environment_identity"]==identity(host) and
         s["worker_schedule"]==schedule and s["split_sha256"]==sha(wire(parts)) and
         s["protocol_sha256"]==sha((ROOT/PROTOCOL).read_bytes()) and
         s["tariff_sha256"]==sha((ROOT/ledger.SPEC).read_bytes()) and
         m["summary_sha256"]==sha(sraw) and m["rows_gzip_sha256"]==sha(packed) and
         m["rows_raw_sha256"]==sha(raw) and s["rows_gzip_sha256"]==sha(packed) and
         s["rows_raw_sha256"]==sha(raw),"same-environment smoke gate")
    rows=json.loads(raw)
    NEED(len(rows)==40 and {(r["life"],r["arm"],r["cycle"]) for r in rows}==
         set(protocol.inventory(parts,"smoke")) and
         all(r["status"]=="COMPLETE" and r["clock_quality"]["valid"] is True for r in rows),
         "smoke inventory")
    return sha(sraw)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split",choices=("smoke","calibration","validation"),required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--cpu",type=int,default=-1,help="optional worker-only CPU, default inherited")
    parser.add_argument("--nice",type=int,default=10)
    parser.add_argument("--validation-lock",type=Path)
    parser.add_argument("--smoke-dir",type=Path,help="required same-environment smoke archive for calibration")
    args=parser.parse_args()
    NEED(sys.platform=="linux" and platform.machine()=="x86_64" and
         sys.version_info>=(3,10) and 0<=args.nice<=19 and
         (args.cpu==-1 or args.cpu in os.sched_getaffinity(0)),"supported runner/scheduling")
    out=args.out.resolve()
    NEED(not out.exists() and not out.is_relative_to(ROOT),"new output directory outside checkout required")
    head=commit_identity()
    host=environment()
    lives=cal.read_dev(ROOT)
    parts=protocol.split(lives)
    selected=protocol.inventory(parts,args.split)
    NEED(len(selected)==len(set(selected))==(40 if args.split=="smoke" else 800),"sample inventory")
    schedule={"cpu":args.cpu,"nice":args.nice,"intercase_sleep_ms":25}
    smoke_sha=None
    lock=None
    if args.split=="calibration":
        NEED(args.smoke_dir is not None,"calibration requires a complete same-environment smoke archive")
        smoke_sha=verify_smoke(args.smoke_dir,parts,host,head,schedule)
    else:
        NEED(args.smoke_dir is None,"unexpected smoke directory")
    if args.split=="validation":
        NEED(args.validation_lock is not None,"validation requires reviewed prospective lock")
        lock=validation_model(args.validation_lock,parts,host,head,schedule)
    else:
        NEED(args.validation_lock is None,"unexpected validation lock")
    spec,_=ledger.load_spec(ROOT)
    out.mkdir(parents=True,exist_ok=False)
    (out/"split.json").write_bytes(wire(parts)+b"\n")
    rows=[]
    with tempfile.TemporaryDirectory(prefix="rgd-mem-e28-") as tmp:
        folder=Path(tmp)
        pins=stage(folder,head)
        probe,_=exchange(folder,{"mode":"probe","sentinel":str(folder/"sentinel.txt")},args.cpu,args.nice)
        NEED(bool(probe) and all(v is True for v in probe.values()),"isolation probe failed")
        abort=False
        for item,prior,packet,expected in cases(lives,parts,args.split):
            row={**item,"reference":expected,"status":"NOT_RUN_AFTER_FAILURE"}
            if not abort:
                try:
                    result,process=exchange(folder,{"mode":"measure","prior":prior.decode("ascii"),
                              "packet":packet.decode("ascii")},args.cpu,args.nice)
                    row["measurement"]=result
                    row["process"]=process
                    row["status"]="COMPLETE" if verify_report(result,expected,spec,process) else "CENSORED_OR_FAULT"
                    if row["status"]=="COMPLETE":
                        row["clock_quality"]=clock_quality(result,process)
                except (ValueError,TimeoutError,OSError,subprocess.SubprocessError) as exc:
                    row["status"]="FAULT"
                    row["error_type"]=type(exc).__name__
                    row["error"]=str(exc)[:200]
                abort=row["status"]!="COMPLETE"
            rows.append(row)
            # Sequential, bounded, low-priority; no robot service changes.
            if not abort:
                time.sleep(.025)
            if len(rows)%40==0:
                print("E28_PROGRESS",len(rows),"/",len(selected),flush=True)
    NEED({(r["life"],r["arm"],r["cycle"]) for r in rows}==set(selected) and len(rows)==len(selected),
         "complete selected inventory")
    raw=wire(rows)
    packed=gzip.compress(raw,mtime=0)
    (out/"rows.json.gz").write_bytes(packed)
    summary=summarize(rows,args.split)
    complete=summary["complete"]==len(rows)
    clock_pass=complete and all(r["clock_quality"]["valid"] is True for r in rows)
    summary.update(profile="E28-hardware-measurement-v2",execution_head=head,
                   operational_source="1523f5c93112e9717fa028a5a5773a5561617f17",
                   review_parent=PARENT,protocol_sha256=sha((ROOT/PROTOCOL).read_bytes()),
                   tariff_sha256=sha((ROOT/ledger.SPEC).read_bytes()),split_sha256=sha(wire(parts)),
                   rows_raw_sha256=sha(raw),rows_gzip_sha256=sha(packed),rows_raw_bytes=len(raw),
                   rows_gzip_bytes=len(packed),environment_before=host,environment_after=environment(),
                   environment_identity=identity(host),staged_blobs=pins,isolation_probe=probe,
                   worker_cpu=args.cpu,worker_nice=args.nice,worker_schedule=schedule,measurement_complete=complete,
                   primary_clock_quality_pass=clock_pass,primary_cpu_clock="thread_time_ns",
                   calibration_smoke_summary_sha256=smoke_sha,
                   target_hardware_match=("N150" in host["cpu_model"]),
                   target_hardware_identity_attested=False,calibration_validated=False,
                   energy_measured=False,physical_resource_equivalence=False,
                   full_primitive_coverage=False,external_review=False,operational_budget_changed=False,
                   proposed_operational_work_limit=None,comparative_execution_allowed=False,E3_allowed=False)
    if clock_pass and args.split=="calibration":
        model=protocol.fit(rows)
        summary["calibration_fit"]=model
        summary["calibration_fit_diagnostic"]=protocol.evaluate(rows,model)
    elif clock_pass and args.split=="validation":
        summary["validation_lock_sha256"]=sha(args.validation_lock.read_bytes())
        summary["frozen_model_evaluation"]=protocol.evaluate(rows,lock["model"])
    summary_raw=(json.dumps(summary,sort_keys=True,indent=2)+"\n").encode()
    (out/"summary.json").write_bytes(summary_raw)
    (out/"manifest.json").write_text(json.dumps({"profile":"E28-measurement-manifest-v1",
                 "summary_sha256":sha(summary_raw),"summary_bytes":len(summary_raw),
                 "rows_gzip_sha256":sha(packed),"rows_gzip_bytes":len(packed),
                 "rows_raw_sha256":sha(raw),"rows_raw_bytes":len(raw),
                 "split_sha256":sha(wire(parts))},sort_keys=True,indent=2)+"\n")
    print("E28_SUMMARY",json.dumps({k:v for k,v in summary.items() if k not in
          ("staged_blobs","environment_after","by_cycle","calibration_fit_diagnostic",
           "frozen_model_evaluation")},sort_keys=True),flush=True)
    return 0 if clock_pass else 2


if __name__=="__main__":
    raise SystemExit(main())
