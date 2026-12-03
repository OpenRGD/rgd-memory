"""Development generator conformance, not a comparative or evaluation run."""
from collections import Counter
from copy import deepcopy
from itertools import product
from pathlib import Path
import unittest

from rgd_memory.research import mem_chr_01d5a as p
from rgd_memory.research import mem_chr_01d5b1 as g
from rgd_memory.research import mem_chr_01d2 as dep
from rgd_memory.research import mem_chr_01d3 as v
from rgd_memory.research import mem_chr_01d4 as d4

ROOT=Path(__file__).resolve().parents[1]


def fixture():
    return g.build_development_life(0,g.KINDS[0],p.ROOTS[0])


class GeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lives=g.development_cohort()
        cls.report=g.manifest(cls.lives)

    def test_exact_protocol_and_development_counts(self):
        protocol=p.read_protocol(ROOT/"research/mem_chr_01d5/protocol.json")
        self.assertFalse(protocol["comparative_execution_allowed"])
        r=self.report
        self.assertEqual((r["lives"],r["cycles"],r["checkpoints"],r["catalog_units"],r["heldout_units"]),
                         (64,768,192,768,768))
        self.assertEqual(len(r["strata"]),8)
        self.assertEqual(set(r["strata"].values()),{8})
        self.assertEqual(r["factor_records"],640)
        self.assertFalse(r["evaluation_cohort_generated"])

    def test_byte_reproducibility(self):
        second=g.development_cohort()
        self.assertEqual(g.wire(self.report),g.wire(g.manifest(second)))
        self.assertEqual(g.wire(self.lives),g.wire(second))

    def test_exact_demand_probability_tables(self):
        for cue,regime,cut in product(g.TOPICS,g.KINDS,g.CUTS):
            observed=Counter(g.demand_topic(regime,cut,cue,i) for i in range(24))
            if regime=="independent_future_demand":
                expected=dict.fromkeys(g.TOPICS,8)
            elif regime==g.KINDS[0] or (regime=="regime_shift" and cut==4):
                expected={t:18 if t==cue else 3 for t in g.TOPICS}
            else:
                expected={t:12 for t in g.TOPICS if t!=cue}
            self.assertEqual(dict(observed),expected)

    def test_demand_regime_cannot_change_observable_tape(self):
        for root in p.ROOTS:
            base,_=g.build_development_life(3,g.KINDS[0],root)
            for regime in g.KINDS[1:]:
                public,private=g.build_development_life(3,regime,root)
                self.assertEqual(g.wire(base),g.wire(public))
                self.assertEqual(private["cue_regime"],regime)

    def test_no_hidden_or_future_payload_in_policy_packet(self):
        for public,private in self.lives:
            self.assertEqual(set(public),{"profile","life","world_count","catalog","packets"})
            visible=g.wire(public)
            for field in (b'"stratum"',b'"latent_assignments"',b'"heldout"',b'"draw"',b'"cue_regime"',b'"checkpoints"'):
                self.assertNotIn(field,visible)
            for packet in public["packets"]:
                self.assertEqual(set(packet),{"cycle","scope","revision","context_changed","episode",
                                             "new_factors","eligible_refs","source_readable_refs"})
                for f in packet["new_factors"]:
                    self.assertEqual(f["capture_cycle"],packet["cycle"])
            self.assertNotIn(b'"reference_status"',visible)

    def test_distinct_and_shared_roots_and_joint_support(self):
        for kind in p.ROOTS:
            public,private=g.build_development_life(0,g.KINDS[0],kind)
            cp=private["checkpoints"][0]
            fs=cp["factors"]
            n=public["world_count"]
            y=next(q["truth"] for q in public["catalog"] if q["id"]=="y")
            if kind==p.ROOTS[0]:
                self.assertEqual(len(g.full_refs(fs)),8)
                self.assertIn(g.direct_status(n,[fs[2]],y),p.CERTAIN)
            else:
                self.assertEqual(fs[0]["roots"],fs[1]["roots"])
                self.assertEqual(fs[2]["roots"],fs[3]["roots"])
                self.assertEqual(g.direct_status(n,[fs[2]],y),"UNKNOWN")
                self.assertIn(g.direct_status(n,[fs[0],fs[2]],y),p.CERTAIN)

    def test_revisions_immutable_and_old_scope_not_retargeted(self):
        for public,private in self.lives:
            old=private["checkpoints"][0]
            new=private["checkpoints"][1]
            self.assertNotEqual(old["scope"],new["scope"])
            self.assertTrue(public["packets"][6]["context_changed"])
            self.assertTrue(g.full_refs(old["factors"]).isdisjoint(g.full_refs(new["factors"])))
            self.assertEqual(public["packets"][5]["new_factors"],[])
            self.assertEqual(public["packets"][11]["new_factors"],[])
        self.assertGreater(self.report["revision_flips_x"],0)
        self.assertLess(self.report["revision_flips_x"],64)

    def test_source_outage_not_reference_withdrawal(self):
        public,private=fixture()
        for i in (4,5,10,11):
            packet=public["packets"][i]
            self.assertLess(set(packet["source_readable_refs"]),set(packet["eligible_refs"]))
        self.assertEqual(self.report["archive_outage_cycles"],256)
        self.assertEqual(len(private["checkpoints"][-1]["factors"]),5)

    def test_heldout_semantics_distinct_and_anchor_guarantee(self):
        for public,private in self.lives:
            n=public["world_count"]
            known={q["truth"] for q in public["catalog"]}
            for cp in private["checkpoints"]:
                masks={q["truth"] for q in cp["heldout"]}
                self.assertEqual(len(masks),4)
                self.assertTrue(masks.isdisjoint(known|{((1<<n)-1)^m for m in known}))
            q=private["checkpoints"][0]["heldout"][0]
            self.assertTrue(q["anchor"])
            self.assertIn(g.direct_status(n,private["checkpoints"][0]["factors"],q["truth"]),p.CERTAIN)
        self.assertEqual(sum(self.report["heldout_reference_statuses"].values()),768)
        self.assertGreater(self.report["heldout_reference_statuses"].get("UNKNOWN",0),0)

    def test_actual_01d3_01d4_reference_interop(self):
        # Evaluator-only shape conformance, not arm input or policy execution.
        for public,private in self.lives:
            for cp in private["checkpoints"]:
                factors=tuple(dep.Factor(f["ref"],f["allowed"],tuple(f["roots"])) for f in cp["factors"])
                queries=tuple(v.Query(q["id"],q["truth"]) for q in cp["catalog_units"]+cp["heldout"])
                c=v.Catalog(cp["scope"],public["world_count"],factors,queries)
                frame=d4.exact_frame(c)
                for q in queries:
                    self.assertEqual(d4.answer(frame,q.id),
                                     g.direct_status(c.world_count,cp["factors"],q.truth))

    def test_reject_policy_hidden_fields_and_future_sources(self):
        public,private=fixture()
        for key,value in (("future",[]),("stratum",private["stratum"]),("latent",0)):
            bad=deepcopy(public)
            bad["packets"][0][key]=value
            with self.assertRaises(ValueError):
                g.validate_life(bad,private)
        bad=deepcopy(public)
        bad["packets"][0]["eligible_refs"].append(public["packets"][6]["new_factors"][0]["ref"])
        with self.assertRaises(ValueError):
            g.validate_life(bad,private)

    def test_reject_revision_and_predicate_tampering(self):
        public,private=fixture()
        bad=deepcopy(private)
        bad["checkpoints"][1]["factors"]=deepcopy(bad["checkpoints"][0]["factors"])
        with self.assertRaises(ValueError):
            g.validate_life(public,bad)
        bad=deepcopy(private)
        bad["checkpoints"][0]["heldout"][0]["truth"]=public["catalog"][0]["truth"]
        with self.assertRaises(ValueError):
            g.validate_life(public,bad)

    def test_manifest_binds_separate_byte_objects(self):
        by_id={x["life"]:x for x in self.report["files"]}
        for public,private in self.lives:
            row=by_id[public["life"]]
            self.assertEqual(row["policy_sha256"],g.sha(g.wire(public)+b"\n"))
            self.assertEqual(row["evaluator_sha256"],g.sha(g.wire(private)+b"\n"))
            self.assertNotEqual(row["policy_sha256"],row["evaluator_sha256"])

    def test_only_development_slots_and_rng_domains(self):
        for slot in (-1,64,True):
            with self.assertRaises(ValueError):
                g.build_development_life(slot,g.KINDS[0],p.ROOTS[0])
        with self.assertRaises(ValueError):
            g.rng_for(0,"evaluation")


if __name__=="__main__":
    unittest.main()
