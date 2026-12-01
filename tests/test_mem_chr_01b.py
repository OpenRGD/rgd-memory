"""Small independent characterization fixtures; never score the study corpus."""
from copy import deepcopy
from pathlib import Path
import unittest

from rgd_memory.research import mem_chr_01b as lab

ROOT = Path(__file__).resolve().parents[1]


def tiny(rows=((0, 1), (1, 0)), *, allowed=True, fallback=True):
    case = {"id": "unit-only", "description": "Small synthetic unit test",
            "domains": {"x": [0, 1], "y": [0, 1]},
            "evidence": [{"id": "unit-factor", "vars": ["x", "y"],
                          "rows": [list(r) for r in rows], "commit": 1}],
            "queries": [{"id": "both", "clauses": [["x", 1], ["y", 1]]}],
            "snapshots": [{"id": "s", "cut": 1, "revision": "r", "principal": "unit-reader",
                           "active": ["unit-factor"], "readable": ["unit-factor"],
                           "allowed": ["both"] if allowed else [], "fallback": fallback}]}
    return case


class ResearchConformance(unittest.TestCase):
    def view(self, case=None):
        case = tiny() if case is None else case
        return lab.compile_view(case, case["snapshots"][0])

    def test_corpus_structure_only(self):
        d = ROOT / "research/mem_chr_01b"
        data = lab.read_json(d / "fixtures.json")
        expected = lab.read_json(d / "oracle_expectations.json")
        lab.validate_inputs(data, expected)
        self.assertEqual(len(data["cases"]), 15)

    def test_exact_oracle_joint_counterexample(self):
        self.assertEqual(lab.oracle(self.view(), "both")["status"], "PROVED_FALSE")

    def test_flat_preserves_uncertainty(self):
        view = self.view()
        projection, _ = lab.build_projection(view, False)
        self.assertEqual(lab.query_projection(lab.scope_descriptor(view), projection, "both")["answer_set"], [False, True])

    def test_relation_matches_exact_on_unit_fixture(self):
        view = self.view()
        projection, _ = lab.build_projection(view, True)
        self.assertEqual(lab.query_projection(lab.scope_descriptor(view), projection, "both")["answer_set"], [False])

    def test_inconsistent_not_vacuous(self):
        view = self.view(tiny(()))
        projection, _ = lab.build_projection(view, True)
        self.assertEqual(lab.oracle(view, "both")["status"], "INCONSISTENT_INPUT")
        self.assertEqual(lab.query_projection(lab.scope_descriptor(view), projection, "both")["status"], "INCONSISTENT_INPUT")

    def test_cut_is_inclusive(self):
        case = tiny()
        self.assertEqual(len(self.view(case)["factors"]), 1)
        case["snapshots"][0]["cut"] = 0
        self.assertEqual(self.view(case)["factors"], [])

    def test_withheld_factor_not_in_view(self):
        case = tiny()
        case["snapshots"][0]["readable"] = []
        view = self.view(case)
        self.assertEqual(view["factors"], [])
        self.assertNotIn(b"unit-factor", lab.wire(view))
        self.assertEqual(lab.oracle(view, "both")["status"], "UNKNOWN")

    def test_scope_descriptor_has_no_factor_tables(self):
        view = self.view()
        scope = lab.scope_descriptor(view)
        self.assertEqual(set(scope), {"case", "principal", "view_digest", "allowed"})
        self.assertNotIn(b"unit-factor", lab.wire(scope))
        projection, _ = lab.build_projection(view, True)
        self.assertEqual(lab.query_projection(scope, projection, "both")["status"], "PROVED_FALSE")

    def test_end_to_end_runner_on_unit_fixture_only(self):
        data = {"format": "mem-chr-01b-synthetic-fixtures-v1", "synthetic_only": True,
                "cases": [tiny()]}
        expectations = {"format": "mem-chr-01b-hand-reviewed-expectations-v1",
                        "description": "Manual unit expectation",
                        "cases": {"unit-only": {"s": {"both": "PROVED_FALSE"}}}}
        report = lab.run_study(data, expectations)
        self.assertEqual(len(report["rows"]), 5)
        self.assertTrue(report["all_gates_pass"])
        self.assertEqual(report["method_summary"]["B1"]["unnecessary_abstention"], 1)
        self.assertEqual(report["method_summary"]["B2"]["exact_agreement"], 1)
        self.assertEqual(report["negative_controls"], [])

    def test_denial_no_answer_or_provenance(self):
        view = self.view(tiny(allowed=False))
        projection, _ = lab.build_projection(view, True)
        for answer in (lab.oracle(view, "both"),
                       lab.query_projection(lab.scope_descriptor(view), projection, "both"),
                       lab.query_fallback(view, lab.scope_descriptor(view), projection, "both")):
            self.assertEqual(answer["status"], "ACCESS_DENIED")
            self.assertEqual(answer["answer_set"], [])
            self.assertEqual(answer["support_refs"], [])

    def test_cache_hit_and_revision_rebuild(self):
        view = self.view()
        cache = lab.RevisionCache()
        old, _, state = cache.get(view)
        self.assertEqual(state, "MISS")
        self.assertEqual(cache.get(view)[2], "HIT")
        updated = deepcopy(view)
        updated["factors"] = []
        new, _, state = cache.get(updated)
        self.assertEqual(state, "REBUILD")
        self.assertNotEqual(old["view_digest"], new["view_digest"])
        with self.assertRaises(ValueError):
            cache.lookup(lab.scope_descriptor(view))
        self.assertEqual(cache.lookup(lab.scope_descriptor(updated)), new)
        self.assertEqual(lab.query_projection(lab.scope_descriptor(updated), new, "both")["status"], "UNKNOWN")
        with self.assertRaises(ValueError):
            lab.query_projection(lab.scope_descriptor(updated), old, "both")

    def test_cache_revoked_query_not_released(self):
        view = self.view()
        old, _, _ = lab.RevisionCache().get(view)
        updated = deepcopy(view)
        updated["queries"] = []
        self.assertEqual(lab.query_projection(lab.scope_descriptor(updated), old, "both"), lab.denied())

    def test_fallback_charged_and_scoped(self):
        view = self.view()
        projection, _ = lab.build_projection(view, False)
        answer = lab.query_fallback(view, lab.scope_descriptor(view), projection, "both")
        self.assertTrue(answer["fallback_used"])
        self.assertEqual(answer["answer_set"], [False])
        self.assertEqual(answer["fallback_work"], lab.oracle(view, "both")["query_work"])
        self.assertGreater(answer["query_work"], 0)
        self.assertEqual(answer["fallback_bytes"], len(lab.wire(view)))

    def test_disabled_fallback_abstains(self):
        view = self.view(tiny(fallback=False))
        projection, _ = lab.build_projection(view, False)
        answer = lab.query_fallback(view, lab.scope_descriptor(view), projection, "both")
        self.assertEqual(answer["status"], "UNKNOWN")
        self.assertFalse(answer["fallback_used"])
        self.assertEqual(answer["reason"], "FALLBACK_DISABLED")

    def test_reject_out_of_domain_and_boolean(self):
        for bad in (2, True):
            case = tiny()
            case["evidence"][0]["rows"][0][0] = bad
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.view(case)

    def test_invalid_reference_rejected(self):
        case = tiny()
        case["snapshots"][0]["readable"] = ["unknown"]
        with self.assertRaises(ValueError):
            self.view(case)

    def test_bounded_domain_product(self):
        case = tiny()
        case["domains"].update({"v" + str(i): list(range(8)) for i in range(5)})
        with self.assertRaises(ValueError):
            self.view(case)

    def test_independent_component_inconsistency(self):
        case = tiny()
        case["domains"]["z"] = [0, 1]
        case["evidence"].append({"id": "impossible", "vars": ["z"], "rows": [], "commit": 0})
        case["snapshots"][0]["active"].append("impossible")
        case["snapshots"][0]["readable"].append("impossible")
        view = self.view(case)
        projection, _ = lab.build_projection(view, True)
        self.assertEqual(lab.query_projection(lab.scope_descriptor(view), projection, "both")["status"], "INCONSISTENT_INPUT")

    def test_joint_row_cap_forces_relaxation(self):
        case = tiny()
        case["domains"] = {"x": [0, 1, 2], "y": [0, 1, 2]}
        case["evidence"][0]["rows"] = [[0, 0], [0, 1], [1, 0], [1, 2], [2, 1]]
        case["queries"][0]["clauses"] = [["x", 2], ["y", 2]]
        view = self.view(case)
        projection, _ = lab.build_projection(view, True)
        self.assertEqual(lab.query_projection(lab.scope_descriptor(view), projection, "both")["status"], "UNKNOWN")
        self.assertEqual(lab.query_fallback(view, lab.scope_descriptor(view), projection, "both")["status"], "PROVED_FALSE")


if __name__ == "__main__":
    unittest.main()
