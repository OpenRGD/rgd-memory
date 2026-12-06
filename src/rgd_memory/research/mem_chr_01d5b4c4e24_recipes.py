"""Fused immutable support-record recipes, without intermediate row buffers.

Every dynamic atom is checked and emitted on first use; exact string
keys and typed numbers, never hashes, identify tokens. Fresh support
qualification and E22 exact commitment snapshot checks remain intact.
The final support hash covers every original canonical byte in order.
"""
from __future__ import annotations

import hashlib
from .mem_chr_01d5b4c4e2_meter import current, need, MAX_STATE, MAX_BUFFER
from .mem_chr_01d5b4c4e22_lessons import (ResolvedView,token,number,NUM,
    _freeze,MAX_COMMITMENTS,MAX_SNAPSHOT_BYTES)
from . import mem_chr_01d5b4c4e2_legacy as old

# Fixed structural grammar; static values never constructed from caller
# strings. Dynamic values still use the retained checked token emitter.
STATIC={v:('"'+v+'"').encode("ascii") for v in
        ("ML1-support","M0","M1","M2","M3","M4","root","factor","HOT","COLD",
         "OK","FAIL","SCHEDULED_TASK","x","y","z","xy","xz","yz")}


class TokenPool:
    def __init__(self):
        self.items={}
        self.bytes=0

    def atom(self,v,cycle):
        m=current()
        if v is None:
            m.model("e21.atom_static",4)
            return b"null"
        if type(v) is int:
            return number(v)
        need(type(v) is str and len(v)<=256,"support atom")
        m.model("e24.token_lookup",len(v))
        if v in STATIC:
            raw=STATIC[v]
            m.model("e21.atom_static",len(raw))
            return raw
        if v in self.items:
            raw=self.items[v]
            m.model("e21.atom_hit",len(raw))
            return raw
        raw=token(v)
        # Exact token strings and encoded bytes are both logically charged.
        n=len(v)+len(raw)
        if len(self.items)<64 and self.bytes+n<=4096:
            m.model("e24.token_store",n)
            m.own("support_atom",n,cycle)
            self.items[v]=raw
            self.bytes+=n
        return raw


def hash_recipe(parts,kind):
    """Same streaming/hash tariffs as E21, larger finite part inventory."""
    m=current()
    need(type(parts) in (list,tuple) and 0<len(parts)<=512 and
         all(type(x) is bytes and x or type(x) is memoryview and x.readonly and
             type(x.obj) is bytes and len(x)>0 for x in parts),"recipe parts")
    n=sum(len(x) for x in parts)
    need(0<n<=MAX_STATE,"recipe byte bound")
    m.model("e21.stream",len(parts))
    m.model("hash.bytes",n)
    m.reserve(64+4*len(parts))
    h=hashlib.sha256()
    for x in parts:
        h.update(x)
    digest=h.hexdigest()
    m.row["stream_events"].append({"kind":kind,"parts":len(parts),
                                    "bytes":n,"sha256":digest})
    return {"bytes":n,"sha256":digest}


def vector_parts(values,pool,cycle):
    m=current()
    need(type(values) in (tuple,list) and len(values)<=12,"support vector bound")
    m.model("e24.support_recipe",len(values))
    out=[b"["]
    for i,x in enumerate(values):
        if i:
            out.append(b",")
        out.append(pool.atom(x,cycle))
    out.append(b"]")
    return tuple(out)


class FusedSupportView(ResolvedView):
    def __init__(self,s,catalog,pool):
        super().__init__(s,catalog)
        self.pool=pool
        self.recipes={}
        self.recipe_bytes=0

    def record(self,kind,key,row):
        m=current()
        m.model("e21.lookup",len(kind)+len(key))
        ident=(kind,key)
        if ident in self.recipes:
            m.model("e21.alias")
            return self.recipes[ident]
        cycle=self.s["cycle"]
        atom=lambda x:self.pool.atom(x,cycle)
        if kind=="slot":
            factor=row["kind"]=="factor"
            fields={"capture","kind","tier","mask","roots","width"} if factor else {"capture","kind","tier"}
            need(type(key) is str and type(row) is dict and set(row)==fields and
                 row["kind"] in ("root","factor"),"support slot shape")
            m.model("e24.support_recipe",len(fields))
            parts=[b"[",atom(key),b',{"capture":',atom(row["capture"]),
                   b',"kind":',atom(row["kind"])]
            if factor:
                parts.extend((b',"mask":',atom(row["mask"]),b',"roots":',
                              *vector_parts(row["roots"],self.pool,cycle)))
            parts.extend((b',"tier":',atom(row["tier"])))
            if factor:
                parts.extend((b',"width":',atom(row["width"])))
            parts.append(b"}]")
        else:
            need(kind=="trace" and key==row["episode"] and set(row)==
                 {"cycle","episode","outcome","q","recorded_reason","refs","topic"},
                 "support trace shape")
            m.model("e24.support_recipe",len(row))
            parts=[b'{"cycle":',atom(row["cycle"]),b',"episode":',atom(row["episode"]),
                   b',"outcome":',atom(row["outcome"]),b',"q":',atom(row["q"]),
                   b',"recorded_reason":',atom(row["recorded_reason"]),
                   b',"refs":',*vector_parts(row["refs"],self.pool,cycle),
                   b',"topic":',atom(row["topic"]),b"}"]
        result=tuple(parts)
        n=sum(len(x) for x in result)+4*len(result)
        if len(self.recipes)<16 and self.recipe_bytes+n<=8192:
            # Reserve the full canonical byte count conservatively even
            # when atoms are shared; descriptor bytes are extra.
            m.own("support_recipe",n,cycle)
            self.recipes[ident]=result
            self.recipe_bytes+=n
        return result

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
        cycle=s["cycle"]
        atom=lambda x:self.pool.atom(x,cycle)
        m.model("e24.support_recipe",len(d.refs)+len(d.episodes)+6)
        parts=[b'["ML1-support",',atom(s["life"]),b",",atom(s["arm"]),b",",
               atom(d.cut),b",",d.q_token,b",",atom(d.weight),b",["]
        for i,r in enumerate(d.refs):
            if i:
                parts.append(b",")
            parts.extend(self.record("slot",r,s["slots"][r]))
        parts.append(b"],[")
        for i,t in enumerate(selected):
            if i:
                parts.append(b",")
            parts.extend(self.record("trace",t["episode"],t))
        parts.append(b"]]")
        h=hash_recipe(parts,"ML1_SUPPORT")["sha256"]
        if (entry is None and sig is not None and m.row["phase"]=="PRIOR" and
            len(self.catalog.snapshots)<MAX_COMMITMENTS and
            self.catalog.snapshot_bytes+n<=MAX_SNAPSHOT_BYTES and
            m.base_scratch+m.retained+m.phase_reserved+n<=MAX_BUFFER):
            m.own("commitment_snapshot",n,cycle)
            self.catalog.snapshots[k]=(sig,h,n,cycle)
            self.catalog.snapshot_bytes+=n
            m.lesson_event("DIGEST_STORE",cycle,d.cut,d.q,bytes=n,sha256=h)
        else:
            m.lesson_event("DIGEST_COMPUTE",cycle,d.cut,d.q,sha256=h)
        return h
