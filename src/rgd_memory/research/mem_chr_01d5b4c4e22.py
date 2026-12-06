"""E.2.1 qualified single-transition UP1 envelope pipeline.

No public validation token, cache across transitions, allocation, recovery or
score. The only public inputs remain a header/arm or prior/current packet.
The transition owns every decoded object; prior context and batch rows are
read-only by convention, new rows/fences are copy-on-write. No external
callback or object escapes as accepted state: only canonical UP1 bytes.
"""
from __future__ import annotations

from . import mem_chr_01d5a as protocol
from . import mem_chr_01d5b4c4e2 as e2
from . import mem_chr_01d5b4c4e2_mc as mc
from . import mem_chr_01d5b4c4e2_ml as ml
from . import mem_chr_01d5b4c4e2_sc as sc
from . import mem_chr_01d5b4c4e2_nc as nc
from . import mem_chr_01d5b4c4e2_legacy as old
from .mem_chr_01d5b4c4e2_meter import current, size
from .mem_chr_01d5b4c4e21_meter import exact, array
from .mem_chr_01d5b4c4e22_meter import LessonMeter
from .mem_chr_01d5b4c4e22_lessons import Catalog, ResolvedView, batch_bytes, plan_artifact
from .mem_chr_01d5b4c4e21_fragments import (parse_array,splice_review,
    episode_ordinal,plan_artifact as base_plan_artifact)

LAB_CAP=e2.LAB_CAP
PHASES_INIT=e2.PHASES_INIT
PHASES_STEP=e2.PHASES_STEP
# Conservative logical-byte envelopes, NOT Python heap bounds. The legacy
# expanded domain is bounded by the fixed synthetic schema, 10 possible
# references, 4 trace/window rows, 3 review assignments and 12 cycles.
EXPANDED_BOUND=8192
FAULTS=(ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError)
require=e2.require


class Journal(e2.Journal):
    def __init__(self,cap,work_limit):
        self.m=LessonMeter(cap,work_limit)
        self.catalog=Catalog()
        self.rows=[]
        self.active=None

    def receipt(self,prior,result,plan):
        r=super().receipt(prior,result,plan)
        r["profile"]="UP1-E22-phase-ledger-v3"
        r["qualified_envelope_reuse"]=True
        r["resolved_lesson_metadata"]=True
        r["unmetered_or_uncertified"]+=["owned_object_heap_and_static_tariff_bounds"]
        return r


def _identity(prior,s):
    require(all(prior[k]==s[k] for k in ("life","arm","world_count")) and
            s["cycle"]==prior["cycle"]+1,"transition identity/ordinal")


def _fence(s,batches):
    require(s["review"] is None and all(not b[2] for b in batches),
            "legacy rotation or temporary review in accepted state")
    require(s["last_review_cycle"]==(batches[-1][0] if batches else 0),
            "lesson fence mismatch")


def _open_prior(raw,j):
    """Exactly one outer canonical parse; validate every nested contract."""
    m=j.m
    m.model("up.unpack")
    m.model("sc.open_envelope")
    m.model("ml.open_envelope")
    outer=mc.sequence(parse_array(raw,e2.MAX_ENVELOPE),length=2)
    require(outer[0]==e2.PROFILE,"UP1 profile")
    stats=mc.sequence(outer[1],length=3)
    require(stats[0]==sc.PROFILE,"statistical profile")
    lessons=mc.sequence(stats[1],length=3)
    require(lessons[0]==ml.PROFILE,"envelope profile")
    packed=mc.sequence(lessons[1],length=11)
    batches=lessons[2]
    cycle=mc.integer(packed[4],0,12)
    # A canonical subarray cannot exceed its containing canonical raw bytes.
    # Only large non-lab inputs need explicit subarray sizing.
    for obj,limit in ((stats,sc.MAX_ENVELOPE),(lessons,ml.MAX_ENVELOPE),
                      (packed,mc.MAX_COMPACT)):
        if len(raw)>limit:
            require(size(obj)<=limit,"nested byte bound")
    m.own("prior_tree",len(raw),cycle)
    m.own("prior_expanded",old.MAX_STATE,cycle)
    s=mc.unpack(packed)
    m.reserve(mc.MAX_COMPACT)
    require(exact(mc.pack(s),packed),"noncanonical compact representation")
    j.catalog.validate(s,batches,prior=True)
    _fence(s,batches)
    view=ResolvedView(s,j.catalog) if batches else None
    for b in batches:
        for r in b[3]:
            require(r[5] is not None or view.status(b,r) not in
                    ("DENIED","CONFLICT"),"unrecorded terminal transition")
    codes=stats[2]
    sc.check_codes(s,codes)
    m.mark("PRIOR_QUALIFIED",cycle)
    return s,batches,codes


