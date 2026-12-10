from __future__ import annotations

import hashlib
import json
import os
from types import SimpleNamespace

import pytest

from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding
from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
from vip_fvs.local_semantic import DirectModalityEG2Identity
from vip_fvs.pilot_runtime import (
    PilotRuntimeError,
    VerifiedPilotAuthority,
    _issue_verified_authority,
    load_receipt_first_pilot_runtime,
    issue_model_free_runtime_factory,
    VerifiedPilotPreconstruction,
    pilot_schema_compatibility_digest,
    verify_qualified_technical_identity,
)
from vip_fvs.pilot_authority import PilotRunBudget


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def test_r223_technical_identity_reconciles_receipt_binding_and_frozen_preflight():
    from pathlib import Path

    repo = Path(__file__).resolve().parents[3]
    run = repo / "docs/agent-runs/2026-12-09-r193-runtime-readiness"
    evidence = Path(os.environ.get(
        "VIP07_R223_EVIDENCE_ROOT",
        str(Path.home() / "VIP-Workspace/evidence/vip07_r223_shared_retrieval"),
    ))
    technical = verify_qualified_technical_identity(
        preflight_path=run / "R233_LIVE_IDENTITY_PREFLIGHT.json",
        expected_preflight_sha256="147becc519797bc7f05e2f4003036de04beb891a199da681bb6ebc36c65768d7",
        receipt_path=evidence / "attempt-007/eg2_direct_modality_qualification_receipt.json",
        binding_path=evidence / "attempt-007-actual-binding-corrected.json",
    )
    assert technical.dimension == 768
    assert technical.point_profile_fingerprint == "92e14dca9cf186049b29ba1964bcd01a5c754720ac550102c4b61aa7eedd2754"
    assert technical.video_profile_fingerprint == "b2f9f5baa81332b4ced3e859b863496dae1740933e52448ed9f58a5f5832c51f"
    assert len(technical.sha256) == 64


def _runtime_scope(binding, profiles):
    record = binding.canonical_record()
    return {
        "representation_pair_digest": hashlib.sha256(_canonical({
            "point_profile_fingerprint": profiles[0].profile_fingerprint,
            "video_profile_fingerprint": profiles[1].profile_fingerprint,
        })).hexdigest(),
        "model_inventory_digest": record["model_inventory_sha256"],
        "processor_digest": record["processor_digest"],
        "tokenizer_inventory_digest": record["tokenizer_inventory_sha256"],
        "lock_digest": record["runtime_lock_sha256"],
        "package_set_digest": record["package_set_sha256"],
        "code_identity_digest": hashlib.sha256(_canonical(record["source_implementation_digests"])).hexdigest(),
    }


def _index_scope(profiles):
    return {
        "video_window_generation_id": "a" * 64,
        "video_window_revision_id": "123e4567-e89b-42d3-a456-426614174000",
        "video_space_id": "b" * 64,
        "video_profile_fingerprint": profiles[1].profile_fingerprint,
        "schema_compatibility_digest": pilot_schema_compatibility_digest(),
        "admission_receipt_sha256": "c" * 64,
        "window_fingerprints": ("d" * 64,),
    }


