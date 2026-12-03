"""Finite and retrospective control checks; no new policy runs."""
import unittest
from rgd_memory.research import mem_chr_01d5b4c3 as m
from rgd_memory.research import mem_chr_01d5b4c1 as e


def win(topic,outcome,q,cycle):
    return {"topic":topic,"outcome":outcome,"q":q,"cycle":cycle}


class ControlTests(unittest.TestCase):
    def test_base_weights_and_explicit_cue(self):
        rows=[win("xy","FAIL","x",1),win("xz","OK","z",2)]
        self.assertEqual(m.weights(rows),{"x":6,"y":4,"z":3,"parity_xy":4})
        self.assertEqual(m.cue(rows)["topic"],"xy")
        self.assertTrue(m.cue(rows)["unique_nonzero"])

    def test_empty_and_tied_cue_not_unique(self):
        self.assertTrue(m.cue([])["zero_failures"])
        self.assertFalse(m.cue([])["unique_nonzero"])
        rows=[win("xy","FAIL","x",1),win("xz","FAIL","x",2)]
        self.assertFalse(m.cue(rows)["unique_nonzero"])
        self.assertEqual(m.cue(rows)["topic"],"xy")

    def test_finite_weight_alias_counterexample(self):
        a=[win("xy","OK","y",1),win("xz","FAIL","z",2),win("yz","OK","y",3)]
        b=[win("xy","OK","x",1),win("xz","OK","x",2),win("yz","FAIL","z",3)]
        self.assertEqual(m.weights(a),m.weights(b))
        self.assertNotEqual(m.cue(a)["topic"],m.cue(b)["topic"])
        self.assertTrue(m.cue(a)["unique_nonzero"] and m.cue(b)["unique_nonzero"])
        r=m.alias_characterization()
        self.assertEqual(r["ordered_windows"],22620)
        self.assertEqual(r["unique_nonzero_cue_windows"],13938)
        self.assertEqual(r["same_length_weight_classes_with_unique_cues"],793)
        self.assertEqual(r["classes_with_multiple_unique_cues"],45)

    def test_cross_revision_scope_and_missing_rows(self):
        old=win("xy","FAIL","x",6)
        current=win("yz","OK","y",7)
        r=m.window_info([current],[old,current],[current])
        self.assertTrue(r["complete_scope_window"])
        self.assertFalse(r["complete_historical_window"])
        self.assertFalse(r["unique_nonzero"])
        with self.assertRaises(ValueError):
            m.window_info([old],[old,current],[current])

    def test_normalization_removes_arm_only(self):
        a={"arm":"M2","slots":{"a":1},"last_review_cycle":4}
        b={"arm":"M4","slots":{"a":1},"last_review_cycle":4}
        self.assertEqual(m.normalize(a),m.normalize(b))
        b["last_review_cycle"]=0
        self.assertNotEqual(m.normalize(a),m.normalize(b))

    def test_no_proposal_not_permutation(self):
        r=m.shuffle_info({},0,None)
        self.assertEqual(r["category"],"NO_PROPOSAL")
        self.assertEqual(r["changed_topics"],0)

    def test_shuffled_gate_on_own_fixture(self):
        # Same exact trace context, two supported topics, unequal weights.
        s={"life":"l"+"0"*32,"arm":"M4","scope":"scope","cycle":4,"last_review_cycle":0,
           "window":[win("xy","FAIL","x",3),win("xy","OK","x",4)],
           "traces":[{"episode":"e3","topic":"xy","outcome":"FAIL","refs":["a","r"]},
                     {"episode":"e4","topic":"xy","outcome":"OK","refs":["b","r"]}],
           "slots":{"r":{"kind":"root","tier":"HOT"},
                    "a":{"kind":"factor","tier":"HOT","width":1,"roots":["r"]},
                    "b":{"kind":"factor","tier":"HOT","width":1,"roots":["r"]}}}
        actual=e.proposal(s)
        r=m.shuffle_info(s,0,actual)
        self.assertEqual(r["category"],"NONTRIVIAL")
        self.assertEqual(r["changed_topics"],2)
        self.assertGreater(r["l1"],0)
        bad={**actual,"assignments":[{**actual["assignments"][0],"refs":[]},actual["assignments"][1]]}
        with self.assertRaises(ValueError):
            m.shuffle_info(s,0,bad)


if __name__=="__main__":
    unittest.main()
