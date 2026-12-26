"""TDD Task 1: deterministic semantic-space identity and fail-closed compatibility."""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from persistent_local_index.model_space import (
    GenerationSpec,
    PROCESSOR_ASSETS,
    SIGLIP2_BASE_PROCESSOR_ASSETS,
    SemanticSpace,
    V1_PROCESSOR_ASSETS,
    assert_same_space,
    build_generation_spec,
    build_processor_asset_digests,
    digest_file,
    digest_processor_assets,
    load_manifest,
    semantic_space_id,
    validate_manifest_compatibility,
    write_manifest,
)


def _space() -> SemanticSpace:
    return SemanticSpace(
        model_identity="google/siglip-base-patch16-224",
        frozen_revision="7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        weights_sha256="2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
        processor_digest="proc",
        image_preprocessing_digest="image",
        text_preprocessing_contract="padding=max_length",
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )


def test_space_id_is_deterministic_and_field_sensitive():
    a = _space()
    assert semantic_space_id(a) == semantic_space_id(a)
    assert semantic_space_id(a) != semantic_space_id(replace(a, processor_digest="changed"))


def test_space_id_matches_pinned_canonical_serialization_digest():
    # Independent reference calculation: SHA-256 of sorted-key, compact,
    # UTF-8 JSON for the fixture fields. Keep this digest fixed so a coordinated
    # implementation/fixture change cannot silently redefine identity.
    assert semantic_space_id(_space()) == (
        "f4564a3d4bb124d2eb9b0d2ce9394edba174eda4d44ef422daf60aad3ce5b100"
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("model_identity", "other/model"),
        ("frozen_revision", "deadbeef"),
        ("weights_sha256", "0" * 64),
        ("processor_digest", "other"),
        ("image_preprocessing_digest", "other"),
        ("text_preprocessing_contract", "padding=none"),
        ("embedding_dim", 512),
        ("dtype", "float16"),
        ("normalization", "none"),
    ],
)
def test_space_id_changes_for_every_identity_field(field, value):
    a = _space()
    assert semantic_space_id(a) != semantic_space_id(replace(a, **{field: value}))


def test_space_mismatch_fails_closed_and_names_field():
    expected = _space()
    live = replace(expected, text_preprocessing_contract="padding=none")
    with pytest.raises(ValueError, match="text_preprocessing_contract"):
        assert_same_space(expected, live)


def test_assert_same_space_accepts_identical():
    a = _space()
    assert assert_same_space(a, a) is None


# --- generation spec -------------------------------------------------------


def test_build_generation_spec_pins_v1_values():
    spec = build_generation_spec(_space())
    assert isinstance(spec, GenerationSpec)
    assert spec.schema_version == 1
    assert spec.sampling_policy_id == "coarse-pts-4.5s"
    assert spec.sampling_policy_version == 1
    assert spec.sampling_interval_seconds == 4.5
    assert spec.selected_stream_policy == "first-video-stream"
    assert spec.space_id == semantic_space_id(_space())


def test_generation_id_is_deterministic_and_not_wall_clock():
    spec_a = build_generation_spec(_space())
    spec_b = build_generation_spec(_space())
    assert spec_a.generation_id == spec_b.generation_id
    assert len(spec_a.generation_id) == 64


def test_generation_id_matches_pinned_canonical_policy_digest():
    # Reference payload includes the pinned semantic-space digest plus the v1
    # schema and sampling policy fields serialized as sorted-key compact JSON.
    assert build_generation_spec(_space()).generation_id == (
        "a9af2908a00381b0b96c426ff310541f8f3d1ccec076cf37b2f7d934eddbb995"
    )


def test_generation_id_changes_with_sampling_policy_and_space():
    base = build_generation_spec(_space())
    other_interval = build_generation_spec(_space(), sampling_interval_seconds=9.0)
    other_space = build_generation_spec(replace(_space(), embedding_dim=512))
    assert base.generation_id != other_interval.generation_id
    assert base.generation_id != other_space.generation_id


# --- processor asset digest ------------------------------------------------


