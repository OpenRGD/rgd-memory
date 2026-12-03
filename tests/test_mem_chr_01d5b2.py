"""Development-only plumbing and adversarial unit checks; no arm comparison."""
from copy import deepcopy
from fractions import Fraction
import json
import unittest

from rgd_memory.research import mem_chr_01d5b1 as gen
from rgd_memory.research import mem_chr_01d5b2 as m
from rgd_memory.research import mem_chr_01d5b2_accounting as a
from rgd_memory.research import mem_chr_01d5a as protocol
from rgd_memory.research import mem_chr_01d4 as d4
from rgd_memory.research import mem_chr_01d3 as v
from rgd_memory.research import mem_chr_01d2 as dep


def inputs():
    public,_=gen.build_development_life(0,gen.KINDS[0],protocol.ROOTS[0])
    header={k:public[k] for k in ("life","world_count","catalog")}
    return header,public["packets"]


def prefix(arm,count=4,cap=8192,port=None):
    header,packets=inputs()
    result=m.initial_state(arm,header,cap)
    for packet in packets[:count]:
        result=m.step(result.state,m.canonical(packet),cap,port=port)
        if result.state is None:
            raise AssertionError(result.reason)
    return json.loads(result.state),result


class AccountingTests(unittest.TestCase):
    def test_exact_canonical_size_and_types(self):
        meter=a.Meter(8192)
        value={"a":[1,True,None,"abc"],"b":{"z":0}}
        expected=m.canonical(value)
        self.assertEqual(meter.size(value),len(expected))
        self.assertEqual(meter.encode(value),expected)
        self.assertEqual(meter.decode(expected,4096),value)
        self.assertEqual(meter.receipt(len(expected))["persistent_bytes"],len(expected))

    def test_work_and_source_caps_and_no_rollover(self):
        meter=a.Meter(8192)
        meter.charge(scalar_operation=100000)
        with self.assertRaises(a.Hold):
            meter.charge(operation_attempt=1)
        self.assertEqual(meter.work,100000)
        fresh=a.Meter(8192)
        self.assertEqual(fresh.work,0)
        fresh.source_bytes=2048
        with self.assertRaises(a.Hold):
            fresh.read_source(lambda r,n:self.fail("source invoked"),"f")
        self.assertEqual(fresh.source_attempts,0)

    def test_source_response_count_and_limit(self):
        meter=a.Meter(8192)
        raw=m.canonical({"a":1})
        self.assertEqual(meter.read_source(lambda r,n:raw,"f"),{"a":1})
        self.assertEqual(meter.source_bytes,len(raw))
        self.assertEqual(meter.source_attempts,1)
        self.assertGreaterEqual(meter.counts["read_byte"],len(raw))
        with self.assertRaises(a.Hold):
            meter.read_source(lambda r,n:b"x"*(n+1),"f")
        self.assertTrue(meter.receipt(0)["source_port_fault"])
        self.assertGreater(meter.receipt(0)["source_observed_bytes"],meter.source_bytes)

    def test_duplicate_noncanonical_and_bad_types(self):
        for raw in (b'{"x":1,"x":1}',b'{"x": 1}',b'{"x":NaN}',b'{"x":"bad space"}'):
            with self.assertRaises(a.Hold):
                a.Meter(8192).decode(raw,4096)


