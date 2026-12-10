from __future__ import annotations

from dataclasses import replace
import hashlib

import numpy as np
import pytest

from persistent_local_index.video_persistence import (
    PilotAdmissionTrustExpectation, VideoBuildSpec, build_video_identity,
    read_admitted_video_revision, video_revision_paths,
)
from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt, ordered_video_window_fingerprint
from vip_fvs.local_semantic import SyntheticEG2Profile, resolve_synthetic_eg2_runtime
from gate0.canonical_json import canonical_bytes
from vip_fvs.pilot_authority import (
    IssuerStatus, PilotTrustSnapshot, PILOT_PHASE_SCHEMA_VERSION,
    PILOT_PHASE_SIGNATURE_DOMAIN, verify_pilot_build_authority,
    verify_pilot_retrieval_authority,
)
from vip_fvs.pilot_index import (
    PilotIndexError, PilotWindowInput, authenticate_pilot_index, build_pilot_index,
    load_model_free_index_runtime, retrieve_pilot_index, verify_index_preconstruction,
)
from vip_fvs.pilot_index import _RUN_STATES, _RUN_STATES_LOCK
from vip_fvs.source_authority.contracts import TrustAnchor, fingerprint_public_key
from vip_fvs.source_authority.signature_check import TrustStore


_KEY = b"r231-pilot-index-test-key"
_NOW = "2026-12-10T12:00:00Z"


@pytest.fixture(autouse=True)
def _isolated_pilot_run_registry():
    with _RUN_STATES_LOCK:
        _RUN_STATES.clear()
    yield
    with _RUN_STATES_LOCK:
        _RUN_STATES.clear()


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


def _setup(tmp_path):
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
        "representation": {"profile_fingerprint": profile.profile_fingerprint},
        "limits": {"max_assets": 1, "max_windows": 1, "max_queries": 2,
                   "max_runtime_seconds": 60},
        "queries": {"query_sha256": hashlib.sha256(b"synthetic query").hexdigest()},
        "handling": {"retention_until": "2026-12-11T00:00:00Z", "recipients": ["synthetic-test"]},
    }
    envelope, trust = _sign(base)
    build_authority = verify_pilot_build_authority(envelope,
        expected_digest=hashlib.sha256(canonical_bytes(base)).hexdigest(), trust_snapshot=trust,
        now=_NOW, expected_payload=base)
    build = build_pilot_index(build_authority, spec,
        (PilotWindowInput(window, receipt, tuple(expected["occurrence_bindings"]),
                          np.asarray([1.0, 0.0], dtype=np.float32)),), tmp_path / "isolated-index")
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
    authenticated = authenticate_pilot_index(build, retrieval_authority)
    return profile, build_authority, retrieval_authority, build, authenticated


def test_pilot_only_receipt_is_not_ordinary_admission(tmp_path):
    _profile, _build_authority, _retrieval_authority, build, authenticated = _setup(tmp_path)
    assert authenticated.snapshot.generation_id == build.identity.video_generation_id
    with pytest.raises(ValueError, match="TRUST_EXPECTATION_REQUIRED"):
        read_admitted_video_revision(build.paths, PilotAdmissionTrustExpectation(
            build.identity.video_generation_id, build.identity.video_revision_id,
            build.admission_receipt_sha256, "a" * 64,
        ))
    assert build.admission_receipt["schema_id"] == "vip07.pilot-video-admission-receipt.v1"


def test_tampered_pilot_artifact_fails_authentication(tmp_path):
    _profile, _build_authority, retrieval_authority, build, _authenticated = _setup(tmp_path)
    build.paths.vectors.write_bytes(build.paths.vectors.read_bytes() + b"tamper")
    with pytest.raises(PilotIndexError, match="ARTIFACT_INVENTORY_MISMATCH|SEALED_PAYLOAD_DIGEST"):
        authenticate_pilot_index(build, retrieval_authority)


def test_model_free_lifecycle_uses_shared_ranker_and_keeps_pts(tmp_path, monkeypatch):
    profile, build_authority, retrieval_authority, build, authenticated = _setup(tmp_path)
    token = verify_index_preconstruction(build_authority, authenticated, "synthetic query")
    point_profile = replace(profile, profile_id="r231-pilot-point")
    runtime = load_model_free_index_runtime(build_authority, authenticated, token,
                                            "synthetic query", (point_profile, profile))
    result = retrieve_pilot_index(authenticated, runtime, "synthetic query", retrieval_authority)
    assert result.qualifying is False
    assert result.evidence_scope == "MODEL_FREE_SYNTHETIC_FIXTURE"
    assert len(result.hits) == 1
    expected = build.identity.expected_coverage[0]
    hit = result.hits[0]
    assert (hit.start_pts, hit.end_pts_exclusive, hit.timebase_num, hit.timebase_den) == (
        expected["start_pts"], expected["end_pts_exclusive"], expected["timebase_num"], expected["timebase_den"]
    )


def test_reconstructing_reader_does_not_reset_query_budget(tmp_path):
    _profile, build_authority, retrieval_authority, build, authenticated = _setup(tmp_path)
    token = verify_index_preconstruction(build_authority, authenticated, "synthetic query")
    point_profile = replace(_profile, profile_id="r231-pilot-point")
    runtime = load_model_free_index_runtime(build_authority, authenticated, token,
                                            "synthetic query", (point_profile, _profile))
    retrieve_pilot_index(authenticated, runtime, "synthetic query", retrieval_authority)
    retrieve_pilot_index(authenticated, runtime, "synthetic query", retrieval_authority)
    reconstructed = authenticate_pilot_index(build, retrieval_authority)
    with pytest.raises(PilotIndexError, match="PILOT_QUERY_LIMIT_EXCEEDED"):
        retrieve_pilot_index(reconstructed, runtime, "synthetic query", retrieval_authority)
