"""Fused context, review and canonical output conformance."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
from rgd_memory.research import mem_chr_01d5b4c4e1 as ref
from rgd_memory.research import mem_chr_01d5b4c4e24 as new
from rgd_memory.research import mem_chr_01d5b4c4e24_fusion as fusion
from rgd_memory.research import mem_chr_01d5b4c4e24_meter as meter
from rgd_memory.research import mem_chr_01d5b4c4e24_audit as audit
from rgd_memory.research.mem_chr_01d5b4c4e2_meter import activate
from rgd_memory.research.mem_chr_01d5b3_ipc import wire
from test_mem_chr_01d5b4c4e1 import HEADER,packets

SPEC=audit.load_spec(Path(__file__).resolve().parents[1])


def prior_at(arm,cut):
    r=ref.initialize(arm,wire(HEADER))
    for p in packets()[:cut]:
        r=ref.step(r.state,wire(p))
    return r.state


class FusionTests(unittest.TestCase):
    def test_tariffs_no_discount(self):
        self.assertEqual(meter.MODEL,SPEC["model"])

    def test_direct_context_exact(self):
        for arm in ("M0","M1","M2","M3","M4"):
            for cut in (0,1,6,7,12):
                raw=prior_at(arm,cut)
                _,_,s,_=ref.unpack(raw)
                packed=json.loads(raw)[1][1][1]
                m=meter.FusionMeter(4096,100000)
                m.begin("TEST")
                with activate(m):
                    a=fusion.Aliases()
                    self.assertEqual(fusion.decode_context(packed,a),s)
                    self.assertEqual(fusion.project_context(s,a),packed)
                    self.assertEqual(fusion.canonical(packed,4096),ref.mc.wire(packed))
                m.end()

    def test_alias_exact_domain(self):
        m=meter.FusionMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            a=fusion.Aliases()
            life=HEADER["life"]
            r=a.ref(life,life+"-r1",1,1)
            self.assertEqual(a.code(life,life+"-r1",r,1),1)
            self.assertNotEqual(a.ref(life,life+"-r2",1,7),r)
            with self.assertRaises(ValueError):
                a.ref(life,life+"-r1",True,1)
            with self.assertRaises(ValueError):
                a.code(life,life+"-r2",r,7)
        m.end()

    def test_reject_noncanonical_slot_order_and_boolean(self):
        raw=prior_at("M2",4)
        original=json.loads(raw)
        for change in ("order","bool","tier","review"):
            obj=copy.deepcopy(original)
            p=obj[1][1][1]
            if change=="order":
                p[7].reverse()
            elif change=="bool":
                p[7][0][0]=True
            elif change=="tier":
                p[7][0][1]=False
            else:
                p[-1]=[]
            r=new.step(wire(obj),wire(packets()[4]))
            self.assertEqual(r.status,"HOLD")
            self.assertIsNone(r.state)

    def test_canonical_grammar_exact(self):
        values=[None,True,False,0,100,["MC1","x",1,False,None],{"z":[1,2],"a":{"b":False}}]
        m=meter.FusionMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            for v in values:
                self.assertEqual(fusion.canonical(v,16384,objects=True),ref.mc.wire(v))
            for bad in (101,"a b",1.25):
                with self.assertRaises(ValueError):
                    fusion.canonical(bad,16384)
        m.end()

    def test_plan_canonical_exact(self):
        raw=prior_at("M2",4)
        stats,_,_,_=ref.unpack(raw)
        plan=ref.nc.plan(stats)
        m=meter.FusionMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            self.assertEqual(fusion.canonical(plan,16384,objects=True),ref.mc.wire(plan))
        m.end()

    def test_public_fixture_prefixes(self):
        for arm in ("M0","M1","M2","M3","M4"):
            old=ref.initialize(arm,wire(HEADER))
            result=new.initialize(arm,wire(HEADER))
            audit.verify(result,None,ref.PHASES_INIT,SPEC)
            self.assertEqual(result.status,"READY",result.reason)
            self.assertEqual(result.state,old.state)
            prior=old.state
            for p in packets():
                packet=wire(p)
                old=ref.step(prior,packet)
                r=new.step(prior,packet)
                audit.verify(r,prior,ref.PHASES_STEP,SPEC)
                if r.status=="READY":
                    self.assertEqual(r.state,old.state)
                    self.assertEqual(r.receipt["plan_sha256"],old.receipt["plan_sha256"])
                else:
                    self.assertIn(r.reason,("WORK_BUDGET","SCRATCH_BUDGET"))
                prior=old.state

    def test_atomic_work_limit(self):
        prior=prior_at("M2",3)
        r=new.step(prior,wire(packets()[3]),work_limit=1)
        self.assertEqual(r.status,"HOLD")
        self.assertIsNone(r.state)
        audit.verify(r,prior,ref.PHASES_STEP,SPEC)

    def test_replay_and_scope_fence(self):
        prior=prior_at("M2",4)
        for p in (packets()[3],{**packets()[4],"scope":"foreign"}):
            self.assertEqual(new.step(prior,wire(p)).status,"HOLD")
        obj=json.loads(prior)
        obj[1][1][2][0][3][0][4]=None
        self.assertEqual(new.step(wire(obj),wire(packets()[4])).status,"HOLD")

    def test_fusion_receipt_tampering(self):
        r=new.initialize("M3",wire(HEADER))
        self.assertEqual(r.status,"READY",r.reason)
        bad=copy.deepcopy(r)
        event=next(e for p in bad.receipt["phases"] for e in p["fusion_events"])
        event["kind"]="FORGED"
        with self.assertRaises(ValueError):
            audit.verify(bad,None,ref.PHASES_INIT,SPEC)

    def test_no_operational_budget_uplift(self):
        with self.assertRaises(ValueError):
            new.step(prior_at("M2",3),wire(packets()[3]),work_limit=100001)


    def test_exact_prior_slice_inventory_and_retirement(self):
        from rgd_memory.research.mem_chr_01d5b4c4e24_slices import parse_with_spans,PriorSlices
        raw=prior_at("M2",11)
        _,_,s,batches=ref.unpack(raw)
        m=meter.FusionMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            tree,spans=parse_with_spans(raw,16384)
            self.assertEqual(tree,json.loads(raw))
            c=PriorSlices()
            c.bind(raw,batches,spans,11)
            t={**s,"cycle":12}
            self.assertEqual(b"".join(c.parts(t,batches)),ref.mc.wire(batches))
            changed=copy.deepcopy(batches)
            changed[0][3][0][5]=["REVOKED",12]
            self.assertEqual(b"".join(c.parts(t,changed)),ref.mc.wire(changed))
        ev=m.end()["fusion_events"]
        self.assertTrue(any(x["kind"]=="BATCH_SLICE" for x in ev))

    def test_fixed_plan_stream_exact(self):
        from rgd_memory.research.mem_chr_01d5b4c4e24_slices import plan_artifact
        from rgd_memory.research.mem_chr_01d5b4c4e22_lessons import Catalog
        for arm in ("M2","M3","M4"):
            raw=prior_at(arm,12)
            stats,_,s,batches=ref.unpack(raw)
            plan=ref.nc.plan(stats)
            expected=ref.mc.wire(plan)
            m=meter.FusionMeter(4096,100000)
            m.begin("TEST")
            with activate(m):
                c=Catalog()
                c.validate(s,batches,prior=True)
                self.assertEqual(plan_artifact(plan,s,c),
                    {"bytes":len(expected),"sha256":hashlib.sha256(expected).hexdigest()})
            m.end()

    def test_span_lexer_rejects_noncanonical(self):
        from rgd_memory.research.mem_chr_01d5b4c4e24_slices import parse_with_spans
        m=meter.FusionMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            for bad in (b'[01]',b'[ 1]',b'["\\u0061"]',b'[{}]',b'[1.0]',b'[1,]',b'[1] '):
                with self.assertRaises(ValueError):
                    parse_with_spans(bad,4096)
        m.end()


    def test_support_recipe_canonical_and_commitment(self):
        from rgd_memory.research.mem_chr_01d5b4c4e24_recipes import TokenPool,FusedSupportView
        from rgd_memory.research.mem_chr_01d5b4c4e22_lessons import Catalog
        raw=prior_at("M2",4)
        _,_,s,batches=ref.unpack(raw)
        m=meter.FusionMeter(4096,100000)
        m.begin("PRIOR")
        with activate(m):
            c=Catalog()
            c.validate(s,batches,prior=True)
            v=FusedSupportView(s,c,TokenPool())
            for key,row in s["slots"].items():
                self.assertEqual(b"".join(v.record("slot",key,row)),ref.mc.wire([key,row]))
            for row in s["traces"]:
                self.assertEqual(b"".join(v.record("trace",row["episode"],row)),ref.mc.wire(row))
            for b in batches:
                for r in b[3]:
                    self.assertEqual(v.status(b,r),"LOCAL_MATCH")
        m.end()

    def test_support_recipe_changed_content(self):
        from rgd_memory.research.mem_chr_01d5b4c4e24_recipes import TokenPool,FusedSupportView
        from rgd_memory.research.mem_chr_01d5b4c4e22_lessons import Catalog
        raw=prior_at("M2",4)
        _,_,s,batches=ref.unpack(raw)
        m=meter.FusionMeter(4096,100000)
        m.begin("PRIOR")
        with activate(m):
            c=Catalog()
            c.validate(s,batches,prior=True)
            pool=TokenPool()
            d=c.get(s,batches[0][0],batches[0][3][0][0])
            self.assertEqual(FusedSupportView(s,c,pool).support_descriptor(d),d.commitment)
        m.end()
        m.begin("LESSON")
        with activate(m):
            changed=copy.deepcopy(s)
            changed["cycle"]=5
            t=next(t for t in changed["traces"] if t["episode"]==d.episodes[0])
            t["recorded_reason"]=None if t["recorded_reason"] else "SCHEDULED_TASK"
            self.assertEqual(FusedSupportView(changed,c,pool).status(batches[0],batches[0][3][0]),"CONFLICT")
        m.end()

    def test_batched_lexical_integer_bound(self):
        from rgd_memory.research.mem_chr_01d5b4c4e24_slices import parse_with_spans
        m=meter.FusionMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            self.assertEqual(parse_with_spans(wire([0,True,False,None]),4096)[0],
                             [0,True,False,None])
            for bad in (b'[01]',b'[1 2]',b'[1e2]',b'[-1]',
                        b'["'+b'a'*257+b'"]',b'['+str(1<<256).encode()+b']',
                        b'['*25+b']'*25,b'[1][2]'):
                with self.assertRaises(ValueError):
                    parse_with_spans(bad,4096)
        m.end()
