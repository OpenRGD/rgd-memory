"""01D.3 independent finite checks and adversarial reflective boundaries."""
from dataclasses import replace
from fractions import Fraction
import unittest

from rgd_memory.research import mem_chr_01d2 as dep
from rgd_memory.research import mem_chr_01d3 as m


def fixture():
    # 3 binary variables x/y/z, z unconstrained in all qualified worlds.
    c = m.Catalog("synthetic:context@1", 8, (
        dep.Factor("A@1", 0xAA, ("raw@1",)),
        dep.Factor("B@1", 0xAA, ("raw@1",)),
        dep.Factor("C@1", 0xCC, ("sensor@1",))), (
        m.Query("trace", 0xAA), m.Query("outcome", 0xCC),
        m.Query("joint", 0x88), m.Query("hypothesis", 0xF0)))
    d = m.initial_demand(c, (("trace", 2), ("outcome", 5), ("joint", 0), ("hypothesis", 0)))
    episode = m.Episode("episode@1", 1, ("A@1", "raw@1", "C@1", "sensor@1"),
                        "fixture selected an action", "fixture recorded outcome",
                        "fixture trace records the input condition")
    j = m.new_journal(c, episode)
    review = m.Review("review@1", episode.ref, 5, None, "REVIEW_COMPLETED",
                      ("A@1", "raw@1", "C@1", "sensor@1"),
                      (m.Artifact("TAG", "revisit trace", "trace"),
                       m.Artifact("REMINDER", "inspect joint dependency", "joint"),
                       m.Artifact("LESSON_CANDIDATE", "test alternative explanation", "hypothesis")),
                      (("trace", 8), ("joint", 4), ("hypothesis", 3)))
    return c, d, j, review


def reviewed():
    c, d, j, r = fixture()
    j = m.append_review(c, j, r, c.refs)
    decision = m.Decision(d, r, 6, r.suggestions)
    return c, d, j, r, decision


def direct_status(c, q, absent):
    worlds = set(range(c.world_count))
    for f in c.factors:
        if f.requirements.isdisjoint(absent):
            worlds &= {i for i in range(c.world_count) if f.allowed & (1 << i)}
    values = {bool(q.truth & (1 << i)) for i in worlds}
    return {frozenset(): "INCONSISTENT_INPUT", frozenset({True}): "PROVED_TRUE",
            frozenset({False}): "PROVED_FALSE", frozenset({True, False}): "UNKNOWN"}[frozenset(values)]


