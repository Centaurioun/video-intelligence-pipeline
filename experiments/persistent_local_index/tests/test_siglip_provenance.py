"""Model-free tests for V1 SigLIP provenance, config-vs-observed dimensions, and space binding.

These synthetic tests verify digest computation, configuration-declared vs
runtime-observed dimension separation, fail-closed profile/space mismatches,
and persisted generation attribution. They do NOT certify actual model output
dimensions or real-model behavior.
"""
from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import persistent_local_index.cli as index_cli
import persistent_local_index.embedding as embedding
from persistent_local_index.embedding import (
    LocalSiglipProvenance,
    LocalSiglipSession,
    V1LoadBinding,
    assert_session_matches_space,
    build_verified_siglip_space,
    embed_images,
    embed_texts,
    load_session,
)
from persistent_local_index.model_profile import ModelProfile, profile_semantic_space
from persistent_local_index.model_space import (
    TEXT_PREPROCESSING_CONTRACT,
    TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64,
    build_generation_spec,
    digest_image_preprocessing_assets,
    digest_processor_assets,
    load_manifest,
    semantic_space_id,
)
from persistent_local_index.storage import (
    PersistedSample,
    append_source_segment,
    connect_db,
    open_or_create_generation,
    read_generation_state,
)
from conftest import make_model_root
from test_embedding import (
    _FakeAdapter,
    _FakeModel,
    _RecordingProcessor,
    _install_fake_torch,
    _session,
)


def _v1_config(hidden_size: int = 768) -> SimpleNamespace:
    return SimpleNamespace(
        vision_config=SimpleNamespace(hidden_size=hidden_size),
        text_config=SimpleNamespace(hidden_size=hidden_size),
    )


def _patch_adapter(monkeypatch, *, columns: int = 768, config: object | None = None) -> None:
    _install_fake_torch(monkeypatch)
    monkeypatch.setattr(
        embedding,
        "_load_adapter",
        lambda *a, **k: _FakeAdapter(_FakeModel(columns=columns, config=config), _RecordingProcessor()),
    )


def _make_v1_bundle_and_profile(
    root: Path, *, text_contract: str = TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64
) -> ModelProfile:
    make_model_root(root)
    (root / "config.json").write_text(
        json.dumps({"vision_config": {"hidden_size": 768}, "text_config": {"hidden_size": 768}}),
        encoding="utf-8",
    )
    revision = "7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed"
    (root / "revision.txt").write_text(revision + "\n", encoding="utf-8")
    weights = b"v1-authoritative-profile-weights"
    (root / "model.safetensors").write_bytes(weights)
    weights_sha256 = hashlib.sha256(weights).hexdigest()
    processor_digest = digest_processor_assets(root)
    image_digest = digest_image_preprocessing_assets(root)
    return ModelProfile(
        profile_id="vip-v1-siglip-base-224",
        model_id="google/siglip-base-patch16-224",
        family="siglip",
        frozen_revision=revision,
        weights_sha256=weights_sha256,
        processor_asset_digests=(("processor", processor_digest),),
        processor_digest=processor_digest,
        image_preprocessing_digest=image_digest,
        text_preprocessing_contract=text_contract,
        image_size=224,
        patch_size=16,
        embedding_dim=768,
        output_dtype="float32",
        normalization="l2",
        loader_kind="siglip-v1",
        device_backend="cpu",
        precision_policy_id="v1-float32",
        precision_policy_version=1,
    )


def _write_weights(root: Path, payload: bytes) -> str:
    make_model_root(root)
    (root / "model.safetensors").write_bytes(payload)
    return hashlib.sha256(payload).hexdigest()


# --- config dimension vs runtime-observed output dimension -----------------


def test_load_session_config_dimension_binding_and_fallback(monkeypatch, tmp_path: Path):
    weights_digest = _write_weights(tmp_path, b"dimension config test weights")

    _patch_adapter(monkeypatch, columns=1024, config=SimpleNamespace(projection_dim=1024))
    proj_session = load_session(tmp_path, weights_digest, device="cpu")
    assert proj_session.dimension == 1024
    assert proj_session.provenance.dimension == 1024

    _patch_adapter(monkeypatch, columns=768, config=None)
    fallback_session = load_session(tmp_path, weights_digest, device="cpu")
    assert fallback_session.dimension == 768
    assert fallback_session.provenance.config_dimension is None


