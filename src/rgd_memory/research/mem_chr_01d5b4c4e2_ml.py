"""ML1: bounded offline lesson lifecycle over unchanged MC1 states.

A lesson is a past-only candidate, never a truth assertion, an access grant
or an action instruction. No policy consumes this envelope yet.
"""
from __future__ import annotations

from .mem_chr_01d5b4c4e2_meter import current, metered, wire as metered_wire, parse as metered_parse, sha as metered_sha

import hashlib
from . import mem_chr_01d5b4c4e2_mc as mc
from . import mem_chr_01d5b4c4e2_legacy as legacy

PROFILE = "ML1"
CUTS = (4,8,12)
MAX_ENVELOPE = 8192
RETIRE = ("DENIED","CONFLICT","REVOKED","SUPERSEDED")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return metered_sha(raw)


def digest(value):
    return sha(mc.wire(value))


@metered("ml.hex_digest")
def hex_digest(value):
    require(type(value) is str and len(value)==64 and
            all(c in "0123456789abcdef" for c in value),"digest shape")


@metered("ml.state")
def state(raw):
    return mc.parse(mc.decode(raw),mc.MAX_LEGACY)


@metered("ml.origin_scope")
def origin_scope(s,cut):
    return mc.context(s["life"],cut)[1]


@metered("ml.refs_for")
def refs_for(s,cut,codes):
    codes=mc.sequence(codes)
    require(bool(codes) and all(type(x) is int and 1<=x<=10 for x in codes),
            "reference codes")
    require(len(set(codes))==len(codes),"duplicate reference")
    require(all((cut-1)//6*6+1+(x-1)%5<=cut for x in codes),"future reference")
    return [mc.ref_value(origin_scope(s,cut),x) for x in codes]


@metered("ml.episodes_for")
def episodes_for(s,cut,ordinals):
    ordinals=mc.sequence(ordinals,limit=4)
    require(len(ordinals)>=2 and all(type(x) is int and
            (cut-1)//6*6<x<=cut for x in ordinals),"episode scope")
    require(len(set(ordinals))==len(ordinals),"duplicate episode")
    return [mc.episode_value(s["life"],x) for x in ordinals]


@metered("ml.support")
def support(s,cut,q,weight,codes,ordinals):
    """Only current exact local closure can reproduce this commitment."""
    require(s["scope"]==origin_scope(s,cut),"support scope")
    refs=refs_for(s,cut,codes)
    episodes=episodes_for(s,cut,ordinals)
    m=current()
    if not set(refs)<=legacy.exact_refs(s,m):
        return None
    local={t["episode"]:t for t in s["traces"]}
    if not set(episodes)<=set(local):
        return None
    selected=[local[e] for e in episodes]
    # Compare both content and exact semantic closure, not just identifiers.
    if (any(q not in t["topic"] for t in selected) or
        {t["outcome"] for t in selected}!={"OK","FAIL"} or
        set(refs)!=set().union(*(set(t["refs"]) for t in selected))):
        return "CONFLICT"
    return digest(["ML1-support",s["life"],s["arm"],cut,q,weight,
                   [[r,s["slots"][r]] for r in refs],selected])


@metered("ml.evidence_status")
def evidence_status(s,batch,row):
    cut=batch[0]
    q,weight,codes,episodes,commitment,retired=row
    if retired is not None:
        return retired[0]
    if origin_scope(s,cut)!=s["scope"]:
        return "HISTORICAL"
    if not set(refs_for(s,cut,codes))<=set(s["eligible_refs"]):
        return "DENIED"
    actual=support(s,cut,q,weight,codes,episodes)
    if actual is None:
        return "UNAVAILABLE"
    return "LOCAL_MATCH" if actual==commitment else "CONFLICT"


@metered("ml.validate_batches")
def validate_batches(s,batches):
    mc.sequence(batches,limit=3)
    require(s["arm"] in legacy.REFLECTIVE or not batches,"control lesson state")
    last=0
    active_topics=set()
    for b in batches:
        cut,origin,shuffled,rows=mc.sequence(b,length=4)
        require(type(cut) is int and cut in CUTS and last<cut<=s["cycle"]
                and cut<=s["last_review_cycle"],"admission order/fence")
        last=cut
        hex_digest(origin)
        require(type(shuffled) is bool and (s["arm"]=="M4" or not shuffled),"shuffle")
        mc.sequence(rows,limit=3)
        require(bool(rows),"empty batch")
        seen=set()
        for row in rows:
            q,weight,codes,episodes,commitment,retired=mc.sequence(row,length=6)
            require(type(q) is str and q in ("x","y","z") and q not in seen,
                    "lesson topic")
            seen.add(q)
            mc.integer(weight,0,100)
            refs_for(s,cut,codes)
            episodes_for(s,cut,episodes)
            hex_digest(commitment)
            if retired is not None:
                reason,when=mc.sequence(retired,length=2)
                require(reason in RETIRE,"retirement reason")
                mc.integer(when,cut,s["cycle"])
            else:
                key=(origin_scope(s,cut),q)
                require(key not in active_topics,"unsuperseded duplicate topic")
                active_topics.add(key)


@metered("ml.seal")
def seal(compact,batches):
    s=state(compact)
    validate_batches(s,batches)
    raw=mc.wire([PROFILE,mc.parse(compact,mc.MAX_COMPACT),batches])
    require(len(raw)<=MAX_ENVELOPE,"envelope bound")
    return raw


@metered("ml.open_envelope")
def open_envelope(raw):
    profile,packed,batches=mc.sequence(mc.parse(raw,MAX_ENVELOPE),length=3)
    require(profile==PROFILE,"envelope profile")
    compact=mc.wire(packed)
    s=state(compact)
    validate_batches(s,batches)
    for b in batches:
        for r in b[3]:
            require(r[5] is not None or evidence_status(s,b,r) not in
                    ("DENIED","CONFLICT"),"unrecorded terminal transition")
    return compact,s,batches


@metered("ml.begin")
def begin(compact):
    s=state(compact)
    require(s["cycle"]==0 and s["last_review_cycle"]==0,"initial context")
    return seal(compact,[])


@metered("ml.admission")
def admission(prior,current,prefit,raw,*,review_gate=legacy.adopt_review):
    """Re-use the old deterministic proposal/approval gate, never invent a lesson."""
    require(current["arm"] in legacy.REFLECTIVE and current["cycle"] in CUTS,
            "admission opportunity")
    cut=current["cycle"]
    require(all(prefit[k]==current[k] for k in
                ("life","arm","world_count","cycle","revision","scope"))
            and set(prefit["eligible_refs"])==set(current["eligible_refs"]),
            "prefit scope/eligibility")
    require(prefit["last_review_cycle"]==current["last_review_cycle"]==cut
            and prior["last_review_cycle"]<cut,"admission replay fence")
    proposal=prefit["review"]
    require(proposal is not None and proposal["cycle"]==cut,"missing review")
    before={**prefit,"review":None,"last_review_cycle":prior["last_review_cycle"]}
    gate=review_gate(before,proposal,current())
    require(mc.wire(gate)==mc.wire(prefit),"admission gate mismatch")
    rows=[]
    for a in proposal["assignments"]:
        codes=[mc.ref_code(prefit["scope"],r) for r in a["refs"]]
        episodes=[mc.episode_code(prefit["life"],e) for e in a["episodes"]]
        h=support(prefit,cut,a["q"],a["weight"],codes,episodes)
        hex_digest(h)
        rows.append([a["q"],a["weight"],codes,episodes,h,None])
    return [cut,sha(raw),proposal["shuffled"],rows]


@metered("ml.advance")
def advance(prior_raw,current_compact,*,prefit_compact=None,revoke=(),
            review_gate=legacy.adopt_review):
    """One exact forward cycle; prior envelope is a trusted fixture input.

    No external source port, automatic retrieval, scoring or policy update.
    Local mismatch/denial and explicit synthetic revocation are sticky.
    review_gate is a trusted internal dependency, not a wire parameter.
    Default preserves archived C.4B behavior exactly.
    """
    _,prior,batches=open_envelope(prior_raw)
    current=state(current_compact)
    require(all(prior[k]==current[k] for k in ("life","arm","world_count"))
            and current["cycle"]==prior["cycle"]+1,"transition identity/ordinal")
    cut=current["cycle"]
    if prefit_compact is None:
        require(current["last_review_cycle"]==prior["last_review_cycle"],
                "missing admission evidence")
    else:
        prefit=state(prefit_compact)
        b=admission(prior,current,prefit,prefit_compact,review_gate=review_gate)
        require(not batches or batches[-1][0]<cut,"duplicate admission")
        for old in batches:
            if origin_scope(current,old[0])==current["scope"]:
                for r in old[3]:
                    if r[5] is None and r[0] in {a[0] for a in b[3]}:
                        # Do not mask an observable denial or content conflict.
                        status=evidence_status(current,old,r)
                        r[5]=[status if status in ("DENIED","CONFLICT")
                              else "SUPERSEDED",cut]
        batches.append(b)
    require(type(revoke) in (tuple,list) and len(revoke)<=9,"revocation bound")
    requested=[]
    for key in revoke:
        require(type(key) in (tuple,list) and len(key)==2 and
                type(key[0]) is int and type(key[1]) is str,"revocation key")
        requested.append(tuple(key))
    require(len(set(requested))==len(requested),"duplicate revocation")
    known={(b[0],r[0]) for b in batches for r in b[3]}
    require(set(requested)<=known,"unknown revocation")
    for b in batches:
        for r in b[3]:
            if r[5] is not None:
                continue
            status=evidence_status(current,b,r)
            if (b[0],r[0]) in requested:
                r[5]=["REVOKED",cut]
            elif status in ("DENIED","CONFLICT"):
                r[5]=[status,cut]
    result=seal(current_compact,batches)
    open_envelope(result)
    return result


@metered("ml.inspect")
def inspect(raw):
    compact,s,batches=open_envelope(raw)
    items=[]
    for b in batches:
        for r in b[3]:
            items.append({"origin_cycle":b[0],"origin_scope":origin_scope(s,b[0]),
                          "q":r[0],"candidate_weight":r[1],
                          "origin_mc1_sha256":b[1],"shuffled":b[2],
                          "refs":refs_for(s,b[0],r[2]),
                          "episodes":episodes_for(s,b[0],r[3]),
                          "support_sha256":r[4],"retirement":r[5],
                          "evidence_status":evidence_status(s,b,r),
                          "truth_authorized":False,"priority_applied":False})
    return {"cycle":s["cycle"],"context_bytes":len(compact),
            "envelope_bytes":len(raw),"additional_bytes":len(raw)-len(compact),
            "lessons":items,"policy_consumption":False}
