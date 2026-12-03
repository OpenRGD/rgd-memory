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
