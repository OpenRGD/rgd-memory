"""Transition-owned exact MC1 projection and immutable support records.

Preserve the complete current semantic validator. Reuse a compact
projection only for the exact same immutable row and exact scope;
changed rows are projected normally. Identity is not digest equality.
"""
from __future__ import annotations
import json
from .mem_chr_01d5b4c4e2_meter import current, need, MAX_STATE
from .mem_chr_01d5b4c4e24_fusion import Aliases, project_context, _seq
from .mem_chr_01d5b4c4e25_closure_codec import SharedView, support_record, SAFE_RECORD
from . import mem_chr_01d5b4c4e2_mc as mc


class OwnedAliases(Aliases):
    def __init__(self):
        super().__init__()
        self.by_identity={}

    def ref(self,life,scope,c,cycle):
        value=super().ref(life,scope,c,cycle)
        key=id(value)
        if key not in self.by_identity:
            self._bind(key,value,scope,c,cycle)
        return value

    def episode(self,life,c,cycle):
        value=super().episode(life,c,cycle)
        key=id(value)
        if key not in self.by_identity:
            self._bind(key,value,None,c,cycle)
        return value

    def _bind(self,key,value,scope,c,cycle):
        if len(self.by_identity)<64:
            m=current()
            m.model("e26.owned_bind",1)
            m.own("alias_identity",32,cycle)
            self.by_identity[key]=(value,scope,c)

    def _owned(self,life,scope,value,cycle):
        self.identity(life)
        need(type(value) is str,"owned alias type")
        current().model("e26.owned_lookup",1)
        record=self.by_identity.get(id(value))
        if record is not None and record[0] is value and record[1]==scope:
            return record[2]
        return None

    def code(self,life,scope,r,cycle):
        found=self._owned(life,scope,r,cycle)
        if found is not None:
            return found
        return super().code(life,scope,r,cycle)

    def ordinal(self,life,e,cycle):
        found=self._owned(life,None,e,cycle)
        if found is not None:
            return found
        return super().ordinal(life,e,cycle)


