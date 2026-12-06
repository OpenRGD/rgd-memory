"""Exact prior lesson slices and finite canonical NC1 streams.

Only canonical parsed, semantically qualified lesson values bind a slice.
Compare the complete immutable row tuple before reuse, including
retirement. No prior status or authority is reused. No generic codec
change. The plan uses its fixed schema and existing token/record tariffs.
"""
from __future__ import annotations

import json
import re
from .mem_chr_01d5b4c4e2_meter import current, need, MAX_STATE
from .mem_chr_01d5b4c4e21_fragments import TOKEN, stream_hash, _separated
from .mem_chr_01d5b4c4e22_lessons import token, number, _record, STATUS
from .mem_chr_01d5b4c4e24_fusion import canonical


# Disjoint token alternatives; possessive repetition avoids backtracking
# over long malformed numeric runs. JSON grammar still parsed separately.
CANONICAL_LEX=re.compile(rb'(?:[\[\],]|"[A-Za-z0-9_.:/@-]{0,256}"|0|[1-9][0-9]{0,77}+|true|false|null)++')
DELIMITER=re.compile(rb'[\[\],]')


def parse_with_spans(raw,limit):
    """Bounded whole-token lexical validation plus delimiter-only span scan."""
    m=current()
    need(type(raw) is bytes and 0<len(raw)<=limit<=MAX_STATE,"array input bound")
    m.model("parse.bytes",len(raw))
    m.model("e21.lex",len(raw))
    m.model("e24.span_scan",len(raw))
    m.reserve(2*len(raw)+24*24)
    need(CANONICAL_LEX.fullmatch(raw) is not None and raw[0]==91,
         "noncanonical array token")
    stack=[]
    spans={}
    # The canonical string alphabet excludes delimiters, so the second
    # pass need not visit or reconstruct any scalar tokens.
    for match in DELIMITER.finditer(raw):
        m.model("e24.delimiter",1)
        pos=match.start()
        c=raw[pos]
        if c==91:
            path=(*stack[-1][0],stack[-1][1]) if stack else ()
            stack.append([path,0,pos])
            need(len(stack)<=24,"array depth")
        elif c==93:
            need(bool(stack),"array depth")
            path,_,start=stack.pop()
            if ((len(path)==4 and path[:3]==(1,1,2)) or
                (len(path)==6 and path[:3]==(1,1,2) and path[4]==3)):
                need(len(spans)<12,"lesson span count")
                spans[path]=(start,match.end())
        else:
            need(bool(stack),"array comma")
            stack[-1][1]+=1
    need(not stack,"array depth")
    def integer(s):
        m.model("e24.lex_integer",len(s))
        need(len(s)<=78 and 0<=int(s)<1<<256,"integer bound")
        return int(s)
    value=json.loads(raw.decode("ascii"),parse_int=integer)
    need(type(value) is list,"array root")
    return value,spans


def row_value(r):
    # The retained catalog validation checks exact native scalar and vector
    # types, digest domains and retirement shape, before this conversion.
    return (r[0],r[1],tuple(r[2]),tuple(r[3]),r[4],
            None if r[5] is None else tuple(r[5]))


def batch_value(b):
    return (b[0],b[1],b[2],tuple(row_value(r) for r in b[3]))


class PriorSlices:
    def __init__(self):
        self.batches={}
        self.rows={}

    def bind(self,raw,batches,spans,cycle):
        m=current()
        expected=set()
        for i,b in enumerate(batches):
            p=(1,1,2,i)
            expected.add(p)
            a,z=spans[p]
            need(0<=a<z<=len(raw),"batch span bound")
            m.model("e24.span_bind",len(b[3]))
            self.batches[b[0]]=(batch_value(b),memoryview(raw)[a:z])
            for k,r in enumerate(b[3]):
                rp=(*p,3,k)
                expected.add(rp)
                start,end=spans[rp]
                need(a<start<end<z,"lesson span containment")
                self.rows[(b[0],r[0])]=(row_value(r),memoryview(raw)[start:end])
        need(set(spans)==expected,"span inventory")
        if expected:
            m.own("prior_lesson_spans",48*len(expected),cycle)
            m.fusion("PRIOR_SLICES",cycle,count=len(expected))

    def parts(self,s,batches):
        m=current()
        outer=[b"["]
        cycle=s["cycle"]
        for i,b in enumerate(batches):
            if i:
                outer.append(b",")
            old=self.batches.get(b[0])
            m.model("e24.span_compare",len(b[3])*8)
            if old is not None and batch_value(b)==old[0]:
                # Raw bytes already retained as original prior; only a view
                # descriptor is added. No encoding or output buffer needed.
                outer.append(old[1])
                m.fusion("BATCH_SLICE",cycle,cut=b[0],bytes=len(old[1]))
                continue
            head=canonical(b[:3],256)
            m.own("batch_head",len(head),cycle)
            outer.extend((memoryview(head)[:-1],b",["))
            for k,r in enumerate(b[3]):
                if k:
                    outer.append(b",")
                oldrow=self.rows.get((b[0],r[0]))
                m.model("e24.span_compare",len(r[2])+len(r[3])+8)
                if oldrow is not None and row_value(r)==oldrow[0]:
                    outer.append(oldrow[1])
                    m.fusion("ROW_SLICE",cycle,cut=b[0],q=r[0],bytes=len(oldrow[1]))
                else:
                    raw=canonical(r,1024)
                    m.own("lesson_row_bytes",len(raw),cycle)
                    outer.append(raw)
            outer.append(b"]]")
        outer.append(b"]")
        m.model("e24.fragments",len(outer))
        m.reserve(16*len(outer))
        return tuple(outer)