def _inverse_constructed(s,packed):
    """Direct exact inverse check on a newly packed, validated owned state.

    MC1.pack already checks the complete legacy state. Compare every
    retained field and all omitted/reconstructed fields without allocating
    a second expanded dictionary. Canonical alias identities are resolved
    once, not reconstructed for each occurrence.
    """
    m=current()
    m.model("e21.project",len(s["slots"])+len(s["window"])+len(s["traces"])+
            len(s["eligible_refs"])+len(s["catalog"]))
    profile,life,arm,n,cycle,fence,eligible,slots,window,traces,review=packed
    require(exact([profile,life,arm,n,cycle,fence],
                  ["MC1",s["life"],s["arm"],s["world_count"],s["cycle"],
                   s["last_review_cycle"]]),"compact header inverse")
    rev,scope=mc.context(life,cycle)
    require(exact(rev,s["revision"]) and exact(scope,s["scope"]) and
            exact(s["profile"],old.PROFILE) and review is None and
            s["review"] is None,"omitted metadata inverse")
    # The retained complete validator already recomputed the catalog masks.
    # Enforce exact native types as well, avoiding Python bool/int equality.
    require(type(s["catalog"]) is list and all(type(x["id"]) is str and
            type(x["truth"]) is int for x in s["catalog"]),"catalog inverse type")
    require(len(eligible)==len(s["eligible_refs"]),"eligible inverse length")
    aliases={}
    for ident,r in zip(eligible,s["eligible_refs"]):
        require(type(ident) is int and ident not in aliases and
                exact(mc.ref_value(scope,ident),r),"eligible inverse")
        aliases[ident]=r
    def resolve(ident):
        m.model("e21.lookup",1)
        require(type(ident) is int and ident in aliases,"unbound compact alias")
        return aliases[ident]
    def match_refs(codes,refs):
        return len(codes)==len(refs) and all(exact(resolve(c),r)
                                              for c,r in zip(codes,refs))
    require(len(slots)==len(s["slots"]),"slot inverse length")
    seen=set()
    for entry in slots:
        ident,tier=entry[:2]
        r=resolve(ident)
        require(r not in seen and r in s["slots"],"slot inverse identity")
        seen.add(r)
        row=s["slots"][r]
        require(exact(row["kind"],"root" if ident<=5 else "factor") and
                exact(row["capture"],(rev-1)*6+1+(ident-1)%5) and
                type(tier) is int and 0<=tier<=1 and
                exact(row["tier"],mc.TIERS[tier]),"omitted slot inverse")
        if ident<=5:
            require(len(entry)==2,"root inverse")
        else:
            require(len(entry)==5 and exact(row["width"],entry[2]) and
                    exact(row["mask"],entry[3]) and
                    match_refs(entry[4],row["roots"]),"factor inverse")
    require(len(window)==len(s["window"]) and len(traces)==len(s["traces"]),
            "window/trace inverse length")
    keys=("cycle","topic","outcome","q")
    for row,w in zip(s["window"],window):
        require(len(w)==4 and all(exact(row[k],v) for k,v in zip(keys,w)),
                "window inverse")
    for row,t in zip(s["traces"],traces):
        require(len(t)==6 and all(exact(row[k],v) for k,v in zip(keys,t[:4])) and
                exact(row["episode"],mc.episode_value(life,t[0])) and
                match_refs(t[4],row["refs"]) and
                exact(t[5],row["recorded_reason"]),"trace inverse")


