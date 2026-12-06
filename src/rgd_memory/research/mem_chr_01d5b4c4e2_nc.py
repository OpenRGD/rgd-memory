"""NC1: offline, common reflective planner and fixed sham control.

No persistent duplicate of MC1/ML1/SC1. No allocator, oracle, scoring,
source access, truth promotion or actuation. All vectors are candidates.
"""
from __future__ import annotations

from .mem_chr_01d5b4c4e2_meter import current, metered, wire as metered_wire, parse as metered_parse, sha as metered_sha

from itertools import permutations
from . import mem_chr_01d5b4c4e2_ml as ml
from . import mem_chr_01d5b4c4e2_sc as sc

PROFILE = "NC1"
MODES = {"M0":"BASE","M1":"BASE","M2":"ALIGNED","M3":"BASE","M4":"SHAM"}
TOPICS = ("x","y","z")
BOOSTS = (2,4,6)


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


@metered("nc.increment")
def increment(failures):
    """Retain the historical bounded count heuristic, not absolute weights."""
    require(type(failures) is int and 1<=failures<=3,"qualified failure count")
    return min(6,2*failures)


@metered("nc.maps")
def maps(deltas):
    """Separate increment permutation diagnostic; never an arm selection rule.

    Only the same eligible topic set; preserve the increment multiset.
    Choose lexicographically first nonidentity distinct mapping, if any.
    No source, provenance, truth, or candidate attachment is moved.
    """
    require(type(deltas) is dict and set(deltas)<=set(TOPICS)
            and all(type(v) is int and v in BOOSTS for v in deltas.values()),
            "increment domain")
    keys=sorted(deltas)
    original=tuple(deltas[k] for k in keys)
    zero=dict.fromkeys(keys,0)
    distinct=sorted(set(permutations(original))-{original})
    category=("EMPTY" if not keys else "SINGLETON" if len(keys)==1
              else "EQUAL_DELTAS" if not distinct else "PERMUTABLE")
    alternative=dict(zip(keys,distinct[0])) if distinct else None
    return {"category":category,"aligned":dict(zip(keys,original)),
            "sham":zero,"permutation":alternative,
            "nonidentity_permutations":len(distinct),
            "sham_l1":sum(original),
            "permutation_l1":sum(abs(deltas[k]-alternative[k]) for k in keys)
                             if alternative is not None else 0}


@metered("nc.add")
def add(base,deltas):
    require(type(base) is dict and set(base)=={"query","pair"}
            and set(base["query"])==set(sc.QIDS)
            and set(base["pair"])==set(sc.TOPICS)
            and all(type(v) is int and 1<=v<=100
                    for a in base.values() for v in a.values()),"base domain")
    require(type(deltas) is dict and set(deltas)<=set(TOPICS)
            and all(type(v) is int and v in (0,*BOOSTS) for v in deltas.values()),
            "delta domain")
    query={q:v+deltas.get(q,0) for q,v in base["query"].items()}
    # No silent clipping: the permitted SC1 domain has sufficient headroom.
    require(all(v<=100 for v in query.values()),"boost saturation")
    return {"query":query,"pair":dict(base["pair"])}


@metered("nc.plan")
def plan(stats_raw):
    """One trusted, canonical SC1 snapshot. Same computation for M2/M4.

    ML1 closure and retirement govern eligibility. Legacy absolute weights
    and the archived shuffle marker are provenance only, never new boosts.
    Candidate-selected vector is NOT applied to any policy here.
    """
    lesson_raw,s,codes=sc.open_envelope(stats_raw)
    _,_,batches=ml.open_envelope(lesson_raw)
    base=sc.priorities(sc.events(codes,s["cycle"]),s["cycle"])
    traces={t["episode"]:t for t in s["traces"]}
    candidates=[]
    deltas={}
    for b in batches:
        for r in b[3]:
            q=r[0]
            status=ml.evidence_status(s,b,r)
            boost=None
            if status=="LOCAL_MATCH":
                # ML1 checked exact slot/trace commitment and contrasting
                # outcomes. Re-derive count from those same trace ordinals.
                selected=[traces[e] for e in ml.episodes_for(s,b[0],r[3])]
                failures=sum(t["outcome"]=="FAIL" for t in selected)
                boost=increment(failures)
                require(q not in deltas,"duplicate supported topic")
                deltas[q]=boost
            candidates.append({"origin_cycle":b[0],"q":q,
                "support_sha256":r[4],"origin_mc1_sha256":b[1],
                "status":status,"increment":boost})
    require(s["arm"] in ("M2","M4") or not candidates,"control contamination")
    mapping=maps(deltas)
    aligned=add(base,mapping["aligned"])
    sham=add(base,mapping["sham"])
    perm=(add(base,mapping["permutation"])
          if mapping["permutation"] is not None else None)
    mode=MODES[s["arm"]]
    selected=aligned if mode=="ALIGNED" else sham if mode=="SHAM" else base
    return {"profile":PROFILE,"life":s["life"],"arm":s["arm"],"cycle":s["cycle"],
            "scope":s["scope"],"sc1_sha256":ml.sha(stats_raw),
            "mode":mode,"candidates":candidates,"base":base,
            "mapping":mapping,"aligned_weights":aligned,"sham_weights":sham,
            "diagnostic_permutation_weights":perm,"candidate_selected_weights":selected,
            "candidate_selected_l1":sum(abs(selected["query"][q]-base["query"][q])
                                        for q in sc.QIDS),
            "persistent_bytes_added":0,"policy_consumption":False,
            "truth_authorized":False,"cost_equality_verified":False}
