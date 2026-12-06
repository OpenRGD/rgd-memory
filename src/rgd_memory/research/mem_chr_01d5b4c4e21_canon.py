"""Finite owned canonical JSON emission; no generic size/reparse pass.

All static tokens are immutable compile-time vocabulary, independent of
arm/Life/transition. Every use, dynamic lex/emit, exact lookup, fragment
metadata, sort, output composition and logical retained buffer is charged.
"""
from __future__ import annotations

import re
from .mem_chr_01d5b4c4e2_meter import current, need, MAX_STATE
from . import mem_chr_01d5b4c4e2_mc as mc

SMALL=tuple(str(n).encode("ascii") for n in range(101))
VOCAB=tuple("""
MC1 ML1 SC1 UP1 NC1 ML1-support M0 M1 M2 M3 M4 HOT COLD root factor
x y z xy xz yz parity_xy OK FAIL SCHEDULED_TASK REVISIT CHECK_CONTEXT
TEST_CANDIDATE BASE ALIGNED SHAM HISTORICAL DENIED CONFLICT REVOKED
SUPERSEDED LOCAL_MATCH UNAVAILABLE EMPTY SINGLETON EQUAL_DELTAS PERMUTABLE
profile life arm cycle scope sc1_sha256 mode candidates base mapping
aligned_weights sham_weights diagnostic_permutation_weights
candidate_selected_weights candidate_selected_l1 persistent_bytes_added
policy_consumption truth_authorized cost_equality_verified
origin_cycle q support_sha256 origin_mc1_sha256 status increment
query pair category aligned sham permutation nonidentity_permutations
sham_l1 permutation_l1 kind capture tier width mask roots
episode topic outcome refs recorded_reason
""".split())
STATIC={s:b'"'+s.encode("ascii")+b'"' for s in (*VOCAB,"")}
SAFE=re.compile(r"[A-Za-z0-9_.:/@-]*")


def atom(v):
    m=current()
    if v is None or type(v) is bool:
        raw=b"null" if v is None else b"true" if v else b"false"
        m.model("e21.atom_static",len(raw))
        return raw
    if type(v) is int:
        need(0<=v<1<<256,"owned integer domain")
        if v<=100:
            raw=SMALL[v]
            m.model("e21.atom_static",len(raw))
            return raw
        # The existing generic metered conversion for other bounded ints.
        return mc.wire(v)
    need(type(v) is str and len(v)<=256,"owned string domain")
    m.model("e21.lookup",len(v))
    raw=STATIC.get(v)
    if raw is not None:
        m.model("e21.atom_static",len(raw))
        return raw
    m.model("e21.lookup",len(v))
    raw=m.atoms.get(v)
    if raw is not None:
        m.model("e21.atom_hit",len(raw))
        m.row["atom_events"].append({"kind":"HIT","bytes":len(raw)})
        return raw
    n=len(v)+2
    m.model("e21.atom_dynamic",n)
    need(SAFE.fullmatch(v) is not None,"owned ASCII token")
    m.model("emit.bytes",n)
    m.reserve(2*n)
    raw=b'"'+v.encode("ascii")+b'"'
    need(len(raw)==n,"owned token length")
    retained=len(v)+len(raw)
    if len(m.atoms)<64 and m.atom_bytes+retained<=4096:
        m.own("canonical_atom",retained,m.generation)
        m.atoms[v]=raw
        m.atom_bytes+=retained
        m.row["atom_events"].append({"kind":"STORE","bytes":len(raw),
                                     "retained":retained})
    return raw


def canonical(value):
    """Emit exact ASCII canonical bytes from the finite trusted value domain."""
    m=current()
    parts=[]
    total=0

    def append(raw):
        nonlocal total
        m.model("e21.part")
        m.reserve(4) # bounded logical fragment descriptor, not Python heap
        need(type(raw) is bytes and bool(raw),"owned fragment")
        total+=len(raw)
        need(total<=MAX_STATE and len(parts)<4096,"owned output bound")
        parts.append(raw)

    def visit(v,depth):
        m.model("e21.node")
        need(depth<=24,"owned depth")
        if type(v) in (tuple,list):
            need(len(v)<=64,"owned array bound")
            m.model("e21.copy",len(v))
            append(b"[")
            for i,x in enumerate(v):
                if i:
                    append(b",")
                visit(x,depth+1)
            append(b"]")
        elif type(v) is dict:
            need(len(v)<=64 and all(type(k) is str for k in v),"owned object bound")
            m.model("size.sort",len(v)**2)
            append(b"{")
            for i,k in enumerate(sorted(v)):
                if i:
                    append(b",")
                append(atom(k))
                append(b":")
                visit(v[k],depth+1)
            append(b"}")
        else:
            append(atom(v))
    visit(value,0)
    if len(parts)==1:
        return parts[0]
    m.model("e21.compose",total)
    m.model("emit.bytes",total)
    m.reserve(total)
    raw=b"".join(parts)
    need(len(raw)==total,"owned composition length")
    return raw


def join_fragments(parts,limit):
    """Materialize one final owned byte envelope only."""
    m=current()
    need(type(parts) is tuple and 0<len(parts)<=32 and
         all(type(x) is bytes and x for x in parts),"owned layer fragments")
    n=sum(len(x) for x in parts)
    need(n<=limit,"owned framing bound")
    m.model("e21.compose",n)
    m.model("emit.bytes",n)
    m.reserve(n)
    out=b"".join(parts)
    need(len(out)==n,"owned framing size")
    return out
