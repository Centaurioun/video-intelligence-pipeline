from __future__ import annotations

import ast
from dataclasses import replace
import hashlib
import json
from pathlib import Path

import pytest

from vip_fvs.eg2_candidate_identity import (
    B12_SYNTHETIC_QUALIFICATION_BINDING_SCHEMA,
    B12SyntheticQualificationPrecallBinding,
    _B12_SYNTHETIC_QUALIFICATION_WORKLOAD_ID,
    _verify_b12_authority_binding_file,
    b12_synthetic_qualification_loader_scope,
    consume_b12_synthetic_qualification_claim,
    validate_b12_synthetic_qualification_claim_ready,
)
from vip_fvs.eg2_model_loader import (
    _build_direct_modality_eg2_profiles,
    load_controlled_local_eg2_runtime,
)
from vip_fvs.eg2_qualification import (
    _load_trusted_b12_qualification_binding,
    _validate_candidate_bound_b12_harness,
    _verify_candidate_source_implementation_digests,
)
from vip_fvs.local_semantic import DirectModalityEG2Identity


def _find_named_calls(root: ast.AST, func_name: str) -> list[ast.Call]:
    return [
        node for node in ast.walk(root)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == func_name
    ]


def _call_keywords(call: ast.Call) -> dict[str, ast.expr]:
    return {item.arg: item.value for item in call.keywords if item.arg is not None}


def _find_with_scopes(root: ast.AST, context_func_name: str) -> list[ast.With]:
    scopes = []
    for node in ast.walk(root):
        if isinstance(node, ast.With) and any(
            isinstance(item.context_expr, ast.Call)
            and isinstance(item.context_expr.func, ast.Name)
            and item.context_expr.func.id == context_func_name
            for item in node.items
        ):
            scopes.append(node)
    return scopes


def _b12_binding_and_authority(tmp_path: Path, **overrides):
    defaults = {
        "harness_sha256": "4" * 64,
        "model_revision": "model-revision",
        "weights_sha256": "1" * 64,
        "processor_digest": "2" * 64,
        "model_inventory_sha256": "3" * 64,
        "point_profile_fingerprint": "5" * 64,
        "video_profile_fingerprint": "6" * 64,
    }
    defaults.update(overrides)
    authority = {
        "release_id": "test-release",
        "attempt_id": "test-attempt",
        "model_revision": defaults["model_revision"],
        "weights_sha256": defaults["weights_sha256"],
        "processor_digest": defaults["processor_digest"],
        "model_inventory_sha256": defaults["model_inventory_sha256"],
    }
    authority_raw = json.dumps(authority, sort_keys=True, separators=(",", ":")).encode()
    authority_sha256 = hashlib.sha256(authority_raw).hexdigest()
    authority_path = tmp_path / "authority.json"
    authority_path.write_bytes(authority_raw)
    marker_path = tmp_path / "attempt.marker"
    binding = B12SyntheticQualificationPrecallBinding(
        schema_id=B12_SYNTHETIC_QUALIFICATION_BINDING_SCHEMA,
        release_id="test-release",
        attempt_id="test-attempt",
        authority_binding_sha256=authority_sha256,
        harness_sha256=defaults["harness_sha256"],
        model_revision=defaults["model_revision"],
        weights_sha256=defaults["weights_sha256"],
        processor_digest=defaults["processor_digest"],
        model_inventory_sha256=defaults["model_inventory_sha256"],
        representation_version="direct-modality-v2",
        point_profile_fingerprint=defaults["point_profile_fingerprint"],
        video_profile_fingerprint=defaults["video_profile_fingerprint"],
        workload_id=_B12_SYNTHETIC_QUALIFICATION_WORKLOAD_ID,
        real_media=False,
        persistent_index=False,
        network_egress=False,
        containment_profile_sha256="7" * 64,
        max_rss_bytes=6 * 1024**3,
        max_mps_bytes=8 * 1024**3,
        max_scratch_bytes=64 * 1024**2,
        deadline_seconds=60,
        attempt_marker_path=str(marker_path),
    )
    expected_runtime = {
        "expected_model_revision": binding.model_revision,
        "expected_weights_sha256": binding.weights_sha256,
        "expected_processor_digest": binding.processor_digest,
        "expected_inventory_sha256": binding.model_inventory_sha256,
        "expected_point_fingerprint": binding.point_profile_fingerprint,
        "expected_video_fingerprint": binding.video_profile_fingerprint,
    }
    return binding, authority_path, authority_sha256, expected_runtime


