"""Calibration contract and isolated tiny feasibility smoke; no study scores."""
from pathlib import Path
import unittest

from rgd_memory.research import mem_chr_01d5b4b as m
from rgd_memory.research.mem_chr_01d5b3_ipc import wire

ROOT=Path(__file__).resolve().parents[1]


class CalibrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lives=m.read_dev(ROOT)
        cls.cal=m.derive(ROOT,cls.lives)

    def test_exact_calibration_and_common_floor(self):
        r=self.cal
        self.assertEqual(r["candidate_capacities"],{"low":896,"medium":1024,"high":1344})
        self.assertEqual(r["checkpoint_median_full"],{"num":3201,"den":2})
        self.assertEqual(len(r["census_rows"]),768)
        self.assertLessEqual(r["all_cycle_max_mandatory"],896)
        self.assertFalse(r["capacities_frozen"])
        self.assertFalse(r["calibration_accepted"])
        self.assertFalse(r["latest_factor_sensitivity_not_adopted"]["strictly_increasing"])

    def test_disjoint_complete_shards(self):
        ids=[p["life"] for i in range(m.SHARDS) for p,_ in m.shard_lives(self.lives,i)]
        self.assertEqual(len(ids),64)
        self.assertEqual(len(set(ids)),64)
        self.assertEqual(ids,sorted(ids))

    def test_fixed_probe_batch(self):
        h=m.baseline.header(self.lives[0][0])
        q=m.probes(h)
        self.assertEqual(len(q),8)
        self.assertEqual(q[:4],h["catalog"])
        self.assertEqual(sum(r["truth"].bit_count() for r in q[4:]),h["world_count"])

    def test_missing_inventory_not_accepted(self):
        with self.assertRaises(ValueError):
            m.verify_shard({"profile":m.PROFILE,"shard":0,"calibration_sha256":m.sha(wire(self.cal)+b"\n"),
                            "knowledge_scores_computed":False,"evaluation_cohort_generated":False,
                            "primary":[],"diagnostic":[]},0,self.cal,self.lives)

    def test_actual_low_budget_trajectory_and_reaudit(self):
        public,stratum=self.lives[0]
        p,d=m.trajectory(public,stratum,"M3","low",896)
        self.assertEqual((len(p),len(d)),(13,3))
        pm={m.row_key(r):r for r in p}
        dm={m.row_key(r):r for r in d}
        audited=m.reconcile_trajectory(public,stratum,"M3","low",896,pm,dm)
        self.assertEqual(audited,(sum(r["status"]=="READY" for r in p),sum(r["status"]=="READY" for r in d)))
        # Retain failure as evidence; do not require a favorable trajectory
        # for the unit test to pass, but initial state must be feasible.
        self.assertEqual(p[0]["status"],"READY")

    def test_group_keeps_failures_and_noninit_denominator(self):
        rows=[{"status":"HOLD","cycle":1},{"status":"NOT_EXECUTED_AFTER_FAILURE","cycle":2}]
        r=m.summary_group(rows,"primary")
        self.assertEqual(r["planned"],2)
        self.assertEqual(r["ready"],0)
        self.assertEqual(r["statuses"]["HOLD"],1)


if __name__=="__main__":
    unittest.main()
