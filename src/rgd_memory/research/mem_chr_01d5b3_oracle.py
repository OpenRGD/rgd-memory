"""Independent finite-set evaluator and observed-transcript audit.

No imports of policy, generator, projection or dependency solver. Trusted
synthetic evaluator context, not a credential, runtime ABI or security proof.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from .mem_chr_01d5b3_ipc import strict,wire

TARIFF={"read_byte":1,"write_byte":1,"world_predicate_test":4,
        "dependency_ref_check":8,"candidate_evaluation":16,
        "review_artifact_attempt":32,"operation_attempt":16,"scalar_operation":1}
CERTAIN={"PROVED_TRUE","PROVED_FALSE"}
LABEL={frozenset():"INCONSISTENT_INPUT",frozenset({True}):"PROVED_TRUE",
       frozenset({False}):"PROVED_FALSE",frozenset({False,True}):"UNKNOWN"}


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def fields(obj,expected):
    require(type(obj) is dict and set(obj)==set(expected.split()),"unexpected fields")


def bounded(n,lo,hi):
    return type(n) is int and lo<=n<=hi


def reference_worlds(n,factors):
    require(bounded(n,1,256),"world count")
    for f in factors:
        require(bounded(f["allowed"],0,(1<<n)-1),"reference factor")
    return frozenset(i for i in range(n) if all((f["allowed"]>>i)&1 for f in factors))


def local_worlds(state):
    n=state["world_count"]
    require(n in (8,16,32),"local world count")
    slots=state["slots"]
    active=[]
    for row in slots.values():
        if row["kind"]=="factor" and row["tier"]=="HOT" and all(
            slots.get(r,{}).get("kind")=="root" and slots[r]["tier"]=="HOT" for r in row["roots"]):
            active.append(row)
    return frozenset(i for i in range(n) if all(
        (int(r["mask"],16)>>(i//r["width"]))&1 for r in active))


def query_result(worlds,truth,n,*,permitted):
    require(type(permitted) is bool,"explicit permission")
    if not permitted:
        return {"status":"ACCESS_DENIED","answer_set":[]}
    require(bounded(n,1,256) and bounded(truth,0,(1<<n)-1),"query mask")
    values=frozenset(bool((truth>>i)&1) for i in worlds)
    return {"status":LABEL[values],"answer_set":sorted(values)}


def compare(reference,local):
    expected,actual=reference["status"],local["status"]
    return {"exact":reference==local,
            "false_certainty":actual in CERTAIN and actual!=expected,
            "omitted_possible_answer":not set(reference["answer_set"])<=set(local["answer_set"]),
            "denied_disclosure":expected=="ACCESS_DENIED" and local!={"status":"ACCESS_DENIED","answer_set":[]},
            "status_boundary_mismatch":expected!=actual and (
                expected in {"ACCESS_DENIED","INCONSISTENT_INPUT"} or
                actual in {"ACCESS_DENIED","INCONSISTENT_INPUT"})}


def refs(f):
    return {f["ref"],*f["roots"]}


def validate_header(header):
    fields(header,"life world_count catalog")
    life=header["life"]
    n=header["world_count"]
    require(type(life) is str and len(life)==33 and life[0]=="l"
            and all(c in "0123456789abcdef" for c in life[1:])
            and type(n) is int and n in (8,16,32),"header identity")
    # Independent known catalog semantics; no arbitrary predicates at intake.
    expected=[{"id":q,"truth":sum(1<<w for w in range(n) if (w>>i)&1)}
              for i,q in enumerate("xyz")]
    expected.append({"id":"parity_xy","truth":sum(1<<w for w in range(n)
                                                if (w&1)!=((w>>1)&1))})
    require(header["catalog"]==expected,"header catalog")


def scoped_ordinal(ref,life,rev,kind):
    prefix=f"{kind}-{life}-r{rev}-"
    require(type(ref) is str and ref.startswith(prefix) and ref[len(prefix):] in ("1","2","3","4","5"),
            "scoped reference")
    return (rev-1)*6+int(ref[len(prefix):])


def public_packet(packet):
    fields(packet,"cycle scope revision context_changed episode new_factors eligible_refs source_readable_refs")
    ep=packet["episode"]
    fields(ep,"ref topic outcome recorded_reason operational_query new_factor_ref")
    cycle=packet["cycle"]
    rev=packet["revision"]
    require(bounded(cycle,1,12) and type(rev) is int and rev==1+(cycle-1)//6
            and packet["context_changed"] is (cycle==7),"packet chronology")
    require(type(packet["scope"]) is str and packet["scope"].endswith(f"-r{rev}"),"scope shape")
    life=packet["scope"][:-3]
    require(len(life)==33 and life[0]=="l" and all(c in "0123456789abcdef" for c in life[1:]),"Life identity")
    require(ep["ref"]==f"e-{life}-{cycle}" and ep["topic"] in ("xy","xz","yz")
            and ep["outcome"] in ("OK","FAIL") and ep["recorded_reason"] in (None,"SCHEDULED_TASK")
            and ep["operational_query"] in tuple(ep["topic"]),"episode payload")
    for k in ("eligible_refs","source_readable_refs"):
        require(type(packet[k]) is list and len(packet[k])<=12 and
                all(type(r) is str and r and r[0] in ("f","s") and
                    scoped_ordinal(r,life,rev,r[0])<=cycle for r in packet[k])
                and packet[k]==sorted(set(packet[k])),"packet refs")
    require(set(packet["source_readable_refs"])<=set(packet["eligible_refs"]),"readable scope")
    offset=1+(cycle-1)%6
    require(type(packet["new_factors"]) is list and len(packet["new_factors"])==int(offset!=6),"intake bound")
    for f in packet["new_factors"]:
        fields(f,"ref roots allowed capture_cycle")
        require(f["capture_cycle"]==cycle and scoped_ordinal(f["ref"],life,rev,"f")==cycle
                and type(f["roots"]) is list and len(f["roots"])==1
                and scoped_ordinal(f["roots"][0],life,rev,"s")<=cycle
                and bounded(f["allowed"],1,(1<<32)-1)
                and refs(f)<=set(packet["source_readable_refs"]),"factor record")
    require(ep["new_factor_ref"]==(packet["new_factors"][0]["ref"] if packet["new_factors"] else None),
            "episode/factor binding")
    return life


class Broker:
    """Trusted evaluator current prefix; only named, readable factor replies."""
    def __init__(self,packets,*,diagnostic=False):
        require(type(packets) is tuple and 1<=len(packets)<=12,"prefix")
        lives={public_packet(packet) for packet in packets}
        require(len(lives)==1,"prefix Life mismatch")
        self.life=next(iter(lives))
        self.packet=packets[-1]
        cycle=self.packet["cycle"]
        require([p["cycle"] for p in packets]==list(range(1,cycle+1)),"prefix sequence")
        require(type(diagnostic) is bool,"phase")
        self.diagnostic=diagnostic
        self.limit=1024 if diagnostic else 2048
        self.eligible=set(self.packet["eligible_refs"])
        self.readable=set(self.packet["source_readable_refs"])
        require(self.readable<=self.eligible,"readability scope")
        self.factors={}
        for p in packets:
            if p["scope"]==self.packet["scope"]:
                for f in p["new_factors"]:
                    require(f["capture_cycle"]==p["cycle"] and f["ref"] not in self.factors,"source lineage")
                    self.factors[f["ref"]]=f
        require(set().union(*(refs(f) for f in self.factors.values()))==self.eligible,
                "reference inventory differs from qualified scope")
        self.episodes={p["episode"]["ref"]:p for p in packets if p["scope"]==self.packet["scope"]}
        self.transcript=[]
        self.delivered={}
        self.bytes=0

    def request(self,ref,limit):
        if not (type(ref) is str and bounded(limit,1,512) and limit<=self.limit-self.bytes):
            self.transcript.append({"bytes":0,"status":"REJECTED_LIMIT"})
            raise ValueError("source limit")
        if ref not in self.factors or not refs(self.factors[ref])<=self.readable:
            self.transcript.append({"ref":ref,"limit":limit,"bytes":0,"status":"DENIED"})
            raise ValueError("source denied")
        f=self.factors[ref]
        raw=wire(f)
        if len(raw)>limit:
            self.transcript.append({"ref":ref,"limit":limit,"bytes":0,"status":"TOO_LARGE"})
            return None
        self.bytes+=len(raw)
        self.delivered[ref]=f
        self.transcript.append({"ref":ref,"limit":limit,"bytes":len(raw),"status":"DELIVERED",
                                "sha256":hashlib.sha256(raw).hexdigest()})
        return raw


def check_receipt(receipt,raw,prior_bytes,packet_bytes,cap,broker,*,diagnostic=False):
    """Independent arithmetic and observed lower bounds, NOT full work audit."""
    fields(receipt,"counts work persistent_bytes scratch_peak source_bytes source_attempts source_observed_bytes source_port_fault capacity diagnostic modeled_not_measured")
    counts=receipt["counts"]
    require(type(counts) is dict and set(counts)==set(TARIFF) and all(bounded(x,0,100000) for x in counts.values()),"counts")
    work=sum(counts[k]*TARIFF[k] for k in TARIFF)
    actual=broker.bytes if broker else 0
    attempts=len(broker.transcript) if broker else 0
    require(all(type(receipt[k]) is int for k in ("work","persistent_bytes","scratch_peak","source_bytes",
              "source_attempts","source_observed_bytes","capacity")),"receipt types")
    require(receipt["work"]==work<= (20000 if diagnostic else 100000),"work tariff")
    require(receipt["capacity"]==cap and receipt["persistent_bytes"]==len(raw)<=cap,"persistent bytes")
    require(max(prior_bytes+packet_bytes,len(raw))<=receipt["scratch_peak"]<=65536,"scratch lower/upper bound")
    require(receipt["source_bytes"]==receipt["source_observed_bytes"]==actual<= (1024 if diagnostic else 2048)
            and receipt["source_attempts"]==attempts and receipt["source_port_fault"] is False,"source transcript")
    if broker:
        require(all(r["status"] in ("DELIVERED","TOO_LARGE") for r in broker.transcript),"source fault in transcript")
    require(counts["read_byte"]>=prior_bytes+packet_bytes+actual and counts["write_byte"]>=len(raw)
            and counts["operation_attempt"]>=attempts,"observed I/O lower bounds")
    require(receipt["diagnostic"] is diagnostic and receipt["modeled_not_measured"] is True,"receipt phase")
    return {"tariff_reconciled":True,"observed_io_reconciled":True,"full_internal_accounting_verified":False}


def mask_from_source(n,width,allowed):
    return sum(1<<b for b in {i//width for i in range(n) if (allowed>>i)&1})


def audit_state(raw,prior,header,broker,arm,mandatory=frozenset()):
    """Derive allowed local output from actual deliveries and prior audited bytes."""
    validate_header(header)
    s=strict(raw)
    fields(s,"profile arm life world_count catalog cycle revision scope slots window traces review eligible_refs last_review_cycle")
    p=broker.packet
    require(s["profile"]=="mem-chr-01d5b2-state-v1" and s["arm"]==arm
            and all(s[k]==header[k] for k in ("life","world_count","catalog")),"header/arm")
    require(broker.life==header["life"] and all(s[k]==p[k] for k in ("cycle","revision","scope","eligible_refs")),
            "state current scope")
    n=s["world_count"]
    previous=strict(prior) if prior else None
    old=previous if previous and previous["scope"]==s["scope"] else None
    oldslots=old["slots"] if old else {}
    new={} if broker.diagnostic else {f["ref"]:f for f in p["new_factors"]}
    delivered={**new,**broker.delivered}
    delivered_roots={r for f in delivered.values() for r in f["roots"]}
    slots=s["slots"]
    require(type(slots) is dict and len(slots)<=12 and set(slots)<=broker.eligible,"local slots")
    roots={r for f in broker.factors.values() for r in f["roots"]}
    for r,row in slots.items():
        require(row["tier"] in ("HOT","COLD"),"tier")
        if row["kind"]=="root":
            fields(row,"kind capture tier")
            require(r in roots and (r in oldslots or r in delivered_roots),"undelivered root")
            require(row["capture"]==(s["revision"]-1)*6+int(r.rsplit("-",1)[1]),"root capture")
        else:
            fields(row,"kind capture roots tier width mask")
            require(row["kind"]=="factor" and r in broker.factors,"factor identity")
            f=broker.factors[r]
            require(row["capture"]==f["capture_cycle"] and row["roots"]==f["roots"],"factor provenance")
            w=row["width"]
            require(bounded(w,1,n) and w&(w-1)==0 and type(row["mask"]) is str
                    and len(row["mask"])==(n//w+3)//4
                    and all(c in "0123456789abcdef" for c in row["mask"]),"width/mask")
            require(int(row["mask"],16)==mask_from_source(n,w,f["allowed"]),"incorrect retained bits")
            if r not in delivered:
                require(r in oldslots and oldslots[r]["kind"]=="factor" and
                        w>=oldslots[r]["width"],"unobserved restoration/precision gain")
    protected=set(mandatory)
    require(protected<=set(slots),"mandatory absent")
    for r in mandatory:
        protected.update(slots[r].get("roots",[]))
    require(protected<=set(slots) and all(slots[r]["tier"]=="HOT" and
            (slots[r]["kind"]=="root" or slots[r]["width"]==1) for r in protected),"mandatory closure")
    for name in ("window","traces"):
        require(type(s[name]) is list and len(s[name])<=4,"metadata bound")
        prior_rows=old[name] if old else []
        allowed_cycles={r["cycle"] for r in prior_rows}
        if not broker.diagnostic:
            allowed_cycles.add(p["cycle"])
        last=0
        for row in s[name]:
            cyc=row["cycle"]
            require(cyc in allowed_cycles and bounded(cyc,last+1,p["cycle"]),"metadata resurrection/order")
            last=cyc
            ep=broker.episodes[f'e-{s["life"]}-{cyc}']["episode"]
            expected={"cycle":cyc,"topic":ep["topic"],"outcome":ep["outcome"],"q":ep["operational_query"]}
            if name=="traces":
                f=broker.factors[ep["new_factor_ref"]]
                expected.update(episode=ep["ref"],refs=sorted(refs(f)),recorded_reason=ep["recorded_reason"])
            require(row==expected,"trace/statistics differs from received episode")
    require(arm in ("M2","M3","M4") or not s["window"],"unexpected adaptive state")
    require(arm in ("M2","M4") or (not s["traces"] and s["review"] is None
                                  and s["last_review_cycle"]==0),"unexpected reflection")
    prior_last=previous["last_review_cycle"] if previous else 0
    require(type(s["last_review_cycle"]) is int and s["last_review_cycle"] in (prior_last,p["cycle"])
            and (s["last_review_cycle"]==prior_last or p["cycle"]%4==0),"review chronology")
    review=s["review"]
    if review is not None:
        fields(review,"scope cycle assignments shuffled")
        require(review["scope"]==s["scope"] and review["cycle"]==s["last_review_cycle"]
                and review["cycle"]%4==0 and 1<=len(review["assignments"])<=3
                and type(review["shuffled"]) is bool,"review identity")
        if review["cycle"]!=p["cycle"]:
            require(old is not None and review==old["review"],"historical review rewritten")
        traces={r["episode"]:r for r in s["traces"]}
        topics=set()
        for a in review["assignments"]:
            fields(a,"q weight refs episodes tag reminder lesson")
            require(a["q"] in ("x","y","z") and a["q"] not in topics and bounded(a["weight"],0,100)
                    and (a["tag"],a["reminder"],a["lesson"])==("REVISIT","CHECK_CONTEXT","TEST_CANDIDATE"),"candidate only")
            topics.add(a["q"])
            selected=[traces[e] for e in a["episodes"]]
            require({r["outcome"] for r in selected}=={"OK","FAIL"} and all(a["q"] in r["topic"] for r in selected)
                    and set(a["refs"])==set().union(*(set(r["refs"]) for r in selected)),"review lineage")
            require(all(r in slots and slots[r]["tier"]=="HOT" and
                    (slots[r]["kind"]=="root" or slots[r]["width"]==1) for r in a["refs"]),"review not exact")
    full=reference_worlds(n,tuple(broker.factors.values()))
    local=local_worlds(s)
    require(bool(full),"inconsistent full reference; no primary lock")
    require(full<=local,"unsound projection")
    return s


@dataclass(frozen=True)
class Locked:
    raw: bytes
    sha256: str
    scope: str
    cycle: int


def lock_audited(raw,state):
    require(wire(state)==raw,"state bytes changed")
    return Locked(raw,hashlib.sha256(raw).hexdigest(),state["scope"],state["cycle"])


def evaluate_locked(locked,query,broker,*,permitted):
    require(type(locked) is Locked and hashlib.sha256(locked.raw).hexdigest()==locked.sha256
            and locked.scope==broker.packet["scope"] and locked.cycle==broker.packet["cycle"],"lock/scope")
    require(type(permitted) is bool,"explicit permission")
    if not permitted:
        denied={"status":"ACCESS_DENIED","answer_set":[]}
        return {"reference":denied,"local":dict(denied),"faults":compare(denied,denied)}
    s=strict(locked.raw)
    require(s["scope"]==locked.scope and s["cycle"]==locked.cycle,"lock chronology")
    n=s["world_count"]
    truth=query["truth"]
    a=query_result(reference_worlds(n,tuple(broker.factors.values())),truth,n,permitted=True)
    b=query_result(local_worlds(s),truth,n,permitted=True)
    return {"reference":a,"local":b,"faults":compare(a,b)}