def _direct_modality_loader_fixture(tmp_path: Path):
    modality = {"text": {"enabled": True}, "message": {"enabled": True}}
    prompt = "task: search result | query: "
    (tmp_path / "sentence_bert_config.json").write_text(
        json.dumps({"modality_config": modality}), encoding="utf-8",
    )
    (tmp_path / "config_sentence_transformers.json").write_text(
        json.dumps({"prompts": {"Retrieval-query": prompt}}), encoding="utf-8",
    )
    tokenizer = tmp_path / "tokenizer.json"
    tokenizer.write_bytes(b"generated tokenizer fixture")
    tokenizer_rows = [{"path": "tokenizer.json", "sha256": hashlib.sha256(tokenizer.read_bytes()).hexdigest()}]
    tokenizer_sha256 = hashlib.sha256(json.dumps(
        tokenizer_rows, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode()).hexdigest()
    effective_sha256 = hashlib.sha256(json.dumps(
        {"text": modality["text"]}, sort_keys=True, separators=(",", ":"),
        ensure_ascii=True, allow_nan=False,
    ).encode()).hexdigest()
    identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2",
        representation_version=2,
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        model_inventory_sha256="a" * 64,
        weights_sha256="b" * 64,
        processor_identity="EmbeddingGemma2Processor",
        processor_digest="c" * 64,
        tokenizer_inventory_sha256=tokenizer_sha256,
        effective_modality_config_sha256=effective_sha256,
        runtime_lock_sha256="d" * 64,
        runtime_identity="synthetic-eg2-runtime",
        package_set_sha256="e" * 64,
        lexical_interpreter_sha256="f" * 64,
        encoder_contract_id="synthetic-eg2-direct-v2",
        encoder_implementation_sha256="1" * 64,
        prompt_name="Retrieval-query",
        prompt_task="search result",
        prompt_text=prompt,
        route_contract_id="synthetic-route-v2",
        preprocessing_policy_id="synthetic-preprocessing-v2",
        capability_kind="POINT",
    )
    profiles = _build_direct_modality_eg2_profiles(identity)
    return modality, identity, profiles


def _direct_modality_bound_fixture(tmp_path: Path, monkeypatch):
    from _eg2_synthetic_fixture import bind_synthetic_eg2_identity

    modality, identity, _profiles = _direct_modality_loader_fixture(tmp_path)
    identity, profiles = bind_synthetic_eg2_identity(tmp_path, identity, monkeypatch)
    return modality, identity, profiles


class _TorchStub:
    bfloat16 = object()


def _make_stub_transformer(modality, binding, constructor_entries):
    class Module:
        def __init__(self):
            self.modality_config = dict(modality)
            self.processor = object()
            self.auto_model = object()

    class SentenceTransformerStub:
        def __init__(self, *_args, **_kwargs):
            assert Path(binding.attempt_marker_path).is_file()
            constructor_entries.append(True)
            self.module = Module()

        def __getitem__(self, index):
            assert index == 0
            return self.module

    return SentenceTransformerStub


def _call_direct_modality_loader(
    model_root: Path,
    fixture_bundle: tuple,
    stub_cls,
    **overrides,
):
    identity, profiles, binding = fixture_bundle
    observations = overrides.get("observations")
    return load_controlled_local_eg2_runtime(
        model_root=model_root,
        model_revision=overrides.get("model_revision") or identity.model_revision,
        weights_sha256=identity.weights_sha256,
        processor_digest=identity.processor_digest,
        processor_observations_out=[],
        artifact_inventory_sha256=identity.model_inventory_sha256,
        representation_version="direct-modality-v2",
        direct_modality_identity=identity,
        expected_profile_fingerprints=tuple(profile.profile_fingerprint for profile in profiles),
        b12_qualification_binding=binding,
        model_entry_observations_out=[] if observations is None else observations,
        _sentence_transformer_cls=stub_cls,
        _torch_module=_TorchStub(),
        _offline_override_for_test=True,
    )


def test_artifact_io_sources_are_bound_for_qualification_build_and_search():
    from vip_fvs._implementation_sources import BUILD_MODULES, QUALIFICATION, READ_MODULES
    from vip_fvs.ordinary_v2_build import _REQUIRED_BUILD_IMPLEMENTATIONS
    from vip_fvs.personal_local_search import _QUERY_IMPLEMENTATION_MODULES
    from vip_fvs.personal_local_video import _PERSONAL_LOCAL_IMPLEMENTATION_PATHS

    helpers = {"src/vip_fvs/_eg2_artifact_io.py", "src/vip_fvs/_preview_auth_io.py"}
    for sources in (QUALIFICATION, BUILD_MODULES, READ_MODULES, _REQUIRED_BUILD_IMPLEMENTATIONS,
                    _QUERY_IMPLEMENTATION_MODULES, _PERSONAL_LOCAL_IMPLEMENTATION_PATHS):
        assert helpers.issubset(sources)
    assert len(BUILD_MODULES) == len(set(BUILD_MODULES))