def _write_assets(root: Path, missing: str | None = None) -> None:
    names = (
        "config.json",
        "preprocessor_config.json",
        "tokenizer.json",
        "tokenizer_config.json",
        "special_tokens_map.json",
        "spiece.model",
    )
    for name in names:
        if name == missing:
            continue
        (root / name).write_bytes(f"content-of-{name}".encode())


def test_digest_processor_assets_is_order_and_name_bound(tmp_path):
    _write_assets(tmp_path)
    first = digest_processor_assets(tmp_path)
    assert first == digest_processor_assets(tmp_path)
    # renaming a file changes the digest because names are hashed too
    (tmp_path / "spiece.model").rename(tmp_path / "spiece2.model")
    (tmp_path / "spiece2.model").rename(tmp_path / "renamed.model")
    (tmp_path / "renamed.model").rename(tmp_path / "spiece.model")
    assert digest_processor_assets(tmp_path) == first
    (tmp_path / "config.json").write_bytes(b"different")
    assert digest_processor_assets(tmp_path) != first


def test_digest_processor_assets_fails_closed_on_missing(tmp_path):
    _write_assets(tmp_path, missing="tokenizer.json")
    with pytest.raises(ValueError, match="PROCESSOR_ASSET_MISSING:tokenizer.json"):
        digest_processor_assets(tmp_path)


def test_digest_file_matches_hashlib(tmp_path):
    import hashlib

    p = tmp_path / "blob.bin"
    p.write_bytes(b"hello world")
    assert digest_file(p) == hashlib.sha256(b"hello world").hexdigest()


def test_processor_asset_constants():
    assert PROCESSOR_ASSETS == V1_PROCESSOR_ASSETS
    assert "spiece.model" in V1_PROCESSOR_ASSETS
    assert "tokenizer.model" not in V1_PROCESSOR_ASSETS
    assert "tokenizer.model" in SIGLIP2_BASE_PROCESSOR_ASSETS
    assert "spiece.model" not in SIGLIP2_BASE_PROCESSOR_ASSETS
    assert len(V1_PROCESSOR_ASSETS) == 6
    assert len(SIGLIP2_BASE_PROCESSOR_ASSETS) == 6


def test_digest_processor_assets_v1_preservation(monkeypatch, tmp_path):
    # Historical V1 processor asset digests
    v1_digests = {
        "config.json": "cd85b3d28829722820bcb89a2cfbb4160e55fd359249a3044da724166a8d9688",
        "preprocessor_config.json": "d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a",
        "special_tokens_map.json": "2b6a1ff67a27e0df9ac0c7d93250fc0d87431c7b366b3d5669217104f9088a26",
        "spiece.model": "1e5036bed065526c3c212dfbe288752391797c4bb1a284aa18c9a0b23fcaf8ec",
        "tokenizer.json": "c6e405cb7c670d56636a9402c81023a55bc6c3c53d89cf02b92f5c5005bfe920",
        "tokenizer_config.json": "d6423dae508cc3a129d22ea443841c111832a1a73125b8f25ea8736951698bcb",
    }
    for name in V1_PROCESSOR_ASSETS:
        (tmp_path / name).write_text("stub", encoding="utf-8")

    monkeypatch.setattr(
        "persistent_local_index.model_space.digest_file",
        lambda p: v1_digests[Path(p).name],
    )
    # Default (None) and explicit V1_PROCESSOR_ASSETS both reproduce historical 4806b21b...
    assert (
        digest_processor_assets(tmp_path)
        == "4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980"
    )
    assert (
        digest_processor_assets(tmp_path, asset_names=V1_PROCESSOR_ASSETS)
        == "4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980"
    )


