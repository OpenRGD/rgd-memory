"""Constructed lifecycle tests, no policy optimization or study scoring."""
import copy
import unittest
from rgd_memory.research import mem_chr_01d5b4c4b as ml
from rgd_memory.research import mem_chr_01d5b4c4a as mc
from rgd_memory.research import mem_chr_01d5b4a2_policy as old

LIFE="l"+"1"*32


def context(c,arm="M2",fence=0,life=LIFE):
    rev,scope=mc.context(life,c)
    return {"profile":old.PROFILE,"life":life,"arm":arm,"world_count":8,
            "catalog":[{"id":q,"truth":old.mask_for(8,q)} for q in old.QIDS],
            "cycle":c,"revision":rev,"scope":scope,"last_review_cycle":fence,
            "eligible_refs":[],"slots":{},"window":[],"traces":[],"review":None}


def compact(s):
    return mc.encode(mc.wire(s))


def proposal(c=4,arm="M2",fence=0):
    s=context(c,arm,fence)
    base=(c-1)//6*6
    ordinals=(1,2) if c in (4,8) else (4,5)
    root=f"s-{s['scope']}-1"
    s["slots"][root]={"kind":"root","capture":base+1,"tier":"HOT"}
    for i,j in enumerate(ordinals):
        r=f"f-{s['scope']}-{j}"
        s["slots"][r]={"kind":"factor","capture":base+j,"tier":"HOT",
                       "width":1,"mask":"01","roots":[root]}
        w={"cycle":base+j,"topic":"xy","outcome":"FAIL" if i==0 else "OK","q":"x"}
        s["window"].append(w)
        s["traces"].append(dict(w,episode=mc.episode_value(LIFE,base+j),
                                refs=sorted([r,root]),recorded_reason="SCHEDULED_TASK"))
    s["eligible_refs"]=sorted(s["slots"])
    p=old.make_review(s,old.Meter(mc.MAX_LEGACY))
    return old.adopt_review(s,p,old.Meter(mc.MAX_LEGACY))


def after(s,c):
    t=copy.deepcopy(s)
    t.update(cycle=c,review=None)
    return t


def admitted(arm="M2",cut=4):
    p=proposal(cut,arm)
    env=ml.begin(compact(context(0,arm)))
    for c in range(1,cut):
        env=ml.advance(env,compact(context(c,arm)))
    current=after(p,cut)
    return ml.advance(env,compact(current),prefit_compact=compact(p)),current,p


def statuses(raw):
    return [a["evidence_status"] for a in ml.inspect(raw)["lessons"]]


