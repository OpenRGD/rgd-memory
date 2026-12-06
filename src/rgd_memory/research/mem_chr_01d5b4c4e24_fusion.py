"""Private, bounded typed witnesses and fixed canonical schemas.

No caller-supplied qualification token, no new wire format, no persistent
cache. Keep the retained semantic validator and deterministic review gate.
The same exact alias has one expanded value per Life/scope within a
transition. All materialization and modeled work remain charged.
"""
from __future__ import annotations

from dataclasses import dataclass
from .mem_chr_01d5b4c4e2_meter import current, need, MAX_STATE
from .mem_chr_01d5b4c4e21_fragments import stream_hash
from .mem_chr_01d5b4c4e22_lessons import SAFE_RECORD, _record, Catalog, Descriptor
from . import mem_chr_01d5b4c4e2_mc as mc
from . import mem_chr_01d5b4c4e2_ml as ml
from . import mem_chr_01d5b4c4e2_legacy as old
from . import mem_chr_01d5a as protocol


class Aliases:
    def __init__(self):
        self.life=None
        self.refs={}
        self.codes={}
        self.episodes={}
        self.ordinals={}

    def identity(self,life):
        need(type(life) is str and (self.life is None or self.life==life),"alias Life")
        if self.life is None:
            self.life=life

    def ref(self,life,scope,c,cycle):
        m=current()
        m.model("e24.alias_lookup",1)
        self.identity(life)
        need(type(c) is int and 1<=c<=10 and scope in
             (life+"-r1",life+"-r2"),"alias reference")
        k=(scope,c)
        if k not in self.refs:
            r=mc.ref_value(scope,c)
            # Exact inverse is checked once at creation, not once per use.
            need(mc.ref_code(scope,r)==c and len(self.refs)<20,"alias inverse")
            n=16+2*len(r)+len(scope)
            m.model("e24.alias_store",n)
            m.own("reference_alias",n,cycle)
            self.refs[k]=r
            self.codes[(scope,r)]=c
        return self.refs[k]

    def code(self,life,scope,r,cycle):
        m=current()
        self.identity(life)
        need(type(r) is str,"reference type")
        m.model("e24.alias_lookup",len(r))
        k=(scope,r)
        if k in self.codes:
            return self.codes[k]
        c=mc.ref_code(scope,r)
        need(self.ref(life,scope,c,cycle)==r,"reference inverse")
        return c

    def episode(self,life,c,cycle):
        m=current()
        self.identity(life)
        m.model("e24.alias_lookup",1)
        need(type(c) is int and 1<=c<=12,"episode ordinal")
        if c not in self.episodes:
            e=mc.episode_value(life,c)
            n=16+2*len(e)
            m.model("e24.alias_store",n)
            m.own("episode_alias",n,cycle)
            self.episodes[c]=e
            self.ordinals[e]=c
        return self.episodes[c]

    def ordinal(self,life,e,cycle):
        m=current()
        self.identity(life)
        need(type(e) is str,"episode identity")
        m.model("e24.alias_lookup",len(e))
        if e not in self.ordinals:
            prefix="e-"+life+"-"
            need(e.startswith(prefix) and e[len(prefix):] in
                 tuple(str(i) for i in range(1,13)),"episode identity")
            c=int(e[len(prefix):])
            need(self.episode(life,c,cycle)==e,"episode inverse")
        return self.ordinals[e]


def _seq(x,n=None,limit=12):
    need(type(x) is list and len(x)<=limit and (n is None or len(x)==n),
         "compact array shape")
    return x


