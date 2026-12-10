from __future__ import annotations

from dataclasses import replace
import hashlib

import numpy as np
import pytest

from persistent_local_index.video_persistence import (
    ActualPilotAdmissionTrustExpectation, PilotAdmissionTrustExpectation,
    VideoBuildSpec, _verify_actual_pilot_authority, build_video_identity, publish_actual_pilot_video_admission,
    read_admitted_video_revision, read_actual_pilot_video_revision, video_revision_paths,
)
from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt, ordered_video_window_fingerprint
from vip_fvs.local_semantic import SyntheticEG2Profile, resolve_synthetic_eg2_runtime
from gate0.canonical_json import canonical_bytes
from vip_fvs.pilot_authority import (
    IssuerStatus, PilotTrustSnapshot, PILOT_PHASE_SCHEMA_VERSION,
    PILOT_PHASE_SIGNATURE_DOMAIN, _RUN_BUDGETS, _RUN_BUDGETS_LOCK, verify_pilot_build_authority,
    verify_pilot_retrieval_authority,
)
from vip_fvs.pilot_index import (
    PilotIndexError, PilotWindowInput, SealedActualPilotIndexBuild, authenticate_pilot_index,
    build_actual_pilot_index, build_pilot_index,
    load_model_free_index_runtime, retrieve_pilot_index, verify_index_preconstruction,
)
from vip_fvs.source_authority.contracts import TrustAnchor, fingerprint_public_key
from vip_fvs.source_authority.signature_check import TrustStore


_KEY = b"r231-pilot-index-test-key"
_NOW = "2026-12-10T12:00:00Z"


@pytest.fixture(autouse=True)
def _isolated_pilot_run_registry():
    with _RUN_BUDGETS_LOCK:
        _RUN_BUDGETS.clear()
    yield
    with _RUN_BUDGETS_LOCK:
        _RUN_BUDGETS.clear()


def _same_authority(authority):
    return authority


class _AcceptSignature:
    def verify(self, public_key, message, signature):
        assert public_key == _KEY
        assert message.startswith(PILOT_PHASE_SIGNATURE_DOMAIN)
        assert signature == b"r231-signature"
        return True


def _sign(payload):
    fingerprint = fingerprint_public_key(_KEY)
    envelope = canonical_bytes({"algorithm": "ECDSA_P256_SHA256", "payload": payload,
                                "signature": "cjIzMS1zaWduYXR1cmU="})
    trust = PilotTrustSnapshot(
        TrustStore({"r231-test": TrustAnchor("r231-test", fingerprint, _KEY)}, _AcceptSignature()),
        {"r231-test": IssuerStatus("r231-test", fingerprint, "r231-status", "ACTIVE", _NOW)},
    )
    return envelope, trust


