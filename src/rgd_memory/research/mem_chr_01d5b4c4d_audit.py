"""Finite negative-control characterization and archive-only shadow."""
from __future__ import annotations

from collections import Counter
from itertools import product
from . import mem_chr_01d5b4c4d as nc
from . import mem_chr_01d5b4c4c as sc
from . import mem_chr_01d5b4c4c_audit as ca
from . import mem_chr_01d5b4c4b as ml
from . import mem_chr_01d5b4c4b_audit as ba
from . import mem_chr_01d5b4c4a as mc
from . import mem_chr_01d5b4c3 as controls
from . import mem_chr_01d5b4c2 as cost
from . import mem_chr_01d5b4c1 as exposure
from . import mem_chr_01d5b4b as cal
from .mem_chr_01d5b3_ipc import strict,wire

RET_C="research/mem_chr_01d5/methodological-audit/active-statistics/retention.json"
RET_C_BLOB="44523df44b3017c8a94dfea532542f37212784c4"


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def finite():
    cats=Counter()
    nonempty=0
    for v in product((0,*nc.BOOSTS),repeat=3):
        d={q:x for q,x in zip(nc.TOPICS,v) if x}
        m=nc.maps(d)
        cats[m["category"]]+=1
        require(m["aligned"]==d and m["sham"]==dict.fromkeys(d,0),
                "common sham mapping")
        require(m["sham_l1"]==sum(d.values()),"sham separation")
        if d:
            nonempty+=1
            require(m["sham_l1"]>0,"degenerate positive treatment")
        if m["permutation"] is not None:
            p=m["permutation"]
            require(set(p)==set(d) and sorted(p.values())==sorted(d.values())
                    and p!=d and m["permutation_l1"]>0,"invalid permutation")
        else:
            require(m["category"]!="PERMUTABLE","lost nonidentity permutation")
    require(nonempty==63 and dict(cats)=={"EMPTY":1,"SINGLETON":9,
            "EQUAL_DELTAS":12,"PERMUTABLE":42},"finite inventory")
    return {"vectors":64,"nonempty_vectors":nonempty,"categories":dict(cats),
            "sham_nonzero_separation":nonempty}


