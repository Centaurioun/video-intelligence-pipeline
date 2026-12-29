from __future__ import annotations

import base64
import hashlib
import json
from functools import partial
from datetime import datetime, timedelta, timezone
from dataclasses import replace
from pathlib import Path
from contextvars import copy_context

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


def _verified_build_for_video_identity(identity):
    from tests.vip_fvs.unit.test_pilot_index import _NOW, _sign
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.pilot_authority import PILOT_PHASE_SCHEMA_VERSION, verify_pilot_build_authority
    from vip_fvs.source_authority.contracts import fingerprint_public_key

    payload = {
        "schema_version": PILOT_PHASE_SCHEMA_VERSION, "phase": "BUILD",
        "authority_id": "r242-bounded-synthetic-build", "issuer_ref": "r231-test",
        "issuer_fingerprint": fingerprint_public_key(b"r231-pilot-index-test-key"),
        "issued_at": _NOW, "expires_at": "2026-12-10T13:00:00Z", "status_ref": "r231-status",
        "operation": "PILOT_BUILD",
        "corpus": {"assets": [{key: item[key] for key in ("source_sha256", "source_revision_id", "authorization_ref")}
                                for item in identity.declared_inventory],
                   "declared_inventory_sha256": identity.declared_inventory_sha256,
                   "rights_evidence_digest": "f" * 64},
        "sampling": {key: identity.policy[key] for key in (
            "window_construction_id", "sampling_policy_id", "sampling_policy_version",
        )},
        "planned_index": {"identity": {
            "generation_id": identity.video_generation_id, "revision_id": identity.video_revision_id,
            "space_id": identity.video_space_id, "policy_id": identity.video_policy_id,
            "declared_inventory_sha256": identity.declared_inventory_sha256,
            "expected_coverage_sha256": identity.expected_coverage_sha256,
        }, "window_fingerprints": [item["window_fingerprint"] for item in identity.expected_coverage]},
        "representation": {"profile_fingerprint": identity.runtime_identity,
                           "technical_identity_sha256": "e" * 64},
        "limits": {"max_assets": len(identity.declared_inventory), "max_windows": len(identity.expected_coverage),
                   "max_queries": 1, "max_runtime_seconds": 60},
        "queries": {"query_sha256": hashlib.sha256(b"synthetic query").hexdigest()},
        "handling": {"retention_until": "2026-12-11T00:00:00Z", "recipients": ["synthetic-test"]},
    }
    envelope, trust = _sign(payload)
    authority = verify_pilot_build_authority(
        envelope, expected_digest=hashlib.sha256(canonical_bytes(payload)).hexdigest(),
        trust_snapshot=trust, now=_NOW, expected_payload=payload,
    )
    return authority, payload, _sign


def _canonical_digest(record):
    data = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    return hashlib.sha256(data).hexdigest()


def _operational_record(*, evidence_namespace="/tmp/r234-test"):
    record = _record()
    record.update({
        "schema_id": "vip07.eg2-operational-pilot-binding.v1",
        "task_id": "VIP07-R234-OPERATIONAL-LOADER-AUTHORITY-AND-PILOT-EXECUTION-BOUNDARY",
        "campaign_id": "vip07-r234-pilot-test",
        "operational_scope": "REAL_EG2_PILOT",
        "attempt_id": "r234-test-attempt",
        "output_root": "/evidence/r234-test-attempt",
        "operational_execution": {
            "qualification_evidence": {
                "receipt_raw_sha256": "1" * 64, "receipt_canonical_sha256": "2" * 64,
                "historical_binding_sha256": "3" * 64, "technical_identity_sha256": "4" * 64,
            },
            "build_authority": {
                "envelope_sha256": "5" * 64, "operation": "BUILD", "source_commit": "a" * 40,
                "source_tree": "b" * 40, "source_implementation_digests": {
                    "local_semantic": "c" * 64, "model_loader": "d" * 64,
                    "qualification": "e" * 64, "observer": "f" * 64,
                },
            },
            "release": {
                "release_sha256": "6" * 64, "issuer_id": "test-issuer",
                "operational_scope_sha256": "8" * 64,
                "status_snapshot_sha256": "7" * 64, "valid_from": "2026-12-10T00:00:00Z",
                "expires_at": "2026-12-10T23:00:00Z", "revoked": False, "test_only": True,
            },
            "source_workload": {
                "source_id": "source-test", "corpus_id": "corpus-test",
                "authorization_refs": ["source-prep-test"], "workload_sha256": "8" * 64,
                "reservation_id": "reservation-test", "evidence_namespace": evidence_namespace,
            },
            "execution": {"command": ["python", "-m", "pilot"], "configuration_sha256": "9" * 64,
                          "operational_validator_sha256": "0" * 64},
        },
    })
    from vip_fvs import eg2_candidate_identity as identity
    record["operational_execution"]["execution"]["operational_validator_sha256"] = hashlib.sha256(
        Path(identity.__file__).read_bytes()
    ).hexdigest()
    record["operational_execution"]["release"]["operational_scope_sha256"] = identity.operational_scope_sha256(record)
    return record


class AcceptOperationalTestSignature:
    def verify(self, public_key: bytes, message: bytes, signature: bytes) -> bool:
        assert public_key == b"synthetic-test-key"
        from vip_fvs.pilot_authority import PILOT_OPERATIONAL_RELEASE_DOMAIN
        assert message.startswith(PILOT_OPERATIONAL_RELEASE_DOMAIN)
        assert signature == b"operational-test-signature"
        return True


def _operational_test_trust(payload, *, status="ACTIVE"):
    from vip_fvs.pilot_authority import IssuerStatus, PilotTrustSnapshot
    from vip_fvs.source_authority.contracts import TrustAnchor, fingerprint_public_key
    from vip_fvs.source_authority.signature_check import TrustStore

    key = b"synthetic-test-key"
    fingerprint = fingerprint_public_key(key)
    issuer = payload["issuer_ref"]
    return PilotTrustSnapshot(
        TrustStore({issuer: TrustAnchor(issuer, fingerprint, key)}, AcceptOperationalTestSignature()),
        {issuer: IssuerStatus(issuer, fingerprint, payload["status_ref"], status, payload["issued_at"])},
    )