def _pack_context(s,j,name):
    """One validation/pack and type-strict lossless structural round trip."""
    m=j.m
    m.reserve(mc.MAX_COMPACT)
    packed=mc.pack(s)
    _inverse_constructed(s,packed)
    raw=mc.wire(packed)
    require(len(raw)<=mc.MAX_COMPACT,"compact byte bound")
    m.own(name+"_tree",len(raw),s["cycle"])
    j.bytes(name,raw)
    return packed,raw


def _proposal(s,packed,raw,artifact,j):
    """The already-qualified context is not rebuilt when no proposal exists.

    The retained deterministic gate still checks the exact own-input proposal.
    A changed fence is constructed as a new context and packed array; old
    context/bytes remain immutable, with no free validation token.
    """
    m=j.m
    proposal=e2.common_proposal(s,m) if s["arm"] in old.REFLECTIVE else None
    if proposal is None:
        m.model("e21.alias")
        j.active["artifacts"]["current_MC1"]=dict(artifact)
        m.mark("COMPACT_REUSED",s["cycle"])
        return s,packed,raw,None
    cut=s["cycle"]
    require(cut in ml.CUTS and s["last_review_cycle"]<cut,"admission replay fence")
    m.model("e21.copy",len(s))
    prefit=e2.common_gate(s,proposal,m)
    require(exact(prefit,{**s,"review":proposal,"last_review_cycle":cut}),
            "admission gate mismatch")
    # Revalidate the changed review with the retained semantic checks.
    # The base context was already inverse-checked, so only new fields need
    # inverse reconstruction. Direct ordinal parsing replaces a 12-step
    # linear search; exact episode identity and future fence are checked.
    # Base state was fully validated and inverse-checked, and common_gate
    # independently recomputed the exact proposal AND review_valid().
    # No changed base fields survive the exact equality immediately above.
    # Validate only new review fields before reconstructing them below.
    m.model("e22.review_delta",len(proposal["assignments"]))
    require(type(proposal) is dict and set(proposal)=={"scope","cycle","shuffled","assignments"}
            and proposal["scope"]==s["scope"] and type(proposal["cycle"]) is int
            and proposal["cycle"]==cut and proposal["shuffled"] is False
            and type(proposal["assignments"]) is list and
            1<=len(proposal["assignments"])<=3,"review delta shape")
    seen=set()
    for assignment in proposal["assignments"]:
        require(type(assignment) is dict and set(assignment)==
                {"q","weight","refs","episodes","tag","reminder","lesson"}
                and type(assignment["q"]) is str and assignment["q"] in ("x","y","z")
                and assignment["q"] not in seen and type(assignment["weight"]) is int
                and 0<=assignment["weight"]<=100
                and type(assignment["refs"]) is list and 1<=len(assignment["refs"])<=10
                and all(type(r) is str for r in assignment["refs"])
                and len(set(assignment["refs"]))==len(assignment["refs"])
                and type(assignment["episodes"]) is list and
                1<=len(assignment["episodes"])<=4 and
                all(type(e) is str for e in assignment["episodes"])
                and assignment["tag"]=="REVISIT" and
                assignment["reminder"]=="CHECK_CONTEXT" and
                assignment["lesson"]=="TEST_CANDIDATE","review delta assignment")
        seen.add(assignment["q"])
    m.reserve(mc.MAX_COMPACT)
    m.model("e21.copy",len(packed)+len(proposal["assignments"])*4)
    review_rows=[]
    rebuilt=[]
    for a in proposal["assignments"]:
        codes=[mc.ref_code(s["scope"],r) for r in a["refs"]]
        ordinals=[episode_ordinal(s["life"],e) for e in a["episodes"]]
        require(all(e<=cut for e in ordinals),"future review dependency")
        review_rows.append([a["q"],a["weight"],codes,ordinals])
        rebuilt.append({"q":a["q"],"weight":a["weight"],
                "refs":[mc.ref_value(s["scope"],r) for r in codes],
                "episodes":[mc.episode_value(s["life"],e) for e in ordinals],
                "tag":"REVISIT","reminder":"CHECK_CONTEXT","lesson":"TEST_CANDIDATE"})
    require(exact(proposal,{"scope":s["scope"],"cycle":cut,
                           "shuffled":False,"assignments":rebuilt}),
            "review inverse")
    prefit_raw=splice_review(raw,s["last_review_cycle"],cut,
                             mc.wire([cut,False,review_rows]))
    m.own("prefit_tree",len(prefit_raw),cut)
    j.bytes("prefit_MC1",prefit_raw)
    origin=j.active["artifacts"]["prefit_MC1"]["sha256"]
    m.mark("PREFIT_QUALIFIED",cut)
    # Only the replay fence changes in the current context. New packed review
    # is deliberately NOT persisted. No old qualification is transferred to
    # changed lesson status; LESSON computes it again from current evidence.
    m.model("e21.copy",len(s)+len(packed))
    t={**prefit,"review":None}
    final_packed=list(packed)
    final_packed[5]=cut
    require(final_packed[-1] is None and t["review"] is None,"temporary review")
    compact=splice_review(raw,s['last_review_cycle'],cut,b'null')
    require(len(compact)<=mc.MAX_COMPACT,"current compact bound")
    m.own("fenced_tree",len(compact),cut)
    j.bytes("current_MC1",compact)
    m.mark("FENCE_CHANGED",cut)
    return t,final_packed,compact,(prefit,review_rows,origin)


