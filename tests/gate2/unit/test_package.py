"""Gate-2 package skeleton and frozen binding constants."""
import hashlib
import json
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]


class TestPackage(unittest.TestCase):
    def test_schema_version_is_gate2_v1(self):
        import gate2
        self.assertEqual(gate2.SCHEMA_VERSION, "gate2.v1")

    def test_package_exposes_the_frozen_binding_constants(self):
        import gate2
        self.assertEqual(gate2.SHARED_CONTRACT_BLOB,
                         "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b")
        self.assertEqual(gate2.APPROVED_DESIGN_BLOB,
                         "0fee9ae94c1640e665edd98ac11305838fd099ec")
        self.assertEqual(gate2.SHARED_CONTRACT_SHA256,
                         "87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa")
        self.assertEqual(gate2.GATE0_SURFACE_AGGREGATE_SHA256,
                         "a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af")

    def test_config_repeats_the_same_bindings(self):
        config = json.loads((REPO_ROOT / "config/gate2/default.json").read_text(encoding="utf-8"))
        import gate2
        self.assertEqual(config["bindings"]["shared_contract_blob"], gate2.SHARED_CONTRACT_BLOB)
        self.assertEqual(config["bindings"]["approved_design_blob"], gate2.APPROVED_DESIGN_BLOB)
        self.assertEqual(config["bindings"]["shared_contract_sha256"], gate2.SHARED_CONTRACT_SHA256)
        self.assertEqual(config["bindings"]["gate0_surface_aggregate_sha256"],
                         gate2.GATE0_SURFACE_AGGREGATE_SHA256)

    def test_config_declares_synthetic_experiment_local_bounds(self):
        config = json.loads((REPO_ROOT / "config/gate2/default.json").read_text(encoding="utf-8"))
        bounds = config["experiment_bounds"]
        self.assertTrue(bounds)
        for name, value in bounds.items():
            self.assertIsInstance(value, (int, float), msg=name)
            self.assertEqual(config["bound_scope"][name], "SYNTHETIC_PROTOCOL_TEST")

    def test_lock_file_declares_no_third_party_dependency(self):
        text = (REPO_ROOT / "requirements/gate2.lock").read_text(encoding="utf-8")
        self.assertNotIn("==", text)
        self.assertIn("NO third-party dependencies", text)


class TestFrozenBindingsAreFalsifiable(unittest.TestCase):
    """The pinned digests must recompute from repository bytes, not just match literals."""

    def test_the_pinned_frozen_surface_digest_recomputes_from_repository_bytes(self):
        import gate2
        from gate2.evidence import gate0_surface_digest
        self.assertEqual(gate0_surface_digest(REPO_ROOT), gate2.GATE0_SURFACE_AGGREGATE_SHA256)

    def test_the_pinned_contract_hash_recomputes_from_repository_bytes(self):
        import gate2
        actual = hashlib.sha256(
            (REPO_ROOT / "docs/architecture/CANONICAL_CONTRACTS.md").read_bytes()).hexdigest()
        self.assertEqual(actual, gate2.SHARED_CONTRACT_SHA256)

    def test_the_frozen_surface_digest_ignores_gitignored_bytecode(self):
        import gate2
        from gate2.evidence import gate0_surface_digest
        pyc = REPO_ROOT / "src/gate0/__pycache__/probe.cpython-314.pyc"
        pyc.parent.mkdir(parents=True, exist_ok=True)
        created = not pyc.exists()
        try:
            pyc.write_bytes(b"bytecode-must-not-affect-the-digest")
            self.assertEqual(gate0_surface_digest(REPO_ROOT),
                             gate2.GATE0_SURFACE_AGGREGATE_SHA256)
        finally:
            if created:
                pyc.unlink()
