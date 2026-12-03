"""Versioned remediation checks; no knowledge comparison or held-out cohort."""
from copy import deepcopy
import unittest

from rgd_memory.research import mem_chr_01d5b4a2_policy as p
from rgd_memory.research import mem_chr_01d5b4a2_accounting as a
from rgd_memory.research import mem_chr_01d5b4a2_isolation as iso
from rgd_memory.research import mem_chr_01d5b4a2_audit as audit
from rgd_memory.research import mem_chr_01d5b1 as gen
from rgd_memory.research.mem_chr_01d5b3_ipc import strict,wire


def fixture():
    public,_=gen.build_development_life(0,gen.KINDS[0],gen.protocol.ROOTS[0])
    return audit.header(public),tuple(public["packets"])


class RemediationTests(unittest.TestCase):
    def test_round_sizer_matches_actual_candidate_bytes(self):
        h,ps=fixture()
        r=p.initial_state("M2",h,8192)
        for packet in ps[:4]:
            r=p.step(r.state,wire(packet),8192)
            self.assertEqual(r.status,"READY",r.reason)
        s=strict(r.state)
        m=a.Meter(8192)
        z=p.RoundSizer(s,m,len(r.state))
        self.assertEqual(z.size(s),len(r.state))
        for _,_,t in p.candidates(s,set(),m):
            self.assertEqual(z.size(t),len(wire(t)))
        self.assertGreater(m.size_cache_hits,0)

    def test_feasible_fallback_under_reserved_work(self):
        h,ps=fixture()
        r=p.initial_state("M1",h,8192)
        for packet in ps[:4]:
            r=p.step(r.state,wire(packet),8192)
            self.assertEqual(r.status,"READY",r.reason)
        s=strict(r.state)
        m=a.Meter(1024)
        m.work_limit=12000
        out=p.fit(s,m,frozenset())
        self.assertLessEqual(len(wire(out)),1024)
        self.assertGreater(m.fallbacks,0)
        self.assertEqual(out["eligible_refs"],s["eligible_refs"])

    def test_all_arms_tight_prefix_no_current_hold(self):
        h,ps=fixture()
        for arm in ("M0","M1","M2","M3","M4"):
            r=p.initial_state(arm,h,1024)
            for packet in ps[:3]:
                r=p.step(r.state,wire(packet),1024)
                self.assertEqual(r.status,"READY",(arm,r.reason))
                self.assertLessEqual(len(r.state),1024)
                self.assertLessEqual(r.receipt["work"],100000)

    def test_optional_setup_budget_exhaustion_preserves_state(self):
        h,ps=fixture()
        r=p.initial_state("M2",h,2048)
        r=p.step(r.state,wire(ps[0]),2048)
        self.assertEqual(r.status,"READY")
        s=strict(r.state)
        m=a.Meter(2048)
        m.work_limit=m.work
        def forbidden(*args):
            self.fail("source port called despite rejected setup reservation")
        out,reason,used=p.recover(s,ps[0],set(ps[0]["source_readable_refs"]),m,frozenset(),forbidden,True)
        self.assertIs(out,s)
        self.assertEqual(reason,"WORK_BUDGET")
        self.assertTrue(used)
        self.assertEqual(m.source_attempts,0)

    def test_residual_five_prefixes_now_finish(self):
        from rgd_memory.research import mem_chr_01d5b3_oracle as oracle
        cases=((0,"distinct_alternatives","M2"),(0,"distinct_alternatives","M3"),
               (0,"distinct_alternatives","M4"),(8,"shared_and_joint_roots","M2"),
               (8,"shared_and_joint_roots","M4"))
        for slot,kind,arm in cases:
            public,_=gen.build_development_life(slot,gen.KINDS[0],kind)
            h=audit.header(public)
            ps=tuple(public["packets"])
            r=p.initial_state(arm,h,2048)
            for cycle in range(1,7):
                broker=oracle.Broker(ps[:cycle])
                r=p.step(r.state,wire(ps[cycle-1]),2048,port=broker.request)
                self.assertEqual(r.status,"READY",(slot,arm,cycle,r.reason))
                self.assertLessEqual(r.receipt["work"],100000)
                self.assertIn(r.receipt["final_selected_fallback"],(0,1))
                self.assertLessEqual(r.receipt["final_selected_fallback"],r.receipt["allocator_fallbacks"])

    def test_fallback_finalization_counter_distinct(self):
        h,ps=fixture()
        r=p.initial_state("M2",h,1024)
        self.assertEqual(r.receipt["final_selected_fallback"],0)
        seen=False
        from rgd_memory.research import mem_chr_01d5b3_oracle as oracle
        for cycle in range(1,7):
            broker=oracle.Broker(ps[:cycle])
            r=p.step(r.state,wire(ps[cycle-1]),1024,port=broker.request)
            self.assertEqual(r.status,"READY",r.reason)
            selected=r.receipt["final_selected_fallback"]
            self.assertIn(selected,(0,1))
            self.assertLessEqual(selected,r.receipt["allocator_fallbacks"])
            seen=seen or bool(r.receipt["allocator_fallbacks"])
        self.assertTrue(seen)

    def test_mandatory_impossible_still_hold(self):
        h,ps=fixture()
        r=p.initial_state("M1",h,8192)
        cap=len(r.state)
        first=ps[0]
        result=p.step(r.state,wire(first),cap,mandatory=frozenset({first["new_factors"][0]["ref"]}))
        self.assertEqual(result.status,"HOLD")
        self.assertIsNone(result.state)

    def test_actual_versioned_worker(self):
        h,ps=fixture()
        raw,_=iso.initialize("M2",h,1024)
        for j in range(2):
            lock,info=iso.advance(raw,h,"M2",ps[:j+1],1024)
            self.assertIsNotNone(lock,info)
            raw=lock.raw
            self.assertIn("size_cache_hits",info["receipt"])

    def test_traced_receipts_preserved(self):
        h,ps=fixture()
        r=audit.ChargeTrace().execute({"mode":"init","arm":"M3","header":h,"cap":1024})
        t=audit.ChargeTrace().execute({"mode":"step","arm":"M3","header":h,"cap":1024,"prior":r["state"],"packets":ps[:1]})
        self.assertTrue(t["trace"]["charge_receipt_match"])
        self.assertTrue(t["trace"]["decoded_lower_bound"])
        self.assertFalse(t["trace"]["full_internal_accounting_verified"])

if __name__=="__main__":
    unittest.main()