def _setup(tmp_path, *, include_authority_evidence=False):
    profile = SyntheticEG2Profile(
        profile_id="r231-pilot-video", model_identity="synthetic-model",
        processor_identity="synthetic-processor", encoder_contract_id="synthetic-video-v1",
        preprocessing_id="synthetic-preprocess", dimension=2, normalization_tolerance=1e-6,
    )
    runtime = resolve_synthetic_eg2_runtime(
        profile=profile,
        text_encoder=lambda texts: np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(texts), 1)),
        video_encoder=lambda _windows: None,
    )
    spec = runtime.bind_video_build_spec(VideoBuildSpec.synthetic_fixture())
    identity = build_video_identity(spec)
    expected = identity.expected_coverage[0]
    window = OrderedVideoWindow(
        source_sha256=expected["source_sha256"], stream_index=expected["stream_index"],
        start_pts=expected["start_pts"], end_pts_exclusive=expected["end_pts_exclusive"],
        timebase_num=expected["timebase_num"], timebase_den=expected["timebase_den"],
        construction_id=expected["construction_id"], sampling_policy_id=expected["sampling_policy_id"],
        sampling_policy_version=expected["sampling_policy_version"],
        frames=(OrderedVideoFrame("frame-0", expected["start_pts"], "b" * 64, None),),
    )
    fingerprint = ordered_video_window_fingerprint(window)
    receipt = ProcessorReceipt(fingerprint, ("frame-0",), ("b" * 64,), 1, ("frame-0",),
                               "preflight", None, None)
    planned = {
        "identity": {
            "generation_id": identity.video_generation_id,
            "revision_id": identity.video_revision_id,
            "space_id": identity.video_space_id,
            "policy_id": identity.video_policy_id,
            "declared_inventory_sha256": identity.declared_inventory_sha256,
            "expected_coverage_sha256": identity.expected_coverage_sha256,
        },
        "window_fingerprints": [fingerprint],
    }
    base = {
        "schema_version": PILOT_PHASE_SCHEMA_VERSION, "phase": "BUILD",
        "authority_id": "r231-synthetic-build", "issuer_ref": "r231-test",
        "issuer_fingerprint": fingerprint_public_key(_KEY),
        "issued_at": "2026-12-10T11:00:00Z", "expires_at": "2026-12-10T13:00:00Z",
        "status_ref": "r231-status", "operation": "PILOT_BUILD",
        "corpus": {"assets": [{key: item[key] for key in
                    ("source_sha256", "source_revision_id", "authorization_ref")}
                    for item in identity.declared_inventory],
                   "declared_inventory_sha256": identity.declared_inventory_sha256,
                   "rights_evidence_digest": "f" * 64},
        "sampling": {"window_construction_id": spec.policy["window_construction_id"],
                     "sampling_policy_id": spec.policy["sampling_policy_id"],
                     "sampling_policy_version": spec.policy["sampling_policy_version"]},
        "planned_index": planned,
        "representation": {"profile_fingerprint": profile.profile_fingerprint,
                            "technical_identity_sha256": "e" * 64},
        "limits": {"max_assets": 1, "max_windows": 1, "max_queries": 2,
                   "max_runtime_seconds": 60},
        "queries": {"query_sha256": hashlib.sha256(b"synthetic query").hexdigest()},
        "handling": {"retention_until": "2026-12-11T00:00:00Z", "recipients": ["synthetic-test"]},
    }
    envelope, trust = _sign(base)
    build_authority = verify_pilot_build_authority(envelope,
        expected_digest=hashlib.sha256(canonical_bytes(base)).hexdigest(), trust_snapshot=trust,
        now=_NOW, expected_payload=base)
    windows = (PilotWindowInput(window, receipt, tuple(expected["occurrence_bindings"]),
                                np.asarray([1.0, 0.0], dtype=np.float32)),)
    build = build_pilot_index(build_authority, spec, windows, tmp_path / "isolated-index",
        authority_revalidator=_same_authority)
    retrieval_payload = dict(base, phase="RETRIEVAL", authority_id="r231-synthetic-retrieval",
        operation="PILOT_RETRIEVAL", build_authority_sha256=build_authority.digest,
        pilot_admission_receipt_sha256=build.admission_receipt_sha256,
        artifact_inventory=build.admission_receipt["artifact_inventory"],
        sealed_index={**planned["identity"],
                      "immutable_manifest_sha256": identity.immutable_manifest_sha256})
    retrieval_envelope, retrieval_trust = _sign(retrieval_payload)
    retrieval_authority = verify_pilot_retrieval_authority(retrieval_envelope,
        expected_digest=hashlib.sha256(canonical_bytes(retrieval_payload)).hexdigest(),
        trust_snapshot=retrieval_trust, now=_NOW, expected_payload=retrieval_payload,
        build_authority=build_authority)
    authenticated = authenticate_pilot_index(build, retrieval_authority,
                                              authority_revalidator=_same_authority)
    result = (profile, build_authority, retrieval_authority, build, authenticated, spec, windows)
    if include_authority_evidence:
        return (*result, envelope, trust, base)
    return result


def test_pilot_only_receipt_is_not_ordinary_admission(tmp_path):
    _profile, _build_authority, _retrieval_authority, build, authenticated, *_ = _setup(tmp_path)
    assert authenticated.snapshot.generation_id == build.identity.video_generation_id
    with pytest.raises(ValueError, match="TRUST_EXPECTATION_REQUIRED"):
        read_admitted_video_revision(build.paths, PilotAdmissionTrustExpectation(
            build.identity.video_generation_id, build.identity.video_revision_id,
            build.admission_receipt_sha256, "a" * 64,
        ))
    assert build.admission_receipt["schema_id"] == "vip07.pilot-video-admission-receipt.v1"


