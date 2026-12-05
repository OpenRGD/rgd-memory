"""UP1 constructed mechanism checks; not calibrated resource acceptance."""
import copy
import unittest
from rgd_memory.research import mem_chr_01d5b4c4e1 as up
from rgd_memory.research import mem_chr_01d5b4c4e1_audit as audit
from rgd_memory.research import mem_chr_01d5b4c4d as nc
from rgd_memory.research import mem_chr_01d5b4c4b as ml
from rgd_memory.research import mem_chr_01d5b4c4a as mc
from rgd_memory.research import mem_chr_01d5b4a2_policy as old
from rgd_memory.research import mem_chr_01d5a as protocol
from rgd_memory.research import mem_chr_01d5b1 as gen
from rgd_memory.research.mem_chr_01d5b3_ipc import wire

LIFE="l"+"1"*32
HEADER={"life":LIFE,"world_count":8,
        "catalog":[{"id":q,"truth":old.mask_for(8,q)} for q in old.QIDS]}


def packets():
    eligible=[]
    result=[]
    cells=(("xy","FAIL","x"),("xz","FAIL","z"),("xy","OK","y"),("xz","OK","x"),
           ("yz","OK","y"),("yz","OK","z"))
    for c in range(1,13):
        rev,scope=mc.context(LIFE,c)
        if c in (1,7):
            eligible=[]
        j=(c-1)%6+1
        t,o,q=cells[j-1]
        f=None
        factors=[]
        if j<=5:
            r=f"s-{scope}-1"
            f=f"f-{scope}-{j}"
            eligible=sorted(set(eligible)|{r,f})
            factors=[{"ref":f,"roots":[r],"allowed":1,"capture_cycle":c}]
        result.append({"cycle":c,"revision":rev,"scope":scope,"context_changed":c==7,
                       "episode":{"ref":mc.episode_value(LIFE,c),"topic":t,"outcome":o,
                                  "operational_query":q,"recorded_reason":"SCHEDULED_TASK",
                                  "new_factor_ref":f},"new_factors":factors,
                       "eligible_refs":eligible,"source_readable_refs":eligible})
    return result


def initial(arm="M2",**kwargs):
    return up.initialize(arm,wire(HEADER),**kwargs)


def run(arm="M2",cut=4):
    r=initial(arm)
    for p in packets()[:cut]:
        r=up.step(r.state,wire(p))
        if r.status!="READY":
            raise ValueError(r.reason)
    return r


