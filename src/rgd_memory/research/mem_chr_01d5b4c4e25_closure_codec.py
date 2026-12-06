"""Canonical minimal-spelling admission and exact shared commitments.

Finite fixture domain only. Preserve canonical byte identity and the
retained semantic validator; no caller qualification token or status reuse.
"""
from __future__ import annotations
import hashlib
import json
import re
from dataclasses import replace
from .mem_chr_01d5b4c4e2_meter import current, need, MAX_STATE
from .mem_chr_01d5b4c4e24_fusion import FusionCatalog, ReviewDelta
from .mem_chr_01d5b4c4e22_lessons import (SAFE_RECORD, Descriptor, MAX_DESCRIPTORS,
                                        token, ResolvedView)
from . import mem_chr_01d5b4c4e2_mc as mc
from . import mem_chr_01d5b4c4e2_ml as ml

DELIMS=re.compile(rb'[\[\]{},]')


def canonical_input(raw,limit,*,depth,arrays_only=False,spans=False):
    """JSON grammar + sorted keys + exact minimum native spelling length.

    On this unsigned integer / unescaped ASCII token domain every allowed
    JSON atom has a unique shortest spelling. Whitespace or escape syntax
    only increases input length. Reject floats, signed ints, duplicate /
    unsorted keys, unsupported native types, and excessive nesting. Thus
    equality with the minimum length proves canonical bytes without
    allocating a second serialized copy. Raw delimiter scan is safe
    because admitted token strings cannot contain structural delimiters.
    """
    m=current()
    need(type(raw) is bytes and 0<len(raw)<=limit<=MAX_STATE and
         depth in (8,24),"canonical input bound")
    m.model("parse.bytes",len(raw))
    m.model("e24.span_scan",len(raw))
    m.model("e25.domain_walk",len(raw))
    m.reserve(2*len(raw)+depth*24)
    stack=[]
    locations={}
    for match in DELIMS.finditer(raw):
        m.model("e24.delimiter",1)
        c=raw[match.start()]
        if c in (91,123):
            need(not arrays_only or c==91,"array-only domain")
            path=(*stack[-1][0],stack[-1][1]) if stack else ()
            stack.append([path,0,match.start(),c])
            need(len(stack)<=depth+1,"input nesting")
        elif c in (93,125):
            need(bool(stack) and stack[-1][3]==c-2,"delimiter balance")
            path,_,start,kind=stack.pop()
            if spans and kind==91 and ((len(path)==4 and path[:3]==(1,1,2)) or
                (len(path)==6 and path[:3]==(1,1,2) and path[4]==3)):
                need(len(locations)<12,"span count")
                locations[path]=(start,match.end())
        else:
            need(bool(stack),"delimiter comma")
            stack[-1][1]+=1
    need(not stack,"input nesting")
    def integer(s):
        m.model("e24.lex_integer",len(s))
        need(0<len(s)<=78 and s[0]!="-" and 0<=int(s)<1<<256,"integer spelling")
        return int(s)
    def invalid(_):
        raise ValueError("unsupported numeric spelling")
    def pairs(items):
        need(not arrays_only and len(items)<=64,"object domain")
        m.model("e25.object_order",2*sum(len(k) for k,_ in items)+len(items))
        need(all(items[i-1][0]<items[i][0] for i in range(1,len(items))),
             "duplicate/unsorted key")
        return dict(items)
    obj=json.loads(raw.decode("ascii"),parse_int=integer,parse_float=invalid,
                   parse_constant=invalid,object_pairs_hook=pairs)
    def shortest(v,level=0):
        need(level<=depth,"input depth")
        if v is None:
            return 4
        if type(v) is bool:
            return 4 if v else 5
        if type(v) is int:
            need(0<=v<1<<256,"unsigned integer")
            return len(str(v))
        if type(v) is str:
            need(len(v)<=256 and SAFE_RECORD.fullmatch(v) is not None,"ASCII domain")
            return len(v)+2
        if type(v) is list:
            need(len(v)<=64,"array bound")
            return 2+max(0,len(v)-1)+sum(shortest(x,level+1) for x in v)
        if type(v) is dict:
            need(not arrays_only and len(v)<=64,"object bound")
            return 2+max(0,len(v)-1)+sum(shortest(k,level+1)+1+
                       shortest(x,level+1) for k,x in v.items())
        raise ValueError("unsupported native value")
    need(shortest(obj)==len(raw),"non-minimal canonical bytes")
    need(type(obj) is (list if arrays_only else dict),"input root")
    return obj,locations


