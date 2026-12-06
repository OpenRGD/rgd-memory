"""Split disjointness, calibration-only fit and frozen validation checks."""
import copy
from pathlib import Path
import unittest
from rgd_memory.research import mem_chr_01d5b4b as cal
from rgd_memory.research import mem_chr_01d5b4c4e28_protocol as p

ROOT=Path(__file__).resolve().parents[1]


class HardwareCalibrationTests(unittest.TestCase):
    def test_public_split_stable_and_disjoint(self):
        lives=cal.read_dev(ROOT)
        a=p.split(lives)
        self.assertEqual(a,p.split(reversed(lives)))
        calibration=set(p.inventory(a,"calibration"))
        validation=set(p.inventory(a,"validation"))
        smoke=set(p.inventory(a,"smoke"))
        self.assertEqual(len(calibration),800)
        self.assertEqual(len(validation),800)
        self.assertEqual(len(smoke),40)
        self.assertTrue(smoke<=calibration)
        self.assertFalse({x[0] for x in calibration}&{x[0] for x in validation})
        for row in a.values():
            self.assertEqual(len(row["calibration"]),4)
            self.assertEqual(len(row["validation"]),4)

    def test_fit_and_validation_without_refit(self):
        rows=[{"split":"calibration","status":"COMPLETE","clock_quality":{"valid":True},"arm":p.ARMS[i%5],
               "stratum":str(i%8),"measurement":{"report":{"full_work":100+i},
                          "warm_cpu_median_ns":1000+5*(100+i)}} for i in range(800)]
        model=p.fit(rows)
        self.assertEqual(model["intercept_ns"],1000)
        self.assertEqual(model["slope_ns_per_modeled_unit"],5)
        self.assertEqual(model["calibration_max_ratio"],1)
        validation=copy.deepcopy(rows)
        for r in validation:
            r["split"]="validation"
            r["measurement"]["warm_cpu_median_ns"]*=2
        with self.assertRaises(ValueError):
            p.fit(validation)
        result=p.evaluate(validation,model)
        self.assertEqual(result["total"]["above_calibration_envelope"],800)
        self.assertFalse(model["validated"])

    def test_fit_rejects_missing_or_fault(self):
        with self.assertRaises(ValueError):
            p.fit([])
        rows=[{"split":"calibration","status":"FAULT"}]*800
        with self.assertRaises(ValueError):
            p.fit(rows)

    def test_nearest_rank_summary(self):
        self.assertEqual(p.describe(list(range(1,101)))["p95"],95)
        self.assertEqual(p.describe(list(range(1,101)))["p99"],99)
        self.assertIsNone(p.describe([]))


    def test_fit_rejects_clock_invalid(self):
        rows=[{"split":"calibration","status":"COMPLETE","clock_quality":{"valid":False}}]*800
        with self.assertRaises(ValueError):
            p.fit(rows)