def test_actual_build_rejects_unverified_runtime_before_creating_index(tmp_path):
    with pytest.raises(PilotIndexError, match="ACTUAL_PILOT_BUILD_RUNTIME_REQUIRED"):
        build_actual_pilot_index(
            object(), object(), (), tmp_path / "must-not-exist", authority_revalidator=_same_authority,
        )
    assert not (tmp_path / "must-not-exist").exists()


def test_actual_sealed_build_is_not_caller_constructible():
    with pytest.raises(TypeError, match="verifier-issued"):
        SealedActualPilotIndexBuild(None, None, None, None, None, None, None)


def test_actual_pilot_admission_rejects_model_free_and_test_double_paths(tmp_path):
    *_prefix, build, _authenticated, _spec, _windows = _setup(tmp_path)
    calls = []

    def test_double_verifier(_authorization):
        calls.append("verified")
        return {"authorization_digest": "a" * 64, "authorization_ref": "test-only",
                "execution_identity_sha256": "b" * 64, "build_authority_sha256": "c" * 64,
                "source_window_authorization_sha256": "d" * 64,
                "runtime_representation_identity_sha256": "e" * 64}

    with pytest.raises(ValueError, match="ACTUAL_PILOT_REAL_EG2_MODE_REQUIRED"):
        publish_actual_pilot_video_admission(
            build.paths, build.seal, operational_authorization=object(),
            operational_authority_verifier=test_double_verifier,
            output_evidence_sha256="f" * 64,
        )
    assert calls == []


def test_actual_pilot_authority_verification_fails_closed(tmp_path):
    *_prefix, build, _authenticated, _spec, _windows = _setup(tmp_path)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_REAL_EG2_MODE_REQUIRED"):
        publish_actual_pilot_video_admission(
            build.paths, build.seal, operational_authorization=object(),
            operational_authority_verifier=None, output_evidence_sha256="f" * 64,
        )

    def test_only_verifier(_authorization):
        return {}

    with pytest.raises(ValueError, match="ACTUAL_PILOT_TRUSTED_VERIFIER_REQUIRED"):
        _verify_actual_pilot_authority(object(), test_only_verifier)

    def spoofed_verifier(_authorization):
        return {"authorization_digest": "a" * 64}

    spoofed_verifier.__module__ = "vip_fvs.pilot_authority"
    spoofed_verifier.__name__ = "verify_actual_pilot_operational_authority"
    with pytest.raises(ValueError, match="ACTUAL_PILOT_TRUSTED_VERIFIER_REQUIRED"):
        _verify_actual_pilot_authority(object(), spoofed_verifier)


def test_actual_pilot_reader_requires_its_distinct_trust_type(tmp_path):
    *_prefix, build, _authenticated, _spec, _windows = _setup(tmp_path)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_ADMISSION_TRUST_EXPECTATION_REQUIRED"):
        read_actual_pilot_video_revision(build.paths, object())


def test_tampered_pilot_artifact_fails_authentication(tmp_path):
    _profile, _build_authority, retrieval_authority, build, _authenticated, *_ = _setup(tmp_path)
    build.paths.vectors.write_bytes(build.paths.vectors.read_bytes() + b"tamper")
    with pytest.raises(PilotIndexError, match="ARTIFACT_INVENTORY_MISMATCH|SEALED_PAYLOAD_DIGEST"):
        authenticate_pilot_index(build, retrieval_authority, authority_revalidator=_same_authority)


def test_model_free_lifecycle_uses_shared_ranker_and_keeps_pts(tmp_path, monkeypatch):
    profile, build_authority, retrieval_authority, build, authenticated, *_ = _setup(tmp_path)
    token = verify_index_preconstruction(build_authority, authenticated, "synthetic query",
                                         authority_revalidator=_same_authority)
    point_profile = replace(profile, profile_id="r231-pilot-point")
    runtime = load_model_free_index_runtime(build_authority, authenticated, token,
                                            "synthetic query", (point_profile, profile),
                                            authority_revalidator=_same_authority)
    result = retrieve_pilot_index(authenticated, runtime, "synthetic query", retrieval_authority,
                                  authority_revalidator=_same_authority)
    assert result.qualifying is False
    assert result.evidence_scope == "MODEL_FREE_SYNTHETIC_FIXTURE"
    assert result.budget.authority_sha256 == build_authority.digest
    assert result.budget.window_count == 1
    assert result.budget.limits["max_windows"] == 1
    assert retrieval_authority.run_budget is build_authority.run_budget
    assert build.run_budget is authenticated.run_budget is retrieval_authority.run_budget
    assert len(result.hits) == 1
    expected = build.identity.expected_coverage[0]
    hit = result.hits[0]
    assert (hit.start_pts, hit.end_pts_exclusive, hit.timebase_num, hit.timebase_den) == (
        expected["start_pts"], expected["end_pts_exclusive"], expected["timebase_num"], expected["timebase_den"]
    )


