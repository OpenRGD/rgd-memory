"""Owned-envelope behavior and exact reference checks."""
import copy
import json
from pathlib import Path
import unittest
from rgd_memory.research import mem_chr_01d5b4c4e1 as ref
from rgd_memory.research import mem_chr_01d5b4c4e21 as new
from rgd_memory.research import mem_chr_01d5b4c4e21_audit as audit
from rgd_memory.research import mem_chr_01d5b4c4e21_meter as meter
from rgd_memory.research.mem_chr_01d5b4c4e2_meter import activate
from rgd_memory.research.mem_chr_01d5b3_ipc import wire
from test_mem_chr_01d5b4c4e1 import HEADER,packets

SPEC=audit.load_spec(Path(__file__).resolve().parents[1])


class EnvelopeTests(unittest.TestCase):
    def check(self,r,prior,reference,phases):
        audit.verify(r,prior,phases,SPEC)
        if r.status=="READY":
            self.assertEqual(r.state,reference.state)
            self.assertEqual(r.receipt["plan_sha256"],reference.receipt["plan_sha256"])
        else:
            self.assertIn(r.reason,("WORK_BUDGET","SCRATCH_BUDGET"))
        return r

    def test_tariffs_no_discount(self):
        self.assertEqual(meter.MODEL,SPEC["model"])

    def test_type_strict_equality(self):
        m=meter.EnvelopeMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            self.assertFalse(meter.exact([True], [1]))
            self.assertFalse(meter.exact({"x":False},{"x":0}))
            self.assertTrue(meter.exact({"x":[1,"s"]},{"x":[1,"s"]}))
        row=m.end()
        self.assertGreater(row["model"]["e21.compare"]["accepted_calls"],0)

    def test_framing_is_exact(self):
        m=meter.EnvelopeMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            self.assertEqual(meter.array((b'"UP1"',b'[1,2]'),4096),b'["UP1",[1,2]]')
        self.assertEqual(m.end()["model"]["e21.compose"]["accepted_calls"],1)

    def test_initial_and_first_operational_all_arms(self):
        for arm in ("M0","M1","M2","M3","M4"):
            old=ref.initialize(arm,wire(HEADER))
            r=self.check(new.initialize(arm,wire(HEADER)),None,old,ref.PHASES_INIT)
            self.assertEqual(r.status,"READY",r.reason)
            p=wire(packets()[0])
            nxt=self.check(new.step(r.state,p),r.state,ref.step(old.state,p),ref.PHASES_STEP)
            self.assertEqual(nxt.status,"READY",nxt.reason)

    def test_reference_prefixes_all_arms(self):
        for arm in ("M0","M1","M2","M3","M4"):
            prior=ref.initialize(arm,wire(HEADER)).state
            for p in packets():
                old=ref.step(prior,wire(p))
                self.check(new.step(prior,wire(p)),prior,old,ref.PHASES_STEP)
                prior=old.state

    def test_review_admission_reaches_gate(self):
        for arm in ("M2","M4"):
            prior=ref.initialize(arm,wire(HEADER)).state
            for p in packets()[:3]:
                prior=ref.step(prior,wire(p)).state
            p=wire(packets()[3])
            r=self.check(new.step(prior,p),prior,ref.step(prior,p),ref.PHASES_STEP)
            if r.status=="READY":
                self.assertGreater(r.receipt["qualified_candidates"],0)
                self.assertEqual(r.receipt["candidate_selected_l1"],8 if arm=="M2" else 0)
                _,_,s,b=ref.unpack(r.state)
                self.assertEqual(s["last_review_cycle"],4)
                self.assertFalse(b[0][2])
            else:
                self.assertEqual(r.reason,"WORK_BUDGET")

    def test_invalid_prior_not_qualified(self):
        r=ref.initialize("M2",wire(HEADER))
        obj=json.loads(r.state)
        for raw in (r.state+b" ",wire(obj[1]),wire(["OTHER",obj[1]])):
            h=new.step(raw,wire(packets()[0]))
            audit.verify(h,raw,ref.PHASES_STEP,SPEC)
            self.assertEqual(h.status,"HOLD")
            self.assertIsNone(h.state)

    def test_reject_forged_fence_and_rotation(self):
        prior=ref.initialize("M4",wire(HEADER)).state
        for p in packets()[:4]:
            prior=ref.step(prior,wire(p)).state
        for mutation in ("fence","rotation"):
            obj=json.loads(prior)
            if mutation=="fence":
                obj[1][1][1][5]=0
            else:
                obj[1][1][2][0][2]=True
            r=new.step(wire(obj),wire(packets()[4]))
            self.assertEqual(r.status,"HOLD")
            self.assertIsNone(r.state)

    def test_replay_future_and_foreign(self):
        prior=ref.initialize("M2",wire(HEADER)).state
        p=packets()[0]
        for q in (packets()[1],{**p,"cycle":True},{**p,"scope":"foreign"},{**p,"future":[] }):
            r=new.step(prior,wire(q))
            self.assertEqual(r.status,"HOLD")
            self.assertIsNone(r.state)

    def test_atomic_denied_work_and_retry(self):
        prior=ref.initialize("M2",wire(HEADER)).state
        p=wire(packets()[0])
        bad=new.step(prior,p,work_limit=1)
        audit.verify(bad,prior,ref.PHASES_STEP,SPEC)
        self.assertEqual(bad.reason,"WORK_BUDGET")
        self.assertIsNone(bad.state)
        self.assertEqual(new.step(prior,p),new.step(prior,p))

    def test_generation_tamper(self):
        r=new.initialize("M2",wire(HEADER))
        self.assertEqual(r.status,"READY",r.reason)
        bad=copy.deepcopy(r)
        event=next(e for p in bad.receipt["phases"] for e in p["envelope_events"]
                   if e["kind"]=="PLAN_BOUND")
        event["generation"]=1
        with self.assertRaises(ValueError):
            audit.verify(bad,None,ref.PHASES_INIT,SPEC)

    def test_ownership_tamper(self):
        r=new.initialize("M2",wire(HEADER))
        bad=copy.deepcopy(r)
        event=next(e for p in bad.receipt["phases"] for e in p["envelope_events"]
                   if e["kind"]=="OWN")
        event["bytes"]=16385
        with self.assertRaises(ValueError):
            audit.verify(bad,None,ref.PHASES_INIT,SPEC)

    def test_capacity_atomic(self):
        prior=ref.initialize("M2",wire(HEADER)).state
        p=wire(packets()[0])
        r=new.step(prior,p,capacity=len(prior))
        self.assertEqual(r.status,"HOLD")
        self.assertIsNone(r.state)
        audit.verify(r,prior,ref.PHASES_STEP,SPEC)
