"""A/B/C finite characterization and guard tests. No real owner integration."""
from dataclasses import replace
from itertools import product
import unittest

from rgd_memory.research import mem_chr_01d2 as dep
from rgd_memory.research import mem_chr_01d3 as v
from rgd_memory.research import mem_chr_01d4 as m


def fixture():
    c = v.Catalog("synthetic:lab@1", 8, (
        dep.Factor("A@1", 0xAA, ("raw@1",)),
        dep.Factor("B@1", 0xAA, ("raw@1",)),
        dep.Factor("C@1", 0xCC, ("sensor@1",))), (
        v.Query("trace", 0xAA), v.Query("outcome", 0xCC),
        v.Query("joint", 0x88), v.Query("hypothesis", 0xF0)))
    d = v.initial_demand(c, (("trace", 2), ("outcome", 5), ("joint", 4), ("hypothesis", 0)))
    frame = m.exact_frame(c)
    ep = v.Episode("episode@1", 20, ("A@1", "raw@1", "C@1", "sensor@1"),
                   "fixture action", "fixture outcome", "documented reason, not causal truth")
    j = v.new_journal(c, ep)
    review = v.Review("review@1", ep.ref, 24, None, "REVIEW_COMPLETED", ep.trace_refs,
                      (v.Artifact("TAG", "revisit trace", "trace"),
                       v.Artifact("REMINDER", "inspect relation", "joint"),
                       v.Artifact("LESSON_CANDIDATE", "test explanation", "hypothesis")),
                      (("trace", 8), ("joint", 7), ("hypothesis", 5)))
    return c, d, frame, j, review


def reviewed():
    c, d, f, j, r = fixture()
    j1 = m.append_review(c, f, j, r)
    return c, d, f, j1, r


