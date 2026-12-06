"""Immutable descriptors, pure digest reuse and fresh qualification."""
import copy
import hashlib
from pathlib import Path
import unittest
from rgd_memory.research import mem_chr_01d5b4c4e1 as ref
from rgd_memory.research import mem_chr_01d5b4c4e22 as new
from rgd_memory.research import mem_chr_01d5b4c4e22_audit as audit
from rgd_memory.research import mem_chr_01d5b4c4e22_meter as meter
from rgd_memory.research import mem_chr_01d5b4c4e22_lessons as lesson
from rgd_memory.research.mem_chr_01d5b4c4e2_meter import activate
from rgd_memory.research.mem_chr_01d5b3_ipc import wire
from test_mem_chr_01d5b4c4e1 import HEADER,packets

SPEC=audit.load_spec(Path(__file__).resolve().parents[1])


def reflective():
    prior=ref.initialize("M2",wire(HEADER)).state
    for p in packets()[:4]:
        prior=ref.step(prior,wire(p)).state
    stats,_,s,b=ref.unpack(prior)
    return s,b,stats


class LessonReuseTests(unittest.TestCase):
    def test_schedule_no_discounts(self):
        self.assertEqual(meter.MODEL,SPEC["model"])

    def test_fresh_scope_and_exact_commitment_reuse(self):
        s,b,_=reflective()
        m=meter.LessonMeter(4096,100000)
        m.begin("PRIOR")
        c=lesson.Catalog()
        with activate(m):
            c.validate(s,b,prior=True)
            v=lesson.ResolvedView(s,c)
            r=b[0][3][0]
            self.assertEqual(v.status(b[0],r),"LOCAL_MATCH")
        m.end()
        m.begin("LESSON")
        with activate(m):
            later={**s,"cycle":s["cycle"]+1}
            self.assertEqual(lesson.ResolvedView(later,c).status(b[0],r),"LOCAL_MATCH")
            # Must qualify before using a cached digest.
            d=c.get(later,b[0][0],r[0])
            denied={**later,"eligible_refs":[x for x in later["eligible_refs"] if x!=d.refs[0]]}
            self.assertEqual(lesson.ResolvedView(denied,c).status(b[0],r),"DENIED")
            cold=copy.deepcopy(later)
            cold["slots"][d.refs[0]]["tier"]="COLD"
            self.assertEqual(lesson.ResolvedView(cold,c).status(b[0],r),"UNAVAILABLE")
            changed=copy.deepcopy(later)
            t=next(t for t in changed["traces"] if t["episode"]==d.episodes[0])
            t["recorded_reason"]=None if t["recorded_reason"] else "SCHEDULED_TASK"
            self.assertEqual(lesson.ResolvedView(changed,c).status(b[0],r),"CONFLICT")
            hist={**later,"cycle":7,"scope":s["life"]+"-r2"}
            self.assertEqual(lesson.ResolvedView(hist,c).status(b[0],r),"HISTORICAL")
        events=m.end()["lesson_events"]
        self.assertEqual(sum(e["kind"]=="DIGEST_HIT" for e in events),1)
        self.assertEqual(sum(e["kind"]=="DIGEST_COMPUTE" for e in events),1)

    def test_retirement_sticky(self):
        s,b,_=reflective()
        m=meter.LessonMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            c=lesson.Catalog()
            c.validate(s,b,prior=True)
            r=[*b[0][3][0][:5],["REVOKED",4]]
            self.assertEqual(lesson.ResolvedView(s,c).status(b[0],r),"REVOKED")
        self.assertFalse(any(e["kind"].startswith("DIGEST_") for e in m.end()["lesson_events"]))

    def test_metadata_immutable_and_type_strict(self):
        s,b,_=reflective()
        m=meter.LessonMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            c=lesson.Catalog()
            c.validate(s,b,prior=True)
            c.validate(s,b,prior=False)
            bad=copy.deepcopy(b)
            bad[0][3][0][2][0]=True
            with self.assertRaises(ValueError):
                c.validate(s,bad,prior=False)
            bad=copy.deepcopy(b)
            bad[0][3][0][4]="0"*64
            with self.assertRaises(ValueError):
                c.validate(s,bad,prior=False)
        m.end()

    def test_fixed_lesson_and_plan_bytes(self):
        s,b,stats=reflective()
        plan=ref.nc.plan(stats)
        raw=ref.mc.wire(plan)
        m=meter.LessonMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            c=lesson.Catalog()
            c.validate(s,b,prior=True)
            self.assertEqual(lesson.batch_bytes(s,b,c),ref.mc.wire(b))
            self.assertEqual(lesson.plan_artifact(plan,s,c),
                             {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()})
        m.end()

    def test_reference_prefixes_and_real_steps(self):
        for arm in ("M0","M1","M2","M3","M4"):
            r=new.initialize(arm,wire(HEADER))
            old=ref.initialize(arm,wire(HEADER))
            self.assertEqual(r.status,"READY",r.reason)
            audit.verify(r,None,ref.PHASES_INIT,SPEC)
            self.assertEqual(r.state,old.state)
            prior=old.state
            for p in packets():
                nxt=new.step(prior,wire(p))
                expected=ref.step(prior,wire(p))
                audit.verify(nxt,prior,ref.PHASES_STEP,SPEC)
                if nxt.status=="READY":
                    self.assertEqual(nxt.state,expected.state)
                    self.assertEqual(nxt.receipt["plan_sha256"],expected.receipt["plan_sha256"])
                else:
                    self.assertIn(nxt.reason,("WORK_BUDGET","SCRATCH_BUDGET"))
                prior=expected.state

    def test_work_denial_no_state(self):
        r=ref.initialize("M2",wire(HEADER))
        bad=new.step(r.state,wire(packets()[0]),work_limit=1)
        audit.verify(bad,r.state,ref.PHASES_STEP,SPEC)
        self.assertEqual(bad.reason,"WORK_BUDGET")
        self.assertIsNone(bad.state)

    def test_no_catalog_across_transitions(self):
        s,b,_=reflective()
        m=meter.LessonMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            r=b[0][3][0]
            for _ in range(2):
                c=lesson.Catalog()
                c.validate(s,b,prior=True)
                self.assertEqual(lesson.ResolvedView(s,c).status(b[0],r),"LOCAL_MATCH")
        events=m.end()["lesson_events"]
        self.assertEqual(sum(e["kind"]=="DIGEST_COMPUTE" for e in events),2)
        self.assertFalse(any(e["kind"]=="DIGEST_HIT" for e in events))


    def test_missing_historical_or_retired_commitment_rejected(self):
        import json
        prior=ref.initialize("M2",wire(HEADER)).state
        for p in packets()[:7]:
            prior=ref.step(prior,wire(p)).state
        for retired in (None,["REVOKED",4]):
            obj=json.loads(prior)
            row=obj[1][1][2][0][3][0]
            row[4]=None
            row[5]=retired
            r=new.step(wire(obj),wire(packets()[7]))
            self.assertEqual(r.status,"HOLD")
            self.assertIsNone(r.state)

    def test_fixed_support_row_bytes(self):
        s,b,_=reflective()
        m=meter.LessonMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            for key,row in s["slots"].items():
                self.assertEqual(lesson._row_bytes("slot",key,row),
                                 ref.mc.wire([key,row]))
            for row in s["traces"]:
                self.assertEqual(lesson._row_bytes("trace",row["episode"],row),
                                 ref.mc.wire(row))
        m.end()

    def test_changed_slot_fragment_not_reused(self):
        s,b,_=reflective()
        m=meter.LessonMeter(4096,100000)
        m.begin("PRIOR")
        c=lesson.Catalog()
        with activate(m):
            c.validate(s,b,prior=True)
            d=c.get(s,b[0][0],b[0][3][0][0])
            k=d.refs[0]
            v=lesson.ResolvedView(s,c)
            raw=v._fragment("slot",k,s["slots"][k],d)
        m.end()
        m.begin("LESSON")
        with activate(m):
            t={**s,"cycle":5}
            view=lesson.ResolvedView(t,c)
            self.assertEqual(view._fragment("slot",k,dict(s["slots"][k]),d),raw)
            # A fresh view of changed content must not get old bytes.
            changed={**s["slots"][k],"tier":"COLD"}
            self.assertNotEqual(lesson.ResolvedView(t,c)._fragment("slot",k,changed,d),raw)
        events=m.end()["lesson_events"]
        self.assertEqual(sum(e["kind"]=="FRAGMENT_HIT" for e in events),1)
