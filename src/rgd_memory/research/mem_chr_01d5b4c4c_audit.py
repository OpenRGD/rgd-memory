"""Finite characterization and shadow evidence; no new policy execution."""
from __future__ import annotations

import gzip
import json
from itertools import product

from . import mem_chr_01d5b4c4c as sc
from . import mem_chr_01d5b4c4b as ml
from . import mem_chr_01d5b4c4b_audit as ba
from . import mem_chr_01d5b4c4a as mc
from . import mem_chr_01d5b4c3 as controls
from . import mem_chr_01d5b4c1 as exposure
from . import mem_chr_01d5b4c2 as cost
from . import mem_chr_01d5b4b as cal
from .mem_chr_01d5b3_ipc import strict,wire

RET_B="research/mem_chr_01d5/methodological-audit/persistent-lessons/retention.json"
RET_B_BLOB="82cfa4c173730744943af7f33d2e1793d59422e1"
RET_C3="research/mem_chr_01d5/methodological-audit/control-quality/retention.json"
RET_C3_BLOB="5cbbe55d33e73491d512299f7a35ad49558aa599"


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def read_ret(root,path,pin):
    raw=(root/path).read_bytes()
    require(exposure.blob(raw)==pin,"retention pin")
    return json.loads(raw)


def read_record(root,r):
    raw=(root/r["path"]).read_bytes()
    require(len(raw)==r["bytes"] and exposure.sha(raw)==r["sha256"]
            and exposure.blob(raw)==r["git_blob_sha1"],"retained record pin")
    if "raw_bytes" in r:
        raw=gzip.decompress(raw)
        require(len(raw)==r["raw_bytes"] and exposure.sha(raw)==r["raw_sha256"],
                "raw record pin")
    return exposure.json_bytes(raw)


def finite():
    classes={}
    total=unique=0
    for n in range(1,5):
        for cells in product(sc.CELLS,repeat=n):
            rows=[dict(cycle=i,topic=t,outcome=o,q=q)
                  for i,(t,o,q) in enumerate(cells,1)]
            total+=1
            old=controls.cue(rows)
            actual=sc.features(rows,n)
            require({t:p["failures"] for t,p in actual["topics"].items()}
                    ==old["failure_counts"],"independent failure arithmetic")
            if not old["unique_nonzero"]:
                continue
            unique+=1
            signature=(n,*(controls.weights(rows)[q] for q in sc.QIDS))
            classes.setdefault(signature,set()).add(old["topic"])
            pair=sc.priorities(rows,n)["pair"]
            require([t for t,v in pair.items() if v==max(pair.values())]==[old["topic"]],
                    "unique failure cue lost")
    require((total,unique,len(classes),sum(len(b)>1 for b in classes.values()))
            ==(22620,13938,793,45),"C.3 finite inventory")
    edges=0
    for weights in (sc.priorities([],0),
                    sc.priorities([{"cycle":1,"topic":"xz","outcome":"FAIL","q":"z"}],1)):
        for mask in range(1,256):
            v=sc.joint_objective(mask,8,weights)
            for w in range(8):
                if not mask&(1<<w):
                    require(sc.joint_objective(mask|(1<<w),8,weights)<=v,
                            "nonmonotone local objective")
                    edges+=1
    return {"ordered_windows":total,"unique_nonzero_windows":unique,
            "old_weight_classes":len(classes),"old_alias_classes":45,
            "unique_failure_topic_preserved":unique,
            "fixed_weight_monotonic_edges":edges}