def _lessons(prior,batches,s,prefit,j):
    """One current-context qualification per old active row; sticky retirement.

    New rows are admitted from the exact qualified prefit and current context,
    which differ only by temporary review. No status is carried across cycles.
    No external revocation request is a UP1 input.
    """
    m=j.m
    m.model("ml.advance" if prior is not None else "ml.begin")
    cut=s["cycle"]
    m.reserve(ml.MAX_ENVELOPE)
    if prior is not None:
        _identity(prior,s)
    else:
        require(cut==0 and s["last_review_cycle"]==0 and not batches,
                "initial context")
    view=ResolvedView(s,j.catalog) if batches or prefit is not None else None
    new=None
    if prefit is None:
        require(prior is None or s["last_review_cycle"]==prior["last_review_cycle"],
                "missing admission evidence")
    else:
        m.model("ml.admission")
        before,review_rows,origin=prefit
        require(prior is not None and s["arm"] in old.REFLECTIVE and cut in ml.CUTS and
                before["last_review_cycle"]==s["last_review_cycle"]==cut and
                prior["last_review_cycle"]<cut and
                (not batches or batches[-1][0]<cut),"admission identity/fence")
        # Same exact context, scope, slots, traces, eligibility; only the
        # temporary review differs. Gate already independently recomputed it.
        m.model("e22.metadata",len(s))
        require(set(before)==set(s) and s["review"] is None and
                all(before[k] is s[k] for k in s if k!="review"),
                "prefit/current owned closure mismatch")
        rows=[]
        for q,weight,codes,episodes in review_rows:
            d=j.catalog.resolve(s,cut,s["scope"],origin,q,weight,codes,episodes,None)
            h=view.support_descriptor(d)
            d=j.catalog.bind(s,d,h)
            rows.append([q,weight,codes,episodes,h,None])
        new=[cut,origin,False,rows]
    output=[]
    statuses={}
    topics={r[0] for r in new[3]} if new else set()
    for b in batches:
        next_rows=[]
        same_scope=bool(new) and ml.origin_scope(s,b[0])==s["scope"]
        for r in b[3]:
            status=r[5][0] if r[5] is not None else view.status(b,r)
            if r[5] is None:
                if status not in ("DENIED","CONFLICT") and same_scope and r[0] in topics:
                    status="SUPERSEDED"
                if status in ("DENIED","CONFLICT","SUPERSEDED"):
                    m.model("e21.copy",len(r)+2)
                    r=[*r[:5],[status,cut]]
            next_rows.append(r)
            statuses[(b[0],r[0])]=status
        m.model("e21.copy",len(b)+len(next_rows))
        output.append([*b[:3],next_rows])
    if new is not None:
        output.append(new)
        # Exact digest computed on the same local closure above. The only
        # field removed from prefit is review, which support() does not read.
        for r in new[3]:
            statuses[(cut,r[0])]="LOCAL_MATCH"
    j.catalog.validate(s,output,prior=False)
    _fence(s,output)
    require(len(statuses)==sum(len(b[3]) for b in output),"status inventory")
    m.mark("LESSONS_QUALIFIED",cut)
    return output,statuses


