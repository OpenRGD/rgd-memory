"""Tiny hand-authored protocol checks. No generator or comparative study."""
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import unittest

from rgd_memory.research import mem_chr_01d5a as p

ROOT=Path(__file__).resolve().parents[1]


def fixture():
    inventory=(("s1","L1","q1","PROVED_TRUE"),("s1","L1","q2","PROVED_FALSE"),
               ("s1","L1","q3","UNKNOWN"),("s1","L2","q1","PROVED_TRUE"),
               ("s1","L2","q2","ACCESS_DENIED"))
    answers=[]
    for s,l,u,r in inventory:
        for a in p.ARMS:
            status="UNKNOWN" if a=="M3" and (l,u)==("L1","q1") else r
            answers.append((a,s,l,u,status))
    return inventory,tuple(answers)


class ProtocolTests(unittest.TestCase):
    def test_candidate_metadata(self):
        r=p.read_protocol(ROOT/"research/mem_chr_01d5/protocol.json")
        self.assertFalse(r["comparative_execution_allowed"])
        self.assertTrue(r["freeze"]["all_pending"])

    def test_no_silent_primary_or_gate_changes(self):
        r=p.read_protocol(ROOT/"research/mem_chr_01d5/protocol.json")
        for field,key,value in (
            ("primary","confirmatory_comparisons",True),
            ("primary","treatment","M0"),
            ("budgets","policy_work_units_per_cycle",200000),
            ("design","checkpoints",[4,8,True]),
            ("freeze","all_pending",False),
        ):
            changed=deepcopy(r)
            changed[field][key]=value
            with self.assertRaises(ValueError):
                p.validate_protocol(changed)
        for key in ("gates","arms"):
            changed=deepcopy(r)
            if key=="gates":
                changed[key][-1]="optional"
            else:
                changed[key][3]["policy"]="weak_control"
            with self.assertRaises(ValueError):
                p.validate_protocol(changed)

    def test_locked_primary_holds_on_detected_answer_fault(self):
        protocol=p.read_protocol(ROOT/"research/mem_chr_01d5/protocol.json")
        inv=tuple((r+"/"+d,f"{r}/{d}/{n}",f"c{cut}-h{h}","PROVED_TRUE")
                  for r in p.REGIMES for d in p.ROOTS for n in range(32)
                  for cut in (4,8,12) for h in range(1,5))
        answers=tuple((m,s,l,u,"PROVED_FALSE" if index==0 and m=="M2" else status)
                      for index,(s,l,u,status) in enumerate(inv) for m in p.ARMS)
        report=p.primary_diagnostic(protocol,inv,answers)
        self.assertEqual(report["classification"],"HOLD_ANSWER_FAULTS")
        self.assertEqual(len(report["faults"]),1)
        self.assertNotIn("estimate",report)
        self.assertFalse(report["comparative_acceptance"])

    def test_calibration_fixed_dev_sizes(self):
        rows=tuple((l,c,1000,128) for l in ("d1","d2") for c in (4,8,12))
        self.assertEqual(p.calibrate(rows),{"low":448,"medium":640,"high":832})

    def test_calibration_rejects_collapsed_and_incomplete(self):
        rows=tuple(("d",c,1000,999) for c in (4,8,12))
        with self.assertRaises(ValueError):
            p.calibrate(rows)
        with self.assertRaises(ValueError):
            p.calibrate(rows[:2])

    def test_equal_budget_accounting(self):
        counts=dict.fromkeys(p.WORK_COST,0)
        counts.update(read_byte=2000,write_byte=100,world_predicate_test=10,review_artifact_attempt=2)
        self.assertEqual(p.check_receipt(counts,640,1024,640),2204)
        p.check_source_reads(2000,counts)
        with self.assertRaises(ValueError):
            p.check_source_reads(2000,counts,diagnostic=True)
        for args in ((641,1024,640),(640,65537,640)):
            with self.assertRaises(ValueError):
                p.check_receipt(counts,*args)

    def test_excess_work_negative_and_untracked_rejected(self):
        counts=dict.fromkeys(p.WORK_COST,0)
        for change in ({"scalar_operation":100001},{"read_byte":-1},{"hidden":1},{"read_byte":True}):
            with self.assertRaises(ValueError):
                p.check_receipt(dict(counts,**change),10,10,64)

    def test_primary_common_denominator(self):
        i,a=fixture()
        pairs,faults=p.primary_pairs(i,a)
        self.assertEqual(pairs,(("s1","L1",Fraction(1,2)),("s1","L2",Fraction(0))))
        self.assertEqual(faults,())
        self.assertEqual(p.summarize_pairs(pairs,replicates=100)["estimate"],Fraction(1,4))

    def test_incomplete_duplicate_and_foreign_answers(self):
        i,a=fixture()
        for bad in (a[:-1],a+(a[0],),a+(("M2","s1","L3","q1","UNKNOWN"),)):
            with self.assertRaises(ValueError):
                p.primary_pairs(i,bad)

    def test_zero_denominator_not_silently_excluded(self):
        i=(("s","L","q","UNKNOWN"),)
        a=tuple((m,"s","L","q","UNKNOWN") for m in p.ARMS)
        with self.assertRaises(ValueError):
            p.primary_pairs(i,a)

    def test_false_certainty_and_denied_mismatch_reported(self):
        i,a=fixture()
        bad=tuple((m,s,l,u,"PROVED_TRUE" if m=="M2" and u in ("q3","q2") else v)
                  for m,s,l,u,v in a)
        _,faults=p.primary_pairs(i,bad)
        self.assertEqual(len(faults),3)

    def test_strict_primary_inventory(self):
        i,_=fixture()
        with self.assertRaises(ValueError):
            p.validate_full_inventory(i)
        rows=tuple((r+"/"+d,f"{r}/{d}/{n}",f"c{cut}-h{h}","PROVED_TRUE")
                   for r in p.REGIMES for d in p.ROOTS for n in range(32)
                   for cut in (4,8,12) for h in range(1,5))
        p.validate_full_inventory(rows)
        self.assertEqual(len(rows),3072)
        with self.assertRaises(ValueError):
            p.validate_full_inventory(rows[:-1])

    def test_bootstrap_paired_null_negative_and_margin(self):
        for d,label in ((Fraction(0),"DIAGNOSTIC_INCONCLUSIVE"),
                        (Fraction(3,100),"DIAGNOSTIC_INCONCLUSIVE"),
                        (Fraction(4,100),"DIAGNOSTIC_ABOVE_MARGIN"),
                        (Fraction(-1,10),"DIAGNOSTIC_DISADVANTAGE")):
            pairs=tuple((s,f"{s}{i}",d) for s in ("a","b") for i in range(2))
            r=p.summarize_pairs(pairs,replicates=100)
            self.assertEqual((r["estimate"],r["lower"],r["upper"]),(d,d,d))
            self.assertEqual(r["classification"],label)
            self.assertFalse(r["comparative_acceptance"])
            self.assertEqual(r,p.summarize_pairs(tuple(reversed(pairs)),replicates=100))

    def test_no_unbalanced_or_duplicate_pairs(self):
        for pairs in ((("a","L",Fraction(0)),("a","L",Fraction(0))),
                      (("a","L",Fraction(0)),("a","M",Fraction(0)),("b","N",Fraction(0)))):
            with self.assertRaises(ValueError):
                p.summarize_pairs(pairs,replicates=10)


if __name__=="__main__":
    unittest.main()