class CommonStateTests(unittest.TestCase):
    def test_all_arms_single_prefix_receipts(self):
        # Exercise only two intake packets for each arm, no evaluator questions.
        for arm in protocol.ARMS:
            state,result=prefix(arm,count=2)
            self.assertEqual(state["cycle"],2)
            self.assertEqual(result.receipt["persistent_bytes"],len(result.state))
            self.assertLessEqual(result.receipt["work"],100000)
            self.assertLessEqual(result.receipt["scratch_peak"],65536)
            self.assertEqual(result.receipt["source_bytes"],0)
            self.assertEqual(state["arm"],arm)

    def test_reject_future_fields_and_replayed_packets(self):
        h,packets=inputs()
        prior=m.initial_state("M3",h,8192).state
        changed={**packets[0],"heldout":[]}
        self.assertEqual(m.step(prior,m.canonical(changed),8192).status,"HOLD")
        good=m.step(prior,m.canonical(packets[0]),8192)
        replay=m.step(good.state,m.canonical(packets[0]),8192)
        self.assertEqual(replay.status,"HOLD")
        self.assertIsNone(replay.state)

    def test_scope_transition_no_old_factors_or_stats(self):
        s,r=prefix("M3",count=6)
        _,packets=inputs()
        result=m.step(r.state,m.canonical(packets[6]),8192)
        self.assertEqual(result.status,"READY")
        new=json.loads(result.state)
        self.assertEqual(new["revision"],2)
        self.assertTrue(set(new["slots"]).isdisjoint(s["slots"]))
        self.assertEqual(len(new["window"]),1)
        self.assertIsNone(new["review"])

    def test_actual_d4_local_semantics(self):
        s,_=prefix("M1",count=4)
        meter=a.Meter(8192)
        factors=tuple(dep.Factor(r,int(row["mask"],16),tuple(row["roots"]))
                      for r,row in s["slots"].items() if row["kind"]=="factor")
        catalog=v.Catalog(s["scope"],s["world_count"],factors,
                          tuple(v.Query(q["id"],q["truth"]) for q in s["catalog"]))
        frame=d4.exact_frame(catalog)
        self.assertEqual(m.local_worlds(s,meter),d4.local_worlds(frame))
        r=next(r for r,row in s["slots"].items() if row["kind"]=="factor")
        choices={name:trial for name,_,trial in m.candidates(s,set(),meter)}
        coarse=choices["coarsen:"+r]
        self.assertEqual(m.local_worlds(coarse,meter),d4.local_worlds(d4.coarsen(frame,r,2)))

    def test_common_fit_and_mandatory(self):
        s,_=prefix("M1",count=4)
        size=len(m.canonical(s))
        cap=size-80
        meter=a.Meter(cap)
        t=m.fit(s,meter,frozenset())
        self.assertLessEqual(len(m.canonical(t)),cap)
        self.assertTrue(m.local_worlds(s,meter)&~m.local_worlds(t,meter)==0)
        all_refs=frozenset(s["slots"])
        with self.assertRaises(a.Hold):
            m.fit(s,a.Meter(cap),all_refs)

    def test_root_eviction_disables_dependent_factor(self):
        s,_=prefix("M1",count=2)
        meter=a.Meter(8192)
        root=next(r for r,row in s["slots"].items() if row["kind"]=="root")
        factor=next(r for r,row in s["slots"].items() if root in row.get("roots",[]))
        protected=m.protected_closure(s,frozenset({factor}),meter)
        self.assertIn(root,protected)
        self.assertNotIn("evict:"+root,[x[0] for x in m.candidates(s,protected,meter)])

    def test_intake_outage_preserves_local_root(self):
        s,r=prefix("M1",count=4)
        _,packets=inputs()
        p=packets[4]
        self.assertLess(set(p["source_readable_refs"]),set(p["eligible_refs"]))
        result=m.step(r.state,m.canonical(p),8192)
        self.assertEqual(result.status,"READY")
        new=json.loads(result.state)
        held=set(p["eligible_refs"])-set(p["source_readable_refs"])
        self.assertTrue(held<=set(new["slots"]))

    def test_no_current_state_when_required_envelope_impossible(self):
        h,packets=inputs()
        initial=m.initial_state("M1",h,8192)
        cap=len(initial.state)
        f=packets[0]["new_factors"][0]
        result=m.step(initial.state,m.canonical(packets[0]),cap,mandatory=frozenset({f["ref"]}))
        self.assertEqual(result.status,"HOLD")
        self.assertIsNone(result.state)

    def test_bounded_source_only_current_readable(self):
        s,r=prefix("M1",count=2)
        _,packets=inputs()
        p=packets[2]
        # Evict one local factor; port only sees exact requested ref/limit.
        victim=next(x for x,row in s["slots"].items() if row["kind"]=="factor")
        del s["slots"][victim]
        records={f["ref"]:f for row in packets[:3] for f in row["new_factors"]}
        calls=[]
        def port(ref,limit):
            self.assertIn(ref,p["source_readable_refs"])
            calls.append(ref)
            raw=m.canonical(records[ref])
            return raw if len(raw)<=limit else None
        result=m.step(m.canonical(s),m.canonical(p),8192,port=port)
        self.assertEqual(result.status,"READY",result.reason)
        self.assertIn(victim,calls)
        self.assertGreater(result.receipt["source_bytes"],0)
        self.assertLessEqual(result.receipt["source_bytes"],2048)

    def test_no_same_scope_contraction_or_future_ref(self):
        s,r=prefix("M3",count=2)
        _,packets=inputs()
        packet=deepcopy(packets[2])
        root=next(x for x in s["eligible_refs"] if x.startswith("s-"))
        packet["eligible_refs"].remove(root)
        packet["source_readable_refs"].remove(root)
        result=m.step(r.state,m.canonical(packet),8192)
        self.assertEqual(result.status,"HOLD")
        self.assertEqual(result.reason,"SCOPE_REQUALIFICATION_REQUIRED")
        self.assertEqual(result.receipt["prior_bytes_not_current"],len(r.state))
        packet=deepcopy(packets[2])
        future=packets[4]["new_factors"][0]["ref"]
        packet["eligible_refs"].append(future)
        self.assertEqual(m.step(r.state,m.canonical(packet),8192).status,"HOLD")

    def test_shared_root_restore_preserves_original_age(self):
        public,_=gen.build_development_life(0,gen.KINDS[0],protocol.ROOTS[1])
        header={k:public[k] for k in ("life","world_count","catalog")}
        first,second=public["packets"][:2]
        initial=m.initial_state("M1",header,8192)
        one=m.step(initial.state,m.canonical(first),8192)
        self.assertEqual(one.status,"READY")
        s=json.loads(one.state)
        root=first["new_factors"][0]["roots"][0]
        self.assertEqual(root,second["new_factors"][0]["roots"][0])
        del s["slots"][root]
        two=m.step(m.canonical(s),m.canonical(second),8192)
        self.assertEqual(two.status,"READY",two.reason)
        self.assertEqual(json.loads(two.state)["slots"][root]["capture"],1)

    def test_wrong_capture_and_malformed_state_fail_closed(self):
        s,_=prefix("M1",count=2)
        _,packets=inputs()
        root=next(r for r in s["slots"] if r.startswith("s-") and r.endswith("-1"))
        s["slots"][root]["capture"]=2
        bad=m.step(m.canonical(s),m.canonical(packets[2]),8192)
        self.assertEqual(bad.status,"HOLD")
        self.assertEqual(bad.reason,"root immutable capture")
        s["window"]=[None]
        self.assertIsNone(m.step(m.canonical(s),m.canonical(packets[2]),8192).state)

    def test_bad_source_reply_never_accepted(self):
        s,_=prefix("M1",count=2)
        _,packets=inputs()
        victim=next(x for x,row in s["slots"].items() if row["kind"]=="factor")
        del s["slots"][victim]
        result=m.step(m.canonical(s),m.canonical(packets[2]),8192,
                      port=lambda ref,limit:m.canonical({"ref":"foreign","roots":[],"allowed":1,"capture_cycle":1}))
        self.assertEqual(result.status,"HOLD")
        self.assertIsNone(result.state)