def _signed_operational_fixture(*, status="ACTIVE", claim_overrides=None, record=None,
                                evidence_namespace=None):
    from gate0.canonical_json import canonical_bytes
    import vip_fvs.pilot_authority as authority
    from vip_fvs.pilot_authority import (
        IssuerStatus, PilotTrustSnapshot, verify_pilot_operational_release,
    )
    from vip_fvs.source_authority.contracts import TrustAnchor, fingerprint_public_key
    from vip_fvs.source_authority.signature_check import TrustStore

    record = _operational_record(evidence_namespace=evidence_namespace or "/tmp/r234-test") if record is None else record
    key = b"synthetic-test-key"
    fingerprint = fingerprint_public_key(key)
    now = datetime.now(timezone.utc).replace(microsecond=0)
    now_text = now.isoformat().replace("+00:00", "Z")
    expires_text = (now + timedelta(days=2)).isoformat().replace("+00:00", "Z")
    status_row = IssuerStatus("test-issuer", fingerprint, "status-r234", status, now_text)
    trust = PilotTrustSnapshot(
        TrustStore({"test-issuer": TrustAnchor("test-issuer", fingerprint, key)},
                   AcceptOperationalTestSignature()),
        {"test-issuer": status_row},
    )
    current_trust = [trust]
    execution = record["operational_execution"]
    build = execution["build_authority"]
    workload = execution["source_workload"]
    run = execution["execution"]
    representation_fields = {
        "model_revision", "model_inventory_sha256", "weights_sha256", "processor_digest",
        "tokenizer_inventory_sha256", "runtime_lock_sha256", "package_set_sha256",
        "lexical_interpreter", "lexical_interpreter_sha256", "runtime_identity", "environment_prefix",
        "model_root", "python_version", "platform", "device", "weight_dtype",
        "effective_modality_config_sha256", "point_profile_id", "point_profile_fingerprint",
        "video_profile_id", "video_profile_fingerprint", "point_space_id", "point_generation_id",
        "point_revision_id", "point_config_sha256", "video_space_id", "video_generation_id",
        "video_revision_id", "video_config_sha256",
    }
    representation_identity = {key: record[key] for key in representation_fields}
    execution_identity = {
        "command": run["command"], "configuration_sha256": run["configuration_sha256"],
        "operational_validator_sha256": run["operational_validator_sha256"],
    }
    source_window_authorization = {
        key: workload[key] for key in ("source_id", "corpus_id", "authorization_refs", "workload_sha256")
    }
    payload = {
        "schema_version": authority.PILOT_OPERATIONAL_RELEASE_SCHEMA,
        "release_id": "r234-test-release", "issuer_ref": "test-issuer",
        "issuer_fingerprint": fingerprint, "issued_at": now_text,
        "valid_from": now_text, "expires_at": expires_text,
        "status_ref": "status-r234", "status_snapshot_sha256": "0" * 64,
        "operational_scope_sha256": "0" * 64, "operation": "BUILD",
        "build_authority_sha256": build["envelope_sha256"], "source_id": workload["source_id"],
        "corpus_id": workload["corpus_id"], "authorization_refs": workload["authorization_refs"],
        "workload_sha256": workload["workload_sha256"], "attempt_id": record["attempt_id"],
        "reservation_id": workload["reservation_id"], "evidence_namespace": workload["evidence_namespace"],
        "source_commit": build["source_commit"], "source_tree": build["source_tree"],
        "source_implementation_digests": build["source_implementation_digests"],
        "operational_validator_sha256": run["operational_validator_sha256"],
        "execution_identity_sha256": hashlib.sha256(
            b"VIP07:EG2-EXECUTION-IDENTITY:v1\x00" + canonical_bytes(execution_identity)
        ).hexdigest(),
        "runtime_representation_identity_sha256": hashlib.sha256(
            b"VIP07:EG2-RUNTIME-REPRESENTATION-IDENTITY:v1\x00" + canonical_bytes(representation_identity)
        ).hexdigest(),
        "source_window_authorization_sha256": hashlib.sha256(
            b"VIP07:EG2-SOURCE-WINDOW-AUTHORIZATION:v1\x00" + canonical_bytes(source_window_authorization)
        ).hexdigest(),
        "resource_ceilings": record["resource_ceilings"],
        "resource_ceilings": record["resource_ceilings"],
    }
    record["operational_execution"]["release"]["valid_from"] = now_text
    record["operational_execution"]["release"]["expires_at"] = expires_text
    for claim, value in (claim_overrides or {}).items():
        payload[claim] = value
    payload["status_snapshot_sha256"] = hashlib.sha256(canonical_bytes(
        authority._operational_release_status_snapshot(payload, trust)
    )).hexdigest()
    record["operational_execution"]["release"]["status_snapshot_sha256"] = payload["status_snapshot_sha256"]
    from vip_fvs.eg2_candidate_identity import operational_scope_sha256
    scope_digest = operational_scope_sha256(record)
    payload["operational_scope_sha256"] = scope_digest
    record["operational_execution"]["release"]["operational_scope_sha256"] = scope_digest
    assert hashlib.sha256(canonical_bytes(
        authority._operational_release_status_snapshot(payload, trust)
    )).hexdigest() == payload["status_snapshot_sha256"]
    envelope = canonical_bytes({
        "algorithm": "ECDSA_P256_SHA256", "payload": payload,
        "signature": base64.b64encode(b"operational-test-signature").decode("ascii"),
    })
    digest = hashlib.sha256(canonical_bytes(payload)).hexdigest()
    proof = verify_pilot_operational_release(
        envelope, expected_digest=digest, trust_snapshot=trust, now=now_text,
        expected_payload=payload, current_trust_snapshot=lambda: current_trust[0],
    )
    record["operational_execution"]["release"]["release_sha256"] = digest
    record["operational_execution"]["release"]["test_only"] = proof.test_only
    return record, payload, envelope, digest, trust, current_trust, proof


def _scope_callbacks(proof, reservation_dir):
    import vip_fvs.pilot_authority as authority

    return (
        partial(authority.revalidate_operational_release_status, proof),
        partial(authority.consume_operational_reservation, reservation_dir=str(reservation_dir)),
    )


