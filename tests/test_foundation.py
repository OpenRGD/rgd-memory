"""Offline foundation checks. No real source, history or robot access."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from rgd_memory import foundation as f

ROOT = Path(__file__).resolve().parents[1]
PINS = ROOT / "docs/architecture/SOURCE_PINS.json"


class FoundationTests(unittest.TestCase):
    def setUp(self):
        self.registry = f.load_review_json(PINS)
        self.status = f.load_review_json(ROOT / "STATUS.json")

    def test_foundation_is_non_authoritative(self):
        report = f.inspect_foundation(ROOT)
        self.assertEqual(report["status"], "LOCAL_METADATA_VALID")
        self.assertGreater(report["source_pin_count"], 0)
        self.assertTrue(all(report[k] is False for k in (
            "source_bytes_verified", "source_authenticated",
            "upstream_conformance_verified", "history_authority", "runtime_implemented")))

    def test_public_pins_are_structurally_valid(self):
        f.validate_pins(self.registry)
        ids = {p["id"] for p in self.registry["sources"]}
        self.assertTrue({"core-b", "core-c", "core-d", "chronograf-model",
                         "cog-oneiric", "ri-observation", "evol-history",
                         "cal-instance", "agent-projection"} <= ids)

    def test_cannot_promote_status(self):
        for key, value in self.status.items():
            if value is False:
                changed = dict(self.status, **{key: True})
                with self.subTest(key=key), self.assertRaises(ValueError):
                    f.validate_status(changed)

    def test_integer_zero_is_not_false(self):
        with self.assertRaises(ValueError):
            f.validate_status(dict(self.status, history_authority=0))

    def test_moving_branch_pin_rejected(self):
        changed = deepcopy(self.registry)
        changed["sources"][0]["commit"] = "main"
        with self.assertRaises(ValueError):
            f.validate_pins(changed)

    def test_maturity_upgrade_rejected(self):
        changed = deepcopy(self.registry)
        changed["sources"][0]["maturity"] = "accepted"
        with self.assertRaises(ValueError):
            f.validate_pins(changed)

    def test_duplicate_source_rejected(self):
        changed = deepcopy(self.registry)
        changed["sources"].append(deepcopy(changed["sources"][0]))
        with self.assertRaises(ValueError):
            f.validate_pins(changed)

    def test_duplicate_location_rejected(self):
        changed = deepcopy(self.registry)
        row = dict(changed["sources"][0], id="synthetic-alias")
        changed["sources"].append(row)
        with self.assertRaises(ValueError):
            f.validate_pins(changed)

    def test_path_escape_rejected(self):
        for path in ("../source", "/source", "a//b", "a/../b", "a/./b"):
            changed = deepcopy(self.registry)
            changed["sources"][0]["path"] = path
            with self.subTest(path=path), self.assertRaises(ValueError):
                f.validate_pins(changed)

    def test_duplicate_json_key_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.json"
            path.write_text('{"x": 1, "x": 2}', encoding="utf-8")
            with self.assertRaises(ValueError):
                f.load_review_json(path)

    def test_git_blob_exact_bytes(self):
        self.assertEqual(f.git_blob_sha1(b"hello\n"),
                         "ce013625030ba8dba906f756967f9e9ca394464a")
        self.assertNotEqual(f.git_blob_sha1(b"hello"), f.git_blob_sha1(b"hello\n"))

    def test_synthetic_reference_byte_verification(self):
        # Pure test-only reference; no claim of an actual upstream artifact.
        fixture = {"format": "rgd-memory-public-source-pins-v1",
                   "purpose": "review-only", "sources": [{
                       "id": "synthetic-only",
                       "repository": "Fixture/NotReal",
                       "commit": "1" * 40,
                       "path": "fixture.txt",
                       "git_blob_sha1": f.git_blob_sha1(b"test"),
                       "maturity": "candidate"}]}
        self.assertTrue(f.verify_source_bytes(fixture, "synthetic-only", b"test"))
        self.assertFalse(f.verify_source_bytes(fixture, "synthetic-only", b"other"))
        with self.assertRaises(ValueError):
            f.verify_source_bytes(fixture, "unknown", b"test")

    def test_pin_mismatch_does_not_succeed(self):
        first = self.registry["sources"][0]["id"]
        self.assertFalse(f.verify_source_bytes(self.registry, first, b"wrong bytes"))


if __name__ == "__main__":
    unittest.main()
