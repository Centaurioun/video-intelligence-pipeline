from __future__ import annotations

import hashlib
import json

import pytest


def _record():
    return {
        "schema_id": "vip07.eg2-candidate-precall-binding.v3",
        "task_id": "VIP07-R223-QUALIFICATION-PREDICATE-AND-EVIDENCE-CLOSURE",
        "campaign_id": "vip07-r223-eg2-shared-retrieval-007",
        "operational_scope": "SYNTHETIC_ONLY",
        "resource_ceilings": {
            "max_model_loads": 1,
            "max_encoded_inputs": 16,
            "max_wall_clock_seconds": 60,
            "max_rss_bytes": 6 * 1024**3,
            "max_mps_driver_bytes": 8 * 1024**3,
            "max_temp_bytes": 64 * 1024**2,
        },
        "source_commit": "a" * 40,
        "source_tree": "b" * 40,
        "source_implementation_digests": {
            "local_semantic": "c" * 64, "model_loader": "d" * 64,
            "qualification": "e" * 64, "observer": "f" * 64,
        },
        "model_revision": "f9972ac22e696a105c482202646979e33e4b5a1e",
        "model_inventory_sha256": "2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50",
        "weights_sha256": "197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79",
        "processor_digest": "168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c",
        "tokenizer_inventory_sha256": "2" * 64,
        "runtime_lock_sha256": "f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b",
        "package_set_sha256": "84e2c0f6bc42133e2b567925e989ba1771f17541f4636871a2a89fb9b220885b",
        "lexical_interpreter": "/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000/bin/python",
        "lexical_interpreter_sha256": "747ca8797fea0949368e9e39d0f75b1eeadbae6c24edadda792ae22299e47a01",
        "runtime_identity": "eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b",
        "environment_prefix": "/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000",
        "model_root": "/Users/yusuf/VIP-Workspace/runtime/models/embeddinggemma-2/f9972ac22e696a105c482202646979e33e4b5a1e/safetensors",
        "python_version": "3.13.18", "platform": "darwin-arm64",
        "device": "mps", "weight_dtype": "bfloat16",
        "effective_modality_config_sha256": "6" * 64,
        "point_profile_id": "vip07-real-eg2-point-direct-modality-v2",
        "point_profile_fingerprint": "7" * 64,
        "video_profile_id": "vip07-real-eg2-video-direct-modality-v2",
        "video_profile_fingerprint": "8" * 64,
        "point_space_id": "9" * 64,
        "point_generation_id": "a" * 64,
        "point_revision_id": "revision-point-005",
        "point_config_sha256": "b" * 64,
        "video_space_id": "c" * 64,
        "video_generation_id": "d" * 64,
        "video_revision_id": "123e4567-e89b-42d3-a456-426614174000",
        "video_config_sha256": "e" * 64,
        "fixture_inventory_sha256": "f" * 64,
        "expected_coverage_sha256": "0" * 64,
        "command": ["/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000/bin/python", "-m", "vip_fvs.eg2_qualification",
                    "--representation-version", "direct-modality-v2",
                    "--precall-binding", "/Users/yusuf/VIP-Workspace/evidence/vip07_r223_shared_retrieval/attempt-007-precall-binding.json",
                    "--execution-release", "/Users/yusuf/VIP-Workspace/evidence/vip07_r223_shared_retrieval/attempt-007-preflight-release.json",
                    "--execution-mode", "preflight-only"],
        "output_root": "/Users/yusuf/VIP-Workspace/evidence/vip07_r223_shared_retrieval/attempt-007",
        "attempt_id": "attempt-007",
    }


def _canonical_digest(record):
    data = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    return hashlib.sha256(data).hexdigest()


def test_precall_binding_canonical_digest_is_stable_and_closed():
    from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding

    first = EG2CandidatePrecallBinding.from_mapping(_record())
    second = EG2CandidatePrecallBinding.from_mapping(json.loads(json.dumps(_record())))
    assert first.sha256 == second.sha256 == _canonical_digest(_record())