class SharedCatalog(FusionCatalog):
    def __init__(self,aliases):
        super().__init__(aliases)
        self.token_pool={}
        self.token_bytes=0

    def quoted(self,v,cycle):
        m=current()
        need(type(v) is str and len(v)<=256,"descriptor token")
        m.model("e25.token_lookup",len(v))
        if v in self.token_pool:
            m.model("e21.alias")
            return self.token_pool[v]
        raw=token(v)
        n=len(v)+len(raw)
        if len(self.token_pool)<32 and self.token_bytes+n<=4096:
            m.own("descriptor_token",n,cycle)
            self.token_pool[v]=raw
            self.token_bytes+=n
        return raw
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
            refs=tuple(self.aliases.ref(s["life"],scope,x,s["cycle"]) for x in rr)
            episodes=tuple(self.aliases.episode(s["life"],x,s["cycle"]) for x in ee)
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
        qt,ot=self.quoted(q,s['cycle']),self.quoted(origin,s['cycle'])
        ht=self.quoted(commitment,s['cycle']) if commitment is not None else None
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
        ht=self.quoted(h,s['cycle'])
        m.own("resolved_commitment",len(h)+len(ht),s["cycle"])
        d=replace(d,commitment=h,commitment_token=ht)
        self.items[(d.cut,d.q)]=d
        m.lesson_event("BIND",s["cycle"],d.cut,d.q,sha256=h)
        return d

    def admit_witness(self,s,d,origin):
        """New descriptor from private checked review delta only."""
        m=current()
        need(type(d) is ReviewDelta and d.cut==s["cycle"] and d.scope==s["scope"] and
             (d.cut,d.q) not in self.items,"review witness binding")
        ml.hex_digest(origin)
        m.model("e24.witness",len(d.codes)+len(d.ordinals))
        # Immutable fields already checked in review_rows and exact gate;
        # avoid resolving them for a second time. Tokens retained as in E22.
        from .mem_chr_01d5b4c4e22_lessons import token, MAX_DESCRIPTORS
        need(len(self.items)<MAX_DESCRIPTORS,"descriptor inventory")
        qt,ot=self.quoted(d.q,s['cycle']),self.quoted(origin,s['cycle'])
        n=128+len(s["life"])+len(s["arm"])+len(d.scope)+len(origin)+len(d.q)+ \
          sum(len(x)+4 for x in d.refs+d.episodes)+len(d.codes)+len(d.ordinals)+len(qt)+len(ot)
        m.own("resolved_descriptor",n,s["cycle"])
        out=Descriptor(s["life"],s["arm"],d.cut,d.scope,d.q,d.weight,d.codes,d.ordinals,
                       d.refs,d.episodes,origin,None,qt,ot,None)
        self.items[(d.cut,d.q)]=out
        m.lesson_event("RESOLVE",s["cycle"],d.cut,d.q,bytes=n)
        m.fusion("REVIEW_DESCRIPTOR",s["cycle"],cut=d.cut,q=d.q)
        return out


