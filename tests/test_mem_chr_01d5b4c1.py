"""Read-only exposure contracts; no new policy trajectories."""
from copy import deepcopy
from pathlib import Path
import unittest

from rgd_memory.research import mem_chr_01d5b4c1 as m
from rgd_memory.research import mem_chr_01d5b4b as cal
from rgd_memory.research.mem_chr_01d5b3_ipc import wire


def fixture():
    # A hand-authored current-scope pair, with distinct original exact roots.
    life="l"+"0"*32
    scope=life+"-r1"
    h={"life":life,"world_count":8,"catalog":[{"id":"x","truth":170},{"id":"y","truth":204},
       {"id":"z","truth":240},{"id":"parity_xy","truth":102}]}
    prior=cal.initial_expected("M2",h)
    packets=[]
    for cycle,outcome in ((3,"OK"),(4,"FAIL")):
        ref=f"f-{life}-r1-{cycle}"
        root=f"s-{life}-r1-{cycle}"
        f={"ref":ref,"roots":[root],"allowed":170,"capture_cycle":cycle}
        p={"cycle":cycle,"scope":scope,"revision":1,"context_changed":False,
           "eligible_refs":sorted({r for prev in packets for r in prev["eligible_refs"]}|{ref,root}),
           "source_readable_refs":[],"new_factors":[f],"episode":{"ref":f"e-{life}-{cycle}",
           "topic":"xy","outcome":outcome,"recorded_reason":None,"operational_query":"x","new_factor_ref":ref}}
        p["source_readable_refs"]=p["eligible_refs"]
        packets.append(p)
    prior=m.ingress(prior,packets[0])
    before=m.ingress(prior,packets[1])
    return prior,before,tuple(packets)


class ExposureTests(unittest.TestCase):
    def test_adoption_and_exact_minimum(self):
        prior,before,packets=fixture()
        r=m.proposal(before)
        self.assertIsNotNone(r)
        self.assertEqual(len(r["assignments"]),2)
        current=m.minimum_review_state(before,r)
        self.assertEqual(current["last_review_cycle"],4)
        receipt={"counts":{"review_artifact_attempt":6},"final_selected_fallback":0,
                 "allocator_fallbacks":0,"work":1000,"persistent_bytes":len(wire(current))}
        result=m.analyze_step(prior,current,receipt,packets[-1],packets,4096)
        self.assertTrue(result["adopted"] and result["same_cycle_retained"])
        self.assertEqual(result["actual_adopted_min_bytes"],len(wire(current)))
        self.assertLessEqual(result["optimistic_pair_min_bytes"],len(wire(current)))

    def test_discarded_proposal_still_detected_by_fence(self):
        prior,before,ps=fixture()
        current={**before,"slots":{},"traces":[],"window":[],"review":None,"last_review_cycle":4}
        receipt={"counts":{"review_artifact_attempt":6},"final_selected_fallback":1,
                 "allocator_fallbacks":1,"work":1000,"persistent_bytes":len(wire(current))}
        result=m.analyze_step(prior,current,receipt,ps[-1],ps,896)
        self.assertTrue(result["adopted"] and result["same_cycle_discarded"])
        self.assertFalse(result["active_review"])
        self.assertTrue(result["structural_pair_over_cap"])
        self.assertTrue(result["actual_proposal_over_cap"])

    def test_no_exact_trace_no_proposal_but_public_contrast(self):
        prior,before,ps=fixture()
        prior={**prior,"slots":{}}
        before=m.ingress(prior,ps[-1])
        self.assertIsNone(m.proposal(before))
        self.assertIsNotNone(m.full_pair_bound(before,ps))
        current={**before,"review":None}
        receipt={"counts":{"review_artifact_attempt":3},"final_selected_fallback":0,
                 "allocator_fallbacks":0,"work":1000,"persistent_bytes":len(wire(current))}
        result=m.analyze_step(prior,current,receipt,ps[-1],ps,4096)
        self.assertFalse(result["adopted"])
        self.assertEqual(result["opportunity_disposition"],"NO_OPPOSITE_OUTCOMES_WITH_SHARED_TOPIC_IN_EXACT_TRACES")

    def test_reject_inconsistent_receipt_and_fence(self):
        prior,before,ps=fixture()
        current=m.minimum_review_state(before,m.proposal(before))
        receipt={"counts":{"review_artifact_attempt":3},"final_selected_fallback":0,
                 "allocator_fallbacks":0,"work":1000,"persistent_bytes":len(wire(current))}
        with self.assertRaises(ValueError):
            m.analyze_step(prior,current,receipt,ps[-1],ps,4096)
        receipt["counts"]["review_artifact_attempt"]=6
        with self.assertRaises(ValueError):
            m.analyze_step(prior,{**current,"last_review_cycle":0},receipt,ps[-1],ps,4096)

    def test_root_loss_excludes_trace(self):
        prior,before,ps=fixture()
        factor=ps[0]["new_factors"][0]
        before["slots"][factor["roots"][0]]["tier"]="COLD"
        self.assertIsNone(m.proposal(before))
        self.assertEqual(len(m.exact_traces(before)),1)

    def test_shuffled_preserves_absolute_weight_multiset(self):
        _,before,_=fixture()
        a=m.proposal(before)
        b=m.proposal({**before,"arm":"M4"})
        self.assertEqual(sorted(r["weight"] for r in a["assignments"]),
                         sorted(r["weight"] for r in b["assignments"]))
        self.assertEqual([r["refs"] for r in a["assignments"]],[r["refs"] for r in b["assignments"]])
        self.assertTrue(b["shuffled"])


if __name__=="__main__":
    unittest.main()
