"""E2 ledger contract and differential mechanism checks."""
import hashlib
import json
from pathlib import Path
import unittest
from rgd_memory.research import mem_chr_01d5b4c4e1 as ref
from rgd_memory.research import mem_chr_01d5b4c4e2 as e2
from rgd_memory.research import mem_chr_01d5b4c4e2_meter as meter
from rgd_memory.research import mem_chr_01d5b4c4e2_audit as audit
from rgd_memory.research import mem_chr_01d5b4c4e2_tariffs as tariff
from rgd_memory.research.mem_chr_01d5b3_ipc import wire
from test_mem_chr_01d5b4c4e1 import HEADER,packets


SPEC=audit.load_spec(Path(__file__).resolve().parents[1])


class E2Tests(unittest.TestCase):
    def test_schedule_matches_reviewable_spec(self):
        self.assertEqual(tariff.MODEL,SPEC["model"])

    def test_no_fallback_meter(self):
        with self.assertRaises(ValueError):
            meter.wire(["MC1"])
        with self.assertRaises(ValueError):
            e2.mc.encode(wire({}))

    def test_canonical_wire_parse_hash(self):
        value={"a":[None,True,0,42,"x\"\\\n\x7f"],"b":("a",False)}
        m=meter.PhaseMeter(4096,100000)
        m.begin("TEST")
        with meter.activate(m):
            raw=meter.wire(value)
            self.assertEqual(raw,json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii"))
            self.assertEqual(meter.wire(meter.parse(raw,4096)),raw)
            self.assertEqual(meter.sha(raw),hashlib.sha256(raw).hexdigest())
        row=m.end()
        self.assertGreater(row["model"]["hash.bytes"]["accepted_units"],0)
        self.assertGreater(row["model"]["parse.bytes"]["accepted_units"],0)

    def test_denied_precharge_is_not_accepted(self):
        m=meter.PhaseMeter(4096,1)
        m.begin("TEST")
        with meter.activate(m):
            with self.assertRaisesRegex(ValueError,"WORK_BUDGET"):
                meter.sha(b"abc")
        row=m.end()
        self.assertEqual(m.work,0)
        self.assertEqual(row["model"]["hash.bytes"]["attempted_units"],3)
        self.assertEqual(row["model"]["hash.bytes"]["accepted_calls"],0)
        self.assertEqual(row["denied_counts"]["read_byte"],3)

    def test_scratch_denial(self):
        m=meter.PhaseMeter(4096,100000)
        m.begin("TEST")
        with meter.activate(m):
            with self.assertRaisesRegex(ValueError,"SCRATCH_BUDGET"):
                m.reserve(65537)
        row=m.end()
        self.assertEqual(row["scratch_denials"],[65537])
        self.assertEqual(row["phase_reserved"],0)

    def test_init_all_arms(self):
        ready=0
        evidence=[]
        for arm in ("M0","M1","M2","M3","M4"):
            old=ref.initialize(arm,wire(HEADER))
            new=e2.initialize(arm,wire(HEADER))
            audit.verify(new,None,ref.PHASES_INIT,SPEC)
            evidence.append((arm,new.status,new.reason,[(x["phase"],x["observed_work"],x["scratch_highwater_after"],x["denials"],x["scratch_denials"]) for x in new.receipt["phases"]]))
            if new.status=="READY":
                ready+=1
                self.assertEqual(new.state,old.state)
                self.assertEqual(new.receipt["plan_sha256"],old.receipt["plan_sha256"])
                labels={k for p in new.receipt["phases"] for k in p["model"]}
                self.assertTrue({"mc.check_state","ml.open_envelope","sc.begin","nc.plan","hash.bytes"}<=labels)
        self.assertEqual(ready,5,"all arms need a full metered initial path: "+repr(evidence))

    def test_work_stop_atomic(self):
        r=e2.initialize("M2",wire(HEADER),work_limit=1)
        audit.verify(r,None,ref.PHASES_INIT,SPEC)
        self.assertEqual(r.reason,"WORK_BUDGET")
        self.assertIsNone(r.state)
        self.assertEqual(r.receipt["phases"][0]["denied_counts"]["operation_attempt"],1)

    def test_reference_prior_differential(self):
        for arm in ("M2","M3","M4"):
            prior=ref.initialize(arm,wire(HEADER)).state
            for p in packets():
                old=ref.step(prior,wire(p))
                new=e2.step(prior,wire(p))
                audit.verify(new,prior,ref.PHASES_STEP,SPEC)
                if new.status=="READY":
                    self.assertEqual(new.state,old.state)
                    self.assertEqual(new.receipt["plan_sha256"],old.receipt["plan_sha256"])
                else:
                    self.assertIn(new.reason,("WORK_BUDGET","SCRATCH_BUDGET"))
                prior=old.state

    def test_malformed_and_replay_hold(self):
        prior=ref.initialize("M2",wire(HEADER)).state
        for packet in (wire(packets()[0])+b" ",wire(packets()[1])):
            r=e2.step(prior,packet)
            audit.verify(r,prior,ref.PHASES_STEP,SPEC)
            self.assertEqual(r.status,"HOLD")

    def test_repeat_deterministic(self):
        self.assertEqual(e2.initialize("M2",wire(HEADER)),
                         e2.initialize("M2",wire(HEADER)))

    def test_layer_meter_identity(self):
        from rgd_memory.research import mem_chr_01d5b4a2_policy as old
        m=meter.PhaseMeter(4096,100000)
        m.begin("TEST")
        with meter.activate(m):
            with self.assertRaisesRegex(ValueError,"separate legacy meter"):
                e2.old.validate_header(HEADER,old.Meter(4096))
        m.end()

    def test_receipt_tampering(self):
        import copy
        r=e2.initialize("M2",wire(HEADER))
        audit.verify(r,None,ref.PHASES_INIT,SPEC)
        broken=copy.deepcopy(r)
        broken.receipt["phases"][0]["model_counts"]["read_byte"]+=1
        with self.assertRaises(ValueError):
            audit.verify(broken,None,ref.PHASES_INIT,SPEC)


    def test_exact_byte_cache_reused_with_cost(self):
        old=ref.initialize("M2",wire(HEADER))
        _,_,context,_=ref.unpack(old.state)
        compact=ref.mc.encode(ref.mc.wire(context))
        m=meter.PhaseMeter(4096,100000)
        m.begin("TEST")
        with meter.activate(m):
            first=e2.mc.decode(compact)
            first_work=m.work
            second=e2.mc.decode(compact)
            second_work=m.work-first_work
        row=m.end()
        self.assertEqual(first,second)
        self.assertLess(second_work,first_work)
        self.assertEqual([e["outcome"] for e in row["cache_events"]],
                         ["MISS_STORED","HIT"])
        self.assertGreater(row["model"]["cache.hit"]["accepted_units"],0)
        self.assertEqual(row["cache_bytes_after"],len(compact)+len(first))
        fresh=meter.PhaseMeter(4096,100000)
        fresh.begin("TEST")
        with meter.activate(fresh):
            self.assertEqual(e2.mc.decode(compact),first)
        self.assertEqual(fresh.end()["cache_events"][0]["outcome"],"MISS_STORED")

    def test_invalid_codec_not_cached(self):
        m=meter.PhaseMeter(4096,100000)
        m.begin("TEST")
        with meter.activate(m):
            with self.assertRaises(ValueError):
                e2.mc.decode(b"[]")
        row=m.end()
        self.assertEqual(row["cache_bytes_after"],0)
        self.assertEqual(row["cache_events"][0]["outcome"],"FAILED")
