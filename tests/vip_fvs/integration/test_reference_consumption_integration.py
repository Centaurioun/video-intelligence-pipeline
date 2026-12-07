"""Model-free composed consumption integration tests for NT5-P1 (Ruling 083)."""

from __future__ import annotations

import hashlib
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
import pytest

from persistent_local_index.model_space import build_generation_spec, semantic_space_id
from vip_fvs import reference_admission as ra
from vip_fvs.eg2_runtime import ProcessorReceipt
from vip_fvs.local_semantic import (
    CheckedSyntheticEG2Runtime,
    SyntheticEG2Profile,
    resolve_real_eg2_runtime,
    semantic_space_for_real_eg2_profile,
)
from vip_fvs.query_modality import ActivatedReferenceQuery, CapabilityLevel, QueryModality, ReferenceQuery
from vip_fvs.reference_admission import (
    PreparedReferenceEmbeddingResult,
    RegisteredReferenceEntry,
    ReferenceFrameSpec,
    ServerReferenceRegistry,
    TrustedServerStartupContext,
    compute_registry_snapshot_sha256,
    compute_video_reference_manifest_sha256,
    prepare_and_consume_reference_query,
)
from vip_fvs.visual_rag_contracts import RationalTimebase


def _make_png_bytes(color: tuple[int, int, int] = (10, 20, 30)) -> tuple[bytes, str, str]:
    img = Image.new("RGB", (8, 8), color=color)
    buf = BytesIO()
    img.save(buf, format="PNG")
    raw = buf.getvalue()
    content_sha = hashlib.sha256(raw).hexdigest()
    decoded_sha = hashlib.sha256(img.convert("RGB").tobytes()).hexdigest()
    return raw, content_sha, decoded_sha


def _make_point_runtime(dim: int = 768, *, bad_output: bool = False):
    calls: list[int] = []

    def _embed_images(images: list[object]) -> np.ndarray:
        calls.append(len(images))
        if bad_output:
            return np.full((1, dim), np.nan, dtype=np.float32)
        vec = np.ones((1, dim), dtype=np.float32)
        vec /= np.linalg.norm(vec)
        return vec

    from vip_fvs.local_semantic import RealEG2Profile

    profile = RealEG2Profile(
        profile_id="vip07-real-eg2-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-contract-v1",
        preprocessing_id="vip07-real-eg2-preproc-v1",
        prompt_name="Retrieval-query",
        representation_kind="POINT",
        dimension=dim,
    )
    rt = resolve_real_eg2_runtime(
        profile=profile,
        text_encoder=lambda texts: np.ones((len(texts), dim), dtype=np.float32),
        video_encoder=lambda wins: (np.ones((len(wins), dim), dtype=np.float32), []),
        image_encoder=_embed_images,
        is_test_double=True,
    )
    return rt, calls


def _make_video_runtime(dim: int = 8):
    calls: list[int] = []
    profile = SyntheticEG2Profile(
        profile_id="vip07-synth-video-v1",
        model_identity="google/embeddinggemma-2",
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-synth-contract-v1",
        preprocessing_id="vip07-synth-preproc-v1",
        dimension=dim,
        normalization_tolerance=1e-6,
        sampling_policy_id="vip.video_sampling.uniform.v1",
        window_construction_id="ordered-window-v1",
    )

    def _encode_windows(windows):
        calls.append(len(windows))
        vec = np.ones((1, dim), dtype=np.float32)
        vec /= np.linalg.norm(vec)
        w = windows[0]
        from vip_fvs.eg2_runtime import VideoEmbeddingBatch, ordered_video_window_fingerprint

        receipt = ProcessorReceipt(
            window_fingerprint=ordered_video_window_fingerprint(w),
            frame_ids=tuple(f.frame_id for f in w.frames),
            output_frame_ids=tuple(f.frame_id for f in w.frames),
            decoded_input_sha256s=tuple(f.decoded_input_sha256 for f in w.frames),
            retained_frame_count=len(w.frames),
            evidence_scope="preflight",
            processor_tensor_sha256=None,
            model_consumed_tensor_sha256=None,
        )
        return VideoEmbeddingBatch(vectors=vec, receipts=(receipt,))

    rt = CheckedSyntheticEG2Runtime(
        profile=profile,
        text_encoder=lambda texts: np.ones((len(texts), dim), dtype=np.float32),
        video_encoder=_encode_windows,
    )
    return rt, calls