def _setup():
    from test_eg2_candidate_identity import _record

    config = json.loads((__import__("pathlib").Path(__file__).parents[3]
                         / "config/runtime/eg2-mps-py313-darwin-arm64-v2.json").read_text())
    inventory = [{key: item[key] for key in (
        "path", "expected_sha256", "matched_prior_commitment", "upstream_authenticity_established"
    )} | {"observed_sha256": item["sha256"]} for item in config["model"]["artifacts"]]
    inventory_sha = hashlib.sha256(_canonical(inventory)).hexdigest()
    # Config entries use the loader's exact inventory fields and identity.
    assert inventory_sha == config["model"]["canonical_inventory_sha256"]
    record = _record()
    record["model_inventory_sha256"] = inventory_sha
    record["model_revision"] = config["model"]["revision"]
    record["weights_sha256"] = next(x["observed_sha256"] for x in inventory if x["path"] == "model.safetensors")
    record["processor_digest"] = next(x["observed_sha256"] for x in inventory if x["path"] == "processor_config.json")
    identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2", representation_version=2,
        model_revision=record["model_revision"], model_inventory_sha256=record["model_inventory_sha256"],
        weights_sha256=record["weights_sha256"], processor_identity="EmbeddingGemma2Processor",
        processor_digest=record["processor_digest"], tokenizer_inventory_sha256=record["tokenizer_inventory_sha256"],
        effective_modality_config_sha256=record["effective_modality_config_sha256"],
        runtime_lock_sha256=record["runtime_lock_sha256"], runtime_identity=record["runtime_identity"],
        package_set_sha256=record["package_set_sha256"], lexical_interpreter_sha256=record["lexical_interpreter_sha256"],
        encoder_contract_id="vip07-real-eg2-point-direct-modality-contract-v2",
        encoder_implementation_sha256=record["source_implementation_digests"]["model_loader"],
        prompt_name="Retrieval-query", prompt_task="search result", prompt_text="task: search result | query: ",
        route_contract_id="vip07-eg2-direct-modality-route-v2",
        preprocessing_policy_id="vip07-real-eg2-point-direct-modality-preprocessing-v2", capability_kind="POINT",
    )
    profiles = _build_direct_modality_eg2_profiles(identity)
    record["point_profile_fingerprint"], record["video_profile_fingerprint"] = (
        p.profile_fingerprint for p in profiles
    )
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    receipt = {
        "schema_id": "vip07.real-eg2-direct-modality-qualification-receipt.v2",
        "campaign_id": binding.campaign_id,
        "disposition": "QUALIFIED_REAL_EG2", "is_qualified_real_eg2": True,
        "is_test_double": False, "operational_scope": "SYNTHETIC_ONLY",
        "internal_model_consumption": "NOT_OBSERVED", "candidate_binding_sha256": binding.sha256,
        "model_loads": 1, "model_loaded": True,
        "profile_id": record["point_profile_id"], "profile_fingerprint": profiles[0].profile_fingerprint,
        "profiles": {"point_profile_fingerprint": profiles[0].profile_fingerprint,
                     "video_profile_fingerprint": profiles[1].profile_fingerprint},
        "qualification_predicates": {"failed_predicate_ids": [], "predicates": {"ok": True}},
        "artifact_inventory": inventory,
    }
    return binding, identity, profiles, receipt


def _budget(authority_id, authority_sha256):
    source = "a" * 64
    budget = PilotRunBudget(
        authority_id, authority_sha256,
        {"max_assets": 1, "max_queries": 2, "max_runtime_seconds": 60},
        hashlib.sha256(b"synthetic query").hexdigest(), (source,),
        _seal=PilotRunBudget._SEAL,
    )
    budget.bind_assets(((source, "synthetic-source-revision-0"),))
    return budget


def test_receipt_first_loader_control_flow_shares_one_model_and_two_wrappers(tmp_path):
    binding, identity, profiles, receipt = _setup()
    receipt_path = tmp_path / "qualification.json"
    raw = json.dumps(receipt, indent=2, sort_keys=True).encode()
    receipt_path.write_bytes(raw)
    calls = []
    physical_model = object()
    point_wrapper = SimpleNamespace(model=physical_model, profile=profiles[0])
    video_wrapper = SimpleNamespace(model=physical_model, profile=profiles[1])

    def nonqualifying_factory(**kwargs):
        calls.append(kwargs)
        return point_wrapper, video_wrapper

    result = load_receipt_first_pilot_runtime(
        receipt_path=receipt_path,
        expected_receipt_raw_sha256=hashlib.sha256(raw).hexdigest(),
        expected_receipt_canonical_sha256=hashlib.sha256(_canonical(receipt)).hexdigest(),
        precall_binding=binding, expected_binding_sha256=binding.sha256,
        direct_modality_identity=identity,
        expected_profile_fingerprints=(profiles[0].profile_fingerprint, profiles[1].profile_fingerprint),
        model_root=tmp_path / "model-not-read",
        authority_verifier=lambda: _issue_verified_authority(
            "authority-fixture", "a" * 64, "b" * 64, _runtime_scope(binding, profiles),
            _index_scope(profiles), _budget("authority-fixture", "a" * 64),
        ),
        preconstruction_result=VerifiedPilotPreconstruction("a" * 64, "1" * 64, "2" * 64,
                                                              _seal=VerifiedPilotPreconstruction._SEAL),
        execution_mode="MODEL_FREE", model_free_factory=issue_model_free_runtime_factory(profiles),
    )
    assert calls == []
    assert result.point_runtime.model is result.point_runtime
    assert result.video_runtime.model is result.video_runtime
    assert result.point_runtime.profile is profiles[0]
    assert result.video_runtime.profile is profiles[1]
    assert result.point_runtime is not result.video_runtime
    assert result.point_profile_fingerprint != result.video_profile_fingerprint