def test_load_session_rejects_invalid_and_mismatched_config_dimensions(monkeypatch, tmp_path: Path):
    weights_digest = _write_weights(tmp_path, b"dimension validation weights")

    mismatched_cfg = SimpleNamespace(
        vision_config=SimpleNamespace(hidden_size=1152),
        text_config=SimpleNamespace(hidden_size=768),
    )
    _patch_adapter(monkeypatch, columns=768, config=mismatched_cfg)
    with pytest.raises(ValueError, match="MODEL_CONFIG_DIMENSION_MISMATCH"):
        load_session(tmp_path, weights_digest, device="cpu")

    _patch_adapter(monkeypatch, columns=768, config=SimpleNamespace(projection_dim=0))
    with pytest.raises(ValueError, match="INVALID_MODEL_CONFIG_DIMENSION"):
        load_session(tmp_path, weights_digest, device="cpu")


def test_provenance_records_config_dimension_before_output_observation(monkeypatch, tmp_path: Path):
    weights_digest = _write_weights(tmp_path, b"dim-separation-weights")

    _patch_adapter(monkeypatch, columns=768, config=_v1_config(768))
    session = load_session(tmp_path, weights_digest, device="cpu")
    assert session.provenance is not None
    assert session.provenance.config_dimension == 768
    assert session.observed_output_dimension is None

    embed_texts(session, ["short query"])
    assert session.observed_output_dimension == 768


def test_runtime_output_dim_mismatch_fails_closed_without_recording_observation(
    monkeypatch, tmp_path: Path
):
    from PIL import Image

    weights_digest = _write_weights(tmp_path, b"dim-mismatch-weights")
    _patch_adapter(monkeypatch, columns=512, config=_v1_config(768))
    session = load_session(tmp_path, weights_digest, device="cpu")
    assert session.provenance.config_dimension == 768
    assert session.observed_output_dimension is None

    with pytest.raises(ValueError, match="EMBEDDING_DIM_MISMATCH:512!=768"):
        embed_texts(session, ["query"])
    assert session.observed_output_dimension is None

    img_path = tmp_path / "sample.png"
    Image.new("RGB", (16, 16), (10, 20, 30)).save(img_path)
    with pytest.raises(ValueError, match="EMBEDDING_DIM_MISMATCH:512!=768"):
        embed_images(session, [img_path])
    assert session.observed_output_dimension is None


def test_load_session_rejects_config_file_vs_adapter_config_mismatch(monkeypatch, tmp_path: Path):
    weights_digest = _write_weights(tmp_path, b"config-file-vs-adapter")
    (tmp_path / "config.json").write_text(
        json.dumps({"vision_config": {"hidden_size": 768}, "text_config": {"hidden_size": 768}}),
        encoding="utf-8",
    )
    _patch_adapter(monkeypatch, columns=1152, config=SimpleNamespace(projection_dim=1152))
    with pytest.raises(ValueError, match="MODEL_CONFIG_DIMENSION_MISMATCH:config_file=768:adapter=1152"):
        load_session(tmp_path, weights_digest, device="cpu")

    (tmp_path / "config.json").write_text(json.dumps({"projection_dim": -4}), encoding="utf-8")
    load_calls = []
    monkeypatch.setattr(embedding, "_load_adapter", lambda *a, **k: load_calls.append("loaded"))
    with pytest.raises(ValueError, match="INVALID_MODEL_CONFIG_DIMENSION"):
        load_session(tmp_path, weights_digest, device="cpu")
    assert load_calls == []


# --- authoritative SemanticSpace & persisted generation attribution --------


def test_load_session_binds_and_validates_v1_profile(monkeypatch, tmp_path: Path):
    model_root = tmp_path / "model"
    profile = _make_v1_bundle_and_profile(model_root)
    expected_space = build_verified_siglip_space(model_root, profile.weights_sha256, profile=profile)
    _patch_adapter(monkeypatch, columns=768, config=_v1_config(768))

    session = load_session(
        model_root,
        profile.weights_sha256,
        device="cpu",
        profile=V1LoadBinding(profile=profile, expected_space=expected_space),
    )
    assert session.provenance is not None
    assert session.provenance.model_identity == profile.model_id
    assert session.provenance.frozen_revision == profile.frozen_revision
    assert session.provenance.profile_id == profile.profile_id
    assert session.provenance.text_preprocessing_contract == TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64
    assert session.provenance.config_dimension == 768
    assert session.observed_output_dimension is None


