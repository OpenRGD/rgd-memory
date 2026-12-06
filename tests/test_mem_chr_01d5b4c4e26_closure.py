"""Canonical borrowed token spans, fixed plan and full operational references."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
from rgd_memory.research import mem_chr_01d5b4c4e1 as ref
from rgd_memory.research import mem_chr_01d5b4c4e26_closure as new
from rgd_memory.research import mem_chr_01d5b4c4e26_closure_reuse as reuse
from rgd_memory.research import mem_chr_01d5b4c4e26_closure_plan as plan
from rgd_memory.research import mem_chr_01d5b4c4e26_closure_meter as meter
from rgd_memory.research import mem_chr_01d5b4c4e26_closure_audit as audit
from rgd_memory.research.mem_chr_01d5b4c4e24_fusion import Aliases
from rgd_memory.research.mem_chr_01d5b4c4e2_meter import activate
from rgd_memory.research.mem_chr_01d5b3_ipc import wire
from test_mem_chr_01d5b4c4e1 import HEADER,packets
SPEC=audit.load_spec(Path(__file__).resolve().parents[1])

def prior(arm,cut):
    r=ref.initialize(arm,wire(HEADER))
    for p in packets()[:cut]:
        r=ref.step(r.state,wire(p))
    return r.state

class NineClosureTests(unittest.TestCase):
    def test_tariff_pin(self):
        self.assertEqual(meter.MODEL,SPEC["model"])

    def test_borrowed_exact_canonical_tokens(self):
        raw=prior("M2",11)
        _,_,s,b=ref.unpack(raw)
        m=meter.NineMeter(4096,100000)
        m.begin("PRIOR")
        with activate(m):
            _,spans=reuse.canonical_input(raw,16384,depth=24,arrays_only=True,spans=True)
            c=reuse.BorrowedCatalog(Aliases())
            c.borrow(raw,b,spans,11)
            c.validate(s,b,prior=True)
            for v,view in c.borrowed.items():
                self.assertEqual(bytes(view),wire(v))
                self.assertIs(view.obj,raw)
                self.assertTrue(view.readonly)
        m.end()

    def test_native_integer_minimal_grammar(self):
        m=meter.NineMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            for bad in (b'{"a":-0}',b'{"a":-1}',b'{"a":1.0}',b'{"a": 1}',
                        b'{"a":1,"a":1}',b'{"b":1,"a":1}',b'{"a":"\\u0078"}',
                        b'{"a":'+str(1<<256).encode()+b'}'):
                with self.assertRaises(ValueError):
                    reuse.canonical_input(bad,4096,depth=8)
        m.end()

    def test_plan_exact(self):
        for arm in ("M2","M3","M4"):
            raw=prior(arm,12)
            stats,_,s,b=ref.unpack(raw)
            expected=ref.nc.plan(stats)
            data=ref.mc.wire(expected)
            m=meter.NineMeter(4096,100000)
            m.begin("PRIOR")
            with activate(m):
                _,spans=reuse.canonical_input(raw,16384,depth=24,arrays_only=True,spans=True)
                c=reuse.BorrowedCatalog(Aliases())
                c.borrow(raw,b,spans,12)
                c.validate(s,b,prior=True)
                self.assertEqual(plan.plan_artifact(expected,s,c),
                                 {"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()})
            m.end()

    def test_reference_matrix_fixture(self):
        for arm in ("M0","M1","M2","M3","M4"):
            expected=ref.initialize(arm,wire(HEADER))
            actual=new.initialize(arm,wire(HEADER))
            audit.verify(actual,None,ref.PHASES_INIT,SPEC)
            self.assertEqual(actual.state,expected.state)
            prev=expected.state
            for p in packets():
                expected=ref.step(prev,wire(p))
                actual=new.step(prev,wire(p))
                audit.verify(actual,prev,ref.PHASES_STEP,SPEC)
                if actual.status=="READY":
                    self.assertEqual(actual.state,expected.state)
                    self.assertEqual(actual.receipt["plan_sha256"],expected.receipt["plan_sha256"])
                else:
                    self.assertIn(actual.reason,("WORK_BUDGET","SCRATCH_BUDGET"))
                prev=expected.state

    def test_limit_no_state(self):
        raw=prior("M2",11)
        r=new.step(raw,wire(packets()[11]),work_limit=1)
        self.assertEqual(r.status,"HOLD")
        self.assertIsNone(r.state)
        audit.verify(r,raw,ref.PHASES_STEP,SPEC)
        with self.assertRaises(ValueError):
            new.step(raw,wire(packets()[11]),work_limit=100001)


    def test_owned_projection_exact_and_no_mutable_alias(self):
        from rgd_memory.research.mem_chr_01d5b4c4e26_closure_owned import ContextWitness,OwnedAliases,direct_array
        from rgd_memory.research.mem_chr_01d5b4c4e24_fusion import decode_context,project_context
        from rgd_memory.research import mem_chr_01d5b4c4e2_legacy as old
        raw=prior("M2",11)
        compact=json.loads(raw)[1][1][1]
        m=meter.NineMeter(4096,100000)
        m.begin("INGEST")
        with activate(m):
            a=OwnedAliases()
            s=decode_context(compact,a)
            witness=ContextWitness()
            witness.bind(s,compact)
            p=packets()[11]
            eligible,_=old.validate_packet(s,p,m)
            t=old.ingest(s,p,eligible,m)
            projected=witness.project(t,a)
            self.assertEqual(projected,project_context(t,a))
            self.assertEqual(direct_array(projected,4096),ref.mc.wire(projected))
        m.end()

    def test_owned_support_record_changed_identity(self):
        from rgd_memory.research.mem_chr_01d5b4c4e26_closure_owned import OwnedSupportView
        from rgd_memory.research.mem_chr_01d5b4c4e25_closure_codec import support_record
        raw=prior("M2",4)
        _,_,s,b=ref.unpack(raw)
        m=meter.NineMeter(4096,100000)
        m.begin("PRIOR")
        with activate(m):
            c=reuse.BorrowedCatalog(Aliases())
            c.shared_records={}
            r,row=next(iter(s["slots"].items()))
            v=OwnedSupportView(s,c)
            h=v.fragment("slot",r,[r,row])
        m.end()
        m.begin("LESSON")
        with activate(m):
            t={**s,"cycle":5}
            self.assertIs(OwnedSupportView(t,c).fragment("slot",r,[r,row]),h)
            changed={**row,"tier":"COLD"}
            self.assertEqual(OwnedSupportView(t,c).fragment("slot",r,[r,changed]),
                             support_record("slot",r,changed))
            self.assertNotEqual(h,support_record("slot",r,changed))
        m.end()