TOP=("aligned_weights","arm","base","candidate_selected_l1","candidate_selected_weights",
     "candidates","cost_equality_verified","cycle","diagnostic_permutation_weights",
     "life","mapping","mode","persistent_bytes_added","policy_consumption","profile",
     "sc1_sha256","scope","sham_weights","truth_authorized")
WEIGHT_KEYS=("aligned_weights","base","candidate_selected_weights","diagnostic_permutation_weights",
             "sham_weights")
MAP_KEYS=("aligned","category","nonidentity_permutations","permutation","permutation_l1",
          "sham","sham_l1")
Q=("parity_xy","x","y","z")
P=("xy","xz","yz")
T=("x","y","z")
STATIC={v:('"'+v+'"').encode("ascii") for v in
        ("M0","M1","M2","M3","M4","NC1","BASE","ALIGNED","SHAM",
         "EMPTY","SINGLETON","EQUAL_DELTAS","PERMUTABLE",*STATUS)}
KEY={k:('"'+k+'":').encode("ascii") for k in (*TOP,*MAP_KEYS,*Q,*P)}


def atom(v):
    m=current()
    if v is None or type(v) is bool:
        raw=b"null" if v is None else b"true" if v else b"false"
        m.model("e21.atom_static",len(raw))
        return raw
    if type(v) is int:
        return number(v)
    need(type(v) is str,"plan atom")
    m.model("e24.plan_lookup",1)
    raw=STATIC.get(v)
    if raw is not None:
        m.model("e21.atom_static",len(raw))
        return raw
    return token(v)


def topic_map(d):
    m=current()
    if d is None:
        return atom(None)
    need(type(d) is dict and set(d)<=set(T) and
         all(type(x) is int and x in (0,2,4,6) for x in d.values()),"topic delta map")
    m.model("e24.plan_shape",len(d))
    # One bounded fixed grammar record, not a series of per-token frames.
    p=["{"]
    first=True
    for q in T:
        if q in d:
            if not first:
                p.append(",")
            first=False
            p.extend(('"'+q+'":',(d[q],)))
    p.append("}")
    return _record(p)


def weight_map(d,cache):
    m=current()
    if d is None:
        return atom(None)
    need(type(d) is dict and set(d)=={"pair","query"} and
         set(d["pair"])==set(P) and set(d["query"])==set(Q),"weight map keys")
    values=tuple(d["pair"][k] for k in P)+tuple(d["query"][k] for k in Q)
    need(all(type(v) is int and 1<=v<=100 for v in values),"weight map values")
    m.model("e24.plan_lookup",len(values))
    if values in cache:
        m.model("e21.alias")
        return cache[values]
    p=['{"pair":{']
    for i,k in enumerate(P):
        if i:
            p.append(",")
        p.extend(('"'+k+'":',(d["pair"][k],)))
    p.append('},"query":{')
    for i,k in enumerate(Q):
        if i:
            p.append(",")
        p.extend(('"'+k+'":',(d["query"][k],)))
    p.append("}}")
    raw=_record(p)
    cache[values]=raw
    return raw


def plan_artifact(plan,s,catalog):
    """Canonical hash stream of a fixed, validated NC1 plan."""
    m=current()
    need(type(plan) is dict and set(plan)==set(TOP),"fixed plan keys")
    m.model("e24.plan_shape",len(TOP))
    m.reserve(1024)
    parts=[b"{"]
    cache={}
    for i,k in enumerate(TOP):
        if i:
            parts.append(b",")
        parts.append(KEY[k])
        v=plan[k]
        if k in WEIGHT_KEYS:
            parts.append(weight_map(v,cache))
        elif k=="mapping":
            need(type(v) is dict and set(v)==set(MAP_KEYS),"fixed mapping keys")
            m.model("e24.plan_shape",len(MAP_KEYS))
            parts.append(b"{")
            for j,key in enumerate(MAP_KEYS):
                if j:
                    parts.append(b",")
                parts.append(KEY[key])
                parts.append(topic_map(v[key]) if key in ("aligned","permutation","sham")
                             else atom(v[key]))
            parts.append(b"}")
        elif k=="candidates":
            need(type(v) is list and len(v)<=9,"candidate inventory")
            m.model("e24.plan_shape",len(v)*6)
            parts.append(b"[")
            for j,r in enumerate(v):
                if j:
                    parts.append(b",")
                need(type(r) is dict and set(r)=={"increment","origin_cycle",
                    "origin_mc1_sha256","q","status","support_sha256"},"candidate shape")
                d=catalog.get(s,r["origin_cycle"],r["q"])
                need(r["origin_mc1_sha256"]==d.origin and r["support_sha256"]==d.commitment
                     and r["status"] in STATUS and
                     (r["increment"] is None or type(r["increment"]) is int and
                      r["increment"] in (2,4,6)),"candidate binding")
                m.model("e21.alias")
                parts.extend((b'{"increment":',atom(r["increment"]),
                    b',"origin_cycle":',atom(d.cut),b',"origin_mc1_sha256":',d.origin_token,
                    b',"q":',d.q_token,b',"status":',atom(r["status"]),
                    b',"support_sha256":',d.commitment_token,b"}"))
            parts.append(b"]")
        else:
            parts.append(atom(v))
    parts.append(b"}")
    # Merge adjacent punctuation only if needed; fixed domain is <256.
    need(len(parts)<=256,"plan fragment inventory")
    m.model("e24.fragments",len(parts))
    m.reserve(16*len(parts))
    return stream_hash(parts,"NC1_PLAN")