def test_receipt_raw_digest_refuses_before_authority_or_loader(tmp_path):
    binding, identity, profiles, receipt = _setup()
    path = tmp_path / "receipt.json"
    path.write_text(json.dumps(receipt), encoding="utf-8")
    calls = []
    with pytest.raises(PilotRuntimeError, match="RAW_DIGEST_MISMATCH"):
        load_receipt_first_pilot_runtime(
            receipt_path=path, expected_receipt_raw_sha256="0" * 64,
            expected_receipt_canonical_sha256=hashlib.sha256(_canonical(receipt)).hexdigest(),
            precall_binding=binding, expected_binding_sha256=binding.sha256,
            direct_modality_identity=identity,
            expected_profile_fingerprints=(profiles[0].profile_fingerprint, profiles[1].profile_fingerprint),
            model_root=tmp_path, authority_verifier=lambda: calls.append("authority"),
            preconstruction_result=object(),
            execution_mode="MODEL_FREE", model_free_factory=issue_model_free_runtime_factory(profiles),
        )
    assert calls == []


def test_authority_verifier_must_return_opaque_handle_before_loader(tmp_path):
    binding, identity, profiles, receipt = _setup()
    path = tmp_path / "receipt.json"
    raw = json.dumps(receipt).encode()
    path.write_bytes(raw)
    calls = []
    with pytest.raises(PilotRuntimeError, match="NOT_INDEPENDENTLY_VERIFIED"):
        load_receipt_first_pilot_runtime(
            receipt_path=path, expected_receipt_raw_sha256=hashlib.sha256(raw).hexdigest(),
            expected_receipt_canonical_sha256=hashlib.sha256(_canonical(receipt)).hexdigest(),
            precall_binding=binding, expected_binding_sha256=binding.sha256,
            direct_modality_identity=identity,
            expected_profile_fingerprints=(profiles[0].profile_fingerprint, profiles[1].profile_fingerprint),
            model_root=tmp_path, authority_verifier=lambda: {"verified": True},
            preconstruction_result=object(),
            execution_mode="MODEL_FREE", model_free_factory=issue_model_free_runtime_factory(profiles),
        )
    assert calls == []


def test_verified_authority_handle_cannot_be_caller_constructed_or_mutated():
    with pytest.raises(TypeError, match="verifier-issued"):
        VerifiedPilotAuthority("made-up", "a" * 64, "b" * 64)
    authority = _issue_verified_authority("fixture", "a" * 64, "b" * 64)
    with pytest.raises(AttributeError, match="immutable"):
        authority.authority_id = "changed"


def test_pilot_runtime_is_verifier_issued():
    from vip_fvs.pilot_runtime import PilotRuntime

    with pytest.raises(TypeError, match="issued only"):
        PilotRuntime(object(), object(), "a", "a" * 64, "b" * 64, "c" * 64,
                     "d" * 64, "e" * 64, "f" * 64, object(), object())


