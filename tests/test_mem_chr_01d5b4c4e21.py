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


    def test_array_lexical_canonicality(self):
        from rgd_memory.research.mem_chr_01d5b4c4e21_fragments import parse_array
        m=meter.EnvelopeMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            valid=b'["UP1",[1,true,false,null,"abc-01",""]]'
            self.assertEqual(parse_array(valid,4096),json.loads(valid))
            for bad in (b'[01]',b'[ 1]',b'["\\u0061"]',b'[{}]',b'[1.0]',
                        b'[-1]',b'[1,]',b'[1] ',b'[1e0]'):
                with self.assertRaises(ValueError):
                    parse_array(bad,4096)
        m.end()

    def test_stream_support_digest_exact(self):
        from rgd_memory.research.mem_chr_01d5b4c4e21_fragments import SupportView
        prior=ref.initialize("M2",wire(HEADER)).state
        for p in packets()[:4]:
            prior=ref.step(prior,wire(p)).state
        _,_,s,batches=ref.unpack(prior)
        m=meter.EnvelopeMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            view=SupportView(s)
            for b in batches:
                for r in b[3]:
                    q,w,codes,ordinals,h,_=r
                    self.assertEqual(view.support(b[0],q,w,codes,ordinals),h)
                    self.assertEqual(view.status(b,r),"LOCAL_MATCH")
        row=m.end()
        self.assertTrue(row["stream_events"])

    def test_splice_qualified_compact_exact(self):
        from rgd_memory.research.mem_chr_01d5b4c4e21_fragments import splice_review
        prior=ref.initialize("M2",wire(HEADER)).state
        for p in packets()[:3]:
            prior=ref.step(prior,wire(p)).state
        _,_,s,_=ref.unpack(prior)
        raw=ref.mc.encode(ref.mc.wire(s))
        packed=json.loads(raw)
        m=meter.EnvelopeMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            patched=splice_review(raw,0,4,b"null")
            packed[5]=4
            self.assertEqual(patched,wire(packed))
            with self.assertRaises(ValueError):
                splice_review(raw,1,4,b"null")
        m.end()

    def test_plan_stream_exact(self):
        from rgd_memory.research.mem_chr_01d5b4c4e21_fragments import plan_artifact
        import hashlib
        r=ref.initialize("M2",wire(HEADER))
        stats,_,_,_=ref.unpack(r.state)
        plan=ref.nc.plan(stats)
        raw=ref.mc.wire(plan)
        m=meter.EnvelopeMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            self.assertEqual(plan_artifact(plan),{"bytes":len(raw),
                             "sha256":hashlib.sha256(raw).hexdigest()})
        m.end()

    def test_direct_inverse_rejects_changed_omitted_fields(self):
        _,_,s,_=ref.unpack(ref.initialize("M2",wire(HEADER)).state)
        packed=ref.mc.pack(s)
        m=meter.EnvelopeMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            new._inverse_constructed(s,packed)
            bad={**s,"revision":True}
            with self.assertRaises(ValueError):
                new._inverse_constructed(bad,packed)
        m.end()


    def test_finite_canonical_emission_exact(self):
        from rgd_memory.research.mem_chr_01d5b4c4e21_canon import canonical
        m=meter.EnvelopeMeter(4096,100000)
        m.begin("TEST")
        value={"life":"l"+"1"*32,"rows":[None,True,False,0,1,100,101,
                   ["MC1","x","abc-123"],{"width":1,"tier":"HOT"}]}
        with activate(m):
            self.assertEqual(canonical(value),ref.mc.wire(value))
            self.assertEqual(canonical(value),ref.mc.wire(value))
            with self.assertRaises(ValueError):
                canonical("non canonical token")
        row=m.end()
        self.assertTrue(any(x["kind"]=="HIT" for x in row["atom_events"]))
        self.assertLessEqual(row["atom_bytes_after"],4096)

    def test_changed_fragment_cannot_reuse_old_bytes(self):
        from rgd_memory.research.mem_chr_01d5b4c4e21_fragments import SupportView
        prior=ref.initialize("M2",wire(HEADER)).state
        prior=ref.step(prior,wire(packets()[0])).state
        _,_,s,_=ref.unpack(prior)
        k=next(iter(s["slots"]))
        row=s["slots"][k]
        m=meter.EnvelopeMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            v=SupportView(s)
            first=v.fragment("slot",k,[k,row])
            later=SupportView({**s,"cycle":s["cycle"]+1})
            self.assertEqual(later.fragment("slot",k,[k,dict(row)]),first)
            altered={**row,"tier":"COLD"}
            self.assertNotEqual(later.fragment("slot",k,[k,altered]),first)
        events=m.end()["fragment_events"]
        self.assertEqual([e["kind"] for e in events],["STORE","REUSE","STORE"])

    def test_deferred_layer_hashes_exact(self):
        import hashlib
        r=new.initialize("M3",wire(HEADER))
        self.assertEqual(r.status,"READY",r.reason)
        old=ref.initialize("M3",wire(HEADER))
        self.assertEqual(r.state,old.state)
        stats,lesson,_,_=ref.unpack(r.state)
        layers={k:v for p in r.receipt["phases"] for k,v in p["artifacts"].items()}
        self.assertEqual(layers["SC1"],{"bytes":len(stats),"sha256":hashlib.sha256(stats).hexdigest()})
        self.assertEqual(layers["ML1"],{"bytes":len(lesson),"sha256":hashlib.sha256(lesson).hexdigest()})
