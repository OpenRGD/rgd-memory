"""Independent evaluator and actual Linux syscall-isolation unit checks.

No experimental cohort scoring; only tiny fixtures and a selected public prefix.
"""
from copy import deepcopy
from dataclasses import replace
from itertools import product
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rgd_memory.research import mem_chr_01d5b1 as gen
from rgd_memory.research import mem_chr_01d5b3_oracle as o
from rgd_memory.research import mem_chr_01d5b3_isolation as iso
from rgd_memory.research.mem_chr_01d5b3_ipc import strict,wire,frame


def fixture(shared=False):
    a,b=gen.build_development_life(0,gen.KINDS[0],gen.protocol.ROOTS[int(shared)])
    return {k:a[k] for k in ("life","world_count","catalog")},tuple(a["packets"]),b


def prefix(arm="M1",cycles=2,shared=False):
    h,p,private=fixture(shared)
    raw,init=iso.initialize(arm,h,8192)
    reports=[init]
    for i in range(cycles):
        lock,report=iso.advance(raw,h,arm,p[:i+1],8192)
        if lock is None:
            raise AssertionError(report)
        raw=lock.raw
        reports.append(report)
    return h,p,private,lock,reports


class OracleTests(unittest.TestCase):
    def test_exhaustive_four_world_images(self):
        for a,b,q in product(range(16),repeat=3):
            worlds=o.reference_worlds(4,({"allowed":a},{"allowed":b}))
            expected={i for i in range(4) if (a&b)&(1<<i)}
            self.assertEqual(worlds,expected)
            result=o.query_result(worlds,q,4,permitted=True)
            self.assertEqual(result["answer_set"],sorted({bool(q&(1<<i)) for i in expected}))
            self.assertEqual(result["status"]=="INCONSISTENT_INPUT",not expected)

    def test_denial_precedes_predicate_and_conflict_is_distinct(self):
        self.assertEqual(o.query_result(None,None,None,permitted=False),
                         {"status":"ACCESS_DENIED","answer_set":[]})
        self.assertEqual(o.query_result(frozenset(),0,4,permitted=True)["status"],"INCONSISTENT_INPUT")
        self.assertEqual(o.query_result(frozenset({0,1}),1,4,permitted=True)["status"],"UNKNOWN")

    def test_fault_categories_not_an_average(self):
        unknown={"status":"UNKNOWN","answer_set":[False,True]}
        false={"status":"PROVED_FALSE","answer_set":[False]}
        faults=o.compare(unknown,false)
        self.assertTrue(faults["false_certainty"])
        self.assertTrue(faults["omitted_possible_answer"])
        self.assertTrue(o.compare({"status":"ACCESS_DENIED","answer_set":[]},false)["denied_disclosure"])
        self.assertTrue(o.compare({"status":"INCONSISTENT_INPUT","answer_set":[]},unknown)["status_boundary_mismatch"])

    def test_local_bit_expansion_and_shared_roots(self):
        state={"world_count":8,"slots":{"A":{"kind":"factor","tier":"HOT","width":2,"mask":"5","roots":["R"]},
                 "R":{"kind":"root","tier":"HOT"}}}
        self.assertEqual(o.local_worlds(state),{0,1,4,5})
        state["slots"]["R"]["tier"]="COLD"
        self.assertEqual(o.local_worlds(state),set(range(8)))

    def test_independent_codec_all_masks(self):
        for mask in range(256):
            for width in (1,2,4,8):
                coarse=o.mask_from_source(8,width,mask)
                recovered={i for i in range(8) if coarse&(1<<(i//width))}
                self.assertLessEqual({i for i in range(8) if mask&(1<<i)},recovered)

    def test_broker_denies_future_withheld_and_old_scope(self):
        h,p,_=fixture(True)
        broker=o.Broker(p[:5])
        for ref in (p[0]["new_factors"][0]["ref"],p[6]["new_factors"][0]["ref"],"foreign"):
            with self.assertRaises(ValueError):
                broker.request(ref,512)
        self.assertEqual(broker.bytes,0)
        self.assertEqual(len(broker.transcript),3)
        newer=o.Broker(p[:7])
        with self.assertRaises(ValueError):
            newer.request(p[0]["new_factors"][0]["ref"],512)

    def test_broker_exact_limit_and_actual_bytes(self):
        _,p,_=fixture()
        broker=o.Broker(p[:1])
        ref=p[0]["new_factors"][0]["ref"]
        self.assertIsNone(broker.request(ref,1))
        raw=broker.request(ref,512)
        self.assertEqual(raw,wire(p[0]["new_factors"][0]))
        self.assertEqual(broker.bytes,len(raw))
        self.assertEqual(broker.transcript[-1]["status"],"DELIVERED")
        with self.assertRaises(ValueError):
            broker.request(ref,513)
        self.assertEqual(broker.transcript[-1]["status"],"REJECTED_LIMIT")

    def test_reject_future_fields_before_ipc(self):
        h,p,_=fixture()
        bad=deepcopy(p[0])
        bad["episode"]["heldout"]=1
        with self.assertRaises(ValueError):
            o.Broker((bad,))
        with patch.object(iso,"exchange") as call:
            with self.assertRaises(ValueError):
                iso.initialize("M1",{**h,"future":[]},8192)
            call.assert_not_called()


class IsolationTests(unittest.TestCase):
    def test_staged_file_exact_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            iso.stage(root)
            self.assertEqual({str(x.relative_to(root)) for x in root.rglob("*") if x.is_file()},
                             set(iso.STAGED)|{"worker.py"})
            self.assertFalse(any("01d5b1" in p or "oracle" in p for p in iso.STAGED))

    def test_actual_linux_seccomp_probes(self):
        with tempfile.TemporaryDirectory() as tmp:
            sentinel=Path(tmp)/"secret-fixture"
            sentinel.write_text("synthetic evaluator sentinel",encoding="ascii")
            with patch.dict(os.environ,{"MEMORY_EVAL_SENTINEL":"synthetic"}):
                result,pid=iso.exchange({"mode":"probe","sentinel":str(sentinel)})
            self.assertEqual(len(result),8)
            self.assertTrue(all(v is True for v in result.values()),result)
            self.assertNotEqual(pid,os.getpid())
            print("MEM01D5B3_SECCOMP_PROBES "+json.dumps(result,sort_keys=True))

    def test_fresh_process_and_receipt_reconciliation(self):
        h,p,private,lock,reports=prefix()
        self.assertEqual(len({r["worker_pid"] for r in reports}),3)
        self.assertTrue(all(r["audit"]["observed_io_reconciled"] for r in reports))
        self.assertTrue(all(r["audit"]["full_internal_accounting_verified"] is False for r in reports))
        self.assertEqual(lock.cycle,2)

    def test_all_arms_single_intake_shape_not_comparison(self):
        h,p,_=fixture()
        for arm in ("M0","M1","M2","M3","M4"):
            raw,_=iso.initialize(arm,h,8192)
            lock,report=iso.advance(raw,h,arm,p[:1],8192)
            self.assertIsNotNone(lock,report)
            self.assertEqual(strict(lock.raw)["arm"],arm)

    def test_locked_heldout_and_no_feedback(self):
        h,p,private,lock,reports=prefix(cycles=4)
        broker=o.Broker(p[:4])
        q=private["checkpoints"][0]["heldout"][0]
        self.assertNotIn(q["truth"],[x["truth"] for x in h["catalog"]])
        before=lock.raw
        result=o.evaluate_locked(lock,q,broker,permitted=True)
        self.assertTrue(result["faults"]["exact"])
        self.assertFalse(result["faults"]["false_certainty"])
        self.assertEqual(lock.raw,before)
        self.assertEqual(broker.transcript,[])
        with self.assertRaises(ValueError):
            o.evaluate_locked(replace(lock,sha256="0"*64),q,broker,permitted=True)
        with self.assertRaises(ValueError):
            o.evaluate_locked(lock,q,o.Broker(p[:5]),permitted=True)
        denied=o.evaluate_locked(lock,None,broker,permitted=False)
        self.assertEqual(denied["local"],{"status":"ACCESS_DENIED","answer_set":[]})

    def test_receipt_tampering_rejected(self):
        h,p,_=fixture()
        raw,_=iso.initialize("M1",h,8192)
        lock,report=iso.advance(raw,h,"M1",p[:1],8192)
        broker=o.Broker(p[:1])
        receipt=report["receipt"]
        for key,value in (("persistent_bytes",1),("work",0),("source_bytes",1),
                          ("source_port_fault",True),("scratch_peak",0)):
            bad={**receipt,key:value}
            with self.assertRaises(ValueError):
                o.check_receipt(bad,lock.raw,len(raw),len(wire(p[0])),8192,broker)
        bad=deepcopy(receipt)
        bad["counts"]["read_byte"]=0
        bad["work"]=sum(bad["counts"][k]*v for k,v in o.TARIFF.items())
        with self.assertRaises(ValueError):
            o.check_receipt(bad,lock.raw,len(raw),len(wire(p[0])),8192,broker)

    def test_provenance_no_forged_bits_or_restamping(self):
        h,p,_,lock,_=prefix(cycles=2)
        s=strict(lock.raw)
        broker=o.Broker(p[:2])
        factor=p[1]["new_factors"][0]["ref"]
        for key,value in (("capture",1),("mask","0"*len(s["slots"][factor]["mask"]))):
            bad=deepcopy(s)
            bad["slots"][factor][key]=value
            with self.assertRaises(ValueError):
                o.audit_state(wire(bad),lock.raw,h,broker,"M1")

    def test_missing_delivery_and_precision_upgrade(self):
        h,p,_,lock,_=prefix(cycles=2)
        broker=o.Broker(p[:2],diagnostic=True)
        s=strict(lock.raw)
        old=deepcopy(s)
        ref=p[0]["new_factors"][0]["ref"]
        del old["slots"][ref]
        with self.assertRaises(ValueError):
            o.audit_state(lock.raw,wire(old),h,broker,"M1")
        old=deepcopy(s)
        row=old["slots"][ref]
        n=s["world_count"]
        row["width"]=2
        coarse=o.mask_from_source(n,2,p[0]["new_factors"][0]["allowed"])
        row["mask"]=format(coarse,"0"+str((n//2+3)//4)+"x")
        with self.assertRaises(ValueError):
            o.audit_state(lock.raw,wire(old),h,broker,"M1")

    def test_diagnostic_recovery_copy_and_denial(self):
        h,p,_,lock,_=prefix(cycles=2)
        state=strict(lock.raw)
        # Controlled local eviction fixture; no worker receives the full tape.
        for r,row in list(state["slots"].items()):
            if row["kind"]=="factor":
                del state["slots"][r]
        broker=o.Broker(p[:2],diagnostic=True)
        raw=wire(state)
        audited=o.audit_state(raw,lock.raw,h,broker,"M1")
        local=o.lock_audited(raw,audited)
        q={"id":"unseen","truth":h["catalog"][0]["truth"],"permitted":True}
        self.assertEqual(o.evaluate_locked(local,q,broker,permitted=True)["local"]["status"],"UNKNOWN")
        report=iso.diagnose(local,h,"M1",p[:2],8192,[q,{"id":"denied","permitted":False}])
        self.assertEqual(report["primary_sha256"],local.sha256)
        self.assertEqual(local.raw,raw)
        self.assertGreater(report["receipt"]["source_bytes"],0)
        self.assertLessEqual(report["receipt"]["source_bytes"],1024)
        self.assertLessEqual(report["receipt"]["work"],20000)
        self.assertTrue(report["answers"][0]["faults"]["exact"])
        self.assertEqual(report["answers"][1]["local"]["status"],"ACCESS_DENIED")
        self.assertNotEqual(report["diagnostic_state_sha256"],local.sha256)

    def test_hidden_demand_differential_actual_worker(self):
        # Same public observations, different future regime. No evaluation
        # predicate or answer enters either worker run.
        a,private_a=gen.build_development_life(0,gen.KINDS[0],gen.protocol.ROOTS[0])
        b,private_b=gen.build_development_life(0,gen.KINDS[3],gen.protocol.ROOTS[0])
        self.assertNotEqual(private_a,private_b)
        self.assertEqual(wire(a),wire(b))
        def execute(public):
            header={k:public[k] for k in ("life","world_count","catalog")}
            packets=tuple(public["packets"])
            raw,_=iso.initialize("M2",header,8192)
            for i in range(4):
                lock,report=iso.advance(raw,header,"M2",packets[:i+1],8192)
                self.assertIsNotNone(lock,report)
                raw=lock.raw
            return lock.sha256,raw
        self.assertEqual(execute(a),execute(b))
        print("MEM01D5B3_DEMAND_DIFFERENTIAL_PASS")

    def test_nested_hidden_value_rejected_before_worker(self):
        h,p,_=fixture()
        raw,_=iso.initialize("M1",h,8192)
        for key,value in (("recorded_reason","future-answer"),("outcome",{"heldout":1}),
                          ("new_factor_ref","future-ref")):
            bad=deepcopy(p[0])
            bad["episode"][key]=value
            with patch.object(iso,"exchange") as call:
                with self.assertRaises((ValueError,TypeError)):
                    iso.advance(raw,h,"M1",(bad,),8192)
                call.assert_not_called()

    def test_protocol_frame_bounds_and_duplicates(self):
        with self.assertRaises(ValueError):
            strict(b'{"a":1,"a":2}')
        with self.assertRaises(ValueError):
            frame({"a":"x"*100001})


if __name__=="__main__":
    unittest.main()
