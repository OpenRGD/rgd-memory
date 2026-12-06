"""Canonical bounded array scan, MC1 splicing and streaming exact hashes.

Only the finite UP1 array schema uses the array-only lexical path. The
existing generic E2 canonical codec remains unchanged. No caller-provided
validated token, mutable support cache or cross-context reuse.
"""
from __future__ import annotations

import hashlib
import json
import re
from .mem_chr_01d5b4c4e2_meter import current, need, MAX_STATE
from .mem_chr_01d5b4c4e21_meter import exact
from .mem_chr_01d5b4c4e21_canon import canonical
from . import mem_chr_01d5b4c4e2_mc as mc
from . import mem_chr_01d5b4c4e2_ml as ml
from . import mem_chr_01d5b4c4e2_legacy as old

# All admitted UP1 nested fields are arrays, canonical ASCII tokens,
# nonnegative bounded integers, booleans or null. No arbitrary JSON objects,
# floating point, escaped strings, or whitespace are needed by that schema.
TOKEN=re.compile(rb'\[|\]|,|"[A-Za-z0-9_.:/@-]*"|0|[1-9][0-9]{0,77}|true|false|null')


def parse_array(raw,limit):
    m=current()
    need(type(raw) is bytes and 0<len(raw)<=limit<=MAX_STATE,"array input bound")
    m.model("parse.bytes",len(raw))
    m.model("e21.lex",len(raw))
    m.reserve(2*len(raw))
    pos=depth=0
    while pos<len(raw):
        token=TOKEN.match(raw,pos)
        need(token is not None,"noncanonical array token")
        n=token.end()-pos
        m.model("e21.token",n)
        c=raw[pos]
        if c==91:
            depth+=1
            need(depth<=24,"array depth")
        elif c==93:
            depth-=1
            need(depth>=0,"array depth")
        elif c==34:
            need(n<=258,"string bound")
        elif 48<=c<=57:
            need(n<=78 and int(raw[pos:token.end()])<1<<256,"integer bound")
        pos=token.end()
    need(depth==0 and raw[0]==91,"array root")
    # JSON's grammar checks placement of commas and tokens. Lexical checks
    # already excluded noncanonical representations; no reserialization.
    value=json.loads(raw.decode("ascii"))
    need(type(value) is list,"array root")
    return value


def splice_review(raw,old_fence,cut,review_raw):
    """Replace only fields 5 and 10 of owned, qualified MC1 bytes."""
    m=current()
    need(type(raw) is bytes and raw.startswith(b'["MC1",') and
         raw.endswith(b",null]") and type(old_fence) is int and
         type(cut) is int and 0<=old_fence<cut<=12 and
         type(review_raw) is bytes and review_raw,"compact splice domain")
    # First six MC1 fields have known scalar grammar. All strings in this
    # prefix have already passed the qualified state/alias contract.
    m.model("e21.lex",len(raw))
    end=-1
    for _ in range(5):
        end=raw.find(b",",end+1)
        need(end>=0,"compact prefix")
    start=end+1
    end=raw.find(b",",start)
    need(end>start,"compact fence field")
    fence=canonical(old_fence)
    m.model("e21.compare",len(fence)+end-start)
    need(raw[start:end]==fence,"old fence binding")
    replacement=canonical(cut)
    n=start+len(replacement)+len(raw)-5-end+len(review_raw)+1
    need(n<=mc.MAX_COMPACT,"spliced compact bound")
    m.model("e21.compose",n)
    m.model("emit.bytes",n)
    m.reserve(2*n)
    out=b"".join((memoryview(raw)[:start],replacement,
                  memoryview(raw)[end:-5],review_raw,b"]"))
    need(len(out)==n,"compact splice size")
    return out


def episode_ordinal(life,ref):
    """Direct bounded inverse of the retained episode-value grammar."""
    m=current()
    m.model("mc.episode_code")
    need(type(ref) is str and type(life) is str,"episode type")
    m.model("e21.lookup",len(ref)+len(life))
    prefix=f"e-{life}-"
    need(ref.startswith(prefix),"unknown or cross-Life episode")
    suffix=ref[len(prefix):]
    need(suffix in ("1","2","3","4","5","6","7","8","9","10","11","12"),
         "episode ordinal")
    ordinal=int(suffix)
    need(exact(mc.episode_value(life,ordinal),ref),"episode identity")
    return ordinal


def stream_hash(parts,kind):
    """Hash exact canonical fragments without materializing the full value."""
    m=current()
    need(type(parts) in (list,tuple) and 0<len(parts)<=256 and
         all(type(x) is bytes or
             (type(x) is memoryview and x.readonly and type(x.obj) is bytes)
             for x in parts),"stream parts")
    n=sum(len(x) for x in parts)
    need(0<n<=MAX_STATE,"stream byte bound")
    m.model("e21.stream",len(parts))
    m.model("hash.bytes",n)
    m.reserve(64)
    h=hashlib.sha256()
    for x in parts:
        h.update(x)
    digest=h.hexdigest()
    m.row["stream_events"].append({"kind":kind,"parts":len(parts),
                                    "bytes":n,"sha256":digest})
    return {"bytes":n,"sha256":digest}


