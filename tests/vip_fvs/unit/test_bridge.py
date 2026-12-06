import io
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from unittest.mock import patch

from vip_fvs.bridge import (
    BridgeServer,
    MAX_LINE_BYTES,
    _build_server,
    _startup_config_fingerprint,
    _validate_product_collection_store,
    run_stdio,
)


def request(operation="search", arguments=None, **changes):
    value = {
        "protocol_version": 1, "request_id": "req-1", "operation": operation,
        "arguments": {} if arguments is None else arguments,
    }
    value.update(changes)
    return json.dumps(value, separators=(",", ":")).encode()


class BridgeProtocolTests(unittest.TestCase):
    def test_product_bridge_refuses_missing_collection_store_before_server_construction(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            args = SimpleNamespace(
                manifest=str(root / "manifest.json"), index_root=str(root / "index"),
                model_profile_json=None, source_manifest_json=[], allowed_inventory_root=None,
                source_playback_policy=None, preview_cache_root=None,
                expected_attestation_sha256=None, attribute_verified_occurrences=False,
                collections_db=None,
            )
            with (
                patch("vip_fvs.cli._validate_cli_input_file_nofollow"),
                patch("vip_fvs.cli._validate_cli_dir_nofollow"),
                patch("vip_fvs.cli._product_runtime", return_value=(SimpleNamespace(semantic_space=object()), None)),
                patch("vip_fvs.source_adapter.load_multi_source_manifest", return_value=object()),
                patch("vip_fvs.trusted_discovery_context.build_trusted_discovery_context", return_value=object()),
                patch("vip_fvs.desktop_workspace.load_synthetic_recovery_startup", return_value=None),
                patch.object(Path, "home", side_effect=AssertionError("host home path must not be consulted")),
                patch("vip_fvs.bridge.BridgeServer") as server,
            ):
                with self.assertRaisesRegex(ValueError, "COLLECTION_STORE_REQUIRED"):
                    _build_server(args)
            server.assert_not_called()

    def test_product_bridge_uses_explicit_store_and_ignores_ambient_recovery_authority(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            index = root / "index"
            index.mkdir()
            store = index / "collections.sqlite3"
            args = SimpleNamespace(
                manifest=str(root / "manifest.json"), index_root=str(index),
                model_profile_json=None, source_manifest_json=[], allowed_inventory_root=None,
                source_playback_policy=None, preview_cache_root=None,
                expected_attestation_sha256=None, attribute_verified_occurrences=False,
                collections_db=str(store), synthetic_recovery_config=None,
            )
            context = object()
            with (
                patch("vip_fvs.cli._validate_cli_input_file_nofollow"),
                patch("vip_fvs.cli._validate_cli_dir_nofollow"),
                patch("vip_fvs.cli._product_runtime", return_value=(SimpleNamespace(semantic_space=object()), None)),
                patch("vip_fvs.source_adapter.load_multi_source_manifest", return_value=object()),
                patch("vip_fvs.trusted_discovery_context.build_trusted_discovery_context", return_value=context),
                patch("vip_fvs.desktop_workspace.load_synthetic_recovery_startup", return_value=None) as recovery,
                patch.dict("os.environ", {"VIP_FVS_SYNTHETIC_RECOVERY_CONFIG": str(root / "ambient.json")}),
                patch("vip_fvs.bridge.BridgeServer", return_value="server") as server,
            ):
                self.assertEqual(_build_server(args), "server")
            recovery.assert_called_once_with(context, None)
            self.assertEqual(server.call_args.args[1], store)

    def test_product_bridge_rejects_supplied_recovery_config_before_server_construction(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            index = root / "index"
            index.mkdir()
            args = SimpleNamespace(
                manifest=str(root / "manifest.json"), index_root=str(index),
                model_profile_json=None, source_manifest_json=[], allowed_inventory_root=None,
                source_playback_policy=None, preview_cache_root=None,
                expected_attestation_sha256=None, attribute_verified_occurrences=False,
                collections_db=str(index / "collections.sqlite3"),
                synthetic_recovery_config=str(root / "rejected-recovery.json"),
            )
            with (
                patch("vip_fvs.cli._validate_cli_input_file_nofollow"),
                patch("vip_fvs.cli._validate_cli_dir_nofollow"),
                patch("vip_fvs.cli._product_runtime", return_value=(SimpleNamespace(semantic_space=object()), None)),
                patch("vip_fvs.source_adapter.load_multi_source_manifest", return_value=object()),
                patch("vip_fvs.trusted_discovery_context.build_trusted_discovery_context", return_value=object()),
                patch("vip_fvs.desktop_workspace.load_synthetic_recovery_startup", return_value=None),
                patch("vip_fvs.bridge.BridgeServer") as server,
            ):
                with self.assertRaisesRegex(ValueError, "SYNTHETIC_RECOVERY_CONFIG_REJECTED"):
                    _build_server(args)
            server.assert_not_called()

    def test_product_bridge_preserves_accepted_explicit_recovery_startup(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            index = root / "index"
            index.mkdir()
            args = SimpleNamespace(
                manifest=str(root / "manifest.json"), index_root=str(index),
                model_profile_json=None, source_manifest_json=[], allowed_inventory_root=None,
                source_playback_policy=None, preview_cache_root=None,
                expected_attestation_sha256=None, attribute_verified_occurrences=False,
                collections_db=str(index / "collections.sqlite3"),
                synthetic_recovery_config=str(root / "authorized-recovery.json"),
            )
            context = object()
            startup = {"authorized": True}
            with (
                patch("vip_fvs.cli._validate_cli_input_file_nofollow"),
                patch("vip_fvs.cli._validate_cli_dir_nofollow"),
                patch("vip_fvs.cli._product_runtime", return_value=(SimpleNamespace(semantic_space=object()), None)),
                patch("vip_fvs.source_adapter.load_multi_source_manifest", return_value=object()),
                patch("vip_fvs.trusted_discovery_context.build_trusted_discovery_context", return_value=context),
                patch("vip_fvs.desktop_workspace.load_synthetic_recovery_startup", return_value=startup) as recovery,
                patch("vip_fvs.bridge.BridgeServer", return_value="server") as server,
            ):
                self.assertEqual(_build_server(args), "server")
            recovery.assert_called_once_with(context, args.synthetic_recovery_config)
            self.assertEqual(server.call_args.args[2], startup)

    def test_product_collection_store_rejects_malformed_and_out_of_root_paths(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            index = root / "index"
            index.mkdir()
            canary = root / "canary.sqlite3"
            canary.write_text("untouched", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "COLLECTION_STORE_PATH_INVALID"):
                _validate_product_collection_store("relative.sqlite3", index)
            with self.assertRaisesRegex(ValueError, "COLLECTION_STORE_OUTSIDE_INDEX_ROOT"):
                _validate_product_collection_store(canary, index)
            self.assertEqual(canary.read_text(encoding="utf-8"), "untouched")

    def test_product_collection_store_rejects_symlink_hardlink_and_nonregular_files(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            index = root / "index"
            index.mkdir()
            target = index / "target.sqlite3"
            target.write_text("canary", encoding="utf-8")
            symlink = index / "symlink.sqlite3"
            symlink.symlink_to(target)
            hardlink = index / "hardlink.sqlite3"
            hardlink.hardlink_to(target)
            directory = index / "database-directory"
            directory.mkdir()
            for path, code in (
                (symlink, "COLLECTION_STORE_SYMLINK_REFUSED"),
                (hardlink, "COLLECTION_STORE_HARDLINK_REFUSED"),
                (directory, "COLLECTION_STORE_NOT_REGULAR_FILE"),
            ):
                with self.subTest(path=path), self.assertRaisesRegex(ValueError, code):
                    _validate_product_collection_store(path, index)
            self.assertEqual(target.read_text(encoding="utf-8"), "canary")

    def make_server(self, search=None, detail=None, similarity=None):
        patches = [
            patch("vip_fvs.bridge.build_search_tool", return_value=search or (lambda *_: {"status": "OK", "candidates": []})),
            patch("vip_fvs.bridge.build_candidate_detail_tool", return_value=detail or (lambda *_: {"status": "OK", "candidate": {}})),
            patch("vip_fvs.bridge.build_similarity_tool", return_value=similarity or (lambda *_: {"status": "NO_MATCH", "candidates": []})),
        ]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)
        return BridgeServer(object())

    def test_valid_search_preserves_request_id_and_handler_result(self):
        calls = []
        server = self.make_server(search=lambda *args: calls.append(args) or {"status": "OK", "candidates": []})

        response = json.loads(server.handle_line(request(arguments={"query": "plié"})))

        self.assertEqual(calls, [("plié", 5, None)])
        self.assertEqual(response["request_id"], "req-1")
        self.assertEqual(response["status"], "OK")

    def test_unknown_fields_and_operations_are_refused_before_dispatch(self):
        called = []
        server = self.make_server(search=lambda *_: called.append(True) or {"status": "OK"})
        bad_args = json.loads(request(arguments={"query": "plié", "source_path": "/private"}))

        response = json.loads(server.handle_line(json.dumps(bad_args).encode()))
        unknown = json.loads(server.handle_line(request("shell", {})))

        self.assertEqual(called, [])
        self.assertEqual(response["error_code"], "BRIDGE_ARGUMENTS_INVALID")
        self.assertEqual(unknown["error_code"], "BRIDGE_OPERATION_UNSUPPORTED")
        self.assertNotIn("source_path", json.dumps(response))

    def test_invalid_envelope_id_version_and_oversized_line_are_bounded(self):
        server = self.make_server()
        invalid_id = json.loads(server.handle_line(request(request_id="bad id")))
        bad_version = json.loads(server.handle_line(request(protocol_version=True)))
        too_large = json.loads(server.handle_line(b" " * (MAX_LINE_BYTES + 1)))

        self.assertEqual(invalid_id["error_code"], "BRIDGE_REQUEST_ID_INVALID")
        self.assertEqual(bad_version["error_code"], "BRIDGE_PROTOCOL_VERSION_UNSUPPORTED")
        self.assertEqual(too_large["error_code"], "BRIDGE_REQUEST_TOO_LARGE")
        self.assertLessEqual(len(server.handle_line(b" " * (MAX_LINE_BYTES + 1))), MAX_LINE_BYTES + 1)

    def test_duplicate_json_keys_are_rejected(self):
        server = self.make_server()
        response = json.loads(server.handle_line(
            b'{"protocol_version":1,"request_id":"req-1","operation":"search",'
            b'"arguments":{"query":"first","query":"second"}}'
        ))
        self.assertEqual(response["error_code"], "BRIDGE_REQUEST_INVALID")

    def test_run_stdio_serializes_lines_and_rejects_unterminated_input(self):
        server = self.make_server()
        source = io.BytesIO(request(arguments={"query": "plié"}) + b"\n{" )
        sink = io.BytesIO()

        run_stdio(server, stdin=source, stdout=sink)

        responses = sink.getvalue().splitlines()
        self.assertEqual(len(responses), 2)
        self.assertEqual(json.loads(responses[0])["request_id"], "req-1")
        self.assertEqual(json.loads(responses[1])["error_code"], "BRIDGE_REQUEST_INVALID")

    def test_desktop_operations_use_startup_store_and_reject_request_paths(self):
        with TemporaryDirectory() as folder:
            context = SimpleNamespace(
                manifest=SimpleNamespace(entries=(), manifest_digest="a" * 64),
                index_root=Path(folder) / "index", semantic_space=object(),
                engine=SimpleNamespace(build_generation_spec=lambda _: None),
                preview_cache_root=None, runtime=SimpleNamespace(image_embedder=object()),
            )
            server = BridgeServer(context, Path(folder) / "collections.sqlite3")
            created = json.loads(server.handle_line(request(
                "collection_create", {"title": "Favorites"}, request_id="collection-1"
            )))
            listed = json.loads(server.handle_line(request("collection_list", {"limit": 5})))
            bad = json.loads(server.handle_line(request("library", {"source_path": "/tmp/other"})))
            self.assertEqual(created["status"], "OK")
            self.assertEqual(listed["result"]["collections"][0]["title"], "Favorites")
            self.assertEqual(bad["error_code"], "BRIDGE_ARGUMENTS_INVALID")

    def test_bridge_run_identity_is_per_server_with_stable_startup_fingerprint(self):
        with TemporaryDirectory() as folder:
            context = SimpleNamespace(
                manifest=SimpleNamespace(entries=(), manifest_digest="a" * 64),
                index_root=Path(folder) / "index", semantic_space=object(),
                engine=SimpleNamespace(build_generation_spec=lambda _: None),
                preview_cache_root=None, runtime=SimpleNamespace(image_embedder=object()),
            )
            first = BridgeServer(context, Path(folder) / "collections.sqlite3")
            second = BridgeServer(context, Path(folder) / "collections.sqlite3")
            changed_store = BridgeServer(context, Path(folder) / "alternate.sqlite3")
            first_id = json.loads(first.handle_line(request("index_manager", {})))["result"]["process_identity"]
            second_id = json.loads(second.handle_line(request("index_manager", {})))["result"]["process_identity"]
            changed_id = json.loads(changed_store.handle_line(request("index_manager", {})))["result"]["process_identity"]
            self.assertNotEqual(first_id["run_id"], second_id["run_id"])
            self.assertEqual(first_id["config_fingerprint"], second_id["config_fingerprint"])
            self.assertNotEqual(first_id["config_fingerprint"], changed_id["config_fingerprint"])
            injected = json.loads(first.handle_line(request(
                "index_manager", {"collections_path": str(Path(folder) / "alternate.sqlite3")}
            )))
            self.assertEqual(injected["error_code"], "BRIDGE_ARGUMENTS_INVALID")
            first.close()
            second.close()
            changed_store.close()

    def test_startup_fingerprint_binds_checked_runtime_identity_and_fake_mode(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            common = dict(
                manifest=SimpleNamespace(manifest_digest="a" * 64),
                index_root=root / "index", semantic_space={"space": "synthetic"},
                engine=SimpleNamespace(), preview_cache_root=None,
            )
            real_a = SimpleNamespace(**common, runtime=SimpleNamespace(
                runtime_identity="runtime-a", fake=False
            ))
            real_b = SimpleNamespace(**common, runtime=SimpleNamespace(
                runtime_identity="runtime-b", fake=False
            ))
            fake_a = SimpleNamespace(**common, runtime=SimpleNamespace(
                runtime_identity="runtime-a", fake=True
            ))
            fingerprint = lambda context: _startup_config_fingerprint(context, None, None)

            self.assertNotEqual(fingerprint(real_a), fingerprint(real_b))
            self.assertNotEqual(fingerprint(real_a), fingerprint(fake_a))

    def test_reconcile_operation_uses_startup_authority_and_rejects_request_auth(self):
        with TemporaryDirectory() as folder:
            context = SimpleNamespace(
                manifest=SimpleNamespace(entries=(), manifest_digest="a" * 64),
                index_root=Path(folder) / "index", semantic_space=object(),
                engine=SimpleNamespace(build_generation_spec=lambda _: None),
                preview_cache_root=None, runtime=SimpleNamespace(image_embedder=object()),
            )
            server = BridgeServer(context, Path(folder) / "collections.sqlite3")

            refused = json.loads(server.handle_line(request("index_manager_reconcile", {})))
            injected = json.loads(server.handle_line(request(
                "index_manager_reconcile", {"synthetic_attestations": [], "journal_path": "/tmp/other"}
            )))

            self.assertEqual(refused["result"]["error_code"], "SYNTHETIC_RECOVERY_UNAVAILABLE")
            self.assertEqual(injected["error_code"], "BRIDGE_ARGUMENTS_INVALID")

            index_root = context.index_root
            index_root.mkdir()
            startup = {
                "journal_path": index_root / "multi-source-recovery.json",
                "previous_manifest": context.manifest,
                "attestations": ({"checked": True},), "authorizations": ({"checked": True},),
                "authorize_source": lambda _entry: True,
            }
            server = BridgeServer(context, Path(folder) / "other-collections.sqlite3", startup)
            with patch("vip_fvs.real_source_service.resume_multi_source_reconciliation") as resume:
                resume.return_value.operations = [SimpleNamespace(state="COMPLETE")]
                dispatched = json.loads(server.handle_line(request("index_manager_reconcile", {})))

            self.assertEqual(dispatched["status"], "OK")
            self.assertEqual(dispatched["result"]["complete_count"], 1)


if __name__ == "__main__":
    unittest.main()
