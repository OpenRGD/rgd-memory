"""SC1 shared active statistical base; bounded synthetic offline lab."""
from __future__ import annotations

from .mem_chr_01d5b4c4e2_meter import current, metered, wire as metered_wire, parse as metered_parse, sha as metered_sha

from . import mem_chr_01d5b4c4e2_mc as mc
from . import mem_chr_01d5b4c4e2_ml as ml

PROFILE = "SC1"
MAX_ENVELOPE = 12288
TOPICS = ("xy","xz","yz")
QIDS = ("x","y","z","parity_xy")
ADAPTIVE = ("M2","M3","M4")
CELLS = tuple((t,o,q) for t in TOPICS for o in ("OK","FAIL") for q in t)
SYMBOLS = "0123456789abc"


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


@metered("sc.signal")
def signal(packet):
    """Project exactly one already permitted current packet."""
    ep=packet["episode"]
    return [packet["cycle"],packet["scope"],ep["ref"],
            ep["topic"],ep["outcome"],ep["operational_query"]]


@metered("sc.check_codes")
def check_codes(s,codes):
    require(type(codes) is str and len(codes)<=s["cycle"]
            and all(c in SYMBOLS for c in codes) and codes.rstrip("0")==codes,
            "noncanonical signal history")
    require(s["arm"] in ADAPTIVE or codes=="","static control history")


@metered("sc.seal")
def seal(lesson_raw,codes):
    _,s,_=ml.open_envelope(lesson_raw)
    check_codes(s,codes)
    raw=mc.wire([PROFILE,mc.parse(lesson_raw,ml.MAX_ENVELOPE),codes])
    require(len(raw)<=MAX_ENVELOPE,"envelope bound")
    return raw


@metered("sc.open_envelope")
def open_envelope(raw):
    profile,lessons,codes=mc.sequence(mc.parse(raw,MAX_ENVELOPE),length=3)
    require(profile==PROFILE,"statistical profile")
    lesson_raw=mc.wire(lessons)
    _,s,_=ml.open_envelope(lesson_raw)
    check_codes(s,codes)
    return lesson_raw,s,codes


@metered("sc.begin")
def begin(lesson_raw):
    _,s,_=ml.open_envelope(lesson_raw)
    require(s["cycle"]==0,"initial context")
    return seal(lesson_raw,"")


@metered("sc.advance")
def advance(prior_raw,current_lesson_raw,observation):
    """Trusted validated ML1 and public ingress; no old packets or backfill."""
    _,prior,codes=open_envelope(prior_raw)
    _,s,_=ml.open_envelope(current_lesson_raw)
    require(all(prior[k]==s[k] for k in ("life","arm","world_count"))
            and s["cycle"]==prior["cycle"]+1,"transition identity/ordinal")
    c,scope,e,t,o,q=mc.sequence(observation,length=6)
    require(type(c) is int and c==s["cycle"] and scope==s["scope"]
            and e==mc.episode_value(s["life"],c),"signal scope/ordinal")
    require(type(t) is str and type(o) is str and type(q) is str
            and (t,o,q) in CELLS,"signal domain")
    if s["arm"] in ADAPTIVE:
        codes=codes.ljust(c-1,"0")+SYMBOLS[1+CELLS.index((t,o,q))]
    return seal(current_lesson_raw,codes)


@metered("sc.forget")
def forget(raw,cycles):
    lesson_raw,s,codes=open_envelope(raw)
    require(type(cycles) in (list,tuple) and len(cycles)<=12
            and all(type(c) is int and 1<=c<=s["cycle"] for c in cycles)
            and len(set(cycles))==len(cycles),"discard ordinals")
    gone=set(cycles)
    return seal(lesson_raw,"".join("0" if i in gone else code
                                  for i,code in enumerate(codes,1)).rstrip("0"))


@metered("sc.events")
def events(codes,cycle,*,recent=None,historical=False):
    """Historical signals are diagnostic only; default is current scope."""
    mc.integer(cycle,0,12)
    require(type(codes) is str and len(codes)<=cycle
            and all(c in SYMBOLS for c in codes),"codes")
    if recent is not None:
        mc.integer(recent,1,6)
    start=1 if historical or cycle==0 else (cycle-1)//6*6+1
    if recent is not None:
        start=max(start,cycle-recent+1)
    rows=[]
    for i,code in enumerate(codes,1):
        if i<start or code=="0":
            continue
        t,o,q=CELLS[SYMBOLS.index(code)-1]
        rows.append({"cycle":i,"topic":t,"outcome":o,"q":q})
    return rows