class LessonTests(unittest.TestCase):
    def test_admission_without_temporary_review(self):
        env,s,p=admitted()
        self.assertEqual(statuses(env),["LOCAL_MATCH"]*2)
        original,_,_=ml.open_envelope(env)
        self.assertEqual(original,compact(s))
        self.assertIsNone(s["review"])
        for a,b in zip(ml.inspect(env)["lessons"],p["review"]["assignments"]):
            self.assertEqual(a["refs"],b["refs"])
            self.assertEqual(a["episodes"],b["episodes"])
            self.assertEqual(a["candidate_weight"],b["weight"])
            self.assertFalse(a["truth_authorized"])
            self.assertFalse(a["priority_applied"])

    def test_context_loss_and_exact_restoration(self):
        env,s,_=admitted()
        t=after(s,5)
        t["traces"]=[]
        e=ml.advance(env,compact(t))
        self.assertEqual(statuses(e),["UNAVAILABLE"]*2)
        restored=ml.advance(e,compact(after(s,6)))
        self.assertEqual(statuses(restored),["LOCAL_MATCH"]*2)
        self.assertEqual(ml.inspect(e)["lessons"][0]["support_sha256"],
                         ml.inspect(restored)["lessons"][0]["support_sha256"])

    def test_cold_and_coarsened_support(self):
        env,s,_=admitted()
        t=after(s,5)
        r=next(r for r,v in t["slots"].items() if v["kind"]=="factor")
        t["slots"][r].update(width=2,mask="1",tier="COLD")
        e=ml.advance(env,compact(t))
        self.assertEqual(statuses(e),["UNAVAILABLE"]*2)

    def test_partial_absence_never_grants_access(self):
        env,s,_=admitted()
        t=after(s,5)
        t["slots"]={}
        e=ml.advance(env,compact(t))
        self.assertEqual(statuses(e),["UNAVAILABLE"]*2)

    def test_denial_sticky_even_if_eligible_again(self):
        env,s,_=admitted()
        t=after(s,5)
        t.update(slots={},traces=[],eligible_refs=[])
        e=ml.advance(env,compact(t))
        self.assertEqual(statuses(e),["DENIED"]*2)
        e=ml.advance(e,compact(after(s,6)))
        self.assertEqual(statuses(e),["DENIED"]*2)

    def test_conflict_sticky_after_content_restored(self):
        env,s,_=admitted()
        t=after(s,5)
        r=next(r for r,v in t["slots"].items() if v["kind"]=="factor")
        t["slots"][r]["mask"]="02"
        e=ml.advance(env,compact(t))
        self.assertEqual(statuses(e),["CONFLICT"]*2)
        e=ml.advance(e,compact(after(s,6)))
        self.assertEqual(statuses(e),["CONFLICT"]*2)

    def test_trace_conflict_not_only_ref_match(self):
        env,s,_=admitted()
        t=after(s,5)
        t["traces"][0]["recorded_reason"]=None
        self.assertEqual(statuses(ml.advance(env,compact(t))),["CONFLICT"]*2)

    def test_scope_transition_no_alias_rebinding(self):
        env,s,_=admitted()
        for c in (5,6):
            env=ml.advance(env,compact(after(s,c)))
        env=ml.advance(env,compact(context(7,fence=4)))
        self.assertEqual(statuses(env),["HISTORICAL"]*2)
        p=proposal(8,fence=4)
        env=ml.advance(env,compact(after(p,8)),prefit_compact=compact(p))
        self.assertEqual(statuses(env),["HISTORICAL"]*2+["LOCAL_MATCH"]*2)
        rows=ml.inspect(env)["lessons"]
        self.assertNotEqual(rows[0]["refs"],rows[2]["refs"])

    def test_same_scope_supersession_is_sticky(self):
        env,s,_=admitted(cut=8)
        for c in (9,10,11):
            env=ml.advance(env,compact(after(s,c)))
        p=proposal(12,fence=8)
        current=after(p,12)
        current["eligible_refs"]=sorted(set(current["eligible_refs"])|set(s["eligible_refs"]))
        p["eligible_refs"]=current["eligible_refs"]
        env=ml.advance(env,compact(current),prefit_compact=compact(p))
        self.assertEqual(statuses(env),["SUPERSEDED"]*2+["LOCAL_MATCH"]*2)

    def test_explicit_revocation_sticky(self):
        env,s,_=admitted()
        e=ml.advance(env,compact(after(s,5)),revoke=[(4,"x")])
        self.assertEqual(statuses(e),["REVOKED","LOCAL_MATCH"])
        e=ml.advance(e,compact(after(s,6)))
        self.assertEqual(statuses(e),["REVOKED","LOCAL_MATCH"])

    def test_reject_replay_gap_cross_life_or_arm(self):
        env,s,_=admitted()
        for t in (s,after(s,6),context(5,"M3",0),context(5,fence=4,life="l"+"2"*32)):
            with self.assertRaises(ValueError):
                ml.advance(env,compact(t))

    def test_reject_unbound_and_forged_admission(self):
        env=ml.begin(compact(context(0)))
        for c in (1,2,3):
            env=ml.advance(env,compact(context(c)))
        p=proposal()
        with self.assertRaises(ValueError):
            ml.advance(env,compact(after(p,4)))
        bad=copy.deepcopy(p)
        bad["review"]["assignments"][0]["weight"]+=1
        with self.assertRaises(ValueError):
            ml.advance(env,compact(after(p,4)),prefit_compact=compact(bad))
        with self.assertRaises(ValueError):
            ml.advance(env,compact(context(4)),prefit_compact=compact(p))

    def test_control_arms_and_m4_identity(self):
        for arm in ("M0","M1","M3"):
            env=ml.begin(compact(context(0,arm)))
            for c in range(1,13):
                env=ml.advance(env,compact(context(c,arm)))
                self.assertEqual(statuses(env),[])
        env,_,p=admitted("M4")
        self.assertTrue(all(a["shuffled"]==p["review"]["shuffled"]
                            for a in ml.inspect(env)["lessons"]))

    def test_canonical_bounds_and_unknown_revocation(self):
        env,s,_=admitted()
        for bad in (env+b" ",b"["*8193,b"[]",b'["ML2",[],[]]'):
            with self.assertRaises(ValueError):
                ml.open_envelope(bad)
        with self.assertRaises(ValueError):
            ml.advance(env,compact(after(s,5)),revoke=[(4,"z")])
        v=mc.parse(env,ml.MAX_ENVELOPE)
        v[2][0][3][0][2].append(99)
        with self.assertRaises(ValueError):
            ml.open_envelope(mc.wire(v))

    def test_size_counts_all_layer_bytes_and_no_external_table(self):
        env,s,_=admitted()
        info=ml.inspect(env)
        self.assertEqual(info["envelope_bytes"],len(env))
        self.assertEqual(info["context_bytes"],len(compact(s)))
        self.assertEqual(info["additional_bytes"],len(env)-len(compact(s)))
        self.assertLess(len(env),896)


if __name__=="__main__":
    unittest.main()