def test_reconstructing_reader_does_not_reset_query_budget(tmp_path):
    _profile, build_authority, retrieval_authority, build, authenticated, *_ = _setup(tmp_path)
    token = verify_index_preconstruction(build_authority, authenticated, "synthetic query",
                                         authority_revalidator=_same_authority)
    point_profile = replace(_profile, profile_id="r231-pilot-point")
    runtime = load_model_free_index_runtime(build_authority, authenticated, token,
                                            "synthetic query", (point_profile, _profile),
                                            authority_revalidator=_same_authority)
    retrieve_pilot_index(authenticated, runtime, "synthetic query", retrieval_authority,
                         authority_revalidator=_same_authority)
    retrieve_pilot_index(authenticated, runtime, "synthetic query", retrieval_authority,
                         authority_revalidator=_same_authority)
    with pytest.raises(ValueError, match="PILOT_RUN_BUDGET_TERMINAL:MAX_QUERIES_EXCEEDED"):
        authenticate_pilot_index(build, retrieval_authority,
                                 authority_revalidator=_same_authority)


def test_new_retrieval_authority_digest_cannot_reset_build_run_budget(tmp_path):
    import json

    profile, build_authority, first_retrieval, build, _authenticated, *_ = _setup(tmp_path)
    second_payload = json.loads(json.dumps({key: value for key, value in
        __import__("vip_fvs.pilot_authority", fromlist=["_plain_authority_value"])._plain_authority_value(
            first_retrieval.payload).items()}))
    second_payload["authority_id"] = "r231-synthetic-retrieval-successor"
    envelope, trust = _sign(second_payload)
    second_retrieval = verify_pilot_retrieval_authority(
        envelope, expected_digest=hashlib.sha256(canonical_bytes(second_payload)).hexdigest(),
        trust_snapshot=trust, now=_NOW, expected_payload=second_payload,
        build_authority=build_authority,
    )
    assert second_retrieval.digest != first_retrieval.digest
    assert second_retrieval.run_budget is first_retrieval.run_budget is build_authority.run_budget

    authenticated = authenticate_pilot_index(build, second_retrieval,
                                              authority_revalidator=_same_authority)
    token = verify_index_preconstruction(build_authority, authenticated, "synthetic query",
                                         authority_revalidator=_same_authority)
    point_profile = replace(profile, profile_id="r231-pilot-point")
    runtime = load_model_free_index_runtime(build_authority, authenticated, token,
                                            "synthetic query", (point_profile, profile),
                                            authority_revalidator=_same_authority)
    result = retrieve_pilot_index(authenticated, runtime, "synthetic query", second_retrieval,
                                  authority_revalidator=_same_authority)
    assert result.budget.query_invocations == 1
    assert second_retrieval.run_budget is first_retrieval.run_budget


def test_snapshot_compatibility_is_checked_before_encoder_or_query_reservation(tmp_path, monkeypatch):
    import vip_fvs.video_retrieval as shared_retrieval

    profile, build_authority, retrieval_authority, _build, authenticated, *_ = _setup(tmp_path)
    token = verify_index_preconstruction(build_authority, authenticated, "synthetic query",
                                         authority_revalidator=_same_authority)
    point_profile = replace(profile, profile_id="compatibility-order-point")
    runtime = load_model_free_index_runtime(build_authority, authenticated, token,
                                            "synthetic query", (point_profile, profile),
                                            authority_revalidator=_same_authority)
    calls = []
    runtime.video_runtime.embed_texts = lambda texts: calls.append(tuple(texts))

    class RefusedCompatibility(Exception):
        pass

    def refuse(*_args, **_kwargs):
        assert calls == []
        assert build_authority.run_budget.snapshot().query_invocations == 0
        raise RefusedCompatibility("incompatible")

    monkeypatch.setattr(shared_retrieval, "_require_compatible_snapshot", refuse)
    with pytest.raises(RefusedCompatibility, match="incompatible"):
        retrieve_pilot_index(authenticated, runtime, "synthetic query", retrieval_authority,
                             authority_revalidator=_same_authority)
    assert calls == []
    assert build_authority.run_budget.snapshot().query_invocations == 0