def decode_context(packed,a):
    """Strict direct inverse for the complete no-review accepted MC1 domain.

    The retained semantic validator checks every reconstructed legacy
    field. Strict compact shape, native scalar types, sorted slot IDs
    and alias inverses replace the redundant decode->pack comparison.
    """
    m=current()
    m.model("mc.unpack")
    profile,life,arm,n,cycle,fence,eligible,slots,window,traces,review=_seq(packed,11)
    need(profile=="MC1" and type(arm) is str and arm in protocol.ARMS and
         type(n) is int and n in (8,16,32) and review is None and
         type(fence) is int and type(cycle) is int,"compact header")
    rev,scope=mc.context(life,cycle)
    m.model("e24.shape",len(eligible)+len(slots)+len(window)+len(traces)+11)
    def refs(values):
        return [a.ref(life,scope,c,cycle) for c in _seq(values)]
    out={}
    last=0
    for row in _seq(slots):
        _seq(row,limit=5)
        need(len(row) in (2,5),"slot arity")
        c,t=row[:2]
        need(type(c) is int and last<c<=10 and type(t) is int and 0<=t<=1,
             "canonical slot order/type")
        last=c
        ref=a.ref(life,scope,c,cycle)
        v={"kind":"root" if c<=5 else "factor",
           "capture":(rev-1)*6+1+(c-1)%5,"tier":mc.TIERS[t]}
        if c<=5:
            need(len(row)==2,"root arity")
        else:
            need(len(row)==5 and type(row[2]) is int and type(row[3]) is str,"factor arity/type")
            v.update(width=row[2],mask=row[3],roots=refs(row[4]))
        out[ref]=v
    def win(row):
        _seq(row,4)
        need(type(row[0]) is int and all(type(x) is str for x in row[1:]),"window native type")
        return dict(zip(("cycle","topic","outcome","q"),row))
    windows=[win(w) for w in _seq(window,limit=4)]
    trace_rows=[]
    for row in _seq(traces,limit=4):
        _seq(row,6)
        need(row[5] is None or type(row[5]) is str,"trace reason type")
        t=win(row[:4])
        t.update(episode=a.episode(life,t["cycle"],cycle),
                 refs=refs(row[4]),recorded_reason=row[5])
        trace_rows.append(t)
    s={"profile":old.PROFILE,"life":life,"arm":arm,"world_count":n,
       "catalog":[{"id":q,"truth":old.mask_for(n,q)} for q in old.QIDS],
       "cycle":cycle,"revision":rev,"scope":scope,"last_review_cycle":fence,
       "eligible_refs":refs(eligible),"slots":out,"window":windows,
       "traces":trace_rows,"review":None}
    mc.check_state(s)
    m.fusion("DIRECT_PRIOR",cycle,slots=len(out),traces=len(trace_rows))
    return s


def project_context(s,a):
    """Construct canonical MC1 from one complete legacy-state validation.

    All omitted fields (catalog, scope, revision, capture, episode,
    root/factor kind) are fixed by the retained validator and strict
    alias inverses. All retained fields are copied in exact order.
    """
    m=current()
    m.model("mc.pack")
    mc.check_state(s)
    life,cycle,scope=s["life"],s["cycle"],s["scope"]
    need(type(s["arm"]) is str and type(s["profile"]) is str and
         s["review"] is None and type(s["catalog"]) is list and
         all(type(x["id"]) is str and type(x["truth"]) is int for x in s["catalog"]),
         "omitted native fields")
    m.model("e24.project",len(s["eligible_refs"])+len(s["slots"])+len(s["window"])+len(s["traces"]))
    def code(r):
        return a.code(life,scope,r,cycle)
    slots=[]
    for r,row in s["slots"].items():
        c=code(r)
        need(type(row["capture"]) is int and type(row["tier"]) is str and
             type(row["kind"]) is str and (row["kind"]=="root")== (c<=5),
             "slot omitted fields")
        out=[c,mc.TIERS.index(row["tier"])]
        if c>5:
            out.extend((row["width"],row["mask"],[code(x) for x in row["roots"]]))
        slots.append(out)
    # Sorting by integer aliases instead of repeatedly reconstructing IDs.
    m.model("size.sort",len(slots)**2)
    slots.sort(key=lambda r:r[0])
    def win(row):
        w=[row[k] for k in ("cycle","topic","outcome","q")]
        need(type(w[0]) is int and all(type(x) is str for x in w[1:]),"window native fields")
        return w
    traces=[]
    for t in s["traces"]:
        need(a.episode(life,t["cycle"],cycle)==t["episode"] and
             (t["recorded_reason"] is None or type(t["recorded_reason"]) is str),"trace identity")
        traces.append(win(t)+[[code(r) for r in t["refs"]],t["recorded_reason"]])
    packed=["MC1",life,s["arm"],s["world_count"],cycle,s["last_review_cycle"],
            [code(r) for r in s["eligible_refs"]],slots,[win(w) for w in s["window"]],traces,None]
    m.fusion("DIRECT_PROJECT",cycle,slots=len(slots),traces=len(traces))
    return packed