@pytest.mark.parametrize(
    ("overrides", "error_pattern"),
    [
        ({"text_preprocessing_contract": TEXT_PREPROCESSING_CONTRACT}, "MODEL_PROFILE_TEXT_CONTRACT_MISMATCH"),
        ({"weights_sha256": "a" * 64}, "MODEL_PROFILE_WEIGHTS_MISMATCH"),
        ({"processor_digest": "b" * 64}, "MODEL_PROFILE_PROCESSOR_DIGEST_MISMATCH"),
        ({"image_preprocessing_digest": "c" * 64}, "MODEL_PROFILE_IMAGE_PREPROCESSING_DIGEST_MISMATCH"),
    ],
)
def test_load_session_rejects_v1_profile_mismatches(
    tmp_path: Path, overrides: dict[str, object], error_pattern: str
):
    model_root = tmp_path / "model"
    profile = _make_v1_bundle_and_profile(model_root)
    with pytest.raises(ValueError, match=error_pattern):
        load_session(model_root, profile.weights_sha256, device="cpu", profile=replace(profile, **overrides))


def test_load_session_rejects_space_identity_revision_and_config_dim_mismatches(
    monkeypatch, tmp_path: Path
):
    model_root = tmp_path / "model"
    profile = _make_v1_bundle_and_profile(model_root)
    expected_space = build_verified_siglip_space(model_root, profile.weights_sha256, profile=profile)

    with pytest.raises(ValueError, match="MODEL_IDENTITY_MISMATCH"):
        load_session(
            model_root,
            profile.weights_sha256,
            device="cpu",
            profile=V1LoadBinding(profile=profile, expected_space=replace(expected_space, model_identity="other/model")),
        )
    with pytest.raises(ValueError, match="MODEL_REVISION_MISMATCH"):
        load_session(
            model_root,
            profile.weights_sha256,
            device="cpu",
            profile=V1LoadBinding(profile=profile, expected_space=replace(expected_space, frozen_revision="0" * 40)),
        )

    (model_root / "config.json").write_text("synthetic-stub-no-json", encoding="utf-8")
    updated_proc = digest_processor_assets(model_root)
    updated_profile = replace(
        profile,
        processor_asset_digests=(("processor", updated_proc),),
        processor_digest=updated_proc,
    )
    _patch_adapter(monkeypatch, columns=1152, config=SimpleNamespace(projection_dim=1152))
    with pytest.raises(ValueError, match="MODEL_PROFILE_DIMENSION_MISMATCH"):
        load_session(model_root, updated_profile.weights_sha256, device="cpu", profile=updated_profile)


def _persist_single_frame(generation, frame: Path, vectors, expected_dim: int) -> dict:
    conn = connect_db(generation)
    try:
        append_source_segment(
            generation,
            conn,
            source_sha256="f" * 64,
            source_metadata={
                "size_bytes": 128,
                "stream_index": 0,
                "codec": "h264",
                "width": 16,
                "height": 16,
                "timebase_num": 1,
                "timebase_den": 30,
                "duration_seconds": 1.0,
            },
            samples=[
                PersistedSample(
                    pts=0,
                    timebase_num=1,
                    timebase_den=30,
                    pts_time=0.0,
                    timestamp_human="00:00:00.000",
                    thumbnail_stage_path=frame,
                )
            ],
            normalized_vectors=vectors,
            expected_dim=expected_dim,
        )
        return read_generation_state(conn)
    finally:
        conn.close()


def test_persisted_generation_attribution_matches_independent_profile_identity(
    monkeypatch, tmp_path: Path
):
    from PIL import Image

    model_root = tmp_path / "model"
    profile = _make_v1_bundle_and_profile(model_root)
    expected_space = build_verified_siglip_space(model_root, profile.weights_sha256, profile=profile)
    assert expected_space == profile_semantic_space(profile)

    _patch_adapter(monkeypatch, columns=768, config=_v1_config(768))
    session = load_session(model_root, profile.weights_sha256, device="cpu", profile=profile)
    assert_session_matches_space(session, expected_space)

    spec = build_generation_spec(expected_space)
    generation = open_or_create_generation(tmp_path / "index", spec)
    frame = tmp_path / "frame0.png"
    Image.new("RGB", (16, 16), (255, 0, 0)).save(frame)
    vectors = embed_images(session, [frame])
    assert session.observed_output_dimension == 768
    assert_session_matches_space(session, expected_space)

    state = _persist_single_frame(generation, frame, vectors, spec.space.embedding_dim)
    manifest = load_manifest(generation.manifest)
    assert manifest["generation_id"] == spec.generation_id
    assert manifest["space_id"] == semantic_space_id(expected_space)
    assert manifest["space"]["model_identity"] == profile.model_id
    assert manifest["space"]["frozen_revision"] == profile.frozen_revision
    assert manifest["space"]["weights_sha256"] == profile.weights_sha256
    assert manifest["space"]["processor_digest"] == profile.processor_digest
    assert manifest["space"]["image_preprocessing_digest"] == profile.image_preprocessing_digest
    assert manifest["space"]["text_preprocessing_contract"] == TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64
    assert state["generation_id"] == spec.generation_id
    assert state["committed_row_count"] == 1
    assert state["committed_vector_bytes"] == 768 * 4