class InformationValueTests(unittest.TestCase):
    def test_loss_matches_direct_oracle_all_subsets_and_monotonicity(self):
        c, d, _, _ = fixture()
        model = m.ValueModel(c)
        weights = dict(d.weights)
        values = {}
        for absent in dep.subsets(c.refs):
            full = {q.id: direct_status(c, q, frozenset()) for q in c.queries}
            after = {q.id: direct_status(c, q, absent) for q in c.queries}
            expected = sum(weights[q] for q in full if full[q] in dep.CERTAIN and after[q] == "UNKNOWN")
            result = model.loss(d, absent)
            self.assertEqual(dict(result.statuses), after)
            self.assertEqual(result.weighted, expected)
            values[absent] = expected
        self.assertEqual(len(values), 32)
        for a, va in values.items():
            for b, vb in values.items():
                if a <= b:
                    self.assertLessEqual(va, vb)

    def test_zero_weight_does_not_hide_lost_query(self):
        c, d, _, _ = fixture()
        lost = m.ValueModel(c).loss(d, frozenset({"raw@1"}))
        self.assertEqual(lost.weighted, 2)
        self.assertEqual(set(lost.lost), {"trace", "joint"})
        self.assertEqual(lost.unknown_full, ("hypothesis",))

    def test_context_dependent_marginal_and_shared_root(self):
        c, d, _, _ = fixture()
        model = m.ValueModel(c)
        self.assertEqual(model.marginal(d, frozenset(), "A@1"), 0)
        self.assertEqual(model.marginal(d, frozenset({"B@1"}), "A@1"), 2)
        self.assertEqual(model.marginal(d, frozenset(), "raw@1"), 2)
        self.assertEqual(model.marginal(d, frozenset({"raw@1"}), "A@1"), 0)

    def test_non_submodular_and_non_supermodular_examples(self):
        # Both factors jointly eliminate bad worlds vs either suffices.
        conjunct = m.Catalog("and", 3, (dep.Factor("A", 6), dep.Factor("B", 5)), (m.Query("q", 4),))
        alternate = m.Catalog("or", 2, (dep.Factor("A", 2), dep.Factor("B", 2)), (m.Query("q", 2),))
        for c, first, second in ((conjunct, 5, 0), (alternate, 0, 5)):
            d = m.initial_demand(c, (("q", 5),))
            model = m.ValueModel(c)
            self.assertEqual(model.marginal(d, frozenset(), "A"), first)
            self.assertEqual(model.marginal(d, frozenset({"B"}), "A"), second)

    def test_inconsistent_refuses_score(self):
        c = m.Catalog("conflict", 2, (dep.Factor("A", 1), dep.Factor("B", 2)), (m.Query("q", 2),))
        d = m.initial_demand(c, (("q", 0),))
        with self.assertRaises(ValueError):
            m.ValueModel(c).loss(d)

    def test_review_changes_priorities_not_truth_or_age(self):
        c, d, j, r, decision = reviewed()
        revised = m.adopt_demand(c, d, j, decision, c.refs)
        model = m.ValueModel(c)
        self.assertEqual(model.loss(d).statuses, model.loss(revised).statuses)
        self.assertEqual(model.loss(revised).unknown_full, ("hypothesis",))
        self.assertEqual(model.marginal(d, frozenset(), "raw@1"), 2)
        self.assertEqual(model.marginal(revised, frozenset(), "raw@1"), 12)
        args = dict(captured_step=1, now_step=21, half_life_steps=4, initial_salience=2)
        old = m.retention_index(model, d, frozenset(), "raw@1", **args)
        new = m.retention_index(model, revised, frozenset(), "raw@1", **args)
        self.assertEqual(old.age_steps, new.age_steps)
        self.assertEqual(old.decayed_salience, Fraction(1, 16))
        self.assertEqual(old.decayed_salience, new.decayed_salience)
        self.assertEqual(new.index - old.index, 10)

    def test_expected_gain_exact_and_changes_after_review(self):
        c, d, j, r, decision = reviewed()
        model = m.ValueModel(c)
        revised = m.adopt_demand(c, d, j, decision, c.refs)
        absent = frozenset({"raw@1"})
        scenarios = (m.Scenario(absent, Fraction(1, 2)), m.Scenario(frozenset(), Fraction(1, 2)))
        old = m.expected_retrieval(model, d, absent, absent, scenarios, 4)
        new = m.expected_retrieval(model, revised, absent, absent, scenarios, 4)
        self.assertEqual((old.expected_gain, old.net), (Fraction(1), Fraction(-3)))
        self.assertEqual((new.expected_gain, new.net), (Fraction(6), Fraction(2)))
        self.assertEqual(model.loss(revised, absent).statuses, model.loss(d, absent).statuses)
        self.assertLessEqual(new.expected_gain, new.current_loss)

    def test_unknown_reference_has_no_restoration_gain(self):
        c, _, _, _ = fixture()
        d = m.initial_demand(c, (("trace", 0), ("outcome", 0), ("joint", 0), ("hypothesis", 100)))
        model = m.ValueModel(c)
        absent = frozenset({"raw@1"})
        v = m.expected_retrieval(model, d, absent, absent, (m.Scenario(absent, Fraction(1)),), 1)
        self.assertEqual(v.expected_gain, 0)
        self.assertEqual(v.net, -1)

    def test_retrieval_rejects_unauthorized_and_bad_distribution(self):
        c, d, _, _ = fixture()
        model = m.ValueModel(c)
        absent = frozenset({"raw@1"})
        for recoverable, outcomes in (
            (frozenset(), (m.Scenario(absent, Fraction(1)),)),
            (absent, (m.Scenario(absent, Fraction(1, 2)),)),
            (absent, (m.Scenario(absent, 1.0),)),
            (absent, (m.Scenario(absent, Fraction(0)), m.Scenario(frozenset(), Fraction(1)))),
            (absent, (m.Scenario(absent, Fraction(1, 2)), m.Scenario(absent, Fraction(1, 2)))),
            (frozenset({"other"}), (m.Scenario(frozenset(), Fraction(1)),)),
        ):
            with self.subTest(outcomes=outcomes), self.assertRaises(ValueError):
                m.expected_retrieval(model, d, absent, recoverable, outcomes, 0)

    def test_mandatory_preservation_separate_and_bounds(self):
        c, d, _, _ = fixture()
        model = m.ValueModel(c)
        args = dict(captured_step=1, now_step=21, half_life_steps=4, initial_salience=0)
        score = m.retention_index(model, d, frozenset(), "A@1", mandatory=frozenset({"A@1"}), **args)
        self.assertTrue(score.mandatory_preservation)
        self.assertEqual(score.index, 0)
        with self.assertRaises(ValueError):
            m.retention_index(model, d, frozenset({"A@1"}), "B@1", mandatory=frozenset({"A@1"}), **args)
        for delta in ({"now_step": 0}, {"half_life_steps": 0}, {"initial_salience": True}):
            with self.assertRaises(ValueError):
                m.retention_index(model, d, frozenset(), "A@1", **dict(args, **delta))

    def test_scope_and_weight_bounds(self):
        c, d, _, _ = fixture()
        with self.assertRaises(ValueError):
            m.ValueModel(replace(c, scope="different")).loss(d)
        with self.assertRaises(ValueError):
            m.initial_demand(c, tuple((q.id, 101) for q in c.queries))
        with self.assertRaises(ValueError):
            m.initial_demand(c, (("trace", 2),))
        with self.assertRaises(ValueError):
            m.ValueModel(c).loss(d, frozenset({"unknown"}))