def test_candidate_source_digest_binding_accepts_exact_bytes_and_rejects_mutation(tmp_path: Path):
    paths = {
        "local_semantic": "src/vip_fvs/local_semantic.py",
        "model_loader": "src/vip_fvs/eg2_model_loader.py",
        "qualification": "src/vip_fvs/eg2_qualification.py",
        "observer": "scripts/vip-eg2-direct-modality-qualification.py",
    }
    expected = {}
    for name, relative in paths.items():
        source = tmp_path / relative
        source.parent.mkdir(parents=True, exist_ok=True)
        data = f"fixture:{name}\n".encode()
        source.write_bytes(data)
        expected[name] = hashlib.sha256(data).hexdigest()

    from vip_fvs._implementation_sources import INVENTORY, QUALIFICATION

    rows = [(paths["qualification"], expected["qualification"])]
    for relative in (INVENTORY, *QUALIFICATION):
        data = relative.encode()
        (tmp_path / relative).write_bytes(data)
        rows.append((relative, hashlib.sha256(data).hexdigest()))
    payload = json.dumps(rows, separators=(",", ":")).encode("ascii")
    expected["qualification"] = hashlib.sha256(b"vip:eg2-qualification:v2\0" + payload).hexdigest()
    observed = _verify_candidate_source_implementation_digests(tmp_path, expected)
    assert observed == expected

    for relative in QUALIFICATION:
        helper = tmp_path / relative
        helper.write_bytes(b"changed helper")
        with pytest.raises(ValueError, match="EG2_CANDIDATE_IMPLEMENTATION_DIGEST_MISMATCH"):
            _verify_candidate_source_implementation_digests(tmp_path, expected)
        helper.write_bytes(relative.encode())

    observer = tmp_path / paths["observer"]
    observer.write_bytes(b"changed observer\n")
    with pytest.raises(ValueError, match="EG2_CANDIDATE_IMPLEMENTATION_DIGEST_MISMATCH"):
        _verify_candidate_source_implementation_digests(tmp_path, expected)
    observer.unlink()
    with pytest.raises(ValueError, match="EG2_CANDIDATE_IMPLEMENTATION_UNAVAILABLE"):
        _verify_candidate_source_implementation_digests(tmp_path, expected)


def test_actual_direct_modality_path_passes_b12_claim_to_exclusive_loader_boundary():
    source = Path(__file__).resolve().parents[3] / "src/vip_fvs/eg2_qualification.py"
    module = ast.parse(source.read_text(encoding="utf-8"))
    direct_attempt = next(
        node for node in module.body
        if isinstance(node, ast.FunctionDef) and node.name == "_run_direct_modality_attempt"
    )
    loader_calls = _find_named_calls(direct_attempt, "load_controlled_local_eg2_runtime")
    assert len(loader_calls) == 1
    loader_keywords = _call_keywords(loader_calls[0])
    assert "precall_binding" not in loader_keywords
    assert isinstance(loader_keywords.get("b12_qualification_binding"), ast.Name)
    assert loader_keywords["b12_qualification_binding"].id == "b12_binding"
    assert _find_named_calls(direct_attempt, "_load_trusted_b12_qualification_binding")
    assert _find_named_calls(direct_attempt, "_validate_candidate_bound_b12_harness")

    qualification_calls = _find_named_calls(direct_attempt, "run_bounded_eg2_qualification")
    assert len(qualification_calls) == 1
    qualification_keywords = _call_keywords(qualification_calls[0])
    assert isinstance(qualification_keywords.get("precall_binding"), ast.Name)
    assert qualification_keywords["precall_binding"].id == "binding"

    claim_scopes = _find_with_scopes(direct_attempt, "b12_synthetic_qualification_loader_scope")
    assert len(claim_scopes) == 1
    assert qualification_calls[0] in list(ast.walk(claim_scopes[0]))