def test_historical_r221_binding_identity_remains_readable():
    from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding, validate_trusted_precall_binding

    record = _record()
    record.update({
        "task_id": "VIP07-R221-OBSERVER-AND-EXECUTION-CONTROL-REMEDIATION",
        "campaign_id": "vip07-r221-eg2-shared-retrieval-006",
        "attempt_id": "attempt-006",
        "output_root": "/Users/yusuf/VIP-Workspace/evidence/vip07_r221_shared_retrieval/attempt-006",
    })
    record["command"][record["command"].index("--precall-binding") + 1] = "/Users/yusuf/VIP-Workspace/evidence/vip07_r221_shared_retrieval/attempt-006-precall-binding.json"
    record["command"][record["command"].index("--execution-release") + 1] = "/Users/yusuf/VIP-Workspace/evidence/vip07_r221_shared_retrieval/attempt-006-preflight-release.json"
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    assert binding.canonical_record() == record
    with pytest.raises(ValueError, match="EG2_PRECALL_BINDING_RETIRED"):
        validate_trusted_precall_binding(
            binding, expected_digest=binding.sha256, expected_values={"campaign_id": binding.campaign_id},
        )


def test_execution_mode_is_bound_across_command_and_release():
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding,
        validate_mode_bound_release,
    )

    preflight_binding = EG2CandidatePrecallBinding.from_mapping(_record())
    with pytest.raises(ValueError, match="EG2_EXECUTION_MODE_BINDING_MISMATCH"):
        validate_mode_bound_release(
            preflight_binding, requested_mode="actual-qualification",
            release_mode="actual-qualification",
        )

    actual_record = _record()
    mode_index = actual_record["command"].index("preflight-only")
    actual_record["command"][mode_index] = "actual-qualification"
    actual_binding = EG2CandidatePrecallBinding.from_mapping(actual_record)
    validate_mode_bound_release(
        actual_binding, requested_mode="actual-qualification",
        release_mode="actual-qualification",
    )


@pytest.mark.parametrize("mutation", ["unknown-key", "bad-digest", "missing-key", "profile-swap", "source-digest-set"])
def test_precall_binding_rejects_malformed_or_unrecognized_identity(mutation):
    from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding

    record = _record()
    if mutation == "unknown-key":
        record["ambient_override"] = "unexpected"
    elif mutation == "bad-digest":
        record["processor_digest"] = "not-a-digest"
    elif mutation == "missing-key":
        del record["video_generation_id"]
    elif mutation == "source-digest-set":
        del record["source_implementation_digests"]["observer"]
    else:
        record["point_profile_id"], record["video_profile_id"] = (
            record["video_profile_id"], record["point_profile_id"]
        )
    with pytest.raises(ValueError, match="EG2_PRECALL_BINDING_INVALID"):
        EG2CandidatePrecallBinding.from_mapping(record)


@pytest.mark.parametrize("field", ["source_commit", "runtime_lock_sha256", "processor_digest", "tokenizer_inventory_sha256", "point_generation_id", "video_generation_id"])
def test_precall_binding_mismatch_refuses_before_loader(field):
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding,
        validate_trusted_precall_binding,
    )

    record = _record()
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    observed = {field: "9" * (40 if field == "source_commit" else 64)}
    loader_calls = []
    with pytest.raises(ValueError, match="EG2_PRECALL_BINDING_MISMATCH"):
        validate_trusted_precall_binding(
            binding,
            expected_digest=binding.sha256,
            expected_values=observed,
            before_load=lambda: loader_calls.append(True),
        )
    assert loader_calls == []


def test_precall_binding_requires_independently_supplied_expected_digest():
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding,
        validate_trusted_precall_binding,
    )

    binding = EG2CandidatePrecallBinding.from_mapping(_record())
    with pytest.raises(ValueError, match="EG2_PRECALL_BINDING_DIGEST_MISMATCH"):
        validate_trusted_precall_binding(
            binding,
            expected_digest="0" * 64,
            expected_values={"campaign_id": binding.campaign_id},
        )


def test_precall_binding_json_rejects_duplicate_keys():
    from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding

    with pytest.raises(ValueError, match="DUPLICATE_KEY"):
        EG2CandidatePrecallBinding.from_json('{"schema_id":"a","schema_id":"b"}')