def support_record(kind,key,row):
    """One exact canonical record emission from the fixed qualified schema.

    Keys and their order are fixed, not reconstructed as intermediate
    punctuation/atom recipes. Scan only dynamic atoms for size/domain.
    Precharge shape traversal, dynamic text scanning, and all emitted
    bytes before constructing the output. No change to hash tariff.
    """
    m=current()
    need(type(row) is dict and type(key) is str,"support record")
    if kind=="slot":
        fields=("capture","kind","tier") if row["kind"]=="root" else (
                "capture","kind","mask","roots","tier","width")
        need(row["kind"] in ("root","factor") and set(row)==set(fields),"slot schema")
    else:
        fields=("cycle","episode","outcome","q","recorded_reason","refs","topic")
        need(kind=="trace" and key==row["episode"] and set(row)==set(fields),"trace schema")
    vals=[row[k] for k in fields]
    atoms=[key] if kind=="slot" else []
    for v in vals:
        if type(v) is list:
            need(len(v)<=12 and all(type(x) is str for x in v),"record vector")
            atoms.extend(v)
        else:
            atoms.append(v)
    m.model("e25.record_fields",len(fields)+len(atoms))
    m.model("e22.record_scan",sum(len(v) for v in atoms if type(v) is str))
    def size(v):
        if type(v) is str:
            need(len(v)<=256 and SAFE_RECORD.fullmatch(v) is not None,"record ASCII")
            return len(v)+2
        if type(v) is int:
            need(0<=v<=100,"record ordinal")
            return 1 if v<10 else 2 if v<100 else 3
        if v is None:
            return 4
        if type(v) is list:
            return 2+max(0,len(v)-1)+sum(size(x) for x in v)
        raise ValueError("record native type")
    n=2+len(fields)-1+sum(len(k)+3+size(row[k]) for k in fields)
    if kind=="slot":
        n+=3+size(key)
    need(0<n<=MAX_STATE,"support record size")
    m.model("emit.bytes",n)
    m.reserve(2*n)
    ordered={k:row[k] for k in fields}
    value=[key,ordered] if kind=="slot" else ordered
    raw=json.dumps(value,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
    need(len(raw)==n,"support exact length")
    return raw


class SharedView(ResolvedView):
    def fragment(self,kind,key,value):
        m=current()
        m.model("e21.lookup",len(kind)+len(key))
        ident=(kind,key)
        if ident in self.cache:
            m.model("e21.alias")
            return self.cache[ident]
        row=value[1] if kind=="slot" else value
        raw=support_record(kind,key,row)
        if len(self.cache)<16 and self.bytes+len(raw)<=8192:
            m.own("support_fragment",len(raw),self.s["cycle"])
            self.cache[ident]=raw
            self.bytes+=len(raw)
        return raw


def fork_review(preparts,parts,cycle):
    """Hash the exact common immutable prefix once, then fork SHA state."""
    m=current()
    need(type(preparts) is tuple and type(parts) is tuple and len(preparts)==len(parts)==5
         and all(preparts[i] is parts[i] for i in range(3)),"review prefix identity")
    prefix=preparts[:3]
    shared=sum(len(x) for x in prefix)
    a=sum(len(x) for x in preparts)
    b=sum(len(x) for x in parts)
    need(0<shared<min(a,b)<=mc.MAX_COMPACT and max(a,b)<=mc.MAX_COMPACT,
         "forked compact bound")
    # Same per-byte hash tariff, only bytes actually processed once.
    # Both digests cover the complete original byte streams.
    m.model("e24.fragments",len(preparts)+len(parts))
    m.model("e21.stream",len(preparts)+len(parts)-3)
    m.model("hash.bytes",a+b-shared)
    m.model("e25.hash_copy",1)
    m.reserve(192)
    base=hashlib.sha256()
    for x in prefix:
        base.update(x)
    other=base.copy()
    for x in preparts[3:]:
        base.update(x)
    for x in parts[3:]:
        other.update(x)
    h1={"bytes":a,"sha256":base.hexdigest()}
    h2={"bytes":b,"sha256":other.hexdigest()}
    m.row["stream_events"].append({"kind":"PREFIT_MC1","parts":len(preparts),
                    "hashed_parts":len(preparts),"hashed_bytes":a,**h1})
    m.row["stream_events"].append({"kind":"CURRENT_MC1","parts":len(parts),
                    "hashed_parts":len(parts)-3,"hashed_bytes":b-shared,**h2})
    m.row["closure_events"].append({"kind":"HASH_FORK","cycle":cycle,
        "shared_bytes":shared,"shared_parts":3,"prefit_bytes":a,"current_bytes":b})
    # Publish both completed boundary artifacts before any later charge
    # can deny a mark. Partial hash reservation emits neither artifact.
    m.row["artifacts"]["prefit_MC1"]=h1
    m.row["artifacts"]["current_MC1"]=h2
    return h1,h2