@pytest.mark.parametrize("status,now", [("REVOKED", _NOW), ("ACTIVE", "2026-12-10T14:00:00Z")])
def test_build_operation_revalidation_refuses_revoked_or_expired_authority(tmp_path, status, now):
    from vip_fvs.pilot_authority import IssuerStatus, PilotAuthorityError

    (_profile, build_authority, _retrieval, _build, _authenticated, spec, windows,
     envelope, trust, payload) = _setup(tmp_path, include_authority_evidence=True)
    current_time = [_NOW]

    def revalidate(authority):
        return verify_pilot_build_authority(
            envelope, expected_digest=authority.digest, trust_snapshot=trust,
            now=current_time[0], expected_payload=payload,
        )

    status_value = IssuerStatus("r231-test", fingerprint_public_key(_KEY),
                                "r231-status", status, _NOW)
    trust = PilotTrustSnapshot(trust.trust_store, {"r231-test": status_value})
    current_time[0] = now
    with pytest.raises((PilotAuthorityError, PilotIndexError)):
        build_pilot_index(build_authority, spec, windows, tmp_path / "must-not-build",
                          authority_revalidator=revalidate)
    assert not (tmp_path / "must-not-build").exists()


def test_build_refuses_if_authority_is_revoked_after_initial_verification(tmp_path):
    from vip_fvs import pilot_index
    # _setup has already prepared and admitted one build, so this check uses the authority
    # callback at the next build entry and verifies no new artifact path is created.
    _profile, build_authority, _retrieval_authority, _build, _authenticated, *_ = _setup(tmp_path)
    with pytest.raises(PilotIndexError, match="PILOT_AUTHORITY_NO_LONGER_VALID"):
        pilot_index.build_pilot_index(
            build_authority, VideoBuildSpec.synthetic_fixture(), (object(),), tmp_path / "revoked",
            authority_revalidator=lambda _authority: (_ for _ in ()).throw(ValueError("revoked")),
        )
    assert not (tmp_path / "revoked").exists()
    assert build_authority.run_budget.snapshot().terminal


def test_same_build_authority_cannot_repeat_signed_window_workload(tmp_path):
    _profile, build_authority, _retrieval_authority, _build, _authenticated, spec, windows = _setup(tmp_path)
    with pytest.raises(PilotIndexError, match="PILOT_RUN_BUDGET_BUILD_ALREADY_RESERVED"):
        build_pilot_index(build_authority, spec, windows, tmp_path / "replayed-index",
                          authority_revalidator=_same_authority)
    assert not (tmp_path / "replayed-index").exists()
    assert build_authority.run_budget.snapshot().window_count == 1


def test_retrieval_refuses_when_authority_is_revoked_after_build(tmp_path):
    _profile, _build_authority, retrieval_authority, _build, authenticated, *_ = _setup(tmp_path)
    with pytest.raises(PilotIndexError, match="PILOT_AUTHORITY_NO_LONGER_VALID"):
        retrieve_pilot_index(
            authenticated, object(), "synthetic query", retrieval_authority,
            authority_revalidator=lambda _authority: (_ for _ in ()).throw(ValueError("revoked")),
        )
    state = retrieval_authority.run_budget.snapshot()
    assert state.terminal
    assert state.stop_reason == "AUTHORITY_REVALIDATION_FAILED"