def test_precall_binding_file_refuses_symlink(tmp_path):
    from vip_fvs.eg2_candidate_identity import load_trusted_precall_binding

    target = tmp_path / "binding.json"
    target.write_text("{}", encoding="utf-8")
    link = tmp_path / "binding-link.json"
    link.symlink_to(target)
    with pytest.raises(ValueError, match="EG2_PRECALL_BINDING_PATH_INVALID"):
        load_trusted_precall_binding(link, expected_digest="0" * 64)


def test_direct_modality_factory_shares_one_physical_model_after_exact_binding(tmp_path):
    from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding
    from vip_fvs.eg2_model_loader import (
        _build_direct_modality_eg2_profiles,
        load_controlled_local_eg2_runtime,
    )
    from vip_fvs.local_semantic import DirectModalityEG2Identity

    modality = {"text": {"enabled": True}, "message": {"enabled": True}}
    prompt = "task: search result | query: "
    (tmp_path / "sentence_bert_config.json").write_text(json.dumps({"modality_config": modality}))
    (tmp_path / "config_sentence_transformers.json").write_text(
        json.dumps({"prompts": {"Retrieval-query": prompt}})
    )
    tokenizer_file = tmp_path / "tokenizer.json"
    tokenizer_file.write_bytes(b"pinned synthetic tokenizer fixture")
    tokenizer_rows = [{"path": "tokenizer.json", "sha256": hashlib.sha256(tokenizer_file.read_bytes()).hexdigest()}]
    tokenizer_sha = hashlib.sha256(json.dumps(tokenizer_rows, sort_keys=True, separators=(",", ":"),
                                               ensure_ascii=True).encode()).hexdigest()
    effective_sha = hashlib.sha256(json.dumps({"text": modality["text"]}, sort_keys=True,
                                  separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
    record = _record()
    record["tokenizer_inventory_sha256"] = tokenizer_sha
    record["effective_modality_config_sha256"] = effective_sha
    identity = DirectModalityEG2Identity(
        record["point_profile_id"], 2, record["model_revision"],
        record["model_inventory_sha256"], record["weights_sha256"], "EmbeddingGemma2Processor",
        record["processor_digest"], tokenizer_sha, effective_sha,
        record["runtime_lock_sha256"], record["runtime_identity"], record["package_set_sha256"],
        record["lexical_interpreter_sha256"], "point-contract", "d" * 64,
        "Retrieval-query", "search result", prompt, "route-v2", "preprocess-v2", "POINT",
    )
    profiles = _build_direct_modality_eg2_profiles(identity)
    record["point_profile_fingerprint"] = profiles[0].profile_fingerprint
    record["video_profile_fingerprint"] = profiles[1].profile_fingerprint
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    loads = []

    class Processor:
        def __call__(self, **_kwargs):
            return {"input_ids": []}

    class Module:
        def __init__(self):
            self.modality_config = dict(modality)
            self.processor = Processor()
            self.auto_model = object()

    class SentenceTransformer:
        def __init__(self, *_args, **_kwargs):
            loads.append(True)
            self.module = Module()

        def __getitem__(self, index):
            assert index == 0
            return self.module

    class Torch:
        bfloat16 = object()

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    result = load_controlled_local_eg2_runtime(
        model_root=tmp_path, model_revision=record["model_revision"],
        weights_sha256=record["weights_sha256"], processor_digest=record["processor_digest"],
        processor_observations_out=[], artifact_inventory_sha256=record["model_inventory_sha256"],
        representation_version="direct-modality-v2", direct_modality_identity=identity,
        expected_profile_fingerprints=tuple(p.profile_fingerprint for p in profiles),
        precall_binding=binding, expected_binding_digest=binding.sha256,
        expected_binding_values={
            "model_revision": record["model_revision"],
            "weights_sha256": record["weights_sha256"],
            "processor_digest": record["processor_digest"],
            "model_inventory_sha256": record["model_inventory_sha256"],
        },
        _sentence_transformer_cls=SentenceTransformer, _torch_module=Torch(),
        _offline_override_for_test=True, model_entry_observations_out=[],
    )

    assert len(loads) == 1
    assert result[0].profile.profile_id == "vip07-real-eg2-point-direct-modality-v2"
    assert result[1].profile.profile_id == "vip07-real-eg2-video-direct-modality-v2"
    assert result[0].profile.profile_fingerprint != result[1].profile.profile_fingerprint
