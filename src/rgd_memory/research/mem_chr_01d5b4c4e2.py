"""UP1 E.2 modeled shared ledger candidate. Same accepted state bytes.

Development only; no allocation, recovery, resource certification or scoring.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass

from . import mem_chr_01d5a as protocol
from . import mem_chr_01d5b4c4e2_legacy as old
from .mem_chr_01d5b4c4e2_meter import PhaseMeter, activate, metered, zeros
from . import mem_chr_01d5b4c4e2_mc as mc
from . import mem_chr_01d5b4c4e2_ml as ml
from . import mem_chr_01d5b4c4e2_sc as sc
from . import mem_chr_01d5b4c4e2_nc as nc

PROFILE = "UP1"
MAX_ENVELOPE = old.MAX_STATE
LAB_CAP = 4096
PHASES_INIT = ("HEADER","CONTEXT_INIT","LAYER_INIT","PLAN","COMMIT")
PHASES_STEP = ("PRIOR","PACKET","INGEST","PROPOSAL","LESSON","STATISTICS",
               "PLAN","COMMIT")
# These are phase boundaries, not certification of primitive coverage.
UNCERTIFIED = ("codec","lesson_support_and_hashing","statistics","NC1",
               "Python_object_and_scratch_cost","receipt_and_validation",
               "allocation","recovery","independent_reconciliation")


def require(ok,msg):
    if not ok:
        raise old.Hold(msg)


@dataclass(frozen=True)
class Result:
    status: str
    state: bytes | None
    receipt: dict
    reason: str | None = None


class Journal:
    """One ledger; every metered layer is bound only during a named phase."""
    def __init__(self,cap,work_limit):
        self.m=PhaseMeter(cap,work_limit)
        self.rows=[]
        self.active=None

    @contextmanager
    def phase(self,name):
        require(self.active is None,"nested phase")
        row=self.m.begin(name)
        self.active=row
        try:
            with activate(self.m):
                self.m.charge(operation_attempt=1)
                yield
            row["status"]="OK"
        finally:
            self.rows.append(self.m.end())
            self.active=None

    def bytes(self,name,raw):
        require(self.active is not None and type(raw) is bytes,"phase artifact")
        h=ml.sha(raw)
        self.m.retain(len(raw))
        self.active["artifacts"][name]={"bytes":len(raw),"sha256":h}

    def receipt(self,prior,result,plan):
        m=self.m
        observed={k:sum(r["counts"][k] for r in self.rows) for k in m.counts}
        require(observed==m.counts and
                sum(r["observed_work"] for r in self.rows)==m.work and
                sum(protocol.WORK_COST[k]*v for k,v in observed.items())==m.work,
                "phase meter reconciliation")
        # Receipt construction is external observation, not policy state.
        accepted=self.rows[-1]["artifacts"].get("candidate_UP1") if result is not None else None
        plan_artifact=next((x["artifacts"]["NC1"] for x in self.rows
                            if "NC1" in x["artifacts"]),None)
        return {"profile":"UP1-E2-phase-ledger-v1","phases":self.rows,
                "observed_counts":observed,"observed_work":m.work,
                "observed_work_limit":m.work_limit,
                "observed_scratch_highwater":m.scratch_peak,
                "capacity":m.cap,
                "prior_bytes":len(prior) if type(prior) is bytes else None,
                "accepted_bytes":len(result) if result is not None else 0,
                "accepted_sha256":accepted["sha256"] if accepted else None,
                "prior_is_current_on_hold":False,
                "source_attempts":m.source_attempts,"source_bytes":m.source_bytes,
                "plan_sha256":plan_artifact["sha256"] if result is not None else None,
                "candidate_mode":plan["mode"] if result is not None else None,
                "candidate_selected_l1":plan["candidate_selected_l1"] if result is not None else None,
                "qualified_candidates":len(plan["mapping"]["aligned"]) if result is not None else None,
                "lesson_count":len(plan["candidates"]) if result is not None else None,
                "full_accounting_verified":False,"resource_conformance":False,
                "modeled_shared_ledger":True,"modeled_not_measured":True,
                "unmetered_or_uncertified":["Python_object_heap_and_runtime",
                    "legacy_scalar_tariff_coverage","receipt_observer",
                    "independent_tariff_and_resource_review","allocation","recovery"],
                "policy_consumption":False,"allocation_executed":False,
                "recovery_executed":False,"comparative_execution_allowed":False}


@metered("up.pack")
def pack(stats_raw):
    # Distinct profile prevents silently ingesting an old rotated M4 history.
    raw=mc.wire([PROFILE,mc.parse(stats_raw,sc.MAX_ENVELOPE)])
    require(len(raw)<=MAX_ENVELOPE,"UP1 staging bound")
    unpack(raw)
    return raw


@metered("up.unpack")
def unpack(raw):
    profile,packed=mc.sequence(mc.parse(raw,MAX_ENVELOPE),length=2)
    require(profile==PROFILE,"UP1 profile")
    stats=mc.wire(packed)
    lesson,s,_=sc.open_envelope(stats)
    _,_,batches=ml.open_envelope(lesson)
    require(s["review"] is None and all(not b[2] for b in batches),
            "legacy rotation or temporary review in accepted state")
    require(s["last_review_cycle"]==(batches[-1][0] if batches else 0),
            "lesson fence mismatch")
    return stats,lesson,s,batches


@metered("up.common_proposal")
def common_proposal(s,m):
    """Reuse the legacy producer's unshuffled path on this arm's own state.

    Absolute candidate weights remain ML1 provenance, not NC1 overrides.
    M4 must never execute the historical rotation.
    """
    require(s["arm"] in old.REFLECTIVE,"nonreflective proposal")
    return old.make_review({**s,"arm":"M2"},m)


@metered("up.common_gate")
def common_gate(s,proposal,m):
    require(s["arm"] in old.REFLECTIVE and proposal["shuffled"] is False,
            "common unshuffled admission")
    t=old.adopt_review({**s,"arm":"M2"},proposal,m)
    return {**t,"arm":s["arm"]}


def finish(j,prior,stats,plan):
    with j.phase("COMMIT"):
        out=pack(stats)
        j.bytes("candidate_UP1",out)
        require(len(out)<=j.m.cap,"CAPACITY_REQUIRES_E3")
        # Final persisted write, distinct from staged serialization.
        j.m.charge(write_byte=len(out))
        j.m.scratch(len(out))
    return Result("READY",out,j.receipt(prior,out,plan))


def fail(j,prior,exc):
    reason=str(exc) if isinstance(exc,old.Hold) else "INVALID_INPUT_OR_INVARIANT"
    return Result("HOLD",None,j.receipt(prior,None,None),reason)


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
            s={"profile":old.PROFILE,"arm":arm,**h,"cycle":0,"revision":0,
               "scope":None,"slots":{},"window":[],"traces":[],"review":None,
               "eligible_refs":[],"last_review_cycle":0}
            old.validate_state(s,j.m)
            compact=mc.encode(mc.wire(s))
            j.bytes("MC1",compact)
        with j.phase("LAYER_INIT"):
            lesson=ml.begin(compact)
            stats=sc.begin(lesson)
            j.bytes("ML1",lesson)
            j.bytes("SC1",stats)
        with j.phase("PLAN"):
            plan=nc.plan(stats)
            j.bytes("NC1",mc.wire(plan))
        return finish(j,None,stats,plan)
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError) as exc:
        return fail(j,None,exc)


def step(prior,packet,capacity=LAB_CAP,*,work_limit=100000):
    """Only accepted UP1 bytes and one current canonical public packet.

    No callback or source, no prefit from caller, no hidden state. Reject
    overflow atomically; no legacy JSON fit or fallback is substituted.
    """
    j=Journal(capacity,work_limit)
    try:
        with j.phase("PRIOR"):
            require(type(prior) is bytes and 0<len(prior)<=capacity,
                    "prior storage bound")
            j.m.charge(read_byte=len(prior))
            j.m.base_scratch=len(prior)
            j.m.scratch()
            j.bytes("prior_UP1",prior)
            stats,lesson,s,_=unpack(prior)
            j.bytes("prior_SC1",stats)
            j.bytes("prior_ML1",lesson)
            old.validate_state(s,j.m)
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
            t=old.ingest(s,p,eligible,j.m)
            old.validate_state(t,j.m)
            require(old.local_worlds(t,j.m)!=0,"INCONSISTENT_LOCAL_RECOMPUTE")
            j.bytes("ingested_MC1",mc.encode(mc.wire(t)))
        with j.phase("PROPOSAL"):
            prefit=None
            if t["arm"] in old.REFLECTIVE:
                proposal=common_proposal(t,j.m)
                if proposal is not None:
                    # Admission itself happens in the existing ML1 gate.
                    # Staging contains the exact own-input proposal.
                    prefit=mc.encode(mc.wire({**t,"review":proposal,
                                              "last_review_cycle":t["cycle"]}))
                    t={**t,"last_review_cycle":t["cycle"]}
                    j.bytes("prefit_MC1",prefit)
            compact=mc.encode(mc.wire(t))
            j.bytes("current_MC1",compact)
        with j.phase("LESSON"):
            lesson=ml.advance(lesson,compact,prefit_compact=prefit,
                              review_gate=lambda before,proposal,_:
                                  common_gate(before,proposal,j.m))
            j.bytes("ML1",lesson)
        with j.phase("STATISTICS"):
            stats=sc.advance(stats,lesson,sc.signal(p))
            j.bytes("SC1",stats)
        with j.phase("PLAN"):
            plan=nc.plan(stats)
            j.bytes("NC1",mc.wire(plan))
        return finish(j,prior,stats,plan)
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError) as exc:
        return fail(j,prior,exc)