def _req(modality: QueryModality, ref_id: str, runtime_id: str) -> ActivatedReferenceQuery:
    return ActivatedReferenceQuery(
        modality=modality,
        reference=ReferenceQuery(reference_id=ref_id, provenance_ref="prov-1", source_revision_ref="rev-img-1" if modality == QueryModality.IMAGE_REFERENCE else "rev-vid-1"),
        runtime_identity="a" * 64,
    )

def _img_entry(content_sha: str) -> RegisteredReferenceEntry:
    return RegisteredReferenceEntry(
        reference_id="ref-img-1",
        modality=QueryModality.IMAGE_REFERENCE,
        relative_path="ref.png",
        expected_sha256=content_sha,
        source_revision_id="rev-img-1",
        provenance_ref="prov-1",
        authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT",
        lifecycle_state="ACTIVE",
        synthetic_only=True,
        root_id="root_0",
    )


def test_image_reference_reaches_point_encoder_once(tmp_path: Path) -> None:
    raw, content_sha, decoded_sha = _make_png_bytes()
    (tmp_path / "ref.png").write_bytes(raw)
    reg = ServerReferenceRegistry(allowed_roots={"root_0": tmp_path}, entries={"ref-img-1": _img_entry(content_sha)})
    snap_sha = compute_registry_snapshot_sha256(reg)
    rt, calls = _make_point_runtime()
    space = semantic_space_for_real_eg2_profile(rt.profile)
    space_id = semantic_space_id(space)
    gs = build_generation_spec(space=space)
    ctx = TrustedServerStartupContext(
        operational_domain="SYNTHETIC_ONLY",
        expected_registry_snapshot_sha256=snap_sha,
        expected_runtime_implementation_id=rt.profile.runtime_identity,
        expected_profile_fingerprint=rt.profile.profile_fingerprint,
        expected_space_id=space_id,
        expected_generation_id=gs.generation_id,
        allow_image_reference=True,
        allow_video_reference=False,
        generation_spec=gs,
    )
    req = _req(QueryModality.IMAGE_REFERENCE, "ref-img-1", "vip07-runtime-v1")
    res = prepare_and_consume_reference_query(req, registry=reg, startup_context=ctx, runtime=rt)
    assert isinstance(res, PreparedReferenceEmbeddingResult)
    assert calls == [1]
    assert res.target_representation == "POINT"
    assert res.decoded_content_sha256 == decoded_sha
    assert res.is_synthetic_double is True


