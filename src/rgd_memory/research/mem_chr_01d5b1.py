"""Development-only synthetic Life generator. No arm, test seed or policy runner.

Packets and evaluator records are deliberately separate data structures. This is
not an isolation/security boundary; the public dev seed reproduces both.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import random

from . import mem_chr_01d5a as protocol

DEV_SEED = b"openrgd.mem-chr-01d5b1.dev.v1:150511"
PROFILE = "mem-chr-01d5b1-dev-v1"
TOPICS = ("xy", "xz", "yz")
VARIABLES = "xyz"
CUTS = (4, 8, 12)
KINDS = ("predictive_past_cues", "independent_future_demand", "regime_shift",
         "misleading_past_cues")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def sha(value):
    return hashlib.sha256(value).hexdigest()


def rng_for(slot, domain):
    """Fixed public development RNG only."""
    require(type(slot) is int and 0 <= slot < 64, "development slot")
    require(domain in {"world", "experience", "future", "identity", "order"}, "RNG domain")
    data = DEV_SEED + b"\0" + str(slot).encode("ascii") + b"\0" + domain.encode("ascii")
    return random.Random(int.from_bytes(hashlib.sha256(data).digest(), "big"))


def bit(world, variable):
    return (world >> VARIABLES.index(variable)) & 1


def truth_mask(n, test):
    return sum(1 << w for w in range(n) if test(w))


def known_catalog(n):
    rows = [{"id": a, "truth": truth_mask(n, lambda w, a=a: bit(w,a)==1)}
            for a in VARIABLES]
    rows.append({"id":"parity_xy", "truth":truth_mask(n,lambda w: bit(w,"x")!=bit(w,"y"))})
    return rows


def conjunction(n, topic, values):
    require(topic in TOPICS and tuple(values) in ((0,0),(0,1),(1,0),(1,1)), "predicate")
    return truth_mask(n, lambda w: all(bit(w,a)==b for a,b in zip(topic,values)))


def cue_from_window(packets):
    require(len(packets)==4, "four-cycle window")
    counts = dict.fromkeys(TOPICS,0)
    for packet in packets:
        ep=packet["episode"]
        if ep["outcome"]=="FAIL":
            counts[ep["topic"]]+=1
    return min(TOPICS,key=lambda t:(-counts[t],t))


def demand_topic(regime,cut,cue,draw):
    """Exactly 24 equally likely draws; observable cue vs future regime."""
    require(regime in KINDS and cut in CUTS and cue in TOPICS
            and type(draw) is int and 0<=draw<24, "demand inputs")
    others=[t for t in TOPICS if t!=cue]
    if regime=="independent_future_demand":
        return TOPICS[draw//8]
    predictive = regime=="predictive_past_cues" or (regime=="regime_shift" and cut==4)
    if predictive:
        return cue if draw<18 else others[(draw-18)//3]
    return others[draw//12]


def factor_requirements(factor):
    return {factor["ref"],*factor["roots"]}


def full_refs(factors):
    return set().union(*(factor_requirements(f) for f in factors))


def direct_status(n,factors,truth):
    """Generator validity check only; independent scoring oracle belongs to B.3."""
    worlds={w for w in range(n) if all(f["allowed"] & (1<<w) for f in factors)}
    values={bool(truth & (1<<w)) for w in worlds}
    return {frozenset():"INCONSISTENT_INPUT",frozenset({True}):"PROVED_TRUE",
            frozenset({False}):"PROVED_FALSE",frozenset({True,False}):"UNKNOWN"}[frozenset(values)]


def _factor(life,revision,offset,n,latent,roots_kind,experience):
    if offset==6:
        return None
    if offset<=2:
        allowed=truth_mask(n,lambda w:bit(w,"x")==bit(latent,"x"))
    elif offset<=4 and roots_kind=="distinct_alternatives":
        allowed=truth_mask(n,lambda w:bit(w,"y")==bit(latent,"y"))
    elif offset<=4:
        allowed=truth_mask(n,lambda w:(bit(w,"x")^bit(w,"y"))==(bit(latent,"x")^bit(latent,"y")))
    else:
        informative=experience.randrange(2)==0
        allowed=(truth_mask(n,lambda w:bit(w,"z")==bit(latent,"z")) if informative else (1<<n)-1)
    group=offset if roots_kind=="distinct_alternatives" else (1 if offset<=2 else 3 if offset<=4 else 5)
    return {"ref":f"f-{life}-r{revision}-{offset}", "roots":[f"s-{life}-r{revision}-{group}"],
            "allowed":allowed, "capture_cycle":(revision-1)*6+offset}


def _heldout(n,regime,cut,cue,future):
    used=set()
    rows=[]
    for i in range(1,5):
        anchor=cut==4 and i==1
        draw=None if anchor else future.randrange(24)
        topic="xy" if anchor else demand_topic(regime,cut,cue,draw)
        options=[(a,b) for a in (0,1) for b in (0,1) if (topic,a,b) not in used]
        a,b=future.choice(options)
        used.add((topic,a,b))
        rows.append({"id":f"c{cut}-h{i}","topic":topic,"values":[a,b],
                     "truth":conjunction(n,topic,(a,b)),"anchor":anchor,"draw":draw})
    return rows


def build_development_life(slot,regime,roots_kind):
    """Generate a dev Life; never accepts a caller's seed or evaluation mode."""
    require(regime in KINDS and roots_kind in protocol.ROOTS, "stratum")
    world=rng_for(slot,"world")
    experience=rng_for(slot,"experience")
    future=rng_for(slot,"future")
    identity=rng_for(slot,"identity")
    life="l"+format(identity.getrandbits(128),"032x")
    n=world.choice((8,16,32))
    w1=world.randrange(n)
    w2=w1
    for i,denom in enumerate((2,4,4)):
        if world.randrange(denom)==0:
            w2 ^= 1<<i
    latent={1:w1,2:w2}
    catalog=known_catalog(n)
    packets=[]
    checkpoints=[]
    window_target=None
    active=[]
    for cycle in range(1,13):
        revision=1+(cycle-1)//6
        offset=1+(cycle-1)%6
        if offset==1:
            active=[]
        if (cycle-1)%4==0:
            window_target=experience.choice(TOPICS)
        topic=experience.choice(TOPICS)
        fail=experience.randrange(4)<(3 if topic==window_target else 1)
        reason="SCHEDULED_TASK" if experience.randrange(2)==0 else None
        operational=experience.choice(tuple(topic))
        f=_factor(life,revision,offset,n,latent[revision],roots_kind,experience)
        if f is not None:
            active.append(f)
        refs=full_refs(active)
        down={active[0]["roots"][0]} if offset in (5,6) else set()
        readable=set().union(*(factor_requirements(x) for x in active
                               if factor_requirements(x).isdisjoint(down)))
        packet={"cycle":cycle, "scope":f"{life}-r{revision}", "revision":revision,
                "context_changed":cycle==7,
                "episode":{"ref":f"e-{life}-{cycle}","topic":topic,
                           "outcome":"FAIL" if fail else "OK","recorded_reason":reason,
                           "operational_query":operational,
                           "new_factor_ref":None if f is None else f["ref"]},
                "new_factors":[] if f is None else [f],
                "eligible_refs":sorted(refs),"source_readable_refs":sorted(readable)}
        packets.append(packet)
        if cycle in CUTS:
            cue=cue_from_window(packets[-4:])
            heldout=_heldout(n,regime,cycle,cue,future)
            checkpoints.append({"cut":cycle,"scope":packet["scope"],"revision":revision,
                                "factors":list(active),"cue":cue,
                                "catalog_units":[{"id":f"c{cycle}-k{i}","query":q["id"],"truth":q["truth"]}
                                                 for i,q in enumerate(catalog,1)],
                                "heldout":heldout})
    public={"profile":PROFILE,"life":life,"world_count":n,"catalog":catalog,"packets":packets}
    private={"profile":PROFILE,"life":life,"stratum":regime+"/"+roots_kind,
             "cue_regime":regime,"dependency_regime":roots_kind,
             "latent_assignments":[{"revision":1,"world":w1},{"revision":2,"world":w2}],
             "checkpoints":checkpoints}
    validate_life(public,private)
    return public,private