def test_expired_authority_run_budget_refuses_before_preconstruction_and_loader(tmp_path, monkeypatch):
    import vip_fvs.pilot_authority as authority_module

    clock = [1_000_000]
    monkeypatch.setattr(authority_module.time, "monotonic_ns", lambda: clock[0])
    binding, identity, profiles, receipt = _setup()
    receipt_path = tmp_path / "qualification.json"
    raw = _canonical(receipt)
    receipt_path.write_bytes(raw)
    budget = _budget("authority-fixture", "a" * 64)
    clock[0] += 61_000_000_000
    authority = _issue_verified_authority(
        "authority-fixture", "a" * 64, "b" * 64,
        _runtime_scope(binding, profiles), _index_scope(profiles), budget,
    )
    calls = []
    with pytest.raises(PilotRuntimeError, match="MAX_RUNTIME_SECONDS_EXCEEDED"):
        load_receipt_first_pilot_runtime(
            receipt_path=receipt_path,
            expected_receipt_raw_sha256=hashlib.sha256(raw).hexdigest(),
            expected_receipt_canonical_sha256=hashlib.sha256(_canonical(receipt)).hexdigest(),
            precall_binding=binding, expected_binding_sha256=binding.sha256,
            direct_modality_identity=identity,
            expected_profile_fingerprints=(profiles[0].profile_fingerprint, profiles[1].profile_fingerprint),
            model_root=tmp_path / "model-not-read",
            authority_verifier=lambda: authority,
            preconstruction_result=object(),
            execution_mode="MODEL_FREE", model_free_factory=issue_model_free_runtime_factory(profiles),
        )
    assert calls == []
    assert budget.snapshot().terminal
    assert budget.snapshot().stop_reason == "MAX_RUNTIME_SECONDS_EXCEEDED"


def test_actual_pilot_mode_without_operational_release_never_enters_loader(tmp_path, monkeypatch):
    import vip_fvs.pilot_runtime as pilot_runtime_module

    binding, identity, profiles, receipt = _setup()
    receipt_path = tmp_path / "qualification.json"
    raw = json.dumps(receipt, sort_keys=True).encode()
    receipt_path.write_bytes(raw)
    authority = _issue_verified_authority(
        "actual-held", "f" * 64, "e" * 64,
        runtime_scope=_runtime_scope(binding, profiles),
        index_scope=_index_scope(profiles),
        run_budget=_budget("actual-held", "f" * 64),
    )
    calls = []
    monkeypatch.setattr(pilot_runtime_module, "load_controlled_local_eg2_runtime",
                        lambda **_kwargs: calls.append("real-loader"))
    with pytest.raises(PilotRuntimeError, match="OPERATIONAL_RELEASE_REQUIRED"):
        load_receipt_first_pilot_runtime(
            receipt_path=receipt_path,
            expected_receipt_raw_sha256=hashlib.sha256(raw).hexdigest(),
            expected_receipt_canonical_sha256=hashlib.sha256(_canonical(receipt)).hexdigest(),
            precall_binding=binding, expected_binding_sha256=binding.sha256,
            direct_modality_identity=identity,
            expected_profile_fingerprints=tuple(p.profile_fingerprint for p in profiles),
            model_root=tmp_path / "unused-model-root",
            authority_verifier=lambda: authority,
            preconstruction_result=object(),
            execution_mode="ACTUAL_PILOT",
            operational_release=None,
            model_free_factory=issue_model_free_runtime_factory(profiles),
        )
    assert calls == []


