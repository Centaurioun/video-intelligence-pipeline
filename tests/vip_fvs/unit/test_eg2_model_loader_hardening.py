"""Unit tests for OT-2026-017 EG2 artifact verifier and controlled loader hardening."""
from __future__ import annotations

import hashlib
import inspect
import json
import os
from dataclasses import dataclass, replace
from pathlib import Path

import pytest
from _eg2_synthetic_fixture import populate_synthetic_eg2_artifacts

from vip_fvs.eg2_model_loader import (
    _build_direct_modality_eg2_profiles,
    _sha256_file,
    load_controlled_local_eg2_runtime,
    load_real_eg2_session_bundle,
    verify_eg2_artifact_inventory,
)
from vip_fvs.local_semantic import DirectModalityEG2Identity


@dataclass(frozen=True)
class _SyntheticModelFixture:
    model_root: Path
    weights_sha256: str
    processor_digest: str
    inventory_sha256: str | None
    effective_modality_sha256: str
    tokenizer_sha256: str
    prompt_text: str


def _write_direct_modality_configs(model_root: Path, prompt_text: str, modality: dict[str, object]) -> None:
    model_root.mkdir(parents=True, exist_ok=True)
    configs = {
        "config_sentence_transformers.json": json.dumps({"prompts": {"Retrieval-query": prompt_text}}).encode("utf-8"),
        "sentence_bert_config.json": json.dumps({"modality_config": modality}).encode("utf-8"),
        "tokenizer.json": b'{"version":"1.0"}',
    }
    for name, content in configs.items():
        (model_root / name).write_bytes(content)


