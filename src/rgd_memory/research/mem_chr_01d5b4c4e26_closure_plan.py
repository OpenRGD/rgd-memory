"""Fixed NC1 grammar chunks. Constant syntax is never reconstructed per row.
Exact typed maps, descriptors and status checks remain; all hash bytes
and real numeric emissions charged. No precomputed data-dependent digest.
"""
from .mem_chr_01d5b4c4e2_meter import current, need
from .mem_chr_01d5b4c4e21_fragments import stream_hash
from .mem_chr_01d5b4c4e22_lessons import token, number, STATUS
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


def _numeric_record(raw_size,fmt,values):
    m=current()
    need(all(type(v) is int and 0<=v<=100 for v in values),"numeric grammar")
    m.model("e26.fixed_numeric",len(values))
    m.model("emit.bytes",raw_size)
    m.reserve(2*raw_size)
    raw=fmt % values
    need(len(raw)==raw_size,"fixed numeric length")
    return raw


def topic_map(d):
    m=current()
    if d is None:
        return atom(None)
    need(type(d) is dict and set(d)<=set(T) and
         all(type(x) is int and x in (0,2,4,6) for x in d.values()),"topic delta map")
    m.model("e24.plan_shape",len(d))
    keys=tuple(q for q in T if q in d)
    fmt=TOPIC_FORMAT[keys]
    vals=tuple(d[q] for q in keys)
    return _numeric_record(2+max(0,len(keys)-1)+5*len(keys),fmt,vals)


WEIGHT_FORMAT=b'{"pair":{"xy":%d,"xz":%d,"yz":%d},"query":{"parity_xy":%d,"x":%d,"y":%d,"z":%d}}'
WEIGHT_STATIC=len(WEIGHT_FORMAT)-2*7
TOPIC_FORMAT={tuple(q for i,q in enumerate(T) if mask&(1<<i)):
              b"{"+b",".join(b'"'+q.encode("ascii")+b'":%d' for i,q in enumerate(T)
                             if mask&(1<<i))+b"}" for mask in range(8)}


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
    n=WEIGHT_STATIC+sum(len(str(v)) for v in values)
    raw=_numeric_record(n,WEIGHT_FORMAT,values)
    cache[values]=raw
    return raw


PREFIX={(cut,inc):b'{"increment":'+(b"null" if inc is None else str(inc).encode("ascii"))+
    b',"origin_cycle":'+str(cut).encode("ascii")+b',"origin_mc1_sha256":'
    for cut in (4,8,12) for inc in (None,2,4,6)}
MIDDLE={(q,status):b',"q":"'+q.encode("ascii")+b'","status":"'+status.encode("ascii")+
    b'","support_sha256":' for q in T for status in STATUS}
TOP_PREFIX={k:(b"{" if i==0 else b",")+KEY[k] for i,k in enumerate(TOP)}
MAP_PREFIX={k:(b"{" if i==0 else b",")+KEY[k] for i,k in enumerate(MAP_KEYS)}


def plan_artifact(plan,s,catalog):
    """Canonical hash stream of a fixed, validated NC1 plan."""
    m=current()
    need(type(plan) is dict and set(plan)==set(TOP),"fixed plan keys")
    m.model("e24.plan_shape",len(TOP))
    m.reserve(1024)
    parts=[]
    cache={}
    for i,k in enumerate(TOP):
        parts.append(TOP_PREFIX[k])
        v=plan[k]
        if k in WEIGHT_KEYS:
            parts.append(weight_map(v,cache))
        elif k=="mapping":
            need(type(v) is dict and set(v)==set(MAP_KEYS),"fixed mapping keys")
            m.model("e24.plan_shape",len(MAP_KEYS))
            for j,key in enumerate(MAP_KEYS):
                parts.append(MAP_PREFIX[key])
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
                m.model("e26.plan_fragment",2)
                m.model("e21.alias")
                parts.extend((PREFIX[(d.cut,r["increment"])],d.origin_token,
                    MIDDLE[(d.q,r["status"])],d.commitment_token,b"}"))
            parts.append(b"]")
        else:
            parts.append(atom(v))
    parts.append(b"}")
    # Merge adjacent punctuation only if needed; fixed domain is <256.
    need(len(parts)<=256,"plan fragment inventory")
    m.model("e24.fragments",len(parts))
    m.reserve(16*len(parts))
    return stream_hash(parts,"NC1_PLAN")
