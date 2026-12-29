from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from test_eg2_candidate_identity import _populate_synthetic_eg2_model_root
from vip_fvs import eg2_model_loader
from vip_fvs.eg2_model_loader import (
    VerifiedEG2ModelBundle,
    _verify_direct_modality_disk_configs,
    load_controlled_local_eg2_runtime,
    verify_eg2_model_bundle,
)
from vip_fvs.local_semantic import DirectModalityEG2Identity


def _make_stub_torch() -> object:
    class _Torch:
        bfloat16 = object()

        class backends:
            class mps:
                @staticmethod
                def is_available() -> bool:
                    return True

    return _Torch()


def _make_stub_model_cls(on_construct=None):
    class _Module:
        def __init__(self) -> None:
            self.modality_config = {"text": {"enabled": True}, "message": {"enabled": True}}
            self.processor = object()
            self.auto_model = object()

    class _Model:
        def __init__(self) -> None:
            self.module = _Module()

        def __getitem__(self, index: int):
            assert index == 0
            return self.module

    class _SentenceTransformer:
        def __new__(cls, *_args, **_kwargs):
            if on_construct is not None:
                on_construct()
            return _Model()

    return _SentenceTransformer


def _make_synthetic_bundle(model_root: Path) -> tuple[VerifiedEG2ModelBundle, str]:
    return _populate_synthetic_eg2_model_root(
        model_root,
        modality={"text": {"enabled": True}, "message": {"enabled": True}},
        prompt="task: search result | query: ",
    )


def _base_p13_request(bundle: VerifiedEG2ModelBundle, st_cls: object) -> dict[str, object]:
    return {
        "model_root": bundle.model_root,
        "model_revision": eg2_model_loader.PINNED_EG2_MODEL_REVISION,
        "weights_sha256": bundle.weights_sha256,
        "processor_digest": bundle.processor_digest,
        "processor_observations_out": [],
        "verified_model_bundle": bundle,
        "artifact_inventory_sha256": bundle.artifact_inventory_sha256,
        "representation_version": "p13-v1",
        "_sentence_transformer_cls": st_cls,
        "_torch_module": _make_stub_torch(),
        "_offline_override_for_test": True,
    }


def test_verified_model_bundle_rejects_external_construction_and_subclassing(tmp_path: Path):
    bundle, _ = _make_synthetic_bundle(tmp_path / "model")

    with pytest.raises(TypeError, match="verifier-issued"):
        VerifiedEG2ModelBundle(
            model_root=bundle.model_root,
            weights_sha256=bundle.weights_sha256,
            processor_digest=bundle.processor_digest,
            artifact_inventory_sha256=bundle.artifact_inventory_sha256,
            artifact_inventory=bundle.artifact_inventory,
            artifact_stats=bundle.artifact_stats,
        )

    class _SpoofedBundle(VerifiedEG2ModelBundle):
        pass

    with pytest.raises(TypeError, match="verifier-issued"):
        _SpoofedBundle(
            model_root=bundle.model_root,
            weights_sha256=bundle.weights_sha256,
            processor_digest=bundle.processor_digest,
            artifact_inventory_sha256=bundle.artifact_inventory_sha256,
            artifact_inventory=bundle.artifact_inventory,
            artifact_stats=bundle.artifact_stats,
            _seal=eg2_model_loader._EG2_MODEL_BUNDLE_SEAL,
        )

    forged = object.__new__(VerifiedEG2ModelBundle)
    object.__setattr__(forged, "model_root", bundle.model_root)
    object.__setattr__(forged, "weights_sha256", bundle.weights_sha256)
    object.__setattr__(forged, "processor_digest", bundle.processor_digest)
    object.__setattr__(forged, "artifact_inventory_sha256", bundle.artifact_inventory_sha256)
    object.__setattr__(forged, "artifact_inventory", bundle.artifact_inventory)
    object.__setattr__(forged, "artifact_stats", bundle.artifact_stats)
    object.__setattr__(forged, "pinned_digests_verified", True)
    object.__setattr__(forged, "_seal", object())

    calls: list[bool] = []
    request = _base_p13_request(bundle, _make_stub_model_cls(lambda: calls.append(True)))
    request["verified_model_bundle"] = forged
    with pytest.raises(ValueError, match="EG2_VERIFIED_MODEL_BUNDLE_INVALID"):
        load_controlled_local_eg2_runtime(**request)
    assert calls == []