def _separated(parts,items):
    for i,raw in enumerate(items):
        if i:
            parts.append(b",")
        parts.append(raw)


class SupportView:
    """One read-only context; no previous-context support status can enter.

    The exact-ref set and immutable canonical slot/trace fragments are
    generated only on demand. A changed context gets a fresh view. The
    bounded cache never stores a mutable row or an authorization decision.
    """
    def __init__(self,s):
        m=current()
        m.model("e21.view",len(s["slots"])+len(s["traces"])+len(s["eligible_refs"]))
        m.reserve(512)
        self.s=s
        self.exacts=None
        self.traces={t["episode"]:t for t in s["traces"]}
        self.eligible=set(s["eligible_refs"])

    def fragment(self,kind,key,value):
        m=current()
        m.model("e21.lookup",len(kind)+len(key))
        ident=(kind,key)
        # Shared pure byte fragments, NOT a support status cache. A new
        # context must still independently qualify exact local closure.
        row=value[1] if kind=="slot" else value
        entry=m.support_pool.get(ident)
        if entry is not None and exact(entry[0],row):
            m.model("e21.alias")
            m.row["fragment_events"].append({"kind":"REUSE",
                "domain":kind,"from_generation":entry[2],
                "to_generation":self.s["cycle"],"bytes":len(entry[1])})
            return entry[1]
        raw=canonical(value)
        if len(m.support_pool)<16 and m.support_bytes+len(raw)<=8192:
            m.own("support_fragment",len(raw),self.s["cycle"])
            m.support_pool[ident]=(row,raw,self.s["cycle"])
            m.support_bytes+=len(raw)
            m.row["fragment_events"].append({"kind":"STORE",
                "domain":kind,"to_generation":self.s["cycle"],"bytes":len(raw)})
        return raw

    def _support(self,cut,q,weight,refs,episodes):
        m=current()
        m.model("ml.support")
        s=self.s
        need(s["scope"]==ml.origin_scope(s,cut),"support scope")
        if self.exacts is None:
            self.exacts=old.exact_refs(s,m)
        else:
            m.model("e21.alias")
        if not set(refs)<=self.exacts or not set(episodes)<=set(self.traces):
            return None
        selected=[self.traces[e] for e in episodes]
        if (any(q not in t["topic"] for t in selected) or
            {t["outcome"] for t in selected}!={"OK","FAIL"} or
            set(refs)!=set().union(*(set(t["refs"]) for t in selected))):
            return "CONFLICT"
        header=canonical(["ML1-support",s["life"],s["arm"],cut,q,weight])
        m.model("e21.copy",len(refs)+len(episodes)+4)
        parts=[memoryview(header)[:-1],b",["]
        _separated(parts,[self.fragment("slot",r,[r,s["slots"][r]]) for r in refs])
        parts.append(b"],[")
        _separated(parts,[self.fragment("trace",t["episode"],t) for t in selected])
        parts.append(b"]]")
        return stream_hash(parts,"ML1_SUPPORT")["sha256"]

    def support(self,cut,q,weight,codes,ordinals):
        s=self.s
        return self._support(cut,q,weight,ml.refs_for(s,cut,codes),
                              ml.episodes_for(s,cut,ordinals))

    def status(self,b,r):
        m=current()
        m.model("ml.evidence_status")
        cut=b[0]
        q,weight,codes,ordinals,commitment,retired=r
        if retired is not None:
            return retired[0]
        if ml.origin_scope(self.s,cut)!=self.s["scope"]:
            return "HISTORICAL"
        refs=ml.refs_for(self.s,cut,codes)
        if not set(refs)<=self.eligible:
            return "DENIED"
        actual=self._support(cut,q,weight,refs,ml.episodes_for(self.s,cut,ordinals))
        if actual is None:
            return "UNAVAILABLE"
        return "LOCAL_MATCH" if actual==commitment else "CONFLICT"


def plan_artifact(plan):
    """Canonical top-level plan object with transition-local exact aliases.

    A value can be reused only when it is the very same owned object.
    Every fragment is emitted normally on first use; no full plan buffer
    is written just to compute a digest. Keys use the normal sort tariff.
    """
    m=current()
    m.model("size.sort",len(plan)**2)
    m.reserve(512)
    parts=[b"{"]
    seen={}
    for i,k in enumerate(sorted(plan)):
        if i:
            parts.append(b",")
        v=plan[k]
        parts.extend((canonical(k),b":"))
        m.model("e21.lookup",8)
        entry=seen.get(id(v))
        if entry is not None and entry[0] is v:
            m.model("e21.alias")
            raw=entry[1]
        else:
            raw=canonical(v)
            seen[id(v)]=(v,raw)
        parts.append(raw)
    parts.append(b"}")
    return stream_hash(parts,"NC1_PLAN")
