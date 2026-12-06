"""E.2 shared bounded modeled ledger, not a CPU/heap profiler.

No fallback meter, no monkeypatching, no allocation/recovery or score.
All supplemental calls require the same explicitly bound phase ledger.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
import hashlib
import json

from . import mem_chr_01d5a as protocol
from .mem_chr_01d5b4a2_accounting import Meter, Hold, need, MAX_BUFFER, MAX_STATE
from .mem_chr_01d5b4c4e2_tariffs import MODEL

ACTIVE = ContextVar("memory_e2_active_meter", default=None)
CACHE_MAX_ENTRIES = 16
CACHE_MAX_BYTES = 16384


def current():
    m = ACTIVE.get()
    need(isinstance(m, PhaseMeter) and m.row is not None, "E2_ACTIVE_PHASE_REQUIRED")
    return m


@contextmanager
def activate(m):
    need(ACTIVE.get() is None and m.row is not None, "nested E2 meter")
    token = ACTIVE.set(m)
    try:
        yield
    finally:
        ACTIVE.reset(token)


def model_counts(label, calls, units):
    t = MODEL[label]
    return {"scalar_operation": calls*t["fixed_scalar"] + units*t["unit_scalar"],
            "read_byte": units*t["unit_read"], "write_byte": units*t["unit_write"]}


def metered(label):
    need(label in MODEL, "missing tariff")
    def decorator(fn):
        @wraps(fn)
        def run(*args, **kwargs):
            m = current()
            m.model(label)
            try:
                return fn(*args, **kwargs)
            except Exception:
                m.row["model"][label]["failed_after_admission"] += 1
                raise
        return run
    return decorator


def cached_codec(label):
    """Memoize exact pure byte transforms, on this ledger only."""
    need(label in ("encode","decode"),"codec identity")
    def decorator(fn):
        @wraps(fn)
        def run(raw):
            m=current()
            if type(raw) is not bytes or not 0<len(raw)<=MAX_STATE:
                return fn(raw)
            return m.codec(label,raw,fn)
        return run
    return decorator


def zeros():
    return dict.fromkeys(protocol.WORK_COST, 0)


class PhaseMeter(Meter):
    def __init__(self, cap, work_limit):
        super().__init__(cap)
        need(type(work_limit) is int and 1 <= work_limit <= 100000, "work limit")
        self.work_limit = work_limit
        self.row = None
        self.phase_reserved = 0
        self.retained = 0
        self.in_model = False
        self.cache = []
        self.cache_bytes = 0

    def begin(self, name):
        need(self.row is None, "nested phase")
        self.phase_reserved = 0
        self.row = {"phase":name,"status":"FAILED","artifacts":{},
                    "counts":zeros(),"legacy_counts":zeros(),"model_counts":zeros(),
                    "denied_counts":zeros(),"denials":[],"model":{},
                    "observed_work":0,"scratch_highwater_before":self.scratch_peak,
                    "retained_before":self.retained,"phase_reserved":0,
                    "scratch_requests":0,"scratch_denials":[],
                    "scratch_max_requested":0,"cache_events":[],
                    "cache_bytes_before":self.cache_bytes,
                    "cache_entries_before":len(self.cache)}
        return self.row

    def end(self):
        row = self.row
        row.update(scratch_highwater_after=self.scratch_peak,
                   retained_after=self.retained,phase_reserved=self.phase_reserved,
                   cache_bytes_after=self.cache_bytes,cache_entries_after=len(self.cache))
        self.row = None
        self.phase_reserved = 0
        return row

    def charge(self, **counts):
        row = self.row
        need(row is not None, "charge outside E2 phase")
        need(all(k in self.counts and type(v) is int and v >= 0
                 for k,v in counts.items()), "primitive counts")
        delta = sum(protocol.WORK_COST[k]*v for k,v in counts.items())
        if self.work + delta > self.work_limit:
            for k,v in counts.items():
                row["denied_counts"][k] += v
            row["denials"].append({"counts":dict(counts),"work_before":self.work,
                                   "requested_work":delta,
                                   "origin":"model" if self.in_model else "legacy"})
            raise Hold("WORK_BUDGET")
        super().charge(**counts)
        dest = row["model_counts"] if self.in_model else row["legacy_counts"]
        for k,v in counts.items():
            row["counts"][k] += v
            dest[k] += v
        row["observed_work"] += delta

    def model(self, label, units=1):
        need(type(units) is int and units >= 0 and label in MODEL,
             "modeled operation domain")
        row = self.row
        need(row is not None and not self.in_model, "model phase")
        x = row["model"].setdefault(label, {"attempted_calls":0,"attempted_units":0,
                                            "accepted_calls":0,"accepted_units":0,
                                            "failed_after_admission":0})
        x["attempted_calls"] += 1
        x["attempted_units"] += units
        self.in_model = True
        try:
            self.charge(**model_counts(label,1,units))
        finally:
            self.in_model = False
        x["accepted_calls"] += 1
        x["accepted_units"] += units

    def scratch(self, *sizes):
        need(self.row is not None, "scratch outside E2 phase")
        need(all(type(x) is int and x >= 0 for x in sizes), "scratch sizes")
        n = self.base_scratch + self.retained + self.phase_reserved + sum(sizes)
        self.row["scratch_requests"] += 1
        self.row["scratch_max_requested"] = max(self.row["scratch_max_requested"], n)
        if n > MAX_BUFFER:
            self.row["scratch_denials"].append(n)
            raise Hold("SCRATCH_BUDGET")
        self.scratch_peak = max(self.scratch_peak,n)

    def reserve(self, n):
        """Conservative aggregate logical-byte staging within this phase."""
        self.scratch(n)
        self.phase_reserved += n

    def retain(self, n):
        """Retain named boundary buffers in the logical envelope until exit."""
        self.scratch(n)
        self.retained += n

    def codec(self,label,raw,fn):
        # Linear exact equality, no digest-only identity, hidden object graph,
        # mutable result, free lookup, or reuse across transitions.
        event={"codec":label,"input_bytes":len(raw),"output_bytes":0,
               "outcome":"FAILED","scans":0,"compared_bytes":0}
        self.row["cache_events"].append(event)
        self.model("cache.lookup")
        for tag,key,value in self.cache:
            self.model("cache.scan")
            event["scans"]+=1
            if tag!=label or len(key)!=len(raw):
                continue
            self.model("cache.compare",len(raw)+len(key))
            event["compared_bytes"]+=len(raw)+len(key)
            if raw==key:
                self.model("cache.hit",len(value))
                event.update(outcome="HIT",output_bytes=len(value))
                return value
        value=fn(raw)
        need(type(value) is bytes and 0<len(value)<=MAX_STATE,"codec result")
        event["output_bytes"]=len(value)
        n=len(raw)+len(value)
        if (len(self.cache)>=CACHE_MAX_ENTRIES or
            self.cache_bytes+n>CACHE_MAX_BYTES or
            self.base_scratch+self.retained+self.phase_reserved+n>MAX_BUFFER):
            event["outcome"]="MISS_SKIPPED"
            return value
        self.model("cache.insert",n)
        self.retain(n)
        self.cache.append((label,raw,value))
        self.cache_bytes+=n
        event["outcome"]="MISS_STORED"
        return value

    def decode(self, raw, limit):
        # The existing narrow JSON decoder precharges parse and canonical
        # validation; reserve its input/decoded text/canonical output staging.
        need(type(raw) is bytes and 0 < len(raw) <= limit, "input byte bound")
        self.reserve(2*len(raw))
        return super().decode(raw,limit)

    def encode(self, value):
        # Legacy canonical encoder used by decode/validation. Size is charged
        # before materialization by the retained primitive implementation.
        n = self.size(value)
        need(n <= MAX_STATE, "serialized object bound")
        self.reserve(2*n)
        self.charge(write_byte=n,scalar_operation=n)
        raw = json.dumps(value,sort_keys=True,separators=(",",":"),
                         ensure_ascii=True,allow_nan=False).encode("ascii")
        need(len(raw)==n,"size accounting mismatch")
        return raw


def size(value, depth=0):
    """Exact length of a bounded ASCII JSON value, before JSON serialization."""
    m = current()
    m.model("size.node")
    need(depth <= 24,"E2 JSON depth")
    if value is None:
        return 4
    if type(value) is bool:
        return 4 if value else 5
    if type(value) is int:
        need(-(1<<256) < value < (1<<256),"E2 integer bound")
        m.model("size.string",80)
        return len(str(value))
    if type(value) is str:
        need(len(value)<=256,"E2 string bound")
        m.model("size.string",len(value))
        n=2
        for c in value:
            code=ord(c)
            need(code<128,"E2 ASCII domain")
            n += 2 if c in '"\\\b\f\n\r\t' else 6 if code<32 or code==127 else 1
        return n
    if type(value) in (list,tuple):
        need(len(value)<=64,"E2 array bound")
        return 2+max(0,len(value)-1)+sum(size(x,depth+1) for x in value)
    if type(value) is dict:
        need(len(value)<=64,"E2 object bound")
        m.model("size.sort",len(value)**2)
        need(all(type(k) is str for k in value),"E2 key type")
        return 2+max(0,len(value)-1)+sum(
            size(k,depth+1)+1+size(v,depth+1) for k,v in value.items())
    raise Hold("E2 unsupported JSON value")


def wire(value):
    m=current()
    n=size(value)
    need(0<n<=MAX_STATE,"E2 serialized bound")
    m.model("emit.bytes",n)
    m.reserve(2*n)
    raw=json.dumps(value,sort_keys=True,separators=(",",":"),
                   ensure_ascii=True,allow_nan=False).encode("ascii")
    need(len(raw)==n,"E2 size mismatch")
    return raw


def parse(raw, limit):
    m=current()
    need(type(raw) is bytes and 0<len(raw)<=limit<=MAX_STATE,"E2 input byte bound")
    m.model("parse.bytes",len(raw))
    m.reserve(2*len(raw))
    def pairs(items):
        need(len(items)==len(dict(items)),"duplicate JSON key")
        return dict(items)
    def invalid(_):
        raise Hold("nonfinite JSON")
    try:
        value=json.loads(raw.decode("ascii"),object_pairs_hook=pairs,parse_constant=invalid)
    except Hold:
        raise
    except (ValueError,UnicodeError,RecursionError) as exc:
        raise Hold("E2 invalid JSON") from exc
    need(wire(value)==raw,"E2 noncanonical JSON")
    return value


def sha(raw):
    m=current()
    need(type(raw) is bytes and len(raw)<=MAX_STATE,"E2 hash bound")
    m.model("hash.bytes",len(raw))
    m.reserve(64)
    return hashlib.sha256(raw).hexdigest()
