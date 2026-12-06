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
from .mem_chr_01d5b4c4e26_closure_meter import NineMeter
from .mem_chr_01d5b4c4e25_closure_codec import SharedView,fork_review
from .mem_chr_01d5b4c4e26_closure_reuse import canonical_input,BorrowedCatalog,review_splice as bounded_review_splice
from .mem_chr_01d5b4c4e26_closure_plan import plan_artifact as compact_plan
from .mem_chr_01d5b4c4e26_closure_owned import OwnedAliases,ContextWitness,direct_array,OwnedSupportView
from .mem_chr_01d5b4c4e25_closure_delta import DeltaSlices
from .mem_chr_01d5b4c4e24_fusion import (Aliases,FusionCatalog,decode_context,project_context,
    canonical,layer,materialize,review_rows,review_splice)
from .mem_chr_01d5b4c4e24_slices import PriorSlices,parse_with_spans,plan_artifact as fused_plan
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
        self.m=NineMeter(cap,work_limit)
        self.aliases=OwnedAliases()
        self.context_witness=ContextWitness()
        self.slices=DeltaSlices()
        self.catalog=BorrowedCatalog(self.aliases)
        self.catalog.shared_records={}
        self.rows=[]
        self.active=None

    def receipt(self,prior,result,plan):
        r=super().receipt(prior,result,plan)
        r["profile"]="UP1-E26-closure-v2"
        r["qualified_envelope_reuse"]=True
        r["resolved_lesson_metadata"]=True
        r["canonical_commitment_fusion"]=True
        r["final_cut_closure"]=True
        r["nine_life_closure"]=True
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
    tree,spans=canonical_input(raw,e2.MAX_ENVELOPE,depth=24,arrays_only=True,spans=True)
    outer=mc.sequence(tree,length=2)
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
    s=decode_context(packed,j.aliases)
    j.context_witness.bind(s,packed)
    j.catalog.borrow(raw,batches,spans,cycle)
    j.catalog.validate(s,batches,prior=True)
    _fence(s,batches)
    j.slices.bind(raw,batches,spans,cycle)
    view=OwnedSupportView(s,j.catalog) if batches else None
    for b in batches:
        for r in b[3]:
            require(r[5] is not None or view.status(b,r) not in
                    ("DENIED","CONFLICT"),"unrecorded terminal transition")
    codes=stats[2]
    sc.check_codes(s,codes)
    m.mark("PRIOR_QUALIFIED",cycle)
    return s,batches,codes


def _pack_context(s,j,name):
    m=j.m
    m.reserve(mc.MAX_COMPACT)
    packed=j.context_witness.project(s,j.aliases)
    raw=direct_array(packed,mc.MAX_COMPACT)
    m.own(name+"_tree",len(raw),s["cycle"])
    j.bytes(name,raw)
    return packed,raw

def _proposal(s,packed,raw,artifact,j):
    m=j.m
    proposal=e2.common_proposal(s,m) if s["arm"] in old.REFLECTIVE else None
    if proposal is None:
        m.model("e21.alias")
        j.active["artifacts"]["current_MC1"]=dict(artifact)
        m.mark("COMPACT_REUSED",s["cycle"])
        return s,packed,(raw,),None
    cut=s["cycle"]
    require(cut in ml.CUTS and s["last_review_cycle"]<cut,"admission replay fence")
    m.model("e21.copy",len(s))
    prefit=e2.common_gate(s,proposal,m)
    # The retained gate returns a shallow copy. Check every unchanged
    # field by exact owned identity, not a weaker equal-digest predicate.
    m.model("e24.witness",len(s))
    require(set(prefit)==set(s) and prefit["review"] is proposal and
            type(prefit["last_review_cycle"]) is int and prefit["last_review_cycle"]==cut and
            all(prefit[k] is s[k] for k in s if k not in ("review","last_review_cycle")),
            "admission gate owned fields")
    rows=review_rows(s,proposal,j.aliases)
    preparts,parts=bounded_review_splice(raw,s["last_review_cycle"],cut,rows)
    h,current_hash=fork_review(preparts,parts,cut)
    j.active["artifacts"]["prefit_MC1"]=h
    m.mark("PREFIT_QUALIFIED",cut)
    origin=h["sha256"]
    m.model("e21.copy",len(s)+len(packed))
    t={**prefit,"review":None}
    final_packed=list(packed)
    final_packed[5]=cut
    require(final_packed[-1] is None and t["review"] is None,"temporary review")
    j.active["artifacts"]["current_MC1"]=current_hash
    m.mark("FENCE_CHANGED",cut)
    return t,final_packed,parts,(prefit,rows,origin)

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
    view=OwnedSupportView(s,j.catalog) if batches or prefit is not None else None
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
        for delta in review_rows:
            d=j.catalog.admit_witness(s,delta,origin)
            h=view.support_descriptor(d)
            d=j.catalog.bind(s,d,h)
            rows.append([d.q,d.weight,list(d.codes),list(d.ordinals),h,None])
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
    # Same immutable batch values as the validated catalog. A single
    # canonical array emission replaces repeated row/token framing.
    rows=j.slices.parts(s,batches,j.catalog)
    m.own("lesson_rows_tree",sum(len(x) for x in rows),s["cycle"])
    if type(compact) is bytes:
        compact=(compact,)
    parts=(b'["ML1",',*compact,b",",*rows,b"]")
    j.active["artifacts"]["ML1"]=layer(parts,"ML1_LAYER",ml.MAX_ENVELOPE)
    return parts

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
    signal=canonical(codes,64)
    m.own("statistics_codes",len(signal),s["cycle"])
    parts=(b'["SC1",',*lesson,b",",signal,b"]")
    artifact=layer(parts,"SC1_LAYER",sc.MAX_ENVELOPE)
    j.active["artifacts"]["SC1"]=artifact
    m.mark("STATS_QUALIFIED",s["cycle"])
    return codes,parts,artifact["sha256"]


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
    # The finite NC1 plan has one canonical emission, not a serializer per
    # field. For repeated exact objects, the selected weights still appear
    # in the canonical bytes exactly as in E1.
    j.active["artifacts"]["NC1"]=compact_plan(plan,s,j.catalog)
    m.mark("PLAN_BOUND",s["cycle"])
    return plan


def _finish(j,prior,s,stats,plan):
    with j.phase("COMMIT"):
        j.m.model("up.pack")
        final_parts=(b'["UP1",',*stats,b"]")
        n=sum(len(x) for x in final_parts)
        j.m.model("e25.closure_check",len(final_parts))
        require(n<=j.m.cap and n<=e2.MAX_ENVELOPE,"CAPACITY_REQUIRES_E3")
        out=materialize(final_parts,e2.MAX_ENVELOPE)
        require(len(out)==n,"commit exact closure")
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
            h,_=canonical_input(header,old.MAX_PACKET,depth=8)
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
            p,_=canonical_input(packet,old.MAX_PACKET,depth=8)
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
