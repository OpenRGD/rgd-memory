"""Strict minimum-spelling input, fixed records, shared prefix and closure."""
import copy
import hashlib
import json
import unittest
from pathlib import Path
from rgd_memory.research import mem_chr_01d5b4c4e1 as ref
from rgd_memory.research import mem_chr_01d5b4c4e25_closure as new
from rgd_memory.research import mem_chr_01d5b4c4e25_closure_codec as codec
from rgd_memory.research import mem_chr_01d5b4c4e25_closure_meter as meter
from rgd_memory.research import mem_chr_01d5b4c4e25_closure_audit as audit
from rgd_memory.research.mem_chr_01d5b4c4e2_meter import activate
from rgd_memory.research.mem_chr_01d5b3_ipc import wire
from test_mem_chr_01d5b4c4e1 import HEADER,packets

SPEC=audit.load_spec(Path(__file__).resolve().parents[1])


class ClosureTests(unittest.TestCase):
    def test_tariff_pin(self):
        self.assertEqual(meter.MODEL,SPEC["model"])

    def test_canonical_input_matches_bytes(self):
        m=meter.ClosureMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            for value in (HEADER,packets()[0],{"a":[0,True,None,"x"],"z":2}):
                self.assertEqual(codec.canonical_input(wire(value),4096,depth=8)[0],value)
            for raw in (b'{"b":1,"a":2}',b'{"a":1,"a":2}',b'{"a": 1}',
                        b'{"a":"\\u0078"}',b'{"a":-0}',b'{"a":1.0}',
                        b'{"a":01}',b'{"a":"["}',b'{"a":NaN}',b'{}{}',
                        b'{"a":'+b'['*10+b'0'+b']'*10+b'}'):
                with self.assertRaises(ValueError):
                    codec.canonical_input(raw,4096,depth=8)
        m.end()

    def test_prior_spans_exact(self):
        r=ref.initialize("M2",wire(HEADER))
        for p in packets()[:11]:
            r=ref.step(r.state,wire(p))
        m=meter.ClosureMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            obj,spans=codec.canonical_input(r.state,16384,depth=24,arrays_only=True,spans=True)
            self.assertEqual(obj,json.loads(r.state))
            for path,(a,b) in spans.items():
                target=obj
                for i in path:
                    target=target[i]
                self.assertEqual(r.state[a:b],wire(target))
        m.end()

    def test_support_record_exact(self):
        r=ref.initialize("M2",wire(HEADER))
        for p in packets()[:4]:
            r=ref.step(r.state,wire(p))
        _,_,s,_=ref.unpack(r.state)
        m=meter.ClosureMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            for k,v in s["slots"].items():
                self.assertEqual(codec.support_record("slot",k,v),ref.mc.wire([k,v]))
            for v in s["traces"]:
                self.assertEqual(codec.support_record("trace",v["episode"],v),ref.mc.wire(v))
        m.end()

    def test_fork_exact_hashes_and_cost(self):
        m=meter.ClosureMeter(4096,100000)
        m.begin("PROPOSAL")
        with activate(m):
            prefix=(b'["MC1",',b'4',b',')
            a=(*prefix,b'[1,2]',b']')
            b=(*prefix,b'null',b']')
            x,y=codec.fork_review(a,b,4)
            self.assertEqual(x["sha256"],hashlib.sha256(b"".join(a)).hexdigest())
            self.assertEqual(y["sha256"],hashlib.sha256(b"".join(b)).hexdigest())
            self.assertEqual(m.row["model"]["hash.bytes"]["accepted_units"],
                             x["bytes"]+y["bytes"]-sum(len(z) for z in prefix))
        m.end()

    def test_reference_prefixes(self):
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

    def test_atomic_capacity_and_work(self):
        prior=ref.initialize("M2",wire(HEADER)).state
        p=wire(packets()[0])
        for r in (new.step(prior,p,capacity=len(prior)),new.step(prior,p,work_limit=1)):
            self.assertEqual(r.status,"HOLD")
            self.assertIsNone(r.state)
            audit.verify(r,prior,ref.PHASES_STEP,SPEC)
        with self.assertRaises(ValueError):
            new.step(prior,p,work_limit=100001)


    def test_retirement_delta_and_new_row_hash_binding(self):
        from rgd_memory.research.mem_chr_01d5b4c4e25_closure_delta import DeltaSlices
        from rgd_memory.research.mem_chr_01d5b4c4e24_fusion import Aliases
        r=ref.initialize("M2",wire(HEADER))
        for p in packets()[:11]:
            r=ref.step(r.state,wire(p))
        _,_,s,batches=ref.unpack(r.state)
        m=meter.ClosureMeter(4096,100000)
        m.begin("TEST")
        with activate(m):
            _,spans=codec.canonical_input(r.state,16384,depth=24,arrays_only=True,spans=True)
            slices=DeltaSlices()
            cat=codec.SharedCatalog(Aliases())
            cat.validate(s,batches,prior=True)
            slices.bind(r.state,batches,spans,11)
            changed=copy.deepcopy(batches)
            row=next(row for b in changed for row in b[3] if row[5] is None)
            row[5]=["REVOKED",12]
            t={**s,"cycle":12}
            cat.validate(t,changed,prior=False)
            self.assertEqual(b"".join(slices.parts(t,changed,cat)),ref.mc.wire(changed))
            self.assertTrue(any(x["kind"]=="ROW_RETIRE_DELTA" for x in m.row["fusion_events"]))
            row[1]+=1
            with self.assertRaises(ValueError):
                slices.parts(t,changed,cat)
        m.end()

    def test_partial_fork_admission_never_exposes_hash(self):
        from rgd_memory.research.mem_chr_01d5b4c4e2_meter import Hold
        prefix=(b'["MC1",',b'4',b',')
        a=(*prefix,b'[1,2]',b']')
        b=(*prefix,b'null',b']')
        for limit in (1,100,200):
            m=meter.ClosureMeter(4096,limit)
            m.begin("PROPOSAL")
            with activate(m):
                with self.assertRaises(Hold):
                    codec.fork_review(a,b,4)
                self.assertFalse(m.row["stream_events"])
                self.assertFalse(m.row["artifacts"])
            m.end()

    def test_reflective_partial_proposal_receipts(self):
        r=ref.initialize("M2",wire(HEADER))
        for p in packets()[:3]:
            r=ref.step(r.state,wire(p))
        packet=wire(packets()[3])
        full=new.step(r.state,packet)
        self.assertEqual(full.status,"READY",full.reason)
        rows=full.receipt["phases"]
        start=sum(x["observed_work"] for x in rows[:3])
        prop=rows[3]["observed_work"]
        for limit in range(start+1,start+prop,137):
            stopped=new.step(r.state,packet,work_limit=limit)
            self.assertEqual(stopped.status,"HOLD")
            self.assertIsNone(stopped.state)
            audit.verify(stopped,r.state,ref.PHASES_STEP,SPEC)