def _reserve_attempt(record, tmp_path):
    from vip_fvs.pilot_execution import PilotAttemptRunner
    from vip_fvs.eg2_candidate_identity import (
        operational_execution_identity_sha256, operational_runtime_representation_identity_sha256,
    )

    execution = record["operational_execution"]["execution"]
    workload = record["operational_execution"]["source_workload"]
    reservation_dir = Path(workload["evidence_namespace"])
    reservation_dir.mkdir(parents=True, exist_ok=True)
    release = record["operational_execution"]["release"]
    command_sha256 = hashlib.sha256(json.dumps(
        execution["command"], separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii")).hexdigest()
    PilotAttemptRunner._reserve(reservation_dir / f"{record['attempt_id']}.json", {
        "schema_id": "vip07.pilot-attempt.v1", "attempt_id": record["attempt_id"],
        "input_sha256": workload["workload_sha256"],
        "config_sha256": execution["configuration_sha256"],
        "command_sha256": command_sha256,
        "status": "RUNNING", "evidence_root_sha256": hashlib.sha256(
            __import__("os").fsencode(str(reservation_dir.resolve(strict=True)))
        ).hexdigest(), "operational_reservation": {
            "reservation_id": workload["reservation_id"], "workload_sha256": workload["workload_sha256"],
            "release_sha256": release["release_sha256"],
            "execution_command": execution["command"],
            "configuration_sha256": execution["configuration_sha256"],
            "execution_identity_sha256": operational_execution_identity_sha256(record),
            "build_authority_sha256": record["operational_execution"]["build_authority"]["envelope_sha256"],
            "evidence_namespace": workload["evidence_namespace"],
            "runtime_representation_identity_sha256": operational_runtime_representation_identity_sha256(record),
        },
    })
    return reservation_dir


def _operational_expected(record):
    expected = dict(record)
    expected.pop("operational_execution")
    for section, values in record["operational_execution"].items():
        if section == "release":
            continue
        for key, value in values.items():
            expected[f"operational_execution.{section}.{key}"] = value
    return expected




def test_precall_binding_canonical_digest_is_stable_and_closed():
    from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding

    first = EG2CandidatePrecallBinding.from_mapping(_record())
    second = EG2CandidatePrecallBinding.from_mapping(json.loads(json.dumps(_record())))
    assert first.sha256 == second.sha256 == _canonical_digest(_record())


def test_operational_pilot_binding_is_closed_and_domain_separated():
    from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding

    record = _operational_record()
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    assert binding.canonical_record() == record
    assert binding.sha256 == _canonical_digest(record)
    record["operational_execution"]["ambient_override"] = True
    with pytest.raises(ValueError, match="EG2_PRECALL_BINDING_INVALID:OPERATIONAL_FIELDS"):
        EG2CandidatePrecallBinding.from_mapping(record)


def test_operational_resource_ceilings_are_independent_strict_and_closed():
    from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding, operational_scope_sha256

    record = _operational_record()
    record["resource_ceilings"] = {
        "max_model_loads": 1, "max_encoded_inputs": 3, "max_wall_clock_seconds": 12,
        "max_rss_bytes": 1024, "max_mps_driver_bytes": 2048, "max_temp_bytes": 512,
    }
    record["operational_execution"]["release"]["operational_scope_sha256"] = operational_scope_sha256(record)
    EG2CandidatePrecallBinding.from_mapping(record)

    for bad_value in (True, 0, -1, 1.5):
        invalid = json.loads(json.dumps(record))
        invalid["resource_ceilings"]["max_temp_bytes"] = bad_value
        invalid["operational_execution"]["release"]["operational_scope_sha256"] = operational_scope_sha256(invalid)
        with pytest.raises(ValueError, match="RESOURCE_CEILINGS"):
            EG2CandidatePrecallBinding.from_mapping(invalid)

    invalid = json.loads(json.dumps(record))
    invalid["resource_ceilings"]["max_model_loads"] = 2
    invalid["operational_execution"]["release"]["operational_scope_sha256"] = operational_scope_sha256(invalid)
    with pytest.raises(ValueError, match="RESOURCE_CEILINGS"):
        EG2CandidatePrecallBinding.from_mapping(invalid)

    invalid = json.loads(json.dumps(record))
    invalid["resource_ceilings"]["unapproved"] = 1
    with pytest.raises(ValueError, match="RESOURCE_CEILINGS"):
        EG2CandidatePrecallBinding.from_mapping(invalid)


def test_operational_scope_projection_has_exact_release_exclusions_and_domain():
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.eg2_candidate_identity import (
        _OPERATIONAL_SCOPE_DOMAIN, _operational_scope_projection, operational_scope_sha256,
    )

    record = _operational_record()
    projection = _operational_scope_projection(record)
    assert projection["operational_execution"]["release"] == {
        "issuer_id": "test-issuer", "status_snapshot_sha256": "7" * 64,
    }
    assert operational_scope_sha256(record) == hashlib.sha256(
        _OPERATIONAL_SCOPE_DOMAIN + canonical_bytes(projection)
    ).hexdigest()
    excluded_change = json.loads(json.dumps(record))
    release = excluded_change["operational_execution"]["release"]
    release.update({"release_sha256": "0" * 64, "valid_from": "2026-12-09T00:00:00Z",
                    "expires_at": "2026-12-13T00:00:00Z", "revoked": True, "test_only": False})
    assert operational_scope_sha256(excluded_change) == operational_scope_sha256(record)
    included_change = json.loads(json.dumps(record))
    included_change["operational_execution"]["source_workload"]["source_id"] = "different-source"
    assert operational_scope_sha256(included_change) != operational_scope_sha256(record)


def test_operational_scope_tampering_refuses_before_load():
    from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding

    record = _operational_record()
    record["operational_execution"]["source_workload"]["source_id"] = "tampered-source"
    with pytest.raises(ValueError, match="OPERATIONAL_SCOPE_DIGEST"):
        EG2CandidatePrecallBinding.from_mapping(record)


def test_r239_identity_claim_digests_use_exact_domains_and_projections():
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.eg2_candidate_identity import (
        _RUNTIME_REPRESENTATION_FIELDS, operational_execution_identity_sha256,
        operational_runtime_representation_identity_sha256,
        operational_source_window_authorization_sha256,
    )

    record = _operational_record()
    execution = record["operational_execution"]["execution"]
    execution_projection = {
        "command": execution["command"],
        "configuration_sha256": execution["configuration_sha256"],
        "operational_validator_sha256": execution["operational_validator_sha256"],
    }
    runtime_projection = {key: record[key] for key in _RUNTIME_REPRESENTATION_FIELDS}
    workload = record["operational_execution"]["source_workload"]
    source_projection = {key: workload[key] for key in
                         ("source_id", "corpus_id", "authorization_refs", "workload_sha256")}
    assert operational_execution_identity_sha256(record) == hashlib.sha256(
        b"VIP07:EG2-EXECUTION-IDENTITY:v1\x00" + canonical_bytes(execution_projection)
    ).hexdigest()
    assert operational_runtime_representation_identity_sha256(record) == hashlib.sha256(
        b"VIP07:EG2-RUNTIME-REPRESENTATION-IDENTITY:v1\x00" + canonical_bytes(runtime_projection)
    ).hexdigest()
    assert operational_source_window_authorization_sha256(record) == hashlib.sha256(
        b"VIP07:EG2-SOURCE-WINDOW-AUTHORIZATION:v1\x00" + canonical_bytes(source_projection)
    ).hexdigest()

    changed_limits = json.loads(json.dumps(record))
    changed_limits["resource_ceilings"]["max_temp_bytes"] += 1
    assert operational_runtime_representation_identity_sha256(changed_limits) == \
        operational_runtime_representation_identity_sha256(record)
    changed_runtime = json.loads(json.dumps(record))
    changed_runtime["environment_prefix"] += "/different"
    assert operational_runtime_representation_identity_sha256(changed_runtime) != \
        operational_runtime_representation_identity_sha256(record)


@pytest.mark.parametrize("claim", [
    "execution_identity_sha256", "runtime_representation_identity_sha256",
    "source_window_authorization_sha256", "build_authority_sha256", "resource_ceilings",
])
def test_r239_release_claim_mismatch_refuses_before_consumption_or_constructor(claim, tmp_path):
    import vip_fvs.pilot_runtime as runtime
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding, operational_release_scope, validate_trusted_precall_binding,
    )

    if claim == "resource_ceilings":
        override = json.loads(json.dumps(_operational_record()["resource_ceilings"]))
        override["max_temp_bytes"] += 1
    else:
        override = "0" * 64
    record, _payload, _envelope, _digest, _trust, _current, proof = _signed_operational_fixture(
        claim_overrides={claim: override}, evidence_namespace=str(tmp_path / "r239-evidence"),
    )
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    revalidate, consume = _scope_callbacks(proof, _reserve_attempt(record, tmp_path))
    constructors = []
    with pytest.raises(ValueError, match="EG2_OPERATIONAL_RELEASE_MISMATCH"):
        with operational_release_scope(
            binding, status_revalidator=revalidate, consume_reservation=consume,
            now_utc=lambda: datetime.now(timezone.utc),
            _test_only_harness_token=runtime._TEST_ONLY_FAKE_CONSTRUCTOR_SCOPE_TOKEN,
        ):
            validate_trusted_precall_binding(
                binding, expected_digest=binding.sha256, expected_values=_operational_expected(record),
                before_load=lambda: constructors.append(True),
            )
    assert constructors == []


def test_operational_status_comes_only_from_signed_test_proof_and_is_immutable():
    import vip_fvs.pilot_authority as authority
    from vip_fvs.eg2_candidate_identity import issue_verified_operational_release_status
    from vip_fvs.pilot_authority import PilotAuthorityError

    record, _payload, _envelope, _digest, _trust, _current, proof = _signed_operational_fixture()
    issued = issue_verified_operational_release_status(
        proof, verifier=authority.verify_operational_release_snapshot,
    )
    assert issued.test_only is True
    with pytest.raises((AttributeError, TypeError)):
        issued.release_sha256 = "0" * 64
    with pytest.raises(ValueError, match="EG2_OPERATIONAL_RELEASE_UNVERIFIED"):
        issue_verified_operational_release_status(
            record, verifier=authority.verify_operational_release_snapshot,
        )
    with pytest.raises(PilotAuthorityError, match="verified operational release proof required"):
        authority.verify_operational_release_snapshot(record)
    with pytest.raises(PilotAuthorityError, match="test-only operational proof"):
        authority.verify_actual_pilot_operational_authority(proof)


@pytest.mark.parametrize("mutation", ["expired", "revoked", "inactive-issuer", "release-mismatch",
                                      "binding-mismatch", "validator-source-mismatch"])
def test_operational_binding_requires_current_independent_release_before_loader(mutation, tmp_path):
    import vip_fvs.pilot_authority as authority
    import vip_fvs.pilot_runtime as runtime
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding, operational_release_scope, validate_trusted_precall_binding,
    )

    record, payload, _envelope, _digest, trust, current_trust, proof = _signed_operational_fixture(
        evidence_namespace=str(tmp_path / "r239-evidence"),
    )
    if mutation == "validator-source-mismatch":
        record["operational_execution"]["execution"]["operational_validator_sha256"] = "0" * 64
        from vip_fvs.eg2_candidate_identity import operational_scope_sha256
        record["operational_execution"]["release"]["operational_scope_sha256"] = operational_scope_sha256(record)
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    now = datetime.fromisoformat(payload["valid_from"].replace("Z", "+00:00"))
    expected = _operational_expected(record)
    if mutation == "expired":
        now = datetime.fromisoformat(payload["expires_at"].replace("Z", "+00:00")) + timedelta(seconds=1)
    elif mutation == "revoked":
        current_trust[0] = type(trust)(trust.trust_store, {
            "test-issuer": type(trust.issuer_status["test-issuer"])(
                "test-issuer", trust.issuer_status["test-issuer"].fingerprint, "status-r234", "REVOKED",
                    datetime.now(timezone.utc).isoformat(),
            )
        })
    elif mutation == "inactive-issuer":
        current_trust[0] = type(trust)(trust.trust_store, {})
    elif mutation == "release-mismatch":
        record["operational_execution"]["release"]["release_sha256"] = "0" * 64
        binding = EG2CandidatePrecallBinding.from_mapping(record)
    elif mutation == "binding-mismatch":
        expected["source_tree"] = "0" * 40
    calls = []
    revalidate, consume = _scope_callbacks(proof, _reserve_attempt(record, tmp_path))
    with pytest.raises((ValueError, RuntimeError)):
        with operational_release_scope(
            binding, status_revalidator=revalidate, consume_reservation=consume,
            now_utc=lambda: now, _test_only_harness_token=runtime._TEST_ONLY_FAKE_CONSTRUCTOR_SCOPE_TOKEN,
        ):
            validate_trusted_precall_binding(binding, expected_digest=binding.sha256,
                                             expected_values=expected,
                                             before_load=lambda: calls.append(True))
    assert calls == []


