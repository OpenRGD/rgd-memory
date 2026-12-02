"""Independent finite set-oracle checks; no real source access."""
from dataclasses import replace
from itertools import product
import unittest

from rgd_memory.research import mem_chr_01d2 as m


def family(*rows):
    return set(frozenset(r) for r in rows)


def oracle(p, selected):
    worlds = set(range(p.world_count))
    for f in p.factors:
        if f.ref in selected:
            worlds.intersection_update(i for i in range(p.world_count) if f.allowed & (1 << i))
    values = frozenset(bool(p.truth & (1 << i)) for i in worlds)
    return {frozenset(): "INCONSISTENT_INPUT", frozenset({True}): "PROVED_TRUE",
            frozenset({False}): "PROVED_FALSE",
            frozenset({False, True}): "UNKNOWN"}[values]


def direct_minimal(p, status):
    refs = frozenset(f.ref for f in p.factors)
    exact = {s for s in m.subsets(refs) if oracle(p, s) == status}
    return {s for s in exact if not any(t < s for t in exact)}


class DependencyWitnessTests(unittest.TestCase):
    def test_alternative_vs_joint(self):
        # Bad worlds 0 and 1; A removes 0, B removes 1, C removes both.
        p = m.Problem("alternatives", 3, 0b100, (
            m.Factor("A", 0b110), m.Factor("B", 0b101), m.Factor("C", 0b100)))
        a = m.analyze(p)
        self.assertEqual(a.status, "PROVED_TRUE")
        self.assertEqual(set(a.factor_witnesses), family(("A", "B"), ("C",)))
        self.assertEqual(set(a.loss_cuts), family(("A", "C"), ("B", "C")))
        self.assertEqual(m.after_withdrawal(p, a, frozenset({"C"})), "PROVED_TRUE")
        self.assertEqual(m.after_withdrawal(p, a, frozenset({"A", "C"})), "UNKNOWN")

    def test_shared_origin_is_single_failure_point(self):
        p = m.Problem("common", 2, 0b10, (
            m.Factor("A", 0b10, ("S@1",)), m.Factor("B", 0b10, ("S@1",))))
        a = m.analyze(p)
        self.assertEqual(set(a.factor_witnesses), family(("A",), ("B",)))
        self.assertEqual(set(a.dependency_witnesses), family(("A", "S@1"), ("B", "S@1")))
        self.assertEqual(set(a.loss_cuts), family(("S@1",), ("A", "B")))
        self.assertEqual(m.after_withdrawal(p, a, frozenset({"S@1"})), "UNKNOWN")
        self.assertEqual(m.after_withdrawal(p, a, frozenset({"A"})), "PROVED_TRUE")

    def test_distinct_roots_only_conditional_redundancy(self):
        p = m.Problem("separate", 2, 0b10, (
            m.Factor("A", 0b10, ("S@1",)), m.Factor("B", 0b10, ("T@1",))))
        a = m.analyze(p)
        self.assertEqual(set(a.loss_cuts),
                         family(("A", "B"), ("A", "T@1"), ("S@1", "B"), ("S@1", "T@1")))
        self.assertTrue(all(len(c) == 2 for c in a.loss_cuts))

    def test_empty_witness_no_loss_cuts(self):
        for truth, status in ((0, "PROVED_FALSE"), (3, "PROVED_TRUE")):
            p = m.Problem("tautology", 2, truth, (m.Factor("A", 2),))
            a = m.analyze(p)
            self.assertEqual(a.status, status)
            self.assertEqual(a.dependency_witnesses, (frozenset(),))
            self.assertEqual(a.loss_cuts, ())
            self.assertEqual(m.after_withdrawal(p, a, p.refs), status)

    def test_negative_answer_requires_exclusion(self):
        p = m.Problem("negative", 3, 0b001, (m.Factor("A", 0b110), m.Factor("B", 0b111)))
        a = m.analyze(p)
        self.assertEqual(a.status, "PROVED_FALSE")
        self.assertEqual(a.factor_witnesses, (frozenset({"A"}),))
        self.assertEqual(m.after_withdrawal(p, a, frozenset({"A"})), "UNKNOWN")

    def test_unknown_stays_unknown_under_pure_removal(self):
        p = m.Problem("unknown", 3, 0b100, (m.Factor("A", 0b110),))
        a = m.analyze(p)
        self.assertEqual(a.status, "UNKNOWN")
        self.assertEqual(a.factor_witnesses, ())
        self.assertEqual(m.after_withdrawal(p, a, p.refs), "UNKNOWN")

    def test_conflict_cores_separate_and_recompute(self):
        p = m.Problem("conflict", 2, 0b10, (
            m.Factor("A", 1), m.Factor("B", 2), m.Factor("C", 0)))
        a = m.analyze(p)
        self.assertEqual(a.status, "INCONSISTENT_INPUT")
        self.assertEqual(a.factor_witnesses, ())
        self.assertEqual(a.loss_cuts, ())
        self.assertEqual(set(a.conflict_cores), family(("A", "B"), ("C",)))
        self.assertEqual(m.after_withdrawal(p, a, frozenset({"A", "C"})), "RECOMPUTE_REQUIRED")
        self.assertEqual(m.exact_status(p, frozenset({"A", "C"})), "PROVED_TRUE")

    def test_same_id_changed_revision_or_scope_needs_reanalysis(self):
        p = m.Problem("old", 2, 2, (m.Factor("A@1", 2),))
        a = m.analyze(p)
        for changed in (replace(p, scope="new"), replace(p, truth=1),
                        replace(p, factors=(m.Factor("A@2", 2),)),
                        replace(p, factors=(m.Factor("A@1", 1),))):
            with self.assertRaises(ValueError):
                m.after_withdrawal(changed, a, frozenset())
        with self.assertRaises(ValueError):
            m.after_withdrawal(p, a, frozenset({"A@2"}))

    def test_inclusion_minimal_not_min_cardinality(self):
        p = m.Problem("minimal", 3, 4, (
            m.Factor("A", 6), m.Factor("B", 5), m.Factor("C", 4)))
        a = m.analyze(p)
        self.assertEqual(sorted(map(len, a.factor_witnesses)), [1, 2])
        self.assertEqual(m.antichain(family(("A",), ("A", "B"), ("C",))), (frozenset({"A"}), frozenset({"C"})))

    def test_bad_input_and_bounds_fail_explicitly(self):
        for p in (m.Problem("big", 257, 0, ()), m.Problem("bool", True, 0, ()),
                  m.Problem("mask", 2, 4, ()), m.Problem("dup", 2, 2, (m.Factor("A", 1), m.Factor("A", 2))),
                  m.Problem("factors", 2, 2, tuple(m.Factor(f"A{i}", 2) for i in range(11))),
                  m.Problem("roots", 2, 2, (m.Factor("A", 2, tuple(f"r{i}" for i in range(12))),)),
                  m.Problem("overlap", 2, 2, (m.Factor("A", 2, ("B",)), m.Factor("B", 2)))):
            with self.subTest(scope=p.scope), self.assertRaises(ValueError):
                m.analyze(p)

    def test_exhaustive_three_worlds_three_factors_all_predicates(self):
        # All 8^3 constraints x 8 predicates; independent direct set oracle.
        cases = 0
        checks = 0
        for masks in product(range(8), repeat=3):
            factors = tuple(m.Factor(chr(65+i), mask) for i, mask in enumerate(masks))
            refs = frozenset(f.ref for f in factors)
            for truth in range(8):
                p = m.Problem("exhaustive", 3, truth, factors)
                a = m.analyze(p)
                exact = oracle(p, refs)
                self.assertEqual(a.status, exact)
                if exact in m.CERTAIN:
                    supports = direct_minimal(p, exact)
                    self.assertEqual(set(a.factor_witnesses), supports)
                    self.assertEqual(set(a.dependency_witnesses), supports)
                    losing = {d for d in m.subsets(refs) if oracle(p, refs-d) == "UNKNOWN"}
                    cuts = {d for d in losing if not any(e < d for e in losing)}
                    self.assertEqual(set(a.loss_cuts), cuts)
                elif exact == "INCONSISTENT_INPUT":
                    self.assertEqual(set(a.conflict_cores), direct_minimal(p, exact))
                else:
                    self.assertFalse(a.factor_witnesses or a.loss_cuts)
                for d in m.subsets(refs):
                    value = m.after_withdrawal(p, a, d)
                    self.assertEqual(value, "RECOMPUTE_REQUIRED" if exact == "INCONSISTENT_INPUT"
                                     else oracle(p, refs-d))
                    checks += 1
                cases += 1
        self.assertEqual(cases, 4096)
        self.assertEqual(checks, 32768)

    def test_all_shared_root_withdrawal_subsets(self):
        p = m.Problem("shared-conjunctive", 3, 4, (
            m.Factor("A", 6, ("clock@1",)), m.Factor("B", 5, ("clock@1", "raw@1")),
            m.Factor("C", 4, ("raw@1",))))
        a = m.analyze(p)
        for d in m.subsets(p.refs):
            selected = frozenset(f.ref for f in p.factors if f.requirements.isdisjoint(d))
            exact = oracle(p, selected)
            self.assertEqual(m.after_withdrawal(p, a, d), exact)
            self.assertEqual(exact == "UNKNOWN", any(c <= d for c in a.loss_cuts))


if __name__ == "__main__":
    unittest.main()
