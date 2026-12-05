"""Constructed active-control mechanisms; no study scoring."""
import unittest
from rgd_memory.research import mem_chr_01d5b4c4c as sc
from rgd_memory.research import mem_chr_01d5b4c4a as mc
from rgd_memory.research import mem_chr_01d5b4c4b as ml
from rgd_memory.research import mem_chr_01d5b4a2_policy as old

LIFE="l"+"1"*32


def compact(c,arm="M3",life=LIFE):
    rev,scope=mc.context(life,c)
    return mc.encode(mc.wire({"profile":old.PROFILE,"life":life,"arm":arm,
            "world_count":8,"catalog":[{"id":q,"truth":old.mask_for(8,q)} for q in old.QIDS],
            "cycle":c,"revision":rev,"scope":scope,"last_review_cycle":0,
            "eligible_refs":[],"slots":{},"window":[],"traces":[],"review":None}))


def observation(c,t="xy",o="FAIL",q="x",life=LIFE):
    return [c,mc.context(life,c)[1],mc.episode_value(life,c),t,o,q]


def build(rows,arm="M3"):
    lesson=ml.begin(compact(0,arm))
    stats=sc.begin(lesson)
    for c,(t,o,q) in enumerate(rows,1):
        lesson=ml.advance(lesson,compact(c,arm))
        stats=sc.advance(stats,lesson,observation(c,t,o,q))
    return stats,lesson