def test_loader_rejects_missing_spoofed_or_unpinned_bundle_before_constructor(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
):
    bundle, _ = _make_synthetic_bundle(tmp_path / "model")
    calls: list[bool] = []
    st_cls = _make_stub_model_cls(lambda: calls.append(True))

    request = _base_p13_request(bundle, st_cls)
    del request["verified_model_bundle"]
    with pytest.raises(TypeError, match="verified_model_bundle"):
        load_controlled_local_eg2_runtime(**request)
    assert calls == []

    for bad_bundle in (None, object(), SimpleNamespace(model_root=bundle.model_root)):
        bad_request = _base_p13_request(bundle, st_cls)
        bad_request["verified_model_bundle"] = bad_bundle
        with pytest.raises(ValueError, match="EG2_VERIFIED_MODEL_BUNDLE_INVALID"):
            load_controlled_local_eg2_runtime(**bad_request)
    assert calls == []

    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("TRANSFORMERS_OFFLINE", "1")
    prod_request = _base_p13_request(bundle, st_cls)
    prod_request["_offline_override_for_test"] = False
    with pytest.raises(ValueError, match="EG2_MODEL_BUNDLE_PINNED_DIGESTS_REQUIRED"):
        load_controlled_local_eg2_runtime(**prod_request)
    assert calls == []


def test_loader_rejects_bundle_root_and_digest_mismatches(tmp_path: Path):
    bundle, _ = _make_synthetic_bundle(tmp_path / "model-a")
    other_root = tmp_path / "model-b"
    other_root.mkdir()
    calls: list[bool] = []
    st_cls = _make_stub_model_cls(lambda: calls.append(True))

    cases = (
        ("model_root", other_root, "EG2_MODEL_BUNDLE_ROOT_MISMATCH"),
        ("weights_sha256", "0" * 64, "EG2_MODEL_BUNDLE_WEIGHTS_MISMATCH"),
        ("processor_digest", "0" * 64, "EG2_MODEL_BUNDLE_PROCESSOR_MISMATCH"),
        ("artifact_inventory_sha256", "0" * 64, "EG2_MODEL_BUNDLE_INVENTORY_MISMATCH"),
    )
    for field_name, bad_value, expected_error in cases:
        request = _base_p13_request(bundle, st_cls)
        request[field_name] = bad_value
        with pytest.raises(ValueError, match=expected_error):
            load_controlled_local_eg2_runtime(**request)
    assert calls == []


def test_verifier_rejects_symlink_ancestors_root_intermediate_and_leaf(tmp_path: Path):
    real_parent = tmp_path / "real_parent"
    real_model = real_parent / "model"
    _make_synthetic_bundle(real_model)

    sym_parent = tmp_path / "sym_parent"
    sym_parent.symlink_to(real_parent)
    with pytest.raises(ValueError, match="EG2_MODEL_ROOT_INVALID:SYMLINK"):
        verify_eg2_model_bundle(sym_parent / "model", _allow_unpinned_digests_for_test=True)

    sym_root = tmp_path / "sym_root"
    sym_root.symlink_to(real_model)
    with pytest.raises(ValueError, match="EG2_MODEL_ROOT_INVALID:SYMLINK"):
        verify_eg2_model_bundle(sym_root, _allow_unpinned_digests_for_test=True)

    with pytest.raises(ValueError, match="EG2_MODEL_ROOT_INVALID:PARENT_TRAVERSAL"):
        verify_eg2_model_bundle(real_model / ".." / "model", _allow_unpinned_digests_for_test=True)

    # Symlinked intermediate directory inside model_root.
    real_pooling = tmp_path / "external_pooling"
    real_pooling.mkdir()
    (real_pooling / "config.json").write_bytes(b"pooling")
    pooling_dir = real_model / "1_Pooling"
    (pooling_dir / "config.json").unlink()
    pooling_dir.rmdir()
    pooling_dir.symlink_to(real_pooling)
    with pytest.raises(ValueError, match="EG2_ARTIFACT_INVALID:1_Pooling/config.json:SYMLINK"):
        verify_eg2_model_bundle(real_model, _allow_unpinned_digests_for_test=True)

    # Restore 1_Pooling and test symlinked leaf artifact.
    pooling_dir.unlink()
    pooling_dir.mkdir()
    (pooling_dir / "config.json").write_bytes(b"pooling")
    external_weights = tmp_path / "external_weights.safetensors"
    external_weights.write_bytes(b"weights")
    weights_path = real_model / "model.safetensors"
    weights_path.unlink()
    weights_path.symlink_to(external_weights)
    with pytest.raises(ValueError, match="EG2_ARTIFACT_INVALID:model.safetensors:SYMLINK"):
        verify_eg2_model_bundle(real_model, _allow_unpinned_digests_for_test=True)


def test_verifier_rejects_non_regular_files_without_blocking(tmp_path: Path):
    model_root = tmp_path / "model"
    _make_synthetic_bundle(model_root)

    config_path = model_root / "config.json"
    config_path.unlink()
    os.mkfifo(config_path)
    with pytest.raises(ValueError, match="NON_REGULAR_FILE"):
        verify_eg2_model_bundle(model_root, _allow_unpinned_digests_for_test=True)

    config_path.unlink()
    config_path.mkdir()
    with pytest.raises(ValueError, match="NON_REGULAR_FILE"):
        verify_eg2_model_bundle(model_root, _allow_unpinned_digests_for_test=True)


