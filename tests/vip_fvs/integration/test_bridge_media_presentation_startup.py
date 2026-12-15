from __future__ import annotations

import hashlib
import importlib
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import pytest

_UNIT_FIXTURE_DIR = Path(__file__).resolve().parents[1] / "unit"
sys.path.insert(0, str(_UNIT_FIXTURE_DIR))
_media_fixtures = importlib.import_module("test_media_presentation")
_fixture = _media_fixtures._fixture
_signed_media_presentation_grant = _media_fixtures._signed_media_presentation_grant


def _startup_args(tmp_path: Path, config_path: Path | None, digest: str | None):
    index_root = tmp_path / "index"
    index_root.mkdir(exist_ok=True)
    collections = index_root / "collections.sqlite3"
    collections.touch(exist_ok=True)
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")
    return SimpleNamespace(
        manifest=str(manifest), index_root=str(index_root), fake_embedder=True,
        real_eg2_model_root=None, real_eg2_receipt_json=None,
        expected_real_eg2_receipt_sha256=None, source_manifest_json=[],
        source_playback_policy=None, preview_cache_root=None, allowed_inventory_root=None,
        expected_attestation_sha256=None, attribute_verified_occurrences=False,
        collections_db=str(collections), synthetic_recovery_config=None,
        model_profile_json=None, hybrid_config_json=None, video_config_json=None,
        visual_rag_config_json=None, image_reference_config_json=None,
        media_presentation_config=(str(config_path) if config_path is not None else None),
        expected_media_presentation_config_sha256=digest,
    )


def _patch_non_media_startup(monkeypatch, context):
    from vip_fvs import bridge, cli, desktop_workspace, source_adapter, trusted_discovery_context

    runtime = SimpleNamespace(semantic_space=object())
    monkeypatch.setattr(cli, "_product_runtime", lambda *args, **kwargs: (runtime, None))
    monkeypatch.setattr(source_adapter, "load_multi_source_manifest", lambda _path: object())
    monkeypatch.setattr(trusted_discovery_context, "build_trusted_discovery_context",
                        lambda **kwargs: context)
    monkeypatch.setattr(desktop_workspace, "load_synthetic_recovery_startup",
                        lambda _context, _config: None)
    monkeypatch.setattr(bridge, "_open_personal_local_library_search_from_transport_args",
                        lambda _args: (None, None))

    from vip_fvs import local_v2_session, personal_local_search_transport
    monkeypatch.setattr(local_v2_session, "open_local_v2_from_transport_args", lambda _args: None)
    monkeypatch.setattr(personal_local_search_transport,
                        "open_personal_local_search_from_transport_args", lambda _args: None)


def test_signed_synthetic_grant_and_paired_config_compose_into_actual_bridge_server(tmp_path, monkeypatch):
    from vip_fvs import bridge
    from vip_fvs.media_presentation import _load_synthetic_media_presentation_grant_for_test

    _service, base_authority, config_raw, *_ = _fixture(tmp_path)
    grant, test_trust, verified_at = _signed_media_presentation_grant(
        base_authority, ("MEDIA_PRESENTATION_READ",))
    admitted = _load_synthetic_media_presentation_grant_for_test(
        authority=base_authority, grant_envelope_bytes=grant,
        trust_store=test_trust, now=verified_at)
    config_path = tmp_path / "media-presentation.json"
    config_path.write_bytes(config_raw)
    digest = hashlib.sha256(config_raw).hexdigest()

    _patch_non_media_startup(monkeypatch, SimpleNamespace())
    args = _startup_args(tmp_path, config_path, digest)
    server = bridge._build_server(args, media_presentation_authority=admitted.authority)
    try:
        assert type(server) is bridge.BridgeServer
        assert server._media_presentation is not None
        assert server._media_presentation.source_key.to_dict() == admitted.source_key.to_dict()
        assert server._media_presentation.authority.grant_operations == ("MEDIA_PRESENTATION_READ",)
        assert "media_manifest" in server.operations
        assert "media_image" in server.operations
        server._media_presentation.manifest(server._media_presentation.default_scope, 8, 0)
        with pytest.raises(ValueError, match="OPERATION_DENIED"):
            server._media_presentation.publish_derivative(
                "frame-0", "CARD", Path(base_authority.prepared_root, "frames/frame-0.png").read_bytes())
    finally:
        server.close()


@pytest.mark.parametrize(
    ("config_path", "digest", "authority", "error"),
    [
        ("path", None, "authority", "MEDIA_CONFIG_FLAGS_INCOMPLETE"),
        ("path", "bad-digest", "authority", "MEDIA_CONFIG_DIGEST_MISMATCH"),
        ("path", "digest", None, "MEDIA_AUTHORITY_UNVERIFIED"),
    ],
)
def test_bridge_startup_rejects_partial_invalid_or_unauthorized_media_config(
    tmp_path, monkeypatch, config_path, digest, authority, error,
):
    from vip_fvs import bridge

    _service, base_authority, config_raw, *_ = _fixture(tmp_path)
    actual_path = tmp_path / "media-presentation.json"
    actual_path.write_bytes(config_raw)
    actual_digest = hashlib.sha256(config_raw).hexdigest()
    _patch_non_media_startup(monkeypatch, SimpleNamespace())
    args = _startup_args(
        tmp_path,
        actual_path if config_path == "path" else None,
        actual_digest if digest == "digest" else digest,
    )
    injected = base_authority if authority == "authority" else None

    with patch.object(bridge, "BridgeServer") as server_constructor:
        with pytest.raises(ValueError, match=error):
            bridge._build_server(args, media_presentation_authority=injected)
    server_constructor.assert_not_called()


def test_ordinary_main_keeps_media_optional_and_never_issues_test_authority(tmp_path, monkeypatch):
    from vip_fvs import bridge

    _patch_non_media_startup(monkeypatch, SimpleNamespace())
    from vip_fvs import media_presentation
    monkeypatch.setattr(
        media_presentation, "_issue_synthetic_fixture_authority_for_test",
        lambda **kwargs: (_ for _ in ()).throw(AssertionError("ordinary CLI used test issuer")),
    )
    monkeypatch.setattr(bridge, "run_stdio", lambda _server: None)
    args = _startup_args(tmp_path, None, None)
    with patch.object(bridge, "_build_server", wraps=bridge._build_server) as builder:
        result = bridge.main([
            "--manifest", args.manifest,
            "--index-root", args.index_root,
            "--collections-db", args.collections_db,
            "--fake-embedder",
        ])

    assert result == 0
    assert builder.call_count == 1
    assert builder.call_args.kwargs == {}
