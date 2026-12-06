"""Resolved immutable metadata and pure commitment reuse, one transition.

No persisted cache or reuse of eligibility/status/authority. A fresh support
view must qualify exact scope, readable closure and ordered trace content.
Only an exact typed snapshot of every digest input permits reuse.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import re
from .mem_chr_01d5b4c4e2_meter import current, need, MAX_BUFFER
from .mem_chr_01d5b4c4e21_fragments import SupportView, _separated, stream_hash
from .mem_chr_01d5b4c4e21_meter import exact
from . import mem_chr_01d5b4c4e2_mc as mc
from . import mem_chr_01d5b4c4e2_ml as ml
from . import mem_chr_01d5b4c4e2_legacy as old

MAX_DESCRIPTORS=9
MAX_SNAPSHOT_BYTES=8192
MAX_COMMITMENTS=9
NUM=tuple(str(n).encode("ascii") for n in range(101))
STATUS=("LOCAL_MATCH","UNAVAILABLE","HISTORICAL",*ml.RETIRE)


def token(v):
    m=current()
    need(type(v) is str and len(v)<=256,"lesson token")
    n=len(v)+2
    m.model("e22.token",n)
    need(all(c.isascii() and (c.isalnum() or c in "_.:/@-") for c in v),"lesson ASCII")
    m.model("emit.bytes",n)
    m.reserve(n)
    return b'"'+v.encode("ascii")+b'"'


def number(v):
    need(type(v) is int and 0<=v<=100,"lesson integer")
    raw=NUM[v]
    current().model("e22.token",len(raw))
    return raw


def join(parts,limit=16384):
    m=current()
    need(type(parts) in (tuple,list) and 0<len(parts)<=256 and
         all(type(x) is bytes and x for x in parts),"lesson fragments")
    n=sum(len(x) for x in parts)
    need(n<=limit,"lesson frame bound")
    m.model("e22.frame",len(parts))
    m.model("e21.compose",n)
    m.model("emit.bytes",n)
    m.reserve(n)
    out=b"".join(parts)
    need(len(out)==n,"lesson frame size")
    return out


def _vector(values):
    parts=[b"["]
    _separated(parts,[number(x) for x in values])
    parts.append(b"]")
    return join(parts)


@dataclass(frozen=True)
class Descriptor:
    life:str
    arm:str
    cut:int
    scope:str
    q:str
    weight:int
    codes:tuple
    ordinals:tuple
    refs:tuple
    episodes:tuple
    origin:str
    commitment:str|None
    q_token:bytes
    origin_token:bytes
    commitment_token:bytes|None


class Catalog:
    """Descriptors are created only from the owned validated lesson domain."""
    def __init__(self):
        self.items={}
        self.snapshots={}
        self.snapshot_bytes=0

    def resolve(self,s,cut,scope,origin,q,weight,codes,ordinals,commitment,*,materialize=True):
        m=current()
        m.model("e22.resolve",len(codes) + len(ordinals) if type(codes) is list and type(ordinals) is list else 0)
        need(cut in ml.CUTS and type(cut) is int and scope==ml.origin_scope(s,cut),"descriptor scope")
        need(type(q) is str and q in ("x","y","z"),"lesson topic")
        mc.integer(weight,0,100)
        rr=mc.sequence(codes)
        need(bool(rr) and all(type(x) is int and 1<=x<=10 for x in rr) and
             len(set(rr))==len(rr) and
             all((cut-1)//6*6+1+(x-1)%5<=cut for x in rr),"reference codes")
        ee=mc.sequence(ordinals,limit=4)
        need(len(ee)>=2 and all(type(x) is int and (cut-1)//6*6<x<=cut
                               for x in ee) and len(set(ee))==len(ee),"episode scope")
        if materialize:
            refs=tuple(mc.ref_value(scope,x) for x in rr)
            episodes=tuple(mc.episode_value(s["life"],x) for x in ee)
        else:
            # No support lookup can use a historical or retired descriptor.
            # Its immutable ordinal/code domain has still been fully checked.
            m.model("e22.lazy_descriptor",len(rr)+len(ee))
            refs=episodes=()
        ml.hex_digest(origin)
        if commitment is not None:
            ml.hex_digest(commitment)
        k=(cut,q)
        need(k not in self.items and len(self.items)<MAX_DESCRIPTORS,"descriptor inventory")
        qt,ot=token(q),token(origin)
        ht=token(commitment) if commitment is not None else None
        # Logical ownership covers immutable scalar metadata, scoped strings,
        # ordinal/code arrays and token buffers (not actual Python heap).
        n=128+len(s["life"])+len(s["arm"])+len(scope)+len(origin)+len(q)+ \
            sum(len(x)+4 for x in refs+episodes)+len(rr)+len(ordinals)+len(qt)+len(ot)
        if ht is not None:
            n+=len(commitment)+len(ht)
        m.own("resolved_descriptor",n,s["cycle"])
        d=Descriptor(s["life"],s["arm"],cut,scope,q,weight,tuple(rr),tuple(ordinals),
                     refs,episodes,origin,commitment,qt,ot,ht)
        self.items[k]=d
        m.lesson_event("RESOLVE",s["cycle"],cut,q,bytes=n)
        return d

    def bind(self,s,d,h):
        m=current()
        need(self.items.get((d.cut,d.q)) is d and d.commitment is None,"descriptor bind")
        ml.hex_digest(h)
        ht=token(h)
        m.own("resolved_commitment",len(h)+len(ht),s["cycle"])
        d=replace(d,commitment=h,commitment_token=ht)
        self.items[(d.cut,d.q)]=d
        m.lesson_event("BIND",s["cycle"],d.cut,d.q,sha256=h)
        return d

    def get(self,s,cut,q):
        current().model("e22.lookup",2)
        d=self.items[(cut,q)]
        need((d.life,d.arm)==(s["life"],s["arm"]),"descriptor identity")
        return d

    def validate(self,s,batches,*,prior):
        """Same batch semantics; immutable metadata checked once, retirement
        and ordering checked on the current envelope, including sticky rows.
        """
        m=current()
        m.model("ml.validate_batches")
        mc.sequence(batches,limit=3)
        need(s["arm"] in old.REFLECTIVE or not batches,"control lesson state")
        last=0
        active=set()
        seen_keys=set()
        for b in batches:
            cut,origin,shuffled,rows=mc.sequence(b,length=4)
            need(type(cut) is int and cut in ml.CUTS and last<cut<=s["cycle"] and
                 cut<=s["last_review_cycle"],"admission order/fence")
            last=cut
            need(type(shuffled) is bool and not shuffled,"shuffle")
            mc.sequence(rows,limit=3)
            need(bool(rows),"empty batch")
            scope=ml.origin_scope(s,cut)
            seen=set()
            for r in rows:
                q,w,codes,ordinals,h,retired=mc.sequence(r,length=6)
                need(type(q) is str and q in ("x","y","z") and q not in seen,"lesson topic")
                seen.add(q)
                seen_keys.add((cut,q))
                if prior:
                    need(type(h) is str,"missing prior commitment")
                    d=self.resolve(s,cut,scope,origin,q,w,codes,ordinals,h,
                                   materialize=(retired is None and scope==s["scope"]))
                else:
                    d=self.get(s,cut,q)
                    m.model("e22.metadata",len(d.codes)+len(d.ordinals)+4)
                    # Explicit native types avoid bool/int equality. The
                    # immutable descriptors bind all non-retirement fields.
                    need(type(w) is int and w==d.weight and type(origin) is str and
                         origin==d.origin and type(h) is str and h==d.commitment and
                         type(codes) is list and all(type(x) is int for x in codes) and
                         tuple(codes)==d.codes and type(ordinals) is list and
                         all(type(x) is int for x in ordinals) and tuple(ordinals)==d.ordinals and
                         scope==d.scope,"resolved metadata changed")
                    m.lesson_event("METADATA_REUSE",s["cycle"],cut,q)
                if retired is not None:
                    reason,when=mc.sequence(retired,length=2)
                    need(reason in ml.RETIRE,"retirement reason")
                    mc.integer(when,cut,s["cycle"])
                else:
                    key=(d.scope,q)
                    need(key not in active,"unsuperseded duplicate topic")
                    active.add(key)
        need(seen_keys==set(self.items),"resolved inventory")


SAFE_RECORD=re.compile(r"[A-Za-z0-9_.:/@-]*",re.ASCII)


def _atoms(values):
    """Fixed support-record reference array; no serialization yet."""
    parts=["["]
    for i,x in enumerate(values):
        if i:
            parts.append(",")
        parts.append((x,))
    parts.append("]")
    return parts


def _record(parts):
    """Emit one bounded record from literal delimiters and typed scalar atoms.

    All literal strings are private fixed grammar. A tuple marks a dynamic
    atom; exact size and ASCII domain are checked before one materialization.
    No intermediate encoded token or nested canonical buffer is constructed.
    """
    m=current()
    need(type(parts) in (tuple,list) and 0<len(parts)<=128,"record fragments")
    # Precharge traversal and input character scans before checking tokens.
    work=sum(len(p) if type(p) is str else
             len(p[0])+4 if type(p[0]) is str else 8 for p in parts)
    m.model("e22.record_scan",work)
    n=0
    for p in parts:
        if type(p) is str:
            n+=len(p)
            continue
        need(type(p) is tuple and len(p)==1,"record atom")
        v=p[0]
        if v is None:
            n+=4
        elif type(v) is int:
            need(0<=v<=100,"record integer")
            n+=1 if v<10 else 2 if v<100 else 3
        else:
            need(type(v) is str and len(v)<=256 and SAFE_RECORD.fullmatch(v) is not None,
                 "record ASCII")
            n+=len(v)+2
    need(0<n<=16384,"record bytes")
    m.model("e22.record_emit",len(parts))
    m.model("emit.bytes",n)
    m.reserve(2*n)
    raw="".join(p if type(p) is str else "null" if p[0] is None else
                str(p[0]) if type(p[0]) is int else '"'+p[0]+'"' for p in parts).encode("ascii")
    need(len(raw)==n,"record exact length")
    return raw


def _record_bytes(kind,key,row):
    """All fields of the exact qualified ML1 slot/trace schemas."""
    if kind=="slot":
        factor=row["kind"]=="factor"
        fields={"capture","kind","tier","mask","roots","width"} if factor else {"capture","kind","tier"}
        need(type(key) is str and type(row) is dict and set(row)==fields and
             row["kind"] in ("root","factor"),"support slot shape")
        parts=["[",(key,),',{"capture":',(row["capture"],),',"kind":',(row["kind"],)]
        if factor:
            parts.extend((',"mask":',(row["mask"],),',"roots":',*_atoms(row["roots"])))
        parts.extend((',"tier":',(row["tier"],)))
        if factor:
            parts.extend((',"width":',(row["width"],)))
        parts.append("}]")
        return _record(parts)
    need(kind=="trace" and key==row["episode"] and set(row)==
         {"cycle","episode","outcome","q","recorded_reason","refs","topic"},"support trace shape")
    return _record(('{"cycle":',(row["cycle"],),',"episode":',(row["episode"],),
                    ',"outcome":',(row["outcome"],),',"q":',(row["q"],),
                    ',"recorded_reason":',(row["recorded_reason"],),
                    ',"refs":',*_atoms(row["refs"]),',"topic":',(row["topic"],),"}"))



def _freeze(v):
    # All source/trace fields are included, typed, ordered, immutable.
    # No identity shortcut or digest-only comparison.
    t=type(v)
    if t is dict:
        return ("d",tuple((k,_freeze(v[k])) for k in sorted(v)))
    if t is list:
        return ("l",tuple(_freeze(x) for x in v))
    if t is str:
        return ("s",v)
    if t is int:
        return ("i",v)
    if t is bool:
        return ("b",v)
    if v is None:
        return ("n",)
    raise ValueError("unsupported snapshot field")


class ResolvedView(SupportView):
    def __init__(self,s,catalog):
        super().__init__(s)
        self.catalog=catalog

    def fragment(self,kind,key,value):
        m=current()
        m.model("e21.lookup",len(kind)+len(key))
        ident=(kind,key)
        if ident in self.cache:
            m.model("e21.alias")
            return self.cache[ident]
        row=value[1] if kind=="slot" else value
        raw=_record_bytes(kind,key,row)
        if len(self.cache)<16 and self.bytes+len(raw)<=8192:
            m.own("support_fragment",len(raw),self.s["cycle"])
            self.cache[ident]=raw
            self.bytes+=len(raw)
        return raw

    def support_descriptor(self,d):
        m=current()
        m.model("ml.support")
        s=self.s
        need((d.life,d.arm,d.scope)==(s["life"],s["arm"],s["scope"]) and
             bool(d.refs) and bool(d.episodes),"support scope")
        if self.exacts is None:
            self.exacts=old.exact_refs(s,m)
        else:
            m.model("e21.alias")
        # Always qualify current evidence before examining digest cache.
        if not set(d.refs)<=self.exacts or not set(d.episodes)<=set(self.traces):
            return None
        selected=[self.traces[e] for e in d.episodes]
        if (any(d.q not in t["topic"] for t in selected) or
            {t["outcome"] for t in selected}!={"OK","FAIL"} or
            set(d.refs)!=set().union(*(set(t["refs"]) for t in selected))):
            return "CONFLICT"
        k=(d.cut,d.q)
        m.model("e22.lookup",2)
        entry=self.catalog.snapshots.get(k)
        # Snapshot only if this invocation can actually reuse it or make
        # it available to the later current-context view. No new/final
        # commitment snapshots that cannot be read in this transition.
        sig=None
        n=0
        if entry is not None or m.row["phase"]=="PRIOR":
            n=128+sum(64+len(r)+sum(len(x)+4 for x in s["slots"][r].get("roots",[]))
                      for r in d.refs)+sum(128+len(t["episode"])+
                      sum(len(x)+4 for x in t["refs"]) for t in selected)
            m.model("e22.snapshot",n)
            m.reserve(n)
            sig=(s["life"],s["arm"],s["scope"],d.cut,d.q,d.weight,d.refs,d.episodes,
                 tuple(_freeze(s["slots"][r]) for r in d.refs),
                 tuple(_freeze(t) for t in selected))
            if entry is not None:
                oldsig,h,oldn,cycle=entry
                m.model("e22.equal",n+oldn)
                if sig==oldsig:
                    m.lesson_event("DIGEST_HIT",s["cycle"],d.cut,d.q,
                        source_cycle=cycle,sha256=h,compared_bytes=n+oldn)
                    return h
        header=_record(("[",( "ML1-support",),",",(s["life"],),",",(s["arm"],),
                        ",",(d.cut,),",",(d.q,),",",(d.weight,),"]"))
        m.model("e21.copy",len(d.refs)+len(d.episodes)+4)
        parts=[memoryview(header)[:-1],b",["]
        _separated(parts,[self.fragment("slot",r,[r,s["slots"][r]]) for r in d.refs])
        parts.append(b"],[")
        _separated(parts,[self.fragment("trace",t["episode"],t) for t in selected])
        parts.append(b"]]")
        h=stream_hash(parts,"ML1_SUPPORT")["sha256"]
        # No overwrite, no lifetime extension, no storage of a status.
        if (entry is None and sig is not None and m.row["phase"]=="PRIOR" and
            len(self.catalog.snapshots)<MAX_COMMITMENTS and
            self.catalog.snapshot_bytes+n<=MAX_SNAPSHOT_BYTES and
            m.base_scratch+m.retained+m.phase_reserved+n<=MAX_BUFFER):
            m.own("commitment_snapshot",n,s["cycle"])
            self.catalog.snapshots[k]=(sig,h,n,s["cycle"])
            self.catalog.snapshot_bytes+=n
            m.lesson_event("DIGEST_STORE",s["cycle"],d.cut,d.q,bytes=n,sha256=h)
        else:
            m.lesson_event("DIGEST_COMPUTE",s["cycle"],d.cut,d.q,sha256=h)
        return h

    def status(self,b,r):
        m=current()
        m.model("ml.evidence_status")
        d=self.catalog.get(self.s,b[0],r[0])
        if r[5] is not None:
            return r[5][0]
        if d.scope!=self.s["scope"]:
            return "HISTORICAL"
        if not set(d.refs)<=self.eligible:
            return "DENIED"
        actual=self.support_descriptor(d)
        if actual is None:
            return "UNAVAILABLE"
        return "LOCAL_MATCH" if actual==d.commitment else "CONFLICT"


def _retirement(value):
    if value is None:
        return b"null"
    return join((b"[",token(value[0]),b",",number(value[1]),b"]"))


def batch_bytes(s,batches,catalog):
    """Fixed ML1 lesson schema only, no generic codec change."""
    m=current()
    outer=[b"["]
    for i,b in enumerate(batches):
        if i:
            outer.append(b",")
        first=catalog.get(s,b[0],b[3][0][0])
        outer.extend((b"[",number(b[0]),b",",first.origin_token,b",false,["))
        for k,r in enumerate(b[3]):
            if k:
                outer.append(b",")
            d=catalog.get(s,b[0],r[0])
            m.model("e21.alias")
            outer.extend((b"[",d.q_token,b",",number(d.weight),b",",
                _vector(d.codes),b",",_vector(d.ordinals),b",",d.commitment_token,
                b",",_retirement(r[5]),b"]"))
        outer.append(b"]]")
    outer.append(b"]")
    return join(outer,ml.MAX_ENVELOPE)


def plan_artifact(plan,s,catalog):
    """Original NC1 canonical emission, specializing only the lesson rows."""
    m=current()
    m.model("size.sort",len(plan)**2)
    m.reserve(512)
    parts=[b"{"]
    seen={}
    for i,k in enumerate(sorted(plan)):
        if i:
            parts.append(b",")
        v=plan[k]
        parts.extend((mc.wire(k),b":"))
        if k=="candidates":
            m.model("e22.frame",len(v)*6+2)
            parts.append(b"[")
            for idx,row in enumerate(v):
                if idx:
                    parts.append(b",")
                d=catalog.get(s,row["origin_cycle"],row["q"])
                need(row["origin_mc1_sha256"]==d.origin and row["support_sha256"]==d.commitment and
                     row["status"] in STATUS and row["increment"] in (None,2,4,6),"plan descriptor binding")
                m.model("e21.alias")
                inc=b"null" if row["increment"] is None else number(row["increment"])
                parts.extend((b'{"increment":',inc,b',"origin_cycle":',number(d.cut),
                    b',"origin_mc1_sha256":',d.origin_token,b',"q":',d.q_token,
                    b',"status":',token(row["status"]),b',"support_sha256":',
                    d.commitment_token,b"}"))
            parts.append(b"]")
        else:
            m.model("e21.lookup",8)
            entry=seen.get(id(v))
            if entry is not None and entry[0] is v:
                m.model("e21.alias")
                raw=entry[1]
            else:
                raw=mc.wire(v)
                seen[id(v)]=(v,raw)
            parts.append(raw)
    parts.append(b"}")
    return stream_hash(parts,"NC1_PLAN")