def test_test_only_operational_scope_without_harness_token_fails_before_constructor(tmp_path):
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding, operational_release_scope, validate_trusted_precall_binding,
    )

    record, _payload, _envelope, _digest, _trust, _current, proof = _signed_operational_fixture(
        evidence_namespace=str(tmp_path / "r239-evidence"),
    )
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    expected = _operational_expected(record)
    reservation_dir = _reserve_attempt(record, tmp_path)
    calls = []
    with pytest.raises(ValueError, match="EG2_OPERATIONAL_RELEASE_UNAVAILABLE"):
        validate_trusted_precall_binding(binding, expected_digest=binding.sha256,
                                         expected_values=expected,
                                         before_load=lambda: calls.append(True))
    revalidate, consume = _scope_callbacks(proof, reservation_dir)
    # A caller cannot use a test-only signed proof to authorize an arbitrary
    # before_load callback. The fixed pilot_runtime harness token is required.
    with pytest.raises(ValueError, match="EG2_OPERATIONAL_RELEASE_MISMATCH"):
        with operational_release_scope(
            binding, status_revalidator=revalidate, consume_reservation=consume,
            now_utc=lambda: datetime.now(timezone.utc),
        ):
            validate_trusted_precall_binding(binding, expected_digest=binding.sha256,
                                             expected_values=expected,
                                             before_load=lambda: calls.append(True))
    assert calls == []


