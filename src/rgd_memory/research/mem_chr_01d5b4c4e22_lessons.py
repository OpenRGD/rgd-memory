"""Resolved immutable metadata and pure commitment reuse, one transition.

No persisted cache or reuse of eligibility/status/authority. A fresh support
view must qualify exact scope, readable closure and ordered trace content.
Only an exact typed snapshot of every digest input permits reuse.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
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
        self.fragment_pool={}
        self.fragment_bytes=0

    def resolve(self,s,cut,scope,origin,q,weight,codes,ordinals,commitment):
        m=current()
        m.model("e22.resolve",len(codes) + len(ordinals) if type(codes) is list and type(ordinals) is list else 0)
        need(cut in ml.CUTS and type(cut) is int and scope==ml.origin_scope(s,cut),"descriptor scope")
        need(type(q) is str and q in ("x","y","z"),"lesson topic")
        mc.integer(weight,0,100)
        rr=mc.sequence(codes)
        need(bool(rr) and all(type(x) is int and 1<=x<=10 for x in rr) and
             len(set(rr))==len(rr) and
             all((cut-1)//6*6+1+(x-1)%5<=cut for x in rr),"reference codes")
        refs=tuple(mc.ref_value(scope,x) for x in rr)
        episodes=tuple(ml.episodes_for(s,cut,ordinals))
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
                    d=self.resolve(s,cut,scope,origin,q,w,codes,ordinals,h)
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


def _string_vector(values):
    parts=[b"["]
    _separated(parts,[token(x) for x in values])
    parts.append(b"]")
    return join(parts)


def _row_snapshot(kind,key,row):
    """Fixed schema typed immutable projection, including every hashed field."""
    m=current()
    need(type(row) is dict and type(key) is str,"support row type")
    if kind=="slot":
        is_factor=row["kind"]=="factor"
        fields={"capture","kind","tier","mask","roots","width"} if is_factor else {"capture","kind","tier"}
        need(set(row)==fields and row["kind"] in ("root","factor") and
             type(row["capture"]) is int and type(row["kind"]) is str and
             type(row["tier"]) is str,"slot shape")
        roots=row.get("roots",[])
        need(type(roots) is list and all(type(x) is str for x in roots),"slot roots")
        if is_factor:
            need(type(row["width"]) is int and type(row["mask"]) is str,"factor fields")
        n=64+len(key)+sum(len(x)+4 for x in roots)+len(row.get("mask",""))
        m.model("e22.row_snapshot",n)
        m.reserve(n)
        sig=(kind,key,row["capture"],row["kind"],row["tier"])
        if is_factor:
            sig+= (row["mask"],tuple(roots),row["width"])
    else:
        need(kind=="trace" and set(row)=={"cycle","episode","outcome","q",
                         "recorded_reason","refs","topic"} and
             type(row["cycle"]) is int and all(type(row[x]) is str for x in
                         ("episode","outcome","q","topic")) and
             (row["recorded_reason"] is None or type(row["recorded_reason"]) is str) and
             type(row["refs"]) is list and all(type(x) is str for x in row["refs"]) and
             key==row["episode"],"trace shape")
        n=96+len(key)+sum(len(x)+4 for x in row["refs"])
        m.model("e22.row_snapshot",n)
        m.reserve(n)
        sig=(kind,key,row["cycle"],row["outcome"],row["q"],row["recorded_reason"],
             tuple(row["refs"]),row["topic"])
    return sig,n


def _row_bytes(kind,key,row):
    """Only these two qualified ML1 support record schemas."""
    if kind=="slot":
        parts=[b"[",token(key),b',{"capture":',number(row["capture"]),
               b',"kind":',token(row["kind"])]
        if row["kind"]=="factor":
            parts.extend((b',"mask":',token(row["mask"]),b',"roots":',
                          _string_vector(row["roots"])))
        parts.extend((b',"tier":',token(row["tier"])))
        if row["kind"]=="factor":
            parts.extend((b',"width":',number(row["width"])))
        parts.append(b"}]")
        return join(parts)
    reason=b"null" if row["recorded_reason"] is None else token(row["recorded_reason"])
    return join((b'{"cycle":',number(row["cycle"]),b',"episode":',token(row["episode"]),
                 b',"outcome":',token(row["outcome"]),b',"q":',token(row["q"]),
                 b',"recorded_reason":',reason,b',"refs":',_string_vector(row["refs"]),
                 b',"topic":',token(row["topic"]),b"}"))


class ResolvedView(SupportView):
    def __init__(self,s,catalog):
        super().__init__(s)
        self.catalog=catalog
        self.local={}

    def _fragment(self,kind,key,row,d):
        m=current()
        m.model("e22.lookup",len(key)+len(kind))
        ident=(kind,key)
        # Within this owned read-only view, each resolved identity has one
        # exact row. No status is cached. Across views, compare all fields.
        if ident in self.local:
            m.model("e21.alias")
            return self.local[ident]
        sig,n=_row_snapshot(kind,key,row)
        entry=self.catalog.fragment_pool.get(ident)
        if entry is not None:
            prior,raw,oldn,cycle=entry
            m.model("e22.row_compare",oldn+n)
            if sig==prior:
                m.lesson_event("FRAGMENT_HIT",self.s["cycle"],d.cut,d.q,
                    domain=kind,ref=key,source_cycle=cycle,compared_bytes=n+oldn)
                self.local[ident]=raw
                return raw
        raw=_row_bytes(kind,key,row)
        total=n+len(raw)
        # Account both immutable typed signature and canonical byte fragment.
        # Do not silently overwrite an earlier context's value.
        if (entry is None and len(self.catalog.fragment_pool)<16 and
            self.catalog.fragment_bytes+total<=8192 and
            m.base_scratch+m.retained+m.phase_reserved+total<=MAX_BUFFER):
            m.own("resolved_support_fragment",total,self.s["cycle"])
            self.catalog.fragment_pool[ident]=(sig,raw,n,self.s["cycle"])
            self.catalog.fragment_bytes+=total
            m.lesson_event("FRAGMENT_STORE",self.s["cycle"],d.cut,d.q,
                           domain=kind,ref=key,bytes=total,snapshot_bytes=n)
            self.local[ident]=raw
        # A nonstored fragment remains phase-local. Avoid retaining an
        # unaccounted local object across phases.
        return raw

    def support_descriptor(self,d):
        m=current()
        m.model("ml.support")
        s=self.s
        need((d.life,d.arm,d.scope)==(s["life"],s["arm"],s["scope"]),"support scope")
        if self.exacts is None:
            self.exacts=old.exact_refs(s,m)
        else:
            m.model("e21.alias")
        if not set(d.refs)<=self.exacts or not set(d.episodes)<=set(self.traces):
            return None
        selected=[self.traces[e] for e in d.episodes]
        if (any(d.q not in t["topic"] for t in selected) or
            {t["outcome"] for t in selected}!={"OK","FAIL"} or
            set(d.refs)!=set().union(*(set(t["refs"]) for t in selected))):
            return "CONFLICT"
        # Exact prefix of the canonical hash payload. No generic re-encoding
        # of complete support records; every token/emission remains metered.
        header=join((b'["ML1-support",',token(s["life"]),b",",token(s["arm"]),
                     b",",number(d.cut),b",",d.q_token,b",",number(d.weight),b",["))
        m.model("e22.recipe",len(d.refs)+len(d.episodes)+4)
        parts=[header]
        _separated(parts,[self._fragment("slot",r,s["slots"][r],d) for r in d.refs])
        parts.append(b"],[")
        _separated(parts,[self._fragment("trace",t["episode"],t,d) for t in selected])
        parts.append(b"]]")
        recipe=tuple(parts)
        n=sum(len(x) for x in recipe)
        k=(d.cut,d.q)
        m.model("e22.lookup",2)
        entry=self.catalog.snapshots.get(k)
        if entry is not None:
            prior,h,oldn,cycle=entry
            # The entire canonical stream must be byte-identical. An
            # identical immutable object is exact equality, never a hash.
            m.model("e22.equal",n+oldn)
            if recipe==prior:
                m.lesson_event("DIGEST_HIT",s["cycle"],d.cut,d.q,
                    source_cycle=cycle,sha256=h,compared_bytes=n+oldn)
                return h
        h=stream_hash(recipe,"ML1_SUPPORT")["sha256"]
        # Only PRIOR can have a later context within this transition. Do
        # not allocate snapshots for newly admitted or final lessons.
        if (entry is None and m.row["phase"]=="PRIOR" and
            len(self.catalog.snapshots)<MAX_COMMITMENTS and
            self.catalog.snapshot_bytes+n<=MAX_SNAPSHOT_BYTES and
            m.base_scratch+m.retained+m.phase_reserved+n<=MAX_BUFFER):
            m.own("commitment_snapshot",n,s["cycle"])
            self.catalog.snapshots[k]=(recipe,h,n,s["cycle"])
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
