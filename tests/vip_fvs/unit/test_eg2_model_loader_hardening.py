"""Unit tests for OT-2026-017 EG2 artifact verifier and controlled loader hardening."""
from __future__ import annotations

import hashlib
import inspect
import json
import os
from dataclasses import dataclass
from pathlib import Path

import pytest

from persistent_local_index.model_space import canonical_json
from vip_fvs import eg2_model_loader
from vip_fvs.eg2_model_loader import (
    _build_direct_modality_eg2_profiles,
    _sha256_file,
    load_controlled_local_eg2_runtime,
    verify_eg2_artifact_inventory,
)
from vip_fvs.local_semantic import DirectModalityEG2Identity


@dataclass(frozen=True)
class _SyntheticModelFixture:
    model_root: Path
    weights_sha256: str
    processor_digest: str
    inventory_sha256: str
    effective_modality_sha256: str
    tokenizer_sha256: str
    prompt_text: str


def _create_synthetic_eg2_model_dir(
    model_root: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> _SyntheticModelFixture:
    prompt_text = "task: search result | query: "
    modality = {"text": {"enabled": True}, "message": {"enabled": True}}
    files: dict[str, bytes] = {
        "config.json": b'{"architectures":["EmbeddingGemma2"]}',
        "config_sentence_transformers.json": json.dumps(
            {"prompts": {"Retrieval-query": prompt_text}}
        ).encode("utf-8"),
        "model.safetensors": b"synthetic-eg2-weights-bytes-v1",
        "modules.json": b"[]",
        "preprocessor_config.json": b'{"size":224}',
        "processor_config.json": b'{"processor_class":"EmbeddingGemma2Processor"}',
        "sentence_bert_config.json": json.dumps({"modality_config": modality}).encode("utf-8"),
        "tokenizer.json": b'{"version":"1.0"}',
        "tokenizer.model": b"synthetic-spm-model",
        "tokenizer_config.json": b'{"model_max_length":512}',
        "1_Pooling/config.json": b'{"pooling_mode_mean_tokens":true}',
        "2_Normalize/config.json": b"{}",
    }
    model_root.mkdir(parents=True, exist_ok=True)
    for rel_path, content in files.items():
        target = model_root / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)

    weights_sha = hashlib.sha256(files["model.safetensors"]).hexdigest()
    processor_sha = hashlib.sha256(files["processor_config.json"]).hexdigest()
    patched_required = tuple(
        (
            rel,
            weights_sha if rel == "model.safetensors"
            else processor_sha if rel == "processor_config.json"
            else None,
        )
        for rel, _expected in eg2_model_loader.EG2_REQUIRED_ARTIFACTS
    )
    monkeypatch.setattr(eg2_model_loader, "EG2_REQUIRED_ARTIFACTS", patched_required)
    inventory = verify_eg2_artifact_inventory(model_root)
    inventory_sha = hashlib.sha256(canonical_json(inventory).encode("utf-8")).hexdigest()
    effective_sha = hashlib.sha256(
        json.dumps(
            {"text": modality["text"]},
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()
    tokenizer_entries = sorted(
        (
            {"path": name, "sha256": hashlib.sha256(files[name]).hexdigest()}
            for name in ("tokenizer.json", "tokenizer.model", "tokenizer_config.json")
        ),
        key=lambda item: item["path"],
    )
    tokenizer_sha = hashlib.sha256(
        json.dumps(
            tokenizer_entries,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode("utf-8")
    ).hexdigest()
    return _SyntheticModelFixture(
        model_root=model_root,
        weights_sha256=weights_sha,
        processor_digest=processor_sha,
        inventory_sha256=inventory_sha,
        effective_modality_sha256=effective_sha,
        tokenizer_sha256=tokenizer_sha,
        prompt_text=prompt_text,
    )


class _StubModule:
    def __init__(self) -> None:
        self.modality_config = {"text": {"enabled": True}, "message": {"enabled": True}}
        self.processor = object()
        self.auto_model = object()


class _StubModel:
    def __init__(self) -> None:
        self.module = _StubModule()

    def __getitem__(self, index: int) -> _StubModule:
        assert index == 0
        return self.module


class _StubTorch:
    bfloat16 = object()


def _make_constructor_double(calls: list[str], on_construct=None):
    class _Constructor:
        def __new__(cls, *args, **kwargs):
            calls.append(str(args[0]) if args else "")
            if on_construct is not None:
                on_construct()
            return _StubModel()

    return _Constructor


def _load_p13_runtime(
    model_root: Path,
    *,
    weights_sha256: str,
    processor_digest: str,
    artifact_inventory_sha256: str | None,
    calls: list[str],
    on_construct=None,
):
    return load_controlled_local_eg2_runtime(
        model_root=model_root,
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256=weights_sha256,
        processor_digest=processor_digest,
        processor_observations_out=[],
        artifact_inventory_sha256=artifact_inventory_sha256,
        representation_version="p13-v1",
        _sentence_transformer_cls=_make_constructor_double(calls, on_construct=on_construct),
        _torch_module=_StubTorch(),
        _offline_override_for_test=True,
    )


def _direct_modality_identity(fixture: _SyntheticModelFixture) -> DirectModalityEG2Identity:
    return DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2",
        representation_version=2,
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        model_inventory_sha256=fixture.inventory_sha256,
        weights_sha256=fixture.weights_sha256,
        processor_identity="EmbeddingGemma2Processor",
        processor_digest=fixture.processor_digest,
        tokenizer_inventory_sha256=fixture.tokenizer_sha256,
        effective_modality_config_sha256=fixture.effective_modality_sha256,
        runtime_lock_sha256="d" * 64,
        runtime_identity="synthetic-eg2-runtime",
        package_set_sha256="e" * 64,
        lexical_interpreter_sha256="f" * 64,
        encoder_contract_id="synthetic-eg2-direct-v2",
        encoder_implementation_sha256="1" * 64,
        prompt_name="Retrieval-query",
        prompt_task="search result",
        prompt_text=fixture.prompt_text,
        route_contract_id="synthetic-route-v2",
        preprocessing_policy_id="synthetic-preprocessing-v2",
        capability_kind="POINT",
    )


# ---------------------------------------------------------------------------
# _sha256_file & verify_eg2_artifact_inventory hardening
# ---------------------------------------------------------------------------


def test_sha256_file_rejects_symlinks_ancestors_fifo_and_directories(tmp_path: Path) -> None:
    real_dir = tmp_path / "real"
    real_dir.mkdir()
    real_file = real_dir / "artifact.bin"
    real_file.write_bytes(b"payload")
    assert _sha256_file(real_file) == hashlib.sha256(b"payload").hexdigest()

    leaf_link = real_dir / "link.bin"
    leaf_link.symlink_to(real_file)
    with pytest.raises(ValueError, match="EG2_ARTIFACT_SYMLINK"):
        _sha256_file(leaf_link)

    ancestor_link = tmp_path / "ancestor_link"
    ancestor_link.symlink_to(real_dir)
    with pytest.raises(ValueError, match="symlink"):
        _sha256_file(ancestor_link / "artifact.bin")

    fifo_path = real_dir / "pipe.bin"
    os.mkfifo(fifo_path)
    with pytest.raises(ValueError, match="EG2_ARTIFACT_NOT_REGULAR_FILE"):
        _sha256_file(fifo_path)

    sub_dir = real_dir / "not_a_file"
    sub_dir.mkdir()
    with pytest.raises(ValueError, match="EG2_ARTIFACT_NOT_REGULAR_FILE"):
        _sha256_file(sub_dir)


def test_verify_inventory_rejects_symlink_ancestor_root_subdir_and_leaf(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    real_parent = tmp_path / "parent"
    fixture = _create_synthetic_eg2_model_dir(real_parent / "model", monkeypatch)

    # Symlinked ancestor directory
    symlink_parent = tmp_path / "parent_link"
    symlink_parent.symlink_to(real_parent)
    with pytest.raises(ValueError, match="symlink"):
        verify_eg2_artifact_inventory(symlink_parent / "model")

    # Symlinked model_root
    symlink_root = tmp_path / "model_link"
    symlink_root.symlink_to(fixture.model_root)
    with pytest.raises(ValueError, match="EG2_MODEL_ROOT_SYMLINK"):
        verify_eg2_artifact_inventory(symlink_root)

    # Symlinked intermediate subdirectory (1_Pooling)
    outside_pooling = tmp_path / "outside_pooling"
    outside_pooling.mkdir()
    (outside_pooling / "config.json").write_bytes(b'{"pooling_mode_mean_tokens":true}')
    pooling_dir = fixture.model_root / "1_Pooling"
    (pooling_dir / "config.json").unlink()
    pooling_dir.rmdir()
    pooling_dir.symlink_to(outside_pooling)
    with pytest.raises(ValueError, match="symlink"):
        verify_eg2_artifact_inventory(fixture.model_root)

    # Restore 1_Pooling and replace leaf artifact with symlink
    pooling_dir.unlink()
    pooling_dir.mkdir()
    (pooling_dir / "config.json").write_bytes(b'{"pooling_mode_mean_tokens":true}')
    outside_weights = tmp_path / "outside_weights.safetensors"
    outside_weights.write_bytes(b"synthetic-eg2-weights-bytes-v1")
    weights_path = fixture.model_root / "model.safetensors"
    weights_path.unlink()
    weights_path.symlink_to(outside_weights)
    with pytest.raises(ValueError, match="EG2_ARTIFACT_SYMLINK:model.safetensors"):
        verify_eg2_artifact_inventory(fixture.model_root)


def test_verify_inventory_rejects_fifo_and_directory_without_blocking(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    fixture = _create_synthetic_eg2_model_dir(tmp_path / "model", monkeypatch)

    # Replace config.json with a FIFO (must fail immediately via O_NONBLOCK + fstat)
    config_path = fixture.model_root / "config.json"
    config_path.unlink()
    os.mkfifo(config_path)
    with pytest.raises(ValueError, match="EG2_ARTIFACT_NOT_REGULAR_FILE:config.json"):
        verify_eg2_artifact_inventory(fixture.model_root)

    # Replace config.json with a directory
    config_path.unlink()
    config_path.mkdir()
    with pytest.raises(ValueError, match="EG2_ARTIFACT_NOT_REGULAR_FILE:config.json"):
        verify_eg2_artifact_inventory(fixture.model_root)


# ---------------------------------------------------------------------------
# load_controlled_local_eg2_runtime enforcement (pre-load, post-load, digests)
# ---------------------------------------------------------------------------


def test_loader_succeeds_and_populates_profile_with_verified_disk_digests(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    fixture = _create_synthetic_eg2_model_dir(tmp_path / "model", monkeypatch)
    calls: list[str] = []
    point_rt, video_rt = _load_p13_runtime(
        fixture.model_root,
        weights_sha256=fixture.weights_sha256,
        processor_digest=fixture.processor_digest,
        artifact_inventory_sha256=fixture.inventory_sha256,
        calls=calls,
    )
    assert len(calls) == 1
    for runtime in (point_rt, video_rt):
        assert runtime.profile.weights_sha256 == fixture.weights_sha256
        assert runtime.profile.processor_digest == fixture.processor_digest
        assert runtime.profile.artifact_inventory_sha256 == fixture.inventory_sha256


@pytest.mark.parametrize(
    "tamper_kind",
    ["symlink_ancestor", "symlink_root", "symlink_leaf", "fifo_artifact", "dir_artifact"],
)
def test_loader_rejects_symlink_and_non_regular_paths_before_constructor(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    tamper_kind: str,
) -> None:
    parent = tmp_path / "parent"
    fixture = _create_synthetic_eg2_model_dir(parent / "model", monkeypatch)
    target_root = fixture.model_root
    if tamper_kind == "symlink_ancestor":
        link_parent = tmp_path / "parent_link"
        link_parent.symlink_to(parent)
        target_root = link_parent / "model"
    elif tamper_kind == "symlink_root":
        link_root = tmp_path / "model_link"
        link_root.symlink_to(fixture.model_root)
        target_root = link_root
    elif tamper_kind == "symlink_leaf":
        outside = tmp_path / "outside_config.json"
        outside.write_bytes(b'{"architectures":["EmbeddingGemma2"]}')
        cfg = fixture.model_root / "config.json"
        cfg.unlink()
        cfg.symlink_to(outside)
    elif tamper_kind == "fifo_artifact":
        weights = fixture.model_root / "model.safetensors"
        weights.unlink()
        os.mkfifo(weights)
    elif tamper_kind == "dir_artifact":
        proc = fixture.model_root / "processor_config.json"
        proc.unlink()
        proc.mkdir()

    calls: list[str] = []
    with pytest.raises(ValueError, match="symlink|SYMLINK|NOT_REGULAR_FILE"):
        _load_p13_runtime(
            target_root,
            weights_sha256=fixture.weights_sha256,
            processor_digest=fixture.processor_digest,
            artifact_inventory_sha256=fixture.inventory_sha256,
            calls=calls,
        )
    assert calls == []


@pytest.mark.parametrize(
    ("rel_path", "expected_pattern"),
    [
        ("model.safetensors", "EG2_ARTIFACT_DIGEST_MISMATCH:model.safetensors"),
        ("processor_config.json", "EG2_ARTIFACT_DIGEST_MISMATCH:processor_config.json"),
        ("config.json", "EG2_ARTIFACT_INVENTORY_DIGEST_MISMATCH:pre_load"),
    ],
)
def test_loader_rejects_modified_disk_artifacts_before_constructor(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    rel_path: str,
    expected_pattern: str,
) -> None:
    fixture = _create_synthetic_eg2_model_dir(tmp_path / "model", monkeypatch)
    (fixture.model_root / rel_path).write_bytes(b"tampered-artifact-content")
    calls: list[str] = []
    with pytest.raises(ValueError, match=expected_pattern):
        _load_p13_runtime(
            fixture.model_root,
            weights_sha256=fixture.weights_sha256,
            processor_digest=fixture.processor_digest,
            artifact_inventory_sha256=fixture.inventory_sha256,
            calls=calls,
        )
    assert calls == []


@pytest.mark.parametrize(
    ("field", "expected_pattern"),
    [
        ("weights_sha256", "EG2_WEIGHTS_DIGEST_MISMATCH:pre_load"),
        ("processor_digest", "EG2_PROCESSOR_DIGEST_MISMATCH:pre_load"),
        ("artifact_inventory_sha256", "EG2_ARTIFACT_INVENTORY_DIGEST_MISMATCH:pre_load"),
    ],
)
def test_loader_rejects_mismatched_caller_digests_before_constructor(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    field: str,
    expected_pattern: str,
) -> None:
    fixture = _create_synthetic_eg2_model_dir(tmp_path / "model", monkeypatch)
    kwargs = {
        "weights_sha256": fixture.weights_sha256,
        "processor_digest": fixture.processor_digest,
        "artifact_inventory_sha256": fixture.inventory_sha256,
    }
    kwargs[field] = "0" * 64
    calls: list[str] = []
    with pytest.raises(ValueError, match=expected_pattern):
        _load_p13_runtime(fixture.model_root, calls=calls, **kwargs)
    assert calls == []


@pytest.mark.parametrize(
    ("swap_kind", "inventory_arg_none", "expected_pattern"),
    [
        ("modify_weights", False, "EG2_ARTIFACT_DIGEST_MISMATCH:model.safetensors"),
        ("modify_config", False, "EG2_ARTIFACT_INVENTORY_DIGEST_MISMATCH:post_load"),
        ("modify_config", True, "EG2_POSTLOAD_ARTIFACT_INVENTORY_CHANGED"),
        ("symlink_config", False, "EG2_ARTIFACT_SYMLINK:config.json"),
        ("fifo_weights", False, "EG2_ARTIFACT_NOT_REGULAR_FILE:model.safetensors"),
    ],
)
def test_loader_detects_mid_load_toctou_swap_during_constructor(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    swap_kind: str,
    inventory_arg_none: bool,
    expected_pattern: str,
) -> None:
    fixture = _create_synthetic_eg2_model_dir(tmp_path / "model", monkeypatch)
    outside = tmp_path / "outside.json"
    outside.write_bytes(b'{"architectures":["EmbeddingGemma2"]}')

    def _swap_during_load() -> None:
        if swap_kind == "modify_weights":
            (fixture.model_root / "model.safetensors").write_bytes(b"swapped-weights")
        elif swap_kind == "modify_config":
            (fixture.model_root / "config.json").write_bytes(b'{"architectures":["Tampered"]}')
        elif swap_kind == "symlink_config":
            cfg = fixture.model_root / "config.json"
            cfg.unlink()
            cfg.symlink_to(outside)
        elif swap_kind == "fifo_weights":
            weights = fixture.model_root / "model.safetensors"
            weights.unlink()
            os.mkfifo(weights)

    calls: list[str] = []
    with pytest.raises(ValueError, match=expected_pattern):
        _load_p13_runtime(
            fixture.model_root,
            weights_sha256=fixture.weights_sha256,
            processor_digest=fixture.processor_digest,
            artifact_inventory_sha256=None if inventory_arg_none else fixture.inventory_sha256,
            calls=calls,
            on_construct=_swap_during_load,
        )
    assert len(calls) == 1


@pytest.mark.parametrize(
    "tamper_kind",
    [
        "symlink_ancestor",
        "symlink_sentence_bert_config",
        "fifo_sentence_bert_config",
        "symlink_prompt_config",
        "symlink_tokenizer_file",
        "symlink_tokenizer_subdir",
        "dir_tokenizer_file",
    ],
)
def test_direct_modality_disk_reads_reject_symlinks_and_non_regular_files(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    tamper_kind: str,
) -> None:
    parent = tmp_path / "parent"
    fixture = _create_synthetic_eg2_model_dir(parent / "model", monkeypatch)
    identity = _direct_modality_identity(fixture)
    profiles = _build_direct_modality_eg2_profiles(identity)
    target_root = fixture.model_root

    if tamper_kind == "symlink_ancestor":
        link_parent = tmp_path / "parent_link"
        link_parent.symlink_to(parent)
        target_root = link_parent / "model"
    elif tamper_kind == "symlink_sentence_bert_config":
        outside = tmp_path / "sb.json"
        outside.write_bytes((fixture.model_root / "sentence_bert_config.json").read_bytes())
        p = fixture.model_root / "sentence_bert_config.json"
        p.unlink()
        p.symlink_to(outside)
    elif tamper_kind == "fifo_sentence_bert_config":
        p = fixture.model_root / "sentence_bert_config.json"
        p.unlink()
        os.mkfifo(p)
    elif tamper_kind == "symlink_prompt_config":
        outside = tmp_path / "st.json"
        outside.write_bytes((fixture.model_root / "config_sentence_transformers.json").read_bytes())
        p = fixture.model_root / "config_sentence_transformers.json"
        p.unlink()
        p.symlink_to(outside)
    elif tamper_kind == "symlink_tokenizer_file":
        outside = tmp_path / "tok.json"
        outside.write_bytes(b'{"version":"1.0"}')
        p = fixture.model_root / "tokenizer.json"
        p.unlink()
        p.symlink_to(outside)
    elif tamper_kind == "symlink_tokenizer_subdir":
        outside_dir = tmp_path / "outside_sub"
        outside_dir.mkdir()
        (fixture.model_root / "extra_sub").symlink_to(outside_dir)
    elif tamper_kind == "dir_tokenizer_file":
        p = fixture.model_root / "tokenizer.json"
        p.unlink()
        p.mkdir()

    calls: list[str] = []
    with pytest.raises(ValueError, match="symlink|SYMLINK|NOT_REGULAR_FILE"):
        load_controlled_local_eg2_runtime(
            model_root=target_root,
            model_revision=identity.model_revision,
            weights_sha256=identity.weights_sha256,
            processor_digest=identity.processor_digest,
            processor_observations_out=[],
            artifact_inventory_sha256=identity.model_inventory_sha256,
            representation_version="direct-modality-v2",
            direct_modality_identity=identity,
            expected_profile_fingerprints=tuple(p.profile_fingerprint for p in profiles),
            model_entry_observations_out=[],
            _sentence_transformer_cls=_make_constructor_double(calls),
            _torch_module=_StubTorch(),
            _offline_override_for_test=True,
        )
    assert calls == []


def test_loader_preserves_public_signature_for_local_callers() -> None:
    params = set(inspect.signature(load_controlled_local_eg2_runtime).parameters)
    expected_public = {
        "model_root",
        "model_revision",
        "weights_sha256",
        "processor_digest",
        "processor_observations_out",
        "artifact_inventory_sha256",
        "representation_version",
        "direct_modality_identity",
        "expected_profile_fingerprints",
        "precall_binding",
        "expected_binding_digest",
        "expected_binding_values",
        "personal_local_gate",
        "personal_local_search_gate",
        "personal_local_library_search_gate",
        "personal_local_application_identity",
        "personal_local_application_version",
        "personal_local_application_implementation_sha256",
        "b12_qualification_binding",
        "model_entry_observations_out",
    }
    assert expected_public.issubset(params)
