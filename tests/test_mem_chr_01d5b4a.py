"""Development resource audit contracts; no comparative knowledge scoring."""
from pathlib import Path
import unittest

from rgd_memory.research import mem_chr_01d5b4a as a
from rgd_memory.research import mem_chr_01d5b1 as g
from rgd_memory.research.mem_chr_01d5b3_ipc import wire

ROOT=Path(__file__).resolve().parents[1]


def fixture():
    public,_=g.build_development_life(0,g.KINDS[0],g.protocol.ROOTS[0])
    return a.header(public),public["packets"]


class AuditTests(unittest.TestCase):
    def test_exact_census_and_no_calibration_acceptance(self):
        r=a.census(ROOT)
        self.assertEqual(len(r["rows"]),768)
        self.assertEqual(len({x["life"] for x in r["rows"]}),64)
        self.assertTrue(all(x["calibration_accepted"] is False for x in r["preview"]))
        self.assertTrue(all(x["empty_bytes"]<=x["latest_bytes"]<=x["full_bytes"] for x in r["rows"]))

    def test_structural_state_scope_not_retargeted(self):
        h,p=fixture()
        old=a.structural_state(h,p[:6],"full")
        new=a.structural_state(h,p[:7],"full")
        self.assertTrue(set(old["slots"]).isdisjoint(new["slots"]))
        self.assertEqual(len(new["slots"]),2)
        self.assertNotEqual(old["scope"],new["scope"])

    def test_trace_init_and_step_reconciles(self):
        h,p=fixture()
        req={"mode":"init","arm":"M3","header":h,"cap":8192}
        r=a.ChargeTrace().execute(req)
        self.assertTrue(r["trace"]["charge_receipt_match"])
        self.assertTrue(r["trace"]["encoded_lower_bound"])
        self.assertFalse(r["trace"]["full_internal_accounting_verified"])
        step={"mode":"step","arm":"M3","header":h,"cap":8192,"prior":r["state"],"packets":p[:1]}
        t=a.ChargeTrace().execute(step)
        self.assertEqual(t["status"],"READY")
        self.assertTrue(t["trace"]["charge_receipt_match"])
        self.assertTrue(t["trace"]["decoded_lower_bound"])
        self.assertGreater(t["trace"]["opcode_dispatches"]["policy"],0)
        self.assertGreater(t["trace"]["opcode_dispatches"]["meter"],0)

    def test_trace_mandatory_hold_no_current_state(self):
        h,p=fixture()
        r=a.ChargeTrace().execute({"mode":"init","arm":"M1","header":h,"cap":8192})
        cap=len(r["state"].encode("ascii"))
        t=a.ChargeTrace().execute({"mode":"step","arm":"M1","header":h,"cap":cap,
              "prior":r["state"],"packets":p[:1],"mandatory":[p[0]["new_factors"][0]["ref"]]})
        self.assertEqual(t["status"],"HOLD")
        self.assertIsNone(t["state"])
        self.assertTrue(t["trace"]["charge_receipt_match"])

    def test_mismatch_and_error_never_accepted(self):
        h,_=fixture()
        req={"mode":"init","arm":"M0","header":h,"cap":8192}
        r=a.ChargeTrace().execute(req)
        self.assertEqual(a.combine(req,r,r)["status"],"READY")
        self.assertEqual(a.combine(req,{**r,"state":"bad"},r)["status"],"ERROR")
        self.assertEqual(a.combine(req,{"status":"ERROR"},r)["status"],"ERROR")

    def test_formula_reports_collapsed_capacity(self):
        rows=[{"life":"l"+str(i),"cycle":c,"full_bytes":1000,"empty_bytes":999}
              for i in range(64) for c in (4,8,12)]
        r=a.preview(rows,"empty_bytes")
        self.assertFalse(r["strictly_increasing"])
        self.assertFalse(r["calibration_accepted"])

    def test_feasibility_retains_missing_metrics_and_holds(self):
        rows=[{"arm":"M2","cap":1024,"status":"HOLD","minimum_envelope_bytes":800,
               "agreement":True,"declared_charge_reconciled":True},
              {"arm":"M2","cap":1024,"status":"NOT_EXECUTED_AFTER_HOLD"}]
        r=a.feasibility_summary(rows)["M2/1024"]
        self.assertEqual((r["hold"],r["not_executed"],r["feasible_envelope_hold"],r["missing_worker_metrics"]),(1,1,1,1))


if __name__=="__main__":
    unittest.main()