def test_assert_session_matches_space_rejects_all_identity_digest_and_dim_mismatches(
    monkeypatch, tmp_path: Path
):
    model_root = tmp_path / "model"
    profile = _make_v1_bundle_and_profile(model_root)
    expected_space = build_verified_siglip_space(model_root, profile.weights_sha256, profile=profile)
    _patch_adapter(monkeypatch, columns=768, config=_v1_config(768))
    session = load_session(model_root, profile.weights_sha256, device="cpu", profile=profile)

    with pytest.raises(ValueError, match="SESSION_PROVENANCE_MISSING"):
        assert_session_matches_space(_session(), expected_space)

    mismatch_cases = [
        ("model_identity", replace(expected_space, model_identity="other/model")),
        ("frozen_revision", replace(expected_space, frozen_revision="0" * 40)),
        ("weights_sha256", replace(expected_space, weights_sha256="0" * 64)),
        ("processor_digest", replace(expected_space, processor_digest="0" * 64)),
        ("image_preprocessing_digest", replace(expected_space, image_preprocessing_digest="0" * 64)),
        ("text_preprocessing_contract", replace(expected_space, text_preprocessing_contract=TEXT_PREPROCESSING_CONTRACT)),
        ("embedding_dim", replace(expected_space, embedding_dim=1152)),
    ]
    for field_name, bad_space in mismatch_cases:
        with pytest.raises(ValueError, match=f"SESSION_SPACE_MISMATCH:{field_name}"):
            assert_session_matches_space(session, bad_space)


def test_cli_build_space_enforces_truncated_contract_and_config_dim(tmp_path: Path):
    model_root = tmp_path / "model"
    profile = _make_v1_bundle_and_profile(model_root)
    real_args = SimpleNamespace(
        model_root=str(model_root),
        weights_sha256=profile.weights_sha256,
        model_identity=profile.model_id,
        model_revision=profile.frozen_revision,
        fake_embedder=False,
    )
    space = index_cli._build_space(real_args)
    assert space.text_preprocessing_contract == TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64

    (model_root / "config.json").write_text(json.dumps({"projection_dim": 1152}), encoding="utf-8")
    with pytest.raises(ValueError, match="MODEL_CONFIG_DIMENSION_MISMATCH"):
        index_cli._build_space(real_args)


def test_cli_open_validated_session_binds_provenance_and_rejects_mismatches(
    monkeypatch, tmp_path: Path
):
    model_root = tmp_path / "model"
    profile = _make_v1_bundle_and_profile(model_root)
    space = build_verified_siglip_space(model_root, profile.weights_sha256, profile=profile)

    historical_space = replace(space, text_preprocessing_contract=TEXT_PREPROCESSING_CONTRACT)
    with pytest.raises(ValueError, match="MODEL_SPACE_BINDING_MISMATCH"):
        index_cli._open_validated_session(
            model_root, profile.weights_sha256, "cpu", profile.frozen_revision, historical_space
        )

    _patch_adapter(monkeypatch, columns=768, config=_v1_config(768))
    opened = index_cli._open_validated_session(
        model_root, profile.weights_sha256, "cpu", profile.frozen_revision, space
    )
    assert isinstance(opened, LocalSiglipSession)
    assert opened.provenance.model_identity == profile.model_id
    assert opened.provenance.frozen_revision == profile.frozen_revision

    spoofed = LocalSiglipSession(
        adapter=_FakeAdapter(_FakeModel(), _RecordingProcessor()),
        device="cpu",
        dimension=768,
        provenance=replace(opened.provenance, model_identity="spoofed/model"),
    )
    monkeypatch.setattr(index_cli, "load_session", lambda *a, **k: spoofed)
    with pytest.raises(ValueError, match="MODEL_SPACE_BINDING_MISMATCH:SESSION_SPACE_MISMATCH:model_identity"):
        index_cli._open_validated_session(
            model_root, profile.weights_sha256, "cpu", profile.frozen_revision, space
        )