_SYNTHETIC_TOKENIZER_FILENAMES = frozenset({
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "spiece.model",
    "tokenizer.model",
    "added_tokens.json",
})


def _synthetic_eg2_artifact_overrides(
    modality: dict[str, object], prompt: str, tokenizer_bytes: bytes,
) -> dict[str, bytes]:
    return {
        "sentence_bert_config.json": json.dumps({"modality_config": modality}).encode("utf-8"),
        "config_sentence_transformers.json": json.dumps({"prompts": {"Retrieval-query": prompt}}).encode("utf-8"),
        "tokenizer.json": tokenizer_bytes,
    }


def _synthetic_tokenizer_inventory_sha256(model_root: Path) -> str:
    rows = [
        {"path": name, "sha256": hashlib.sha256((model_root / name).read_bytes()).hexdigest()}
        for name in sorted(_SYNTHETIC_TOKENIZER_FILENAMES)
        if (model_root / name).is_file()
    ]
    return hashlib.sha256(
        json.dumps(rows, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    ).hexdigest()


def _populate_synthetic_eg2_model_root(
    model_root: Path,
    *,
    modality: dict[str, object],
    prompt: str,
    tokenizer_bytes: bytes = b"test-only loader tokenizer",
):
    from vip_fvs.eg2_model_loader import EG2_REQUIRED_ARTIFACTS, verify_eg2_model_bundle

    model_root.mkdir(parents=True, exist_ok=True)
    overrides = _synthetic_eg2_artifact_overrides(modality, prompt, tokenizer_bytes)
    for rel_path, _ in EG2_REQUIRED_ARTIFACTS:
        target = model_root / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = overrides.get(rel_path, f"synthetic-eg2-artifact:{rel_path}\n".encode("utf-8"))
        target.write_bytes(payload)
    tokenizer_sha = _synthetic_tokenizer_inventory_sha256(model_root)
    bundle = verify_eg2_model_bundle(model_root, _allow_unpinned_digests_for_test=True)
    return bundle, tokenizer_sha


def _fixed_fake_runtime_inputs(tmp_path, *, record=None):
    import torch
    from vip_fvs.eg2_qualification import prepare_direct_modality_index_identities
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow
    from vip_fvs.local_semantic import DirectModalityEG2Identity

    modality = {"text": {"enabled": True}, "message": {"enabled": True}}
    prompt = "task: search result | query: "
    model_root = tmp_path / "fixture-model"
    bundle, tokenizer_sha = _populate_synthetic_eg2_model_root(
        model_root, modality=modality, prompt=prompt,
    )
    effective_sha = hashlib.sha256(json.dumps(
        {"text": modality["text"]}, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode()).hexdigest()
    record = _operational_record() if record is None else json.loads(json.dumps(record))
    record["tokenizer_inventory_sha256"] = tokenizer_sha
    record["effective_modality_config_sha256"] = effective_sha
    identity = DirectModalityEG2Identity(
        record["point_profile_id"], 2, record["model_revision"], record["model_inventory_sha256"],
        record["weights_sha256"], "EmbeddingGemma2Processor", record["processor_digest"], tokenizer_sha,
        effective_sha, record["runtime_lock_sha256"], record["runtime_identity"], record["package_set_sha256"],
        record["lexical_interpreter_sha256"], "point-contract", "d" * 64,
        "Retrieval-query", "search result", prompt, "route-v2", "preprocess-v2", "POINT",
    )
    profiles = _build_direct_modality_eg2_profiles(identity)
    record["point_profile_fingerprint"], record["video_profile_fingerprint"] = (
        profile.profile_fingerprint for profile in profiles
    )
    record["operational_execution"]["release"]["operational_scope_sha256"] = __import__(
        "vip_fvs.eg2_candidate_identity", fromlist=["operational_scope_sha256"]
    ).operational_scope_sha256(record)
    ordered_window = OrderedVideoWindow(
        "9" * 64, 0, 90, 120, 1, 30,
        profiles[1].window_construction_id, profiles[1].sampling_policy_id,
        profiles[1].sampling_policy_version,
        (OrderedVideoFrame("frame-0", 91, "a" * 64, torch.zeros((3, 2, 2))),
         OrderedVideoFrame("frame-1", 92, "b" * 64, torch.ones((3, 2, 2)))),
    )
    _point_spec, _video_spec, video_identity = prepare_direct_modality_index_identities(
        point_profile=profiles[0], video_profile=profiles[1], window=ordered_window,
        video_revision_id=record["video_revision_id"],
    )
    return record, model_root, identity, profiles, ordered_window, video_identity


def _run_fixed_fake_runtime(record, proof, reservation_dir, model_root, identity, profiles, ordered_window):
    from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding
    from vip_fvs.pilot_runtime import run_test_only_operational_fake_constructor

    binding = EG2CandidatePrecallBinding.from_mapping(record)
    result = run_test_only_operational_fake_constructor(
        binding=binding, expected_values=_operational_expected(record), operational_release=proof,
        reservation_dir=reservation_dir, model_root=model_root,
        direct_modality_identity=identity, ordered_windows=(ordered_window,),
    )
    return result


def test_fixed_runtime_harness_uses_one_nonqualifying_fake_constructor(tmp_path):
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.eg2_qualification import prepare_direct_modality_index_identities
    from vip_fvs.video_retrieval import rank_provisional_real_eg2_video_windows
    from persistent_local_index.video_persistence import (
        AdmissionTrustExpectation, append_video_window, begin_video_finalization,
        open_video_revision, read_provisional_real_eg2_video_revision,
        record_provisional_real_eg2_qualification,
        resume_video_finalization, video_revision_paths,
    )

    record, model_root, identity, profiles, ordered_window, video_identity = _fixed_fake_runtime_inputs(tmp_path)
    record["operational_execution"]["source_workload"]["evidence_namespace"] = str(tmp_path / "r234-evidence")
    record, _payload, _envelope, _digest, _trust, _current, proof = _signed_operational_fixture(record=record)
    reservation_dir = _reserve_attempt(record, tmp_path)
    result = _run_fixed_fake_runtime(record, proof, reservation_dir, model_root, identity, profiles, ordered_window)
    assert result.constructor_calls == 1
    assert result.qualifying is False
    assert result.provenance == "TEST_ONLY_FAKE_CONSTRUCTOR"
    assert result.shared_loader_pair is True
    assert result.point_runtime is not result.video_runtime
    assert result.point_runtime.is_test_double is True
    assert result.video_runtime.is_test_double is True
    assert result.video_batch is not None
    assert result.video_batch.vectors.shape == (1, profiles[1].dimension)
    assert len(result.processor_observations) == 1
    video_entries = [row for row in result.model_entry_observations if "video_correspondence" in row]
    assert len(video_entries) == 1
    assert video_entries[0]["video_correspondence"]["matched"] is True

    point_spec, video_spec, video_identity = prepare_direct_modality_index_identities(
        point_profile=profiles[0], video_profile=profiles[1], window=ordered_window,
        video_revision_id="00000000-0000-4000-8000-000000000002",
    )
    video_paths = video_revision_paths(
        tmp_path / "synthetic-video-index", video_identity.video_generation_id,
        video_identity.video_revision_id,
    )
    occurrence_bindings = video_spec.expected_coverage[0]["occurrence_bindings"]
    with open_video_revision(video_paths, video_identity, create=True) as store:
        append_video_window(
            store, ordered_window, result.video_batch.receipts[0], occurrence_bindings,
            result.video_batch.vectors[0],
        )
        begin_video_finalization(store)
    seal = resume_video_finalization(video_paths, video_identity)
    admission, admission_digest = record_provisional_real_eg2_qualification(
        video_paths, seal, trusted_authorization_ref="r240-test-only-nonqualifying",
    )
    trust = AdmissionTrustExpectation(
        video_identity.video_generation_id, video_identity.video_revision_id, admission_digest,
        provisional_qualification=True, expected_qualification_mode="REAL_EG2",
    )
    ranked = rank_provisional_real_eg2_video_windows(
        video_paths, video_identity.video_generation_id, video_identity.video_revision_id,
        trust, result.video_runtime, "synthetic query", top_k=1,
        allow_test_double_for_model_free_harness=True,
    )
    assert admission["decision"] == "PROVISIONAL_QUALIFICATION"
    assert ranked.hits[0].start_pts == 90
    assert ranked.hits[0].timebase_num == 1 and ranked.hits[0].timebase_den == 30
    persisted = read_provisional_real_eg2_video_revision(video_paths, trust)
    assert persisted.generation_id == video_identity.video_generation_id
    assert persisted.revision_id == video_identity.video_revision_id
    assert len(persisted.records) == 1
    assert len(persisted.vectors) == 1
    assert persisted.vectors[0] == result.video_batch.vectors[0].astype("<f4").tobytes()
    from persistent_local_index.video_persistence import _reconcile_pilot_build_to_authenticated_snapshot
    build_authority, build_payload, sign_build = _verified_build_for_video_identity(video_identity)
    reconciled = _reconcile_pilot_build_to_authenticated_snapshot(build_authority, persisted)
    assert reconciled["build_authority_sha256"] == build_authority.digest
    independent_index = hashlib.sha256(canonical_bytes({
        "runtime_identity": persisted.runtime_identity,
        "space": dict(persisted.space), "policy": dict(persisted.policy),
    })).hexdigest()
    independent_coverage = hashlib.sha256(canonical_bytes({
        "declared_inventory": [dict(row) for row in persisted.declared_inventory],
        "expected_coverage": [dict(row) for row in persisted.expected_coverage],
    })).hexdigest()
    expected_output = hashlib.sha256(
        b"VIP07:EG2-EXECUTION-OUTPUT-EVIDENCE:v1\x00" + canonical_bytes({
            "observed_index_representation_sha256": independent_index,
            "observed_inventory_coverage_sha256": independent_coverage,
            "generation_id": persisted.seal["generation_id"],
            "revision_id": persisted.seal["revision_id"],
            "immutable_manifest_sha256": persisted.seal["immutable_manifest_sha256"],
            "logical_records_sha256": persisted.seal["logical_records_sha256"],
            "artifact_inventory": {key: persisted.artifact_commitments[key]
                                   for key in ("manifest", "database", "vectors", "seal")},
        })
    ).hexdigest()
    assert reconciled["observed_inventory_coverage_sha256"] == independent_coverage
    assert reconciled["execution_output_evidence_sha256"] == expected_output

    # Contradictory authorized commitments and observed persisted identities fail independently.
    changed_profile = dict(build_payload)
    changed_profile["representation"] = dict(build_payload["representation"], profile_fingerprint="0" * 64)
    bad_envelope, bad_trust = sign_build(changed_profile)
    from vip_fvs.pilot_authority import verify_pilot_build_authority
    bad_build = verify_pilot_build_authority(
        bad_envelope, expected_digest=hashlib.sha256(canonical_bytes(changed_profile)).hexdigest(),
        trust_snapshot=bad_trust, now="2026-12-10T12:00:00Z", expected_payload=changed_profile,
    )
    with pytest.raises(ValueError, match="PILOT_BUILD_REPRESENTATION_MISMATCH"):
        _reconcile_pilot_build_to_authenticated_snapshot(bad_build, persisted)
    with pytest.raises(ValueError, match="PILOT_BUILD_SNAPSHOT_NOT_AUTHENTICATED"):
        _reconcile_pilot_build_to_authenticated_snapshot(build_authority, replace(persisted, runtime_identity="0" * 64))
    for section, key, value, reason in (
        ("planned_index", "identity", dict(build_payload["planned_index"]["identity"], revision_id="changed-revision"),
         "PILOT_BUILD_INDEX_IDENTITY_MISMATCH"),
        ("corpus", "assets", [{**build_payload["corpus"]["assets"][0], "authorization_ref": "changed-auth"}],
         "PILOT_BUILD_SOURCE_SCOPE_MISMATCH"),
        ("sampling", "sampling_policy_id", "changed-sampling", "PILOT_BUILD_SAMPLING_POLICY_MISMATCH"),
        ("planned_index", "window_fingerprints", ["0" * 64], "PILOT_BUILD_WINDOW_COVERAGE_MISMATCH"),
    ):
        changed = dict(build_payload)
        changed[section] = dict(build_payload[section])
        changed[section][key] = value
        envelope, trust_snapshot = sign_build(changed)
        authority = verify_pilot_build_authority(
            envelope, expected_digest=hashlib.sha256(canonical_bytes(changed)).hexdigest(),
            trust_snapshot=trust_snapshot, now="2026-12-10T12:00:00Z", expected_payload=changed,
        )
        with pytest.raises(ValueError, match=reason):
            _reconcile_pilot_build_to_authenticated_snapshot(authority, persisted)
    for observed_change in (
        {"generation": {**dict(persisted.generation), "video_policy_id": "0" * 64}},
        {"declared_inventory": (dict(persisted.declared_inventory[0], authorization_ref="changed-auth"),)},
        {"policy": {**dict(persisted.policy), "sampling_policy_id": "changed-sampling"}},
        {"expected_coverage": (dict(persisted.expected_coverage[0], window_fingerprint="0" * 64),)},
        {"artifact_commitments": {**dict(persisted.artifact_commitments), "vectors": "0" * 64}},
    ):
        with pytest.raises(ValueError, match="PILOT_BUILD_SNAPSHOT_NOT_AUTHENTICATED"):
            _reconcile_pilot_build_to_authenticated_snapshot(build_authority, replace(persisted, **observed_change))


@pytest.mark.parametrize("change", ["expiry", "revocation"])
def test_live_authority_change_after_scope_entry_refuses_before_constructor(change, tmp_path):
    import vip_fvs.pilot_runtime as runtime
    from vip_fvs.pilot_authority import IssuerStatus, PilotTrustSnapshot
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding, operational_release_scope, validate_trusted_precall_binding,
    )

    record, payload, _envelope, _digest, trust, current_trust, proof = _signed_operational_fixture(
        evidence_namespace=str(tmp_path / "r239-evidence"),
    )
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    expected = _operational_expected(record)
    revalidate, consume = _scope_callbacks(proof, _reserve_attempt(record, tmp_path))
    now = [datetime.fromisoformat(payload["valid_from"].replace("Z", "+00:00"))]
    constructors = []
    with operational_release_scope(
        binding, status_revalidator=revalidate, consume_reservation=consume,
        now_utc=lambda: now[0],
        _test_only_harness_token=runtime._TEST_ONLY_FAKE_CONSTRUCTOR_SCOPE_TOKEN,
    ):
        if change == "expiry":
            now[0] = datetime.fromisoformat(payload["expires_at"].replace("Z", "+00:00")) + timedelta(seconds=1)
        else:
            current_trust[0] = PilotTrustSnapshot(
                trust.trust_store,
                {"test-issuer": IssuerStatus("test-issuer", trust.issuer_status["test-issuer"].fingerprint,
                                             "status-r234", "REVOKED", datetime.now(timezone.utc).isoformat())},
            )
        with pytest.raises((ValueError, RuntimeError)):
            validate_trusted_precall_binding(
                binding, expected_digest=binding.sha256, expected_values=expected,
                before_load=lambda: constructors.append(True),
            )
    assert constructors == []


def test_test_only_scope_is_atomic_across_copied_contexts_and_cleanup(tmp_path):
    import vip_fvs.pilot_runtime as runtime
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding, operational_release_scope, validate_trusted_precall_binding,
    )

    record, _payload, _envelope, _digest, _trust, _current, proof = _signed_operational_fixture(
        evidence_namespace=str(tmp_path / "r239-evidence"),
    )
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    expected = _operational_expected(record)
    revalidate, consume = _scope_callbacks(proof, _reserve_attempt(record, tmp_path))
    constructors = []
    with operational_release_scope(
        binding, status_revalidator=revalidate, consume_reservation=consume,
            now_utc=lambda: datetime.now(timezone.utc),
        _test_only_harness_token=runtime._TEST_ONLY_FAKE_CONSTRUCTOR_SCOPE_TOKEN,
    ):
        copied = copy_context()
        copied.run(
            validate_trusted_precall_binding, binding, expected_digest=binding.sha256,
            expected_values=expected, before_load=lambda: constructors.append(True),
        )
        with pytest.raises(ValueError, match="EG2_OPERATIONAL_ATTEMPT_CONSUMED"):
            validate_trusted_precall_binding(
                binding, expected_digest=binding.sha256, expected_values=expected,
            )
    assert constructors == [True]
    with pytest.raises(ValueError, match="EG2_OPERATIONAL_RELEASE_UNAVAILABLE"):
        validate_trusted_precall_binding(binding, expected_digest=binding.sha256, expected_values=expected)