def test_video_reference_reaches_video_encoder_once(tmp_path: Path) -> None:
    raw, content_sha, decoded_sha = _make_png_bytes((30, 40, 50))
    (tmp_path / "f0.png").write_bytes(raw)
    frames = (ReferenceFrameSpec(frame_id="frame-0", relative_path="f0.png", expected_sha256=content_sha, pts=10),)
    manifest_sha = compute_video_reference_manifest_sha256(
        source_sha256="2" * 64,
        source_revision_id="rev-vid-1",
        stream_index=0,
        timebase=RationalTimebase(1, 30),
        start_pts=0,
        end_pts_exclusive=30,
        sampling_policy_id="vip.video_sampling.uniform.v1",
        sampling_policy_version=1,
        occurrence_id="occ-vid-1",
        construction_id="ordered-window-v1",
        frames=frames,
    )
    entry = RegisteredReferenceEntry(
        reference_id="ref-vid-1",
        modality=QueryModality.VIDEO_REFERENCE,
        relative_path="f0.png",
        expected_sha256=content_sha,
        source_revision_id="rev-vid-1",
        provenance_ref="prov-1",
        authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT",
        expected_manifest_sha256=manifest_sha,
        stream_index=0,
        timebase=RationalTimebase(1, 30),
        start_pts=0,
        end_pts_exclusive=30,
        sampling_policy_id="vip.video_sampling.uniform.v1",
        sampling_policy_version=1,
        frames=frames,
        source_sha256="2" * 64,
        occurrence_id="occ-vid-1",
    )
    reg = ServerReferenceRegistry(allowed_roots={"root_0": tmp_path}, entries={entry.reference_id: entry})
    snap_sha = compute_registry_snapshot_sha256(reg)
    rt, calls = _make_video_runtime()
    ctx = TrustedServerStartupContext(
        operational_domain="SYNTHETIC_ONLY",
        expected_registry_snapshot_sha256=snap_sha,
        expected_runtime_implementation_id=rt.profile.profile_id,
        expected_profile_fingerprint=rt.profile.profile_fingerprint,
        expected_space_id="3" * 64,
        expected_generation_id="4" * 64,
        expected_video_revision_id="vid-rev-1",
        allow_image_reference=False,
        allow_video_reference=True,
    )
    req = _req(QueryModality.VIDEO_REFERENCE, "ref-vid-1", "vip07-runtime-v1")
    res = prepare_and_consume_reference_query(req, registry=reg, startup_context=ctx, runtime=rt)
    assert calls == [1]
    assert res.target_representation == "VIDEO_WINDOW"
    assert res.ordered_frame_digests == (decoded_sha,)
    assert res.video_revision_id == "vid-rev-1"


def test_wrong_registry_commitment_and_disabled_modality_refused_zero_calls(tmp_path: Path) -> None:
    raw, content_sha, _ = _make_png_bytes()
    (tmp_path / "ref.png").write_bytes(raw)
    reg = ServerReferenceRegistry(allowed_roots={"root_0": tmp_path}, entries={"ref-img-1": _img_entry(content_sha)})
    rt, calls = _make_point_runtime()
    space_id = semantic_space_id(semantic_space_for_real_eg2_profile(rt.profile))
    req = _req(QueryModality.IMAGE_REFERENCE, "ref-img-1", "vip07-runtime-v1")
    ctx_bad_snap = TrustedServerStartupContext(
        "SYNTHETIC_ONLY", "0" * 64, rt.profile.runtime_identity, rt.profile.profile_fingerprint, space_id, build_generation_spec(space=semantic_space_for_real_eg2_profile(rt.profile)).generation_id, allow_image_reference=True, generation_spec=build_generation_spec(space=semantic_space_for_real_eg2_profile(rt.profile))
    )
    with pytest.raises(ValueError):
        prepare_and_consume_reference_query(req, registry=reg, startup_context=ctx_bad_snap, runtime=rt)
    assert calls == []

    ctx_disabled = TrustedServerStartupContext(
        "SYNTHETIC_ONLY", compute_registry_snapshot_sha256(reg), rt.profile.runtime_identity, rt.profile.profile_fingerprint, space_id, build_generation_spec(space=semantic_space_for_real_eg2_profile(rt.profile)).generation_id, allow_image_reference=False, generation_spec=build_generation_spec(space=semantic_space_for_real_eg2_profile(rt.profile))
    )
    with pytest.raises(PermissionError, match="IMAGE_REFERENCE_DISABLED"):
        prepare_and_consume_reference_query(req, registry=reg, startup_context=ctx_disabled, runtime=rt)
    assert calls == []