class ReflectiveReviewTests(unittest.TestCase):
    def test_append_is_immutable_and_requires_separate_adoption(self):
        c, d, j, r = fixture()
        after = m.append_review(c, j, r, c.refs)
        self.assertEqual(j.reviews, ())
        self.assertEqual(after.episode, j.episode)
        self.assertEqual(dict(d.weights)["trace"], 2)
        revised = m.adopt_demand(c, d, after, m.Decision(d, r, 6, (("trace", 8),)), c.refs)
        self.assertEqual(dict(revised.weights)["trace"], 8)
        self.assertEqual(dict(revised.weights)["joint"], 0)

    def test_multiple_reviews_replace_without_self_amplification(self):
        c, d, j, r, first = reviewed()
        d1 = m.adopt_demand(c, d, j, first, c.refs)
        r2 = replace(r, ref="review@2", predecessor=r.ref, step=12,
                     artifacts=(m.Artifact("RETROSPECTIVE_INTERPRETATION", "revise candidate", "trace"),
                                m.Artifact("REMINDER", "review joint", "joint")),
                     suggestions=(("trace", 6), ("joint", 6)))
        j2 = m.append_review(c, j, r2, c.refs)
        d2 = m.adopt_demand(c, d1, j2, m.Decision(d1, r2, 13, r2.suggestions), c.refs)
        self.assertEqual(dict(d2.weights)["trace"], 6)
        self.assertEqual(dict(d2.weights)["joint"], 6)
        self.assertEqual(j2.reviews, (r, r2))
        self.assertEqual(j2.episode.recorded_reason, j.episode.recorded_reason)
        self.assertEqual(len(d2.adopted), 2)
        self.assertEqual(d2.dependencies, frozenset(j.episode.trace_refs))
        self.assertEqual(m.ValueModel(c).loss(d).statuses, m.ValueModel(c).loss(d2).statuses)

    def test_no_backdating_or_retargeting(self):
        c, _, j, r = fixture()
        for bad in (replace(r, step=1), replace(r, subject="other"), replace(r, predecessor="foreign")):
            with self.assertRaises(ValueError):
                m.append_review(c, j, bad, c.refs)

    def test_review_requires_readable_source_and_bound_topic(self):
        c, _, j, r = fixture()
        with self.assertRaises(ValueError):
            m.append_review(c, j, r, c.refs - {"raw@1"})
        with self.assertRaises(ValueError):
            m.append_review(c, j, replace(r, evidence=("B@1",)), c.refs)
        with self.assertRaises(ValueError):
            m.append_review(c, j, replace(r, artifacts=(m.Artifact("FACT", "bad", "trace"),)), c.refs)
        with self.assertRaises(ValueError):
            m.append_review(c, j, replace(r, artifacts=(m.Artifact("TAG", "bad", "new-query"),)), c.refs)

    def test_review_requires_complete_shared_root_closure(self):
        c, _, j, r = fixture()
        with self.assertRaises(ValueError):
            m.append_review(c, j, replace(r, evidence=("A@1",)), c.refs)
        with self.assertRaises(ValueError):
            m.new_journal(c, replace(j.episode, trace_refs=("A@1",)))
        r1 = replace(r, evidence=r.evidence + ("B@1",))
        j1 = m.append_review(c, j, r1, c.refs)
        r2 = replace(r, ref="review@2", predecessor=r1.ref, step=12)
        with self.assertRaises(ValueError):
            m.append_review(c, j1, r2, c.refs - {"B@1"})

    def test_prior_adopted_demand_dependencies_are_rechecked(self):
        c, d, j, r, decision = reviewed()
        r1 = replace(r, evidence=r.evidence + ("B@1",))
        j1 = m.new_journal(c, j.episode)
        j1 = m.append_review(c, j1, r1, c.refs)
        d1 = m.adopt_demand(c, d, j1, m.Decision(d, r1, 6, r1.suggestions), c.refs)
        self.assertIn("B@1", d1.dependencies)
        ep2 = replace(j.episode, ref="episode@2")
        j2 = m.new_journal(c, ep2)
        r2 = replace(r, subject=ep2.ref, ref="other-review@1", step=12)
        j2 = m.append_review(c, j2, r2, c.refs)
        with self.assertRaises(ValueError):
            m.adopt_demand(c, d1, j2, m.Decision(d1, r2, 13, r2.suggestions),
                           c.refs - {"B@1"})

    def test_aborted_or_inconclusive_not_adoptable(self):
        c, d, j, r = fixture()
        for outcome in ("REVIEW_ABORTED", "REVIEW_INCONCLUSIVE"):
            with self.assertRaises(ValueError):
                m.append_review(c, j, replace(r, outcome=outcome), c.refs)
            local = replace(r, outcome=outcome, suggestions=())
            appended = m.append_review(c, j, local, c.refs)
            with self.assertRaises(ValueError):
                m.adopt_demand(c, d, appended, m.Decision(d, local, 6, (("trace", 8),)), c.refs)

    def test_adoption_rejects_stale_scope_review_policy_and_withdrawal(self):
        c, d, j, r, decision = reviewed()
        d1 = m.adopt_demand(c, d, j, decision, c.refs)
        with self.assertRaises(ValueError):
            m.adopt_demand(c, d1, j, decision, c.refs)
        with self.assertRaises(ValueError):
            m.adopt_demand(c, d1, j, replace(decision, prior=d1, step=7), c.refs)
        with self.assertRaises(ValueError):
            m.adopt_demand(c, d, j, decision, c.refs - {"raw@1"})
        for bad in (replace(decision, step=4), replace(decision, approved=(("trace", 9),)),
                    replace(decision, review=replace(r, artifacts=r.artifacts[:-1]))):
            with self.assertRaises(ValueError):
                m.adopt_demand(c, d, j, bad, c.refs)
        with self.assertRaises(ValueError):
            m.adopt_demand(replace(c, scope="changed"), d, j, decision, c.refs)

    def test_original_reason_missing_is_not_invented_by_review(self):
        c, _, j, r = fixture()
        j0 = m.new_journal(c, replace(j.episode, recorded_reason=None))
        j1 = m.append_review(c, j0, r, c.refs)
        self.assertIsNone(j1.episode.recorded_reason)
        self.assertEqual(j1.episode, j0.episode)


if __name__ == "__main__":
    unittest.main()