def test_b12_harness_binding_matches_exact_candidate_observer_bytes(tmp_path: Path):
    observer = Path(__file__).resolve().parents[3] / "scripts/vip-eg2-direct-modality-qualification.py"
    observer_sha256 = hashlib.sha256(observer.read_bytes()).hexdigest()
    binding, _authority_path, _authority_sha256, _runtime = _b12_binding_and_authority(
        tmp_path,
        harness_sha256=observer_sha256,
    )

    _validate_candidate_bound_b12_harness(binding, observer_sha256)
    with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_HARNESS_MISMATCH"):
        _validate_candidate_bound_b12_harness(binding, "f" * 64)


def test_b12_binding_file_requires_independently_pinned_digest(tmp_path: Path):
    binding, _authority_path, _authority_sha256, _runtime = _b12_binding_and_authority(tmp_path)
    binding_path = tmp_path / "b12-binding.json"
    binding_path.write_text(
        json.dumps(binding.canonical_record(), sort_keys=True, separators=(",", ":")),
        encoding="utf-8",
    )

    assert _load_trusted_b12_qualification_binding(binding_path, binding.sha256) == binding
    with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_BINDING_DIGEST_MISMATCH"):
        _load_trusted_b12_qualification_binding(binding_path, "f" * 64)


def test_b12_one_shot_authority_is_consumed_once_and_refuses_restart_replay(tmp_path: Path):
    binding, authority_path, authority_sha256, runtime = _b12_binding_and_authority(tmp_path)

    with b12_synthetic_qualification_loader_scope(
        binding=binding,
        authority_binding_path=authority_path,
        expected_trusted_binding_sha256=authority_sha256,
        release_payload={"release_id": binding.release_id, "attempt_id": binding.attempt_id},
    ):
        assert validate_b12_synthetic_qualification_claim_ready(binding, **runtime) is binding
        assert consume_b12_synthetic_qualification_claim(binding, **runtime) is binding
        assert json.loads(Path(binding.attempt_marker_path).read_text()) == {
            "schema_id": "vip07.b12-synthetic-qualification-claim.v1",
            "release_id": binding.release_id,
            "attempt_id": binding.attempt_id,
            "authority_binding_sha256": binding.authority_binding_sha256,
            "binding_sha256": binding.sha256,
        }
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_ALREADY_CLAIMED"):
            consume_b12_synthetic_qualification_claim(binding, **runtime)

    with b12_synthetic_qualification_loader_scope(
        binding=binding,
        authority_binding_path=authority_path,
        expected_trusted_binding_sha256=authority_sha256,
    ):
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_ATTEMPT_ALREADY_CLAIMED"):
            validate_b12_synthetic_qualification_claim_ready(binding, **runtime)


def test_b12_authority_mismatch_fails_closed_before_claim_marker(tmp_path: Path):
    binding, authority_path, authority_sha256, runtime = _b12_binding_and_authority(tmp_path)
    with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_RELEASE_MISMATCH"):
        with b12_synthetic_qualification_loader_scope(
            binding=binding,
            authority_binding_path=authority_path,
            expected_trusted_binding_sha256=authority_sha256,
            release_payload={"release_id": "different-release", "attempt_id": binding.attempt_id},
        ):
            validate_b12_synthetic_qualification_claim_ready(binding, **runtime)
    assert not Path(binding.attempt_marker_path).exists()


def test_direct_modality_loader_rechecks_additional_tokenizers_after_construction(monkeypatch, tmp_path):
    modality, identity, profiles = _direct_modality_bound_fixture(tmp_path, monkeypatch)
    binding, authority_path, authority_sha256, runtime = _b12_binding_and_authority(
        tmp_path,
        model_revision=identity.model_revision,
        weights_sha256=identity.weights_sha256,
        processor_digest=identity.processor_digest,
        model_inventory_sha256=identity.model_inventory_sha256,
        point_profile_fingerprint=profiles[0].profile_fingerprint,
        video_profile_fingerprint=profiles[1].profile_fingerprint,
    )
    entries = []
    stub = _make_stub_transformer(modality, binding, entries)

    class ChangingTokenizer(stub):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            (tmp_path / "added_tokens.json").write_bytes(b"{}")

    with b12_synthetic_qualification_loader_scope(
        binding=binding, authority_binding_path=authority_path,
        expected_trusted_binding_sha256=authority_sha256,
    ):
        with pytest.raises(ValueError, match="EG2_DIRECT_MODALITY_TOKENIZER_DIGEST_MISMATCH"):
            _call_direct_modality_loader(tmp_path, (identity, profiles, binding), ChangingTokenizer)
        assert entries == [True]
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_ALREADY_CLAIMED"):
            validate_b12_synthetic_qualification_claim_ready(binding, **runtime)