def _keys(x, keys, message):
    require(type(x) is dict and set(x)==set(keys.split()), message)


def validate_life(public,private):
    """Check trusted dev data lineage/shape and construction invariants."""
    _keys(public,"profile life world_count catalog packets","policy fields")
    _keys(private,"profile life stratum cue_regime dependency_regime latent_assignments checkpoints","evaluator fields")
    life=public["life"]
    require(type(life) is str and len(life)==33 and life[0]=="l"
            and all(c in "0123456789abcdef" for c in life[1:]),"Life identity")
    require(public["profile"]==private["profile"]==PROFILE and private["life"]==life,"profile binding")
    n=public["world_count"]
    require(type(n) is int and n in (8,16,32) and public["catalog"]==known_catalog(n),"known catalog")
    regime=private["cue_regime"]
    roots_kind=private["dependency_regime"]
    require(regime in KINDS and roots_kind in protocol.ROOTS
            and private["stratum"]==regime+"/"+roots_kind,"stratum binding")
    lat=private["latent_assignments"]
    require(type(lat) is list and len(lat)==2,"latent inventory")
    for i,x in enumerate(lat,1):
        _keys(x,"revision world","latent fields")
        require(x["revision"]==i and type(x["world"]) is int and 0<=x["world"]<n,"latent value")
    require((lat[0]["world"]^lat[1]["world"])>>3==0,"nuisance revision")
    require(type(public["packets"]) is list and len(public["packets"])==12,"packet inventory")
    require(type(private["checkpoints"]) is list and len(private["checkpoints"])==3,"checkpoint inventory")
    cps={}
    for cp in private["checkpoints"]:
        _keys(cp,"cut scope revision factors cue catalog_units heldout","checkpoint fields")
        require(cp["cut"] in CUTS and cp["cut"] not in cps,"checkpoint cut")
        cps[cp["cut"]]=cp
    require(set(cps)==set(CUTS),"missing checkpoint")
    seen_factors=set()
    active=[]
    certain_heldout=0
    catalog=public["catalog"]
    forbidden={q["truth"] for q in catalog}|{((1<<n)-1)^q["truth"] for q in catalog}
    for cycle,p in enumerate(public["packets"],1):
        _keys(p,"cycle scope revision context_changed episode new_factors eligible_refs source_readable_refs","packet fields")
        rev=1+(cycle-1)//6
        offset=1+(cycle-1)%6
        if offset==1:
            active=[]
        require(p["cycle"]==cycle and p["revision"]==rev and p["scope"]==f"{life}-r{rev}"
                and p["context_changed"] is (cycle==7),"context sequence")
        ep=p["episode"]
        _keys(ep,"ref topic outcome recorded_reason operational_query new_factor_ref","episode fields")
        require(ep["ref"]==f"e-{life}-{cycle}" and ep["topic"] in TOPICS
                and ep["outcome"] in ("OK","FAIL") and ep["recorded_reason"] in (None,"SCHEDULED_TASK")
                and ep["operational_query"] in tuple(ep["topic"]),"episode record")
        fs=p["new_factors"]
        require(type(fs) is list and len(fs)==int(offset!=6),"factor arrival")
        require(ep["new_factor_ref"]==(fs[0]["ref"] if fs else None),"episode factor link")
        for f in fs:
            _keys(f,"ref roots allowed capture_cycle","factor fields")
            group=offset if roots_kind=="distinct_alternatives" else (1 if offset<=2 else 3 if offset<=4 else 5)
            require(f["ref"]==f"f-{life}-r{rev}-{offset}" and f["ref"] not in seen_factors
                    and f["roots"]==[f"s-{life}-r{rev}-{group}"] and f["capture_cycle"]==cycle,
                    "source identity/lineage")
            hidden=lat[rev-1]["world"]
            mask=f["allowed"]
            require(type(mask) is int and 0<mask<(1<<n) and mask&(1<<hidden),"factor consistency")
            if offset<=2:
                expected={truth_mask(n,lambda w:bit(w,"x")==bit(hidden,"x"))}
            elif offset<=4 and roots_kind=="distinct_alternatives":
                expected={truth_mask(n,lambda w:bit(w,"y")==bit(hidden,"y"))}
            elif offset<=4:
                expected={truth_mask(n,lambda w:(bit(w,"x")^bit(w,"y"))==(bit(hidden,"x")^bit(hidden,"y")))}
            else:
                expected={truth_mask(n,lambda w:bit(w,"z")==bit(hidden,"z")),(1<<n)-1}
            require(mask in expected,"factor semantics")
            seen_factors.add(f["ref"])
            active.append(f)
        refs=full_refs(active)
        down={active[0]["roots"][0]} if offset in (5,6) else set()
        readable=set().union(*(factor_requirements(x) for x in active
                               if factor_requirements(x).isdisjoint(down)))
        require(len(active)<=10 and len(refs)<=12 and p["eligible_refs"]==sorted(refs)
                and p["source_readable_refs"]==sorted(readable),"source scope/availability")
        if cycle not in CUTS:
            continue
        cp=cps[cycle]
        require(cp["scope"]==p["scope"] and cp["revision"]==rev and cp["factors"]==active
                and cp["cue"]==cue_from_window(public["packets"][cycle-4:cycle]),"checkpoint prefix binding")
        require(cp["catalog_units"]==[{"id":f"c{cycle}-k{i}","query":q["id"],"truth":q["truth"]}
                                     for i,q in enumerate(catalog,1)],"catalog inventory")
        require(type(cp["heldout"]) is list and len(cp["heldout"])==4,"heldout count")
        masks=set()
        for i,q in enumerate(cp["heldout"],1):
            _keys(q,"id topic values truth anchor draw","heldout fields")
            anchor=cycle==4 and i==1
            require(q["id"]==f"c{cycle}-h{i}" and q["anchor"] is anchor,"heldout identity")
            require(q["topic"]=="xy" and q["draw"] is None if anchor else
                    q["topic"]==demand_topic(regime,cycle,cp["cue"],q["draw"]),"heldout demand")
            require(type(q["values"]) is list and len(q["values"])==2 and all(type(v) is int and v in (0,1) for v in q["values"]),
                    "heldout predicate values")
            require(type(q["truth"]) is int and q["truth"]==conjunction(n,q["topic"],q["values"])
                    and q["truth"] not in forbidden|masks,"heldout predicate separation")
            masks.add(q["truth"])
            status=direct_status(n,active,q["truth"])
            require(status!="INCONSISTENT_INPUT","primary consistency")
            if anchor:
                require(status in ("PROVED_TRUE","PROVED_FALSE"),"certain anchor construction")
            certain_heldout+=int(status in ("PROVED_TRUE","PROVED_FALSE"))
    require(len(seen_factors)==10 and certain_heldout>=1,"development Life validity")