def test_file_mutated_before_and_after_admission(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    raw, content_sha, decoded_sha = _make_png_bytes()
    img_path = tmp_path / "ref.png"
    img_path.write_bytes(raw)
    reg = ServerReferenceRegistry(allowed_roots={"root_0": tmp_path}, entries={"ref-img-1": _img_entry(content_sha)})
    snap_sha = compute_registry_snapshot_sha256(reg)
    rt, calls = _make_point_runtime()
    space_id = semantic_space_id(semantic_space_for_real_eg2_profile(rt.profile))
    ctx = TrustedServerStartupContext(
        "SYNTHETIC_ONLY", snap_sha, rt.profile.runtime_identity, rt.profile.profile_fingerprint, space_id, build_generation_spec(space=semantic_space_for_real_eg2_profile(rt.profile)).generation_id, allow_image_reference=True, generation_spec=build_generation_spec(space=semantic_space_for_real_eg2_profile(rt.profile))
    )
    req = _req(QueryModality.IMAGE_REFERENCE, "ref-img-1", "vip07-runtime-v1")

    orig_admit = ra.admit_reference_image

    def _admit_then_mutate(*args, **kwargs):
        admitted = orig_admit(*args, **kwargs)
        img_path.write_bytes(b"corrupted-after-admission")
        return admitted

    monkeypatch.setattr(ra, "admit_reference_image", _admit_then_mutate)
    res = prepare_and_consume_reference_query(req, registry=reg, startup_context=ctx, runtime=rt)
    assert res.decoded_content_sha256 == decoded_sha
    assert calls == [1]

    monkeypatch.undo()
    with pytest.raises(ValueError):
        prepare_and_consume_reference_query(req, registry=reg, startup_context=ctx, runtime=rt)
    assert calls == [1]


def test_malformed_encoder_output_rejected(tmp_path: Path) -> None:
    raw, content_sha, _ = _make_png_bytes()
    (tmp_path / "ref.png").write_bytes(raw)
    reg = ServerReferenceRegistry(allowed_roots={"root_0": tmp_path}, entries={"ref-img-1": _img_entry(content_sha)})
    rt, calls = _make_point_runtime(bad_output=True)
    space_id = semantic_space_id(semantic_space_for_real_eg2_profile(rt.profile))
    ctx = TrustedServerStartupContext(
        "SYNTHETIC_ONLY", compute_registry_snapshot_sha256(reg), rt.profile.runtime_identity, rt.profile.profile_fingerprint, space_id, build_generation_spec(space=semantic_space_for_real_eg2_profile(rt.profile)).generation_id, allow_image_reference=True, generation_spec=build_generation_spec(space=semantic_space_for_real_eg2_profile(rt.profile))
    )
    req = _req(QueryModality.IMAGE_REFERENCE, "ref-img-1", "vip07-runtime-v1")
    with pytest.raises(ValueError, match="REAL_EG2_IMAGE_EMBEDDINGS_INVALID|REFERENCE_EMBEDDING_NONFINITE"):
        prepare_and_consume_reference_query(req, registry=reg, startup_context=ctx, runtime=rt)
    assert calls == [1]


# --- Task 084 Behavior-Specific RED Reproduction (F84-01, F84-04) ---


def test_point_refuses_non_test_double_runtime_before_io(tmp_path: Path) -> None:
    from dataclasses import replace

    raw, content_sha, _ = _make_png_bytes()
    (tmp_path / "ref.png").write_bytes(raw)
    reg = ServerReferenceRegistry(allowed_roots={"root_0": tmp_path}, entries={"ref-img-1": _img_entry(content_sha)})
    rt, calls = _make_point_runtime()
    rt_non_double = replace(rt, is_test_double=False)
    space_id = semantic_space_id(semantic_space_for_real_eg2_profile(rt.profile))
    ctx = TrustedServerStartupContext(
        "SYNTHETIC_ONLY", compute_registry_snapshot_sha256(reg), rt.profile.runtime_identity, rt.profile.profile_fingerprint, space_id, build_generation_spec(space=semantic_space_for_real_eg2_profile(rt.profile)).generation_id, allow_image_reference=True, generation_spec=build_generation_spec(space=semantic_space_for_real_eg2_profile(rt.profile))
    )
    req = _req(QueryModality.IMAGE_REFERENCE, "ref-img-1", "vip07-runtime-v1")
    with pytest.raises(PermissionError, match="CONTROLLED_REAL_RUNTIME_UNAUTHORIZED_IN_P1"):
        prepare_and_consume_reference_query(req, registry=reg, startup_context=ctx, runtime=rt_non_double)
    assert calls == []


def test_video_reference_media_identity_is_not_source_identity(tmp_path: Path) -> None:
    raw, content_sha, _ = _make_png_bytes((30, 40, 50))
    (tmp_path / "f0.png").write_bytes(raw)
    frames = (ReferenceFrameSpec(frame_id="frame-0", relative_path="f0.png", expected_sha256=content_sha, pts=10),)
    manifest_sha = compute_video_reference_manifest_sha256(
        source_sha256="2" * 64,
        source_revision_id="rev-vid-1",
        stream_index=0,
        timebase=RationalTimebase(1, 30),
        start_pts=0,
        end_pts_exclusive=30,
        sampling_policy_id="vip.video_sampling.uniform.v1",
        sampling_policy_version=1,
        occurrence_id="occ-vid-1",
        construction_id="ordered-window-v1",
        frames=frames,
    )
    entry = RegisteredReferenceEntry(
        reference_id="ref-vid-1",
        modality=QueryModality.VIDEO_REFERENCE,
        relative_path="f0.png",
        expected_sha256=content_sha,
        source_revision_id="rev-vid-1",
        provenance_ref="prov-1",
        authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT",
        expected_manifest_sha256=manifest_sha,
        stream_index=0,
        timebase=RationalTimebase(1, 30),
        start_pts=0,
        end_pts_exclusive=30,
        sampling_policy_id="vip.video_sampling.uniform.v1",
        sampling_policy_version=1,
        frames=frames,
        source_sha256="2" * 64,
        occurrence_id="occ-vid-1",
    )
    reg = ServerReferenceRegistry(allowed_roots={"root_0": tmp_path}, entries={"ref-vid-1": entry})
    rt, _ = _make_video_runtime()
    ctx = TrustedServerStartupContext(
        "SYNTHETIC_ONLY", compute_registry_snapshot_sha256(reg), rt.profile.profile_id, rt.profile.profile_fingerprint, "3" * 64, "4" * 64, expected_video_revision_id="vid-rev-1", allow_video_reference=True
    )
    req = _req(QueryModality.VIDEO_REFERENCE, "ref-vid-1", "vip07-runtime-v1")
    res = prepare_and_consume_reference_query(req, registry=reg, startup_context=ctx, runtime=rt)
    assert res.reference_media_sha256 != "2" * 64


# --- Task 085 Mandatory TEST-FIRST RED Tests (POINT-only) ---


def test_point_requires_canonical_generation_spec(tmp_path: Path) -> None:
    raw, content_sha, _ = _make_png_bytes()
    (tmp_path / "ref.png").write_bytes(raw)
    reg = ServerReferenceRegistry(allowed_roots={"root_0": tmp_path}, entries={"ref-img-1": _img_entry(content_sha)})
    rt, calls = _make_point_runtime()
    space_id = semantic_space_id(semantic_space_for_real_eg2_profile(rt.profile))
    ctx = TrustedServerStartupContext(
        "SYNTHETIC_ONLY",
        compute_registry_snapshot_sha256(reg),
        rt.profile.runtime_identity,
        rt.profile.profile_fingerprint,
        space_id,
        "1" * 64,
        allow_image_reference=True,
        generation_spec=None,
    )
    req = _req(QueryModality.IMAGE_REFERENCE, "ref-img-1", "vip07-runtime-v1")
    with pytest.raises(ValueError, match="GENERATION_SPEC"):
        prepare_and_consume_reference_query(req, registry=reg, startup_context=ctx, runtime=rt)
    assert calls == []


def test_point_accepts_canonical_runtime_implementation_identity(tmp_path: Path) -> None:
    from persistent_local_index.model_space import build_generation_spec

    raw, content_sha, _ = _make_png_bytes()
    (tmp_path / "ref.png").write_bytes(raw)
    reg = ServerReferenceRegistry(allowed_roots={"root_0": tmp_path}, entries={"ref-img-1": _img_entry(content_sha)})
    rt, calls = _make_point_runtime()
    space = semantic_space_for_real_eg2_profile(rt.profile)
    space_id = semantic_space_id(space)
    gs = build_generation_spec(space=space)
    ctx = TrustedServerStartupContext(
        "SYNTHETIC_ONLY",
        compute_registry_snapshot_sha256(reg),
        rt.profile.runtime_identity,
        rt.profile.profile_fingerprint,
        space_id,
        gs.generation_id,
        allow_image_reference=True,
        generation_spec=gs,
    )
    req = _req(QueryModality.IMAGE_REFERENCE, "ref-img-1", "vip07-runtime-v1")
    res = prepare_and_consume_reference_query(req, registry=reg, startup_context=ctx, runtime=rt)
    assert res.runtime_implementation_id == rt.profile.runtime_identity
    assert calls == [1]


def test_point_accepts_actual_canonical_generation_spec(tmp_path: Path) -> None:
    from persistent_local_index.model_space import build_generation_spec

    raw, content_sha, decoded_sha = _make_png_bytes()
    (tmp_path / "ref.png").write_bytes(raw)
    reg = ServerReferenceRegistry(allowed_roots={"root_0": tmp_path}, entries={"ref-img-1": _img_entry(content_sha)})
    rt, calls = _make_point_runtime()
    space = semantic_space_for_real_eg2_profile(rt.profile)
    space_id = semantic_space_id(space)
    gs = build_generation_spec(space=space)
    ctx = TrustedServerStartupContext(
        "SYNTHETIC_ONLY",
        compute_registry_snapshot_sha256(reg),
        rt.profile.runtime_identity,
        rt.profile.profile_fingerprint,
        space_id,
        gs.generation_id,
        allow_image_reference=True,
        generation_spec=gs,
    )
    req = _req(QueryModality.IMAGE_REFERENCE, "ref-img-1", "vip07-runtime-v1")
    res = prepare_and_consume_reference_query(req, registry=reg, startup_context=ctx, runtime=rt)
    assert res.generation_id == gs.generation_id
    assert res.decoded_content_sha256 == decoded_sha
    assert calls == [1]


def test_point_rejects_wrong_generation_before_io(tmp_path: Path) -> None:
    from persistent_local_index.model_space import build_generation_spec

    raw, content_sha, _ = _make_png_bytes()
    (tmp_path / "ref.png").write_bytes(raw)
    reg = ServerReferenceRegistry(allowed_roots={"root_0": tmp_path}, entries={"ref-img-1": _img_entry(content_sha)})
    rt, calls = _make_point_runtime()
    space = semantic_space_for_real_eg2_profile(rt.profile)
    space_id = semantic_space_id(space)
    gs = build_generation_spec(space=space)
    ctx = TrustedServerStartupContext(
        "SYNTHETIC_ONLY",
        compute_registry_snapshot_sha256(reg),
        rt.profile.runtime_identity,
        rt.profile.profile_fingerprint,
        space_id,
        "f" * 64,
        allow_image_reference=True,
        generation_spec=gs,
    )
    req = _req(QueryModality.IMAGE_REFERENCE, "ref-img-1", "vip07-runtime-v1")
    with pytest.raises(ValueError, match="REFERENCE_GENERATION_ID_MISMATCH"):
        prepare_and_consume_reference_query(req, registry=reg, startup_context=ctx, runtime=rt)
    assert calls == []
