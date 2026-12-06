"""E27 four-Life accounting observation, no accepting state path.

Exact E26 selected V1 phase functions, copied orchestration with separate observer
journal and non-accepting finalization. No change to operational entrypoint.
"""
from . import mem_chr_01d5b4c4e26_closure as source
from .mem_chr_01d5b4c4e27_observer import Journal, finish, observe_commit, CAPACITY, DIAG_LIMIT

old=source.old
require=source.require
_open_prior=source._open_prior
_pack_context=source._pack_context
_proposal=source._proposal
_lessons=source._lessons
_lesson_bytes=source._lesson_bytes
_statistics=source._statistics
_plan=source._plan
EXPANDED_BOUND=source.EXPANDED_BOUND

def _observe(prior,packet,limit=DIAG_LIMIT,*,plain=False):
    j=Journal(limit,plain=plain)
    capacity=CAPACITY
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
            p,_=source.canonical_input(packet,old.MAX_PACKET,depth=8)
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
        return observe_commit(j,t,stats)
    except source.FAULTS as exc:
        reason=str(exc) if isinstance(exc,source.old.Hold) else "INVALID_INPUT_OR_INVARIANT"
        status="CENSORED" if reason in ("WORK_BUDGET","SCRATCH_BUDGET") else "FAULT"
        return finish(j,status,reason)


def observe(prior,packet):
    """Fixed diagnostic ceiling; bytes cannot escape as accepted state."""
    return _observe(prior,packet)


def observe_plain(prior,packet):
    """Fixed non-accepting diagnostic without stack attribution."""
    return _observe(prior,packet,plain=True)