class StatisticsTests(unittest.TestCase):
    def test_all_twelve_cells_and_identity(self):
        for t,o,q in sc.CELLS:
            raw,lesson=build([(t,o,q)])
            reconstructed,s,codes=sc.open_envelope(raw)
            self.assertEqual(reconstructed,lesson)
            self.assertEqual(sc.events(codes,1),[dict(cycle=1,topic=t,outcome=o,q=q)])
            self.assertEqual(sum(sc.inspect(raw)["features"]["cells"]),1)

    def test_c3_alias_witness_separated(self):
        a,_=build([("xy","OK","y"),("xz","FAIL","z"),("yz","OK","y")])
        b,_=build([("xy","OK","x"),("xz","OK","x"),("yz","FAIL","z")])
        x=sc.inspect(a)["priorities"]["pair"]
        y=sc.inspect(b)["priorities"]["pair"]
        self.assertEqual(max(x,key=x.get),"xz")
        self.assertEqual(max(y,key=y.get),"yz")
        self.assertNotEqual(x,y)

    def test_common_base_adaptive_arms(self):
        rows=[("xy","FAIL","x"),("xz","OK","z"),("yz","FAIL","y")]
        reports=[sc.inspect(build(rows,a)[0]) for a in sc.ADAPTIVE]
        self.assertEqual(reports[0],reports[1])
        self.assertEqual(reports[1],reports[2])

    def test_static_controls_do_not_accumulate(self):
        for a in ("M0","M1"):
            raw,_=build([("xy","FAIL","x")]*6,a)
            r=sc.inspect(raw)
            self.assertEqual(r["retained_signals"],0)
            self.assertEqual(r["priorities"]["pair"],dict.fromkeys(sc.TOPICS,1))

    def test_scope_reset_history_not_active(self):
        raw,_=build([("xy","FAIL","x")]*6+[("yz","OK","z")])
        r=sc.inspect(raw)
        self.assertEqual(r["historical_signals"],6)
        self.assertEqual(r["current_scope_signals"],1)
        self.assertEqual(r["features"]["topics"]["xy"]["failures"],0)
        self.assertEqual(r["priorities"]["pair"]["xy"],1)

    def test_four_cycle_vs_full_scope(self):
        raw,_=build([("xy","FAIL","x")]*2+[("yz","OK","z")]*4)
        _,_,codes=sc.open_envelope(raw)
        self.assertEqual(len(sc.events(codes,6)),6)
        self.assertEqual(len(sc.events(codes,6,recent=4)),4)
        self.assertTrue(all(r["topic"]=="yz" for r in sc.events(codes,6,recent=4)))

    def test_forget_no_repopulation_from_future(self):
        raw,lesson=build([("xy","FAIL","x")]*3)
        lost=sc.forget(raw,[1,3])
        self.assertEqual(sc.inspect(lost)["retained_signals"],1)
        e=sc.advance(lost,ml.advance(lesson,compact(4)),observation(4))
        self.assertEqual([r["cycle"] for r in sc.events(sc.open_envelope(e)[2],4)],[2,4])
        self.assertEqual(sc.inspect(sc.forget(e,[2,4]))["retained_signals"],0)

    def test_missing_cycle_breaks_streak(self):
        raw,_=build([("xy","FAIL","x")]*4)
        f=sc.inspect(sc.forget(raw,[2]))["features"]["topics"]["xy"]
        self.assertEqual(f["failures"],3)
        self.assertEqual(f["longest_failure_streak"],2)
        self.assertEqual(f["recent_failures"],2)

    def test_counts_not_semantic_truth(self):
        raw,_=build([("xy","FAIL","x")]*6)
        r=sc.inspect(raw)
        self.assertEqual(r["features"]["topics"]["xy"]["failures"],6)
        self.assertLessEqual(r["priorities"]["pair"]["xy"],84)
        self.assertFalse(r["truth_authorized"])
        self.assertFalse(r["policy_consumption"])

    def test_reject_future_replay_cross_scope_or_unknown_cell(self):
        raw,lesson=build([("xy","FAIL","x")])
        next_=ml.advance(lesson,compact(2))
        for bad in (observation(1),observation(3),observation(2,life="l"+"2"*32),
                    observation(2,"xy","OK","z"),observation(2,"xy","UNKNOWN","x")):
            with self.assertRaises(ValueError):
                sc.advance(raw,next_,bad)
        with self.assertRaises(ValueError):
            sc.advance(raw,lesson,observation(2))

    def test_reject_noncanonical_and_static_injection(self):
        raw,_=build([("xy","OK","x")])
        for bad in (raw+b" ",b"[]",b'["SC2",[],[]]'):
            with self.assertRaises(ValueError):
                sc.open_envelope(bad)
        v=mc.parse(raw,sc.MAX_ENVELOPE)
        for codes in ("0","d","11"):
            with self.assertRaises(ValueError):
                sc.open_envelope(mc.wire([v[0],v[1],codes]))
        _,lesson=build([("xy","OK","x")],"M0")
        with self.assertRaises(ValueError):
            sc.seal(lesson,"1")

    def test_pair_joint_projection_distinguishes_correlation(self):
        a=sum(1<<w for w in range(8) if (w&1)==((w>>1)&1))
        b=sum(1<<w for w in range(8) if (w&1)==((w>>2)&1))
        self.assertEqual(sc.pair_information(a,8),{"xy":2,"xz":0,"yz":0})
        self.assertEqual(sc.pair_information(b,8),{"xy":0,"xz":2,"yz":0})
        weights={"query":dict.fromkeys(sc.QIDS,1),"pair":{"xy":1,"xz":10,"yz":1}}
        self.assertGreater(sc.joint_objective(b,8,weights),sc.joint_objective(a,8,weights))

    def test_objective_monotone_and_inconsistent_rejected(self):
        w=sc.priorities([],0)
        self.assertGreater(sc.joint_objective(1,8,w),sc.joint_objective(3,8,w))
        self.assertEqual(sc.joint_objective(255,8,w),0)
        with self.assertRaises(ValueError):
            sc.joint_objective(0,8,w)

    def test_count_all_bytes_including_framing(self):
        raw,lesson=build([("xy","FAIL","x")]*12)
        i=sc.inspect(raw)
        self.assertEqual(i["envelope_bytes"],len(raw))
        self.assertEqual(i["additional_bytes"],len(raw)-len(lesson))
        self.assertEqual(i["historical_signals"],6)
        self.assertLessEqual(i["additional_bytes"],26)

    def test_unique_failure_count_dominates_secondary(self):
        rows=[("xy","FAIL","x")]*2+[("xz","FAIL","x")]+[("xz","OK","z")]*3
        r=sc.inspect(build(rows)[0])["priorities"]["pair"]
        self.assertGreater(r["xy"],r["xz"])


if __name__=="__main__":
    unittest.main()