def _parts(value,parts,depth=0,objects=False):
    """Finite canonical grammar, no general JSON support or repeated buffers."""
    m=current()
    need(depth<=24 and len(parts)<=2048,"grammar bound")
    if type(value) is list:
        need(len(value)<=64,"grammar list")
        m.model("e24.grammar",len(value))
        parts.append("[")
        for i,v in enumerate(value):
            if i:
                parts.append(",")
            _parts(v,parts,depth+1,objects)
        parts.append("]")
    elif type(value) is dict and objects:
        # Only the internally constructed finite NC1 plan uses objects.
        need(len(value)<=32 and all(type(k) is str for k in value),"grammar object")
        m.model("e24.grammar",len(value))
        m.model("size.sort",len(value)**2)
        parts.append("{")
        for i,k in enumerate(sorted(value)):
            if i:
                parts.append(",")
            parts.extend(((k,),":"))
            _parts(value[k],parts,depth+1,objects)
        parts.append("}")
    else:
        need(type(value) in (str,int,bool,type(None)),"grammar atom")
        parts.append((value,))


def emit(parts,limit):
    """The E22 one-record algorithm extended to bounded array/plan grammar.

    Same scan, emission and byte tariffs; precharge the scan and validate
    scalar domains before one materialization. Boolean is distinct from int.
    """
    m=current()
    need(0<len(parts)<=2048,"record part bound")
    work=sum(len(p) if type(p) is str else len(p[0])+4 if type(p[0]) is str
             else 8 for p in parts)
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
        elif type(v) is bool:
            n+=4 if v else 5
        elif type(v) is int:
            need(0<=v<=100,"finite integer")
            n+=1 if v<10 else 2 if v<100 else 3
        else:
            need(type(v) is str and len(v)<=256 and SAFE_RECORD.fullmatch(v) is not None,
                 "finite ASCII atom")
            n+=len(v)+2
    need(0<n<=limit<=MAX_STATE,"canonical output bound")
    m.model("e22.record_emit",len(parts))
    m.model("emit.bytes",n)
    m.reserve(2*n)
    raw="".join(p if type(p) is str else "null" if p[0] is None else
                ("true" if p[0] else "false") if type(p[0]) is bool else
                str(p[0]) if type(p[0]) is int else '"'+p[0]+'"' for p in parts).encode("ascii")
    need(len(raw)==n,"canonical length")
    return raw


def canonical(value,limit,*,objects=False):
    parts=[]
    _parts(value,parts,objects=objects)
    return emit(parts,limit)


def layer(parts,kind,limit):
    """Owned immutable fragments; hash at the boundary, defer composition."""
    m=current()
    need(type(parts) is tuple and 0<len(parts)<=32,"layer parts")
    m.model("e24.fragments",len(parts))
    n=sum(len(x) for x in parts)
    need(n<=limit,"layer size")
    return stream_hash(parts,kind)


def materialize(parts,limit):
    m=current()
    need(type(parts) is tuple and 0<len(parts)<=32,"commit fragments")
    n=sum(len(x) for x in parts)
    need(n<=limit,"commit bound")
    m.model("e24.fragments",len(parts))
    m.model("e21.compose",n)
    m.model("emit.bytes",n)
    m.reserve(n)
    out=b"".join(parts)
    need(len(out)==n,"commit exact size")
    return out


@dataclass(frozen=True)
class ReviewDelta:
    cut:int
    scope:str
    q:str
    weight:int
    codes:tuple
    ordinals:tuple
    refs:tuple
    episodes:tuple


