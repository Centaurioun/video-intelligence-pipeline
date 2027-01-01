"""Synthetic unit tests for fail-closed direct LocalPolicyOutputAttestation verification."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
from types import MappingProxyType
from typing import Callable

import pytest

from vip_fvs import local_policy_authority as lpa
from vip_fvs.pilot_authority import (
    PilotAuthorityError,
    verify_actual_pilot_operational_authority,
)

_HEX_A = "a" * 64
_HEX_B = "b" * 64
_HEX_C = "c" * 64
_HEX_D = "d" * 64
_HEX_E = "e" * 64
_HEX_F = "f" * 64
_HEX_1 = "1" * 64
_HEX_2 = "2" * 64
_HEX_40 = "9" * 40


def _iso_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _build_policy_doc(
    tmp_path: Path,
    *,
    allowed_operations: list[str] | None = None,
    valid_window: tuple[datetime, datetime] | None = None,
) -> dict[str, object]:
    now = datetime.now(timezone.utc)
    valid_from, expires_at = valid_window or (
        now - timedelta(hours=1),
        now + timedelta(hours=2),
    )
    return {
        "schema_id": lpa.LOCAL_POLICY_SCHEMA_ID,
        "policy_id": "policy-direct-att-001",
        "authority_mode": "LOCAL_POLICY",
        "owner_directive_ref": "OWNER-DIR-DIRECT-001",
        "principal_architect_ruling_ref": "VIP-RUL-380",
        "valid_from": _iso_utc(valid_from),
        "expires_at": _iso_utc(expires_at),
        "allowed_corpus": {
            "corpus_id": "synthetic-corpus-001",
            "source_root": str(tmp_path / "sources"),
            "declared_inventory_sha256": _HEX_A,
            "allowed_source_sha256s": [_HEX_B],
        },
        "allowed_operations": allowed_operations or ["BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL"],
        "allowed_workspaces": [str(tmp_path / "workspace")],
        "pinned_identities": {
            "model_revision": _HEX_40,
            "weights_sha256": _HEX_C,
            "processor_digest": _HEX_D,
            "model_inventory_sha256": _HEX_E,
            "runtime_lock_sha256": _HEX_F,
            "representation_version": "rep-v1",
            "source_implementation_digests": {
                "local_semantic": _HEX_A,
                "model_loader": _HEX_B,
                "qualification": _HEX_C,
                "observer": _HEX_D,
            },
        },
        "resource_ceilings": {
            "max_model_loads": 1,
            "max_encoded_inputs": 16,
            "max_wall_clock_seconds": 60,
            "max_rss_bytes": 1_000_000,
            "max_mps_driver_bytes": 1_000_000,
            "max_temp_bytes": 1_000_000,
            "max_cumulative_derived_bytes": 1_000_000,
        },
        "attempt_budget": {"max_attempts": 2, "max_queries": 4},
        "containment": {
            "require_offline_env": True,
            "require_source_immutability": True,
            "emergency_stop_paths": [str(tmp_path / "EMERGENCY_STOP")],
        },
        "audit_ledger_path": str(tmp_path / "audit-ledger.jsonl"),
    }


def _write_pinned_policy(tmp_path: Path, doc: dict[str, object]) -> tuple[Path, str]:
    policy_path = tmp_path / "local_policy.json"
    raw = json.dumps(doc, sort_keys=True, separators=(",", ":")).encode("utf-8")
    policy_path.write_bytes(raw)
    return policy_path, hashlib.sha256(raw).hexdigest()


def _create_direct_attestation(
    policy: lpa.VerifiedLocalPolicyAuthority,
) -> lpa.LocalPolicyOutputAttestation:
    return lpa.create_local_policy_output_attestation(
        policy,
        generation_id="gen-direct-001",
        revision_id="rev-direct-001",
        output_evidence_sha256=_HEX_1,
        seal_sha256=_HEX_2,
        inspection_verdict="PASS",
        inspector_id="inspector-001",
        inspected_at="2026-01-01T00:00:00Z",
    )


def _setup_valid_direct_attestation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[Path, Path, lpa.LocalPolicyOutputAttestation]:
    default_stop = tmp_path / "DEFAULT_EMERGENCY_STOP"
    monkeypatch.setattr(lpa, "DEFAULT_EMERGENCY_STOP_PATHS", (default_stop,))
    doc = _build_policy_doc(tmp_path)
    policy_path, policy_sha = _write_pinned_policy(tmp_path, doc)
    policy = lpa.load_pinned_local_policy_authority(policy_path, policy_sha)
    attestation = _create_direct_attestation(policy)
    return policy_path, default_stop, attestation


def test_direct_local_policy_attestation_succeeds_and_preserves_canonical_json(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    policy_path, _default_stop, attestation = _setup_valid_direct_attestation(
        tmp_path, monkeypatch
    )

    assert attestation._policy_path == policy_path
    serialized = attestation.to_dict()
    assert "_policy_path" not in serialized
    assert "_seal" not in serialized
    core = {k: v for k, v in serialized.items() if k != "attestation_sha256"}
    assert lpa._attestation_core_digest(core) == attestation.attestation_sha256

    verified = verify_actual_pilot_operational_authority(attestation)
    assert isinstance(verified, MappingProxyType)
    assert dict(verified) == {
        "authority_mode": "LOCAL_POLICY",
        "authorization_digest": attestation.attestation_sha256,
        "authorization_ref": f"LOCAL_POLICY:{attestation.policy_id}:{attestation.inspector_id}",
        "policy_id": attestation.policy_id,
        "policy_sha256": attestation.policy_sha256,
        "generation_id": attestation.generation_id,
        "revision_id": attestation.revision_id,
        "output_evidence_sha256": attestation.output_evidence_sha256,
        "seal_sha256": attestation.seal_sha256,
        "inspection_verdict": "PASS",
    }


def test_direct_local_policy_attestation_fails_closed_on_configured_emergency_stop(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _policy_path, _default_stop, attestation = _setup_valid_direct_attestation(
        tmp_path, monkeypatch
    )
    verified = verify_actual_pilot_operational_authority(attestation)
    assert verified["authority_mode"] == "LOCAL_POLICY"

    (tmp_path / "EMERGENCY_STOP").write_text("stop", encoding="utf-8")
    with pytest.raises(PilotAuthorityError, match="LOCAL_POLICY_EMERGENCY_STOP_ACTIVE"):
        verify_actual_pilot_operational_authority(attestation)


def test_direct_local_policy_attestation_fails_closed_on_default_emergency_stop(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _policy_path, default_stop, attestation = _setup_valid_direct_attestation(
        tmp_path, monkeypatch
    )
    verified = verify_actual_pilot_operational_authority(attestation)
    assert verified["authority_mode"] == "LOCAL_POLICY"

    default_stop.write_text("stop", encoding="utf-8")
    with pytest.raises(PilotAuthorityError, match="LOCAL_POLICY_EMERGENCY_STOP_ACTIVE"):
        verify_actual_pilot_operational_authority(attestation)


def _invalidate_modified(policy_path: Path) -> None:
    policy_path.write_bytes(policy_path.read_bytes() + b" ")


def _invalidate_deleted(policy_path: Path) -> None:
    policy_path.unlink()


def _invalidate_symlink(policy_path: Path) -> None:
    target = policy_path.with_name("policy_target.json")
    target.write_bytes(policy_path.read_bytes())
    policy_path.unlink()
    policy_path.symlink_to(target)


@pytest.mark.parametrize(
    ("mutator", "expected_error"),
    [
        (_invalidate_modified, "LOCAL_POLICY_SHA256_MISMATCH"),
        (_invalidate_deleted, "LOCAL_POLICY_FILE_UNAVAILABLE"),
        (_invalidate_symlink, "LOCAL_POLICY_FILE_UNAVAILABLE"),
    ],
)
def test_direct_local_policy_attestation_fails_closed_on_policy_invalidation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mutator: Callable[[Path], None],
    expected_error: str,
) -> None:
    policy_path, _default_stop, attestation = _setup_valid_direct_attestation(
        tmp_path, monkeypatch
    )
    mutator(policy_path)
    with pytest.raises(PilotAuthorityError, match=expected_error):
        verify_actual_pilot_operational_authority(attestation)


def test_direct_local_policy_attestation_fails_closed_on_expired_policy(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(lpa, "DEFAULT_EMERGENCY_STOP_PATHS", (tmp_path / "DEFAULT_STOP",))
    past_start = datetime(2020, 1, 1, tzinfo=timezone.utc)
    past_end = datetime(2020, 1, 2, tzinfo=timezone.utc)
    doc = _build_policy_doc(tmp_path, valid_window=(past_start, past_end))
    policy_path, policy_sha = _write_pinned_policy(tmp_path, doc)
    policy = lpa.load_pinned_local_policy_authority(
        policy_path, policy_sha, now_utc=datetime(2020, 1, 1, 12, tzinfo=timezone.utc)
    )
    attestation = _create_direct_attestation(policy)

    with pytest.raises(PilotAuthorityError, match="LOCAL_POLICY_EXPIRED"):
        verify_actual_pilot_operational_authority(attestation)


def test_direct_local_policy_attestation_fails_closed_without_output_attestation_permission(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(lpa, "DEFAULT_EMERGENCY_STOP_PATHS", (tmp_path / "DEFAULT_STOP",))
    doc = _build_policy_doc(tmp_path, allowed_operations=["BUILD", "RETRIEVAL"])
    policy_path, policy_sha = _write_pinned_policy(tmp_path, doc)
    policy = lpa.load_pinned_local_policy_authority(policy_path, policy_sha)

    core = {
        "schema_id": lpa.LOCAL_POLICY_ATTESTATION_SCHEMA_ID,
        "authority_mode": "LOCAL_POLICY",
        "policy_id": policy.policy_id,
        "policy_sha256": policy.policy_sha256,
        "generation_id": "gen-no-perm",
        "revision_id": "rev-no-perm",
        "output_evidence_sha256": _HEX_1,
        "seal_sha256": _HEX_2,
        "inspection_verdict": "PASS",
        "inspector_id": "inspector-001",
        "inspected_at": "2026-01-01T00:00:00Z",
    }
    attestation = lpa.LocalPolicyOutputAttestation(
        **core,
        attestation_sha256=lpa._attestation_core_digest(core),
        _seal=lpa._ATTESTATION_SEAL,
        _policy_path=policy.policy_path,
    )

    with pytest.raises(PilotAuthorityError, match="LOCAL_POLICY_OPERATION_NOT_AUTHORIZED"):
        verify_actual_pilot_operational_authority(attestation)


@pytest.mark.parametrize(
    ("attr", "bad_value"),
    [
        ("_policy_path", None),
        ("_policy_path", "   "),
        ("_seal", object()),
        ("inspection_verdict", "FAIL"),
        ("attestation_sha256", "0" * 64),
        ("generation_id", "gen-tampered"),
    ],
)
def test_direct_local_policy_attestation_fails_closed_on_tampered_object(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    attr: str,
    bad_value: object,
) -> None:
    _policy_path, _default_stop, attestation = _setup_valid_direct_attestation(
        tmp_path, monkeypatch
    )
    object.__setattr__(attestation, attr, bad_value)
    with pytest.raises(PilotAuthorityError):
        verify_actual_pilot_operational_authority(attestation)
