"""01D.5B.4A public development resource audit (no answer scoring)."""
from __future__ import annotations

from collections import Counter
from fractions import Fraction
import hashlib
import inspect
import json
from pathlib import Path
import sys
from unittest.mock import patch

from . import mem_chr_01d5b1 as gen
from . import mem_chr_01d5b4a2_policy as policy
from . import mem_chr_01d5b4a2_accounting as acc
from . import mem_chr_01d5b3_oracle as oracle
from .mem_chr_01d5b3_ipc import strict,wire

CAPS=(1024,2048,8192)
ARMS=("M0","M1","M2","M3","M4")
SLOTS=((0,"distinct_alternatives"),(8,"shared_and_joint_roots"))
MANIFEST="research/mem_chr_01d5/dev/runs/47103474961-1/manifest.json"
MANIFEST_SHA="009df322e7491d994060e608290f65a93b6ee7ec4eb678d764d0a106c17ad347"


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def header(public):
    return {k:public[k] for k in ("life","world_count","catalog")}


def structural_state(h,packets,kind):
    """Independent byte construction. No policy solver or reference answer."""
    need(kind in ("full","empty","latest"),"envelope kind")
    p=packets[-1]
    factors={f["ref"]:f for packet in packets if packet["scope"]==p["scope"]
             for f in packet["new_factors"]}
    need(set().union(*({r,*f["roots"]} for r,f in factors.items()))==set(p["eligible_refs"]),
         "scope inventory")
    if kind=="empty":
        selected=[]
    elif kind=="latest":
        selected=[max(factors.values(),key=lambda f:f["capture_cycle"])]
    else:
        selected=list(factors.values())
    slots={}
    n=h["world_count"]
    for f in selected:
        slots[f["ref"]]={"kind":"factor","capture":f["capture_cycle"],"roots":f["roots"],
                         "tier":"HOT","width":1,"mask":format(f["allowed"],"0"+str((n+3)//4)+"x")}
        for r in f["roots"]:
            slots[r]={"kind":"root","capture":(p["revision"]-1)*6+int(r.rsplit("-",1)[1]),"tier":"HOT"}
    return {"profile":"mem-chr-01d5b2-state-v1","arm":"M1",**h,
            "cycle":p["cycle"],"revision":p["revision"],"scope":p["scope"],
            "slots":slots,"window":[],"traces":[],"review":None,
            "eligible_refs":p["eligible_refs"],"last_review_cycle":0}


def median(xs):
    xs=sorted(xs)
    n=len(xs)
    return Fraction(xs[(n-1)//2]+xs[n//2],2)


def rational(v):
    return {"num":v.numerator,"den":v.denominator}


def preview(rows,floor_key):
    """Protocol formula as an unfrozen diagnostic; preserve collapse."""
    cp=[r for r in rows if r["cycle"] in (4,8,12)]
    f=median([r["full_bytes"] for r in cp])
    floor=max(r[floor_key] for r in cp)
    all_floor=max(r[floor_key] for r in rows)
    def rounded(v):
        x=v/64
        return 64*(-(-x.numerator//x.denominator))
    caps={name:rounded(max(Fraction(floor),f*Fraction(ratio,100)))
          for name,ratio in (("low",40),("medium",60),("high",80))}
    pressure=len({r["life"] for r in cp if r["full_bytes"]>caps["medium"]})
    return {"hypothetical_floor":floor_key,"checkpoint_median_full":rational(f),
            "checkpoint_max_floor":floor,"all_cycle_max_floor":all_floor,
            "diagnostic_capacities_not_frozen":caps,
            "strictly_increasing":caps["low"]<caps["medium"]<caps["high"],
            "all_cycle_floor_fits_low":all_floor<=caps["low"],
            "pressure_lives_at_medium":pressure,"pressure_rule":pressure>=32,
            "calibration_accepted":False}


def census(root):
    raw=(root/MANIFEST).read_bytes()
    need(sha(raw)==MANIFEST_SHA,"development manifest mismatch")
    manifest=json.loads(raw)
    expected={f["life"]:f["policy_sha256"] for f in manifest["files"]}
    rows=[]
    for public,_ in gen.development_cohort():
        need(sha(gen.wire(public)+b"\n")==expected[public["life"]],"public tape hash")
        h=header(public)
        packets=tuple(public["packets"])
        for i in range(1,13):
            record={"life":h["life"],"cycle":i}
            for kind in ("full","empty","latest"):
                state=structural_state(h,packets[:i],kind)
                record[kind+"_bytes"]=len(wire(state))
            need(record["empty_bytes"]<=record["latest_bytes"]<=record["full_bytes"],"envelope order")
            rows.append(record)
    need(len(rows)==768 and len({r["life"] for r in rows})==64,"census coverage")
    return {"rows":rows,"summary":{k:{"min":min(r[k] for r in rows),
                                      "median":rational(median([r[k] for r in rows])),
                                      "max":max(r[k] for r in rows)}
                                   for k in ("full_bytes","empty_bytes","latest_bytes")},
            "preview":[preview(rows,k) for k in ("empty_bytes","latest_bytes")]}


class ChargeTrace:
    """Independent observation of actual metering API calls and Python opcodes.

    Does not infer tariffs for uninstrumented work or count C-library internals.
    """
    def __init__(self):
        self.success=Counter()
        self.rejected=Counter()
        self.calls=Counter()
        self.opcodes=Counter()
        self.sites=Counter()
        self.encoded_bytes=0
        self.decoded_bytes=0
        self.failed_decode_bytes=0
        self.paths={policy.__file__:"policy",acc.__file__:"meter"}

    def trace(self,frame,event,arg):
        name=self.paths.get(frame.f_code.co_filename)
        if event=="call":
            if name is None:
                return None
            self.calls[name+":"+frame.f_code.co_name]+=1
            frame.f_trace_lines=False
            frame.f_trace_opcodes=True
            return self.trace
        if event=="opcode" and name is not None:
            self.opcodes[name]+=1
        return self.trace

    def execute(self,request):
        original_charge=acc.Meter.charge
        original_encode=acc.Meter.encode
        original_decode=acc.Meter.decode
        tracer=self
        def charge(m,**counts):
            f=sys._getframe(1)
            site=tracer.paths.get(f.f_code.co_filename,"other")+":"+f.f_code.co_name+":"+str(f.f_lineno)
            try:
                result=original_charge(m,**counts)
            except acc.Hold:
                tracer.rejected.update(counts)
                tracer.sites["rejected:"+site]+=1
                raise
            tracer.success.update(counts)
            tracer.sites["accepted:"+site]+=1
            return result
        def encode(m,value):
            raw=original_encode(m,value)
            tracer.encoded_bytes+=len(raw)
            return raw
        def decode(m,raw,limit):
            try:
                value=original_decode(m,raw,limit)
            except (acc.Hold,ValueError):
                if type(raw) is bytes:
                    tracer.failed_decode_bytes+=len(raw)
                raise
            tracer.decoded_bytes+=len(raw)
            return value
        broker=None
        if request["mode"]=="step":
            broker=oracle.Broker(tuple(request["packets"]))
        prior_trace=sys.gettrace()
        try:
            with patch.object(acc.Meter,"charge",charge),patch.object(acc.Meter,"encode",encode),patch.object(acc.Meter,"decode",decode):
                sys.settrace(self.trace)
                if request["mode"]=="init":
                    result=policy.initial_state(request["arm"],request["header"],request["cap"])
                else:
                    result=policy.step(request["prior"].encode("ascii"),wire(broker.packet),request["cap"],
                                       mandatory=frozenset(request.get("mandatory",[])),port=broker.request)
        finally:
            sys.settrace(prior_trace)
        receipt=result.receipt
        counts={k:self.success[k] for k in oracle.TARIFF}
        observed_work=sum(counts[k]*v for k,v in oracle.TARIFF.items())
        trace={"successful_charge_calls":sum(v for k,v in self.sites.items() if k.startswith("accepted:")),
               "rejected_charge_calls":sum(v for k,v in self.sites.items() if k.startswith("rejected:")),
               "charge_counts":counts,"rejected_requested_counts":dict(self.rejected),
               "observed_tariff":observed_work,"opcode_dispatches":dict(self.opcodes),
               "function_calls":dict(self.calls),"charge_sites":dict(self.sites),
               "successful_encoded_bytes":self.encoded_bytes,
               "successful_decoded_bytes":self.decoded_bytes,"failed_decode_input_bytes":self.failed_decode_bytes,
               "charge_receipt_match":counts==receipt["counts"] and observed_work==receipt["work"],
               "encoded_lower_bound":receipt["counts"]["write_byte"]>=self.encoded_bytes,
               "decoded_lower_bound":receipt["counts"]["read_byte"]>=self.decoded_bytes,
               "source_transcript_match":receipt["source_bytes"]==(broker.bytes if broker else 0)
                   and receipt["source_attempts"]==(len(broker.transcript) if broker else 0),
               "full_internal_accounting_verified":False}
        return {"status":result.status,"reason":result.reason,
                "state":None if result.state is None else result.state.decode("ascii"),
                "receipt":receipt,"source":broker.transcript if broker else [],"trace":trace}


def combine(request,measured,traced):
    """A mismatch is a retained audit fault, not a dropped result."""
    if measured.get("status")=="ERROR" or traced.get("status")=="ERROR":
        return {"status":"ERROR","reason":"measurement_or_trace_error","agreement":False}
    equal=all(measured.get(k)==traced.get(k) for k in ("status","state","receipt","source"))
    check=traced["trace"]
    charge_ok=all(check[k] for k in ("charge_receipt_match","encoded_lower_bound",
                                     "decoded_lower_bound","source_transcript_match"))
    return {"status":measured["status"] if equal and charge_ok else "ERROR",
            "reason":measured.get("reason") if equal and charge_ok else "audit_mismatch",
            "agreement":equal,"declared_charge_reconciled":charge_ok,
            "full_internal_accounting_verified":False}


def feasibility_summary(rows):
    results={}
    for row in rows:
        key=row["arm"]+"/"+str(row["cap"])
        a=results.setdefault(key,{"ready":0,"hold":0,"error":0,"not_executed":0,
                                 "feasible_envelope_hold":0,"reconciled":0,
                                 "worker_cpu_us_sum":0,"worker_peak_rss_kib_max":0,
                                 "modeled_work_sum":0,"source_bytes_sum":0,
                                 "observed_worker_invocations":0,"missing_worker_metrics":0})
        status=row["status"]
        a[{"READY":"ready","HOLD":"hold","ERROR":"error","NOT_EXECUTED_AFTER_HOLD":"not_executed"}[status]]+=1
        if status=="HOLD" and isinstance(row.get("minimum_envelope_bytes"),int) and row["minimum_envelope_bytes"]<=row["cap"]:
            a["feasible_envelope_hold"]+=1
        if row.get("agreement") and row.get("declared_charge_reconciled"):
            a["reconciled"]+=1
        metrics=row.get("metrics")
        if metrics and metrics.get("worker_usage_observed"):
            a["observed_worker_invocations"]+=1
            a["worker_cpu_us_sum"]+=metrics["worker_user_us"]+metrics["worker_system_us"]
            a["worker_peak_rss_kib_max"]=max(a["worker_peak_rss_kib_max"],metrics["worker_peak_rss_kib"])
        elif status!="NOT_EXECUTED_AFTER_HOLD":
            a["missing_worker_metrics"]+=1
        if row.get("receipt"):
            a["modeled_work_sum"]+=row["receipt"]["work"]
            a["source_bytes_sum"]+=row["receipt"]["source_bytes"]
    return results