@metered("sc.features")
def features(rows,cycle):
    mc.integer(cycle,0,12)
    require(type(rows) is list and len(rows)<=6,"scoped row bound")
    start=1 if cycle==0 else (cycle-1)//6*6+1
    last=start-1
    cells=[0]*12
    topics={t:{"count":0,"failures":0,"recent_failures":0,
               "last_seen":None,"longest_failure_streak":0} for t in TOPICS}
    queries={q:{"count":0,"failures":0,"recent_failures":0} for q in QIDS}
    prev=None
    streak=0
    for row in rows:
        require(type(row) is dict and set(row)=={"cycle","topic","outcome","q"},
                "row shape")
        c,t,o,q=(row[k] for k in ("cycle","topic","outcome","q"))
        require(type(c) is int and last<c<=cycle and (t,o,q) in CELLS,
                "row chronology/domain")
        f=int(o=="FAIL")
        recent=f*int(c>=cycle-2)
        cells[CELLS.index((t,o,q))]+=1
        p=topics[t]
        p["count"]+=1
        p["failures"]+=f
        p["recent_failures"]+=recent
        p["last_seen"]=c
        streak=(streak+1 if prev==(t,"FAIL") and c==last+1 else 1) if f else 0
        p["longest_failure_streak"]=max(p["longest_failure_streak"],streak)
        queries[q]["count"]+=1
        queries[q]["failures"]+=f
        queries[q]["recent_failures"]+=recent
        last=c
        prev=(t,o)
    return {"cells":cells,"topics":topics,"queries":queries,"retained":len(rows)}


@metered("sc.priorities")
def priorities(rows,cycle):
    """Failure count dominates bounded secondary terms. Candidate, not fit."""
    f=features(rows,cycle)
    pair={}
    for t,p in f["topics"].items():
        n,k=p["count"],p["failures"]
        secondary=min(11,n+p["recent_failures"]+p["longest_failure_streak"]
                      +4*(k+1)//(n+2)) if n else 0
        pair[t]=1+12*k+secondary
    query=dict.fromkeys(QIDS,1)
    for row in rows:
        t,o,q=row["topic"],row["outcome"],row["q"]
        extra=1+2*int(o=="FAIL")
        query[q]+=1
        for v in t:
            query[v]+=extra
        if t=="xy":
            query["parity_xy"]+=extra
    for q in QIDS:
        query[q]+=f["queries"][q]["recent_failures"]
    return {"query":query,"pair":pair}


@metered("sc.pair_information")
def pair_information(worlds,n):
    """Eliminated joint assignments, not external answer scores."""
    require(type(n) is int and n in (8,16,32),"world count")
    require(type(worlds) is int and 0<worlds<1<<n,"consistent local image")
    result={}
    for t in TOPICS:
        i,j=map("xyz".index,t)
        possible={((w>>i)&1)|(((w>>j)&1)<<1) for w in range(n) if worlds&(1<<w)}
        result[t]=4-len(possible)
    return result


@metered("sc.joint_objective")
def joint_objective(worlds,n,weights):
    """Candidate shared local metric; fixed-weight monotone under weakening."""
    require(type(weights) is dict and set(weights)=={"query","pair"}
            and set(weights["query"])==set(QIDS) and set(weights["pair"])==set(TOPICS)
            and all(type(v) is int and 1<=v<=100
                    for d in weights.values() for v in d.values()),"priority domain")
    p=pair_information(worlds,n)
    certain=0
    for q,v in weights["query"].items():
        truth=mc.legacy.mask_for(n,q)
        if (worlds&truth) in (0,worlds):
            certain+=v
    return 3*certain+sum(weights["pair"][t]*p[t] for t in TOPICS)


@metered("sc.inspect")
def inspect(raw):
    lesson_raw,s,codes=open_envelope(raw)
    scoped=events(codes,s["cycle"])
    all_rows=events(codes,s["cycle"],historical=True)
    return {"cycle":s["cycle"],"retained_signals":len(all_rows),
            "current_scope_signals":len(scoped),
            "historical_signals":len(all_rows)-len(scoped),
            "features":features(scoped,s["cycle"]),
            "priorities":priorities(scoped,s["cycle"]),
            "lesson_bytes":len(lesson_raw),"envelope_bytes":len(raw),
            "additional_bytes":len(raw)-len(lesson_raw),
            "policy_consumption":False,"truth_authorized":False}
