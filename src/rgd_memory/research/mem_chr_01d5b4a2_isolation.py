"""Fresh bounded Linux subprocess and trusted evaluator source broker.

No comparative runner or evaluation generator. Parent is trusted and must
provide only current packets; full audit/custody still required.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import selectors
import struct
import subprocess
import sys
import tempfile
import time

from . import mem_chr_01d5b3_oracle as oracle
from .mem_chr_01d5b3_ipc import MAX_FRAME,frame,strict,wire

ROOT=Path(__file__).resolve().parents[3]
STAGED={
    "rgd_memory/__init__.py":"9c3e81c54672d39085ab27729adc65d2f09121f8",
    "rgd_memory/research/__init__.py":"af886d034cdd39f1e50c6f5b001be2993dd3fbf4",
    "rgd_memory/research/mem_chr_01d2.py":"84b8a38d4d231f67f25bd16f7fb7f9287ba205c7",
    "rgd_memory/research/mem_chr_01d5a.py":"b63215e199e74b8ecb8a9e5f4828691690977fe6",
    "rgd_memory/research/mem_chr_01d5b4a2_policy.py":"b5dca8e5cac368400a441151e8b3ca4ba6f0b23b",
    "rgd_memory/research/mem_chr_01d5b4a2_accounting.py":"4550b92caeb08d90cbdad7b491898f72cbbc2049",
    "rgd_memory/research/mem_chr_01d5b3_ipc.py":"074f11d55a95e161d2d6ed384fb5f49ed0dd6b2f",
}
MAX_MESSAGES=32


def git_blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()


def stage(folder):
    for rel,expected in STAGED.items():
        src=ROOT/"src"/rel
        data=src.read_bytes()
        if expected is not None and git_blob(data)!=expected:
            raise ValueError("staged policy pin mismatch")
        dst=folder/rel
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes(data)
    data=(ROOT/"tools/mem_chr_01d5b4a2_worker.py").read_bytes()
    if git_blob(data)!="d84a51c9ec561b602827c63cc01d777f1323bc42":
        raise ValueError("staged worker pin mismatch")
    (folder/"worker.py").write_bytes(data)


def exchange(request,broker=None):
    """Deadline-bounded IPC. Result accepted only on clean worker exit."""
    deadline=time.monotonic()+15
    with tempfile.TemporaryDirectory(prefix="rgd-mem-worker-") as tmp:
        folder=Path(tmp)
        stage(folder)
        proc=subprocess.Popen([sys.executable,"-I","-S","-B",str(folder/"worker.py")],
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              cwd=folder,env={"LANG":"C.UTF-8","LC_ALL":"C.UTF-8"},
                              close_fds=True,start_new_session=True)
        try:
            with selectors.DefaultSelector() as selector:
                infd,outfd=proc.stdout.fileno(),proc.stdin.fileno()
                os.set_blocking(infd,False)
                os.set_blocking(outfd,False)
                def ready(fd,event):
                    left=deadline-time.monotonic()
                    if left<=0:
                        raise TimeoutError("worker deadline")
                    selector.register(fd,event)
                    try:
                        if not selector.select(left):
                            raise TimeoutError("worker deadline")
                    finally:
                        selector.unregister(fd)
                def read(n):
                    data=bytearray()
                    while len(data)<n:
                        ready(infd,selectors.EVENT_READ)
                        b=os.read(infd,n-len(data))
                        if not b:
                            raise ValueError("worker closed IPC")
                        data.extend(b)
                    return bytes(data)
                def recv():
                    n=struct.unpack(">I",read(4))[0]
                    if not 0<n<=MAX_FRAME:
                        raise ValueError("worker frame bound")
                    return strict(read(n))
                def send(value):
                    data=memoryview(frame(value))
                    while data:
                        ready(outfd,selectors.EVENT_WRITE)
                        n=os.write(outfd,data)
                        if n<=0:
                            raise ValueError("worker IPC write")
                        data=data[n:]
                hello=recv()
                if (set(hello)!={"kind","sandbox","pid"} or hello["kind"]!="ready"
                        or hello["sandbox"]!="linux-x86_64-seccomp-v1" or hello["pid"]!=proc.pid):
                    raise ValueError("worker isolation handshake")
                send(request)
                for _ in range(MAX_MESSAGES):
                    msg=recv()
                    if msg.get("kind")=="source" and set(msg)=={"kind","ref","limit"}:
                        if broker is None:
                            raise ValueError("source not available")
                        raw=broker.request(msg["ref"],msg["limit"])
                        send({"kind":"source_reply","raw":None if raw is None else raw.decode("ascii")})
                    elif msg.get("kind")=="result" and set(msg)=={"kind","result"}:
                        proc.stdin.close()
                        if proc.wait(timeout=max(0.01,deadline-time.monotonic()))!=0:
                            raise ValueError("worker failed")
                        if os.read(infd,1)!=b"":
                            raise ValueError("extra worker output")
                        return msg["result"],hello["pid"]
                    else:
                        raise ValueError("unexpected worker message")
                raise ValueError("worker message bound")
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
            if not proc.stdin.closed:
                proc.stdin.close()
            proc.stdout.close()


def check_receipt(receipt,*args,**kwargs):
    extra=("allocator_fallbacks","size_cache_hits","size_cache_misses","final_selected_fallback")
    oracle.require(all(oracle.bounded(receipt.get(k),0,100000) for k in extra),"remediation counters")
    oracle.require(oracle.bounded(receipt["final_selected_fallback"],0,1)
                   and receipt["final_selected_fallback"]<=receipt["allocator_fallbacks"],"selected fallback counter")
    return oracle.check_receipt({k:v for k,v in receipt.items() if k not in extra},*args,**kwargs)


def initialize(arm,header,cap):
    oracle.validate_header(header)
    oracle.require(arm in ("M0","M1","M2","M3","M4") and oracle.bounded(cap,1,16384),"init scope")
    result,pid=exchange({"mode":"init","arm":arm,"header":header,"capacity":cap})
    oracle.require(result["status"]=="READY" and type(result["state"]) is str,"initial worker hold")
    raw=result["state"].encode("ascii")
    s=strict(raw)
    oracle.fields(s,"profile arm life world_count catalog cycle revision scope slots window traces review eligible_refs last_review_cycle")
    oracle.require(s["profile"]=="mem-chr-01d5b2-state-v1" and s["revision"]==0
                   and s["eligible_refs"]==[] and s["last_review_cycle"]==0,"initial metadata")
    oracle.require(s["cycle"]==0 and s["scope"] is None and s["arm"]==arm
                   and all(s[k]==header[k] for k in header)
                   and not s["slots"] and not s["window"] and not s["traces"] and s["review"] is None,
                   "initial state")
    audit=check_receipt(result["receipt"],raw,0,len(wire(header)),cap,None)
    return raw,{"worker_pid":pid,"receipt":result["receipt"],"audit":audit}


def advance(prior,header,arm,packets,cap,mandatory=frozenset()):
    broker=oracle.Broker(packets)
    p=broker.packet
    oracle.validate_header(header)
    prev=strict(prior)
    oracle.require(broker.life==header["life"] and prev["cycle"]+1==p["cycle"] and
                   prev["life"]==header["life"] and prev["arm"]==arm and
                   p["scope"]==f'{header["life"]}-r{p["revision"]}',"prior/current scope")
    oracle.require(all(oracle.bounded(f["allowed"],1,(1<<header["world_count"])-1)
                       for f in broker.factors.values()),"factor mask domain")
    oracle.require(type(mandatory) is frozenset and mandatory<=broker.eligible,"mandatory scope")
    encoded=wire(p)
    result,pid=exchange({"mode":"step","prior":prior.decode("ascii"),
                         "packet":encoded.decode("ascii"),"capacity":cap,
                         "mandatory":sorted(mandatory)},broker)
    if result["status"]!="READY":
        return None,{"status":"HOLD","result":result,"source":broker.transcript,"worker_pid":pid}
    raw=result["state"].encode("ascii")
    audit=check_receipt(result["receipt"],raw,len(prior),len(encoded),cap,broker)
    s=oracle.audit_state(raw,prior,header,broker,arm,mandatory)
    return oracle.lock_audited(raw,s),{"status":"READY","worker_pid":pid,
          "receipt":result["receipt"],"source":broker.transcript,"audit":audit,"reason":result["reason"]}


def diagnose(locked,header,arm,packets,cap,queries):
    """One shared budget and disposable copy; no policy-state writeback."""
    broker=oracle.Broker(packets,diagnostic=True)
    oracle.require(type(locked) is oracle.Locked and locked.sha256==hashlib.sha256(locked.raw).hexdigest()
                   and locked.scope==broker.packet["scope"] and locked.cycle==broker.packet["cycle"],"diagnostic lock")
    oracle.require(type(queries) is list and 1<=len(queries)<=8,"query count")
    ids=set()
    clean=[]
    for q in queries:
        oracle.require(type(q["id"]) is str and q["id"] not in ids
                       and type(q["permitted"]) is bool,"query identity")
        ids.add(q["id"])
        if q["permitted"]:
            oracle.require(oracle.bounded(q["truth"],0,(1<<header["world_count"])-1),"query mask")
            clean.append({"id":q["id"],"truth":q["truth"]})
    p={k:broker.packet[k] for k in ("cycle","scope","revision","eligible_refs","source_readable_refs")}
    result,pid=exchange({"mode":"diagnostic","prior":locked.raw.decode("ascii"),
                        "packet":p,"queries":clean,"capacity":cap},broker)
    oracle.require(result["status"]=="READY","diagnostic hold")
    raw=result["state"].encode("ascii")
    audit=check_receipt(result["receipt"],raw,len(locked.raw),len(wire(p))+len(wire(clean)),
                              cap,broker,diagnostic=True)
    s=oracle.audit_state(raw,locked.raw,header,broker,arm)
    prior=strict(locked.raw)
    oracle.require(all(s[k]==prior[k] for k in ("window","traces","last_review_cycle"))
                   and (s["review"] is None or s["review"]==prior["review"]),"diagnostic changed cognition")
    diagnostic_lock=oracle.lock_audited(raw,s)
    answers=[{"id":q["id"],**oracle.evaluate_locked(diagnostic_lock,q,broker,permitted=q["permitted"])}
             for q in queries]
    return {"answers":answers,"receipt":result["receipt"],"source":broker.transcript,
            "audit":audit,"worker_pid":pid,"primary_sha256":locked.sha256,
            "diagnostic_state_sha256":diagnostic_lock.sha256,"optional_stop":result["optional_stop"]}
