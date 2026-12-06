"""Prospective public Life-level split and independent fit/validation rules."""
from __future__ import annotations
from collections import defaultdict
import hashlib
import math
import statistics

ARMS=("M0","M1","M2","M3","M4")
CUTS=(1,4,7,8,12)
SALT=b"E28-HARDWARE-V1|"


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def split(lives):
    strata=defaultdict(list)
    for public,stratum in lives:
        life=public["life"]
        need(type(life) is str and len(life)==33 and life[0]=="l" and
             all(x in "0123456789abcdef" for x in life[1:]),"Life identity")
        strata[stratum].append(life)
    need(len(strata)==8 and all(len(v)==len(set(v))==8 for v in strata.values()) and
         len({x for v in strata.values() for x in v})==64,"public strata")
    out={}
    for s,values in sorted(strata.items()):
        ranked=sorted(values,key=lambda x:(hashlib.sha256(SALT+x.encode("ascii")).hexdigest(),x))
        out[s]={"calibration":ranked[:4],"validation":ranked[4:],"smoke":[ranked[0]]}
    return out


def inventory(partitions,mode):
    need(mode in ("smoke","calibration","validation"),"split mode")
    return [(life,arm,cycle) for s,v in sorted(partitions.items())
            for life in v[mode] for arm in ARMS for cycle in ((12,) if mode=="smoke" else CUTS)]


def describe(values):
    if not values:
        return None
    v=sorted(values)
    rank=lambda q:v[max(0,math.ceil(q*len(v))-1)]
    return {"n":len(v),"min":v[0],"median":statistics.median(v),
            "mean":statistics.mean(v),"p95":rank(.95),"p99":rank(.99),"max":v[-1]}


def point(row):
    r=row["measurement"]
    return r["report"]["full_work"],r["warm_cpu_median_ns"]


def fit(rows):
    """Constrained two-parameter descriptive fit, calibration only.

    The multiplier is the observed calibration maximum ratio, not a
    confidence bound. Validation cannot alter these parameters.
    """
    need(len(rows)==800 and all(r["split"]=="calibration" and
         r["status"]=="COMPLETE" and r.get("clock_quality",{}).get("valid") is True
         for r in rows),"complete clock-valid calibration required")
    x,y=zip(*(point(r) for r in rows))
    need(all(v>0 for v in x+y),"positive observations")
    mx,my=statistics.mean(x),statistics.mean(y)
    var=sum((v-mx)**2 for v in x)
    slope=max(0,sum((v-mx)*(w-my) for v,w in zip(x,y))/var) if var else 0
    intercept=my-slope*mx
    if intercept<0:
        intercept=0.0
        slope=sum(v*w for v,w in zip(x,y))/sum(v*v for v in x)
    pred=[intercept+slope*v for v in x]
    need(all(v>0 for v in pred),"positive prediction")
    ratio=max(w/v for v,w in zip(pred,y))
    return {"profile":"E28-affine-cpu-calibration-v1","intercept_ns":intercept,
            "slope_ns_per_modeled_unit":slope,"calibration_max_ratio":max(1.0,ratio),
            "calibration_rows":800,"validated":False,"physical_budget_approved":False}


def evaluate(rows,model):
    need(model["profile"]=="E28-affine-cpu-calibration-v1" and
         model["calibration_rows"]==800 and model["validated"] is False and
         model["physical_budget_approved"] is False,"frozen fit profile")
    a,b,k=(model[q] for q in ("intercept_ns","slope_ns_per_modeled_unit","calibration_max_ratio"))
    need(all(type(v) in (float,int) and math.isfinite(v) for v in (a,b,k)) and
         a>=0 and b>=0 and k>=1 and (a>0 or b>0),"frozen fit domain")
    def group(rs):
        errors=[]; ratios=[]; misses=0
        for r in rs:
            x,y=point(r)
            pred=a+b*x
            need(pred>0,"positive prediction")
            errors.append(abs(y-pred)/y)
            ratios.append(y/pred)
            misses+=int(y>k*pred)
        return {"rows":len(rs),"absolute_relative_error":describe(errors),
                "actual_over_predicted":describe(ratios),"above_calibration_envelope":misses}
    need(bool(rows) and all(r["status"]=="COMPLETE" for r in rows),"complete measurement rows")
    return {"total":group(rows),"by_arm":{a:group([r for r in rows if r["arm"]==a]) for a in ARMS},
            "by_stratum":{s:group([r for r in rows if r["stratum"]==s])
                          for s in sorted({r["stratum"] for r in rows})},
            "statistical_coverage_certified":False,"physical_equivalence":False}
