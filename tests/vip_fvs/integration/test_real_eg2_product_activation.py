"""Model-free integration tests for A6 real-EG2 shared interface activation."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest


def _make_receipt_and_model(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from persistent_local_index.model_space import canonical_json
    import vip_fvs.eg2_model_loader as eg2_loader
    from vip_fvs.eg2_model_loader import EG2_REQUIRED_ARTIFACTS, verify_eg2_artifact_inventory
    from vip_fvs.local_semantic import RealEG2Profile

    model_root = tmp_path / "eg2_model"
    model_root.mkdir()
    for rel, _expected in EG2_REQUIRED_ARTIFACTS:
        p = model_root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(f"asset:{rel}".encode("utf-8"))
    monkeypatch.setattr(
        eg2_loader,
        "EG2_REQUIRED_ARTIFACTS",
        tuple((rel, None) for rel, _expected in EG2_REQUIRED_ARTIFACTS),
    )
    inventory = verify_eg2_artifact_inventory(model_root)
    inv_sha = hashlib.sha256(canonical_json(inventory).encode("utf-8")).hexdigest()
    by_path = {e["path"]: e["observed_sha256"] for e in inventory}
    pt_p = RealEG2Profile(
        profile_id="vip07-real-eg2-point-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256=str(by_path["model.safetensors"]),
        processor_digest=str(by_path["processor_config.json"]),
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-point-contract-v1",
        preprocessing_id="vip07-real-eg2-image-224-v1",
        prompt_name="Retrieval-query",
        artifact_inventory_sha256=inv_sha,
        representation_kind="POINT",
    )
    vd_p = RealEG2Profile(
        profile_id="vip07-real-eg2-video-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256=str(by_path["model.safetensors"]),
        processor_digest=str(by_path["processor_config.json"]),
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-video-contract-v1",
        preprocessing_id="vip07-real-eg2-video-140t-v1",
        prompt_name="Retrieval-query",
        artifact_inventory_sha256=inv_sha,
        representation_kind="VIDEO_WINDOW",
    )
    receipt = {
        "schema_id": "vip07.real-eg2-qualification-receipt.v1",
        "campaign_id": "camp-int-1",
        "disposition": "QUALIFIED_REAL_EG2",
        "qualification_mode": "REAL_EG2",
        "is_qualified_real_eg2": True,
        "is_test_double": False,
        "profile_fingerprint": pt_p.profile_fingerprint,
        "profiles": {
            "point_profile_fingerprint": pt_p.profile_fingerprint,
            "video_profile_fingerprint": vd_p.profile_fingerprint,
        },
        "model_loads": 1,
        "model_loaded": True,
        "encoded_inputs": 6,
        "artifact_inventory": inventory,
        "processor_observations": [{"modality": "video", "evidence_scope": "preflight"}],
        "persistence_evidence": {"point_generation_id": "g1", "video_generation_id": "g2"},
        "retrieval_evidence": {
            "point_hit_count": 1,
            "video_hit_count": 1,
            "incompatible_synthetic_read_refused": True,
            "incompatible_profile_read_refused": True,
        },
        "resource_snapshots": [
            {
                "elapsed_seconds": 1.0,
                "peak_rss_bytes": 100,
                "mps_allocated_bytes": 100,
                "mps_driver_bytes": 100,
                "temp_bytes": 100,
            }
        ],
        "input_ledger": [
            {"operation": "text", "status": "EXECUTED"},
            {"operation": "image", "status": "EXECUTED"},
            {"operation": "video", "status": "EXECUTED"},
        ],
    }
    receipt_path = tmp_path / "receipt.json"
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
    receipt_sha = hashlib.sha256(canonical_json(receipt).encode("utf-8")).hexdigest()
    return model_root, receipt_path, receipt_sha


def test_startup_flags_process_cache_invalidation_and_no_ambient_env(tmp_path, monkeypatch):
    from vip_fvs.eg2_model_loader import load_real_eg2_session_bundle
    from vip_fvs.trusted_discovery_context import (
        clear_process_local_real_eg2_bundle_cache,
        resolve_process_local_real_eg2_bundle,
        validate_real_eg2_startup_flags,
    )

    clear_process_local_real_eg2_bundle_cache()
    # Ambient env must be ignored
    monkeypatch.setenv("VIP_FVS_REAL_EG2_MODEL_ROOT", str(tmp_path / "ambient"))
    monkeypatch.setenv("VIP_FVS_REAL_EG2_RECEIPT_JSON", str(tmp_path / "ambient.json"))
    monkeypatch.setenv("VIP_FVS_EXPECTED_REAL_EG2_RECEIPT_SHA256", "a" * 64)
    assert (
        validate_real_eg2_startup_flags(
            model_root=None, receipt_path=None, expected_receipt_sha256=None
        )
        is None
    )

    with pytest.raises(ValueError, match="REAL_EG2_STARTUP_FLAGS_INCOMPLETE"):
        validate_real_eg2_startup_flags(
            model_root=str(tmp_path), receipt_path=None, expected_receipt_sha256="a" * 64
        )

    model_root, receipt_path, receipt_sha = _make_receipt_and_model(tmp_path, monkeypatch)
    cfg = validate_real_eg2_startup_flags(
        model_root=str(model_root),
        receipt_path=str(receipt_path),
        expected_receipt_sha256=receipt_sha,
    )
    assert cfg is not None

    load_calls = {"count": 0}

    def _unit(items):
        arr = np.zeros((len(list(items)), 768), dtype=np.float32)
        arr[:, 0] = 1.0
        return arr

    class _FakeModel:
        def __init__(self, *_a, **_kw):
            load_calls["count"] += 1

        def __getitem__(self, idx):
            return SimpleNamespace(
                processor=lambda **_kw: {"input_ids": np.zeros((1, 4)), "num_frames": [4]}
            )

        def encode_query(self, items, **_kw):
            return _unit(items)

        def encode(self, items, **_kw):
            return _unit(items)

    fake_torch = SimpleNamespace(
        bfloat16="bf16",
        backends=SimpleNamespace(mps=SimpleNamespace(is_available=lambda: True)),
    )

    def _loader(c):
        return load_real_eg2_session_bundle(
            model_root=c.model_root,
            receipt_path=c.receipt_path,
            expected_receipt_sha256=c.expected_receipt_sha256,
            _sentence_transformer_cls=_FakeModel,
            _torch_module=fake_torch,
            _offline_override_for_test=True,
        )

    b1 = resolve_process_local_real_eg2_bundle(cfg, _loader=_loader)
    b2 = resolve_process_local_real_eg2_bundle(cfg, _loader=_loader)
    assert b1 is b2
    assert load_calls["count"] == 1

    # Failed initialization with changed config invalidates stale cache and leaves nothing cached
    bad_cfg = validate_real_eg2_startup_flags(
        model_root=str(model_root),
        receipt_path=str(receipt_path),
        expected_receipt_sha256="f" * 64,
    )
    with pytest.raises(ValueError, match="REAL_EG2_RECEIPT_DIGEST_MISMATCH"):
        resolve_process_local_real_eg2_bundle(bad_cfg, _loader=_loader)

    # Next valid call must reload (cache was invalidated on config change/failure)
    b3 = resolve_process_local_real_eg2_bundle(cfg, _loader=_loader)
    assert b3 is not b1
    assert load_calls["count"] == 2
    clear_process_local_real_eg2_bundle_cache()


def test_cli_mcp_and_bridge_refuse_ambiguous_or_incomplete_real_eg2_flags(tmp_path):
    from vip_fvs import bridge, cli, mcp_server

    # CLI query-video refuses vip07-real-eg2-video-v1 without all 3 flags
    rc = cli.main(
        [
            "query-video",
            "--query",
            "dancer",
            "--index-root",
            str(tmp_path),
            "--generation-id",
            "a" * 64,
            "--revision-id",
            "12345678-1234-4123-8123-123456789abc",
            "--admission-receipt-sha256",
            "b" * 64,
            "--runtime-profile",
            "vip07-real-eg2-video-v1",
        ]
    )
    assert rc != 0

    # MCP server refuses missing both --fake-embedder and --real-eg2-*
    assert (
        mcp_server.main(
            [
                "--manifest",
                str(tmp_path / "m.json"),
                "--index-root",
                str(tmp_path),
            ]
        )
        == 2
    )

    # Bridge refuses --fake-embedder + --real-eg2-* ambiguity
    assert (
        bridge.main(
            [
                "--manifest",
                str(tmp_path / "m.json"),
                "--index-root",
                str(tmp_path),
                "--collections-db",
                str(tmp_path / "c.sqlite3"),
                "--fake-embedder",
                "--real-eg2-model-root",
                str(tmp_path),
            ]
        )
        == 2
    )
