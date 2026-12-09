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


def _write_test_double_runner(tmp_path: Path, text_log_path: Path) -> Path:
    """Create a test-only subprocess wrapper that injects nonqualifying EG2 test doubles."""
    runner = tmp_path / "run_with_eg2_double.py"
    runner.write_text(
        f"""import json, sys, types
from pathlib import Path
import numpy as np
import vip_fvs.eg2_model_loader as loader
import vip_fvs.video_serving as video_serving
import vip_fvs.hybrid_product_serving as hybrid_serving

_orig_load = loader.load_real_eg2_session_bundle
_orig_video = video_serving.search_admitted_video
_orig_hybrid = hybrid_serving.search_admitted_points_hybrid

class _FakeModel:
    def __init__(self, *_a, **_kw):
        with open({str(text_log_path)!r}, "a", encoding="utf-8") as f:
            f.write("LOAD\\n")
    def __getitem__(self, _idx):
        return types.SimpleNamespace(processor=lambda **_kw: {{"input_ids": np.zeros((1, 4)), "num_frames_per_video": [4]}})
    def encode_query(self, items, **_kw):
        items = list(items)
        with open({str(text_log_path)!r}, "a", encoding="utf-8") as f:
            f.write(f"TEXT:{{len(items)}}\\n")
        arr = np.zeros((len(items), 768), dtype=np.float32)
        arr[:, 0] = 1.0
        return arr
    def encode(self, items, **_kw):
        items = list(items)
        op = "VIDEO" if (items and isinstance(items[0], dict) and "video" in items[0]) else "IMAGE"
        with open({str(text_log_path)!r}, "a", encoding="utf-8") as f:
            f.write(f"{{op}}:{{len(items)}}\\n")
        arr = np.zeros((len(items), 768), dtype=np.float32)
        arr[:, 0] = 1.0
        return arr

_fake_torch = types.SimpleNamespace(
    bfloat16="bf16",
    backends=types.SimpleNamespace(mps=types.SimpleNamespace(is_available=lambda: True)),
)

loader.EG2_REQUIRED_ARTIFACTS = tuple((rel, None) for rel, _ in loader.EG2_REQUIRED_ARTIFACTS)
loader.load_real_eg2_session_bundle = lambda **kw: _orig_load(
    **kw, _sentence_transformer_cls=_FakeModel, _torch_module=_fake_torch, _offline_override_for_test=True
)
video_serving.search_admitted_video = lambda **kw: _orig_video(**kw, _allow_test_double_control_flow=True)
hybrid_serving.search_admitted_points_hybrid = lambda **kw: _orig_hybrid(**kw, _allow_test_double_control_flow=True)

mod_name = sys.argv[1]
sys.argv = [mod_name, *sys.argv[2:]]
if mod_name == "fixture_prep":
    from vip_fvs.stage_c_harness import main
elif mod_name == "cli":
    from vip_fvs.cli import main
elif mod_name == "mcp":
    from vip_fvs.mcp_server import main
elif mod_name == "bridge":
    from vip_fvs.bridge import main
else:
    raise SystemExit(2)
raise SystemExit(main())
""",
        encoding="utf-8",
    )
    return runner


