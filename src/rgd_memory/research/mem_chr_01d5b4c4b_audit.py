"""Shadow lifecycle on pinned development archives, not new policy runs."""
from collections import Counter
import gzip
import json

from . import mem_chr_01d5b4c4a as mc
from . import mem_chr_01d5b4c4b as ml
from . import mem_chr_01d5b4c1 as exposure
from . import mem_chr_01d5b4c2 as cost
from . import mem_chr_01d5b4b as cal
from .mem_chr_01d5b3_ipc import strict,wire

RET="research/mem_chr_01d5/methodological-audit/compact-representation/retention.json"
RET_BLOB="c9348aafc00ffc948164c2576e21c0804b487451"


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def load_c4a(root):
    raw=(root/RET).read_bytes()
    require(exposure.blob(raw)==RET_BLOB,"C.4A manifest pin")
    ret=json.loads(raw)
    require(ret["workflow_run"]==47375417245 and ret["attempt"]==1,"C.4A execution")
    data={}
    for k in ("summary","detail"):
        rec=ret[k]
        blob=(root/rec["path"]).read_bytes()
        require(len(blob)==rec["bytes"] and exposure.sha(blob)==rec["sha256"]
                and exposure.blob(blob)==rec["git_blob_sha1"],"C.4A retained bytes")
        if k=="detail":
            blob=gzip.decompress(blob)
            require(len(blob)==rec["raw_bytes"] and exposure.sha(blob)==rec["raw_sha256"],
                    "C.4A raw bytes")
        data[k]=exposure.json_bytes(blob)
    require(data["summary"]["round_trips"]==15360 and
            data["summary"]["actual_proposals"]["count"]==120,"C.4A inventory")
    states=data["detail"]["states"]
    witnesses=data["detail"]["witnesses"]
    smap={(r["phase"],*cal.row_key(r)):r for r in states}
    wmap={cal.row_key(r):r for r in witnesses}
    require(len(states)==len(smap)==15360 and len(witnesses)==len(wmap)==1152,
            "C.4A identity inventory")
    return smap,wmap


def analyze(root):
    values,_=exposure.load(root)
    c1,_=cost.load_exposure(root)
    c4a,witnesses=load_c4a(root)
    primary={cal.row_key(r):r for v in values for r in v["primary"]}
    require(len(primary)==12480,"primary inventory")
    output=[]
    batches=assignments=0
    for public,stratum in cal.read_dev(root):
        life=public["life"]
        for arm in cal.ARMS:
            for level in exposure.LEVELS:
                cap=cal.EXPECTED[level]
                previous=None
                envelope=None
                prior_ids={}
                for cycle in range(13):
                    key=(life,arm,level,cycle)
                    original=primary[key]
                    raw=original["state"].encode("ascii")
                    compact=mc.encode(raw)
                    ref=c4a[("primary",*key)]
                    require(ml.sha(raw)==ref["legacy_sha256"]==original["state_sha256"]
                            and ml.sha(compact)==ref["compact_sha256"]
                            and len(compact)==ref["compact_bytes"],"C.4A state pin")
                    prefit=None
                    if cycle in exposure.CUTS and arm in exposure.ARMS:
                        rec=c1[key]
                        w=witnesses[key]["actual_proposal"]
                        require(rec["locked_state_sha256"]==original["state_sha256"]
                                and bool(w)==rec["adopted"],"C.1 adoption binding")
                        if rec["adopted"]:
                            before=cost.prefit(previous,public["packets"][cycle-1],rec)
                            minimum=wire(exposure.minimum_review_state(before,before["review"]))
                            require(ml.sha(minimum)==w["legacy_sha256"] and
                                    ml.sha(mc.encode(minimum))==w["compact_sha256"],
                                    "C.4A actual witness binding")
                            prefit=mc.encode(wire(before))
                            batches+=1
                            assignments+=len(before["review"]["assignments"])
                    if cycle==0:
                        envelope=ml.begin(compact)
                    else:
                        envelope=ml.advance(envelope,compact,prefit_compact=prefit)
                    recovered,s,_=ml.open_envelope(envelope)
                    require(recovered==compact and mc.decode(recovered)==raw,
                            "archived state changed")
                    info=ml.inspect(envelope)
                    ids={(a["origin_cycle"],a["q"]):a for a in info["lessons"]}
                    require(set(prior_ids)<=set(ids),"lost lesson identity")
                    for k,a in prior_ids.items():
                        b=ids[k]
                        require(all(a[f]==b[f] for f in ("origin_scope","candidate_weight",
                              "origin_mc1_sha256","shuffled","refs","episodes","support_sha256")),
                              "lesson provenance changed")
                        require(a["retirement"] is None or a["retirement"]==b["retirement"],
                                "retirement changed")
                    require(all(not a["truth_authorized"] and not a["priority_applied"]
                                for a in ids.values()),"unexpected authorization")
                    require(arm in exposure.ARMS or not ids,"control contamination")
                    output.append({"life":life,"stratum":stratum,"arm":arm,"level":level,
                        "cycle":cycle,"cap":cap,"original_state_sha256":ml.sha(raw),
                        "mc1_sha256":ml.sha(compact),"envelope_sha256":ml.sha(envelope),
                        "context_bytes":info["context_bytes"],"envelope_bytes":info["envelope_bytes"],
                        "additional_bytes":info["additional_bytes"],"admitted":len(set(ids)-set(prior_ids)),
                        "lessons":info["lessons"]})
                    previous=s
                    prior_ids=ids
    require(len(output)==12480 and batches==120 and assignments==160,"shadow inventory")
    def group(rows):
        statuses=Counter(a["evidence_status"] for r in rows for a in r["lessons"])
        populated=[r for r in rows if r["lessons"]]
        return {"rows":len(rows),"populated_rows":len(populated),
                "admissions":sum(r["admitted"] for r in rows),
                "lesson_state_observations":sum(statuses.values()),
                "evidence_statuses":dict(sorted(statuses.items())),
                "fits_old_cap":sum(r["envelope_bytes"]<=r["cap"] for r in rows),
                "max_envelope_bytes":max((r["envelope_bytes"] for r in rows),default=0),
                "populated_envelope_range":[min(r["envelope_bytes"] for r in populated),
                    max(r["envelope_bytes"] for r in populated)] if populated else None,
                "populated_additional_range":[min(r["additional_bytes"] for r in populated),
                    max(r["additional_bytes"] for r in populated)] if populated else None}
    return {"profile":"mem-chr-01d5b4c4b-shadow-v1","source_c4a_run":47375417245,
            "source_calibration_run":47164391004,"source_c1_run":47167135708,
            "batches_admitted":batches,"assignments_admitted":assignments,
            "total":group(output),"by_arm_level":{
                a+"/"+l:group([r for r in output if r["arm"]==a and r["level"]==l])
                for a in cal.ARMS for l in exposure.LEVELS},
            "by_cycle":{str(c):group([r for r in output if r["cycle"]==c]) for c in range(13)},
            "all_legacy_states_unchanged":True,"shadow_only":True,
            "policy_trajectories_reexecuted":False,"priority_applied":False,
            "knowledge_scores_computed":False,"evaluation_cohort_generated":False,
            "runtime_adopted":False,"full_internal_accounting_verified":False,
            "capacities_frozen":False,"comparative_execution_allowed":False},output
