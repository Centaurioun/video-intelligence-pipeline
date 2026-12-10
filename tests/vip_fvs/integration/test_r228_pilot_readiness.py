from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import copy
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from gate0.canonical_json import canonical_bytes
from persistent_local_index.video_persistence import (
    AdmissionDecision,
    AdmissionTrustExpectation,
    VideoBuildSpec,
    append_video_window,
    begin_video_finalization,
    build_video_identity,
    open_video_revision,
    publish_video_admission,
    resume_video_finalization,
    video_revision_paths,
)
from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt, ordered_video_window_fingerprint
from vip_fvs.pilot_authority import IssuerStatus, PilotTrustSnapshot, SCHEMA_VERSION, SIGNATURE_DOMAIN_PREFIX, verify_pilot_authority
from vip_fvs.pilot_retrieval import (
    authenticate_pilot_video_snapshot,
    retrieve_pilot_video_windows,
    validate_pilot_snapshot_scope,
)
from vip_fvs.pilot_runtime import (
    PilotRuntimeError,
    issue_runtime_authority_from_pilot,
    load_receipt_first_pilot_runtime,
    pilot_schema_compatibility_digest,
)
from vip_fvs.source_authority.contracts import TrustAnchor, fingerprint_public_key
from vip_fvs.source_authority.signature_check import TrustStore


KEY = b"r228-synthetic-integration-key"
NOW = "2026-12-10T12:00:00Z"


class AcceptSyntheticSignature:
    def verify(self, public_key, message, signature):
        return public_key == KEY and message.startswith(SIGNATURE_DOMAIN_PREFIX) and signature == b"test-signature"


def _module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(result)
    return result


def _test_identities():
    root = Path(__file__).resolve().parents[3]
    unit = root / "tests/vip_fvs/unit"
    sys.path.insert(0, str(unit))
    try:
        runtime_tests = _module("r228_runtime_test_fixtures", unit / "test_pilot_runtime.py")
        return runtime_tests._setup()
    finally:
        sys.path.remove(str(unit))


def _create_synthetic_index(root: Path, profile):
    template = VideoBuildSpec.synthetic_fixture()
    space = dict(template.space)
    space.update({
        "model_identity": profile.model_identity,
        "processor_identity": profile.processor_identity,
        "encoder_contract_id": profile.encoder_contract_id,
        "d01_fingerprint": getattr(profile, "d01_fingerprint", "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176"),
        "dimension": profile.dimension,
        "normalization_tolerance": float(profile.normalization_tolerance),
    })
    policy = dict(template.policy)
    policy.update({
        "window_construction_id": profile.window_construction_id,
        "sampling_policy_id": profile.sampling_policy_id,
        "sampling_policy_version": profile.sampling_policy_version,
        "preprocessing_id": profile.preprocessing_id,
        "stream_selection_policy_id": profile.stream_selection_policy_id,
        "source_time_policy_id": profile.source_time_policy_id,
    })
    from persistent_local_index.video_persistence import temporal_binding_sha256
    expected = dict(template.expected_coverage[0])
    frame = OrderedVideoFrame("frame-0", expected["start_pts"], "b" * 64, None)
    window = OrderedVideoWindow(
        source_sha256=expected["source_sha256"], stream_index=expected["stream_index"],
        start_pts=expected["start_pts"], end_pts_exclusive=expected["end_pts_exclusive"],
        timebase_num=expected["timebase_num"], timebase_den=expected["timebase_den"],
        construction_id=profile.window_construction_id, sampling_policy_id=profile.sampling_policy_id,
        sampling_policy_version=profile.sampling_policy_version, frames=(frame,),
    )
    fingerprint = ordered_video_window_fingerprint(window)
    binding = dict(expected["occurrence_bindings"][0])
    binding["temporal_binding_sha256"] = temporal_binding_sha256(
        window_fingerprint=fingerprint, occurrence_id=binding["occurrence_id"],
        source_revision_id=binding["source_revision_id"], source_sha256=expected["source_sha256"],
        authorization_ref=binding["authorization_ref"], stream_index=expected["stream_index"],
        start_pts=expected["start_pts"], end_pts_exclusive=expected["end_pts_exclusive"],
        timebase_num=expected["timebase_num"], timebase_den=expected["timebase_den"],
    )
    expected.update({"window_fingerprint": fingerprint,
                     "construction_id": profile.window_construction_id,
                     "sampling_policy_id": profile.sampling_policy_id,
                     "sampling_policy_version": profile.sampling_policy_version,
                     "occurrence_bindings": (binding,)})
    spec = VideoBuildSpec(
        space=space, policy=policy, runtime_identity=profile.profile_fingerprint,
        declared_inventory=template.declared_inventory, expected_coverage=(expected,),
        revision_id=template.revision_id,
    )
    identity = build_video_identity(spec)
    paths = video_revision_paths(root, identity.video_generation_id, identity.video_revision_id)
    coverage = identity.expected_coverage[0]
    frame = OrderedVideoFrame("frame-0", coverage["start_pts"], "b" * 64, None)
    window = OrderedVideoWindow(
        source_sha256=coverage["source_sha256"], stream_index=coverage["stream_index"],
        start_pts=coverage["start_pts"], end_pts_exclusive=coverage["end_pts_exclusive"],
        timebase_num=coverage["timebase_num"], timebase_den=coverage["timebase_den"],
        construction_id=coverage["construction_id"], sampling_policy_id=coverage["sampling_policy_id"],
        sampling_policy_version=coverage["sampling_policy_version"], frames=(frame,),
    )
    assert ordered_video_window_fingerprint(window) == coverage["window_fingerprint"]
    receipt = ProcessorReceipt(
        window_fingerprint=coverage["window_fingerprint"], frame_ids=("frame-0",),
        decoded_input_sha256s=("b" * 64,), retained_frame_count=1, output_frame_ids=("frame-0",),
        evidence_scope="preflight", processor_tensor_sha256=None, model_consumed_tensor_sha256=None,
    )
    vector = np.zeros(profile.dimension, dtype="<f4")
    vector[0] = 1.0
    with open_video_revision(paths, identity, create=True) as store:
        append_video_window(store, window, receipt, coverage["occurrence_bindings"], vector)
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    from persistent_local_index.video_persistence import _admission_receipt_sha256
    admission = {
        "schema_id": "vip07.video-admission-receipt.v1",
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "seal_receipt_sha256": hashlib.sha256(b"VIP07:VIDEO-SEAL-RECEIPT:v1\0" + canonical_bytes(seal)).hexdigest(),
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE", "decision": "ADMITTED",
        "trusted_authorization_ref": "r228-synthetic-test-only",
    }
    admission_digest = _admission_receipt_sha256(admission)
    publish_video_admission(
        paths, seal, AdmissionDecision("ADMITTED", "r228-synthetic-test-only"),
        AdmissionTrustExpectation(identity.video_generation_id, identity.video_revision_id, admission_digest),
    )
    return identity, paths, admission_digest