@pytest.mark.parametrize("failure", ["expired", "issuer-status-unavailable"])
def test_retrieval_revalidates_current_status_after_index_seal(tmp_path, failure):
    from vip_fvs.pilot_authority import PilotAuthorityUnavailable

    _profile, _build_authority, retrieval_authority, _build, authenticated, *_ = _setup(tmp_path)

    def current_status(authority):
        if type(authority) is PilotRetrievalAuthority:
            if failure == "expired":
                raise PilotIndexError("expired")
            raise PilotAuthorityUnavailable("current issuer status is unavailable")
        return authority

    with pytest.raises(PilotIndexError, match="PILOT_AUTHORITY_NO_LONGER_VALID"):
        retrieve_pilot_index(authenticated, object(), "synthetic query", retrieval_authority,
                             authority_revalidator=current_status)
    state = retrieval_authority.run_budget.snapshot()
    assert state.terminal
    assert state.refusal_count >= 1


def test_run_clock_begins_at_build_authorization_and_stops_expired_bootstrap(tmp_path, monkeypatch):
    import vip_fvs.pilot_authority as authority_module
    import vip_fvs.pilot_index as index_module

    clock = [1_000_000]
    monkeypatch.setattr(authority_module.time, "monotonic_ns", lambda: clock[0])
    original_append = index_module.append_video_window
    admissions = []

    def expire_during_window_write(*args, **kwargs):
        original_append(*args, **kwargs)
        clock[0] += 61_000_000_000

    monkeypatch.setattr(index_module, "append_video_window", expire_during_window_write)
    monkeypatch.setattr(index_module, "publish_pilot_video_admission",
                        lambda *args, **kwargs: admissions.append("published"))
    with pytest.raises(ValueError, match="MAX_RUNTIME_SECONDS_EXCEEDED"):
        _setup(tmp_path)
    assert admissions == []
    budget = next(value for key, value in _RUN_BUDGETS.items() if key.startswith("pilot-phase:"))
    state = budget.snapshot()
    assert state.window_count == 1
    assert state.terminal
    assert state.stop_reason == "MAX_RUNTIME_SECONDS_EXCEEDED"


def test_runtime_expiring_during_shared_ranking_cannot_publish_result(tmp_path, monkeypatch):
    from vip_fvs import pilot_authority, video_retrieval

    _profile, build_authority, retrieval_authority, _build, authenticated, *_ = _setup(tmp_path)
    budget = retrieval_authority.run_budget
    clock = [budget.started_monotonic_ns + 1]
    monkeypatch.setattr(pilot_authority.time, "monotonic_ns", lambda: clock[0])

    def expire_during_ranking(*_args, **_kwargs):
        clock[0] += 61_000_000_000
        return ()

    monkeypatch.setattr(video_retrieval, "_score_video_window_snapshot", expire_during_ranking)
    point_profile = replace(_profile, profile_id="r231-pilot-point")
    token = verify_index_preconstruction(build_authority, authenticated, "synthetic query",
                                         authority_revalidator=_same_authority)
    runtime = load_model_free_index_runtime(build_authority, authenticated, token,
                                            "synthetic query", (point_profile, _profile),
                                            authority_revalidator=_same_authority)
    with pytest.raises(ValueError, match="MAX_RUNTIME_SECONDS_EXCEEDED"):
        retrieve_pilot_index(authenticated, runtime, "synthetic query", retrieval_authority,
                             authority_revalidator=_same_authority)
    assert budget.snapshot().terminal
    assert budget.snapshot().query_invocations == 1


def test_authenticated_snapshot_handle_rejects_ordinary_attribute_substitution(tmp_path):
    _profile, _build_authority, _retrieval_authority, _build, authenticated, *_ = _setup(tmp_path)
    replacement = object()
    with pytest.raises(AttributeError, match="immutable"):
        authenticated.snapshot = replacement


def test_retrieval_rejects_runtime_with_matching_descriptive_attributes(tmp_path):
    from types import SimpleNamespace

    profile, build_authority, retrieval_authority, _build, authenticated, *_ = _setup(tmp_path)
    calls = []
    unchecked = SimpleNamespace(
        authority_sha256=build_authority.digest,
        video_runtime=SimpleNamespace(profile=profile,
                                      embed_texts=lambda _queries: calls.append("encoded") or
                                      np.asarray([[1.0, 0.0]], dtype=np.float32)),
    )
    with pytest.raises(PilotIndexError, match="PILOT_MODEL_FREE_RUNTIME_REQUIRED"):
        retrieve_pilot_index(authenticated, unchecked, "synthetic query", retrieval_authority,
                             authority_revalidator=_same_authority)
    assert calls == []
