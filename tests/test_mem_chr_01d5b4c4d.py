"""Constructed NC1 mechanism fixtures; no optimizer or study scoring."""
import copy
import unittest
from rgd_memory.research import mem_chr_01d5b4c4d as nc
from rgd_memory.research import mem_chr_01d5b4c4d_audit as audit
from rgd_memory.research import mem_chr_01d5b4c4a as mc
from rgd_memory.research import mem_chr_01d5b4c4b as ml
from rgd_memory.research import mem_chr_01d5b4c4c as sc
from rgd_memory.research import mem_chr_01d5b4a2_policy as old

LIFE="l"+"1"*32
UNEQUAL=(("xy","FAIL","x"),("xz","FAIL","z"),("xy","OK","y"),("xz","OK","x"))
EQUAL=(("xy","FAIL","x"),("xy","OK","y"))
SINGLE=(("xy","FAIL","x"),("xz","OK","z"))


def context(c,arm="M2",fence=0):
    rev,scope=mc.context(LIFE,c)
    return {"profile":old.PROFILE,"life":LIFE,"arm":arm,"world_count":8,
            "catalog":[{"id":q,"truth":old.mask_for(8,q)} for q in old.QIDS],
            "cycle":c,"revision":rev,"scope":scope,"last_review_cycle":fence,
            "eligible_refs":[],"slots":{},"window":[],"traces":[],"review":None}


def compact(s):
    return mc.encode(mc.wire(s))


def observation(c,cell=("yz","OK","z")):
    t,o,q=cell
    return [c,mc.context(LIFE,c)[1],mc.episode_value(LIFE,c),t,o,q]


def build(cells=UNEQUAL,arm="M2"):
    lesson=ml.begin(compact(context(0,arm)))
    stats=sc.begin(lesson)
    for c in range(1,4):
        lesson=ml.advance(lesson,compact(context(c,arm)))
        stats=sc.advance(stats,lesson,observation(c,cells[c-1] if c<=len(cells) else ("yz","OK","z")))
    s=context(4,arm)
    r=f"s-{s['scope']}-1"
    s["slots"][r]={"kind":"root","capture":1,"tier":"HOT"}
    for c,(t,o,q) in enumerate(cells,1):
        f=f"f-{s['scope']}-{c}"
        s["slots"][f]={"kind":"factor","capture":c,"tier":"HOT",
                      "width":1,"mask":"01","roots":[r]}
        w={"cycle":c,"topic":t,"outcome":o,"q":q}
        s["window"].append(w)
        s["traces"].append(dict(w,episode=mc.episode_value(LIFE,c),
                                refs=sorted([f,r]),recorded_reason="SCHEDULED_TASK"))
    s["eligible_refs"]=sorted(s["slots"])
    if arm not in ("M2","M4"):
        s["traces"]=[]
        if arm not in sc.ADAPTIVE:
            s["window"]=[]
        return sc.advance(stats,ml.advance(lesson,compact(s)),
                          observation(4,cells[3] if len(cells)==4 else ("yz","OK","z"))),s
    p=old.make_review(s,old.Meter(mc.MAX_LEGACY))
    s=old.adopt_review(s,p,old.Meter(mc.MAX_LEGACY))
    current={**s,"review":None}
    lesson=ml.advance(lesson,compact(current),prefit_compact=compact(s))
    return sc.advance(stats,lesson,observation(4,cells[3] if len(cells)==4 else ("yz","OK","z"))),current


def step(raw,s,c,*,revoke=()):
    lesson,_,_=sc.open_envelope(raw)
    t=copy.deepcopy(s)
    t.update(cycle=c,review=None)
    return sc.advance(raw,ml.advance(lesson,compact(t),revoke=revoke),observation(c))


