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
        config_root = Path(__file__).resolve().parents[2] / "config/runtime"
        self.cfg = json.loads((config_root / "eg2-mps-py313-darwin-arm64.json").read_text())
        self.cfg_v2 = json.loads((config_root / "eg2-mps-py313-darwin-arm64-v2.json").read_text())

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

    def test_v2_profile_is_approved_and_bound_to_its_lock(self):
        BOOT.validate_config(self.cfg_v2)
        changed = json.loads(json.dumps(self.cfg_v2))
        changed["runtime"]["lock_sha256"] = "0" * 64
        with self.assertRaisesRegex(BOOT.Blocked, "UNAPPROVED_DEPENDENCY_LOCK"):
            BOOT.validate_config(changed)

    def test_v2_runtime_entry_is_separate_from_preserved_v1_entry(self):
        registry = {"resources": {
            "eg2_runtime": {"logical_id": "legacy-v1"},
            "eg2_runtime_v2": {"logical_id": "successor-v2"},
        }}
        self.assertEqual(BOOT._runtime_entry(registry)["logical_id"], "legacy-v1")
        self.assertEqual(BOOT._runtime_entry(registry, self.cfg_v2)["logical_id"], "successor-v2")
        self.assertEqual(registry["resources"]["eg2_runtime"]["logical_id"], "legacy-v1")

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
            with self.assertRaisesRegex(BOOT.Blocked, "RUNTIME_PATH_SYMLINK"):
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

    def test_v2_registry_publication_waits_for_processor_preflight(self):
        registry_path = self.root / "registry/resources.json"
        registry_path.parent.mkdir(parents=True)
        original = {"schema_version": 1, "resources": {
            "eg2_runtime": {"logical_id": "legacy-v1", "lock_sha256": "old", "path": "/old", "python": "/old/bin/python"},
        }}
        registry_path.write_text(json.dumps(original))
        recovered_entry = {"logical_id": "successor-v2", "lock_sha256": self.cfg_v2["runtime"]["lock_sha256"], "path": str(self.root / "environments/successor-v2"), "python": str(self.root / "environments/successor-v2/bin/python")}
        def processor_check(_python, _model):
            current = json.loads(registry_path.read_text())
            self.assertNotIn("eg2_runtime_v2", current["resources"])
            return {"status": "PROCESSOR_READY_MODEL_FREE"}
        with mock.patch.object(BOOT, "validate_config"), \
             mock.patch.object(BOOT, "validate_runtime_root", return_value=self.root), \
             mock.patch.object(BOOT, "validate_registry_path", return_value=registry_path), \
             mock.patch.object(BOOT, "registry_model_path", return_value=self.root / "model"), \
             mock.patch.object(BOOT, "verify_model", return_value={"status": "MODEL_ARTIFACT_VERIFIED"}), \
             mock.patch.object(BOOT, "verify_environment", side_effect=[BOOT.Blocked("RUNTIME_IDENTITY_MISMATCH"), BOOT.Blocked("RUNTIME_PACKAGES_INCOMPLETE")]), \
             mock.patch.object(BOOT, "recover_environment", return_value={"status": "ENV_READY_MODEL_FREE", "entry": recovered_entry, "python": recovered_entry["python"]}), \
             mock.patch.object(BOOT, "validate_runtime_subpath", return_value=self.root / "locks"), \
             mock.patch.object(BOOT, "atomic_json", side_effect=lambda path, value: Path(path).write_text(json.dumps(value))), \
             mock.patch.object(BOOT, "verify_processor_runtime", side_effect=processor_check):
            result = BOOT.run(self.cfg_v2, original, recover=True, root=self.root, registry_path=registry_path)
        self.assertEqual(result["processor"]["status"], "PROCESSOR_READY_MODEL_FREE")
        final = json.loads(registry_path.read_text())
        self.assertEqual(final["resources"]["eg2_runtime"]["logical_id"], "legacy-v1")
        self.assertEqual(final["resources"]["eg2_runtime_v2"], dict(recovered_entry, status="ENV_READY_MODEL_FREE"))

    def test_v2_reuses_verified_unregistered_runtime_and_publishes_after_processor(self):
        registry_path = self.root / "registry/resources.json"
        registry_path.parent.mkdir(parents=True)
        original = {"schema_version": 1, "resources": {"eg2_runtime": {"logical_id": "legacy-v1"}}}
        registry_path.write_text(json.dumps(original))
        runtime_python = self.root / "environments/v2/bin/python"
        runtime_python.parent.mkdir(parents=True)
        runtime_python.touch()
        discovered = {"logical_id": "v2-recovered-123", "lock_sha256": self.cfg_v2["runtime"]["lock_sha256"], "path": str(runtime_python.parent.parent), "python": str(runtime_python)}
        def processor_check(_python, _model):
            current = json.loads(registry_path.read_text())
            self.assertNotIn("eg2_runtime_v2", current["resources"])
            return {"status": "PROCESSOR_READY_MODEL_FREE"}
        with mock.patch.object(BOOT, "validate_config"), \
             mock.patch.object(BOOT, "validate_runtime_root", return_value=self.root), \
             mock.patch.object(BOOT, "validate_registry_path", return_value=registry_path), \
             mock.patch.object(BOOT, "registry_model_path", return_value=self.root / "model"), \
             mock.patch.object(BOOT, "verify_model", return_value={"status": "MODEL_ARTIFACT_VERIFIED"}), \
             mock.patch.object(BOOT, "verify_environment", side_effect=[BOOT.Blocked("RUNTIME_IDENTITY_MISMATCH"), {"status": "ENV_READY_MODEL_FREE", "python": str(runtime_python)}]), \
             mock.patch.object(BOOT, "_discovered_registry", return_value={"resources": {"eg2_runtime_v2": discovered}}), \
             mock.patch.object(BOOT, "recover_environment", side_effect=AssertionError("should reuse verified runtime")), \
             mock.patch.object(BOOT, "validate_runtime_subpath", return_value=self.root / "locks"), \
             mock.patch.object(BOOT, "atomic_json", side_effect=lambda path, value: Path(path).write_text(json.dumps(value))), \
             mock.patch.object(BOOT, "verify_processor_runtime", side_effect=processor_check):
            result = BOOT.run(self.cfg_v2, original, recover=True, root=self.root, registry_path=registry_path)
        self.assertEqual(result["processor"]["status"], "PROCESSOR_READY_MODEL_FREE")
        final = json.loads(registry_path.read_text())
        self.assertEqual(final["resources"]["eg2_runtime"], original["resources"]["eg2_runtime"])
        self.assertEqual(final["resources"]["eg2_runtime_v2"], dict(discovered, status="ENV_READY_MODEL_FREE"))

    def test_v2_recovery_uses_approved_macos_wheel_floor(self):
        env = BOOT.uv_recovery_environment(self.root, offline=True, cfg=self.cfg_v2)
        self.assertEqual(env["MACOSX_DEPLOYMENT_TARGET"], "14.0")
        legacy = BOOT.uv_recovery_environment(self.root, offline=True, cfg=self.cfg)
        self.assertNotIn("MACOSX_DEPLOYMENT_TARGET", legacy)

    def test_processor_preflight_is_offline_and_never_constructs_model(self):
        output = json.dumps({"status": "PROCESSOR_READY_MODEL_FREE"})
        completed = BOOT.subprocess.CompletedProcess([], 0, output, "")
        with mock.patch.object(BOOT.subprocess, "run", return_value=completed) as run:
            result = BOOT.verify_processor_runtime(self.root / "bin/python", self.root / "model")
        self.assertEqual(result["status"], "PROCESSOR_READY_MODEL_FREE")
        argv = run.call_args.args[0]
        expression = argv[2]
        self.assertIn("AutoProcessor.from_pretrained", expression)
        self.assertIn("local_files_only=True", expression)
        self.assertNotIn("SentenceTransformer(", expression)
        self.assertNotIn("torch.load(", expression)
        self.assertEqual(run.call_args.kwargs["env"]["HF_HUB_OFFLINE"], "1")
        self.assertEqual(run.call_args.kwargs["env"]["TRANSFORMERS_OFFLINE"], "1")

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

    def test_recovery_rejects_nested_published_symlink_parent_before_file_probes(self):
        cfg = self.fixture_config()
        published = self.root / "models" / "native"
        published.mkdir(parents=True)
        # The first artifact is absent; the later nested artifact traverses this link.
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "config.json").write_bytes(b"fixture-3")
        (published / "1_Pooling").symlink_to(outside, target_is_directory=True)
        staging = self.root / "staging"; staging.mkdir()
        registry_path = self.registry_path(); registry_path.parent.mkdir(parents=True)
        logical = f"{cfg['model']['id']}@{cfg['model']['revision']}:safetensors:inventory-{cfg['model']['canonical_inventory_sha256'][:8]}"
        registry_path.write_text(json.dumps({"resources": {"eg2_native": {"logical_id": logical, "model_id": cfg["model"]["id"], "revision": cfg["model"]["revision"], "path": str(published)}}}))
        victim = published / "1_Pooling" / "config.json"
        original_exists, original_stat = Path.exists, Path.stat
        def guarded_probe(path, original, *args, **kwargs):
            if Path(path) == victim:
                raise AssertionError("published artifact probed through symlink parent")
            return original(path, *args, **kwargs)
        with mock.patch.object(BOOT, "validate_config"), \
             mock.patch.object(Path, "exists", new=lambda path: guarded_probe(path, original_exists)), \
             mock.patch.object(Path, "stat", new=lambda path, *a, **kw: guarded_probe(path, original_stat, *a, **kw)), \
             mock.patch.object(BOOT, "sha256", side_effect=AssertionError("artifact hashed before symlink rejection")):
            with self.assertRaisesRegex(BOOT.Blocked, "RUNTIME_PATH_SYMLINK"):
                BOOT.recover_model(cfg, published, staging, registry_path, root=self.root, source_dirs=[], fetch=lambda *_: self.fail("unexpected fetch"))

    def test_cache_missing_and_offline_blocks_explicitly(self):
        with self.assertRaisesRegex(BOOT.Blocked, "OFFLINE_ARTIFACT_UNAVAILABLE"):
            BOOT.obtain_artifact(self.cfg, self.cfg["model"]["artifacts"][0], self.root / "out", [], offline=True, fetch=lambda *_: self.fail("network used"))

    def test_verified_local_cache_satisfies_missing_artifact_offline(self):
        source = self.root / "cache/models"; source.mkdir(parents=True)
        data = b"cached"
        item = {"path": "config.json", "size_bytes": len(data), "sha256": __import__("hashlib").sha256(data).hexdigest()}
        (source / item["path"]).write_bytes(data)
        target = self.root / "staged" / item["path"]
        BOOT.obtain_artifact(self.cfg, item, target, [source], offline=True, fetch=lambda *_: self.fail("network used"), root=self.root)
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
        atomic = BOOT.atomic_json
        def check_locked(path, value):
            self.assertTrue((self.root / "locks/env_admin.lock").is_dir())
            return atomic(path, value)
        with mock.patch.object(BOOT, "validate_config"), mock.patch.object(BOOT, "verify_model", return_value={"status": "MODEL_ARTIFACT_VERIFIED"}), mock.patch.object(BOOT, "verify_environment", return_value={"status": "ENV_READY_MODEL_FREE"}), mock.patch.object(BOOT, "atomic_json", side_effect=check_locked), mock.patch.object(BOOT, "recover_model", side_effect=AssertionError("model recovery")), mock.patch.object(BOOT, "recover_environment", side_effect=AssertionError("environment recovery")):
            result = BOOT.run(None, None, recover=True, root=self.root, registry_path=registry_path)
        self.assertEqual(result["status"], "READY_MODEL_FREE")
        saved = json.loads(registry_path.read_text())
        self.assertEqual(Path(saved["resources"]["eg2_native"]["path"]), model_path.resolve())
        self.assertEqual(Path(saved["resources"]["eg2_runtime"]["path"]), env_path.resolve())

    def test_registry_loss_reuses_verified_recovered_model_and_environment(self):
        cfg = self.fixture_config()
        model = cfg["model"]
        model_path = self.root / "models/embeddinggemma-2" / model["revision"] / "safetensors.recovered-123"
        model_path.mkdir(parents=True)
        for i, item in enumerate(model["artifacts"]):
            target = model_path / item["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(f"fixture-{i}".encode())
        runtime_id = cfg["runtime"]["id"] + "-recovered-123"
        env_path = self.root / "environments" / runtime_id
        env_path.mkdir(parents=True)
        entry = {"logical_id": runtime_id, "lock_sha256": cfg["runtime"]["lock_sha256"], "path": str(env_path), "python": str(env_path / "bin/python")}
        registry_path = self.registry_path()
        with mock.patch.object(BOOT, "validate_config"), mock.patch.object(BOOT, "verify_environment", return_value={"status": "ENV_READY_MODEL_FREE"}), mock.patch.object(BOOT, "recover_model", side_effect=AssertionError("must rediscover model")), mock.patch.object(BOOT, "recover_environment", side_effect=AssertionError("must rediscover environment")):
            result = BOOT.run(cfg, None, recover=True, root=self.root, registry_path=registry_path)
        self.assertEqual(result["status"], "READY_MODEL_FREE")
        saved = json.loads(registry_path.read_text())
        self.assertEqual(Path(saved["resources"]["eg2_native"]["path"]), model_path.resolve())
        self.assertEqual(saved["resources"]["eg2_runtime"]["logical_id"], runtime_id)

    def test_registry_discovery_prefers_complete_recovered_versions_over_incomplete_canonical(self):
        cfg = self.fixture_config()
        model = cfg["model"]
        parent = self.root / "models/embeddinggemma-2" / model["revision"]
        canonical = parent / "safetensors"
        canonical.mkdir(parents=True)
        (canonical / "partial.bin").write_bytes(b"partial")
        recovered = parent / "safetensors.recovered-456"
        recovered.mkdir()
        for i, item in enumerate(model["artifacts"]):
            target = recovered / item["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(f"fixture-{i}".encode())
        runtime_id = cfg["runtime"]["id"]
        env_parent = self.root / "environments"
        (env_parent / runtime_id).mkdir(parents=True)
        recovered_runtime_id = runtime_id + "-recovered-456"
        recovered_env = env_parent / recovered_runtime_id
        recovered_env.mkdir()
        def verify_environment(cfg_arg, entry, *, root):
            if entry["logical_id"] != recovered_runtime_id:
                raise BOOT.Blocked("RUNTIME_IMPORT_MISSING")
            return {"status": "ENV_READY_MODEL_FREE"}
        with mock.patch.object(BOOT, "validate_config"), mock.patch.object(BOOT, "verify_environment", side_effect=verify_environment):
            registry = BOOT._discovered_registry(cfg, self.root.resolve())
        self.assertEqual(Path(registry["resources"]["eg2_native"]["path"]), recovered.resolve())
        self.assertEqual(registry["resources"]["eg2_runtime"]["logical_id"], recovered_runtime_id)

    def test_registry_and_environment_loss_finds_managed_interpreter(self):
        with tempfile.TemporaryDirectory() as managed:
            managed_root = Path(managed) / ".local/share/uv/python"
            interpreter = managed_root / "cpython-3.13.18/bin/python3.13"
            interpreter.parent.mkdir(parents=True)
            interpreter.write_text("stub")
            found = type("CP", (), {"returncode": 0, "stdout": str(interpreter) + "\n", "stderr": ""})()
            identity = type("CP", (), {"returncode": 0, "stdout": '{"python":"3.13.18","os":"Darwin","architecture":"arm64"}', "stderr": ""})()
            with mock.patch.object(BOOT, "subprocess") as process:
                process.run.side_effect = [found, identity]
                with mock.patch.object(Path, "home", return_value=Path(managed)):
                    resolved = BOOT.find_managed_interpreter(self.cfg, "/fixed/uv", self.root)
            self.assertEqual(resolved, interpreter.resolve())
            self.assertEqual(process.run.call_count, 2)

    def test_registry_and_environment_loss_rebuilds_from_managed_python_and_cache(self):
        cfg = self.fixture_config()
        model = cfg["model"]
        model_path = self.root / "models/embeddinggemma-2" / model["revision"] / "safetensors"
        for i, item in enumerate(model["artifacts"]):
            target = model_path / item["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(f"fixture-{i}".encode())
        managed_home = self.root / "home"
        managed_root = managed_home / ".local/share/uv/python"
        interpreter = managed_root / "cpython-3.13.18/bin/python3.13"
        interpreter.parent.mkdir(parents=True)
        interpreter.write_text("not-executed-by-test")
        calls = []
        def fake_run(argv, **kwargs):
            calls.append(argv)
            if argv[1:4] == ["python", "find", "--no-project"]:
                return __import__("subprocess").CompletedProcess(argv, 0, str(interpreter) + "\n", "")
            if Path(argv[0]).resolve() == interpreter.resolve():
                return __import__("subprocess").CompletedProcess(argv, 0, '{"python":"3.13.18","os":"Darwin","architecture":"arm64"}', "")
            if argv[1] == "venv":
                env_path = Path(argv[-1])
                (env_path / "bin").mkdir(parents=True)
                (env_path / "bin/python").symlink_to(interpreter)
            return __import__("subprocess").CompletedProcess(argv, 0, "", "")
        env_calls = 0
        def verify_env(*args, **kwargs):
            nonlocal env_calls
            env_calls += 1
            if env_calls <= 2:
                raise BOOT.Blocked("RUNTIME_INTERPRETER_MISSING")
            return {"status": "ENV_READY_MODEL_FREE"}
        registry_path = self.registry_path()
        with mock.patch.object(BOOT, "validate_config"), mock.patch.object(BOOT, "shutil") as shutil_mock, mock.patch.object(BOOT.subprocess, "run", side_effect=fake_run), mock.patch.object(BOOT, "verify_environment", side_effect=verify_env), mock.patch.object(Path, "home", return_value=managed_home):
            shutil_mock.which.return_value = "/fixed/uv"
            result = BOOT.run(cfg, None, recover=True, root=self.root, registry_path=registry_path, offline=True)
        self.assertEqual(result["status"], "READY_MODEL_FREE")
        self.assertTrue(any(call[1:3] == ["python", "find"] for call in calls), repr(calls))
        self.assertTrue(any(call[1:2] == ["venv"] for call in calls))
        self.assertTrue(any(call[1:3] == ["pip", "sync"] for call in calls))
        self.assertTrue(Path(json.loads(registry_path.read_text())["resources"]["eg2_runtime"]["path"]).is_dir())

    def test_missing_model_hierarchy_is_created_before_complete_publication(self):
        cfg = self.fixture_config()
        model = cfg["model"]
        published = self.root / "models/embeddinggemma-2" / model["revision"] / "safetensors"
        staging = self.root / "staging"
        staging.mkdir()
        registry_path = self.registry_path()
        registry_path.parent.mkdir(parents=True)
        logical = f"{model['id']}@{model['revision']}:safetensors:inventory-{model['canonical_inventory_sha256'][:8]}"
        registry_path.write_text(json.dumps({"resources": {"eg2_native": {"logical_id": logical, "model_id": model["id"], "revision": model["revision"], "path": str(published)}}}))
        def fetch(url, dest):
            index = int(Path(dest).name.split("-")[-1].split(".")[0]) if Path(dest).name.startswith("file-") else 3
            Path(dest).write_bytes(f"fixture-{index}".encode())
        with mock.patch.object(BOOT, "validate_config"):
            result = BOOT.recover_model(cfg, published, staging, registry_path, root=self.root, source_dirs=[], fetch=fetch)
        self.assertEqual(result["status"], "MODEL_ARTIFACT_VERIFIED")
        self.assertTrue(Path(result["path"]).is_dir())

    def test_registry_symlink_is_rejected_before_read(self):
        registry_path = self.registry_path()
        registry_path.parent.mkdir(parents=True)
        external = self.root / "external.json"
        external.write_text("{}")
        registry_path.symlink_to(external)
        original_read_text = Path.read_text
        def guarded_read_text(path, *args, **kwargs):
            if Path(path) == external:
                raise AssertionError("registry target read before symlink rejection")
            return original_read_text(path, *args, **kwargs)
        with mock.patch.object(BOOT, "REGISTRY", registry_path), mock.patch.object(BOOT, "DEFAULT_ROOT", self.root), mock.patch.object(BOOT, "CONFIG", Path(__file__).resolve().parents[2] / "config/runtime/eg2-mps-py313-darwin-arm64.json"), mock.patch.object(Path, "read_text", new=guarded_read_text):
            code = BOOT.main([])
        self.assertEqual(code, 2)

    def test_nested_recovery_source_symlink_parent_is_refused_before_read(self):
        source = self.root / "cache/models"
        source.mkdir(parents=True)
        outside = self.root / "outside"
        outside.mkdir()
        payload = outside / "config.json"
        payload.write_bytes(b"protected fixture")
        (source / "nested").symlink_to(outside, target_is_directory=True)
        item = {"path": "nested/config.json", "size_bytes": payload.stat().st_size, "sha256": __import__("hashlib").sha256(payload.read_bytes()).hexdigest()}
        with mock.patch.object(BOOT, "sha256", side_effect=AssertionError("source bytes read")):
            with self.assertRaisesRegex(BOOT.Blocked, "RUNTIME_PATH_SYMLINK"):
                BOOT.obtain_artifact(self.cfg, item, self.root / "staging/config.json", [source], offline=True, fetch=lambda *_: None, root=self.root)

    def test_lock_parser_exposes_every_transitive_package_pin(self):
        packages = BOOT.locked_package_versions(BOOT.REPO / self.cfg["runtime"]["lock_path"])
        self.assertEqual(len(packages), 48)
        self.assertIn("torch", packages)
        self.assertIn("numpy", packages)


if __name__ == "__main__":
    unittest.main()