def test_test_only_scope_nesting_and_constructor_failure_do_not_refund(tmp_path):
    import vip_fvs.pilot_runtime as runtime
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding, operational_release_scope, validate_trusted_precall_binding,
    )

    record, _payload, _envelope, _digest, _trust, _current, proof = _signed_operational_fixture(
        evidence_namespace=str(tmp_path / "r239-evidence"),
    )
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    expected = _operational_expected(record)
    revalidate, consume = _scope_callbacks(proof, _reserve_attempt(record, tmp_path))
    with operational_release_scope(
        binding, status_revalidator=revalidate, consume_reservation=consume,
        now_utc=lambda: datetime.now(timezone.utc),
        _test_only_harness_token=runtime._TEST_ONLY_FAKE_CONSTRUCTOR_SCOPE_TOKEN,
    ):
        with pytest.raises(ValueError, match="EG2_OPERATIONAL_SCOPE_NESTED"):
            with operational_release_scope(
                binding, status_revalidator=revalidate, consume_reservation=consume,
                now_utc=lambda: datetime.now(timezone.utc),
                _test_only_harness_token=runtime._TEST_ONLY_FAKE_CONSTRUCTOR_SCOPE_TOKEN,
            ):
                pass
        with pytest.raises(RuntimeError, match="constructor failed"):
            validate_trusted_precall_binding(
                binding, expected_digest=binding.sha256, expected_values=expected,
                before_load=lambda: (_ for _ in ()).throw(RuntimeError("constructor failed")),
            )
        with pytest.raises(ValueError, match="EG2_OPERATIONAL_ATTEMPT_CONSUMED"):
            validate_trusted_precall_binding(
                binding, expected_digest=binding.sha256, expected_values=expected,
            )
    with pytest.raises(ValueError, match="EG2_OPERATIONAL_RELEASE_UNAVAILABLE"):
        validate_trusted_precall_binding(binding, expected_digest=binding.sha256, expected_values=expected)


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