def analyze(root):
    vals,_=exposure.load(root)
    c1,_=cost.load_exposure(root)
    c4a,witnesses=ba.load_c4a(root)
    b=read_ret(root,RET_B,RET_B_BLOB)
    bsum=read_record(root,b["summary"])
    bdetail=read_record(root,b["detail"])
    bmap={cal.row_key(r):r for r in bdetail}
    require(len(bdetail)==len(bmap)==12480 and bsum["assignments_admitted"]==160,
            "C.4B inventory")
    c3=read_ret(root,RET_C3,RET_C3_BLOB)
    c3sum=read_record(root,c3["summary"])
    finite_result=finite()
    require(c3sum["finite_weight_aliasing"]["classes_with_multiple_unique_cues"]
            ==finite_result["old_alias_classes"],"C.3 alias binding")
    primary={cal.row_key(r):r for v in vals for r in v["primary"]}
    require(len(primary)==12480,"primary inventory")
    output=[]
    matches={}
    for public,stratum in cal.read_dev(root):
        life=public["life"]
        packets=public["packets"]
        for arm in cal.ARMS:
            for level in exposure.LEVELS:
                cap=cal.EXPECTED[level]
                prev=None
                lesson_raw=None
                stats_raw=None
                for c in range(13):
                    key=(life,arm,level,c)
                    old=primary[key]
                    raw=old["state"].encode("ascii")
                    compact=mc.encode(raw)
                    ref=c4a[("primary",*key)]
                    require(ml.sha(raw)==old["state_sha256"]==ref["legacy_sha256"]
                            and ml.sha(compact)==ref["compact_sha256"],"MC1 pin")
                    prefit=None
                    if c in exposure.CUTS and arm in exposure.ARMS and c1[key]["adopted"]:
                        before=cost.prefit(prev,packets[c-1],c1[key])
                        minimum=wire(exposure.minimum_review_state(before,before["review"]))
                        require(ml.sha(minimum)==witnesses[key]["actual_proposal"]["legacy_sha256"],
                                "prior admission pin")
                        prefit=mc.encode(wire(before))
                    if c==0:
                        lesson_raw=ml.begin(compact)
                        stats_raw=sc.begin(lesson_raw)
                    else:
                        lesson_raw=ml.advance(lesson_raw,compact,prefit_compact=prefit)
                        stats_raw=sc.advance(stats_raw,lesson_raw,sc.signal(packets[c-1]))
                    br=bmap[key]
                    require(ml.sha(lesson_raw)==br["envelope_sha256"]
                            and len(lesson_raw)==br["envelope_bytes"],"C.4B state binding")
                    recovered,s,codes=sc.open_envelope(stats_raw)
                    require(recovered==lesson_raw and mc.decode(ml.open_envelope(recovered)[0])==raw,
                            "underlying state changed")
                    info=sc.inspect(stats_raw)
                    active=arm in sc.ADAPTIVE
                    scope_rows=[controls.row_of(p) for p in packets[:c]
                                if p["revision"]==s["revision"]]
                    require(sc.events(codes,c)==(scope_rows if active else []),
                            "streaming current-scope census")
                    require(info["retained_signals"]==(c if active else 0)
                            and info["historical_signals"]==(max(0,c-6) if active else 0),
                            "historical separation")
                    if active:
                        signature=(codes,info["priorities"])
                        k=(life,level,c)
                        require(k not in matches or matches[k]==signature,"unequal shared base")
                        matches[k]=signature
                    old_cue=new_cue=ref_cue=None
                    if c in exposure.CUTS and arm=="M3":
                        full=controls.cue(scope_rows[-4:])
                        old_result=controls.cue(s["window"])
                        new_result=controls.cue(sc.events(codes,c,recent=4))
                        require(new_result==full,"four-cycle cue mismatch")
                        ref_cue=full["topic"] if full["unique_nonzero"] else None
                        old_cue=old_result["topic"] if old_result["unique_nonzero"] else None
                        new_cue=new_result["topic"] if new_result["unique_nonzero"] else None
                    output.append({"life":life,"arm":arm,"level":level,"cycle":c,
                        "stratum":stratum,"cap":cap,"legacy_sha256":ml.sha(raw),
                        "ml1_sha256":ml.sha(lesson_raw),"sc1_sha256":ml.sha(stats_raw),
                        "codes":codes,"priority_query":info["priorities"]["query"],
                        "priority_pair":info["priorities"]["pair"],
                        "current_signals":info["current_scope_signals"],
                        "historical_signals":info["historical_signals"],
                        "ml1_bytes":info["lesson_bytes"],"sc1_bytes":info["envelope_bytes"],
                        "additional_bytes":info["additional_bytes"],
                        "reference_unique_cue":ref_cue,"legacy_unique_cue":old_cue,
                        "sc1_unique_cue":new_cue})
                    prev=s
    require(len(output)==12480 and len(matches)==2496,"shadow inventory")
    group={}
    for level in exposure.LEVELS:
        rows=[r for r in output if r["arm"]=="M3" and r["level"]==level
              and r["cycle"] in exposure.CUTS]
        eligible=[r for r in rows if r["reference_unique_cue"] is not None]
        old=sum(r["legacy_unique_cue"]==r["reference_unique_cue"] for r in eligible)
        new=sum(r["sc1_unique_cue"]==r["reference_unique_cue"] for r in eligible)
        require(len(rows)==192 and len(eligible)==118 and new==118
                and old==c3sum["groups"]["M3/"+level]["retained"]["scheduled_matches_scope_unique"],
                "historical cue reconciliation")
        group[level]={"opportunities":len(rows),"unique_reference":len(eligible),
                      "legacy_matches":old,"sc1_matches":new}
    adaptive=[r for r in output if r["arm"] in sc.ADAPTIVE]
    return {"profile":"mem-chr-01d5b4c4c-shadow-v1","finite":finite_result,
            "source_runs":[47164391004,47172918555,47375417245,47449591209],
            "primary_rows":len(output),"adaptive_rows":len(adaptive),
            "matched_shared_base_contexts":len(matches),
            "scheduled_M3_cue":group,
            "all_envelopes_fit_old_caps":sum(r["sc1_bytes"]<=r["cap"] for r in output),
            "max_envelope_bytes":max(r["sc1_bytes"] for r in output),
            "additional_bytes_range":[min(r["additional_bytes"] for r in output),
                                      max(r["additional_bytes"] for r in output)],
            "adaptive_additional_bytes_range":[min(r["additional_bytes"] for r in adaptive),
                                               max(r["additional_bytes"] for r in adaptive)],
            "all_original_states_unchanged":True,"all_ml1_states_unchanged":True,
            "historical_signals_used_for_active_priority":False,
            "policy_trajectories_reexecuted":False,"knowledge_scores_computed":False,
            "evaluation_cohort_generated":False,"runtime_adopted":False,
            "full_internal_accounting_verified":False,"capacities_frozen":False,
            "comparative_execution_allowed":False},output
