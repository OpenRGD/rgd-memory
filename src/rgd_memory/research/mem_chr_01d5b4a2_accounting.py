"""01D.5B.2A modeled resource meter, not a sandbox or CPU profiler."""
from __future__ import annotations

import json
import re
from . import mem_chr_01d5a as protocol

MAX_BUFFER=65536
MAX_STATE=16384
MAX_PACKET=4096
MAX_SOURCE_REPLY=512
TOKEN=re.compile(r"[A-Za-z0-9_.:/@-]{0,256}",re.ASCII)


class Hold(ValueError):
    """No current-state acceptance; caller may retain prior state only as old."""


def need(ok,msg):
    if not ok:
        raise Hold(msg)


class Meter:
    """Precharged conservative primitive tariffs; independent audit still required."""
    def __init__(self,cap,*,diagnostic=False):
        need(type(cap) is int and 0<cap<=MAX_STATE,"invalid persistent cap")
        need(type(diagnostic) is bool,"phase")
        self.cap=cap
        self.diagnostic=diagnostic
        self.counts=dict.fromkeys(protocol.WORK_COST,0)
        self.work_limit=20000 if diagnostic else 100000
        self.source_limit=1024 if diagnostic else 2048
        self.work=0
        self.source_bytes=0
        self.source_observed_bytes=0
        self.source_port_fault=False
        self.source_attempts=0
        self.scratch_peak=0
        self.base_scratch=0
        self.fallbacks=0
        self.last_fit_fallback=False
        self.final_fallback=False
        self.size_cache_hits=0
        self.size_cache_misses=0

    def charge(self,**counts):
        need(all(k in self.counts and type(v) is int and v>=0 for k,v in counts.items()),"primitive counts")
        delta=sum(protocol.WORK_COST[k]*v for k,v in counts.items())
        if self.work+delta>self.work_limit:
            raise Hold("WORK_BUDGET")
        for k,v in counts.items():
            self.counts[k]+=v
        self.work+=delta

    def scratch(self,*sizes):
        need(all(type(x) is int and x>=0 for x in sizes),"scratch sizes")
        size=self.base_scratch+sum(sizes)
        need(size<=MAX_BUFFER,"SCRATCH_BUDGET")
        self.scratch_peak=max(self.scratch_peak,size)

    def decode(self,raw,limit):
        need(type(raw) is bytes and 0<len(raw)<=limit,"input byte bound")
        self.charge(read_byte=len(raw),scalar_operation=len(raw))
        self.scratch(len(raw))
        def pairs(items):
            need(len(dict(items))==len(items),"duplicate JSON key")
            return dict(items)
        def invalid(_):
            raise Hold("nonfinite JSON")
        try:
            value=json.loads(raw.decode("ascii"),object_pairs_hook=pairs,parse_constant=invalid)
        except (ValueError,UnicodeError,RecursionError) as e:
            raise Hold("invalid JSON") from e
        # Reject noncanonical, unsupported types and deeply nested inputs.
        need(self.size(value)==len(raw),"noncanonical size")
        need(self.encode(value)==raw,"noncanonical bytes")
        return value

    def size(self,value,depth=0):
        """Exact compact ASCII JSON byte length for a deliberately narrow alphabet.

        Count structural traversal and a conservative sorting tariff. No free
        candidate serialization or full-source computation.
        """
        need(depth<=8,"nesting bound")
        self.charge(scalar_operation=1)
        if value is None:
            return 4
        if type(value) is bool:
            return 4 if value else 5
        if type(value) is int:
            need(0<=value<1<<256,"integer bound")
            return len(str(value))
        if type(value) is str:
            self.charge(scalar_operation=len(value))
            need(TOKEN.fullmatch(value) is not None,"unsafe token")
            return len(value)+2
        if type(value) is list:
            need(len(value)<=64,"list bound")
            return 2+max(0,len(value)-1)+sum(self.size(x,depth+1) for x in value)
        if type(value) is dict:
            need(len(value)<=64 and all(type(k) is str for k in value),"object bound")
            self.charge(scalar_operation=len(value)**2)
            return 2+max(0,len(value)-1)+sum(self.size(k,depth+1)+1+self.size(v,depth+1)
                                            for k,v in value.items())
        raise Hold("unsupported JSON value")

    def encode(self,value):
        n=self.size(value)
        need(n<=MAX_STATE,"serialized object bound")
        self.scratch(n)
        self.charge(write_byte=n,scalar_operation=n)
        raw=json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
        need(len(raw)==n,"size accounting mismatch")
        return raw

    def read_source(self,port,ref):
        """Reserve max response budget before invocation; record actual bytes."""
        self.charge(operation_attempt=1)
        if port is None:
            raise Hold("SOURCE_PORT_UNAVAILABLE")
        limit=min(MAX_SOURCE_REPLY,self.source_limit-self.source_bytes)
        need(limit>0,"SOURCE_BUDGET")
        # Reserve enough work for byte read/parse before the port call.
        # Reserve a conservative decode/validation envelope before delivery.
        # Successful operations still pay the original tariff, not the reserve.
        need(self.work+12*limit+1024<=self.work_limit,"WORK_BUDGET")
        self.scratch(limit)
        self.source_attempts+=1
        raw=port(ref,limit)
        if raw is None:
            return None
        if type(raw) is bytes:
            self.source_observed_bytes+=len(raw)
        if type(raw) is not bytes or len(raw)>limit:
            self.source_port_fault=True
            raise Hold("SOURCE_PORT_OVERRUN")
        self.source_bytes+=len(raw)
        return self.decode(raw,limit)

    def receipt(self,persistent_bytes):
        need(type(persistent_bytes) is int and 0<=persistent_bytes<=self.cap,"persistent budget")
        work=protocol.check_receipt(self.counts,persistent_bytes,self.scratch_peak,self.cap,
                                    diagnostic=self.diagnostic)
        protocol.check_source_reads(self.source_bytes,self.counts,diagnostic=self.diagnostic)
        need(work==self.work,"work reconciliation")
        return {"counts":dict(self.counts),"work":work,"persistent_bytes":persistent_bytes,
                "scratch_peak":self.scratch_peak,"source_bytes":self.source_bytes,
                "source_attempts":self.source_attempts,"source_observed_bytes":self.source_observed_bytes,
                "source_port_fault":self.source_port_fault,"capacity":self.cap,
                "diagnostic":self.diagnostic,"modeled_not_measured":True,
                "allocator_fallbacks":self.fallbacks,"final_selected_fallback":int(self.final_fallback),
                "size_cache_hits":self.size_cache_hits,
                "size_cache_misses":self.size_cache_misses}