def test_digest_processor_assets_siglip2_base_calculation(monkeypatch, tmp_path):
    # Pinned SigLIP2 Base processor asset digests
    base_digests = {
        "config.json": "fe8b5fe6d5734360678fd71c11c21e1ea3364bd8598d34295d9206335973ffd7",
        "preprocessor_config.json": "9b36b57ebaf20f09bf4c22100ccc21877ea6bfe5aead0c00c59f8af8ccefacfc",
        "special_tokens_map.json": "baec30ea10906f16adb8c18af7a34023002c1746542612b8b41c9f09e1351351",
        "tokenizer.json": "cb9140fae3ac5122c972d37adf83e1248471a38147ad76f8215c8872c6fd8322",
        "tokenizer.model": "61a7b147390c64585d6c3543dd6fc636906c9af3865a5548f27f31aee1d4c8e2",
        "tokenizer_config.json": "14afe629fe4959b9e0d51e1852b8d9f7ad074f90a1a7125a4fcdd17f06e78fc8",
    }
    for name in SIGLIP2_BASE_PROCESSOR_ASSETS:
        (tmp_path / name).write_text("stub", encoding="utf-8")

    monkeypatch.setattr(
        "persistent_local_index.model_space.digest_file",
        lambda p: base_digests[Path(p).name],
    )
    expected_digest = "81f8419440703cf4e84d4a4e32079c8a3cc756c6ba9aeec1faa1fa4222b09011"
    assert (
        digest_processor_assets(tmp_path, asset_names=SIGLIP2_BASE_PROCESSOR_ASSETS)
        == expected_digest
    )
    assert (
        digest_processor_assets(tmp_path, mapping_version="vip-processor-assets-v1")
        == expected_digest
    )


def test_digest_processor_assets_siglip2_base_missing_tokenizer_model(tmp_path):
    for name in SIGLIP2_BASE_PROCESSOR_ASSETS:
        if name == "tokenizer.model":
            continue
        (tmp_path / name).write_text("stub", encoding="utf-8")

    with pytest.raises(ValueError, match="PROCESSOR_ASSET_MISSING:tokenizer.model"):
        digest_processor_assets(tmp_path, asset_names=SIGLIP2_BASE_PROCESSOR_ASSETS)


def test_build_processor_asset_digests(tmp_path):
    for name in SIGLIP2_BASE_PROCESSOR_ASSETS:
        (tmp_path / name).write_text(f"content-{name}", encoding="utf-8")

    items = build_processor_asset_digests(tmp_path, asset_names=SIGLIP2_BASE_PROCESSOR_ASSETS)
    assert len(items) == 6
    assert [name for name, _ in items] == sorted(SIGLIP2_BASE_PROCESSOR_ASSETS)
    for name, digest in items:
        assert digest == digest_file(tmp_path / name)

    (tmp_path / "tokenizer.model").unlink()
    with pytest.raises(ValueError, match="PROCESSOR_ASSET_MISSING:tokenizer.model"):
        build_processor_asset_digests(tmp_path, asset_names=SIGLIP2_BASE_PROCESSOR_ASSETS)


def test_authentic_v2_generation_version_separates_identity_without_changing_space():
    legacy = build_generation_spec(_space())
    authentic_v2 = build_generation_spec(
        _space(), schema_version=2, provenance_contract_version=1
    )

    assert authentic_v2.schema_version == 2
    assert authentic_v2.provenance_contract_version == 1
    assert authentic_v2.space_id == legacy.space_id
    assert authentic_v2.generation_id != legacy.generation_id
    assert authentic_v2.generation_id == build_generation_spec(
        _space(), schema_version=2, provenance_contract_version=1
    ).generation_id


def test_schema_v2_requires_provenance_version_in_direct_spec():
    from persistent_local_index.model_space import GenerationSpec

    v1 = build_generation_spec(_space())
    with pytest.raises(ValueError, match="SCHEMA_V2_REQUIRES_PROVENANCE_CONTRACT_V1"):
        GenerationSpec(
            schema_version=2, generation_id=v1.generation_id, space=v1.space,
            space_id=v1.space_id, sampling_policy_id=v1.sampling_policy_id,
            sampling_policy_version=v1.sampling_policy_version,
            sampling_interval_seconds=v1.sampling_interval_seconds,
            selected_stream_policy=v1.selected_stream_policy,
        )


