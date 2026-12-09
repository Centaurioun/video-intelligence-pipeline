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

    def registry_path(self):
        return self.root / "registry/resources.json"

    def fixture_config(self):
        cfg = json.loads(json.dumps(self.cfg))
        artifacts = []
        for i in range(12):
            data = f"fixture-{i}".encode()
            path = "1_Pooling/config.json" if i == 3 else f"file-{i}.bin"
            artifacts.append({"path": path, "sha256": __import__("hashlib").sha256(data).hexdigest(), "size_bytes": len(data), "expected_sha256": None, "matched_prior_commitment": False, "upstream_authenticity_established": False})
        cfg["model"]["artifacts"] = artifacts
        inventory = [{"expected_sha256": x["expected_sha256"], "matched_prior_commitment": x["matched_prior_commitment"], "observed_sha256": x["sha256"], "path": x["path"], "upstream_authenticity_established": x["upstream_authenticity_established"]} for x in artifacts]
        cfg["model"]["canonical_inventory_sha256"] = __import__("hashlib").sha256(json.dumps(inventory, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
        return cfg

    def test_wrong_architecture_is_rejected(self):
        with self.assertRaisesRegex(BOOT.Blocked, "ARCHITECTURE_OR_PYTHON_MISMATCH"):
            BOOT.check_platform(self.cfg, "Darwin", "x86_64", "3.13.18")

    def test_out_of_root_runtime_is_refused_before_subprocess(self):
        env = self.root / "outside-env"; env.mkdir()
        executable = env / "bin/python"; executable.parent.mkdir(); executable.write_text("not executed")
        entry = {"logical_id": self.cfg["runtime"]["id"], "lock_sha256": self.cfg["runtime"]["lock_sha256"], "path": str(env), "python": str(executable)}
        with mock.patch.object(BOOT.subprocess, "run") as run:
            with self.assertRaisesRegex(BOOT.Blocked, "RUNTIME_PATH_OUTSIDE_ROOT"):
                BOOT.verify_environment(self.cfg, entry, root=self.root)
        run.assert_not_called()

    def test_environment_symlink_escape_is_refused_before_subprocess(self):
        envroot = self.root / "environments"; envroot.mkdir()
        outside = self.root / "outside-env"; outside.mkdir()
        (outside / "bin").mkdir(); (outside / "bin/python").write_text("not executed")
        link = envroot / self.cfg["runtime"]["id"]; link.symlink_to(outside, target_is_directory=True)
        entry = {"logical_id": self.cfg["runtime"]["id"], "lock_sha256": self.cfg["runtime"]["lock_sha256"], "path": str(link), "python": str(link / "bin/python")}
        with mock.patch.object(BOOT.subprocess, "run") as run:
            with self.assertRaisesRegex(BOOT.Blocked, "RUNTIME_PATH_OUTSIDE_ROOT"):
                BOOT.verify_environment(self.cfg, entry, root=self.root)
        run.assert_not_called()

    def test_unknown_revision_is_rejected_before_transport(self):
        self.cfg["model"]["revision"] = "unknown"
        with self.assertRaisesRegex(BOOT.Blocked, "UNAPPROVED_MODEL_REVISION"):
            BOOT.validate_config(self.cfg)

    def test_alternative_artifact_manifest_is_rejected(self):
        changed = json.loads(json.dumps(self.cfg))
        changed["model"]["artifacts"][0]["path"] = "unapproved.json"
        with self.assertRaisesRegex(BOOT.Blocked, "UNAPPROVED_RUNTIME_PROFILE"):
            BOOT.validate_config(changed)

    def test_cli_rejects_alternate_config_path(self):
        with mock.patch.object(BOOT, "run", side_effect=AssertionError("must reject before bootstrap")):
            with self.assertRaises(SystemExit):
                BOOT.main(["--config", str(self.root / "alternate.json")])

    def test_package_recovery_ignores_ambient_package_index_settings(self):
        with mock.patch.dict("os.environ", {"UV_INDEX_URL": "https://attacker.invalid/simple", "UV_EXTRA_INDEX_URL": "https://attacker.invalid/extra", "PIP_INDEX_URL": "https://attacker.invalid/pip", "UV_CONFIG_FILE": "/tmp/untrusted-uv.toml"}, clear=False):
            env = BOOT.uv_recovery_environment(self.root, offline=True)
        self.assertEqual(env["UV_INDEX_URL"], "https://pypi.org/simple")
        self.assertEqual(Path(env["UV_CACHE_DIR"]), (self.root / "cache/uv").resolve())
        self.assertEqual(env["UV_OFFLINE"], "1")
        for key in ("UV_EXTRA_INDEX_URL", "PIP_INDEX_URL", "UV_CONFIG_FILE"):
            self.assertNotIn(key, env)

    def test_unexpected_http_redirect_is_refused(self):
        handler = BOOT.ApprovedRedirectHandler()
        request = BOOT.urllib.request.Request(f"https://huggingface.co/{BOOT.MODEL_ID}/resolve/{BOOT.MODEL_REVISION}/config.json")
        with self.assertRaisesRegex(BOOT.Blocked, "UNAPPROVED_MODEL_REDIRECT"):
            handler.redirect_request(request, None, 302, "Found", {}, "https://attacker.invalid/file")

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
        for i, item in enumerate(cfg["model"]["artifacts"]):
            if i != 3:
                target = published / item["path"]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(f"fixture-{i}".encode())
        staging = self.root / "staging"; staging.mkdir()
        registry_path = self.registry_path(); registry_path.parent.mkdir(parents=True)
        logical = f"{cfg['model']['id']}@{cfg['model']['revision']}:safetensors:inventory-{cfg['model']['canonical_inventory_sha256'][:8]}"
        registry_path.write_text(json.dumps({"resources": {"eg2_native": {"logical_id": logical, "model_id": cfg["model"]["id"], "revision": cfg["model"]["revision"], "path": str(published)}}}))
        calls = []
        def fetch(url, dest):
            calls.append(url); self.assertTrue(Path(dest).parent.is_dir()); Path(dest).write_bytes(b"fixture-3")
        with mock.patch.object(BOOT, "validate_config"):
            result = BOOT.recover_model(cfg, published, staging, registry_path, root=self.root, source_dirs=[], fetch=fetch)
        self.assertEqual(result["status"], "MODEL_ARTIFACT_VERIFIED")
        self.assertTrue(Path(json.loads(registry_path.read_text())["resources"]["eg2_native"]["path"]).is_dir())
        self.assertIn(f"/{cfg['model']['revision']}/1_Pooling/config.json", calls[0])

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
            if i != 2:
                target = dest / item["path"]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(f"fixture-{i}".encode())
        staging = self.root / "staging"; staging.mkdir()
        logical = f"{cfg['model']['id']}@{cfg['model']['revision']}:safetensors:inventory-{cfg['model']['canonical_inventory_sha256'][:8]}"
        reg = self.registry_path(); reg.parent.mkdir(parents=True); original = {"resources": {"eg2_native": {"logical_id": logical, "model_id": cfg["model"]["id"], "revision": cfg["model"]["revision"], "path": str(dest)}}}
        reg.write_text(json.dumps(original))
        with mock.patch.object(BOOT, "validate_config"):
            with self.assertRaises(BOOT.Blocked):
                BOOT.recover_model(cfg, dest, staging, reg, root=self.root, source_dirs=[], fetch=lambda *_: (_ for _ in ()).throw(OSError("interrupted")))
        self.assertEqual(json.loads(reg.read_text()), original)

    def test_lock_publication_is_serialized(self):
        lock = self.root / "locks/env_admin.lock"
        with BOOT.exclusive_lock(lock):
            with self.assertRaisesRegex(BOOT.Blocked, "RECOVERY_ALREADY_LOCKED"):
                with BOOT.exclusive_lock(lock):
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
        registry_path = self.registry_path(); registry_path.parent.mkdir(parents=True)
        env_entry = {"path": str(self.root / "environments/old"), "python": "/not/used", "base_interpreter": "/not/used"}
        reg = {"bootstrap": {"uv": "/unused/uv"}, "resources": {"eg2_native": {}, "eg2_runtime": env_entry}}
        registry_path.write_text(json.dumps(reg))
        with mock.patch.object(BOOT, "validate_config"), mock.patch.object(BOOT, "registry_model_path", return_value=self.root / "models/native"), mock.patch.object(BOOT, "verify_model", return_value={"status": "MODEL_ARTIFACT_VERIFIED"}), mock.patch.object(BOOT, "verify_environment", side_effect=[BOOT.Blocked("RUNTIME_IMPORT_MISSING"), BOOT.Blocked("RUNTIME_IMPORT_MISSING")]), mock.patch.object(BOOT, "recover_environment", return_value={"status": "ENV_READY_MODEL_FREE", "entry": dict(env_entry, path=str(self.root / "environments/new"))}) as recover:
            result = BOOT.run(self.cfg, reg, recover=True, root=self.root, registry_path=registry_path, offline=True)
        self.assertEqual(result["status"], "READY_MODEL_FREE")
        recover.assert_called_once()
        self.assertEqual(json.loads(registry_path.read_text())["resources"]["eg2_runtime"]["path"], str(self.root / "environments/new"))

    def test_failed_environment_recovery_does_not_publish_registry(self):
        registry_path = self.registry_path(); registry_path.parent.mkdir(parents=True)
        published_env = self.root / "environments/old"
        published_env.mkdir(parents=True)
        marker = published_env / "qualified-marker"
        marker.write_text("preserve")
        env_entry = {"logical_id": self.cfg["runtime"]["id"], "lock_sha256": self.cfg["runtime"]["lock_sha256"], "path": str(published_env), "python": "/not/used"}
        reg = {"bootstrap": {"uv": "/unused/uv"}, "resources": {"eg2_native": {}, "eg2_runtime": env_entry}}
        original = json.dumps(reg)
        registry_path.write_text(original)
        with mock.patch.object(BOOT, "validate_config"), mock.patch.object(BOOT, "registry_model_path", return_value=self.root / "models/native"), mock.patch.object(BOOT, "verify_model", return_value={"status": "MODEL_ARTIFACT_VERIFIED"}), mock.patch.object(BOOT, "verify_environment", side_effect=[BOOT.Blocked("RUNTIME_IMPORT_MISSING"), BOOT.Blocked("RUNTIME_IMPORT_MISSING")]), mock.patch.object(BOOT, "recover_environment", side_effect=BOOT.Blocked("LOCK_SYNC_FAILED")):
            with self.assertRaisesRegex(BOOT.Blocked, "LOCK_SYNC_FAILED"):
                BOOT.run(self.cfg, reg, recover=True, root=self.root, registry_path=registry_path)
        self.assertEqual(registry_path.read_text(), original)
        self.assertEqual(marker.read_text(), "preserve")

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

    def test_missing_registry_reconstructs_from_intact_resources_without_recovery(self):
        registry_path = self.root / "registry/resources.json"
        model_path = self.root / "models/embeddinggemma-2" / self.cfg["model"]["revision"] / "safetensors"
        env_path = self.root / "environments" / self.cfg["runtime"]["id"]
        with mock.patch.object(BOOT, "validate_config"), mock.patch.object(BOOT, "verify_model", return_value={"status": "MODEL_ARTIFACT_VERIFIED"}), mock.patch.object(BOOT, "verify_environment", return_value={"status": "ENV_READY_MODEL_FREE"}), mock.patch.object(BOOT, "recover_model", side_effect=AssertionError("model recovery")), mock.patch.object(BOOT, "recover_environment", side_effect=AssertionError("environment recovery")):
            result = BOOT.run(None, None, recover=True, root=self.root, registry_path=registry_path)
        self.assertEqual(result["status"], "READY_MODEL_FREE")
        saved = json.loads(registry_path.read_text())
        self.assertEqual(Path(saved["resources"]["eg2_native"]["path"]), model_path.resolve())
        self.assertEqual(Path(saved["resources"]["eg2_runtime"]["path"]), env_path.resolve())

    def test_lock_parser_exposes_every_transitive_package_pin(self):
        packages = BOOT.locked_package_versions(BOOT.REPO / self.cfg["runtime"]["lock_path"])
        self.assertEqual(len(packages), 48)
        self.assertIn("torch", packages)
        self.assertIn("numpy", packages)


if __name__ == "__main__":
    unittest.main()