def test_consumed_r223_attempt_007_remains_readable_but_is_not_executable():
    from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding, validate_trusted_precall_binding

    binding = EG2CandidatePrecallBinding.from_mapping(_record())
    assert binding.canonical_record()["attempt_id"] == "attempt-007"
    assert binding.sha256 == _canonical_digest(_record())
    with pytest.raises(ValueError, match="EG2_PRECALL_BINDING_RETIRED"):
        validate_trusted_precall_binding(
            binding, expected_digest=binding.sha256,
            expected_values={"campaign_id": binding.campaign_id},
        )


def test_local_v2_serving_binding_is_distinct_closed_v2_and_externally_digest_pinned():
    import hashlib
    from vip_fvs.eg2_candidate_identity import (
        LocalV2ServingPrecallBinding, _PINNED_MODEL,
        validate_local_v2_serving_binding,
    )

    record = {
        "schema_id": "vip07.eg2-local-v2-serving-binding.v1",
        "task_id": "VIP07-R261-LOCAL-V2-PRODUCT-SERVING-IMPLEMENTATION",
        "operational_scope": "LOCAL_V2_SERVING",
        "application_commit": "a" * 40, "application_tree": "b" * 40,
        "application_implementation_digests": {
            name: hashlib.sha256(("model-free-fixture:" + name).encode()).hexdigest()
            for name in ("local_semantic", "model_loader", "qualification", "observer")
        },
        "model_root": _PINNED_MODEL["model_root"],
        "runtime_identity": _PINNED_MODEL["runtime_identity"],
        "model_revision": _PINNED_MODEL["model_revision"],
        "model_inventory_sha256": _PINNED_MODEL["model_inventory_sha256"],
        "weights_sha256": _PINNED_MODEL["weights_sha256"],
        "processor_digest": _PINNED_MODEL["processor_digest"],
        "runtime_lock_sha256": _PINNED_MODEL["runtime_lock_sha256"],
        "package_set_sha256": _PINNED_MODEL["package_set_sha256"],
        "qualification_preflight_sha256": "1" * 64,
        "qualification_receipt_sha256": "2" * 64,
        "historical_binding_sha256": "3" * 64,
        "representation_version": "direct-modality-v2",
        "effective_modality_config_sha256": "4" * 64,
        "point_profile_fingerprint": "5" * 64, "video_profile_fingerprint": "6" * 64,
        "reservation_root": "/Users/test/LocalV2Reservations", "reservation_root_sha256": "7" * 64,
    }
    binding = LocalV2ServingPrecallBinding.from_mapping(record)
    assert binding.canonical_record()["schema_id"] == "vip07.eg2-local-v2-serving-binding.v1"
    assert binding.sha256 == hashlib.sha256(binding.sha256_bytes).hexdigest()
    assert validate_local_v2_serving_binding(
        binding, expected_digest=binding.sha256, expected_values=record
    ) is binding
    with pytest.raises(ValueError, match="PINNED_RUNTIME"):
        LocalV2ServingPrecallBinding.from_mapping(dict(record, representation_version="p13-v1"))
    with pytest.raises(ValueError, match="DIGEST"):
        validate_local_v2_serving_binding(binding, expected_digest="0" * 64, expected_values=record)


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