class NegativeControlTests(unittest.TestCase):
    def test_finite_all_increment_vectors(self):
        r=audit.finite()
        self.assertEqual(r["vectors"],64)
        self.assertEqual(r["sham_nonzero_separation"],63)
        self.assertEqual(r["categories"]["PERMUTABLE"],42)

    def test_singleton_sham_not_fake_permutation(self):
        raw,_=build(SINGLE,"M4")
        p=nc.plan(raw)
        self.assertEqual(p["mapping"]["aligned"],{"x":2})
        self.assertEqual(p["mapping"]["category"],"SINGLETON")
        self.assertIsNone(p["diagnostic_permutation_weights"])
        self.assertEqual(p["candidate_selected_weights"],p["base"])

    def test_equal_increments_sham_still_distinct(self):
        raw,_=build(EQUAL)
        p=nc.plan(raw)
        self.assertEqual(p["mapping"]["aligned"],{"x":2,"y":2})
        self.assertEqual(p["mapping"]["category"],"EQUAL_DELTAS")
        self.assertEqual(p["mapping"]["sham_l1"],4)
        self.assertIsNone(p["mapping"]["permutation"])

    def test_unequal_permutation_preserves_multiset_and_set(self):
        raw,_=build()
        p=nc.plan(raw)
        d=p["mapping"]["aligned"]
        m=p["mapping"]["permutation"]
        self.assertEqual(d,{"x":4,"y":2,"z":2})
        self.assertEqual(set(d),set(m))
        self.assertEqual(sorted(d.values()),sorted(m.values()))
        self.assertNotEqual(d,m)
        self.assertEqual(p["mapping"]["permutation_l1"],4)

    def test_same_base_deltas_different_fixed_arm(self):
        a,_=build(UNEQUAL,"M2")
        b,_=build(UNEQUAL,"M4")
        x,y=nc.plan(a),nc.plan(b)
        for k in ("base","mapping","aligned_weights","sham_weights",
                  "diagnostic_permutation_weights"):
            self.assertEqual(x[k],y[k])
        self.assertEqual(x["candidate_selected_l1"],8)
        self.assertEqual(y["candidate_selected_l1"],0)
        self.assertEqual(x["candidate_selected_weights"],x["aligned_weights"])
        self.assertEqual(y["candidate_selected_weights"],y["base"])

    def test_no_provenance_reassignment_or_state_mutation(self):
        raw,_=build(UNEQUAL,"M4")
        lesson,_,_=sc.open_envelope(raw)
        before=ml.inspect(lesson)
        p=nc.plan(raw)
        self.assertEqual(p["sc1_sha256"],ml.sha(raw))
        self.assertEqual(before,ml.inspect(sc.open_envelope(raw)[0]))
        self.assertEqual([x["support_sha256"] for x in p["candidates"]],
                         [x["support_sha256"] for x in before["lessons"]])
        self.assertEqual(p["persistent_bytes_added"],0)
        self.assertFalse(p["truth_authorized"])
        self.assertFalse(p["policy_consumption"])
        self.assertFalse(p["cost_equality_verified"])

    def test_partial_support_only_supported_targets(self):
        raw,s=build()
        t=copy.deepcopy(s)
        f=f"f-{s['scope']}-2"
        del t["slots"][f]
        p=nc.plan(step(raw,t,5))
        self.assertEqual(p["mapping"]["aligned"],{"y":2})
        self.assertEqual(p["mapping"]["category"],"SINGLETON")

    def test_unavailable_and_exact_restoration(self):
        for arm in ("M2","M4"):
            raw,s=build(UNEQUAL,arm)
            t=copy.deepcopy(s)
            t["traces"]=[]
            lost=step(raw,t,5)
            p=nc.plan(lost)
            self.assertEqual(p["mapping"]["aligned"],{})
            self.assertEqual(p["candidate_selected_l1"],0)
            self.assertTrue(all(x["status"]=="UNAVAILABLE" for x in p["candidates"]))
            p=nc.plan(step(lost,s,6))
            self.assertEqual(p["mapping"]["aligned"],{"x":4,"y":2,"z":2})
            self.assertEqual(p["candidate_selected_l1"],8 if arm=="M2" else 0)

    def test_revocation_never_a_permutation_target(self):
        raw,s=build()
        p=nc.plan(step(raw,s,5,revoke=[(4,"x")]))
        self.assertEqual(p["mapping"]["aligned"],{"y":2,"z":2})
        self.assertEqual(p["mapping"]["category"],"EQUAL_DELTAS")
        self.assertEqual(p["candidates"][0]["status"],"REVOKED")

    def test_scope_and_conflict_do_not_reactivate(self):
        raw,s=build()
        t=copy.deepcopy(s)
        f=f"f-{s['scope']}-2"
        t["slots"][f]["mask"]="02"
        e=step(raw,t,5)
        p=nc.plan(e)
        self.assertEqual(p["mapping"]["aligned"],{"y":2})
        e=step(e,s,6)
        self.assertEqual(nc.plan(e)["mapping"]["aligned"],{"y":2})
        e=step(e,context(7,fence=4),7)
        self.assertEqual(nc.plan(e)["mapping"]["aligned"],{})

    def test_nonreflective_controls_base_only(self):
        for arm in ("M0","M1","M3"):
            raw,_=build(UNEQUAL,arm)
            p=nc.plan(raw)
            self.assertEqual(p["candidates"],[])
            self.assertEqual(p["mode"],"BASE")
            self.assertEqual(p["candidate_selected_weights"],p["base"])

    def test_base_preserved_pair_and_parity(self):
        raw,_=build()
        p=nc.plan(raw)
        for k in ("aligned_weights","sham_weights","diagnostic_permutation_weights"):
            self.assertEqual(p[k]["pair"],p["base"]["pair"])
            self.assertEqual(p[k]["query"]["parity_xy"],p["base"]["query"]["parity_xy"])

    def test_reject_invalid_increment_and_clipping(self):
        for d in ({"x":True},{"x":0},{"x":-2},{"x":8},{"parity_xy":2}):
            with self.assertRaises(ValueError):
                nc.maps(d)
        w=sc.priorities([],0)
        w["query"]["x"]=99
        with self.assertRaises(ValueError):
            nc.add(w,{"x":2})

    def test_empty_and_malformed_snapshot(self):
        self.assertEqual(nc.maps({})["category"],"EMPTY")
        raw,_=build()
        for bad in (raw+b" ",b"[]",b'["SC2",[],[]]'):
            with self.assertRaises(ValueError):
                nc.plan(bad)

    def test_repeat_is_deterministic(self):
        raw,_=build()
        self.assertEqual(mc.wire(nc.plan(raw)),mc.wire(nc.plan(raw)))


if __name__=="__main__":
    unittest.main()