def _create_synthetic_eg2_model_dir(
    model_root: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> _SyntheticModelFixture:
    prompt_text = "task: search result | query: "
    modality: dict[str, object] = {"text": {"enabled": True}, "message": {"enabled": True}}
    _write_direct_modality_configs(model_root, prompt_text, modality)
    weights_sha, processor_sha, inventory_sha, tokenizer_sha = populate_synthetic_eg2_artifacts(
        model_root, monkeypatch,
    )
    effective_sha = hashlib.sha256(
        json.dumps(
            {"text": modality["text"]},
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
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
    fixture: _SyntheticModelFixture,
    calls: list[str],
    *,
    model_root: Path | None = None,
    on_construct=None,
):
    return load_controlled_local_eg2_runtime(
        model_root=model_root or fixture.model_root,
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256=fixture.weights_sha256,
        processor_digest=fixture.processor_digest,
        processor_observations_out=[],
        artifact_inventory_sha256=fixture.inventory_sha256,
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
        model_inventory_sha256=str(fixture.inventory_sha256),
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


def _replace_with_symlink(target: Path, outside_path: Path) -> None:
    outside_path.write_bytes(target.read_bytes())
    target.unlink()
    target.symlink_to(outside_path)


def _replace_with_fifo(target: Path) -> None:
    target.unlink()
    os.mkfifo(target)


def _replace_with_dir(target: Path) -> None:
    target.unlink()
    target.mkdir()


def _symlink_parent_model(parent: Path, tmp_path: Path) -> Path:
    link_parent = tmp_path / "parent_link"
    link_parent.symlink_to(parent)
    return link_parent / "model"


def _symlink_model_root(fixture: _SyntheticModelFixture, tmp_path: Path) -> Path:
    link_root = tmp_path / "model_link"
    link_root.symlink_to(fixture.model_root)
    return link_root


def _symlink_artifact(fixture: _SyntheticModelFixture, rel_path: str, outside_path: Path) -> Path:
    _replace_with_symlink(fixture.model_root / rel_path, outside_path)
    return fixture.model_root


def _symlink_tokenizer_subdir(fixture: _SyntheticModelFixture, tmp_path: Path) -> Path:
    outside_dir = tmp_path / "outside_sub"
    outside_dir.mkdir()
    (fixture.model_root / "extra_sub").symlink_to(outside_dir)
    return fixture.model_root


def _fifo_artifact(fixture: _SyntheticModelFixture, rel_path: str) -> Path:
    _replace_with_fifo(fixture.model_root / rel_path)
    return fixture.model_root


def _dir_artifact(fixture: _SyntheticModelFixture, rel_path: str) -> Path:
    _replace_with_dir(fixture.model_root / rel_path)
    return fixture.model_root


def _tamper_p13_model_root(tamper_kind: str, parent: Path, fixture: _SyntheticModelFixture, tmp_path: Path) -> Path:
    if tamper_kind == "symlink_ancestor":
        return _symlink_parent_model(parent, tmp_path)
    if tamper_kind == "symlink_root":
        return _symlink_model_root(fixture, tmp_path)
    handlers = {
        "symlink_leaf": (_symlink_artifact, (fixture, "config.json", tmp_path / "outside_config.json")),
        "fifo_artifact": (_fifo_artifact, (fixture, "model.safetensors")),
        "dir_artifact": (_dir_artifact, (fixture, "processor_config.json")),
    }
    func, args = handlers[tamper_kind]
    return func(*args)


def _tamper_direct_modality_symlink(
    tamper_kind: str,
    parent: Path,
    fixture: _SyntheticModelFixture,
    tmp_path: Path,
) -> Path:
    if tamper_kind == "symlink_ancestor":
        return _symlink_parent_model(parent, tmp_path)
    if tamper_kind == "symlink_tokenizer_subdir":
        return _symlink_tokenizer_subdir(fixture, tmp_path)
    rel_map = {
        "symlink_sentence_bert_config": ("sentence_bert_config.json", "sb.json"),
        "symlink_prompt_config": ("config_sentence_transformers.json", "st.json"),
        "symlink_tokenizer_file": ("tokenizer.json", "tok.json"),
    }
    rel_path, outside_name = rel_map[tamper_kind]
    return _symlink_artifact(fixture, rel_path, tmp_path / outside_name)


def _tamper_direct_modality_non_regular(tamper_kind: str, fixture: _SyntheticModelFixture) -> Path:
    if tamper_kind == "fifo_sentence_bert_config":
        return _fifo_artifact(fixture, "sentence_bert_config.json")
    return _dir_artifact(fixture, "tokenizer.json")


def _assert_direct_modality_load_rejected(
    fixture: _SyntheticModelFixture,
    target_root: Path,
) -> None:
    identity = _direct_modality_identity(fixture)
    profiles = _build_direct_modality_eg2_profiles(identity)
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

    symlink_parent = tmp_path / "parent_link"
    symlink_parent.symlink_to(real_parent)
    with pytest.raises(ValueError, match="symlink"):
        verify_eg2_artifact_inventory(symlink_parent / "model")

    symlink_root = tmp_path / "model_link"
    symlink_root.symlink_to(fixture.model_root)
    with pytest.raises(ValueError, match="EG2_MODEL_ROOT_SYMLINK"):
        verify_eg2_artifact_inventory(symlink_root)

    outside_pooling = tmp_path / "outside_pooling"
    outside_pooling.mkdir()
    (outside_pooling / "config.json").write_bytes(b"{}")
    pooling_dir = fixture.model_root / "1_Pooling"
    (pooling_dir / "config.json").unlink()
    pooling_dir.rmdir()
    pooling_dir.symlink_to(outside_pooling)
    with pytest.raises(ValueError, match="symlink"):
        verify_eg2_artifact_inventory(fixture.model_root)

    pooling_dir.unlink()
    pooling_dir.mkdir()
    (pooling_dir / "config.json").write_bytes(b"{}")
    _replace_with_symlink(fixture.model_root / "model.safetensors", tmp_path / "outside_weights.safetensors")
    with pytest.raises(ValueError, match="EG2_ARTIFACT_SYMLINK:model.safetensors"):
        verify_eg2_artifact_inventory(fixture.model_root)


@pytest.mark.parametrize(
    ("linked_input", "error"),
    [("model", "REAL_EG2_MODEL_ROOT_INVALID"), ("receipt", "REAL_EG2_RECEIPT_PATH_INVALID")],
)
def test_session_bundle_rejects_symlink_ancestors_before_receipt_validation(
    tmp_path: Path, linked_input: str, error: str,
) -> None:
    parent = tmp_path / "parent"
    (parent / "model").mkdir(parents=True)
    (parent / "receipt.json").write_bytes(b"{}")
    link = tmp_path / "link"
    link.symlink_to(parent, target_is_directory=True)
    calls: list[str] = []
    with pytest.raises(ValueError, match=error):
        load_real_eg2_session_bundle(
            model_root=(link if linked_input == "model" else parent) / "model",
            receipt_path=(link if linked_input == "receipt" else parent) / "receipt.json",
            expected_receipt_sha256=hashlib.sha256(b"{}").hexdigest(),
            _sentence_transformer_cls=_make_constructor_double(calls),
            _torch_module=_StubTorch(),
            _offline_override_for_test=True,
        )
    assert calls == []


def test_verify_inventory_rejects_fifo_and_directory_without_blocking(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    fixture = _create_synthetic_eg2_model_dir(tmp_path / "model", monkeypatch)
    config_path = fixture.model_root / "config.json"

    _replace_with_fifo(config_path)
    with pytest.raises(ValueError, match="EG2_ARTIFACT_NOT_REGULAR_FILE:config.json"):
        verify_eg2_artifact_inventory(fixture.model_root)

    _replace_with_dir(config_path)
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
    point_rt, video_rt = _load_p13_runtime(fixture, calls)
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
    target_root = _tamper_p13_model_root(tamper_kind, parent, fixture, tmp_path)
    calls: list[str] = []
    with pytest.raises(ValueError, match="symlink|SYMLINK|NOT_REGULAR_FILE"):
        _load_p13_runtime(fixture, calls, model_root=target_root)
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
        _load_p13_runtime(fixture, calls)
    assert calls == []


@pytest.mark.parametrize(
    ("field", "expected_pattern"),
    [
        ("weights_sha256", "EG2_WEIGHTS_DIGEST_MISMATCH:pre_load"),
        ("processor_digest", "EG2_PROCESSOR_DIGEST_MISMATCH:pre_load"),
        ("inventory_sha256", "EG2_ARTIFACT_INVENTORY_DIGEST_MISMATCH:pre_load"),
    ],
)
def test_loader_rejects_mismatched_caller_digests_before_constructor(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    field: str,
    expected_pattern: str,
) -> None:
    fixture = _create_synthetic_eg2_model_dir(tmp_path / "model", monkeypatch)
    mismatched = replace(fixture, **{field: "0" * 64})
    calls: list[str] = []
    with pytest.raises(ValueError, match=expected_pattern):
        _load_p13_runtime(mismatched, calls)
    assert calls == []


def _make_mid_load_swap(swap_kind: str, fixture: _SyntheticModelFixture, tmp_path: Path):
    actions = {
        "modify_weights": lambda: (fixture.model_root / "model.safetensors").write_bytes(b"swapped-weights"),
        "modify_config": lambda: (fixture.model_root / "config.json").write_bytes(b'{"architectures":["Tampered"]}'),
        "symlink_config": lambda: _replace_with_symlink(fixture.model_root / "config.json", tmp_path / "outside.json"),
        "fifo_weights": lambda: _replace_with_fifo(fixture.model_root / "model.safetensors"),
    }
    return actions[swap_kind]


@pytest.mark.parametrize(
    "case",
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
    case: tuple[str, bool, str],
) -> None:
    swap_kind, inventory_arg_none, expected_pattern = case
    fixture = _create_synthetic_eg2_model_dir(tmp_path / "model", monkeypatch)
    load_fixture = replace(fixture, inventory_sha256=None) if inventory_arg_none else fixture
    calls: list[str] = []
    with pytest.raises(ValueError, match=expected_pattern):
        _load_p13_runtime(load_fixture, calls, on_construct=_make_mid_load_swap(swap_kind, fixture, tmp_path))
    assert len(calls) == 1


@pytest.mark.parametrize(
    "tamper_kind",
    [
        "symlink_ancestor",
        "symlink_sentence_bert_config",
        "symlink_prompt_config",
        "symlink_tokenizer_file",
        "symlink_tokenizer_subdir",
    ],
)
def test_direct_modality_disk_reads_reject_symlinks(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    tamper_kind: str,
) -> None:
    parent = tmp_path / "parent"
    fixture = _create_synthetic_eg2_model_dir(parent / "model", monkeypatch)
    target_root = _tamper_direct_modality_symlink(tamper_kind, parent, fixture, tmp_path)
    _assert_direct_modality_load_rejected(fixture, target_root)


@pytest.mark.parametrize(
    "tamper_kind",
    ["fifo_sentence_bert_config", "dir_tokenizer_file"],
)
def test_direct_modality_disk_reads_reject_non_regular_files(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    tamper_kind: str,
) -> None:
    fixture = _create_synthetic_eg2_model_dir(tmp_path / "model", monkeypatch)
    target_root = _tamper_direct_modality_non_regular(tamper_kind, fixture)
    _assert_direct_modality_load_rejected(fixture, target_root)


def test_tokenizer_order_matches_qualification_for_nested_paths(tmp_path: Path) -> None:
    from vip_fvs._eg2_qualification_artifacts import _compute_tokenizer_inventory_sha256
    from vip_fvs.eg2_model_loader import _verify_direct_modality_tokenizer

    (tmp_path / "tokenizer.json").write_bytes(b"root")
    (tmp_path / "tokenizer").mkdir()
    (tmp_path / "tokenizer" / "added_tokens.json").write_bytes(b"nested")
    _verify_direct_modality_tokenizer(tmp_path, _compute_tokenizer_inventory_sha256(tmp_path))


def test_tokenizer_scan_refuses_unreadable_subdirectories(monkeypatch, tmp_path: Path) -> None:
    from vip_fvs._eg2_qualification_artifacts import _compute_tokenizer_inventory_sha256
    from vip_fvs.eg2_model_loader import _verify_direct_modality_tokenizer

    (tmp_path / "tokenizer.json").write_bytes(b"root")
    expected = _compute_tokenizer_inventory_sha256(tmp_path)
    hidden = tmp_path / "nested"
    hidden.mkdir()
    (hidden / "tokenizer.model").write_bytes(b"nested")
    scandir = os.scandir

    def deny_hidden(path):
        if path == os.fspath(hidden):
            raise PermissionError("synthetic unreadable tokenizer directory")
        return scandir(path)

    with monkeypatch.context() as patch:
        patch.setattr(os, "scandir", deny_hidden)
        with pytest.raises(ValueError, match="EG2_DIRECT_MODALITY_TOKENIZER_INVENTORY_UNREADABLE"):
            _verify_direct_modality_tokenizer(tmp_path, expected)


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