@pytest.mark.parametrize("field", ["source_commit", "source_tree", "runtime_lock_sha256", "processor_digest", "tokenizer_inventory_sha256", "point_generation_id", "video_generation_id"])
def test_precall_binding_mismatch_refuses_before_loader(field):
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding,
        validate_trusted_precall_binding,
    )

    record = _record()
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    observed = {field: "9" * (40 if field in {"source_commit", "source_tree"} else 64)}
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
    verified_bundle, tokenizer_sha = _populate_synthetic_eg2_model_root(
        tmp_path, modality=modality, prompt=prompt,
        tokenizer_bytes=b"pinned synthetic tokenizer fixture",
    )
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

    with pytest.raises(ValueError, match="EG2_PRECALL_BINDING_RETIRED"):
        load_controlled_local_eg2_runtime(
            model_root=tmp_path, model_revision=record["model_revision"],
            weights_sha256=record["weights_sha256"], processor_digest=record["processor_digest"],
            processor_observations_out=[], verified_model_bundle=verified_bundle,
            artifact_inventory_sha256=record["model_inventory_sha256"],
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

    assert loads == []


def test_ordinary_build_binding_parser_is_closed_and_rejects_other_authority_schemas():
    from vip_fvs.eg2_candidate_identity import OrdinaryV2BuildPrecallBinding

    with pytest.raises(ValueError, match="FIELDS"):
        OrdinaryV2BuildPrecallBinding.from_mapping({"schema_id": "vip07.ordinary-v2-build-precall.v1"})
    with pytest.raises(ValueError, match="AUTHORITY|SCHEMA|FIELDS"):
        OrdinaryV2BuildPrecallBinding.from_mapping({"schema_id": "vip07.eg2-candidate-precall-binding.v3"})
    with pytest.raises(ValueError, match="duplicate|JSON|FIELDS"):
        OrdinaryV2BuildPrecallBinding.from_json(
            '{"schema_id":"vip07.ordinary-v2-build-precall.v1",'
            '"schema_id":"vip07.ordinary-v2-build-precall.v1"}'
        )


def test_op06_candidate_is_distinct_from_retired_attempt_and_never_grants_load():
    from vip_fvs import eg2_candidate_identity as identity

    record = _record()
    record.update(task_id="VIP-OP06-B12", campaign_id="vip-op06-b12", attempt_id="attempt-001",
                  output_root="/Users/yusuf/VIP-Workspace/evidence/vip_op06_b12/attempt-001")
    record["command"][5:5] = ["--campaign-id", record["campaign_id"], "--work-root", record["output_root"]]
    binding = identity.EG2CandidatePrecallBinding.from_mapping(record)
    identity.validate_qualification_candidate(binding, expected_digest=binding.sha256, expected_values=record)
    for field in ("task_id", "campaign_id", "attempt_id", "output_root"):
        with pytest.raises(ValueError):
            identity.EG2CandidatePrecallBinding.from_mapping({**record, field: _record()[field]})
    for bad in ({}, {**record, "source_tree": "d" * 40}):
        with pytest.raises(ValueError):
            identity.validate_qualification_candidate(binding, expected_digest=binding.sha256, expected_values=bad)
    with pytest.raises(ValueError, match="RETIRED"):
        identity.validate_trusted_precall_binding(binding, expected_digest=binding.sha256, expected_values=record)
