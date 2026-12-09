"""Model-free tests for the persistent EG2 runtime bootstrap."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "vip-runtime-bootstrap.py"
SPEC = importlib.util.spec_from_file_location("vip_runtime_bootstrap", SCRIPT)
BOOT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BOOT)


class RuntimeBootstrapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.cfg = json.loads((Path(__file__).resolve().parents[2] / "config/runtime/eg2-mps-py313-darwin-arm64.json").read_text())

    def fixture_config(self):
        cfg = json.loads(json.dumps(self.cfg))
        artifacts = []
        for i in range(12):
            data = f"fixture-{i}".encode()
            artifacts.append({"path": f"file-{i}.bin", "sha256": __import__("hashlib").sha256(data).hexdigest(), "size_bytes": len(data), "expected_sha256": None, "matched_prior_commitment": False, "upstream_authenticity_established": False})
        cfg["model"]["artifacts"] = artifacts
        inventory = [{"expected_sha256": x["expected_sha256"], "matched_prior_commitment": x["matched_prior_commitment"], "observed_sha256": x["sha256"], "path": x["path"], "upstream_authenticity_established": x["upstream_authenticity_established"]} for x in artifacts]
        cfg["model"]["canonical_inventory_sha256"] = __import__("hashlib").sha256(json.dumps(inventory, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
        return cfg

    def test_wrong_architecture_is_rejected(self):
        with self.assertRaisesRegex(BOOT.Blocked, "ARCHITECTURE_OR_PYTHON_MISMATCH"):
            BOOT.check_platform(self.cfg, "Darwin", "x86_64", "3.13.18")

    def test_unknown_revision_is_rejected_before_transport(self):
        self.cfg["model"]["revision"] = "unknown"
        with self.assertRaisesRegex(BOOT.Blocked, "UNAPPROVED_MODEL_REVISION"):
            BOOT.validate_config(self.cfg)

    def test_untrusted_registry_cannot_override_identity_or_source(self):
        registry = {"model": {"id": "attacker/model", "revision": "bad", "path": str(self.root)}, "package_index": "https://attacker.invalid/simple"}
        with self.assertRaisesRegex(BOOT.Blocked, "REGISTRY_IDENTITY_MISMATCH"):
            BOOT.registry_model_path(self.cfg, registry, self.root)

    def test_untrusted_registry_cannot_redirect_model_path(self):
        model = self.cfg["model"]
        registry = {"resources": {"eg2_native": {"logical_id": f"{model['id']}@{model['revision']}:safetensors:inventory-{model['canonical_inventory_sha256'][:8]}", "model_id": model["id"], "revision": model["revision"], "path": str(self.root / "outside")}}}
        with self.assertRaisesRegex(BOOT.Blocked, "REGISTRY_DESTINATION_OUTSIDE_MODEL_ROOT"):
            BOOT.registry_model_path(self.cfg, registry, self.root)

    def test_existing_model_wrong_digest_fails_closed_without_repair(self):
        target = self.root / "model"; target.mkdir()
        (target / "config.json").write_bytes(b"bad")
        with self.assertRaisesRegex(BOOT.Blocked, "ARTIFACT_DIGEST_MISMATCH"):
            BOOT.verify_model(self.cfg, target)

    def test_missing_model_file_uses_pinned_transport_and_atomic_publication(self):
        cfg = self.fixture_config()
        published = self.root / "models" / "native"; published.mkdir(parents=True)
        for item in cfg["model"]["artifacts"]:
            if item["path"] != "file-3.bin":
                (published / item["path"]).write_bytes(f"fixture-{cfg['model']['artifacts'].index(item)}".encode())
        staging = self.root / "staging"; staging.mkdir()
        registry_path = self.root / "registry.json"
        logical = f"{cfg['model']['id']}@{cfg['model']['revision']}:safetensors:inventory-{cfg['model']['canonical_inventory_sha256'][:8]}"
        registry_path.write_text(json.dumps({"resources": {"eg2_native": {"logical_id": logical, "model_id": cfg["model"]["id"], "revision": cfg["model"]["revision"], "path": str(published)}}}))
        calls = []
        def fetch(url, dest):
            calls.append(url); Path(dest).write_bytes(b"fixture-3")
        result = BOOT.recover_model(cfg, published, staging, registry_path, root=self.root, source_dirs=[], fetch=fetch)
        self.assertEqual(result["status"], "MODEL_ARTIFACT_VERIFIED")
        self.assertTrue(Path(json.loads(registry_path.read_text())["resources"]["eg2_native"]["path"]).is_dir())
        self.assertIn(f"/{cfg['model']['revision']}/file-3.bin", calls[0])

    def test_cache_missing_and_offline_blocks_explicitly(self):
        with self.assertRaisesRegex(BOOT.Blocked, "OFFLINE_ARTIFACT_UNAVAILABLE"):
            BOOT.obtain_artifact(self.cfg, self.cfg["model"]["artifacts"][0], self.root / "out", [], offline=True, fetch=lambda *_: self.fail("network used"))

    def test_verified_local_cache_satisfies_missing_artifact_offline(self):
        source = self.root / "cache"; source.mkdir()
        data = b"cached"
        item = {"path": "config.json", "size_bytes": len(data), "sha256": __import__("hashlib").sha256(data).hexdigest()}
        (source / item["path"]).write_bytes(data)
        target = self.root / "staged" / item["path"]
        BOOT.obtain_artifact(self.cfg, item, target, [source], offline=True, fetch=lambda *_: self.fail("network used"))
        self.assertEqual(target.read_bytes(), data)

    def test_interrupted_recovery_keeps_prior_registry(self):
        cfg = self.fixture_config()
        dest = self.root / "models" / "published"; dest.mkdir(parents=True)
        for i, item in enumerate(cfg["model"]["artifacts"]):
            if i != 2: (dest / item["path"]).write_bytes(f"fixture-{i}".encode())
        staging = self.root / "staging"; staging.mkdir()
        logical = f"{cfg['model']['id']}@{cfg['model']['revision']}:safetensors:inventory-{cfg['model']['canonical_inventory_sha256'][:8]}"
        reg = self.root / "reg.json"; original = {"resources": {"eg2_native": {"logical_id": logical, "model_id": cfg["model"]["id"], "revision": cfg["model"]["revision"], "path": str(dest)}}}
        reg.write_text(json.dumps(original))
        with self.assertRaises(BOOT.Blocked):
            BOOT.recover_model(cfg, dest, staging, reg, root=self.root, source_dirs=[], fetch=lambda *_: (_ for _ in ()).throw(OSError("interrupted")))
        self.assertEqual(json.loads(reg.read_text()), original)

    def test_lock_publication_is_serialized(self):
        with BOOT.exclusive_lock(self.root / "lock"):
            with self.assertRaisesRegex(BOOT.Blocked, "RECOVERY_ALREADY_LOCKED"):
                with BOOT.exclusive_lock(self.root / "lock"):
                    pass

    def test_read_only_verify_does_not_invoke_recovery_or_transport(self):
        reg = {"resources": {"eg2_native": {"logical_id": "x", "model_id": "x", "revision": "x", "path": str(self.root / "models" / "m")}, "eg2_runtime": {}}}
        with mock.patch.object(BOOT, "validate_config"), mock.patch.object(BOOT, "registry_model_path", return_value=self.root / "model"), mock.patch.object(BOOT, "verify_model", return_value={"status": "MODEL_ARTIFACT_VERIFIED"}) as verify_model, mock.patch.object(BOOT, "verify_environment", return_value={"status": "ENV_READY_MODEL_FREE"}) as verify_env, mock.patch.object(BOOT, "recover_model", side_effect=AssertionError("recovery")), mock.patch.object(BOOT, "recover_environment", side_effect=AssertionError("recovery")):
            first = BOOT.run(self.cfg, reg, recover=False)
            second = BOOT.run(self.cfg, reg, recover=False)
        self.assertEqual(first, second)
        self.assertEqual(first["status"], "READY_MODEL_FREE")
        self.assertEqual(verify_model.call_count, 2)
        self.assertEqual(verify_env.call_count, 2)

    def test_exact_lock_dependency_recovery_publishes_new_version(self):
        registry_path = self.root / "registry.json"
        env_entry = {"path": str(self.root / "environments/old"), "python": "/not/used", "base_interpreter": "/not/used"}
        reg = {"bootstrap": {"uv": "/unused/uv"}, "resources": {"eg2_native": {}, "eg2_runtime": env_entry}}
        registry_path.write_text(json.dumps(reg))
        with mock.patch.object(BOOT, "validate_config"), mock.patch.object(BOOT, "registry_model_path", return_value=self.root / "models/native"), mock.patch.object(BOOT, "verify_model", return_value={"status": "MODEL_ARTIFACT_VERIFIED"}), mock.patch.object(BOOT, "verify_environment", side_effect=[BOOT.Blocked("RUNTIME_IMPORT_MISSING"), BOOT.Blocked("RUNTIME_IMPORT_MISSING")]), mock.patch.object(BOOT, "recover_environment", return_value={"status": "ENV_READY_MODEL_FREE", "entry": dict(env_entry, path=str(self.root / "environments/new"))}) as recover:
            result = BOOT.run(self.cfg, reg, recover=True, root=self.root, registry_path=registry_path, offline=True)
        self.assertEqual(result["status"], "READY_MODEL_FREE")
        recover.assert_called_once()
        self.assertEqual(json.loads(registry_path.read_text())["resources"]["eg2_runtime"]["path"], str(self.root / "environments/new"))

    def test_failed_environment_recovery_does_not_publish_registry(self):
        registry_path = self.root / "registry.json"
        env_entry = {"logical_id": self.cfg["runtime"]["id"], "lock_sha256": self.cfg["runtime"]["lock_sha256"], "path": str(self.root / "environments/old"), "python": "/not/used"}
        reg = {"bootstrap": {"uv": "/unused/uv"}, "resources": {"eg2_native": {}, "eg2_runtime": env_entry}}
        original = json.dumps(reg)
        registry_path.write_text(original)
        with mock.patch.object(BOOT, "validate_config"), mock.patch.object(BOOT, "registry_model_path", return_value=self.root / "models/native"), mock.patch.object(BOOT, "verify_model", return_value={"status": "MODEL_ARTIFACT_VERIFIED"}), mock.patch.object(BOOT, "verify_environment", side_effect=[BOOT.Blocked("RUNTIME_IMPORT_MISSING"), BOOT.Blocked("RUNTIME_IMPORT_MISSING")]), mock.patch.object(BOOT, "recover_environment", side_effect=BOOT.Blocked("LOCK_SYNC_FAILED")):
            with self.assertRaisesRegex(BOOT.Blocked, "LOCK_SYNC_FAILED"):
                BOOT.run(self.cfg, reg, recover=True, root=self.root, registry_path=registry_path)
        self.assertEqual(registry_path.read_text(), original)

    def test_each_worktree_resolves_its_own_source_without_import_execution(self):
        paths = []
        for name in ("worktree-one", "worktree-two"):
            repo = self.root / name
            package = repo / "src/vip_fvs"
            package.mkdir(parents=True)
            (package / "__init__.py").write_text("raise RuntimeError('must not execute')\n")
            paths.append(BOOT.verify_source_binding(Path(__import__("sys").executable), repo))
        self.assertNotEqual(paths[0], paths[1])

    def test_exact_lock_identity_required_for_dependency_recovery(self):
        with self.assertRaisesRegex(BOOT.Blocked, "LOCK_DIGEST_MISMATCH"):
            BOOT.verify_lock(self.root / "wrong.lock", "expected")


if __name__ == "__main__":
    unittest.main()