class ContextWitness:
    def __init__(self):
        self.scope=None
        self.life=None
        self.slots={}
        self.window={}
        self.traces={}
        self.eligible=None

    def bind(self,s,packed):
        m=current()
        need(s["review"] is None and packed[-1] is None and
             len(s["slots"])==len(packed[7]) and
             len(s["window"])==len(packed[8]) and len(s["traces"])==len(packed[9]),
             "context witness shape")
        self.life,self.scope=s["life"],s["scope"]
        count=len(s["slots"])+len(s["window"])+len(s["traces"])+1
        m.model("e26.owned_bind",count)
        m.own("compact_row_witness",48*count,s["cycle"])
        # Direct prior inverse constructed the slot dictionary in packed order.
        self.slots={r:(row,part) for (r,row),part in zip(s["slots"].items(),packed[7])}
        self.window={row["cycle"]:(row,part) for row,part in zip(s["window"],packed[8])}
        self.traces={row["cycle"]:(row,part) for row,part in zip(s["traces"],packed[9])}
        self.eligible=(s["eligible_refs"],packed[6])

    def project(self,s,a):
        if self.life!=s["life"] or self.scope!=s["scope"]:
            return project_context(s,a)
        m=current()
        m.model("mc.pack")
        mc.check_state(s)
        life,cycle,scope=s["life"],s["cycle"],s["scope"]
        need(type(s["arm"]) is str and type(s["profile"]) is str and
             s["review"] is None and type(s["catalog"]) is list and
             all(type(x["id"]) is str and type(x["truth"]) is int for x in s["catalog"]),
             "omitted native fields")
        m.model("e24.project",len(s["eligible_refs"])+len(s["slots"])+len(s["window"])+len(s["traces"]))
        code=lambda r:a.code(life,scope,r,cycle)
        reused=0
        slots=[]
        for r,row in s["slots"].items():
            m.model("e26.owned_lookup",1)
            old=self.slots.get(r)
            if old is not None and old[0] is row:
                slots.append(old[1])
                reused+=1
                continue
            c=code(r)
            need(type(row["capture"]) is int and type(row["tier"]) is str and
                 type(row["kind"]) is str and (row["kind"]=="root")== (c<=5),
                 "slot omitted fields")
            out=[c,mc.TIERS.index(row["tier"])]
            if c>5:
                out.extend((row["width"],row["mask"],[code(x) for x in row["roots"]]))
            slots.append(out)
        m.model("size.sort",len(slots)**2)
        slots.sort(key=lambda r:r[0])
        def win(row):
            w=[row[k] for k in ("cycle","topic","outcome","q")]
            need(type(w[0]) is int and all(type(x) is str for x in w[1:]),"window native fields")
            return w
        windows=[]
        for w in s["window"]:
            m.model("e26.owned_lookup",1)
            old=self.window.get(w["cycle"])
            if old is not None and old[0] is w:
                windows.append(old[1]); reused+=1
            else:
                windows.append(win(w))
        traces=[]
        for t in s["traces"]:
            m.model("e26.owned_lookup",1)
            old=self.traces.get(t["cycle"])
            if old is not None and old[0] is t:
                traces.append(old[1]); reused+=1
            else:
                need(a.episode(life,t["cycle"],cycle)==t["episode"] and
                     (t["recorded_reason"] is None or type(t["recorded_reason"]) is str),"trace identity")
                traces.append(win(t)+[[code(r) for r in t["refs"]],t["recorded_reason"]])
        m.model("e26.owned_lookup",len(s["eligible_refs"]))
        if self.eligible is not None and s["eligible_refs"]==self.eligible[0]:
            eligible=self.eligible[1]
            reused+=1
        else:
            eligible=[code(r) for r in s["eligible_refs"]]
        packed=["MC1",life,s["arm"],s["world_count"],cycle,s["last_review_cycle"],
                eligible,slots,windows,traces,None]
        m.fusion("DIRECT_PROJECT",cycle,slots=len(slots),traces=len(traces))
        if reused:
            m.nine("COMPACT_ROW_REUSE",cycle,count=reused)
        return packed


def _measure(v,depth=0):
    """Single exact length walk, no intermediate grammar parts."""
    m=current()
    need(depth<=12,"owned array depth")
    if type(v) is list:
        need(len(v)<=64,"owned array width")
        m.model("e26.owned_array",len(v))
        return 2+max(0,len(v)-1)+sum(_measure(x,depth+1) for x in v)
    if type(v) is int:
        need(0<=v<=100,"owned integer")
        return len(str(v))
    if type(v) is str:
        m.model("e22.record_scan",len(v))
        need(len(v)<=256 and SAFE_RECORD.fullmatch(v) is not None,"owned token")
        return len(v)+2
    if v is None:
        return 4
    if type(v) is bool:
        return 4 if v else 5
    raise ValueError("owned array atom")


def direct_array(value,limit):
    """One native canonical emission from owned MC1 arrays only."""
    m=current()
    need(type(value) is list,"owned array")
    n=_measure(value)
    need(0<n<=limit<=MAX_STATE,"owned array bound")
    m.model("emit.bytes",n)
    m.reserve(2*n)
    raw=json.dumps(value,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
    need(len(raw)==n,"owned canonical length")
    return raw


class OwnedSupportView(SharedView):
    def fragment(self,kind,key,value):
        m=current()
        ident=(kind,key)
        row=value[1] if kind=="slot" else value
        pool=self.catalog.shared_records
        m.model("e26.owned_lookup",1)
        old=pool.get(ident)
        if old is not None and old[0] is row and old[2]==self.s["scope"]:
            m.model("e21.alias")
            return old[1]
        # Parent retains a per-view canonical cache and charges encoding.
        raw=super().fragment(kind,key,value)
        if ident not in pool and len(pool)<16 and ident in self.cache:
            m.model("e26.owned_bind",1)
            m.own("support_record_identity",48,self.s["cycle"])
            pool[ident]=(row,raw,self.s["scope"])
        return raw