class ProgressiveTests(unittest.TestCase):
    def test_exact_and_nested_payload_bits(self):
        c, d, f, _, _ = fixture()
        self.assertEqual(m.payload_bits(f), 24)
        self.assertEqual(m.assess(c, f, d)["weighted_loss"], 0)
        a = m.coarsen(f, "A@1", 2)
        b = m.coarsen(a, "B@1", 2)
        self.assertEqual((m.payload_bits(a), m.payload_bits(b)), (20, 16))
        self.assertEqual(m.answer(a, "trace"), "PROVED_TRUE")
        self.assertEqual(m.answer(b, "trace"), "UNKNOWN")
        self.assertEqual(m.assess(c, b, d)["lost"], ["trace", "joint"])
        self.assertEqual(m.assess(c, b, d)["weighted_loss"], 6)
        self.assertEqual(m.answer(f, "trace"), "PROVED_TRUE")

    def test_cold_warm_preserves_payload_precision(self):
        c, d, f, _, _ = fixture()
        cold = m.move(f, "C@1", "COLD")
        self.assertEqual(m.payload_bits(cold), m.payload_bits(f))
        self.assertEqual(m.answer(cold, "outcome"), "UNKNOWN")
        self.assertEqual(m.move(cold, "C@1", "HOT"), f)
        coarse = m.coarsen(f, "C@1", 4)
        self.assertEqual(m.move(m.move(coarse, "C@1", "COLD"), "C@1", "HOT"), coarse)

    def test_eviction_and_shared_root_recovery(self):
        c, d, f, _, _ = fixture()
        gone = m.evict(f, "raw@1")
        self.assertEqual(m.assess(c, gone, d)["lost"], ["trace", "joint"])
        self.assertEqual(m.payload_bits(gone), 24)  # root cost unmodeled
        with self.assertRaises(ValueError):
            m.move(gone, "raw@1", "HOT")
        with self.assertRaises(ValueError):
            m.restore(c, gone, "raw@1", frozenset())
        self.assertEqual(m.restore(c, gone, "raw@1", frozenset({"raw@1"})), f)

    def test_restoration_of_factor_requires_complete_permitted_bundle(self):
        c, d, f, _, _ = fixture()
        degraded = m.coarsen(f, "A@1", 2)
        with self.assertRaises(ValueError):
            m.restore(c, degraded, "A@1", frozenset({"A@1"}))
        self.assertEqual(m.restore(c, degraded, "A@1", frozenset({"A@1", "raw@1"})), f)
        with self.assertRaises(ValueError):
            m.coarsen(degraded, "A@1", 1)

    def test_mandatory_local_eviction_block(self):
        c, d, f, _, _ = fixture()
        with self.assertRaises(ValueError):
            m.evict(f, "raw@1", frozenset({"raw@1"}))
        with self.assertRaises(ValueError):
            m.evict(f, "raw@1", frozenset({"foreign"}))
        with self.assertRaises(ValueError):
            m.evict(f, "raw@1", frozenset({"A@1"}))

    def test_exhaustive_progressive_set_soundness(self):
        checks = 0
        for mask, truth in product(range(1, 16), range(16)):
            c = v.Catalog("exhaustive", 4, (dep.Factor("A", mask),), (v.Query("q", truth),))
            d = v.initial_demand(c, (("q", 1),))
            f = m.exact_frame(c)
            original = {i for i in range(4) if mask & (1 << i)}
            previous = original
            loss = 0
            for width in (2, 4):
                f = m.coarsen(f, "A", width)
                # Independent block construction by integer partition.
                actual = {j for j in range(4) if any(i//width == j//width for i in original)}
                decoded = {i for i in range(4) if m.local_worlds(f) & (1 << i)}
                self.assertEqual(decoded, actual)
                self.assertLessEqual(previous, decoded)
                values = {bool(truth & (1 << i)) for i in actual}
                status = {frozenset({True}): "PROVED_TRUE", frozenset({False}): "PROVED_FALSE",
                          frozenset({True, False}): "UNKNOWN"}[frozenset(values)]
                self.assertEqual(m.answer(f, "q"), status)
                result = m.assess(c, f, d)
                self.assertGreaterEqual(result["weighted_loss"], loss)
                self.assertEqual(m.payload_bits(f), 4//width)
                previous, loss = decoded, result["weighted_loss"]
                checks += 1
        self.assertEqual(checks, 480)

    def test_pure_evictions_match_01d3_value(self):
        c, d, f, _, _ = fixture()
        model = v.ValueModel(c)
        for absent in dep.subsets(c.refs):
            local = f
            for r in sorted(absent):
                local = m.evict(local, r)
            result = m.assess(c, local, d)
            ref = model.loss(d, absent)
            self.assertEqual(result["online"], dict(ref.statuses))
            self.assertEqual(result["weighted_loss"], ref.weighted)

    def test_unsound_and_inconsistent_reference_rejected(self):
        c, d, f, _, _ = fixture()
        bad = m.replace_slot(f, m.Slot("A@1", "HOT", 1, 0))
        with self.assertRaises(ValueError):
            m.assess(c, bad, d)
        conflict = v.Catalog("conflict", 2, (dep.Factor("A", 0),), (v.Query("q", 2),))
        with self.assertRaises(ValueError):
            m.assess(conflict, m.exact_frame(conflict), v.initial_demand(conflict, (("q", 1),)))

    def test_forged_exact_and_coarse_masks_fail_source_binding(self):
        c, d, f, j, r = fixture()
        forged = m.replace_slot(f, m.Slot("A@1", "HOT", 1, 0xFF))
        with self.assertRaises(ValueError):
            m.assess(c, forged, d)
        with self.assertRaises(ValueError):
            m.append_review(c, forged, j, r)
        # C's width-two encoding is 0b1010, not every block.
        coarse = m.coarsen(f, "C@1", 2)
        forged_coarse = m.replace_slot(coarse, m.Slot("C@1", "COLD", 2, 0b1111))
        with self.assertRaises(ValueError):
            m.assess(c, forged_coarse, d)

    def test_bad_width_and_foreign_source(self):
        c, d, f, _, _ = fixture()
        for width in (0, 1, 3, 16, True):
            with self.assertRaises(ValueError):
                m.coarsen(f, "A@1", width)
        with self.assertRaises(ValueError):
            m.restore(replace(c, scope="other"), m.evict(f, "A@1"), "A@1", c.refs)

    def test_requalification_drops_held_root_and_derivatives(self):
        c, d, f, _, _ = fixture()
        new, local = m.requalify(c, f, "scope@2", c.refs - {"raw@1"}, frozenset({"outcome", "hypothesis"}))
        self.assertEqual(new.refs, frozenset({"C@1", "sensor@1"}))
        self.assertEqual({s.ref for s in local.slots}, new.refs)
        self.assertEqual(m.answer(local, "trace"), "ACCESS_DENIED")
        self.assertEqual(m.answer(local, "outcome"), "PROVED_TRUE")
        with self.assertRaises(ValueError):
            m.assess(new, local, d)
        with self.assertRaises(ValueError):
            m.restore(c, local, "raw@1", c.refs)
        self.assertEqual(m.requalify(c, f, "scope@3", c.refs, frozenset()), (None, None))


class ReflectionTests(unittest.TestCase):
    def test_review_adoption_preserves_episode_and_truth(self):
        c, d, f, j, r = fixture()
        j1 = m.append_review(c, f, j, r)
        revised = m.adopt_review(c, f, d, j1, v.Decision(d, r, 25, r.suggestions))
        self.assertEqual(j.episode, j1.episode)
        self.assertEqual(j.reviews, ())
        self.assertEqual(m.assess(c, f, revised)["online"], m.assess(c, f, d)["online"])
        self.assertEqual(dict(revised.weights)["trace"], 8)
        self.assertEqual(m.answer(f, "hypothesis"), "UNKNOWN")

    def test_incomplete_precision_or_root_holds_review(self):
        c, d, f, j, r = fixture()
        for bad in (m.coarsen(f, "A@1", 2), m.move(f, "A@1", "COLD"), m.evict(f, "raw@1")):
            with self.assertRaises(ValueError):
                m.append_review(c, bad, j, r)

    def test_adopted_demand_held_on_degradation_then_requalified_locally(self):
        c, d, f, j, r = reviewed()
        revised = m.adopt_review(c, f, d, j, v.Decision(d, r, 25, r.suggestions))
        degraded = m.coarsen(f, "A@1", 2)
        self.assertEqual(m.effective_demand(c, degraded, d, revised), (d, "HOLD_REVALIDATION"))
        with self.assertRaises(ValueError):
            m.assess(c, degraded, revised)
        self.assertEqual(m.assess(c, degraded, d)["weighted_loss"], 0)
        repaired = m.restore(c, degraded, "A@1", c.refs)
        self.assertEqual(m.effective_demand(c, repaired, d, revised),
                         (revised, "CURRENT_LOCAL_CANDIDATE"))
        self.assertEqual(m.answer(degraded, "trace"), "PROVED_TRUE")  # B still supports answer

    def test_review_replay_scope_change_and_inaccessible_adoption(self):
        c, d, f, j, r = reviewed()
        with self.assertRaises(ValueError):
            m.append_review(c, f, j, r)
        with self.assertRaises(ValueError):
            m.adopt_review(c, m.move(f, "C@1", "COLD"), d, j, v.Decision(d, r, 25, r.suggestions))
        new, local = m.requalify(c, f, "new", c.refs, frozenset(q.id for q in c.queries))
        with self.assertRaises(ValueError):
            m.adopt_review(new, local, d, j, v.Decision(d, r, 25, r.suggestions))


class CycleTests(unittest.TestCase):
    def observe(self, mask, proposed=True):
        c, d, f, j, r = reviewed()
        obs = m.Observation(f.context, 30, dep.Factor("D@1", mask, ("new-root@1",)))
        return (c, d, f, j, r), m.validate_with_observation(c, f, j, "hypothesis", proposed, obs, "scope@2")

    def test_separate_observation_supports_candidate(self):
        (c, d, f, j, r), (new, local, verdict) = self.observe(0xF0)
        self.assertEqual(verdict.outcome, "SUPPORTED_IN_FIXTURE")
        self.assertEqual(m.answer(f, "hypothesis"), "UNKNOWN")
        self.assertEqual(m.answer(local, "hypothesis"), "PROVED_TRUE")
        self.assertFalse(verdict.physical_verified or verdict.history_committed)
        self.assertEqual(new.factors[:-1], c.factors)
        with self.assertRaises(ValueError):
            m.assess(new, local, d)

    def test_refutation_unknown_and_conflict_separate(self):
        for mask, expected in ((0x0F, "REFUTED_IN_FIXTURE"), (0xFF, "UNRESOLVED"), (0x55, "CONFLICT_RECOMPUTE")):
            _, (_, _, verdict) = self.observe(mask)
            self.assertEqual(verdict.outcome, expected)

    def test_new_source_cannot_be_same_root_or_old_context(self):
        c, d, f, j, r = reviewed()
        for obs in (m.Observation(f.context, 30, dep.Factor("D@1", 0xF0, ("raw@1",))),
                    m.Observation(f.context, 30, dep.Factor("A@1", 0xF0, ("new-root@1",))),
                    m.Observation(f.context, 30, dep.Factor("D@1", 0xF0)),
                    m.Observation(f.context, 24, dep.Factor("D@1", 0xF0, ("new-root@1",))),
                    m.Observation(replace(f.context, scope="old"), 30, dep.Factor("D@1", 0xF0, ("new-root@1",)))):
            with self.assertRaises(ValueError):
                m.validate_with_observation(c, f, j, "hypothesis", True, obs, "scope@2")

    def test_observation_does_not_hydrate_unrelated_old_factor(self):
        c, d, f, j, r = reviewed()
        cold = m.move(f, "B@1", "COLD")  # not needed by supplied review
        obs = m.Observation(cold.context, 30, dep.Factor("D@1", 0xF0, ("new-root@1",)))
        new, local, verdict = m.validate_with_observation(c, cold, j, "hypothesis", True, obs, "scope@2")
        self.assertEqual(m.get_slot(local, "B@1").tier, "COLD")
        self.assertEqual(verdict.outcome, "SUPPORTED_IN_FIXTURE")

    def test_two_cycles_and_prior_reason_immutable(self):
        (c, d, f, j, r), (new, local, verdict) = self.observe(0xF0)
        ep2 = v.Episode("episode@2", 30, ("D@1", "new-root@1"), "second fixture action",
                        "second recorded outcome", None)
        j2 = v.new_journal(new, ep2)
        r2 = v.Review("review@2", ep2.ref, 34, None, "REVIEW_COMPLETED", ep2.trace_refs,
                      (v.Artifact("HYPOTHESIS", "candidate opposite explanation", "hypothesis"),),
                      (("hypothesis", 5),))
        j2 = m.append_review(new, local, j2, r2)
        obs2 = m.Observation(local.context, 40, dep.Factor("E@1", 0xF0, ("other-root@1",)))
        final, local2, result = m.validate_with_observation(new, local, j2, "hypothesis", False, obs2, "scope@3")
        self.assertEqual(result.outcome, "REFUTED_IN_FIXTURE")
        self.assertEqual(m.answer(local2, "hypothesis"), "PROVED_TRUE")
        self.assertEqual(j2.episode.recorded_reason, None)
        self.assertEqual(j.episode.recorded_reason, "documented reason, not causal truth")
        self.assertEqual(final.factors[:3], c.factors)

    def test_old_knowledge_alone_not_independent_validation(self):
        c, d, f, j, r = reviewed()
        r2 = replace(r, artifacts=(v.Artifact("HYPOTHESIS", "candidate input", "trace"),),
                     suggestions=(("trace", 8),))
        j2 = m.append_review(c, f, v.new_journal(c, j.episode), r2)
        obs = m.Observation(f.context, 30, dep.Factor("D@1", 0xFF, ("new-root@1",)))
        _, _, result = m.validate_with_observation(c, f, j2, "trace", True, obs, "scope@2")
        self.assertEqual(result.combined_status, "PROVED_TRUE")
        self.assertEqual(result.outcome, "UNRESOLVED")

    def test_no_review_or_withdrawn_context_cannot_validate(self):
        c, d, f, j, r = reviewed()
        obs = m.Observation(f.context, 30, dep.Factor("D@1", 0xF0, ("new-root@1",)))
        for frame, journal in ((f, v.new_journal(c, j.episode)), (m.evict(f, "raw@1"), j)):
            with self.assertRaises(ValueError):
                m.validate_with_observation(c, frame, journal, "hypothesis", True, obs, "scope@2")


if __name__ == "__main__":
    unittest.main()