def analyze(root):
    vals,original=exposure.load(root)
    c1,c1summary=cost.load_exposure(root)
    c4a,witnesses=ba.load_c4a(root)
    cret=ca.read_ret(root,RET_C,RET_C_BLOB)
    csum=ca.read_record(root,cret["summary"])
    crows=ca.read_record(root,cret["detail"])
    cmap={cal.row_key(r):r for r in crows}
    require(len(crows)==len(cmap)==12480 and csum["primary_rows"]==12480,
            "C.4C inventory")
    bret=ca.read_ret(root,ca.RET_B,ca.RET_B_BLOB)
    bsum=ca.read_record(root,bret["summary"])
    c3ret=ca.read_ret(root,ca.RET_C3,ca.RET_C3_BLOB)
    c3sum=ca.read_record(root,c3ret["summary"])
    primary={cal.row_key(r):r for v in vals for r in v["primary"]}
    require(len(primary)==12480 and c1summary["total"]["adopted"]==120,
            "original inventory")
    accepted=[]
    scheduled=[]
    statuses=Counter()
    matched={}
    checked=controls_checked=0
    for public,stratum in cal.read_dev(root):
        life=public["life"]
        packets=public["packets"]
        for arm in cal.ARMS:
            for level in exposure.LEVELS:
                prior=None
                lesson=None
                stats=None
                for c in range(13):
                    key=(life,arm,level,c)
                    row=primary[key]
                    raw=row["state"].encode("ascii")
                    compact=mc.encode(raw)
                    ref=c4a[("primary",*key)]
                    require(ml.sha(raw)==ref["legacy_sha256"]==row["state_sha256"]
                            and ml.sha(compact)==ref["compact_sha256"],"MC1 pin")
                    is_reflective=arm in exposure.ARMS
                    is_cut=c in exposure.CUTS and is_reflective
                    prefit=None
                    if is_cut:
                        rec=c1[key]
                        before=cost.prefit(prior,packets[c-1],rec)
                        review=before["review"]
                        require(bool(review)==rec["adopted"],"C.1 admission")
                        old=controls.shuffle_info(before,prior["last_review_cycle"],review)
                        m=nc.maps({})
                        pp=None
                        if review is not None:
                            minimum=wire(exposure.minimum_review_state(before,review))
                            w=witnesses[key]["actual_proposal"]
                            require(ml.sha(minimum)==w["legacy_sha256"]
                                    and ml.sha(mc.encode(minimum))==w["compact_sha256"],
                                    "C.4A minimum witness")
                            prefit=mc.encode(wire(before))
                            # Isolated same-cycle structural witness only,
                            # never delivered to the historical policy.
                            prelesson=ml.advance(lesson,prefit,prefit_compact=prefit)
                            prestats=sc.advance(stats,prelesson,sc.signal(packets[c-1]))
                            pp=nc.plan(prestats)
                            m=pp["mapping"]
                            require(len(m["aligned"])==len(review["assignments"])
                                    and all(x["status"]=="LOCAL_MATCH"
                                            for x in pp["candidates"]),
                                    "qualified prefit witness")
                            require(m["sham_l1"]>0
                                    and pp["candidate_selected_l1"]==
                                        (m["sham_l1"] if arm=="M2" else 0),
                                    "candidate intervention distinction")
                        # Null and degenerate cases remain in the denominator.
                        scheduled.append({"life":life,"stratum":stratum,"arm":arm,
                            "level":level,"cycle":c,"adopted":bool(review),
                            "legacy_category":old["category"],
                            "prefit_sc1_sha256":pp["sc1_sha256"] if pp else None,
                            "prefit_plan_sha256":ml.digest(pp) if pp else None,
                            "candidates":pp["candidates"] if pp else [],
                            "base":pp["base"] if pp else None,
                            "mapping":m,"candidate_selected_l1":
                                pp["candidate_selected_l1"] if pp else 0})
                        mk=(life,level,c)
                        signature=(bool(review),m)
                        if mk in matched:
                            require(matched[mk]==signature,"matched own-input delta maps")
                        else:
                            matched[mk]=signature
                    if c==0:
                        lesson=ml.begin(compact)
                        stats=sc.begin(lesson)
                    else:
                        lesson=ml.advance(lesson,compact,prefit_compact=prefit)
                        stats=sc.advance(stats,lesson,sc.signal(packets[c-1]))
                    cr=cmap[key]
                    require(ml.sha(stats)==cr["sc1_sha256"]
                            and ml.sha(lesson)==cr["ml1_sha256"]
                            and len(stats)==cr["sc1_bytes"],"C.4C state binding")
                    p=nc.plan(stats)
                    require(p["base"]=={"query":cr["priority_query"],"pair":cr["priority_pair"]},
                            "SC1 base changed")
                    require(not p["policy_consumption"] and not p["truth_authorized"]
                            and p["persistent_bytes_added"]==0,"unexpected effect")
                    require(p["candidate_selected_l1"]==0,"historical active treatment")
                    if is_reflective:
                        statuses.update(x["status"] for x in p["candidates"])
                        accepted.append([life,arm,level,c,cr["sc1_sha256"],
                            ml.digest(p),len(p["candidates"]),len(p["mapping"]["aligned"]),
                            p["candidate_selected_l1"]])
                    else:
                        require(not p["candidates"] and p["mode"]=="BASE","control contamination")
                        controls_checked+=1
                    prior=ml.state(compact)
                    checked+=1
    require(checked==12480 and controls_checked==7488 and len(accepted)==4992
            and len(scheduled)==1152 and len(matched)==576,"shadow inventory")
    require(statuses==Counter({"UNAVAILABLE":800})
            and bsum["total"]["evidence_statuses"]==dict(statuses),"C.4B support binding")
    def group(rows):
        adopted=[r for r in rows if r["adopted"]]
        categories=Counter(r["mapping"]["category"] if r["adopted"] else "NO_PROPOSAL"
                           for r in rows)
        return {"opportunities":len(rows),"adopted":len(adopted),
                "assignments":sum(len(r["mapping"]["aligned"]) for r in adopted),
                "increment_categories":dict(sorted(categories.items())),
                "legacy_categories":dict(sorted(Counter(r["legacy_category"] for r in rows).items())),
                "sham_distinct":sum(r["mapping"]["sham_l1"]>0 for r in rows),
                "permutation_distinct":sum(r["mapping"]["permutation_l1"]>0 for r in rows),
                "candidate_selected_nonzero":sum(r["candidate_selected_l1"]>0 for r in rows),
                "sum_sham_l1":sum(r["mapping"]["sham_l1"] for r in rows),
                "sum_permutation_l1":sum(r["mapping"]["permutation_l1"] for r in rows)}
    groups={a+"/"+l:group([r for r in scheduled if r["arm"]==a and r["level"]==l])
            for a in exposure.ARMS for l in exposure.LEVELS}
    for k,g in groups.items():
        require(g["legacy_categories"]==c3sum["groups"][k]["shuffle_categories"],
                "C.3 original control categories")
    totals={a:group([r for r in scheduled if r["arm"]==a]) for a in exposure.ARMS}
    require(all(g["opportunities"]==576 and g["adopted"]==60
                and g["assignments"]==80 and g["sham_distinct"]==60
                for g in totals.values()),"treatment opportunity inventory")
    require(totals["M2"]["candidate_selected_nonzero"]==60
            and totals["M4"]["candidate_selected_nonzero"]==0,"fixed arm routing")
    summary={"profile":"mem-chr-01d5b4c4d-shadow-v1","planner":nc.PROFILE,
        "source_runs":[47164391004,47172918555,47375417245,47449591209,47455097006],
        "finite":finite(),"source_rows_reaudited":original["ready_reaudited"],
        "primary_rows_checked":checked,"nonreflective_rows_checked":controls_checked,
        "reflective_accepted_rows":len(accepted),"scheduled_rows":len(scheduled),
        "matched_opportunity_contexts":len(matched),
        "accepted_lesson_statuses":dict(statuses),"accepted_selected_nonzero":0,
        "by_arm":totals,"by_arm_level":groups,
        "fixed_m4_mode":"SHAM","permutation_diagnostic_only":True,
        "persistent_bytes_added":0,"all_sc1_states_unchanged":True,
        "policy_trajectories_reexecuted":False,"knowledge_scores_computed":False,
        "evaluation_cohort_generated":False,"runtime_adopted":False,
        "cost_equality_verified":False,"capacities_frozen":False,
        "comparative_execution_allowed":False}
    detail={"accepted_columns":["life","arm","level","cycle","sc1_sha256",
        "plan_sha256","lesson_count","supported_count","selected_l1"],
        "accepted":accepted,"scheduled":scheduled}
    return summary,detail