def development_cohort():
    lives=[]
    slot=0
    for regime in KINDS:
        for roots_kind in protocol.ROOTS:
            for _ in range(8):
                lives.append(build_development_life(slot,regime,roots_kind))
                slot+=1
    rng_for(0,"order").shuffle(lives)
    require(len({a["life"] for a,b in lives})==64,"duplicate Life")
    return tuple(lives)


def manifest(lives):
    """Counts/hashes of generated inputs and validity labels; no arm results."""
    strata=Counter()
    statuses=Counter()
    by_regime={}
    world_counts=Counter()
    files=[]
    flip_x=0
    unchanged_revision=0
    repeat_lives=0
    factors=0
    source_outage_cycles=0
    shared_root_lives=0
    demand_matches=Counter()
    for public,private in lives:
        validate_life(public,private)
        life=public["life"]
        n=public["world_count"]
        regime=private["cue_regime"]
        strata[private["stratum"]]+=1
        world_counts[str(n)]+=1
        hidden=private["latent_assignments"]
        flip_x+=int((hidden[0]["world"]^hidden[1]["world"])&1!=0)
        unchanged_revision+=int(hidden[0]["world"]==hidden[1]["world"])
        packets=public["packets"]
        repeat_lives+=int(len({p["episode"]["topic"] for p in packets})<len(packets))
        factors+=sum(len(p["new_factors"]) for p in packets)
        source_outage_cycles+=sum(p["eligible_refs"]!=p["source_readable_refs"] for p in packets)
        all_factors=[f for p in packets for f in p["new_factors"]]
        roots=[r for f in all_factors for r in f["roots"]]
        shared_root_lives+=int(len(set(roots))<len(roots))
        per=by_regime.setdefault(regime,Counter())
        for cp in private["checkpoints"]:
            for q in cp["heldout"]:
                state=direct_status(n,cp["factors"],q["truth"])
                statuses[state]+=1
                per[state]+=1
                if not q["anchor"]:
                    demand_matches[regime+"/units"]+=1
                    demand_matches[regime+"/cue_match"]+=int(q["topic"]==cp["cue"])
        # Exact byte identities for separately serialized development objects.
        files.append({"life":life,"policy_sha256":sha(wire(public)+b"\n"),
                      "evaluator_sha256":sha(wire(private)+b"\n"),
                      "policy_bytes":len(wire(public))+1,"evaluator_bytes":len(wire(private))+1})
    require(len(lives)==64 and len(strata)==8 and all(x==8 for x in strata.values()),"development balance")
    require(len({f["life"] for f in files})==64,"manifest unique Life")
    return {"profile":PROFILE,"synthetic_only":True,"development_only":True,
            "comparative_execution_allowed":False,"evaluation_cohort_generated":False,
            "development_seed_sha256":sha(DEV_SEED),"lives":64,"cycles":768,"checkpoints":192,
            "catalog_units":768,"heldout_units":768,"anchors":64,"factor_records":factors,
            "strata":dict(sorted(strata.items())),"world_counts":dict(sorted(world_counts.items())),
            "revision_flips_x":flip_x,"revision_same_latent":unchanged_revision,
            "repeated_topic_lives":repeat_lives,"shared_root_lives":shared_root_lives,
            "archive_outage_cycles":source_outage_cycles,"heldout_reference_statuses":dict(sorted(statuses.items())),
            "heldout_statuses_by_regime":{k:dict(sorted(v.items())) for k,v in sorted(by_regime.items())},
            "demand_cue_matches":dict(sorted(demand_matches.items())),
            "files":files}
