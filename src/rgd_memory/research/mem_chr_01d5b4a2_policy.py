"""01D.5B.2 common policy state and bounded local optimizer.

Only current public packet + own serialized state + bounded source callback.
Development-only trusted fixture code; no evaluator, future or complete-source
oracle, no autonomous effects, no comparative runner.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json

from . import mem_chr_01d2 as dep
from . import mem_chr_01d5a as protocol
from .mem_chr_01d5b4a2_accounting import (Meter,Hold,need,MAX_STATE,MAX_PACKET,TOKEN)

PROFILE="mem-chr-01d5b2-state-v1"
QIDS=("x","y","z","parity_xy")
ADAPTIVE=frozenset({"M2","M3","M4"})
REFLECTIVE=frozenset({"M2","M4"})
TOPICS=frozenset({"xy","xz","yz"})
MAX_SLOTS=12
MAX_WINDOW=4


@dataclass(frozen=True)
class Step:
    status: str
    state: bytes | None
    receipt: dict
    reason: str | None = None


def canonical(value):
    """Unmetered fixture/export helper only; policy path uses Meter.encode."""
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")


def keys(obj,fields,msg):
    need(type(obj) is dict and set(obj)==set(fields.split()),msg)


def integer(x,lo,hi):
    return type(x) is int and lo<=x<=hi


def token(x):
    return type(x) is str and bool(x) and TOKEN.fullmatch(x) is not None


def ref_list(values):
    need(type(values) is list and len(values)<=MAX_SLOTS and all(token(r) for r in values)
         and len(values)==len(set(values)),"reference list")
    return set(values)


def scoped_capture(s,rev,ref,kind):
    """B.1 immutable reference ordinal; never refresh root age on retrieval."""
    prefix=f'{kind}-{s["life"]}-r{rev}-'
    need(type(ref) is str and ref.startswith(prefix) and ref[len(prefix):] in ("1","2","3","4","5"),
         "reference format/scope")
    return (rev-1)*6+int(ref[len(prefix):])


def mask_for(n,q):
    if q=="parity_xy":
        return sum(1<<w for w in range(n) if (w&1)!=((w>>1)&1))
    i="xyz".index(q)
    return sum(1<<w for w in range(n) if w&(1<<i))


def validate_header(h,m):
    keys(h,"life world_count catalog","header fields")
    need(type(h["life"]) is str and len(h["life"])==33 and h["life"][0]=="l"
         and all(c in "0123456789abcdef" for c in h["life"][1:]),"Life ref")
    n=h["world_count"]
    need(type(n) is int and n in (8,16,32),"world count")
    m.charge(world_predicate_test=n*4,scalar_operation=64)
    need(h["catalog"]==[{"id":q,"truth":mask_for(n,q)} for q in QIDS],"common known catalog")


def initial_state(arm,header,capacity):
    m=Meter(capacity)
    need(arm in protocol.ARMS,"arm")
    # Header is already a caller-supplied decoded synthetic fixture; charge its
    # serialized ingress and validation once. No full tape field is accepted.
    raw=m.encode(header)
    m.charge(read_byte=len(raw),operation_attempt=1)
    validate_header(header,m)
    s={"profile":PROFILE,"arm":arm,**header,"cycle":0,"revision":0,"scope":None,
       "slots":{},"window":[],"traces":[],"review":None,
       "eligible_refs":[],"last_review_cycle":0}
    raw=m.encode(s)
    need(len(raw)<=capacity,"MANDATORY_ENVELOPE")
    return Step("READY",raw,m.receipt(len(raw)))


def factor_mask(n,width,mask):
    return format(mask,"0"+str((n//width+3)//4)+"x")


def factor_slot(n,record):
    return {"kind":"factor","capture":record["capture_cycle"],"roots":list(record["roots"]),
            "tier":"HOT","width":1,"mask":factor_mask(n,1,record["allowed"])}


def root_slot(capture):
    return {"kind":"root","capture":capture,"tier":"HOT"}


def validate_state(s,m):
    keys(s,"profile arm life world_count catalog cycle revision scope slots window traces review eligible_refs last_review_cycle","state fields")
    need(s["profile"]==PROFILE and s["arm"] in protocol.ARMS,"state profile")
    validate_header({k:s[k] for k in ("life","world_count","catalog")},m)
    n=s["world_count"]
    need(integer(s["cycle"],0,12) and integer(s["revision"],0,2),"state ordinal")
    rev=0 if s["cycle"]==0 else 1+(s["cycle"]-1)//6
    need(s["revision"]==rev and s["scope"]==(None if rev==0 else f'{s["life"]}-r{rev}'),"state context")
    eligible=ref_list(s["eligible_refs"])
    need(integer(s["last_review_cycle"],0,s["cycle"])
         and (s["arm"] in REFLECTIVE or s["last_review_cycle"]==0),"review ordinal")
    m.charge(dependency_ref_check=len(eligible))
    for ref in eligible:
        need(rev>0 and scoped_capture(s,rev,ref,ref[0])<=s["cycle"]
             and ref[0] in ("f","s"),"eligible reference ordinal")
    need(type(s["slots"]) is dict and len(s["slots"])<=MAX_SLOTS and set(s["slots"])<=eligible,"slot bound")
    for r,row in s["slots"].items():
        m.charge(dependency_ref_check=1,scalar_operation=16)
        need(token(r) and type(row) is dict and row.get("tier") in ("HOT","COLD")
             and integer(row.get("capture"),1,s["cycle"]),"slot metadata")
        need(rev>0 and (row["capture"]-1)//6+1==rev,"slot context")
        if row.get("kind")=="root":
            keys(row,"kind capture tier","root fields")
            need(row["capture"]==scoped_capture(s,rev,r,"s"),"root immutable capture")
        else:
            keys(row,"kind capture roots tier width mask","factor fields")
            need(row["kind"]=="factor" and row["capture"]==scoped_capture(s,rev,r,"f"),"factor immutable capture")
            roots=ref_list(row["roots"])
            need(bool(roots) and roots<=eligible and
                 all(scoped_capture(s,rev,x,"s")<=row["capture"] for x in roots),"root scope/capture")
            w=row["width"]
            need(integer(w,1,n) and w&(w-1)==0 and type(row["mask"]) is str
                 and len(row["mask"])==(n//w+3)//4
                 and all(x in "0123456789abcdef" for x in row["mask"])
                 and 0<int(row["mask"],16)<1<<(n//w),"block encoding")
    need(type(s["window"]) is list and len(s["window"])<=MAX_WINDOW,"window bound")
    last=(rev-1)*6 if rev else 0
    for row in s["window"]:
        keys(row,"cycle topic outcome q","window fields")
        need(integer(row["cycle"],last+1,s["cycle"]) and row["topic"] in TOPICS
             and row["outcome"] in ("OK","FAIL") and row["q"] in tuple(row["topic"]),"window row")
        last=row["cycle"]
    need(type(s["traces"]) is list and len(s["traces"])<=MAX_WINDOW,"trace bound")
    last=(rev-1)*6 if rev else 0
    for row in s["traces"]:
        keys(row,"episode cycle topic outcome q refs recorded_reason","trace fields")
        need(integer(row["cycle"],last+1,s["cycle"])
             and row["episode"]==f'e-{s["life"]}-{row["cycle"]}'
             and row["topic"] in TOPICS and row["outcome"] in ("OK","FAIL")
             and row["q"] in tuple(row["topic"]) and row["recorded_reason"] in (None,"SCHEDULED_TASK"),
             "trace row")
        refs=ref_list(row["refs"])
        factor=f'f-{s["life"]}-r{rev}-{1+(row["cycle"]-1)%6}'
        need(factor in refs and refs<=eligible and len(refs)>1 and
             all(scoped_capture(s,rev,x,"s")<=row["cycle"] for x in refs-{factor}),"trace closure")
        local=s["slots"].get(factor)
        need(local is None or refs=={factor,*local["roots"]},"trace factor mismatch")
        last=row["cycle"]
    need(s["arm"] in ADAPTIVE or not s["window"],"unexpected statistics")
    need(s["arm"] in REFLECTIVE or (not s["traces"] and s["review"] is None),"unexpected review state")
    if s["review"] is not None:
        review=s["review"]
        keys(review,"scope cycle assignments shuffled","review fields")
        need(review["scope"]==s["scope"] and integer(review["cycle"],1,s["cycle"])
             and review["cycle"]==s["last_review_cycle"] and type(review["shuffled"]) is bool and type(review["assignments"]) is list
             and 1<=len(review["assignments"])<=3,"review metadata")
        topics=set()
        for row in review["assignments"]:
            keys(row,"q weight refs episodes tag reminder lesson","assignment fields")
            need(row["q"] in "xyz" and len(row["q"])==1 and row["q"] not in topics
                 and integer(row["weight"],0,100) and bool(ref_list(row["refs"]))
                 and type(row["episodes"]) is list and 1<=len(row["episodes"])<=4
                 and all(token(x) for x in row["episodes"])
                 and row["tag"]=="REVISIT" and row["reminder"]=="CHECK_CONTEXT"
                 and row["lesson"]=="TEST_CANDIDATE","review assignment")
            topics.add(row["q"])


def validate_packet(s,p,m):
    keys(p,"cycle scope revision context_changed episode new_factors eligible_refs source_readable_refs","packet fields")
    cycle=s["cycle"]+1
    rev=1+(cycle-1)//6
    need(cycle<=12 and p["cycle"]==cycle and p["revision"]==rev
         and p["scope"]==f'{s["life"]}-r{rev}'
         and p["context_changed"] is (cycle==7),"packet chronology")
    eligible=ref_list(p["eligible_refs"])
    readable=ref_list(p["source_readable_refs"])
    m.charge(dependency_ref_check=len(eligible)+len(readable),scalar_operation=64)
    need(readable<=eligible,"source access outside scope")
    need(all(r[0] in ("f","s") and scoped_capture(s,rev,r,r[0])<=cycle for r in eligible),
         "eligible scope/ordinal")
    if rev==s["revision"]:
        need(set(s["eligible_refs"])<=eligible,"SCOPE_REQUALIFICATION_REQUIRED")
    ep=p["episode"]
    keys(ep,"ref topic outcome recorded_reason operational_query new_factor_ref","episode fields")
    need(ep["ref"]==f'e-{s["life"]}-{cycle}' and ep["topic"] in TOPICS
         and ep["outcome"] in ("OK","FAIL") and ep["operational_query"] in tuple(ep["topic"])
         and ep["recorded_reason"] in (None,"SCHEDULED_TASK"),"episode")
    need(type(p["new_factors"]) is list and len(p["new_factors"])<=1,"intake bound")
    fs=p["new_factors"]
    need(ep["new_factor_ref"]==(fs[0]["ref"] if fs else None),"episode linkage")
    for f in fs:
        validate_factor(s,p,f,readable,m,arrival=True)
    return eligible,readable


def validate_factor(s,p,f,permitted,m,*,arrival=False):
    keys(f,"ref roots allowed capture_cycle","source record fields")
    roots=ref_list(f["roots"])
    m.charge(dependency_ref_check=1+len(roots),scalar_operation=64)
    rev=p["revision"]
    need(token(f["ref"]) and f["ref"].startswith(f'f-{s["life"]}-r{rev}-')
         and bool(roots) and all(x.startswith(f's-{s["life"]}-r{rev}-') for x in roots)
         and ({f["ref"]}|roots)<=permitted,"source eligibility/closure")
    lo=(rev-1)*6+1
    need(integer(f["capture_cycle"],lo,p["cycle"]) and
         (not arrival or f["capture_cycle"]==p["cycle"])
         and f["capture_cycle"]==scoped_capture(s,rev,f["ref"],"f")
         and all(scoped_capture(s,rev,r,"s")<=f["capture_cycle"] for r in roots)
         and integer(f["allowed"],1,(1<<s["world_count"])-1),"source chronology/mask")


def clone(s,m):
    # All nested values are immutable by convention: modifications replace rows.
    m.charge(scalar_operation=32+len(s["slots"])*4+len(s["window"])*4+len(s["traces"])*4)
    return {**s,"slots":dict(s["slots"]),"window":list(s["window"]),"traces":list(s["traces"])}


def add_factor(s,f,m):
    t=clone(s,m)
    old=t["slots"].get(f["ref"])
    if old is not None:
        need(old["kind"]=="factor" and old["capture"]==f["capture_cycle"] and old["roots"]==f["roots"],
             "source identity mismatch")
        # Retained coarse bits must match the new supplied exact mask.
        w=old["width"]
        m.charge(world_predicate_test=s["world_count"])
        expected=sum(1<<i for i in range(s["world_count"]//w)
                     if f["allowed"]&(((1<<w)-1)<<(i*w)))
        need(expected==int(old["mask"],16),"source revision mismatch")
    t["slots"][f["ref"]]=factor_slot(s["world_count"],f)
    for r in f["roots"]:
        prior=t["slots"].get(r)
        need(prior is None or prior["kind"]=="root","root collision")
        capture=scoped_capture(s,s["revision"],r,"s")
        need(prior is None or prior["capture"]==capture,"root capture mismatch")
        t["slots"][r]=root_slot(capture)
    need(len(t["slots"])<=MAX_SLOTS,"retained slot bound")
    return t


def active_factor(s,r,row,m,excluded=frozenset()):
    m.charge(dependency_ref_check=1+len(row.get("roots",[])))
    return (row["kind"]=="factor" and row["tier"]=="HOT" and r not in excluded
            and all(x not in excluded and s["slots"].get(x,{}).get("kind")=="root"
                    and s["slots"][x]["tier"]=="HOT" for x in row["roots"]))


def local_worlds(s,m):
    n=s["world_count"]
    worlds=(1<<n)-1
    for r,row in sorted(s["slots"].items()):
        if active_factor(s,r,row,m):
            w=row["width"]
            m.charge(world_predicate_test=n)
            mask=int(row["mask"],16)
            worlds &= sum(((1<<w)-1)<<(i*w) for i in range(n//w) if mask&(1<<i))
    return worlds


def known_answers(s,m):
    worlds=local_worlds(s,m)
    need(worlds!=0,"INCONSISTENT_LOCAL_RECOMPUTE")
    m.charge(world_predicate_test=s["world_count"]*len(s["catalog"]))
    return {q["id"]:dep.classify(worlds,q["truth"]) for q in s["catalog"]}


def exact_refs(s,m):
    exact=set()
    for r,row in s["slots"].items():
        if row["kind"]=="root" and row["tier"]=="HOT":
            exact.add(r)
        elif active_factor(s,r,row,m) and row["width"]==1:
            exact.add(r)
    return exact


def review_valid(s,m):
    review=s["review"]
    if review is None:
        return False
    exact=exact_refs(s,m)
    traces={row["episode"]:row for row in s["traces"]}
    for a in review["assignments"]:
        m.charge(dependency_ref_check=len(a["refs"])+len(a["episodes"]),scalar_operation=32)
        if not set(a["refs"])<=exact or not set(a["episodes"])<=set(traces):
            return False
        selected=[traces[e] for e in a["episodes"]]
        if (any(a["q"] not in row["topic"] for row in selected) or
            {row["outcome"] for row in selected}!={"OK","FAIL"} or
            set(a["refs"])!=set().union(*(set(row["refs"]) for row in selected))):
            return False
    return True


def invalidate(s,m):
    if s["review"] is not None and not review_valid(s,m):
        s={**s,"review":None}
    return s


# C — strong active nonreflective baseline, shared by M2/M4.
def base_weights(s,m):
    weights=dict.fromkeys(QIDS,1)
    if s["arm"] not in ADAPTIVE:
        return weights
    m.charge(scalar_operation=16+24*len(s["window"]))
    for row in s["window"]:
        weights[row["q"]]+=1
        extra=1+(2 if row["outcome"]=="FAIL" else 0)
        for q in row["topic"]:
            weights[q]+=extra
        if row["topic"]=="xy":
            weights["parity_xy"]+=extra
    return {q:min(100,w) for q,w in weights.items()}


def weights_for(s,m):
    w=base_weights(s,m)
    if s["arm"] in REFLECTIVE and review_valid(s,m):
        for a in s["review"]["assignments"]:
            w[a["q"]]=a["weight"]
    return w


# D — bounded, past-only reflective candidate and shuffled assignment control.
def make_review(s,m):
    need(s["arm"] in REFLECTIVE,"nonreflective arm")
    if s["cycle"]%4 or s["last_review_cycle"]>=s["cycle"]:
        return None
    exact=exact_refs(s,m)
    base=base_weights(s,m)
    result=[]
    for q in "xyz":
        m.charge(review_artifact_attempt=1,scalar_operation=32+16*len(s["traces"]))
        m.charge(dependency_ref_check=sum(len(r["refs"]) for r in s["traces"]))
        selected=[r for r in s["traces"] if q in r["topic"] and set(r["refs"])<=exact]
        if {r["outcome"] for r in selected}!={"OK","FAIL"}:
            continue
        refs=sorted(set().union(*(set(r["refs"]) for r in selected)))
        failures=sum(r["outcome"]=="FAIL" for r in selected)
        result.append({"q":q,"weight":min(100,base[q]+min(6,2*failures)),
                       "refs":refs,"episodes":[r["episode"] for r in selected],
                       "tag":"REVISIT","reminder":"CHECK_CONTEXT","lesson":"TEST_CANDIDATE"})
    if not result:
        return None
    shuffled=False
    if s["arm"]=="M4" and len(result)>1:
        m.charge(scalar_operation=256)
        seed=hashlib.sha256((s["life"]+":"+str(s["cycle"])+":M4").encode("ascii")).digest()
        shift=1+seed[0]%(len(result)-1)
        original=[a["weight"] for a in result]
        moved=original[shift:]+original[:shift]
        shuffled=moved!=original
        for a,w in zip(result,moved):
            a["weight"]=w
    return {"scope":s["scope"],"cycle":s["cycle"],"assignments":result,"shuffled":shuffled}


def adopt_review(s,proposal,m):
    """Separate trusted fixture gate, no physical promotion or external grant."""
    m.charge(operation_attempt=1,scalar_operation=32)
    need(s["arm"] in REFLECTIVE and proposal is not None
         and proposal["scope"]==s["scope"] and proposal["cycle"]==s["cycle"]
         and s["last_review_cycle"]<proposal["cycle"],"stale review")
    # Bind approval to the actual deterministic current proposal, rather
    # than accepting an arbitrary but bounded caller-supplied weight vector.
    need(proposal==make_review(s,m),"review proposal mismatch")
    for a in proposal["assignments"]:
        need(a["q"] in "xyz" and integer(a["weight"],0,100),"review topic/weight")
    t={**s,"review":proposal,"last_review_cycle":proposal["cycle"]}
    need(review_valid(t,m),"review evidence not exact/current")
    return t


def ingest(s,p,eligible,m):
    t=clone(s,m)
    if p["revision"]!=s["revision"]:
        t.update(slots={},window=[],traces=[],review=None)
    else:
        t["slots"]={r:row for r,row in t["slots"].items() if r in eligible and
                    (row["kind"]=="root" or set(row["roots"])<=eligible)}
    t.update(cycle=p["cycle"],revision=p["revision"],scope=p["scope"],
             eligible_refs=sorted(eligible))
    for f in p["new_factors"]:
        t=add_factor(t,f,m)
    ep=p["episode"]
    if t["arm"] in ADAPTIVE:
        t["window"]=(t["window"]+[{"cycle":p["cycle"],"topic":ep["topic"],
                         "outcome":ep["outcome"],"q":ep["operational_query"]}])[-MAX_WINDOW:]
    if t["arm"] in REFLECTIVE and p["new_factors"]:
        f=p["new_factors"][0]
        t["traces"]=(t["traces"]+[{"episode":ep["ref"],"cycle":p["cycle"],"topic":ep["topic"],
                     "outcome":ep["outcome"],"q":ep["operational_query"],
                     "refs":sorted({f["ref"],*f["roots"]}),
                     "recorded_reason":ep["recorded_reason"]}])[-MAX_WINDOW:]
    return invalidate(t,m)


def protected_closure(s,mandatory,m):
    need(type(mandatory) is frozenset and mandatory<=set(s["slots"]),"mandatory local refs missing")
    result=set(mandatory)
    for r in mandatory:
        row=s["slots"][r]
        m.charge(dependency_ref_check=1+len(row.get("roots",[])))
        if row["kind"]=="factor":
            result.update(row["roots"])
            need(row["width"]==1 and row["tier"]=="HOT","mandatory fidelity")
    need(result<=exact_refs(s,m),"mandatory exact closure missing")
    return result


def detail(s,m):
    exact=0
    for r,row in s["slots"].items():
        if active_factor(s,r,row,m):
            exact+=s["world_count"]//row["width"]
    return exact


def objective(s,w,m):
    if s["arm"]=="M0":
        m.charge(scalar_operation=8*len(s["slots"])+1)
        return (sum(row["capture"] for row in s["slots"].values()),detail(s,m))
    answers=known_answers(s,m)
    return (sum(w[q] for q,a in answers.items() if a in dep.CERTAIN),detail(s,m))


def candidates(s,protected,m):
    # All candidate structures are local copies. Metadata is never free.
    if s["review"] is not None:
        m.charge(candidate_evaluation=1,scalar_operation=16)
        yield "metadata:review",0,{**s,"review":None}
    for name in ("traces","window"):
        if s[name]:
            m.charge(candidate_evaluation=1,scalar_operation=16)
            yield "metadata:"+name,0,invalidate({**s,name:s[name][1:]},m)
    for r,row in sorted(s["slots"].items()):
        if r in protected:
            continue
        m.charge(candidate_evaluation=1)
        t=clone(s,m)
        del t["slots"][r]
        yield "evict:"+r,row["capture"],invalidate(t,m)
        if row["kind"]=="factor" and row["width"]<s["world_count"]:
            m.charge(candidate_evaluation=1,world_predicate_test=s["world_count"])
            t=clone(s,m)
            n=s["world_count"]
            width=row["width"]*2
            mask=int(row["mask"],16)
            coarse=sum(1<<i for i in range(n//width) if mask&(3<<(2*i)))
            t["slots"][r]={**row,"width":width,"mask":factor_mask(n,width,coarse)}
            yield "coarsen:"+r,row["capture"],invalidate(t,m)


class RoundSizer:
    """Exact length by components, one immutable-candidate round only.

    Cache keys include identity and a strong reference, not a mutable global
    digest. No policy state, serialized content, or cache survives the round.
    Only unmodified rows are reused; candidate creation replaces dictionaries.
    """
    DYNAMIC=("slots","window","traces","review")

    def __init__(self,s,m,current):
        self.m=m
        self.current=current
        self.entries={}
        self.cache_bytes=0
        m.charge(scalar_operation=64)
        # Admission precedes constructing the fixed-field temporary.
        m.scratch(current*3+256)
        self.fixed=m.size({k:v for k,v in s.items() if k not in self.DYNAMIC})
        self.fixed+=sum(len(k)+4 for k in self.DYNAMIC)

    def row(self,value):
        self.m.charge(scalar_operation=8)
        entry=self.entries.get(id(value))
        if entry is not None:
            need(entry[0] is value,"size identity")
            self.m.size_cache_hits+=1
            return entry[1]
        self.m.size_cache_misses+=1
        size=self.m.size(value)
        # Logical serialized staging includes cache row data and index
        # allowance; not an actual Python heap or RSS bound.
        if len(self.entries)<64:
            self.m.scratch(self.current*3+256,self.cache_bytes+size+64)
            self.entries[id(value)]=(value,size)
            self.cache_bytes+=size+64
        return size

    def size(self,s):
        m=self.m
        slots=s["slots"]
        m.charge(scalar_operation=16+8*len(slots)+4*(len(s["window"])+len(s["traces"])))
        result=self.fixed+2+max(0,len(slots)-1)
        for key,row in slots.items():
            # Keys already validated reference tokens; no escaping.
            result+=len(key)+3+self.row(row)
        for name in ("window","traces"):
            rows=s[name]
            result+=2+max(0,len(rows)-1)+sum(self.row(r) for r in rows)
        result+=self.row(s["review"])
        return result


def minimum_state(s,protected,m,current):
    """Common admissible baseline; only exact mandatory closure and metadata."""
    m.charge(operation_attempt=1,scalar_operation=64+8*len(s["slots"]))
    m.scratch(current*2+256)
    out={**s,"slots":{r:row for r,row in s["slots"].items() if r in protected},
         "window":[],"traces":[],"review":None}
    size=m.size(out)
    need(size<=m.cap,"MANDATORY_ENVELOPE")
    return out,size


def fit(s,m,mandatory):
    """Bounded greedy improvement with explicit common feasible fallback.

    Preserve baseline objective and tie breaks whenever greedy completes.
    On optional optimization exhaustion, use a previously checked feasible
    state; never pretend the abandoned optimizer completed.
    """
    m.last_fit_fallback=False
    current=m.size(s)
    need(current<=MAX_STATE,"state staging bound")
    m.scratch(current)
    protected=protected_closure(s,mandatory,m)
    if current<=m.cap:
        return s
    fallback,floor=minimum_state(s,protected,m,current)
    original=s
    # Reserve for final current-state validation/encoding. Budget not spent
    # by reservation; all actual calls still use the same tariff.
    old_limit=m.work_limit
    reserve=6*m.cap+8192
    m.work_limit=max(m.work,old_limit-reserve)
    try:
        # Construct a better feasible backup by recent complete retained
        # bundles, before searching. Same fallback for every arm.
        for r,row in sorted(original["slots"].items(),key=lambda x:(-x[1]["capture"],x[0])):
            if row["kind"]!="factor" or r in fallback["slots"]:
                continue
            if not all(root in original["slots"] for root in row["roots"]):
                continue
            m.charge(candidate_evaluation=1,operation_attempt=1,scalar_operation=64)
            m.scratch(current*3+256)
            trial={**fallback,"slots":{**fallback["slots"],r:row,
                   **{root:original["slots"][root] for root in row["roots"]}}}
            size=m.size(trial)
            if size<=m.cap:
                fallback,floor=trial,size
        for _ in range(64):
            if current<=m.cap:
                return s
            m.charge(operation_attempt=1)
            w=weights_for(s,m)
            before=objective(s,w,m)
            best=None
            lengths=RoundSizer(s,m,current)
            # All weakening candidates have no larger state than current + 64
            # (width digits), apart from temporary shared-cache storage.
            m.scratch(current*3+floor+512)
            for name,age,t in candidates(s,protected,m):
                size=lengths.size(t)
                m.scratch(current+size+floor+(0 if best is None else best[2]),
                          lengths.cache_bytes+256)
                saved=current-size
                if saved<=0:
                    continue
                if s["arm"]=="M0":
                    key=(age,0 if name.startswith("coarsen:") else 1,-saved,name)
                else:
                    after=objective(t,w,m)
                    loss=before[0]-after[0]
                    need(loss>=0,"local weakening produced certainty")
                    key=(Fraction(loss,saved),before[1]-after[1],-saved,name)
                if best is None or key<best[0]:
                    best=(key,t,size)
            need(best is not None,"MANDATORY_ENVELOPE")
            _,s,current=best
            # Check one chosen state's true length, not every full candidate.
            need(m.size(s)==current,"incremental size mismatch")
        raise Hold("CANDIDATE_ROUND_BOUND")
    except Hold as exc:
        if str(exc) not in ("WORK_BUDGET","SCRATCH_BUDGET","CANDIDATE_ROUND_BOUND"):
            raise
        m.fallbacks+=1
        m.last_fit_fallback=True
        return fallback
    finally:
        m.work_limit=old_limit

def recover(s,p,readable,m,mandatory,port,initial_fallback=False):
    """Optional recovery; a budget stop never discards the valid current state.

    Flag denotes the final selection path, not whether an ancestor of that
    representation was itself a fallback. Attempts remain separately counted.
    """
    used_fallback=initial_fallback
    if port is None:
        return s,None,used_fallback
    try:
        # Setup is optional work too. The prior version charged this outside
        # the budget-stop handler, invalidating a serialized feasible state.
        m.charge(scalar_operation=16+8*len(readable))
        refs=sorted((r for r in readable if r.startswith("f-")),key=lambda r:(-int(r.rsplit("-",1)[1]),r))
        for ref in refs:
            m.charge(operation_attempt=1,scalar_operation=32)
            if ref in exact_refs(s,m):
                continue
            before_weights=weights_for(s,m)
            before=objective(s,before_weights,m)
            rec=m.read_source(port,ref)
            if rec is None:
                continue
            validate_factor(s,p,rec,readable,m)
            need(rec["ref"]==ref,"source port identity mismatch")
            m.scratch(2*m.size(s)+1024)
            trial=add_factor(s,rec,m)
            try:
                trial=fit(trial,m,mandatory)
            except Hold as exc:
                if str(exc)=="MANDATORY_ENVELOPE":
                    continue
                raise
            if objective(trial,before_weights,m)>before:
                s=trial
                used_fallback=m.last_fit_fallback
    except Hold as exc:
        if str(exc) in ("WORK_BUDGET","SOURCE_BUDGET","SCRATCH_BUDGET","SOURCE_PORT_UNAVAILABLE"):
            return s,str(exc),used_fallback
        raise
    return s,None,used_fallback


def step(prior,packet,capacity,*,mandatory=frozenset(),port=None):
    """Advance exactly one cycle or return HOLD; no hidden persistent memory.

    Prior and packet are canonical bytes. The port is a trusted fixture
    callback(ref, max_bytes) -> canonical bytes or None; not a sandbox.
    """
    m=Meter(capacity)
    try:
        need(type(prior) is bytes and len(prior)<=capacity,"prior storage budget")
        need(type(packet) is bytes and len(packet)<=MAX_PACKET,"packet bound")
        m.base_scratch=len(prior)+len(packet)
        m.scratch()
        m.charge(operation_attempt=1)
        s=m.decode(prior,MAX_STATE)
        p=m.decode(packet,MAX_PACKET)
        validate_state(s,m)
        eligible,readable=validate_packet(s,p,m)
        m.scratch(2*len(prior)+2*len(packet)+1024)
        s=ingest(s,p,eligible,m)
        if s["arm"] in REFLECTIVE:
            m.scratch(2*m.size(s)+4096)
            proposal=make_review(s,m)
            if proposal is not None:
                s=adopt_review(s,proposal,m)
        s=fit(s,m,mandatory)
        selected_fallback=m.last_fit_fallback
        # Reserve final encoding and validation cost before optional retrieval.
        # The final output is serialized now; optional trial cannot replace it
        # unless its feasible bytes and receipt can also be produced.
        validate_state(s,m)
        need(local_worlds(s,m)!=0,"INCONSISTENT_LOCAL_RECOMPUTE")
        current=m.encode(s)
        if port is not None:
            # Reserve enough modeled work for final output even on optional stop.
            saved_limit=m.work_limit
            original_scratch=m.base_scratch
            reserve=6*len(current)+4096
            m.work_limit=max(m.work,min(saved_limit,saved_limit-reserve))
            m.base_scratch+=len(current)
            try:
                trial,reason,trial_fallback=recover(s,p,readable,m,mandatory,port,selected_fallback)
            finally:
                m.work_limit=saved_limit
                m.base_scratch=original_scratch
            if trial is not s:
                try:
                    validate_state(trial,m)
                    need(local_worlds(trial,m)!=0,"INCONSISTENT_LOCAL_RECOMPUTE")
                    m.scratch(len(current),m.size(trial))
                    raw=m.encode(trial)
                    need(len(raw)<=capacity,"post-recovery capacity")
                    current=raw
                    selected_fallback=trial_fallback
                except Hold as exc:
                    if str(exc) not in ("WORK_BUDGET","SCRATCH_BUDGET"):
                        raise
                    reason=str(exc)
            m.final_fallback=selected_fallback
            return Step("READY",current,m.receipt(len(current)),reason or ("ALLOCATOR_FALLBACK" if m.fallbacks else None))
        m.final_fallback=selected_fallback
        return Step("READY",current,m.receipt(len(current)),"ALLOCATOR_FALLBACK" if m.fallbacks else None)
    except Hold as exc:
        # Prior bytes are reported as old, never as an accepted current state.
        # A violating input/port is not a successful budget-conformance receipt.
        receipt=m.receipt(0)
        receipt["prior_bytes_not_current"]=len(prior) if type(prior) is bytes else None
        return Step("HOLD",None,receipt,str(exc))
    except (TypeError,KeyError,ValueError,IndexError,RecursionError,OverflowError):
        receipt=m.receipt(0)
        receipt["prior_bytes_not_current"]=len(prior) if type(prior) is bytes else None
        return Step("HOLD",None,receipt,"INVALID_INPUT_OR_INVARIANT")