class PipelineTests(unittest.TestCase):
    def test_initial_all_arms_and_phase_counts(self):
        for arm in protocol.ARMS:
            r=initial(arm)
            self.assertEqual(r.status,"READY",r.reason)
            audit.verify_receipt(r,None,up.PHASES_INIT)
            _,_,s,b=up.unpack(r.state)
            self.assertEqual(s["arm"],arm)
            self.assertEqual(b,[])

    def test_common_unshuffled_producer_on_own_inputs(self):
        a,b=run("M2"),run("M4")
        sa,_,_,ba=up.unpack(a.state)
        sb,_,_,bb=up.unpack(b.state)
        self.assertEqual([x[:4] for x in ba[0][3]],[x[:4] for x in bb[0][3]])
        self.assertFalse(ba[0][2])
        self.assertFalse(bb[0][2])
        self.assertNotEqual(ba[0][3][0][4],bb[0][3][0][4])
        self.assertEqual(nc.plan(sa)["mapping"],nc.plan(sb)["mapping"])
        self.assertEqual(a.receipt["candidate_selected_l1"],8)
        self.assertEqual(b.receipt["candidate_selected_l1"],0)

    def test_new_pipeline_does_not_invoke_historical_rotation(self):
        from unittest.mock import patch
        original=old.make_review
        def guarded(s,m):
            self.assertNotEqual(s["arm"],"M4")
            return original(s,m)
        with patch.object(old,"make_review",guarded):
            self.assertEqual(run("M4").status,"READY")

    def test_phase_receipts_and_no_treatment_application(self):
        prior=run(cut=3)
        r=up.step(prior.state,wire(packets()[3]))
        audit.verify_receipt(r,prior.state,up.PHASES_STEP)
        self.assertFalse(r.receipt["resource_conformance"])
        self.assertFalse(r.receipt["policy_consumption"])
        self.assertGreater(r.receipt["qualified_candidates"],0)
        self.assertEqual(r.receipt["source_attempts"],0)

    def test_scope_and_persistent_history(self):
        r=run(cut=7)
        stats,_,s,b=up.unpack(r.state)
        self.assertEqual(s["revision"],2)
        self.assertEqual(b[0][0],4)
        self.assertEqual(nc.plan(stats)["mapping"]["aligned"],{})
        self.assertTrue(all(x["status"]=="HISTORICAL" for x in nc.plan(stats)["candidates"]))

    def test_controls_have_no_reflective_batches(self):
        for arm in ("M0","M1","M3"):
            r=run(arm,12)
            self.assertFalse(up.unpack(r.state)[3])
            self.assertEqual(r.receipt["candidate_selected_l1"],0)

    def test_repeat_deterministic(self):
        a,b=run(),run()
        self.assertEqual(a,b)

    def test_reject_capacity_atomically_and_retry(self):
        prior=run(cut=3)
        full=up.step(prior.state,wire(packets()[3]))
        self.assertGreater(len(full.state),len(prior.state))
        r=up.step(prior.state,wire(packets()[3]),capacity=len(prior.state))
        self.assertEqual(r.status,"HOLD")
        self.assertEqual(r.reason,"CAPACITY_REQUIRES_E3")
        self.assertIsNone(r.state)
        self.assertEqual(r.receipt["accepted_bytes"],0)
        self.assertEqual(r.receipt["phases"][-1]["phase"],"COMMIT")
        self.assertEqual(r.receipt["phases"][-1]["status"],"FAILED")
        self.assertEqual(up.step(prior.state,wire(packets()[3])),full)

    def test_work_stop_visible_and_atomic(self):
        prior=initial()
        r=up.step(prior.state,wire(packets()[0]),work_limit=1)
        self.assertEqual(r.status,"HOLD")
        self.assertEqual(r.reason,"WORK_BUDGET")
        self.assertIsNone(r.state)
        self.assertEqual(r.receipt["phases"][0]["status"],"FAILED")
        self.assertFalse(r.receipt["prior_is_current_on_hold"])

    def test_reject_old_profile_and_replay(self):
        r=run(cut=1)
        stats,_,_,_=up.unpack(r.state)
        for prior,p in ((stats,packets()[1]),(r.state,packets()[0]),
                        (r.state,packets()[2])):
            result=up.step(prior,wire(p))
            self.assertEqual(result.status,"HOLD")
            self.assertIsNone(result.state)

    def test_reject_extra_future_and_foreign_input(self):
        r=initial()
        for change in ({"future_queries":[]},{"cycle":True},
                       {"scope":"foreign"},{"source_readable_refs":["not-eligible"]}):
            p={**packets()[0],**change}
            self.assertEqual(up.step(r.state,wire(p)).status,"HOLD")

    def test_reject_noncanonical_and_inconsistent_worlds(self):
        r=initial()
        self.assertEqual(up.step(r.state,wire(packets()[0])+b" ").status,"HOLD")
        r=run(cut=1)
        p=copy.deepcopy(packets()[1])
        p["new_factors"][0]["allowed"]=2
        result=up.step(r.state,wire(p))
        self.assertEqual(result.reason,"INCONSISTENT_LOCAL_RECOMPUTE")
        self.assertIsNone(result.state)

    def test_reject_forged_common_gate(self):
        _,_,s,_=up.unpack(run(cut=3).state)
        m=old.Meter(up.LAB_CAP)
        p=packets()[3]
        eligible,_=old.validate_packet(s,p,m)
        t=old.ingest(s,p,eligible,m)
        proposal=up.common_proposal(t,m)
        proposal["assignments"][0]["weight"]+=1
        with self.assertRaises(ValueError):
            up.common_gate(t,proposal,m)

    def test_full_fixture_and_exact_layer_sizes(self):
        r=run(cut=12)
        stats,lesson,_,_=up.unpack(r.state)
        self.assertEqual(r.receipt["accepted_bytes"],len(r.state))
        self.assertEqual(r.receipt["phases"][-3]["artifacts"]["SC1"]["bytes"],len(stats))
        self.assertEqual(r.receipt["phases"][-4]["artifacts"]["ML1"]["bytes"],len(lesson))

    def test_legacy_default_gate_preserved(self):
        # C.4B and C.4D retain the old M4 gate; UP1 opts in explicitly.
        from test_mem_chr_01d5b4c4b import admitted
        raw,_,prefit=admitted("M4")
        _,_,batches=ml.open_envelope(raw)
        self.assertEqual(batches[0][2],prefit["review"]["shuffled"])

    def test_public_fixture_no_allocator_or_source(self):
        public,_=gen.build_development_life(0,gen.KINDS[0],gen.protocol.ROOTS[0])
        from rgd_memory.research import mem_chr_01d5b4a2_audit as baseline
        r=up.initialize("M2",wire(baseline.header(public)))
        for p in public["packets"]:
            r=up.step(r.state,wire(p))
            self.assertEqual(r.status,"READY",r.reason)
        self.assertFalse(r.receipt["allocation_executed"])
        self.assertFalse(r.receipt["recovery_executed"])


if __name__=="__main__":
    unittest.main()