def test_direct_modality_disk_config_reads_reject_symlinks(tmp_path: Path):
    model_root = tmp_path / "model"
    bundle, tokenizer_sha = _make_synthetic_bundle(model_root)
    effective_sha = hashlib.sha256(
        json.dumps({"text": {"enabled": True}}, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    ).hexdigest()
    identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2",
        representation_version=2,
        model_revision=eg2_model_loader.PINNED_EG2_MODEL_REVISION,
        model_inventory_sha256=bundle.artifact_inventory_sha256,
        weights_sha256=bundle.weights_sha256,
        processor_identity="EmbeddingGemma2Processor",
        processor_digest=bundle.processor_digest,
        tokenizer_inventory_sha256=tokenizer_sha,
        effective_modality_config_sha256=effective_sha,
        runtime_lock_sha256="d" * 64,
        runtime_identity="synthetic-eg2-runtime",
        package_set_sha256="e" * 64,
        lexical_interpreter_sha256="f" * 64,
        encoder_contract_id="synthetic-eg2-direct-v2",
        encoder_implementation_sha256="1" * 64,
        prompt_name="Retrieval-query",
        prompt_task="search result",
        prompt_text="task: search result | query: ",
        route_contract_id="synthetic-route-v2",
        preprocessing_policy_id="synthetic-preprocessing-v2",
        capability_kind="POINT",
    )
    _verify_direct_modality_disk_configs(bundle.model_root, identity)

    external_tok = tmp_path / "external_tokenizer.json"
    external_tok.write_bytes((model_root / "tokenizer.json").read_bytes())
    (model_root / "tokenizer.json").unlink()
    (model_root / "tokenizer.json").symlink_to(external_tok)
    with pytest.raises(ValueError, match="EG2_DIRECT_MODALITY_TOKENIZER_INVALID:SYMLINK"):
        _verify_direct_modality_disk_configs(bundle.model_root, identity)


def test_postload_reverification_catches_mid_load_inode_digest_and_symlink_tampering(tmp_path: Path):
    # 1. Atomic inode replacement with identical bytes during SentenceTransformer construction.
    model_a = tmp_path / "model-inode"
    bundle_a, _ = _make_synthetic_bundle(model_a)

    def swap_inode_same_bytes() -> None:
        target = model_a / "model.safetensors"
        replacement = tmp_path / "replacement-weights"
        replacement.write_bytes(target.read_bytes())
        os.replace(replacement, target)

    with pytest.raises(ValueError, match="EG2_POSTLOAD_ARTIFACT_STAT_CHANGED:model.safetensors"):
        load_controlled_local_eg2_runtime(
            **_base_p13_request(bundle_a, _make_stub_model_cls(swap_inode_same_bytes)),
        )

    # 2. Same-inode, same-size, same-mtime digest tampering during SentenceTransformer construction.
    model_b = tmp_path / "model-digest"
    bundle_b, _ = _make_synthetic_bundle(model_b)

    def tamper_in_place_preserving_stat() -> None:
        target = model_b / "config.json"
        original_stat = os.stat(target)
        original_bytes = target.read_bytes()
        tampered = bytes([original_bytes[0] ^ 0xFF]) + original_bytes[1:]
        assert len(tampered) == len(original_bytes)
        with open(target, "r+b") as handle:
            handle.write(tampered)
            handle.flush()
        os.utime(target, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))

    with pytest.raises(ValueError, match="EG2_POSTLOAD_ARTIFACT_DIGEST_CHANGED:config.json"):
        load_controlled_local_eg2_runtime(
            **_base_p13_request(bundle_b, _make_stub_model_cls(tamper_in_place_preserving_stat)),
        )

    # 3. Mid-load symlink swap during SentenceTransformer construction.
    model_c = tmp_path / "model-symlink"
    bundle_c, _ = _make_synthetic_bundle(model_c)

    def swap_to_symlink() -> None:
        target = model_c / "model.safetensors"
        external = tmp_path / "external-copy"
        external.write_bytes(target.read_bytes())
        target.unlink()
        target.symlink_to(external)

    with pytest.raises(ValueError, match="EG2_POSTLOAD_ARTIFACT_INVALID:model.safetensors:SYMLINK"):
        load_controlled_local_eg2_runtime(
            **_base_p13_request(bundle_c, _make_stub_model_cls(swap_to_symlink)),
        )


def test_valid_sealed_bundle_loads_and_rechecks_successfully(tmp_path: Path):
    bundle, _ = _make_synthetic_bundle(tmp_path / "model-ok")
    point_rt, video_rt = load_controlled_local_eg2_runtime(
        **_base_p13_request(bundle, _make_stub_model_cls()),
    )
    assert point_rt.profile.weights_sha256 == bundle.weights_sha256
    assert video_rt.profile.processor_digest == bundle.processor_digest
    assert point_rt.profile.artifact_inventory_sha256 == bundle.artifact_inventory_sha256