def test_actual_direct_modality_loader_consumes_b12_claim_before_stub_constructor_and_refuses_replay(
    monkeypatch, tmp_path: Path,
):
    modality, identity, profiles = _direct_modality_bound_fixture(tmp_path, monkeypatch)
    observer = Path(__file__).resolve().parents[3] / "scripts/vip-eg2-direct-modality-qualification.py"
    observer_sha256 = hashlib.sha256(observer.read_bytes()).hexdigest()
    binding, authority_path, authority_sha256, _runtime = _b12_binding_and_authority(
        tmp_path,
        harness_sha256=observer_sha256,
        model_revision=identity.model_revision,
        weights_sha256=identity.weights_sha256,
        processor_digest=identity.processor_digest,
        model_inventory_sha256=identity.model_inventory_sha256,
        point_profile_fingerprint=profiles[0].profile_fingerprint,
        video_profile_fingerprint=profiles[1].profile_fingerprint,
    )
    _validate_candidate_bound_b12_harness(binding, observer_sha256)
    constructor_entries = []
    model_entry_observations = []
    stub_cls = _make_stub_transformer(modality, binding, constructor_entries)
    bundle = (identity, profiles, binding)

    with b12_synthetic_qualification_loader_scope(
        binding=binding,
        authority_binding_path=authority_path,
        expected_trusted_binding_sha256=authority_sha256,
    ):
        _call_direct_modality_loader(tmp_path, bundle, stub_cls, observations=model_entry_observations)
        assert constructor_entries == [True]
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_ALREADY_CLAIMED"):
            _call_direct_modality_loader(tmp_path, bundle, stub_cls, observations=model_entry_observations)
    assert constructor_entries == [True]
    assert model_entry_observations == []

    replay_root = tmp_path / "mismatch"
    replay_root.mkdir()
    mismatch_modality, mismatch_identity, mismatch_profiles = _direct_modality_loader_fixture(replay_root)
    (replay_root / "sentence_bert_config.json").write_text(
        json.dumps({"modality_config": mismatch_modality}), encoding="utf-8",
    )
    mismatch_binding, mismatch_authority_path, mismatch_authority_sha256, _ = _b12_binding_and_authority(
        replay_root,
        model_revision=mismatch_identity.model_revision,
        weights_sha256=mismatch_identity.weights_sha256,
        processor_digest=mismatch_identity.processor_digest,
        model_inventory_sha256=mismatch_identity.model_inventory_sha256,
        point_profile_fingerprint=mismatch_profiles[0].profile_fingerprint,
        video_profile_fingerprint=mismatch_profiles[1].profile_fingerprint,
    )
    mismatch_entries = []

    class MismatchSentenceTransformerStub:
        def __init__(self, *_args, **_kwargs):
            mismatch_entries.append(True)

    with b12_synthetic_qualification_loader_scope(
        binding=mismatch_binding,
        authority_binding_path=mismatch_authority_path,
        expected_trusted_binding_sha256=mismatch_authority_sha256,
    ):
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_RUNTIME_MISMATCH"):
            _call_direct_modality_loader(
                replay_root,
                (mismatch_identity, mismatch_profiles, mismatch_binding),
                MismatchSentenceTransformerStub,
                model_revision="wrong-candidate-model-revision",
            )
    assert mismatch_entries == []
    assert not Path(mismatch_binding.attempt_marker_path).exists()


@pytest.mark.parametrize("field,limit", [("max_rss_bytes", 6 << 30), ("max_mps_bytes", 8 << 30),
                                         ("max_scratch_bytes", 64 << 20), ("deadline_seconds", 60)])
def test_b12_refuses_limits_above_grant(tmp_path, field, limit):
    binding, *_ = _b12_binding_and_authority(tmp_path)
    with pytest.raises(ValueError, match=field.upper()):
        replace(binding, **{field: limit + 1})


def test_op06_requires_exact_resource_grant_and_authority(tmp_path):
    binding, authority, digest, _ = _b12_binding_and_authority(tmp_path)
    current = replace(binding, release_id="VIP-OP06-B12", attempt_id="attempt-001")
    with pytest.raises(ValueError, match="RESOURCE"):
        replace(current, deadline_seconds=5)
    payload = {**json.loads(authority.read_text()), "release_id": current.release_id,
               "attempt_id": current.attempt_id, "max_rss_bytes": 128}
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    authority.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    with pytest.raises(ValueError, match="FIELD_MISMATCH"):
        _verify_b12_authority_binding_file(
            binding=replace(current, authority_binding_sha256=digest),
            authority_binding_path=authority,
            expected_trusted_binding_sha256=digest,
        )