def test_r228_model_free_startup_authenticated_snapshot_and_shared_retrieval(tmp_path, monkeypatch):
    from vip_fvs import pilot_authority as authority_module

    clock = [1_000_000]
    monkeypatch.setattr(authority_module.time, "monotonic_ns", lambda: clock[0])
    binding, identity, profiles, qualification_receipt = _test_identities()
    video_profile = profiles[1]
    index_root = tmp_path / "synthetic-index-only"
    index_identity, _paths, admission_digest = _create_synthetic_index(index_root, video_profile)
    query = "synthetic ballet pirouette"
    query_digest = hashlib.sha256(query.encode("utf-8")).hexdigest()
    runtime_unit = _module("r228_runtime_test_fixtures_for_scope", Path(__file__).resolve().parents[1] / "unit/test_pilot_runtime.py")
    runtime_scope = runtime_unit._runtime_scope(binding, profiles)
    issuer_fp = fingerprint_public_key(KEY)
    payload = {
        "schema_version": SCHEMA_VERSION, "authority_id": "r228-model-free-pilot-01",
        "issuer_ref": "r228-test-issuer", "issuer_fingerprint": issuer_fp,
        "issued_at": "2026-12-10T11:00:00Z", "expires_at": "2026-12-10T13:00:00Z",
        "status_ref": "r228-test-status-1", "operation": "EXPLORATORY_REAL_PILOT",
        "denied_operations": ["ORDINARY_ADMISSION", "PRODUCTION_USE", "EXPORT", "TRAINING"],
        "corpus": {"manifest_digest": "1" * 64, "asset_scope_digest": "2" * 64,
                   "rights_evidence_digest": "3" * 64, "group_split_digest": "4" * 64,
                   "source_sha256s": [index_identity.expected_coverage[0]["source_sha256"]]},
        "queries": {"manifest_digest": "5" * 64, "crosswalk_digest": "6" * 64,
                    "ordered_judgments_digest": "7" * 64, "ordered_pool_digest": "8" * 64,
                    "query_sha256": query_digest},
        "runtime": {"representation_pair_digest": runtime_scope["representation_pair_digest"],
                    "model_inventory_digest": runtime_scope["model_inventory_digest"],
                    "processor_digest": runtime_scope["processor_digest"],
                    "tokenizer_inventory_digest": runtime_scope["tokenizer_inventory_digest"],
                    "lock_digest": runtime_scope["lock_digest"],
                    "package_set_digest": runtime_scope["package_set_digest"],
                    "code_identity_digest": runtime_scope["code_identity_digest"]},
        "index": {"point_generation_digest": "0" * 64,
                  "video_window_generation_digest": "1" * 64,
                  "schema_compatibility_digest": pilot_schema_compatibility_digest(),
                  "video_window_generation_id": index_identity.video_generation_id,
                  "video_window_revision_id": index_identity.video_revision_id,
                  "video_space_id": index_identity.video_space_id,
                  "video_profile_fingerprint": video_profile.profile_fingerprint,
                  "admission_receipt_sha256": admission_digest,
                  "window_fingerprints": [row["window_fingerprint"] for row in index_identity.expected_coverage]},
        "limits": {"max_queries": 2, "max_assets": 1, "max_runtime_seconds": 60},
        "handling": {"retention_until": "2026-12-11T00:00:00Z", "recipients": ["r228-test"]},
    }
    envelope = canonical_bytes({
        "algorithm": "ECDSA_P256_SHA256", "payload": payload,
        "signature": base64.b64encode(b"test-signature").decode("ascii"),
    })
    trust = PilotTrustSnapshot(
        TrustStore({"r228-test-issuer": TrustAnchor("r228-test-issuer", issuer_fp, KEY)}, AcceptSyntheticSignature()),
        {"r228-test-issuer": IssuerStatus("r228-test-issuer", issuer_fp, "r228-test-status-1", "ACTIVE", NOW)},
    )
    expected_scope = {key: payload[key] for key in ("corpus", "queries", "runtime", "index")}
    expected_digest = hashlib.sha256(canonical_bytes(payload)).hexdigest()
    authority = verify_pilot_authority(
        envelope, expected_digest=expected_digest, trust_snapshot=trust, now=NOW,
        expected_scope=expected_scope,
    )
    authority_handle = issue_runtime_authority_from_pilot(authority)
    receipt_path = tmp_path / "r223-receipt.json"
    receipt_path.write_text(json.dumps(qualification_receipt, indent=2, sort_keys=True), encoding="utf-8")
    authenticated = authenticate_pilot_video_snapshot(index_root, authority)
    shared_model = object()
    text_calls = []
    class FakeVideoRuntime:
        profile = video_profile
        def embed_texts(self, texts):
            text_calls.append(tuple(texts))
            vector = np.zeros((len(texts), video_profile.dimension), dtype=np.float32)
            vector[:, 0] = 1.0
            return vector
    point = SimpleNamespace(model=shared_model, profile=profiles[0])
    video = FakeVideoRuntime()
    video.model = shared_model
    factory_calls = []
    def nonqualifying_factory(**kwargs):
        factory_calls.append(kwargs)
        return point, video
    def preconstruction_check(_authority_handle, checked_profiles):
        validate_pilot_snapshot_scope(authenticated, authority, checked_profiles[1], query)
        return authenticated
    pilot_runtime = load_receipt_first_pilot_runtime(
        receipt_path=receipt_path,
        expected_receipt_raw_sha256=hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
        expected_receipt_canonical_sha256=hashlib.sha256(json.dumps(qualification_receipt, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")).hexdigest(),
        precall_binding=binding, expected_binding_sha256=binding.sha256,
        direct_modality_identity=identity,
        expected_profile_fingerprints=(profiles[0].profile_fingerprint, profiles[1].profile_fingerprint),
        model_root=tmp_path / "model-must-not-be-read",
        authority_verifier=lambda: authority_handle,
        preconstruction_verifier=preconstruction_check, loader_factory=nonqualifying_factory,
    )
    assert len(factory_calls) == 1
    assert point.model is video.model is shared_model
    assert pilot_runtime.authority_sha256 == authority.digest
    assert pilot_runtime.preconstruction_result is authenticated
    result = retrieve_pilot_video_windows(
        authenticated, pilot_runtime, query, authority,
        authority_revalidator=lambda current: verify_pilot_authority(
            envelope, expected_digest=expected_digest, trust_snapshot=trust, now=NOW,
            expected_scope=expected_scope,
        ),
    )
    assert text_calls == [(query,)]
    assert result.authority_sha256 == authority.digest
    assert result.hits[0].source_sha256 == index_identity.expected_coverage[0]["source_sha256"]
    assert pilot_runtime.run_budget is authority.run_budget
    assert result.execution_budget is authority.run_budget
    assert result.budget.query_invocations == 1
    assert result.budget.asset_count == 1
    assert not result.budget.terminal
    assert (result.hits[0].start_pts, result.hits[0].end_pts_exclusive) == (0, 2)
    assert (result.hits[0].timebase_num, result.hits[0].timebase_den) == (1, 30)
    from dataclasses import replace
    from vip_fvs.pilot_authority import PilotRunBudget
    substituted_budget = PilotRunBudget(
        authority.authority_id, authority.digest, authority.limits, query_digest,
        tuple(authority.corpus["source_sha256s"]), _seal=PilotRunBudget._SEAL,
    )
    substituted_runtime = replace(pilot_runtime, run_budget=substituted_budget)
    before_budget_substitution = list(text_calls)
    with pytest.raises(ValueError, match="PILOT_RETRIEVAL_RUNTIME_BUDGET_MISMATCH"):
        retrieve_pilot_video_windows(
            authenticated, substituted_runtime, query, authority,
            authority_revalidator=lambda _current: authority,
        )
    assert text_calls == before_budget_substitution
    # The deadline is cumulative from authority verification, including startup.
    # Expiry is cooperative: this request is refused before another encoding call.
    clock[0] = 61_000_001_000
    before_expired_call = list(text_calls)
    with pytest.raises(ValueError, match="MAX_RUNTIME_SECONDS_EXCEEDED"):
        retrieve_pilot_video_windows(
            authenticated, pilot_runtime, query, authority,
            authority_revalidator=lambda _current: authority,
        )
    assert text_calls == before_expired_call
    assert authority.run_budget.snapshot().terminal
    assert authority.run_budget.snapshot().refusal_count == 2
    assert authority.run_budget.snapshot().refusal_reasons == (
        "PILOT_RETRIEVAL_RUNTIME_BUDGET_MISMATCH", "MAX_RUNTIME_SECONDS_EXCEEDED",
    )

    # A second, valid authority commits to a different corpus. It must not be
    # able to reuse authority A's startup or authenticated snapshot.
    payload_b = copy.deepcopy(payload)
    payload_b["authority_id"] = "r228-model-free-pilot-02"
    payload_b["corpus"]["source_sha256s"] = ["f" * 64]
    envelope_b = canonical_bytes({
        "algorithm": "ECDSA_P256_SHA256", "payload": payload_b,
        "signature": base64.b64encode(b"test-signature").decode("ascii"),
    })
    digest_b = hashlib.sha256(canonical_bytes(payload_b)).hexdigest()
    scope_b = {key: payload_b[key] for key in ("corpus", "queries", "runtime", "index")}
    authority_b = verify_pilot_authority(
        envelope_b, expected_digest=digest_b, trust_snapshot=trust, now=NOW,
        expected_scope=scope_b,
    )
    authenticated_b = authenticate_pilot_video_snapshot(index_root, authority_b)
    with pytest.raises(ValueError, match="PILOT_RETRIEVAL_STARTUP_SNAPSHOT_MISMATCH"):
        retrieve_pilot_video_windows(
            authenticated_b, pilot_runtime, query, authority,
            authority_revalidator=lambda _current: authority,
        )
    before_factory = len(factory_calls)
    with pytest.raises(ValueError, match="PILOT_RETRIEVAL_CORPUS_SCOPE_MISMATCH"):
        load_receipt_first_pilot_runtime(
        receipt_path=receipt_path,
        expected_receipt_raw_sha256=hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
        expected_receipt_canonical_sha256=hashlib.sha256(json.dumps(qualification_receipt, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")).hexdigest(),
        precall_binding=binding, expected_binding_sha256=binding.sha256,
        direct_modality_identity=identity,
        expected_profile_fingerprints=(profiles[0].profile_fingerprint, profiles[1].profile_fingerprint),
        model_root=tmp_path / "model-must-not-be-read-b",
        authority_verifier=lambda: issue_runtime_authority_from_pilot(authority_b),
        preconstruction_verifier=lambda _handle, checked_profiles: (
            validate_pilot_snapshot_scope(authenticated_b, authority_b, checked_profiles[1], query),
            authenticated_b,
        )[1],
        loader_factory=nonqualifying_factory,
        )
    assert len(factory_calls) == before_factory
    before = list(text_calls)

    # A valid signature cannot substitute a different VIDEO_WINDOW profile for
    # the profile committed by the R223 startup identity.
    payload_c = copy.deepcopy(payload)
    payload_c["authority_id"] = "r228-model-free-pilot-03"
    payload_c["index"]["video_profile_fingerprint"] = "e" * 64
    envelope_c = canonical_bytes({
        "algorithm": "ECDSA_P256_SHA256", "payload": payload_c,
        "signature": base64.b64encode(b"test-signature").decode("ascii"),
    })
    digest_c = hashlib.sha256(canonical_bytes(payload_c)).hexdigest()
    scope_c = {key: payload_c[key] for key in ("corpus", "queries", "runtime", "index")}
    authority_c = verify_pilot_authority(
        envelope_c, expected_digest=digest_c, trust_snapshot=trust, now=NOW,
        expected_scope=scope_c,
    )
    before_factory = len(factory_calls)
    with pytest.raises(PilotRuntimeError, match="PILOT_AUTHORITY_INDEX_PROFILE_MISMATCH"):
        load_receipt_first_pilot_runtime(
            receipt_path=receipt_path,
            expected_receipt_raw_sha256=hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
            expected_receipt_canonical_sha256=hashlib.sha256(json.dumps(qualification_receipt, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")).hexdigest(),
            precall_binding=binding, expected_binding_sha256=binding.sha256,
            direct_modality_identity=identity,
            expected_profile_fingerprints=(profiles[0].profile_fingerprint, profiles[1].profile_fingerprint),
            model_root=tmp_path / "model-must-not-be-read-c",
            authority_verifier=lambda: issue_runtime_authority_from_pilot(authority_c),
            preconstruction_verifier=lambda *_: authenticated,
            loader_factory=nonqualifying_factory,
        )
    assert len(factory_calls) == before_factory
    assert text_calls == before
    payload_d = copy.deepcopy(payload)
    payload_d["authority_id"] = "r228-model-free-pilot-04"
    payload_d["index"]["schema_compatibility_digest"] = "f" * 64
    envelope_d = canonical_bytes({
        "algorithm": "ECDSA_P256_SHA256", "payload": payload_d,
        "signature": base64.b64encode(b"test-signature").decode("ascii"),
    })
    digest_d = hashlib.sha256(canonical_bytes(payload_d)).hexdigest()
    scope_d = {key: payload_d[key] for key in ("corpus", "queries", "runtime", "index")}
    authority_d = verify_pilot_authority(
        envelope_d, expected_digest=digest_d, trust_snapshot=trust, now=NOW,
        expected_scope=scope_d,
    )
    before_factory = len(factory_calls)
    with pytest.raises(PilotRuntimeError, match="PILOT_AUTHORITY_SCHEMA_COMPATIBILITY_MISMATCH"):
        load_receipt_first_pilot_runtime(
            receipt_path=receipt_path,
            expected_receipt_raw_sha256=hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
            expected_receipt_canonical_sha256=hashlib.sha256(json.dumps(qualification_receipt, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")).hexdigest(),
            precall_binding=binding, expected_binding_sha256=binding.sha256,
            direct_modality_identity=identity,
            expected_profile_fingerprints=(profiles[0].profile_fingerprint, profiles[1].profile_fingerprint),
            model_root=tmp_path / "model-must-not-be-read-d",
            authority_verifier=lambda: issue_runtime_authority_from_pilot(authority_d),
            preconstruction_verifier=lambda *_: authenticated,
            loader_factory=nonqualifying_factory,
        )
    assert len(factory_calls) == before_factory
    assert text_calls == before
    with pytest.raises(ValueError, match="PILOT_RETRIEVAL_QUERY_SCOPE_MISMATCH"):
        retrieve_pilot_video_windows(
            authenticated, pilot_runtime, query + " ", authority,
            authority_revalidator=lambda _current: authority,
        )
    assert text_calls == before
    with pytest.raises(ValueError, match="PILOT_RETRIEVAL_AUTHORITY_NO_LONGER_VALID"):
        retrieve_pilot_video_windows(
            authenticated, pilot_runtime, query, authority,
            authority_revalidator=lambda _current: (_ for _ in ()).throw(ValueError("revoked")),
        )
    assert text_calls == before

    # A byte mutation in an otherwise correctly scoped sealed index is refused
    # by the existing persistence reader before a snapshot can be issued.
    corrupt_root = tmp_path / "corrupt-index-copy"
    shutil.copytree(index_root, corrupt_root)
    corrupted_vector = next(corrupt_root.rglob("vectors.f32"))
    corrupted_vector.write_bytes(b"corrupt")
    with pytest.raises(ValueError):
        authenticate_pilot_video_snapshot(corrupt_root, authority)
