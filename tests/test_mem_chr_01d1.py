"""Exhaustive bounded mathematical checks, not a comparative study rerun."""
import json
from itertools import product
from pathlib import Path
import unittest

from rgd_memory.research import mem_chr_01d1 as m

ROOT = Path(__file__).resolve().parents[1]
U = frozenset(product((0, 1), repeat=2))
SETS = tuple(m.subsets(sorted(U)))
PREDICATES = SETS
X = frozenset(w for w in U if w[0] == 1)
Y = frozenset(w for w in U if w[1] == 1)
JOINT = frozenset({(1, 1)})


class InformationLossConformance(unittest.TestCase):
    def test_p1_all_nonempty_subset_pairs_all_boolean_predicates(self):
        checks = 0
        for w in SETS:
            if not w:
                continue
            for v in SETS:
                if not w <= v:
                    continue
                for q in PREDICATES:
                    a, b = m.image_set(w, q), m.image_set(v, q)
                    self.assertLessEqual(a, b)
                    if len(b) == 1:
                        self.assertEqual(a, b)
                    self.assertIn(m.width_loss(a, b), (0, 1))
                    checks += 1
        self.assertEqual(checks, 1040)

    def test_chain_additivity_and_at_most_one_loss(self):
        checks = 0
        for w in SETS:
            if not w:
                continue
            for v in SETS:
                if not w <= v:
                    continue
                for z in SETS:
                    if not v <= z:
                        continue
                    for q in PREDICATES:
                        a, b, c = (m.image_set(s, q) for s in (w, v, z))
                        total = m.width_loss(a, b) + m.width_loss(b, c)
                        self.assertEqual(total, m.width_loss(a, c))
                        self.assertLessEqual(total, 1)
                        checks += 1
        self.assertEqual(checks, 2800)

    def test_inconsistency_is_not_vacuous_certainty(self):
        self.assertEqual(m.label(m.image_set(frozenset(), JOINT)), "INCONSISTENT_INPUT")
        with self.assertRaises(ValueError):
            m.width_loss(frozenset(), frozenset({True}))
        with self.assertRaises(ValueError):
            m.width_loss(frozenset({True, False}), frozenset({True}))

    def test_exact_marginals_are_sound_but_not_universally_sufficient(self):
        for w in SETS:
            relaxed = m.marginal_relaxation(w)
            self.assertLessEqual(w, relaxed)
            for q in PREDICATES:
                self.assertLessEqual(m.image_set(w, q), m.image_set(relaxed, q))
        exclusive = frozenset({(0, 1), (1, 0)})
        self.assertEqual(m.marginal_key(exclusive), m.marginal_key(U))
        self.assertEqual(m.label(m.image_set(exclusive, JOINT)), "PROVED_FALSE")
        self.assertEqual(m.label(m.image_set(U, JOINT)), "UNKNOWN")

    def test_fibers_are_query_relative(self):
        self.assertEqual(m.fiber_conflicts(SETS, m.marginal_key, (X, Y)), [])
        self.assertTrue(m.fiber_conflicts(SETS, m.marginal_key, (X, Y, JOINT)))
        self.assertEqual(m.fiber_conflicts(SETS, lambda w: m.signature(w, (X, Y, JOINT)),
                                           (X, Y, JOINT)), [])

    def test_signature_class_counts_and_bit_bound(self):
        self.assertEqual(m.signature_bound(SETS, (X, Y)), (10, 4))
        singleton_queries = tuple(frozenset({w}) for w in sorted(U))
        self.assertEqual(m.signature_bound(SETS, singleton_queries), (16, 4))
        self.assertEqual(m.signature_bound([w for w in SETS if w], singleton_queries), (15, 4))
        self.assertEqual(m.signature_bound(SETS, ()), (1, 0))

    def test_all_membership_queries_reconstruct_world_set(self):
        keys = sorted(U)
        queries = tuple(frozenset({w}) for w in keys)
        for w in SETS:
            reconstructed = frozenset(k for k, image in zip(keys, m.signature(w, queries))
                                      if True in image)
            self.assertEqual(reconstructed, w)

    def test_withdrawal_can_distinguish_identical_current_answers(self):
        u = frozenset({0, 1})
        a, b0, b1 = frozenset({1}), u, frozenset({1})
        before0 = m.eligible_worlds(u, [a, b0])
        before1 = m.eligible_worlds(u, [a, b1])
        self.assertEqual(before0, before1)
        self.assertEqual(m.signature(before0, (a,)), m.signature(before1, (a,)))
        self.assertEqual(m.label(m.image_set(m.eligible_worlds(u, [b0]), a)), "UNKNOWN")
        self.assertEqual(m.label(m.image_set(m.eligible_worlds(u, [b1]), a)), "PROVED_TRUE")

    def test_withdrawal_monotonicity_for_fixed_constraints(self):
        constraints = (X, Y, JOINT)
        full = m.eligible_worlds(U, constraints)
        for retained in m.subsets(constraints):
            self.assertLessEqual(full, m.eligible_worlds(U, retained))

    def test_new_constraint_is_not_the_same_as_decay(self):
        self.assertFalse(X <= Y)
        self.assertFalse(Y <= X)
        self.assertEqual(m.eligible_worlds(U, (X, Y)), JOINT)

    def test_retained_01c_reexpression_no_engine_run(self):
        raw = json.loads((ROOT / "research/mem_chr_01c/runs/46857098359-1/results.json").read_bytes())
        rows = raw["rows"]
        oracle = [r for r in rows if r["method"] == "B0"]
        self.assertEqual(len(oracle), 57)
        certain = {"PROVED_TRUE", "PROVED_FALSE"}
        n = sum(r["status"] in certain for r in oracle)
        self.assertEqual(n, 40)
        self.assertEqual(sum(r["status"] == "UNKNOWN" for r in oracle), 12)
        self.assertEqual(sum(r["status"] == "ACCESS_DENIED" for r in oracle), 4)
        self.assertEqual(sum(r["status"] == "INCONSISTENT_INPUT" for r in oracle), 1)
        for method, expected in (("B1", 3), ("B2", 2), ("B3", 1), ("B4", 2)):
            selected = [r for r in rows if r["method"] == method]
            lost = sum(r["oracle_status"] in certain and r["status"] == "UNKNOWN"
                       for r in selected)
            self.assertEqual(lost, expected)
            self.assertFalse(any(r["false_certain"] or r["denied_leak"] for r in selected))


if __name__ == "__main__":
    unittest.main()