def reflective_state(arm):
    s,_=prefix(arm,count=4)
    # Construct unit trace contrast using only actual local factors. No future
    # labels, no oracle, no comparison of policy performance.
    factors=[(r,row) for r,row in s["slots"].items() if row["kind"]=="factor"]
    s["window"]=[{"cycle":1,"topic":"xy","outcome":"FAIL","q":"x"},
                 {"cycle":2,"topic":"xy","outcome":"OK","q":"y"},
                 {"cycle":3,"topic":"xz","outcome":"FAIL","q":"x"},
                 {"cycle":4,"topic":"xz","outcome":"OK","q":"z"}]
    s["traces"]=[{"episode":f"unit-{i}","cycle":i,"topic":w["topic"],"outcome":w["outcome"],
                  "q":w["q"],"refs":sorted({r,*row["roots"]})}
                 for i,(w,(r,row)) in enumerate(zip(s["window"],factors),1)]
    s["review"]=None
    s["last_review_cycle"]=0
    for row in s["traces"]:
        row["episode"]=f'e-{s["life"]}-{row["cycle"]}'
        row["recorded_reason"]=None
    return s


class PolicyTests(unittest.TestCase):
    def test_m3_exploits_past_failure_without_review(self):
        s=reflective_state("M2")
        s["arm"]="M3"
        s["traces"]=[]
        w=m.base_weights(s,a.Meter(8192))
        self.assertEqual(w,{"x":11,"y":6,"z":6,"parity_xy":5})
        self.assertEqual(m.weights_for(s,a.Meter(8192)),w)

    def test_m2_candidates_are_bounded_and_do_not_change_evidence(self):
        s=reflective_state("M2")
        meter=a.Meter(8192)
        before=m.local_worlds(s,meter)
        proposal=m.make_review(s,meter)
        self.assertIsNotNone(proposal)
        after=m.adopt_review(s,proposal,meter)
        self.assertIsNone(s["review"])
        self.assertEqual(m.local_worlds(after,meter),before)
        self.assertEqual(after["slots"],s["slots"])
        self.assertTrue(all(0<=x["weight"]<=100 for x in proposal["assignments"]))
        self.assertGreater(meter.counts["review_artifact_attempt"],0)

    def test_m4_same_candidates_permuted_multiset(self):
        s=reflective_state("M2")
        t=deepcopy(s)
        t["arm"]="M4"
        r=m.make_review(s,a.Meter(8192))
        shuffled=m.make_review(t,a.Meter(8192))
        self.assertEqual([x["q"] for x in r["assignments"]],[x["q"] for x in shuffled["assignments"]])
        self.assertEqual(sorted(x["weight"] for x in r["assignments"]),sorted(x["weight"] for x in shuffled["assignments"]))
        self.assertEqual([x["refs"] for x in r["assignments"]],[x["refs"] for x in shuffled["assignments"]])
        self.assertEqual(m.make_review(t,a.Meter(8192)),shuffled)
        m.adopt_review(t,shuffled,a.Meter(8192))

    def test_review_held_when_trace_dependency_lost(self):
        s=reflective_state("M2")
        meter=a.Meter(8192)
        proposal=m.make_review(s,meter)
        adopted=m.adopt_review(s,proposal,meter)
        ref=proposal["assignments"][0]["refs"][0]
        del adopted["slots"][ref]
        held=m.invalidate(adopted,meter)
        self.assertIsNone(held["review"])
        self.assertEqual(m.weights_for(held,meter),m.base_weights(held,meter))
        with self.assertRaises(a.Hold):
            m.adopt_review(held,proposal,meter)
        self.assertEqual(held["last_review_cycle"],held["cycle"])
        self.assertIsNone(m.make_review(held,meter))

    def test_gate_rejects_modified_absolute_weights(self):
        s=reflective_state("M2")
        meter=a.Meter(8192)
        proposal=m.make_review(s,meter)
        modified=deepcopy(proposal)
        modified["assignments"][0]["weight"]=100
        with self.assertRaises(a.Hold):
            m.adopt_review(s,modified,meter)

    def test_no_duplicate_adoption_or_unqualified_review(self):
        s=reflective_state("M2")
        meter=a.Meter(8192)
        proposal=m.make_review(s,meter)
        adopted=m.adopt_review(s,proposal,meter)
        with self.assertRaises(a.Hold):
            m.adopt_review(adopted,proposal,meter)
        s["traces"]=[]
        self.assertIsNone(m.make_review(s,meter))


if __name__=="__main__":
    unittest.main()