def _lesson_bytes(s,compact,batches,j):
    m=j.m
    m.model("ml.seal")
    rows=batch_bytes(s,batches,j.catalog) if batches else mc.wire(batches)
    m.own("lesson_rows_tree",len(rows),s["cycle"])
    raw=array((b'"ML1"',compact,rows),ml.MAX_ENVELOPE)
    j.bytes("ML1",raw)
    return raw


def _statistics(prior,s,codes,packet,lesson,j):
    m=j.m
    m.model("sc.advance" if prior is not None else "sc.begin")
    if prior is not None:
        _identity(prior,s)
        c,scope,e,t,o,q=mc.sequence(sc.signal(packet),length=6)
        require(type(c) is int and c==s["cycle"] and scope==s["scope"] and
                e==mc.episode_value(s["life"],c),"signal scope/ordinal")
        require(type(t) is str and type(o) is str and type(q) is str and
                (t,o,q) in sc.CELLS,"signal domain")
        if s["arm"] in sc.ADAPTIVE:
            codes=codes.ljust(c-1,"0")+sc.SYMBOLS[1+sc.CELLS.index((t,o,q))]
    else:
        require(s["cycle"]==0 and codes=="","initial statistics")
    sc.check_codes(s,codes)
    m.model("sc.seal")
    raw=array((b'"SC1"',lesson,mc.wire(codes)),sc.MAX_ENVELOPE)
    j.bytes("SC1",raw)
    h=j.active["artifacts"]["SC1"]["sha256"]
    m.mark("STATS_QUALIFIED",s["cycle"])
    return codes,raw,h


def _plan(s,batches,statuses,codes,stats_hash,j):
    """NC1 computation on this transition's qualified current view only."""
    m=j.m
    m.model("nc.plan")
    base=sc.priorities(sc.events(codes,s["cycle"]),s["cycle"])
    traces={t["episode"]:t for t in s["traces"]}
    candidates=[]
    deltas={}
    for b in batches:
        for r in b[3]:
            q=r[0]
            status=statuses[(b[0],q)]
            boost=None
            if status=="LOCAL_MATCH":
                d=j.catalog.get(s,b[0],q)
                selected=[traces[e] for e in d.episodes]
                failures=sum(t["outcome"]=="FAIL" for t in selected)
                boost=nc.increment(failures)
                require(q not in deltas,"duplicate supported topic")
                deltas[q]=boost
            candidates.append({"origin_cycle":b[0],"q":q,
                "support_sha256":r[4],"origin_mc1_sha256":b[1],
                "status":status,"increment":boost})
    require(s["arm"] in ("M2","M4") or not candidates,"control contamination")
    mapping=nc.maps(deltas)
    aligned=nc.add(base,mapping["aligned"])
    sham=nc.add(base,mapping["sham"])
    perm=(nc.add(base,mapping["permutation"])
          if mapping["permutation"] is not None else None)
    mode=nc.MODES[s["arm"]]
    selected=aligned if mode=="ALIGNED" else sham if mode=="SHAM" else base
    plan={"profile":nc.PROFILE,"life":s["life"],"arm":s["arm"],"cycle":s["cycle"],
            "scope":s["scope"],"sc1_sha256":stats_hash,
            "mode":mode,"candidates":candidates,"base":base,
            "mapping":mapping,"aligned_weights":aligned,"sham_weights":sham,
            "diagnostic_permutation_weights":perm,"candidate_selected_weights":selected,
            "candidate_selected_l1":sum(abs(selected["query"][q]-base["query"][q])
                                        for q in sc.QIDS),
            "persistent_bytes_added":0,"policy_consumption":False,
            "truth_authorized":False,"cost_equality_verified":False}
    j.active["artifacts"]["NC1"]=(plan_artifact(plan,s,j.catalog) if batches else
                                      base_plan_artifact(plan))
    m.mark("PLAN_BOUND",s["cycle"])
    return plan


