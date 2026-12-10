from __future__ import annotations

from copy import deepcopy
import hashlib

from gate0.canonical_json import canonical_bytes
from test_eg2_candidate_identity import _operational_record, _signed_operational_fixture
from test_pilot_index import _NOW, _setup as synthetic_phase_setup, _sign
from test_pilot_runtime import _setup as qualified_runtime_setup
from vip_fvs.pilot_authority import verify_pilot_build_authority
from vip_fvs.pilot_runtime import (
    _authority_build_index_identity,
    _authority_runtime_identity,
    issue_runtime_authority_from_pilot_build,
)
from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding


def _test_only_build_projection(tmp_path):
    _profile, _unused_build, _unused_retrieval, _build, _auth, spec, _windows, _env, _trust, phase_payload = (
        synthetic_phase_setup(tmp_path, include_authority_evidence=True)
    )
    binding, _direct_identity, profiles, _receipt = qualified_runtime_setup()
    record = _operational_record(evidence_namespace="/tmp/r248-output-proof-test")
    record.update({
        "point_profile_id": "vip07-real-eg2-point-direct-modality-v2",
        "point_profile_fingerprint": profiles[0].profile_fingerprint,
        "video_profile_id": "vip07-real-eg2-video-direct-modality-v2",
        "video_profile_fingerprint": profiles[1].profile_fingerprint,
        "video_space_id": phase_payload["planned_index"]["identity"]["space_id"],
        "video_generation_id": phase_payload["planned_index"]["identity"]["generation_id"],
        "video_revision_id": phase_payload["planned_index"]["identity"]["revision_id"],
        "fixture_inventory_sha256": phase_payload["planned_index"]["identity"]["declared_inventory_sha256"],
        "expected_coverage_sha256": phase_payload["planned_index"]["identity"]["expected_coverage_sha256"],
    })
    record["operational_execution"]["qualification_evidence"]["technical_identity_sha256"] = (
        phase_payload["representation"]["technical_identity_sha256"]
    )
    record["operational_execution"]["source_workload"]["authorization_refs"] = [
        item["authorization_ref"] for item in phase_payload["corpus"]["assets"]
    ]
    phase_payload = deepcopy(phase_payload)
    phase_payload["representation"].update({
        "profile_fingerprint": profiles[1].profile_fingerprint,
        "technical_identity_sha256": record["operational_execution"]["qualification_evidence"][
            "technical_identity_sha256"
        ],
    })
    envelope, trust = _sign(phase_payload)
    build = verify_pilot_build_authority(
        envelope, expected_digest=hashlib.sha256(canonical_bytes(phase_payload)).hexdigest(),
        trust_snapshot=trust, now=_NOW, expected_payload=phase_payload,
    )
    record["operational_execution"]["build_authority"]["envelope_sha256"] = build.digest
    operational_record, _payload, _env, _digest, _trust, _current, release = _signed_operational_fixture(
        record=record,
    )
    return build, EG2CandidatePrecallBinding.from_mapping(operational_record), release, profiles


def test_build_runtime_projection_is_nonqualifying_and_reuses_phase_budget(tmp_path):
    build, binding, release, profiles = _test_only_build_projection(tmp_path)

    projected = issue_runtime_authority_from_pilot_build(
        build, binding, release,
        technical_identity_sha256=build.payload["representation"]["technical_identity_sha256"],
        profiles=profiles,
    )

    assert projected.authority_sha256 == build.digest
    assert projected.run_budget is build.run_budget
    assert projected.phase_build_authority is build
    assert projected.test_only is True
    _authority_runtime_identity(projected, binding.canonical_record(), profiles)
    _authority_build_index_identity(projected, binding.canonical_record())
