"""Retrospective audit arithmetic and bounds; no policy evaluation."""
import unittest
from rgd_memory.research import mem_chr_01d5b4c2 as m
from rgd_memory.research.mem_chr_01d5b3_ipc import wire


class CostTests(unittest.TestCase):
    def test_exact_component_decomposition(self):
        state={"common":"a","slots":{"s":{"kind":"root"}},"window":[{"x":1}],
               "traces":[],"review":{"a":1}}
        d=m.parts(state)
        self.assertEqual(sum(d.values()),len(wire(state)))
        self.assertGreater(d["review"],0)
        self.assertEqual(d["traces"],0)

    def test_fallback_first_only_and_recovery_only(self):
        x=m.attribution(1,True,True,0)
        self.assertEqual((x["first_min"],x["first_max"],x["recovery_min"],x["recovery_max"]),(1,1,0,0))
        self.assertEqual(x["final_origin"],"FIRST_FIT_FORCED")
        x=m.attribution(2,True,False,3)
        self.assertEqual((x["first_min"],x["first_max"],x["recovery_min"],x["recovery_max"]),(0,0,2,2))
        self.assertEqual(x["final_origin"],"RECOVERY_FORCED")

    def test_mixed_bounds_and_final_ambiguity(self):
        x=m.attribution(2,True,True,1)
        self.assertEqual((x["first_min"],x["first_max"],x["recovery_min"],x["recovery_max"]),(1,1,1,1))
        self.assertEqual(x["final_origin"],"AMBIGUOUS")
        self.assertEqual(m.attribution(1,False,True,2)["recovery_min"],0)
        self.assertEqual(m.attribution(1,False,True,2)["recovery_max"],1)

    def test_impossible_counts_rejected(self):
        for args in ((1,False,False,0),(2,True,True,0),(0,True,False,0)):
            with self.assertRaises(ValueError):
                m.attribution(*args)

    def test_bound_exhaustive_small_counts(self):
        checks=0
        for overflow in (False,True):
            for d in range(5):
                for f in range(d+int(overflow)+1):
                    feasible=[i for i in range(int(overflow)+1) if 0<=f-i<=d]
                    x=m.attribution(f,False,overflow,d)
                    self.assertEqual((x["first_min"],x["first_max"]),(min(feasible),max(feasible)))
                    self.assertEqual((x["recovery_min"],x["recovery_max"]),(f-max(feasible),f-min(feasible)))
                    checks+=1
        self.assertEqual(checks,35)

    def test_median_preserves_signed_exact_values(self):
        self.assertEqual(m.measure([-3,2,4,9]),{"n":4,"sum":12,"min":-3,"max":9,"median":{"num":6,"den":2}})
        self.assertIsNone(m.measure([]))

    def test_paired_missing_or_duplicate_not_accepted(self):
        with self.assertRaises(ValueError):
            m.paired([{"id":"a"}],[{"id":"b"}],lambda r:r["id"])
        with self.assertRaises(ValueError):
            m.paired([{"id":"a"},{"id":"a"}],[{"id":"a"}],lambda r:r["id"])


if __name__=="__main__":
    unittest.main()