def _finish(j,prior,s,stats,plan):
    with j.phase("COMMIT"):
        j.m.model("up.pack")
        out=array((b'"UP1"',stats),e2.MAX_ENVELOPE)
        j.bytes("candidate_UP1",out)
        require(len(out)<=j.m.cap,"CAPACITY_REQUIRES_E3")
        j.m.charge(write_byte=len(out))
        j.m.scratch(len(out))
        j.m.mark("COMMIT",s["cycle"])
    return e2.Result("READY",out,j.receipt(prior,out,plan))


def initialize(arm,header,capacity=LAB_CAP,*,work_limit=100000):
    j=Journal(capacity,work_limit)
    try:
        with j.phase("HEADER"):
            require(type(header) is bytes and len(header)<=old.MAX_PACKET,
                    "header byte bound")
            j.bytes("header",header)
            h=j.m.decode(header,old.MAX_PACKET)
            require(type(arm) is str and arm in protocol.ARMS,"arm")
            old.validate_header(h,j.m)
        with j.phase("CONTEXT_INIT"):
            j.m.own("current_expanded",EXPANDED_BOUND,0)
            s={"profile":old.PROFILE,"arm":arm,**h,"cycle":0,"revision":0,
               "scope":None,"slots":{},"window":[],"traces":[],"review":None,
               "eligible_refs":[],"last_review_cycle":0}
            _,compact=_pack_context(s,j,"MC1")
            j.m.mark("CONTEXT_QUALIFIED",0)
        with j.phase("LAYER_INIT"):
            batches,statuses=_lessons(None,[],s,None,j)
            lesson=_lesson_bytes(s,compact,batches,j)
            codes,stats,h=_statistics(None,s,"",None,lesson,j)
        with j.phase("PLAN"):
            plan=_plan(s,batches,statuses,codes,h,j)
        return _finish(j,None,s,stats,plan)
    except FAULTS as exc:
        return e2.fail(j,None,exc)


def step(prior,packet,capacity=LAB_CAP,*,work_limit=100000):
    j=Journal(capacity,work_limit)
    try:
        with j.phase("PRIOR"):
            require(type(prior) is bytes and 0<len(prior)<=capacity,
                    "prior storage bound")
            j.m.charge(read_byte=len(prior))
            j.m.base_scratch=len(prior)
            j.m.scratch()
            j.bytes("prior_UP1",prior)
            s,batches,codes=_open_prior(prior,j)
        with j.phase("PACKET"):
            require(type(packet) is bytes and 0<len(packet)<=old.MAX_PACKET,
                    "packet byte bound")
            j.bytes("packet",packet)
            j.m.base_scratch+=len(packet)
            j.m.scratch()
            p=j.m.decode(packet,old.MAX_PACKET)
            require(type(p["cycle"]) is int and type(p["revision"]) is int,
                    "packet ordinal type")
            eligible,_=old.validate_packet(s,p,j.m)
        with j.phase("INGEST"):
            j.m.mark("INVALIDATE_PRIOR",s["cycle"])
            j.m.own("current_expanded",EXPANDED_BOUND,p["cycle"])
            t=old.ingest(s,p,eligible,j.m)
            packed,compact=_pack_context(t,j,"ingested_MC1")
            require(old.local_worlds(t,j.m)!=0,"INCONSISTENT_LOCAL_RECOMPUTE")
            artifact=j.active["artifacts"]["ingested_MC1"]
            j.m.mark("CONTEXT_QUALIFIED",t["cycle"])
        with j.phase("PROPOSAL"):
            t,packed,compact,prefit=_proposal(t,packed,compact,artifact,j)
        with j.phase("LESSON"):
            batches,statuses=_lessons(s,batches,t,prefit,j)
            lesson=_lesson_bytes(t,compact,batches,j)
        with j.phase("STATISTICS"):
            codes,stats,h=_statistics(s,t,codes,p,lesson,j)
        with j.phase("PLAN"):
            plan=_plan(t,batches,statuses,codes,h,j)
        return _finish(j,prior,t,stats,plan)
    except FAULTS as exc:
        return e2.fail(j,prior,exc)