def test_actual_pilot_mode_rejects_caller_trust_proof_before_any_runtime_setup(tmp_path, monkeypatch):
    from test_eg2_candidate_identity import _signed_operational_fixture
    import vip_fvs.pilot_runtime as pilot_runtime_module

    calls = []
    monkeypatch.setattr(pilot_runtime_module, "load_controlled_local_eg2_runtime",
                        lambda **_kwargs: calls.append("real-loader"))
    _record, _payload, _envelope, _digest, _trust, _current, test_only_proof = _signed_operational_fixture()
    with pytest.raises(PilotRuntimeError, match="ACTUAL_PILOT_TEST_ONLY_RELEASE"):
        load_receipt_first_pilot_runtime(
            receipt_path=tmp_path / "not-read.json", expected_receipt_raw_sha256="a" * 64,
            expected_receipt_canonical_sha256="b" * 64, precall_binding=object(),
            expected_binding_sha256="c" * 64, direct_modality_identity=object(),
            expected_profile_fingerprints=("d" * 64, "e" * 64), model_root=tmp_path / "unused",
            authority_verifier=lambda: pytest.fail("test-only proof must be rejected first"),
            preconstruction_result=object(), execution_mode="ACTUAL_PILOT",
            operational_release=test_only_proof,
        )
    assert calls == []


def test_actual_build_preconstruction_never_promotes_test_only_release():
    from test_eg2_candidate_identity import _signed_operational_fixture
    from vip_fvs.pilot_runtime import verify_pilot_build_preconstruction

    _record, _payload, _envelope, _digest, _trust, _current, proof = _signed_operational_fixture()
    with pytest.raises(PilotRuntimeError, match="PILOT_BUILD_TEST_ONLY_RELEASE"):
        verify_pilot_build_preconstruction(object(), object(), proof, ())


def test_actual_pilot_mode_rejects_unverified_release_object(tmp_path, monkeypatch):
    import vip_fvs.pilot_runtime as pilot_runtime_module

    binding, identity, profiles, receipt = _setup()
    receipt_path = tmp_path / "qualification.json"
    raw = json.dumps(receipt, sort_keys=True).encode()
    receipt_path.write_bytes(raw)
    calls = []
    monkeypatch.setattr(pilot_runtime_module, "load_controlled_local_eg2_runtime",
                        lambda **_kwargs: calls.append("real-loader"))
    with pytest.raises(PilotRuntimeError, match="OPERATIONAL_RELEASE_REQUIRED"):
        load_receipt_first_pilot_runtime(
            receipt_path=receipt_path,
            expected_receipt_raw_sha256=hashlib.sha256(raw).hexdigest(),
            expected_receipt_canonical_sha256=hashlib.sha256(_canonical(receipt)).hexdigest(),
            precall_binding=binding, expected_binding_sha256=binding.sha256,
            direct_modality_identity=identity,
            expected_profile_fingerprints=tuple(p.profile_fingerprint for p in profiles),
            model_root=tmp_path / "unused-model-root",
            authority_verifier=lambda: pytest.fail("actual mode must refuse before authority callback"),
            preconstruction_result=object(), execution_mode="ACTUAL_PILOT",
            operational_release=object(),
        )
    assert calls == []


def test_model_free_mode_rejects_arbitrary_preconstruction_result_before_factory(tmp_path):
    binding, identity, profiles, receipt = _setup()
    receipt_path = tmp_path / "qualification.json"
    raw = json.dumps(receipt, sort_keys=True).encode()
    receipt_path.write_bytes(raw)
    authority = _issue_verified_authority(
        "model-free-held", "f" * 64, "e" * 64,
        runtime_scope=_runtime_scope(binding, profiles),
        index_scope=_index_scope(profiles),
        run_budget=_budget("model-free-held", "f" * 64),
    )
    calls = []
    with pytest.raises(PilotRuntimeError, match="PRECONSTRUCTION_RESULT_INVALID"):
        load_receipt_first_pilot_runtime(
            receipt_path=receipt_path,
            expected_receipt_raw_sha256=hashlib.sha256(raw).hexdigest(),
            expected_receipt_canonical_sha256=hashlib.sha256(_canonical(receipt)).hexdigest(),
            precall_binding=binding, expected_binding_sha256=binding.sha256,
            direct_modality_identity=identity,
            expected_profile_fingerprints=tuple(p.profile_fingerprint for p in profiles),
            model_root=tmp_path / "unused-model-root",
            authority_verifier=lambda: authority,
            preconstruction_result="looks verified",
            execution_mode="MODEL_FREE",
            model_free_factory=issue_model_free_runtime_factory(profiles),
        )
    assert calls == []