def test_v1_manifest_omits_optional_v2_fields_and_preserves_space_id(tmp_path: Path):
    from persistent_local_index.model_space import generation_spec_from_manifest

    v1_spec = build_generation_spec(_space())
    manifest_path = tmp_path / "manifest.json"
    write_manifest(manifest_path, v1_spec, committed_rows=0)
    manifest = load_manifest(manifest_path)

    assert "device_backend" not in manifest["space"]
    assert "precision_policy_id" not in manifest["space"]
    assert "precision_policy_version" not in manifest["space"]
    assert manifest["space_id"] == (
        "f4564a3d4bb124d2eb9b0d2ce9394edba174eda4d44ef422daf60aad3ce5b100"
    )
    validate_manifest_compatibility(manifest, v1_spec)
    assert generation_spec_from_manifest(manifest) == v1_spec


def test_v2_manifest_exposes_and_requires_explicit_runtime_fields(tmp_path: Path):
    from persistent_local_index.model_space import (
        _V2_MANIFEST_WRITE_PERMIT,
        generation_spec_from_manifest,
    )

    v2_space = replace(
        _space(),
        model_identity="google/siglip2-base-patch16-224",
        text_preprocessing_contract="siglip2-base-224:text-authentic:v1",
        device_backend="pytorch-cpu",
        precision_policy_id="siglip2-fp32-compute-fp32-output",
        precision_policy_version=1,
    )
    v2_spec = build_generation_spec(v2_space, schema_version=2, provenance_contract_version=1)
    manifest_path = tmp_path / "manifest.json"
    write_manifest(
        manifest_path, v2_spec, committed_rows=0, _v2_write_permit=_V2_MANIFEST_WRITE_PERMIT
    )
    manifest = load_manifest(manifest_path)

    assert manifest["space"]["device_backend"] == "pytorch-cpu"
    assert manifest["space"]["precision_policy_id"] == "siglip2-fp32-compute-fp32-output"
    assert manifest["space"]["precision_policy_version"] == 1
    validate_manifest_compatibility(manifest, v2_spec)
    assert generation_spec_from_manifest(manifest) == v2_spec

    for field in ("device_backend", "precision_policy_id", "precision_policy_version"):
        tampered = json.loads(json.dumps(manifest))
        del tampered["space"][field]
        with pytest.raises(ValueError, match=f"MANIFEST_FIELD_MISSING:space\\.{field}"):
            generation_spec_from_manifest(tampered)
        with pytest.raises(ValueError, match=f"MANIFEST_FIELD_MISSING:space\\.{field}"):
            validate_manifest_compatibility(tampered, v2_spec)

    bool_version = json.loads(json.dumps(manifest))
    bool_version["space"]["precision_policy_version"] = True
    with pytest.raises(ValueError, match="MANIFEST_FIELD_INVALID:space\\.precision_policy_version"):
        generation_spec_from_manifest(bool_version)
    with pytest.raises(ValueError, match="MANIFEST_MISMATCH:precision_policy_version"):
        validate_manifest_compatibility(bool_version, v2_spec)


def test_assert_same_space_reports_explicit_device_backend_and_precision_mismatches():
    cpu_space = replace(
        _space(),
        model_identity="google/siglip2-base-patch16-224",
        text_preprocessing_contract="siglip2-base-224:text-authentic:v1",
        device_backend="pytorch-cpu",
        precision_policy_id="siglip2-fp32-compute-fp32-output",
        precision_policy_version=1,
    )
    mps_space = replace(cpu_space, device_backend="pytorch-mps")
    fp16_space = replace(cpu_space, precision_policy_id="siglip2-fp16-compute-fp32-output")

    assert semantic_space_id(cpu_space) != semantic_space_id(mps_space)
    assert (
        build_generation_spec(cpu_space, schema_version=2, provenance_contract_version=1).generation_id
        != build_generation_spec(mps_space, schema_version=2, provenance_contract_version=1).generation_id
    )
    with pytest.raises(
        ValueError,
        match="SEMANTIC_SPACE_MISMATCH:device_backend:expected='pytorch-cpu':live='pytorch-mps'",
    ):
        assert_same_space(cpu_space, mps_space)
    with pytest.raises(ValueError, match="SEMANTIC_SPACE_MISMATCH:precision_policy_id"):
        assert_same_space(cpu_space, fp16_space)