def review_rows(s,proposal,a):
    """Once-checked review inverse; descriptor receives the same typed witness."""
    m=current()
    cut=s["cycle"]
    seen=set()
    out=[]
    need(type(proposal) is dict and set(proposal)=={"scope","cycle","shuffled","assignments"}
         and proposal["scope"]==s["scope"] and type(proposal["cycle"]) is int
         and proposal["cycle"]==cut and proposal["shuffled"] is False
         and type(proposal["assignments"]) is list and 1<=len(proposal["assignments"])<=3,
         "review delta shape")
    m.model("e22.review_delta",len(proposal["assignments"]))
    for r in proposal["assignments"]:
        need(type(r) is dict and set(r)=={"q","weight","refs","episodes","tag","reminder","lesson"}
             and type(r["q"]) is str and r["q"] in ("x","y","z") and r["q"] not in seen
             and type(r["weight"]) is int and 0<=r["weight"]<=100
             and type(r["refs"]) is list and 1<=len(r["refs"])<=10
             and all(type(x) is str for x in r["refs"]) and len(set(r["refs"]))==len(r["refs"])
             and type(r["episodes"]) is list and 2<=len(r["episodes"])<=4
             and all(type(x) is str for x in r["episodes"]) and len(set(r["episodes"]))==len(r["episodes"])
             and r["tag"]=="REVISIT" and r["reminder"]=="CHECK_CONTEXT" and
             r["lesson"]=="TEST_CANDIDATE","review assignment")
        seen.add(r["q"])
        refs=tuple(r["refs"]);episodes=tuple(r["episodes"])
        codes=tuple(a.code(s["life"],s["scope"],x,cut) for x in refs)
        ordinals=tuple(a.ordinal(s["life"],x,cut) for x in episodes)
        need(all((cut-1)//6*6+1+(c-1)%5<=cut for c in codes) and
             all((cut-1)//6*6<c<=cut for c in ordinals),"review ordinal/scope")
        m.model("e24.witness",len(codes)+len(ordinals))
        n=64+sum(len(x)+4 for x in refs+episodes)+len(codes)+len(ordinals)
        m.own("review_delta",n,cut)
        out.append(ReviewDelta(cut,s["scope"],r["q"],r["weight"],codes,ordinals,refs,episodes))
    return tuple(out)


def review_splice(raw,fence,cut,rows):
    """One exact boundary scan; immutable shared compact prefix/suffix."""
    m=current()
    need(type(raw) is bytes and raw.startswith(b'["MC1",') and raw.endswith(b",null]")
         and type(fence) is int and 0<=fence<cut<=12,"review splice domain")
    m.model("e21.lex",len(raw))
    end=-1
    for _ in range(5):
        end=raw.find(b",",end+1)
        need(end>=0,"review prefix")
    start=end+1
    end=raw.find(b",",start)
    need(end>start,"review fence field")
    oldraw=str(fence).encode("ascii")
    m.model("e21.compare",len(oldraw)+end-start)
    need(raw[start:end]==oldraw,"review fence binding")
    newraw=canonical(cut,16)
    m.own("fence_bytes",len(newraw),cut)
    rraw=canonical([cut,False,[[r.q,r.weight,list(r.codes),list(r.ordinals)] for r in rows]],mc.MAX_COMPACT)
    m.own("review_bytes",len(rraw),cut)
    prefix=(memoryview(raw)[:start],newraw,memoryview(raw)[end:-5])
    return (*prefix,rraw,b"]"),(*prefix,b"null",b"]")


class FusionCatalog(Catalog):
    def __init__(self,aliases):
        super().__init__()
        self.aliases=aliases
        self.witnesses={}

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
        qt,ot=token(d.q),token(origin)
        n=128+len(s["life"])+len(s["arm"])+len(d.scope)+len(origin)+len(d.q)+ \
          sum(len(x)+4 for x in d.refs+d.episodes)+len(d.codes)+len(d.ordinals)+len(qt)+len(ot)
        m.own("resolved_descriptor",n,s["cycle"])
        out=Descriptor(s["life"],s["arm"],d.cut,d.scope,d.q,d.weight,d.codes,d.ordinals,
                       d.refs,d.episodes,origin,None,qt,ot,None)
        self.items[(d.cut,d.q)]=out
        m.lesson_event("RESOLVE",s["cycle"],d.cut,d.q,bytes=n)
        m.fusion("REVIEW_DESCRIPTOR",s["cycle"],cut=d.cut,q=d.q)
        return out