def test_native_three_interface_real_mode_parity_and_stage_c_accounting(tmp_path, monkeypatch):
    import asyncio
    import os
    import subprocess
    import sys
    from dataclasses import asdict
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client
    from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory, opaque_id
    from gate0.policy import PolicyDecision
    from persistent_local_index.model_space import canonical_json
    from persistent_local_index.storage import (
        PersistedSample,
        append_source_segment,
        connect_db,
        open_or_create_generation,
    )
    from persistent_local_index.video_persistence import (
        AdmissionDecision as VideoAdmissionDecision,
        AdmissionTrustExpectation,
        VideoBuildSpec,
        append_video_window,
        begin_video_finalization,
        build_video_identity,
        open_video_revision,
        publish_real_eg2_video_admission,
        resume_video_finalization,
        temporal_binding_sha256,
        video_revision_paths,
    )
    from vip_fvs.eg2_runtime import (
        OrderedVideoFrame,
        OrderedVideoWindow,
        ProcessorReceipt,
        ordered_video_window_fingerprint,
    )
    from vip_fvs.lexical_sidecar import LexicalScope
    from vip_fvs.local_semantic import RealEG2Profile, resolve_real_eg2_runtime, semantic_space_for_real_eg2_profile
    from vip_fvs.multi_source_index import _manifest_binding, _persist_manifest_binding
    from vip_fvs.point_metadata_snapshot import (
        REAL_EG2_QUALIFICATION_V1,
        PointMetadataSnapshotRecord,
        build_point_metadata_snapshot,
        materialize_point_lexical_sidecar,
    )
    from vip_fvs.representation_admission import RealEG2RepresentationEvidence
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
    from vip_fvs.source_adapter import (
        MultiSourceManifest,
        SourceManifestEntry,
        _canonical_manifest_bytes,
        _manifest_body,
        save_multi_source_manifest,
    )
    from vip_fvs.stage_c_harness import (
        StageCBudgetExceeded,
        StageCCampaignBudget,
        StageCLedger,
        verify_cross_interface_parity,
    )

    model_root, receipt_path, receipt_sha = _make_receipt_and_model(tmp_path, monkeypatch)
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    inv = receipt["artifact_inventory"]
    inv_sha = hashlib.sha256(canonical_json(inv).encode("utf-8")).hexdigest()
    by_path = {e["path"]: e["observed_sha256"] for e in inv}

    point_profile = RealEG2Profile(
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
    video_profile = RealEG2Profile(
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

    # 1. Build fresh POINT generation + REAL_EG2_QUALIFIED_V1 snapshot + LexicalSidecar
    source_path = tmp_path / "ballet.mp4"
    source_path.write_bytes(b"synthetic-mp4-payload")
    src_sha = hashlib.sha256(b"synthetic-mp4-payload").hexdigest()
    auth = PolicyDecision(
        "policy-ballet", ("rev-ballet-1",), "DISCOVER", "SYNTHETIC",
        ("source_manifest", "discovery_authorization"), "LOCAL_ONLY", "LOCAL",
        "2030-01-01T00:00:00Z", None, "e" * 64, "ALLOW", True,
    )
    inventory = build_inventory(
        (SourceOccurrence("occ-ballet-1", "rev-ballet-1", "content-ballet-1", source_path),),
        {"rev-ballet-1": ProbeEvidence({"streams": [{"index": 0, "codec_type": "video"}]}, (1, 1000))},
        auth,
        now="2026-12-01T00:00:00Z",
    )
    sm_doc = {"records": list(inventory.source_records), "revision_ids": ["rev-ballet-1"]}
    sm_bytes = _canonical_manifest_bytes(sm_doc)
    sm_digest = hashlib.sha256(sm_bytes).hexdigest()
    source_manifest_path = tmp_path / "source_manifest.json"
    source_manifest_path.write_bytes(sm_bytes)
    sm_artifact_id = opaque_id("artifact", {"type": "source_manifest.json", "digest": sm_digest})

    entry = SourceManifestEntry(
        "rev-ballet-1", "content-ballet-1", source_path, src_sha, 0, "unique_probe",
        inventory.inventory_digest, auth.policy_decision_id, "PRESERVED", sm_artifact_id, sm_digest,
        "occ-ballet-1", "VERIFIED",
    )
    manifest_digest = hashlib.sha256(_canonical_manifest_bytes(_manifest_body((entry,)))).hexdigest()
    manifest = MultiSourceManifest((entry,), manifest_digest)
    manifest_path = tmp_path / "manifest.json"
    save_multi_source_manifest(manifest, manifest_path)

    point_index_root = tmp_path / "point_index"
    space = semantic_space_for_real_eg2_profile(point_profile)
    engine = PersistentLocalSemanticIndexEngine()
    pt_spec = engine.build_generation_spec(space)
    pt_paths = open_or_create_generation(point_index_root, pt_spec)
    thumb = tmp_path / "thumb_0.png"
    thumb.write_bytes(b"png")
    vec = np.zeros((1, 768), dtype=np.float32)
    vec[0, 0] = 1.0
    conn = connect_db(pt_paths)
    try:
        append_source_segment(
            pt_paths,
            conn,
            source_sha256=src_sha,
            source_metadata={
                "source_revision": "rev-ballet-1",
                "size_bytes": source_path.stat().st_size,
                "codec": "synthetic",
                "width": 16,
                "height": 16,
                "stream_index": 0,
                "timebase_num": 1,
                "timebase_den": 1000,
                "duration_seconds": 1.0,
            },
            samples=[PersistedSample(0, 1, 1000, 0.0, "00:00:00.000", thumb)],
            normalized_vectors=vec,
            expected_dim=768,
            stream_index=0,
        )
        with conn:
            conn.execute(
                "INSERT INTO source_locations (path, source_sha256, last_observed_size, last_observed_mtime_ns, last_observed_at) VALUES (?, ?, ?, ?, ?)",
                (str(source_path), src_sha, source_path.stat().st_size, source_path.stat().st_mtime_ns, "2026-12-01T00:00:00Z"),
            )
    finally:
        conn.close()
    _persist_manifest_binding(point_index_root, _manifest_binding(manifest, pt_spec.generation_id, pt_spec.space_id))

    pt_scope = LexicalScope(
        generation_id=pt_spec.generation_id,
        revision_id="rev-ballet-1",
        representation="POINT",
        semantic_space_id=pt_spec.space_id,
        runtime_identity=f"{point_profile.runtime_identity}:{point_profile.profile_fingerprint}",
    )
    pt_rec = PointMetadataSnapshotRecord(
        source_revision_id="rev-ballet-1",
        occurrence_id="occ-ballet-1",
        source_sample_pts=0,
        source_timebase_num=1,
        source_timebase_den=1000,
        selected_stream_index=0,
        occurrence_identity_state="VERIFIED",
        stream_attribution_state="VERIFIED",
        text="arabesque ballet movement",
        provenance_ref="transcript:0000",
        source_digest=src_sha,
        lifecycle="ACTIVE",
    )
    pt_snap = build_point_metadata_snapshot(
        pt_scope,
        [pt_rec],
        manifest_digest=manifest_digest,
        expected_attestation_sha256=None,
        synthetic_qualification=REAL_EG2_QUALIFICATION_V1,
    )
    derived_root = tmp_path / "derived"
    derived_root.mkdir()
    sidecar_path = derived_root / "sidecar.sqlite3"
    from vip_fvs.discovery_service import DiscoveryExecutionContext
    sidecar_rt = resolve_real_eg2_runtime(
        profile=point_profile,
        text_encoder=lambda items: np.repeat(vec, len(list(items)), axis=0),
        video_encoder=lambda _w: None,
        image_encoder=lambda items: np.repeat(vec, len(list(items)), axis=0),
        is_test_double=True,
    )
    sidecar_ctx = DiscoveryExecutionContext(
        index_root=point_index_root,
        manifest=manifest,
        runtime=sidecar_rt,
        semantic_space=space,
        engine=engine,
        inventory_payloads=(inventory,),
        active_generation_spec=pt_spec,
    )
    materialize_point_lexical_sidecar(
        sidecar_ctx,
        pt_snap,
        expected_snapshot_sha256=pt_snap.snapshot_digest,
        sidecar_path=sidecar_path,
        storage_root=derived_root,
    )
    hybrid_cfg_path = tmp_path / "hybrid_cfg.json"
    hybrid_cfg_path.write_text(
        json.dumps(
            {
                "expected_snapshot_sha256": pt_snap.snapshot_digest,
                "derived_storage_root": str(derived_root),
                "sidecar_path": str(sidecar_path),
                "snapshot": {
                    "schema_id": pt_snap.schema_id,
                    "synthetic_qualification": pt_snap.synthetic_qualification,
                    "manifest_digest": pt_snap.manifest_digest,
                    "expected_attestation_sha256": None,
                    "snapshot_digest": pt_snap.snapshot_digest,
                    "scope": asdict(pt_scope),
                    "records": [asdict(pt_rec)],
                },
            }
        ),
        encoding="utf-8",
    )

    # 2. Build fresh VIDEO_WINDOW generation + explicit admission
    window = OrderedVideoWindow(
        source_sha256=src_sha,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=10,
        timebase_num=1,
        timebase_den=30,
        construction_id=video_profile.window_construction_id,
        sampling_policy_id=video_profile.sampling_policy_id,
        sampling_policy_version=video_profile.sampling_policy_version,
        frames=(OrderedVideoFrame("f0", 1, "a" * 64, None),),
    )
    wf = ordered_video_window_fingerprint(window)
    tb = temporal_binding_sha256(
        window_fingerprint=wf,
        occurrence_id="occ-ballet-1",
        source_revision_id="rev-ballet-1",
        source_sha256=src_sha,
        authorization_ref="synthetic-authorization-001",
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=10,
        timebase_num=1,
        timebase_den=30,
    )
    vd_spec = VideoBuildSpec(
        runtime_identity=video_profile.profile_fingerprint,
        space={
            "schema_id": "vip07.video-space.v1",
            "representation_kind": "VIDEO_WINDOW",
            "model_identity": video_profile.model_identity,
            "processor_identity": video_profile.processor_identity,
            "encoder_contract_id": video_profile.encoder_contract_id,
            "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
            "dimension": 768,
            "dtype": "<f4",
            "normalization_tolerance": 1e-6,
        },
        policy={
            "schema_id": "vip07.video-policy.v1",
            "window_construction_id": video_profile.window_construction_id,
            "sampling_policy_id": video_profile.sampling_policy_id,
            "sampling_policy_version": video_profile.sampling_policy_version,
            "preprocessing_id": video_profile.preprocessing_id,
            "stream_selection_policy_id": video_profile.stream_selection_policy_id,
            "source_time_policy_id": video_profile.source_time_policy_id,
        },
        declared_inventory=[
            {
                "inventory_ordinal": 0,
                "occurrence_id": "occ-ballet-1",
                "source_revision_id": "rev-ballet-1",
                "source_sha256": src_sha,
                "authorization_ref": "synthetic-authorization-001",
            }
        ],
        expected_coverage=[
            {
                "expected_ordinal": 0,
                "window_fingerprint": wf,
                "source_sha256": src_sha,
                "stream_index": 0,
                "start_pts": 0,
                "end_pts_exclusive": 10,
                "timebase_num": 1,
                "timebase_den": 30,
                "construction_id": video_profile.window_construction_id,
                "sampling_policy_id": video_profile.sampling_policy_id,
                "sampling_policy_version": video_profile.sampling_policy_version,
                "occurrence_bindings": [
                    {
                        "occurrence_id": "occ-ballet-1",
                        "source_revision_id": "rev-ballet-1",
                        "authorization_ref": "synthetic-authorization-001",
                        "temporal_binding_sha256": tb,
                    }
                ],
            }
        ],
        qualification_mode="REAL_EG2",
    )
    vd_id = build_video_identity(vd_spec)
    video_index_root = tmp_path / "video_index"
    vd_paths = video_revision_paths(video_index_root, vd_id.video_generation_id, vd_id.video_revision_id)
    vd_receipt_obj = ProcessorReceipt(
        window_fingerprint=wf,
        frame_ids=("f0",),
        decoded_input_sha256s=("a" * 64,),
        retained_frame_count=1,
        output_frame_ids=("f0",),
        evidence_scope="preflight",
        processor_tensor_sha256=None,
        model_consumed_tensor_sha256=None,
    )
    with open_video_revision(vd_paths, vd_id, create=True) as store:
        append_video_window(
            store, window, vd_receipt_obj, vd_spec.expected_coverage[0]["occurrence_bindings"], vec[0]
        )
        begin_video_finalization(store)
    vd_seal = resume_video_finalization(vd_paths, vd_id)
    _, vd_adm_digest = publish_real_eg2_video_admission(
        vd_paths,
        vd_seal,
        VideoAdmissionDecision(decision="ADMITTED", trusted_authorization_ref="auth-stage-c"),
        AdmissionTrustExpectation(
            vd_id.video_generation_id,
            vd_id.video_revision_id,
            None,
            expected_qualification_mode="REAL_EG2",
        ),
        representation_evidence=RealEG2RepresentationEvidence(
            profile=video_profile,
            expected_profile_fingerprint=video_profile.profile_fingerprint,
            expected_campaign_id=str(receipt["campaign_id"]),
            expected_receipt_sha256=receipt_sha,
            qualification_receipt=receipt,
            is_test_double=False,
        ),
        expected_profile_fingerprint=video_profile.profile_fingerprint,
    )
    video_cfg_path = tmp_path / "video_cfg.json"
    video_cfg_path.write_text(
        json.dumps(
            {
                "profile_id": "vip07-real-eg2-video-v1",
                "index_root": str(video_index_root),
                "generation_id": vd_id.video_generation_id,
                "revision_id": vd_id.video_revision_id,
                "admission_receipt_sha256": vd_adm_digest,
            }
        ),
        encoding="utf-8",
    )

    # 3. Execute all 3 native interfaces sequentially via subprocesses with test-double wrapper
    repo = Path(__file__).resolve().parents[3]
    text_log = tmp_path / "eg2_ops.log"
    runner = _write_test_double_runner(tmp_path, text_log)
    env = {
        "PATH": os.environ.get("PATH", ""),
        "PYTHONPATH": f"{repo / 'src'}:{repo / 'experiments'}",
        "PYTHONNOUSERSITE": "1",
    }
    ledger = StageCLedger(budget=StageCCampaignBudget(max_model_loads=4, max_text_inputs=20))

    # 3a. CLI POINT hybrid
    cli_pt = subprocess.run(
        [
            sys.executable,
            str(runner),
            "cli",
            "query-multi",
            "--manifest",
            str(manifest_path),
            "--index-root",
            str(point_index_root),
            "--query",
            "arabesque",
            "--hybrid",
            "--source-manifest-json",
            str(source_manifest_path),
            "--attribute-verified-occurrences",
            "--hybrid-config-json",
            str(hybrid_cfg_path),
            "--real-eg2-model-root",
            str(model_root),
            "--real-eg2-receipt-json",
            str(receipt_path),
            "--expected-real-eg2-receipt-sha256",
            receipt_sha,
        ],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert cli_pt.returncode == 0, (cli_pt.stdout, cli_pt.stderr)
    cli_hybrid = json.loads(cli_pt.stdout.strip().splitlines()[-1])
    ledger.reserve_step(step_id="cli_point_hybrid", model_loads=1, text_inputs=1)

    # 3b. CLI VIDEO_WINDOW
    cli_vd = subprocess.run(
        [
            sys.executable,
            str(runner),
            "cli",
            "query-video",
            "--query",
            "arabesque",
            "--index-root",
            str(video_index_root),
            "--generation-id",
            vd_id.video_generation_id,
            "--revision-id",
            vd_id.video_revision_id,
            "--admission-receipt-sha256",
            vd_adm_digest,
            "--runtime-profile",
            "vip07-real-eg2-video-v1",
            "--real-eg2-model-root",
            str(model_root),
            "--real-eg2-receipt-json",
            str(receipt_path),
            "--expected-real-eg2-receipt-sha256",
            receipt_sha,
        ],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert cli_vd.returncode == 0, (cli_vd.stdout, cli_vd.stderr)
    cli_video = json.loads(cli_vd.stdout.strip().splitlines()[-1])
    ledger.reserve_step(step_id="cli_video", model_loads=1, text_inputs=1)

    # 3c. Native MCP stdio (1 server lifecycle -> both representations)
    async def _run_mcp():
        params = StdioServerParameters(
            command=sys.executable,
            args=[
                str(runner),
                "mcp",
                "--manifest",
                str(manifest_path),
                "--index-root",
                str(point_index_root),
                "--source-manifest-json",
                str(source_manifest_path),
                "--attribute-verified-occurrences",
                "--hybrid-config-json",
                str(hybrid_cfg_path),
                "--video-config-json",
                str(video_cfg_path),
                "--real-eg2-model-root",
                str(model_root),
                "--real-eg2-receipt-json",
                str(receipt_path),
                "--expected-real-eg2-receipt-sha256",
                receipt_sha,
            ],
            cwd=repo,
            env=env,
        )
        async with stdio_client(params) as (r_s, w_s):
            async with ClientSession(r_s, w_s) as client:
                await client.initialize()
                h_res = await client.call_tool("search_hybrid", {"query": "arabesque", "top_k": 5})
                v_res = await client.call_tool("search_video", {"query": "arabesque", "top_k": 5})
                return json.loads(h_res.content[0].text), json.loads(v_res.content[0].text)

    mcp_hybrid, mcp_video = asyncio.run(_run_mcp())
    ledger.reserve_step(step_id="mcp_both", model_loads=1, text_inputs=2)

    # 3d. Native Desktop Bridge stdio (1 bridge lifecycle -> both representations)
    collections_db = point_index_root / "collections.sqlite3"
    bridge_req = "\n".join(
        [
            json.dumps({"protocol_version": 1, "request_id": "r1", "operation": "search_hybrid", "arguments": {"query": "arabesque", "top_k": 5}}),
            json.dumps({"protocol_version": 1, "request_id": "r2", "operation": "search_video", "arguments": {"query": "arabesque", "top_k": 5}}),
        ]
    ) + "\n"
    bridge_proc = subprocess.run(
        [
            sys.executable,
            str(runner),
            "bridge",
            "--manifest",
            str(manifest_path),
            "--index-root",
            str(point_index_root),
            "--collections-db",
            str(collections_db),
            "--source-manifest-json",
            str(source_manifest_path),
            "--attribute-verified-occurrences",
            "--hybrid-config-json",
            str(hybrid_cfg_path),
            "--video-config-json",
            str(video_cfg_path),
            "--real-eg2-model-root",
            str(model_root),
            "--real-eg2-receipt-json",
            str(receipt_path),
            "--expected-real-eg2-receipt-sha256",
            receipt_sha,
        ],
        cwd=repo,
        env=env,
        input=bridge_req,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert bridge_proc.returncode == 0, (bridge_proc.stdout, bridge_proc.stderr)
    bridge_lines = [json.loads(line) for line in bridge_proc.stdout.strip().splitlines()]
    bridge_hybrid = bridge_lines[0]["result"]
    bridge_video = bridge_lines[1]["result"]
    ledger.reserve_step(step_id="bridge_both", model_loads=1, text_inputs=2)

    # 4. Cross-interface parity & Stage C accounting checks (IC-07..IC-14)
    parity = verify_cross_interface_parity(
        cli_hybrid=cli_hybrid,
        mcp_hybrid=mcp_hybrid,
        bridge_hybrid=bridge_hybrid,
        cli_video=cli_video,
        mcp_video=mcp_video,
        bridge_video=bridge_video,
    )
    assert parity["hybrid_parity"] is True
    assert parity["video_parity"] is True

    ops = text_log.read_text(encoding="utf-8").splitlines()
    assert ops.count("LOAD") == 4

    # Terminal stop on budget breach (IC-14)
    with pytest.raises(StageCBudgetExceeded, match="STAGE_C_MODEL_LOAD_LIMIT_EXCEEDED"):
        ledger.reserve_step(step_id="extra", model_loads=1)


def test_stage_c_executable_campaign_model_free_sc_t01_to_sc_t12(tmp_path, monkeypatch):
    from vip_fvs.stage_c_harness import (
        REQUIRED_STAGE_C_STEPS,
        StageCCampaignBudget,
        run_stage_c_campaign,
    )

    model_root, receipt_path, receipt_sha = _make_receipt_and_model(tmp_path, monkeypatch)
    text_log = tmp_path / "stage_c_ops.log"
    runner = _write_test_double_runner(tmp_path, text_log)

    work_root = tmp_path / "stage_c_work"
    receipt = run_stage_c_campaign(
        model_root=model_root,
        receipt_path=receipt_path,
        expected_receipt_sha256=receipt_sha,
        work_root=work_root,
        query="arabesque",
        budget=StageCCampaignBudget(max_model_loads=5, max_image_inputs=2, max_video_inputs=2, max_text_inputs=16),
        _subprocess_runner_script=runner,
    )
    # C48-01..C48-04, C48-07, C48-09, C48-12
    assert receipt["model_loads"] == 5
    assert receipt["encoded_image_inputs"] == 2
    assert receipt["encoded_video_inputs"] == 2
    assert receipt["is_test_double"] is True
    assert receipt["is_qualified_stage_c"] is False
    assert receipt["disposition"] == "STAGE_C_TEST_DOUBLE_VERIFIED"
    assert tuple(s["step_id"] for s in receipt["step_ledger"]) == REQUIRED_STAGE_C_STEPS
    assert all(snap["peak_rss_bytes"] > 0 for snap in receipt["resource_snapshots"])
    assert receipt["parity"]["hybrid_parity"] is True
    assert receipt["parity"]["video_parity"] is True

    # Exact reconciliation between recorded encoder operation events and final receipt (C48-04)
    ops = text_log.read_text(encoding="utf-8").splitlines()
    assert ops.count("LOAD") == receipt["model_loads"] == 5
    logged_images = sum(int(line.split(":")[1]) for line in ops if line.startswith("IMAGE:"))
    logged_videos = sum(int(line.split(":")[1]) for line in ops if line.startswith("VIDEO:"))
    logged_texts = sum(int(line.split(":")[1]) for line in ops if line.startswith("TEXT:"))
    assert logged_images == receipt["encoded_image_inputs"] == 2
    assert logged_videos == receipt["encoded_video_inputs"] == 2
    assert logged_texts == receipt["encoded_text_inputs"]
    assert logged_texts >= 6

    # C48-08: existing work root refuses without modification
    with pytest.raises(ValueError, match="STAGE_C_WORK_ROOT_ALREADY_EXISTS"):
        run_stage_c_campaign(
            model_root=model_root,
            receipt_path=receipt_path,
            expected_receipt_sha256=receipt_sha,
            work_root=work_root,
            _subprocess_runner_script=runner,
        )


def test_v2_startup_cache_binds_profile_and_refuses_synthetic_receipt_for_product_serving(tmp_path, monkeypatch):
    from vip_fvs.trusted_discovery_context import (
        clear_process_local_real_eg2_bundle_cache,
        resolve_process_local_real_eg2_bundle,
        validate_real_eg2_startup_flags,
    )

    clear_process_local_real_eg2_bundle_cache()
    model_root, receipt_path, receipt_sha = _make_receipt_and_model(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="REAL_EG2_V2_BINDING_FLAGS_INCOMPLETE"):
        validate_real_eg2_startup_flags(
            model_root=model_root, receipt_path=receipt_path,
            expected_receipt_sha256=receipt_sha, representation_version="direct-modality-v2",
        )
    base = validate_real_eg2_startup_flags(
        model_root=model_root, receipt_path=receipt_path,
        expected_receipt_sha256=receipt_sha, representation_version="direct-modality-v2",
        precall_binding_path=tmp_path / "binding.json", expected_precall_binding_sha256="a" * 64,
    )
    assert base is not None and base.representation_version == "direct-modality-v2"
    calls = []
    loader = lambda config: calls.append(config.expected_precall_binding_sha256) or object()
    first = resolve_process_local_real_eg2_bundle(base, _loader=loader)
    assert resolve_process_local_real_eg2_bundle(base, _loader=loader) is first
    changed = validate_real_eg2_startup_flags(
        model_root=model_root, receipt_path=receipt_path,
        expected_receipt_sha256=receipt_sha, representation_version="direct-modality-v2",
        precall_binding_path=tmp_path / "binding.json", expected_precall_binding_sha256="b" * 64,
    )
    second = resolve_process_local_real_eg2_bundle(changed, _loader=loader)
    assert second is not first
    assert calls == ["a" * 64, "b" * 64]
    with pytest.raises(ValueError, match="REAL_EG2_V2_SYNTHETIC_QUALIFICATION_NOT_SERVABLE"):
        resolve_process_local_real_eg2_bundle(base)
    clear_process_local_real_eg2_bundle_cache()


def test_stage_c_actual_stalled_child_watchdog_c48_05(tmp_path):
    import sys
    from vip_fvs.eg2_qualification import run_with_process_watchdog
    from vip_fvs.stage_c_harness import StageCLedger, StageCTerminalStop

    ledger = StageCLedger()
    ledger.reserve_step(step_id="cli_point_hybrid", model_loads=1, text_inputs=1)
    wd_dir = tmp_path / "stalled_wd"
    with pytest.raises(TimeoutError, match="EG2_WATCHDOG_PROCESS_TIMEOUT"):
        try:
            run_with_process_watchdog(
                [sys.executable, "-c", "import time; time.sleep(5.0)"],
                timeout_seconds=0.3,
                work_root=wd_dir,
                campaign_id="stage-c-stall-test",
            )
        except Exception as exc:
            ledger._latch_stop(str(exc))
            raise
    assert (wd_dir / "eg2_failure_receipt.json").is_file()
    assert ledger.terminated is True
    with pytest.raises(StageCTerminalStop, match="STAGE_C_CAMPAIGN_TERMINATED"):
        ledger.reserve_step(step_id="cli_video", model_loads=1)


def test_stage_c_child_resource_stop_prevents_second_child_c49_01_to_c49_07(tmp_path, monkeypatch):
    from vip_fvs.eg2_model_loader import load_real_eg2_session_bundle
    from vip_fvs.stage_c_harness import StageCCampaignBudget, run_stage_c_campaign

    model_root, receipt_path, receipt_sha = _make_receipt_and_model(tmp_path, monkeypatch)
    text_log = tmp_path / "ops_stop.log"
    runner = _write_test_double_runner(tmp_path, text_log)

    # C49-01, C49-02, C49-06, C49-07: RSS limit=1 stops Child 1 before constructor; Child 2 never launches
    work_rss = tmp_path / "work_rss_stop"
    with pytest.raises(RuntimeError, match="STAGE_C_FIXTURE_PREP_FAILED"):
        run_stage_c_campaign(
            model_root=model_root,
            receipt_path=receipt_path,
            expected_receipt_sha256=receipt_sha,
            work_root=work_rss,
            budget=StageCCampaignBudget(max_rss_bytes=1),
            _subprocess_runner_script=runner,
        )
    failure_receipt = json.loads((work_rss / "stage_c_failure_receipt.json").read_text(encoding="utf-8"))
    assert failure_receipt["terminal_stopped"] is True
    assert failure_receipt["failed_stage"] == "fixture_prep"
    assert failure_receipt["completed_stages"] == []
    assert failure_receipt["reserved_operations"]["model_loads"] == 1
    assert failure_receipt["reserved_operations"]["image_inputs"] == 2
    assert failure_receipt["reserved_operations"]["video_inputs"] == 2
    assert failure_receipt["actual_operations"]["model_loads"] == 1
    assert failure_receipt["actual_operations"]["image_inputs"] == 0
    assert failure_receipt["actual_operations"]["video_inputs"] == 0
    assert failure_receipt["failed_child_telemetry"]["model_loads"] == 1
    assert failure_receipt["failed_child_telemetry"]["terminal_stopped"] is True
    assert "STAGE_C_RSS_LIMIT_EXCEEDED" in failure_receipt["failed_child_telemetry"]["stop_reason"]
    assert not (work_rss / "telemetry_cli_pt.json").exists()
    assert not (work_rss / "wd_cli_pt").exists()
    assert not text_log.exists()

    # C49-03, C49-04, C49-05: Direct child tracker enforcement for MPS, disk, and failed encoder attempt
    tel_mps = tmp_path / "tel_mps.json"
    monkeypatch.setenv("VIP_FVS_STAGE_C_TELEMETRY_OUT", str(tel_mps))
    monkeypatch.setenv(
        "VIP_FVS_STAGE_C_LIMITS_JSON",
        json.dumps({"max_mps_driver_bytes": 100, "max_rss_bytes": 10 * 1024**3, "max_temp_disk_bytes": 64 * 1024**2}),
    )
    fake_torch_mps = SimpleNamespace(
        bfloat16="bf16",
        backends=SimpleNamespace(mps=SimpleNamespace(is_available=lambda: True)),
        mps=SimpleNamespace(current_allocated_memory=lambda: 512, driver_allocated_memory=lambda: 2048),
    )

    class _DummyModel:
        def __init__(self, *_a, **_kw):
            pass

        def __getitem__(self, _i):
            return SimpleNamespace(processor=lambda **_kw: {"input_ids": np.zeros((1, 4)), "num_frames_per_video": [4]})

        def encode_query(self, *_a, **_kw):
            raise RuntimeError("ENCODER_BOOM")

    with pytest.raises(RuntimeError, match="STAGE_C_MPS_DRIVER_LIMIT_EXCEEDED"):
        load_real_eg2_session_bundle(
            model_root=model_root,
            receipt_path=receipt_path,
            expected_receipt_sha256=receipt_sha,
            _sentence_transformer_cls=_DummyModel,
            _torch_module=fake_torch_mps,
            _offline_override_for_test=True,
        )
    mps_data = json.loads(tel_mps.read_text(encoding="utf-8"))
    assert mps_data["model_loads"] == 1
    assert mps_data["terminal_stopped"] is True
    assert "STAGE_C_MPS_DRIVER_LIMIT_EXCEEDED" in mps_data["stop_reason"]

    # C49-04: disk threshold stop
    disk_dir = tmp_path / "disk_temp"
    disk_dir.mkdir()
    (disk_dir / "blob.bin").write_bytes(b"0" * 100)
    tel_disk = tmp_path / "tel_disk.json"
    monkeypatch.setenv("VIP_FVS_STAGE_C_TELEMETRY_OUT", str(tel_disk))
    monkeypatch.setenv(
        "VIP_FVS_STAGE_C_LIMITS_JSON",
        json.dumps({"max_temp_disk_bytes": 10, "temp_root": str(disk_dir), "max_rss_bytes": 10 * 1024**3, "max_mps_driver_bytes": 10 * 1024**3}),
    )
    with pytest.raises(RuntimeError, match="STAGE_C_TEMP_DISK_LIMIT_EXCEEDED"):
        load_real_eg2_session_bundle(
            model_root=model_root,
            receipt_path=receipt_path,
            expected_receipt_sha256=receipt_sha,
            _sentence_transformer_cls=_DummyModel,
            _torch_module=SimpleNamespace(bfloat16="bf16", backends=SimpleNamespace(mps=SimpleNamespace(is_available=lambda: True))),
            _offline_override_for_test=True,
        )
    disk_data = json.loads(tel_disk.read_text(encoding="utf-8"))
    assert disk_data["terminal_stopped"] is True
    assert "STAGE_C_TEMP_DISK_LIMIT_EXCEEDED" in disk_data["stop_reason"]

    # C49-05: failed encoder attempt remains recorded
    tel_enc = tmp_path / "tel_enc.json"
    monkeypatch.setenv("VIP_FVS_STAGE_C_TELEMETRY_OUT", str(tel_enc))
    monkeypatch.setenv(
        "VIP_FVS_STAGE_C_LIMITS_JSON",
        json.dumps({"max_text_inputs": 5, "max_rss_bytes": 10 * 1024**3, "max_mps_driver_bytes": 10 * 1024**3, "max_temp_disk_bytes": 64 * 1024**2}),
    )
    bundle = load_real_eg2_session_bundle(
        model_root=model_root,
        receipt_path=receipt_path,
        expected_receipt_sha256=receipt_sha,
        _sentence_transformer_cls=_DummyModel,
        _torch_module=SimpleNamespace(bfloat16="bf16", backends=SimpleNamespace(mps=SimpleNamespace(is_available=lambda: True))),
        _offline_override_for_test=True,
    )
    with pytest.raises(RuntimeError, match="ENCODER_BOOM"):
        bundle.point_runtime.embed_texts(["arabesque"])
    enc_data = json.loads(tel_enc.read_text(encoding="utf-8"))
    assert enc_data["text_inputs"] == 1
    assert enc_data["terminal_stopped"] is True
    assert enc_data["stop_reason"] == "ENCODER_BOOM"
    assert any(op["operation"] == "pre_text" and op["unit_count"] == 1 for op in enc_data["operations"])


def test_stage_c_preventive_budget_resource_watchdog_and_empty_receipt_refusals(tmp_path):
    from vip_fvs.eg2_runtime import EG2ResourceSnapshot
    from vip_fvs.stage_c_harness import (
        StageCBudgetExceeded,
        StageCCampaignBudget,
        StageCEvidenceError,
        StageCLedger,
        StageCTerminalStop,
        build_stage_c_receipt,
    )

    # SC-T06: empty or incomplete campaign cannot qualify
    with pytest.raises(StageCEvidenceError, match="STAGE_C_INCOMPLETE_STEPS"):
        build_stage_c_receipt(
            ledger=StageCLedger(),
            fixture_evidence={},
            parity={},
            is_test_double=False,
        )

    # SC-T02, SC-T05: preventive reservation & permanent terminal stop
    ledger = StageCLedger(budget=StageCCampaignBudget(max_model_loads=1))
    ledger.reserve_step(step_id="fixture_prep", model_loads=1)
    with pytest.raises(StageCBudgetExceeded, match="STAGE_C_MODEL_LOAD_LIMIT_EXCEEDED"):
        ledger.reserve_step(step_id="cli_point_hybrid", model_loads=1)
    assert ledger.terminated is True
    with pytest.raises(StageCTerminalStop, match="STAGE_C_CAMPAIGN_TERMINATED"):
        ledger.reserve_step(step_id="after_stop", model_loads=0)

    # SC-T03: missing/invalid/negative resource observations refuse
    bad_ledger = StageCLedger()
    bad_ledger.reserve_step(step_id="fixture_prep", model_loads=1)
    with pytest.raises(StageCBudgetExceeded, match="STAGE_C_INVALID_RESOURCE_OBSERVATION"):
        bad_ledger.complete_step(
            step_id="fixture_prep",
            interface="fixture_prep",
            elapsed_seconds=0.0,
            resource_snapshot=EG2ResourceSnapshot(0.0, 0, 0, 0, 0),
            actual_model_loads=1,
        )

    # SC-T04: per-process deadline breach terminates campaign
    wd_ledger = StageCLedger(budget=StageCCampaignBudget(per_process_deadline_seconds=1.0))
    wd_ledger.reserve_step(step_id="cli_point_hybrid", model_loads=1)
    with pytest.raises(StageCBudgetExceeded, match="STAGE_C_PROCESS_DEADLINE_EXCEEDED"):
        wd_ledger.complete_step(
            step_id="cli_point_hybrid",
            interface="cli",
            elapsed_seconds=2.5,
            resource_snapshot=EG2ResourceSnapshot(2.5, 1024, 0, 0, 0),
            actual_model_loads=1,
        )
    assert wd_ledger.terminated is True


def test_stage_c_parity_rrf_score_mismatch_and_lexical_only_dense_none():
    from vip_fvs.stage_c_harness import StageCParityError, verify_cross_interface_parity

    def _hybrid_payload(score: float, *, dense_score: float | None = None, pts: int = 0):
        return {
            "status": "OK",
            "metadata_snapshot_id": "a" * 64,
            "original_query": "arabesque",
            "terminology": {"lookup_key": "arabesque", "canonical_terms": ["arabesque"], "status": "MATCHED"},
            "queries": ["arabesque"],
            "representation_kind": "POINT",
            "candidates": [
                {
                    "point_key": "pk-1",
                    "rank": 1,
                    "score": score,
                    "dense_score": dense_score,
                    "channel_ranks": [["LEXICAL_FTS5", 1]],
                    "query_provenance": [["LEXICAL_FTS5", "arabesque"]],
                    "exact_term_matches": ["arabesque"],
                    "exact_term_provenance": [["arabesque", "transcript:0000"]],
                    "source_revision_id": "rev-1",
                    "occurrence_id": "occ-1",
                    "source_sample_pts": pts,
                    "source_timebase_num": 1,
                    "source_timebase_den": 1000,
                    "selected_stream_index": 0,
                    "evidence_class": "MATCHED",
                    "binding_eligible": False,
                }
            ],
        }

    def _video_payload(score: float = 0.8, *, end_pts: int = 400):
        return {
            "status": "OK",
            "generation_id": "b" * 64,
            "revision_id": "12345678-1234-4123-8123-123456789abc",
            "video_space_id": "c" * 64,
            "profile_fingerprint": "d" * 64,
            "query": "arabesque",
            "representation_kind": "VIDEO_WINDOW",
            "hits": [
                {
                    "window_fingerprint": "e" * 64,
                    "rank": 1,
                    "score": score,
                    "start_pts": 0,
                    "end_pts_exclusive": end_pts,
                    "timebase_num": 1,
                    "timebase_den": 1000,
                    "stream_index": 0,
                    "source_sha256": "f" * 64,
                    "occurrence_bindings": [{"occurrence_id": "occ-1"}],
                    "evidence_class": "MATCHED",
                    "binding_eligible": False,
                }
            ],
        }

    # SC-T09: lexical-only candidate with dense_score=None succeeds
    res = verify_cross_interface_parity(
        cli_hybrid=_hybrid_payload(0.016393, dense_score=None),
        mcp_hybrid=_hybrid_payload(0.016393, dense_score=None),
        bridge_hybrid=_hybrid_payload(0.016393, dense_score=None),
        cli_video=_video_payload(),
        mcp_video=_video_payload(),
        bridge_video=_video_payload(),
    )
    assert res["hybrid_parity"] is True

    # SC-T08: different RRF score fails parity
    with pytest.raises(StageCParityError, match="STAGE_C_HYBRID_RRF_SCORE_MISMATCH"):
        verify_cross_interface_parity(
            cli_hybrid=_hybrid_payload(0.016393, dense_score=None),
            mcp_hybrid=_hybrid_payload(0.032000, dense_score=None),
            bridge_hybrid=_hybrid_payload(0.016393, dense_score=None),
            cli_video=_video_payload(),
            mcp_video=_video_payload(),
            bridge_video=_video_payload(),
        )

    # SC-T10: native temporal identity mismatch fails parity
    with pytest.raises(StageCParityError, match="STAGE_C_VIDEO_HIT_MISMATCH:end_pts_exclusive"):
        verify_cross_interface_parity(
            cli_hybrid=_hybrid_payload(0.016393, dense_score=None),
            mcp_hybrid=_hybrid_payload(0.016393, dense_score=None),
            bridge_hybrid=_hybrid_payload(0.016393, dense_score=None),
            cli_video=_video_payload(end_pts=400),
            mcp_video=_video_payload(end_pts=800),
            bridge_video=_video_payload(end_pts=400),
        )


def test_stage_c_execution_boundaries_f09_to_f11_050(tmp_path, monkeypatch):
    import os
    import time
    from vip_fvs.stage_c_harness import (
        StageCCampaignBudget,
        _read_child_telemetry,
        _run_fixture_prep_child,
        run_stage_c_campaign,
    )

    model_root, receipt_path, receipt_sha = _make_receipt_and_model(tmp_path, monkeypatch)

    # 1. F09: Excessive resource observation after first video window encoding prevents second
    tel_f09 = tmp_path / "tel_f09.json"
    monkeypatch.setenv("VIP_FVS_STAGE_C_TELEMETRY_OUT", str(tel_f09))
    monkeypatch.setenv(
        "VIP_FVS_STAGE_C_LIMITS_JSON",
        json.dumps(
            {
                "max_image_inputs": 2,
                "max_video_inputs": 2,
                "max_rss_bytes": 10 * 1024**3,
                "max_mps_driver_bytes": 1000,
                "max_temp_disk_bytes": 64 * 1024**2,
            }
        ),
    )

    video_calls: list[int] = []
    mps_state = {"driver": 200}

    class _F09DummyModel:
        def __init__(self, *_a, **_kw):
            pass

        def __getitem__(self, _i):
            return SimpleNamespace(processor=lambda **_kw: {"input_ids": np.zeros((1, 4)), "num_frames_per_video": [4]})

        def encode(self, inputs, **_kw):
            arr = np.ones((len(inputs), 768), dtype=np.float32)
            arr /= np.linalg.norm(arr, axis=1, keepdims=True)
            if isinstance(inputs[0], dict) and "video" in inputs[0]:
                video_calls.append(len(inputs))
                mps_state["driver"] = 5000
            return arr

    import vip_fvs.eg2_model_loader as loader
    orig_load = loader.load_real_eg2_session_bundle

    def _f09_load(**kw):
        return orig_load(
            **kw,
            _sentence_transformer_cls=_F09DummyModel,
            _torch_module=SimpleNamespace(
                bfloat16="bf16",
                backends=SimpleNamespace(mps=SimpleNamespace(is_available=lambda: True)),
                mps=SimpleNamespace(
                    current_allocated_memory=lambda: 100,
                    driver_allocated_memory=lambda: mps_state["driver"],
                ),
            ),
            _offline_override_for_test=True,
        )

    monkeypatch.setattr("vip_fvs.eg2_model_loader.load_real_eg2_session_bundle", _f09_load)
    with pytest.raises(RuntimeError, match="STAGE_C_MPS_DRIVER_LIMIT_EXCEEDED:5000"):
        _run_fixture_prep_child(
            model_root=model_root,
            receipt_path=receipt_path,
            expected_receipt_sha256=receipt_sha,
            work_root=tmp_path / "f09_work",
        )
    assert len(video_calls) == 1
    tel_f09_data = json.loads(tel_f09.read_text(encoding="utf-8"))
    assert tel_f09_data["terminal_stopped"] is True
    assert tel_f09_data["video_inputs"] == 1
    assert "STAGE_C_MPS_DRIVER_LIMIT_EXCEEDED:5000" in str(tel_f09_data["stop_reason"])
    monkeypatch.undo()

    # 2. F10a: Terminal child telemetry refuses and prevents subsequent stages
    bad_tel = tmp_path / "bad_tel.json"
    bad_tel.write_text(
        json.dumps(
            {
                "terminal_stopped": True,
                "stop_reason": "STAGE_C_MPS_DRIVER_LIMIT_EXCEEDED:999",
                "resource_snapshots": [{"elapsed_seconds": 0.1, "peak_rss_bytes": 1024}],
                "peak_rss_bytes": 1024,
                "is_test_double": True,
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="STAGE_C_CHILD_TERMINAL_STOPPED"):
        _read_child_telemetry(bad_tel, tmp_path)

    # 3. F10b: Failed MCP hybrid retrieval prevents the video request
    # 4. F11a: Stalled MCP server is terminated within the authorized deadline
    # 5. F11b: Final parity failure produces an attributable failure receipt
    text_log = tmp_path / "ops_050.log"
    base_runner = _write_test_double_runner(tmp_path, text_log)

    def _write_mode_runner(name: str, behavior: str) -> Path:
        p = tmp_path / f"runner_{name}.py"
        p.write_text(
            f"""import json, os, sys, time
from pathlib import Path
mode = sys.argv[1]
behavior = {behavior!r}
if mode == "mcp":
    tel_path = Path(os.environ["VIP_FVS_STAGE_C_TELEMETRY_OUT"])
    tel_path.write_text(json.dumps({{
        "is_test_double": True, "model_loads": 1, "image_inputs": 0, "video_inputs": 0, "text_inputs": 0,
        "peak_rss_bytes": 1024, "peak_mps_driver_bytes": 0,
        "resource_snapshots": [{{"elapsed_seconds": 0.01, "peak_rss_bytes": 1024}}],
        "operations": [{{"operation": "pre_load", "unit_count": 1}}],
        "terminal_stopped": False, "stop_reason": None,
    }}))
    if behavior == "mcp_stall":
        while True:
            raw = sys.stdin.readline()
            if not raw:
                break
            req = json.loads(raw)
            if req.get("method") == "initialize":
                sys.stdout.write(json.dumps({{"jsonrpc": "2.0", "id": req["id"], "result": {{
                    "protocolVersion": "2024-11-05", "capabilities": {{}},
                    "serverInfo": {{"name": "stall", "version": "0.1"}}
                }}}}) + "\\n")
                sys.stdout.flush()
            elif req.get("method") == "tools/call":
                time.sleep(5.0)
        raise SystemExit(0)
    if behavior == "mcp_hybrid_fail":
        calls_file = Path({str(tmp_path / "mcp_calls.txt")!r})
        while True:
            raw = sys.stdin.readline()
            if not raw:
                break
            req = json.loads(raw)
            if req.get("method") == "initialize":
                sys.stdout.write(json.dumps({{"jsonrpc": "2.0", "id": req["id"], "result": {{
                    "protocolVersion": "2024-11-05", "capabilities": {{}},
                    "serverInfo": {{"name": "fail", "version": "0.1"}}
                }}}}) + "\\n")
                sys.stdout.flush()
            elif req.get("method") == "tools/call":
                tname = req["params"]["name"]
                with calls_file.open("a", encoding="utf-8") as fh:
                    fh.write(tname + "\\n")
                sys.stdout.write(json.dumps({{"jsonrpc": "2.0", "id": req["id"], "result": {{
                    "content": [{{"type": "text", "text": json.dumps({{"ok": False, "error": "HYBRID_FAIL"}})}}],
                    "isError": True
                }}}}) + "\\n")
                sys.stdout.flush()
        raise SystemExit(0)
if behavior == "parity_mismatch" and mode == "bridge":
    import subprocess
    proc = subprocess.Popen(
        [sys.executable, {str(base_runner)!r}, *sys.argv[1:]],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert proc.stdin is not None and proc.stdout is not None and proc.stderr is not None
    idx_line = 0
    while True:
        raw_req = sys.stdin.readline()
        if not raw_req:
            break
        proc.stdin.write(raw_req)
        proc.stdin.flush()
        raw_resp = proc.stdout.readline()
        if not raw_resp:
            break
        doc = json.loads(raw_resp)
        if idx_line == 0:
            doc["result"]["candidates"][0]["score"] = 0.999999
        idx_line += 1
        sys.stdout.write(json.dumps(doc) + "\\n")
        sys.stdout.flush()
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        sys.stderr.write(proc.stderr.read())
    raise SystemExit(rc)
import runpy
sys.argv = [{str(base_runner)!r}, *sys.argv[1:]]
runpy.run_path({str(base_runner)!r}, run_name="__main__")
""",
            encoding="utf-8",
        )
        return p

    # F10b: MCP hybrid failure prevents search_video call
    work_hfail = tmp_path / "work_mcp_hfail"
    with pytest.raises(RuntimeError, match="STAGE_C_MCP_HYBRID"):
        run_stage_c_campaign(
            model_root=model_root,
            receipt_path=receipt_path,
            expected_receipt_sha256=receipt_sha,
            work_root=work_hfail,
            _subprocess_runner_script=_write_mode_runner("hfail", "mcp_hybrid_fail"),
        )
    assert (tmp_path / "mcp_calls.txt").read_text(encoding="utf-8").strip().splitlines() == ["search_hybrid"]
    hfail_rec = json.loads((work_hfail / "stage_c_failure_receipt.json").read_text(encoding="utf-8"))
    assert hfail_rec["failed_stage"] == "mcp_both"
    assert hfail_rec["terminal_stopped"] is True
    assert hfail_rec["completed_stages"] == ["fixture_prep", "cli_point_hybrid", "cli_video"]

    # F11a: Stalled MCP server is terminated within deadline (independently of async cleanup)
    work_stall = tmp_path / "work_mcp_stall"
    t_stall_0 = time.monotonic()
    with pytest.raises(TimeoutError, match="STAGE_C_MCP_WATCHDOG_TIMEOUT"):
        run_stage_c_campaign(
            model_root=model_root,
            receipt_path=receipt_path,
            expected_receipt_sha256=receipt_sha,
            work_root=work_stall,
            budget=StageCCampaignBudget(per_process_deadline_seconds=0.6),
            _subprocess_runner_script=_write_mode_runner("stall", "mcp_stall"),
        )
    stall_elapsed = time.monotonic() - t_stall_0
    assert stall_elapsed < 1.5
    stall_rec = json.loads((work_stall / "stage_c_failure_receipt.json").read_text(encoding="utf-8"))
    assert stall_rec["failed_stage"] == "mcp_both"
    assert stall_rec["terminal_stopped"] is True
    assert isinstance(stall_rec.get("mcp_server_pid"), int)
    assert stall_rec.get("mcp_server_terminated") is True
    with pytest.raises(ProcessLookupError):
        os.kill(int(stall_rec["mcp_server_pid"]), 0)

    # F11b: Final parity failure produces an attributable failure receipt
    work_parity = tmp_path / "work_parity_fail"
    with pytest.raises(Exception, match="STAGE_C_HYBRID_RRF_SCORE_MISMATCH"):
        run_stage_c_campaign(
            model_root=model_root,
            receipt_path=receipt_path,
            expected_receipt_sha256=receipt_sha,
            work_root=work_parity,
            _subprocess_runner_script=_write_mode_runner("parity", "parity_mismatch"),
        )
    parity_rec = json.loads((work_parity / "stage_c_failure_receipt.json").read_text(encoding="utf-8"))
    assert parity_rec["failed_stage"] == "final_verification"
    assert parity_rec["terminal_stopped"] is True
    assert parity_rec["completed_stages"] == [
        "fixture_prep",
        "cli_point_hybrid",
        "cli_video",
        "mcp_both",
        "bridge_both",
    ]
    assert "STAGE_C_HYBRID_RRF_SCORE_MISMATCH" in parity_rec["stop_reason"]


def test_stage_c_final_supervision_guard_051(tmp_path, monkeypatch):
    from vip_fvs.stage_c_harness import run_stage_c_campaign

    model_root, receipt_path, receipt_sha = _make_receipt_and_model(tmp_path, monkeypatch)
    text_log = tmp_path / "ops_051.log"
    base_runner = _write_test_double_runner(tmp_path, text_log)

    # 1. Refuse to launch bridge if MCP process termination is unconfirmed (e.g. pidfile removed)
    unconfirmed_runner = tmp_path / "runner_unconfirmed_mcp.py"
    unconfirmed_runner.write_text(
        f"""import os, runpy, sys
from pathlib import Path
if sys.argv[1] == "mcp":
    # Remove pidfile before exiting so supervisor cannot confirm MCP termination
    for p in Path({str(tmp_path / "work_unconfirmed")!r}).glob("mcp_server.pid"):
        p.unlink(missing_ok=True)
sys.argv = [{str(base_runner)!r}, *sys.argv[1:]]
runpy.run_path({str(base_runner)!r}, run_name="__main__")
""",
        encoding="utf-8",
    )
    work_unc = tmp_path / "work_unconfirmed"
    with pytest.raises(RuntimeError, match="STAGE_C_MCP_TERMINATION_UNCONFIRMED"):
        run_stage_c_campaign(
            model_root=model_root,
            receipt_path=receipt_path,
            expected_receipt_sha256=receipt_sha,
            work_root=work_unc,
            _subprocess_runner_script=unconfirmed_runner,
        )
    assert not (work_unc / "telemetry_bridge.json").exists()
    unc_rec = json.loads((work_unc / "stage_c_failure_receipt.json").read_text(encoding="utf-8"))
    assert unc_rec["failed_stage"] == "mcp_both"
    assert unc_rec["terminal_stopped"] is True

    # 2. Validate bridge hybrid response before sending video request
    bridge_calls_file = tmp_path / "bridge_calls.txt"
    bridge_fail_runner = tmp_path / "runner_bridge_hfail.py"
    bridge_fail_runner.write_text(
        f"""import json, os, runpy, sys
from pathlib import Path
if sys.argv[1] == "bridge":
    tel_path = Path(os.environ["VIP_FVS_STAGE_C_TELEMETRY_OUT"])
    tel_path.write_text(json.dumps({{
        "is_test_double": True, "model_loads": 1, "image_inputs": 0, "video_inputs": 0, "text_inputs": 0,
        "peak_rss_bytes": 1024, "peak_mps_driver_bytes": 0,
        "resource_snapshots": [{{"elapsed_seconds": 0.01, "peak_rss_bytes": 1024}}],
        "operations": [{{"operation": "pre_load", "unit_count": 1}}],
        "terminal_stopped": False, "stop_reason": None,
    }}))
    calls_path = Path({str(bridge_calls_file)!r})
    for raw in sys.stdin:
        req = json.loads(raw)
        with calls_path.open("a", encoding="utf-8") as fh:
            fh.write(str(req.get("operation")) + "\\n")
        sys.stdout.write(json.dumps({{"protocol_version": 1, "request_id": req.get("request_id"), "ok": False, "error": "BRIDGE_HYBRID_BOOM"}}) + "\\n")
        sys.stdout.flush()
    raise SystemExit(0)
sys.argv = [{str(base_runner)!r}, *sys.argv[1:]]
runpy.run_path({str(base_runner)!r}, run_name="__main__")
""",
        encoding="utf-8",
    )
    work_bhfail = tmp_path / "work_bridge_hfail"
    with pytest.raises(RuntimeError, match="STAGE_C_BRIDGE_HYBRID_ERROR:BRIDGE_HYBRID_BOOM"):
        run_stage_c_campaign(
            model_root=model_root,
            receipt_path=receipt_path,
            expected_receipt_sha256=receipt_sha,
            work_root=work_bhfail,
            _subprocess_runner_script=bridge_fail_runner,
        )
    assert bridge_calls_file.read_text(encoding="utf-8").strip().splitlines() == ["search_hybrid"]
    bhfail_rec = json.loads((work_bhfail / "stage_c_failure_receipt.json").read_text(encoding="utf-8"))
    assert bhfail_rec["failed_stage"] == "bridge_both"
    assert bhfail_rec["terminal_stopped"] is True


def test_stage_c_image_processor_contract_singleton_054(tmp_path, monkeypatch):
    from vip_fvs.stage_c_harness import _run_fixture_prep_child
    import vip_fvs.eg2_model_loader as loader

    model_root, receipt_path, receipt_sha = _make_receipt_and_model(tmp_path, monkeypatch)
    tel_054 = tmp_path / "tel_054.json"
    monkeypatch.setenv("VIP_FVS_STAGE_C_TELEMETRY_OUT", str(tel_054))
    monkeypatch.setenv(
        "VIP_FVS_STAGE_C_LIMITS_JSON",
        json.dumps(
            {
                "max_image_inputs": 2,
                "max_video_inputs": 2,
                "max_rss_bytes": 10 * 1024**3,
                "max_mps_driver_bytes": 10 * 1024**3,
                "max_temp_disk_bytes": 64 * 1024**2,
            }
        ),
    )

    image_call_sizes: list[int] = []

    def _strict_eg2_processor(*, images=None, text=None, videos=None, **_kw):
        if images is not None and text is not None:
            n_images_in_text = [sample.count("<|image|>") for sample in text]
            # Flat list of PIL images is treated as 1 sample with len(images) images,
            # matching transformers EmbeddingGemma2Processor.validate_inputs.
            nested = images if (images and isinstance(images[0], list)) else [images]
            n_images_in_images = [len(sub) for sub in nested]
            if n_images_in_text != n_images_in_images:
                raise ValueError(
                    "The number of <|image|> tokens in each prompt should be the same as the number of images passed."
                    f" Found {n_images_in_text} <|image|> tokens and {n_images_in_images} images per sample."
                )
            image_call_sizes.append(len(images))
            return {"input_ids": np.zeros((len(text), 4))}
        if videos is not None:
            return {"input_ids": np.zeros((1, 4)), "num_frames_per_video": [len(videos[0])]}
        return {"input_ids": np.zeros((1, 4))}

    class _Strict054Model:
        def __init__(self, *_a, **_kw):
            pass

        def __getitem__(self, _i):
            return SimpleNamespace(processor=_strict_eg2_processor)

        def encode(self, inputs, **_kw):
            out = []
            for idx, item in enumerate(inputs):
                v = np.zeros((768,), dtype=np.float32)
                if isinstance(item, dict) and "image" in item:
                    # Distinct deterministic direction per pixel color to verify ordering
                    px = item["image"].getpixel((0, 0))
                    v[0] = float(px[0])
                    v[2] = float(px[2])
                else:
                    v[0] = 1.0 + idx
                v /= np.linalg.norm(v)
                out.append(v)
            return np.stack(out, axis=0)

    orig_load = loader.load_real_eg2_session_bundle

    def _strict_load(**kw):
        return orig_load(
            **kw,
            _sentence_transformer_cls=_Strict054Model,
            _torch_module=SimpleNamespace(
                bfloat16="bf16",
                backends=SimpleNamespace(mps=SimpleNamespace(is_available=lambda: True)),
                mps=SimpleNamespace(
                    current_allocated_memory=lambda: 100,
                    driver_allocated_memory=lambda: 200,
                ),
            ),
            _offline_override_for_test=True,
        )

    monkeypatch.setattr("vip_fvs.eg2_model_loader.load_real_eg2_session_bundle", _strict_load)
    ev = _run_fixture_prep_child(
        model_root=model_root,
        receipt_path=receipt_path,
        expected_receipt_sha256=receipt_sha,
        work_root=tmp_path / "work_054",
    )
    assert image_call_sizes == [1, 1]
    tel_data = json.loads(tel_054.read_text(encoding="utf-8"))
    assert tel_data["model_loads"] == 1
    assert tel_data["image_inputs"] == 2
    assert tel_data["video_inputs"] == 2
    assert [op for op in tel_data["operations"] if op["operation"] in {"pre_image", "image"}] == [
        {"operation": "pre_image", "unit_count": 1},
        {"operation": "image", "unit_count": 1},
        {"operation": "pre_image", "unit_count": 1},
        {"operation": "image", "unit_count": 1},
    ]
    assert Path(ev["point_index_root"]).is_dir()


def test_stage_c_symlinked_parent_canonicalization_057(tmp_path, monkeypatch):
    from vip_fvs.stage_c_harness import run_stage_c_campaign

    model_root, receipt_path, receipt_sha = _make_receipt_and_model(tmp_path, monkeypatch)
    text_log = tmp_path / "ops_057.log"
    runner = _write_test_double_runner(tmp_path, text_log)

    real_parent = tmp_path / "real_parent"
    real_parent.mkdir()
    alias_parent = tmp_path / "alias_parent"
    alias_parent.symlink_to(real_parent)

    # R57-01 / R57-04: Full 5-stage campaign through a symlinked parent directory
    aliased_work_root = alias_parent / "campaign_run"
    receipt = run_stage_c_campaign(
        model_root=model_root,
        receipt_path=receipt_path,
        expected_receipt_sha256=receipt_sha,
        work_root=aliased_work_root,
        _subprocess_runner_script=runner,
    )
    assert receipt["disposition"] == "STAGE_C_TEST_DOUBLE_VERIFIED"
    assert receipt["is_qualified_stage_c"] is False
    assert receipt["model_loads"] == 5
    assert receipt["encoded_image_inputs"] == 2
    assert receipt["encoded_video_inputs"] == 2
    assert receipt["parity"]["hybrid_parity"] is True
    assert receipt["parity"]["video_parity"] is True
    assert (real_parent / "campaign_run" / "derived" / "sidecar.sqlite3").is_file()

    # R57-05: Existing directory and leaf symlink are both refused
    with pytest.raises(ValueError, match="STAGE_C_WORK_ROOT_ALREADY_EXISTS"):
        run_stage_c_campaign(
            model_root=model_root,
            receipt_path=receipt_path,
            expected_receipt_sha256=receipt_sha,
            work_root=aliased_work_root,
            _subprocess_runner_script=runner,
        )

    leaf_symlink = tmp_path / "leaf_symlink"
    leaf_symlink.symlink_to(real_parent / "campaign_run")
    with pytest.raises(ValueError, match="STAGE_C_WORK_ROOT_ALREADY_EXISTS"):
        run_stage_c_campaign(
            model_root=model_root,
            receipt_path=receipt_path,
            expected_receipt_sha256=receipt_sha,
            work_root=leaf_symlink,
            _subprocess_runner_script=runner,
        )

    dangling_leaf_symlink = tmp_path / "dangling_leaf_symlink"
    dangling_leaf_symlink.symlink_to(tmp_path / "nonexistent_target")
    with pytest.raises(ValueError, match="STAGE_C_WORK_ROOT_ALREADY_EXISTS"):
        run_stage_c_campaign(
            model_root=model_root,
            receipt_path=receipt_path,
            expected_receipt_sha256=receipt_sha,
            work_root=dangling_leaf_symlink,
            _subprocess_runner_script=runner,
        )