def _setup_v2_receipt_generation(tmp_path: Path):
    import hashlib
    from persistent_local_index.model_profile import ModelProfile, profile_semantic_space
    from persistent_local_index.model_space import canonical_json
    from persistent_local_index.siglip2_native import AUTHENTIC_TEXT_CONTRACT
    from persistent_local_index.storage import (
        _V2_WRITE_PERMIT,
        connect_db,
        open_or_create_generation,
    )

    assets = tuple((name, "a" * 64) for name in sorted(SIGLIP2_BASE_PROCESSOR_ASSETS))
    proc_payload = canonical_json({
        "identity_mapping": "vip-processor-assets-v1",
        "assets": [{"name": name, "sha256": digest} for name, digest in assets],
    })
    profile = ModelProfile(
        profile_id="vip-v2-siglip2-base-224",
        model_id="google/siglip2-base-patch16-224",
        family="siglip2",
        frozen_revision="1" * 40,
        weights_sha256="b" * 64,
        processor_asset_digests=assets,
        processor_digest=hashlib.sha256(proc_payload.encode("utf-8")).hexdigest(),
        image_preprocessing_digest="c" * 64,
        text_preprocessing_contract=AUTHENTIC_TEXT_CONTRACT,
        image_size=224,
        patch_size=16,
        embedding_dim=768,
        output_dtype="float32",
        normalization="l2",
        loader_kind="siglip2-auto",
        device_backend="pytorch-cpu",
        precision_policy_id="siglip2-fp32-compute-fp32-output",
        precision_policy_version=1,
    )
    spec = build_generation_spec(
        profile_semantic_space(profile), schema_version=2, provenance_contract_version=1
    )
    paths = open_or_create_generation(tmp_path / "idx", spec, _v2_write_permit=_V2_WRITE_PERMIT)
    conn = connect_db(paths, _v2_write_permit=_V2_WRITE_PERMIT)
    try:
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        conn.close()
    return profile, spec, paths


def _make_receipt_session(profile, tmp_path: Path, device: str):
    from persistent_local_index.siglip2_native import (
        _AUTHENTIC_SESSION_CAPABILITY,
        AuthenticSiglip2Session,
    )

    return AuthenticSiglip2Session(
        profile=profile,
        runtime_identity=f"siglip2-base-native-authentic:test:{device}",
        model=None,
        processor=None,
        device=device,
        model_root=tmp_path,
        _loader_capability=_AUTHENTIC_SESSION_CAPABILITY,
    )


def test_finalize_and_verify_generation_receipt_validates_runtime_fields_and_device(tmp_path: Path):
    import hashlib
    from persistent_local_index.generation_provenance import (
        _verify_generation_receipt,
        finalize_generation_receipt,
    )
    from persistent_local_index.model_space import canonical_json

    profile, spec, paths = _setup_v2_receipt_generation(tmp_path)
    with pytest.raises(ValueError, match="AUTHENTIC_SESSION_DEVICE_BACKEND_MISMATCH"):
        finalize_generation_receipt(
            paths, spec, _make_receipt_session(profile, tmp_path, "mps"),
            revision=1, execution_authorization_ref="auth-1",
        )

    receipt = finalize_generation_receipt(
        paths, spec, _make_receipt_session(profile, tmp_path, "cpu"),
        revision=1, execution_authorization_ref="auth-1",
    )
    assert (receipt.device, receipt.device_backend) == ("cpu", "pytorch-cpu")
    assert (receipt.precision_policy_id, receipt.precision_policy_version) == (
        "siglip2-fp32-compute-fp32-output", 1
    )

    receipts_dir = paths.root / "provenance" / "receipts"
    receipt_files = list(receipts_dir.glob("*.json"))
    assert len(receipt_files) == 1
    verified = _verify_generation_receipt(paths, receipt_files[0].stem)
    assert verified.receipt["device"] == "cpu"
    assert verified.receipt["device_backend"] == "pytorch-cpu"
    assert verified.receipt["precision_policy_id"] == "siglip2-fp32-compute-fp32-output"
    assert verified.receipt["precision_policy_version"] == 1

    base_payload = json.loads(receipt_files[0].read_text(encoding="utf-8"))
    for field, bad_value in (
        ("device", "mps"),
        ("device_backend", "pytorch-mps"),
        ("precision_policy_id", "siglip2-fp16-compute-fp32-output"),
        ("precision_policy_version", 2),
        ("precision_policy_version", True),
    ):
        tampered = {**base_payload, field: bad_value}
        raw = canonical_json(tampered).encode("utf-8")
        bad_sha = hashlib.sha256(raw).hexdigest()
        (receipts_dir / f"{bad_sha}.json").write_bytes(raw)
        with pytest.raises(ValueError, match="PROVENANCE_ARTIFACT_DIGEST_MISMATCH"):
            _verify_generation_receipt(paths, bad_sha)


