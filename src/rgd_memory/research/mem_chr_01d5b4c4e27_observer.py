"""Read-only diagnostic ledger, separate from the operational E25 closure V2 entrypoint.

The fixed laboratory ceiling is deliberately NOT an operational budget.
Logical scratch, capacity, tariff table, semantics and cache choices are
unchanged. No observer records are fed to the policy. No real CPU/RSS
or complete primitive coverage claim.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import sys

from . import mem_chr_01d5a as protocol
from . import mem_chr_01d5b4c4e26_closure as source
from .mem_chr_01d5b4c4e26_closure_meter import NineMeter, MODEL
from .mem_chr_01d5b4c4e24_fusion import Aliases, FusionCatalog
from .mem_chr_01d5b4c4e25_closure_delta import DeltaSlices
from .mem_chr_01d5b4c4e26_closure_reuse import BorrowedCatalog
from .mem_chr_01d5b4c4e2_meter import need, MAX_BUFFER

OP_LIMIT=100000
DIAG_LIMIT=250000
SCRATCH_LIMIT=65536
CAPACITY=4096
need(MAX_BUFFER==SCRATCH_LIMIT and source.LAB_CAP==CAPACITY,"pinned limits")

# Exclusive classification by nearest named semantic ancestor. It is an
# accounting decomposition of declared charges, not measured CPU time nor
# a counterfactual estimate of safely removable work. Unmapped charges
# are kept in PHASE_OTHER, never discarded.
ANCHORS={
 ("mem_chr_01d5b4c4e26_closure_reuse","borrow"):"BORROWED_TOKEN_BINDING",
 ("mem_chr_01d5b4c4e26_closure_reuse","quoted"):"DESCRIPTOR_TOKEN",
 ("mem_chr_01d5b4c4e26_closure_reuse","canonical_input"):"CANONICAL_INGRESS",
 ("mem_chr_01d5b4c4e26_closure_reuse","review_splice"):"REVIEW_FRAMING",
 ("mem_chr_01d5b4c4e26_closure_plan","plan_artifact"):"PLAN_FRAMING",
 ("mem_chr_01d5b4c4e26_closure","_open_prior"):"PRIOR_ENVELOPE",
 ("mem_chr_01d5b4c4e26_closure","_pack_context"):"CONTEXT_PACK",
 ("mem_chr_01d5b4c4e26_closure","_proposal"):"REVIEW_DELTA_INVERSE",
 ("mem_chr_01d5b4c4e26_closure","_lessons"):"LESSON_LIFECYCLE",
 ("mem_chr_01d5b4c4e26_closure","_lesson_bytes"):"LESSON_SERIALIZATION",
 ("mem_chr_01d5b4c4e26_closure","_statistics"):"STATISTICS_UPDATE",
 ("mem_chr_01d5b4c4e26_closure","_plan"):"PLAN_LOGIC",
 ("mem_chr_01d5b4c4e25_closure_codec","canonical_input"):"CANONICAL_INGRESS",
 ("mem_chr_01d5b4c4e25_closure_codec","support_record"):"SUPPORT_RECORD_ENCODING",
 ("mem_chr_01d5b4c4e25_closure_codec","quoted"):"DESCRIPTOR_TOKEN",
 ("mem_chr_01d5b4c4e25_closure_codec","resolve"):"LESSON_METADATA",
 ("mem_chr_01d5b4c4e25_closure_codec","admit_witness"):"LESSON_METADATA",
 ("mem_chr_01d5b4c4e25_closure_codec","bind"):"LESSON_METADATA",
 ("mem_chr_01d5b4c4e25_closure_codec","fork_review"):"REVIEW_HASH_FORK",
 ("mem_chr_01d5b4c4e25_closure_delta","parts"):"LESSON_SERIALIZATION",
 ("mem_chr_01d5b4c4e25_closure","_open_prior"):"PRIOR_ENVELOPE",
 ("mem_chr_01d5b4c4e25_closure","_pack_context"):"CONTEXT_PACK",
 ("mem_chr_01d5b4c4e25_closure","_proposal"):"REVIEW_DELTA_INVERSE",
 ("mem_chr_01d5b4c4e25_closure","_lessons"):"LESSON_LIFECYCLE",
 ("mem_chr_01d5b4c4e25_closure","_lesson_bytes"):"LESSON_SERIALIZATION",
 ("mem_chr_01d5b4c4e25_closure","_statistics"):"STATISTICS_UPDATE",
 ("mem_chr_01d5b4c4e25_closure","_plan"):"PLAN_LOGIC",
 ("mem_chr_01d5b4c4e24_fusion","decode_context"):"CONTEXT_INVERSE",
 ("mem_chr_01d5b4c4e24_fusion","project_context"):"CONTEXT_PACK",
 ("mem_chr_01d5b4c4e24_fusion","review_rows"):"REVIEW_DELTA_INVERSE",
 ("mem_chr_01d5b4c4e24_fusion","review_splice"):"REVIEW_FRAMING",
 ("mem_chr_01d5b4c4e24_fusion","admit_witness"):"LESSON_METADATA",
 ("mem_chr_01d5b4c4e24_fusion","materialize"):"COMMIT_MATERIALIZATION",
 ("mem_chr_01d5b4c4e24_fusion","layer"):"BOUNDARY_HASH",
 ("mem_chr_01d5b4c4e24_slices","parse_with_spans"):"PRIOR_LEXICAL",
 ("mem_chr_01d5b4c4e24_slices","bind"):"PRIOR_SLICE_BINDING",
 ("mem_chr_01d5b4c4e24_slices","parts"):"LESSON_SERIALIZATION",
 ("mem_chr_01d5b4c4e24_slices","plan_artifact"):"PLAN_FRAMING",
 ("mem_chr_01d5b4c4e27_observer","observe_commit"):"COMMIT_OTHER",
 ("mem_chr_01d5b4c4e24","_open_prior"):"PRIOR_ENVELOPE",
 ("mem_chr_01d5b4c4e24","_pack_context"):"CONTEXT_PACK",
 ("mem_chr_01d5b4c4e24","_inverse_constructed"):"CONTEXT_INVERSE",
 ("mem_chr_01d5b4c4e24","_proposal"):"REVIEW_DELTA_INVERSE",
 ("mem_chr_01d5b4c4e24","_lessons"):"LESSON_LIFECYCLE",
 ("mem_chr_01d5b4c4e24","_lesson_bytes"):"LESSON_SERIALIZATION",
 ("mem_chr_01d5b4c4e24","_statistics"):"STATISTICS_UPDATE",
 ("mem_chr_01d5b4c4e24","_plan"):"PLAN_LOGIC",
 ("mem_chr_01d5b4c4e2","common_proposal"):"REVIEW_PRODUCTION",
 ("mem_chr_01d5b4c4e2","common_gate"):"REVIEW_GATE",
 ("mem_chr_01d5b4c4e2","bytes"):"BOUNDARY_HASH",
 ("mem_chr_01d5b4c4e21_fragments","splice_review"):"REVIEW_FRAMING",
 ("mem_chr_01d5b4c4e21_fragments","episode_ordinal"):"REVIEW_EPISODE_INVERSE",
 ("mem_chr_01d5b4c4e22_lessons","resolve"):"LESSON_METADATA",
 ("mem_chr_01d5b4c4e22_lessons","bind"):"LESSON_METADATA",
 ("mem_chr_01d5b4c4e22_lessons","get"):"LESSON_METADATA",
 ("mem_chr_01d5b4c4e22_lessons","validate"):"LESSON_METADATA",
 ("mem_chr_01d5b4c4e22_lessons","status"):"SUPPORT_QUALIFICATION",
 ("mem_chr_01d5b4c4e22_lessons","support_descriptor"):"SUPPORT_COMMITMENT",
 ("mem_chr_01d5b4c4e22_lessons","_record_bytes"):"SUPPORT_RECORD_ENCODING",
 ("mem_chr_01d5b4c4e22_lessons","batch_bytes"):"LESSON_SERIALIZATION",
 ("mem_chr_01d5b4c4e22_lessons","plan_artifact"):"PLAN_FRAMING",
 ("mem_chr_01d5b4c4e21_fragments","plan_artifact"):"PLAN_FRAMING",
 ("mem_chr_01d5b4a2_policy","validate_packet"):"PACKET_VALIDATION",
 ("mem_chr_01d5b4a2_policy","ingest"):"INGEST",
 ("mem_chr_01d5b4a2_policy","local_worlds"):"LOCAL_CONSISTENCY",
 ("mem_chr_01d5b4c4e2_meter","decode"):"PACKET_DECODE",
}


def zero():
    return dict.fromkeys(protocol.WORK_COST,0)


def group():
    f=sys._getframe(1)
    # Finite call stack observer; no dynamic execution or application state.
    for _ in range(64):
        if f is None:
            break
        name=f.f_globals.get("__name__","").rsplit(".",1)[-1]
        g=ANCHORS.get((name,f.f_code.co_name))
        if g is not None:
            return g
        f=f.f_back
    return "PHASE_OTHER"


class DiagnosticMeter(NineMeter):
    def __init__(self,limit=DIAG_LIMIT):
        super().__init__(CAPACITY,OP_LIMIT)
        need(type(limit) is int and OP_LIMIT<=limit<=DIAG_LIMIT,"diagnostic work bound")
        self.work_limit=limit
        self.crossing=None
        self.groups={}
        self.label=None

    def model(self,label,units=1):
        need(self.label is None,"nested observer label")
        self.label=label
        try:
            return super().model(label,units)
        finally:
            self.label=None

    def charge(self,**counts):
        need(self.row is not None,"diagnostic phase")
        need(all(k in protocol.WORK_COST and type(v) is int and v>=0
                 for k,v in counts.items()),"primitive counts")
        delta=sum(protocol.WORK_COST[k]*v for k,v in counts.items())
        g=group()
        phase=self.row["phase"]
        # Snapshot exactly once, before the original operational denial.
        # This observer snapshot is outside the policy tariff; it never
        # changes state, admission or the subsequent call path.
        if self.crossing is None and self.work+delta>OP_LIMIT:
            prefix=deepcopy(self.row)
            prefix.update(scratch_highwater_after=self.scratch_peak,
                          retained_after=self.retained,phase_reserved=self.phase_reserved,
                          cache_bytes_after=self.cache_bytes,cache_entries_after=len(self.cache))
            self.crossing={"phase":phase,"group":g,"model_label":self.label,
                "denial":{"counts":dict(counts),"work_before":self.work,
                          "requested_work":delta,
                          "origin":"model" if self.in_model else "legacy"},
                "prefix":prefix}
        super().charge(**counts)
        bucket=self.groups.setdefault(phase,{}).setdefault(g,
             {"work":0,"charges":0,"counts":zero()})
        bucket["work"]+=delta
        bucket["charges"]+=1
        for k,v in counts.items():
            bucket["counts"][k]+=v

    def read_source(self,*args,**kwargs):
        # Not permitted in this laboratory, even if a future helper changes.
        raise source.old.Hold("DIAGNOSTIC_SOURCE_FORBIDDEN")


class PlainDiagnosticMeter(NineMeter):
    """Same declared policy charges, no attribution stack or crossing copy.

    For exploratory runtime observations only. Never used by the policy.
    """
    def __init__(self):
        super().__init__(CAPACITY,OP_LIMIT)
        self.work_limit=DIAG_LIMIT
        self.crossing=None
        self.groups={}

    def read_source(self,*args,**kwargs):
        raise source.old.Hold("DIAGNOSTIC_SOURCE_FORBIDDEN")


class Journal(source.Journal):
    def __init__(self,limit=DIAG_LIMIT,*,plain=False):
        need(not plain or limit==DIAG_LIMIT,"plain diagnostic ceiling")
        self.m=PlainDiagnosticMeter() if plain else DiagnosticMeter(limit)
        self.aliases=Aliases()
        self.slices=DeltaSlices()
        self.catalog=BorrowedCatalog(self.aliases)
        self.rows=[]
        self.active=None


@dataclass(frozen=True)
class Observation:
    status:str
    reason:str|None
    report:dict


def finish(j,status,reason=None,observed=None):
    """Emit hashes and costs only. No READY result or candidate bytes."""
    m=j.m
    out={"profile":"E27-observation-v1","status":status,"reason":reason,
         "operational_work_limit":OP_LIMIT,"diagnostic_work_limit":m.work_limit,
         "diagnostic_scratch_limit":SCRATCH_LIMIT,"capacity":CAPACITY,
         "observed_work":m.work,"full_work":m.work if status=="OBSERVED" else None,
         "excess_work":max(0,m.work-OP_LIMIT) if status=="OBSERVED" else None,
         "scratch_highwater":m.scratch_peak,"counts":dict(m.counts),
         "phases":j.rows,"groups":m.groups,"first_operational_crossing":m.crossing,
         "hypothetical":observed if status=="OBSERVED" else None,
         "accepted_state":False,"chain_continuation":False,
         "policy_consumption":False,"allocation_executed":False,
         "recovery_executed":False,"source_attempts":m.source_attempts,
         "source_bytes":m.source_bytes,"resource_conformance":False,
         "full_accounting_verified":False,"comparative_execution_allowed":False}
    return Observation(status,reason,out)


def observe_commit(j,s,stats):
    # Same charges and artifact binding as pinned E26 V1 closure._finish, without
    # constructing an operational READY object or exposing the bytes.
    with j.phase("COMMIT"):
        j.m.model("up.pack")
        final_parts=(b'["UP1",',*stats,b"]")
        n=sum(len(x) for x in final_parts)
        j.m.model("e25.closure_check",len(final_parts))
        need(n<=j.m.cap and n<=source.e2.MAX_ENVELOPE,"CAPACITY_REQUIRES_E3")
        raw=source.materialize(final_parts,source.e2.MAX_ENVELOPE)
        need(len(raw)==n,"commit exact closure")
        j.bytes("candidate_UP1",raw)
        need(len(raw)<=j.m.cap,"CAPACITY_REQUIRES_E3")
        j.m.charge(write_byte=len(raw))
        j.m.scratch(len(raw))
        j.m.mark("COMMIT",s["cycle"])
        h=dict(j.active["artifacts"]["candidate_UP1"])
        del raw
    plan=next(r["artifacts"]["NC1"] for r in j.rows if "NC1" in r["artifacts"])
    return finish(j,"OBSERVED",observed={"state_bytes":h["bytes"],
                   "state_sha256":h["sha256"],"plan_sha256":plan["sha256"]})
