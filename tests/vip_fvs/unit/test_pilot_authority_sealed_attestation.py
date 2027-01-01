"""Synthetic unit tests enforcing sealed pilot output attestations at the public boundary."""
from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from vip_fvs import _pilot_authority_attestation as attestation_mod
from vip_fvs import local_policy_authority as lpa
from vip_fvs import pilot_authority

_GEN_ID = "gen-sealed-attestation-1"
_REV_ID = "rev-sealed-attestation-1"
_EXEC_SHA = "a" * 64
_BUILD_SHA = "b" * 64
_WINDOW_SHA = "c" * 64
_RUNTIME_SHA = "d" * 64
_OUTPUT_EVIDENCE_SHA = "e" * 64
_SEAL_SHA = "f" * 64


def _write_pinned_local_policy(tmp_path: Path, stop_file: Path) -> tuple[Path, str]:
    now = datetime.now(UTC)
    valid_from = (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    expires_at = (now + timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    policy_doc = {
        "schema_id": lpa.LOCAL_POLICY_SCHEMA_ID,
        "policy_id": "pol-sealed-attestation-1",
        "authority_mode": "LOCAL_POLICY",
        "owner_directive_ref": "dir-sealed-1",
        "principal_architect_ruling_ref": "VIP-RUL-380",
        "valid_from": valid_from,
        "expires_at": expires_at,
        "allowed_corpus": {
            "corpus_id": "corp-1",
            "source_root": str(tmp_path / "src"),
            "declared_inventory_sha256": "1" * 64,
            "allowed_source_sha256s": ["9" * 64],
        },
        "allowed_operations": ["BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL"],
        "allowed_workspaces": [str(tmp_path)],
        "pinned_identities": {
            "model_revision": "0" * 40,
            "weights_sha256": "1" * 64,
            "processor_digest": "2" * 64,
            "model_inventory_sha256": "3" * 64,
            "runtime_lock_sha256": "4" * 64,
            "representation_version": "direct-modality-v2",
            "source_implementation_digests": {
                "qualification": "5" * 64,
                "local_semantic": "6" * 64,
                "observer": "7" * 64,
                "model_loader": "8" * 64,
            },
        },
        "resource_ceilings": {
            "max_model_loads": 1,
            "max_encoded_inputs": 10,
            "max_wall_clock_seconds": 300,
            "max_rss_bytes": 1024**3,
            "max_mps_driver_bytes": 1024**3,
            "max_temp_bytes": 1024**3,
            "max_cumulative_derived_bytes": 1024**3,
        },
        "attempt_budget": {"max_attempts": 4, "max_queries": 4},
        "containment": {
            "require_offline_env": True,
            "require_source_immutability": True,
            "emergency_stop_paths": [str(stop_file)],
        },
        "audit_ledger_path": str(tmp_path / "audit.jsonl"),
    }
    policy_path = tmp_path / "local_policy.json"
    raw = json.dumps(policy_doc, sort_keys=True, separators=(",", ":")).encode("utf-8")
    policy_path.write_bytes(raw)
    return policy_path, hashlib.sha256(raw).hexdigest()


def _issue_local_policy_attestations(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[Path, Path, Path, lpa.LocalPolicyOutputAttestation, pilot_authority.VerifiedPilotOutputAttestation]:
    configured_stop = tmp_path / "EMERGENCY_STOP_CONFIGURED"
    default_stop = tmp_path / "EMERGENCY_STOP_DEFAULT"
    monkeypatch.setattr(lpa, "DEFAULT_EMERGENCY_STOP_PATHS", (default_stop,))

    policy_path, policy_sha = _write_pinned_local_policy(tmp_path, configured_stop)
    policy = lpa.load_pinned_local_policy_authority(policy_path, policy_sha)
    raw_attestation = lpa.create_local_policy_output_attestation(
        policy,
        generation_id=_GEN_ID,
        revision_id=_REV_ID,
        output_evidence_sha256=_OUTPUT_EVIDENCE_SHA,
        seal_sha256=_SEAL_SHA,
        inspection_verdict="PASS",
        inspector_id="inspector-1",
    )
    sealed_attestation = pilot_authority.issue_local_policy_verified_output_attestation(
        raw_attestation,
        policy,
        execution_identity_sha256=_EXEC_SHA,
        build_authority_sha256=_BUILD_SHA,
        source_window_authorization_sha256=_WINDOW_SHA,
        runtime_representation_identity_sha256=_RUNTIME_SHA,
        expected_generation_id=_GEN_ID,
        expected_revision_id=_REV_ID,
        expected_output_evidence_sha256=_OUTPUT_EVIDENCE_SHA,
        expected_seal_sha256=_SEAL_SHA,
    )
    return policy_path, configured_stop, default_stop, raw_attestation, sealed_attestation


def test_direct_local_policy_verification_helpers_are_removed() -> None:
    assert not hasattr(attestation_mod, "_verify_direct_local_policy_attestation")
    assert not hasattr(attestation_mod, "_is_valid_direct_local_policy_header")


def test_public_verifier_rejects_raw_local_policy_output_attestation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, _, _, raw_attestation, _ = _issue_local_policy_attestations(tmp_path, monkeypatch)

    with pytest.raises(
        pilot_authority.PilotAuthorityError,
        match="^verified actual-pilot output attestation required$",
    ):
        pilot_authority.verify_actual_pilot_operational_authority(raw_attestation)


def test_public_verifier_accepts_sealed_local_policy_attestation_under_valid_policy(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, _, _, raw_attestation, sealed_attestation = _issue_local_policy_attestations(tmp_path, monkeypatch)

    projected = pilot_authority.verify_actual_pilot_operational_authority(sealed_attestation)

    assert projected["authorization_digest"] == raw_attestation.attestation_sha256
    assert projected["authorization_ref"] == "LOCAL_POLICY:pol-sealed-attestation-1:inspector-1"
    assert projected["execution_identity_sha256"] == _EXEC_SHA
    assert projected["build_authority_sha256"] == _BUILD_SHA
    assert projected["source_window_authorization_sha256"] == _WINDOW_SHA
    assert projected["runtime_representation_identity_sha256"] == _RUNTIME_SHA
    assert projected["output_evidence_sha256"] == _OUTPUT_EVIDENCE_SHA


@pytest.mark.parametrize("stop_kind", ["configured", "default"])
def test_public_verifier_fails_closed_on_emergency_stop_after_sealing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    stop_kind: str,
) -> None:
    _, configured_stop, default_stop, _, sealed_attestation = _issue_local_policy_attestations(
        tmp_path, monkeypatch
    )
    stop_target = configured_stop if stop_kind == "configured" else default_stop
    stop_target.write_text("STOP", encoding="utf-8")

    with pytest.raises(
        pilot_authority.PilotAuthorityError,
        match="LOCAL_POLICY_EMERGENCY_STOP_ACTIVE",
    ):
        pilot_authority.verify_actual_pilot_operational_authority(sealed_attestation)


def test_public_verifier_fails_closed_when_pinned_policy_is_altered_after_sealing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    policy_path, _, _, _, sealed_attestation = _issue_local_policy_attestations(tmp_path, monkeypatch)
    policy_path.write_bytes(policy_path.read_bytes() + b" ")

    with pytest.raises(
        pilot_authority.PilotAuthorityError,
        match="LOCAL_POLICY_SHA256_MISMATCH",
    ):
        pilot_authority.verify_actual_pilot_operational_authority(sealed_attestation)


def test_public_verifier_fails_closed_when_pinned_policy_is_removed_after_sealing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    policy_path, _, _, _, sealed_attestation = _issue_local_policy_attestations(tmp_path, monkeypatch)
    policy_path.unlink()

    with pytest.raises(
        pilot_authority.PilotAuthorityError,
        match="LOCAL_POLICY_FILE_UNAVAILABLE",
    ):
        pilot_authority.verify_actual_pilot_operational_authority(sealed_attestation)