def test_cli_entry_points_populate_explicit_v2_runtime_fields_and_preserve_v1(tmp_path: Path):
    import hashlib
    from types import SimpleNamespace
    from persistent_local_index import cli as index_cli
    from vip_fvs import cli as product_cli

    siglip2_root = tmp_path / "siglip2-model"
    siglip2_root.mkdir()
    weights = siglip2_root / "model.safetensors"
    weights.write_bytes(b"synthetic-siglip2-weights")
    weights_sha = hashlib.sha256(weights.read_bytes()).hexdigest()
    (siglip2_root / "revision.txt").write_text("1" * 40 + "\n", encoding="utf-8")
    for name in SIGLIP2_BASE_PROCESSOR_ASSETS:
        (siglip2_root / name).write_bytes(f"asset-{name}".encode("utf-8"))
    raw_preproc_digest = hashlib.sha256(
        (siglip2_root / "preprocessor_config.json").read_bytes()
    ).hexdigest()

    cpu_args = SimpleNamespace(
        model_root=str(siglip2_root),
        weights_sha256=weights_sha,
        model_identity="google/siglip2-base-patch16-224",
        model_revision="1" * 40,
        device="cpu",
        fake_embedder=False,
    )
    mps_args = SimpleNamespace(**{**vars(cpu_args), "device": "mps"})

    cli_cpu = index_cli._build_space(cpu_args)
    cli_mps = index_cli._build_space(mps_args)
    _, product_cpu = product_cli._validate_real_model_space(cpu_args)
    _, product_mps = product_cli._validate_real_model_space(mps_args)

    assert cli_cpu == product_cpu
    assert cli_mps == product_mps
    assert cli_cpu.image_preprocessing_digest == raw_preproc_digest
    assert cli_cpu.device_backend == "pytorch-cpu"
    assert cli_mps.device_backend == "pytorch-mps"
    assert cli_cpu.precision_policy_id == "siglip2-fp32-compute-fp32-output"
    assert cli_cpu.precision_policy_version == 1
    assert semantic_space_id(cli_cpu) != semantic_space_id(cli_mps)
    with pytest.raises(ValueError, match="SEMANTIC_SPACE_MISMATCH:device_backend"):
        assert_same_space(cli_cpu, cli_mps)

    v1_root = tmp_path / "siglip-v1-model"
    v1_root.mkdir()
    v1_weights = v1_root / "model.safetensors"
    v1_weights.write_bytes(b"synthetic-siglip-v1-weights")
    v1_weights_sha = hashlib.sha256(v1_weights.read_bytes()).hexdigest()
    (v1_root / "revision.txt").write_text("2" * 40 + "\n", encoding="utf-8")
    for name in V1_PROCESSOR_ASSETS:
        (v1_root / name).write_bytes(f"v1-asset-{name}".encode("utf-8"))
    v1_args = SimpleNamespace(
        model_root=str(v1_root),
        weights_sha256=v1_weights_sha,
        model_identity="google/siglip-base-patch16-224",
        model_revision="2" * 40,
        device="cpu",
        fake_embedder=False,
    )
    v1_cli_space = index_cli._build_space(v1_args)
    _, v1_product_space = product_cli._validate_real_model_space(v1_args)
    assert v1_cli_space == v1_product_space
    assert v1_cli_space.device_backend is None
    assert v1_cli_space.precision_policy_id is None
    assert v1_cli_space.precision_policy_version is None
