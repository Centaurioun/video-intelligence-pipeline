"""Characterization tests for LOCAL_POLICY authority loading and resource/budget checks."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from types import MappingProxyType
from typing import Any

import pytest

from vip_fvs import local_policy_authority as lpa


_NOW = datetime(2026, 6, 15, 12, 0, 0, tzinfo=timezone.utc)
_DELETE = object()


def _valid_policy_doc(tmp_path: Path) -> dict[str, Any]:
    return {
        "schema_id": lpa.LOCAL_POLICY_SCHEMA_ID,
        "policy_id": "pol-1",
        "authority_mode": "LOCAL_POLICY",
        "owner_directive_ref": "dir-1",
        "principal_architect_ruling_ref": "rul-1",
        "valid_from": "2026-01-01T00:00:00Z",
        "expires_at": "2027-01-01T00:00:00Z",
        "allowed_corpus": {
            "corpus_id": "corp-1",
            "source_root": str(tmp_path / "src"),
            "declared_inventory_sha256": "1" * 64,
            "allowed_source_sha256s": ["9" * 64],
        },
        "allowed_operations": ["BUILD", "RETRIEVAL"],
        "allowed_workspaces": [str(tmp_path)],
        "pinned_identities": {
            "model_revision": "0" * 40,
            "weights_sha256": "1" * 64,
            "processor_digest": "2" * 64,
            "model_inventory_sha256": "3" * 64,
            "runtime_lock_sha256": "4" * 64,
            "representation_version": "direct-modality-v2",
            "source_implementation_digests": {
                "qualification": "5" * 64, "local_semantic": "6" * 64,
                "observer": "7" * 64, "model_loader": "8" * 64,
            },
        },
        "resource_ceilings": {
            "max_model_loads": 1, "max_encoded_inputs": 10, "max_wall_clock_seconds": 300,
            "max_rss_bytes": 1024**3, "max_mps_driver_bytes": 1024**3,
            "max_temp_bytes": 1024**3, "max_cumulative_derived_bytes": 1024**3,
        },
        "attempt_budget": {"max_attempts": 3, "max_queries": 5},
        "containment": {
            "require_offline_env": True,
            "require_source_immutability": True,
            "emergency_stop_paths": [str(tmp_path / "STOP")],
        },
        "audit_ledger_path": str(tmp_path / "audit-ledger.jsonl"),
    }


def _write_policy(tmp_path: Path, doc: dict[str, Any]) -> tuple[Path, str]:
    raw = json.dumps(doc, sort_keys=True, separators=(",", ":")).encode("utf-8")
    path = tmp_path / "local_policy.json"
    path.write_bytes(raw)
    return path, hashlib.sha256(raw).hexdigest()


def _apply_patches(doc: dict[str, Any], patches: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for keys, value in patches:
        target = doc
        for key in keys[:-1]:
            target = target[key]
        if value is _DELETE:
            target.pop(keys[-1])
        else:
            target[keys[-1]] = value


def test_load_pinned_local_policy_valid_and_frozen(tmp_path: Path) -> None:
    path, digest = _write_policy(tmp_path, _valid_policy_doc(tmp_path))
    policy = lpa.load_pinned_local_policy_authority(path, digest, now_utc=_NOW)
    assert (policy.policy_id, policy.policy_sha256, policy.authority_mode) == ("pol-1", digest, "LOCAL_POLICY")
    assert policy.allowed_operations == frozenset({"BUILD", "RETRIEVAL"})
    assert policy.allowed_source_sha256s == frozenset({"9" * 64})
    assert isinstance(policy.payload, MappingProxyType)
    assert isinstance(policy.payload["allowed_corpus"], MappingProxyType)
    assert isinstance(policy.payload["allowed_operations"], tuple)


def test_verified_local_policy_authority_requires_seal(tmp_path: Path) -> None:
    with pytest.raises(TypeError, match="verifier-issued"):
        lpa.VerifiedLocalPolicyAuthority(
            policy_id="p",
            policy_sha256="a" * 64,
            authority_mode="LOCAL_POLICY",
            policy_path=tmp_path / "local_policy.json",
            payload={},
            allowed_operations=frozenset(),
            allowed_workspaces=(),
            allowed_source_sha256s=frozenset(),
            emergency_stop_paths=(),
            audit_ledger_path=tmp_path / "audit.jsonl",
        )


def test_load_pinned_local_policy_digest_and_nofollow_checks(tmp_path: Path) -> None:
    path, digest = _write_policy(tmp_path, _valid_policy_doc(tmp_path))
    with pytest.raises(ValueError, match="LOCAL_POLICY_SHA256_INVALID"):
        lpa.load_pinned_local_policy_authority(path, "not-a-hex-digest", now_utc=_NOW)
    with pytest.raises(ValueError, match="LOCAL_POLICY_SHA256_MISMATCH"):
        lpa.load_pinned_local_policy_authority(path, "f" * 64, now_utc=_NOW)
    symlink = tmp_path / "policy_link.json"
    symlink.symlink_to(path)
    with pytest.raises(ValueError, match="LOCAL_POLICY_FILE_UNAVAILABLE"):
        lpa.load_pinned_local_policy_authority(symlink, digest, now_utc=_NOW)


@pytest.mark.parametrize(
    ("raw_bytes", "expected_code"),
    [
        (b"not-json", "LOCAL_POLICY_INVALID_JSON"),
        (b'["list-not-dict"]', "LOCAL_POLICY_INVALID_JSON"),
        (b'{"a":1,"a":2}', "LOCAL_POLICY_DUPLICATE_FIELD"),
        (b'{"a":NaN}', "LOCAL_POLICY_INVALID_JSON_NUMBER"),
    ],
)
def test_load_pinned_local_policy_strict_json_parsing(
    tmp_path: Path, raw_bytes: bytes, expected_code: str,
) -> None:
    path = tmp_path / "bad.json"
    path.write_bytes(raw_bytes)
    digest = hashlib.sha256(raw_bytes).hexdigest()
    with pytest.raises(ValueError, match=expected_code):
        lpa.load_pinned_local_policy_authority(path, digest, now_utc=_NOW)


@pytest.mark.parametrize(
    ("patches", "expected_code"),
    [
        (((("extra",), 1), (("audit_ledger_path",), _DELETE)), "LOCAL_POLICY_UNKNOWN_FIELDS"),
        (((("audit_ledger_path",), _DELETE),), "LOCAL_POLICY_FIELDS_MISSING"),
        (((("schema_id",), "wrong.schema"),), "LOCAL_POLICY_SCHEMA_INVALID"),
        (((("authority_mode",), "HARDWARE_SE"),), "AUTHORITY_MODE_MIXED_CONFLICT"),
        (((("policy_id",), "   "),), "LOCAL_POLICY_FIELD_INVALID"),
        (
            ((("valid_from",), "2026-07-01T00:00:00Z"), (("expires_at",), "2026-07-01T00:00:00Z")),
            "LOCAL_POLICY_TIME_INVALID",
        ),
        (
            ((("valid_from",), "2026-07-01T00:00:00Z"), (("expires_at",), "2027-01-01T00:00:00Z")),
            "LOCAL_POLICY_NOT_YET_VALID",
        ),
        (
            ((("valid_from",), "2025-01-01T00:00:00Z"), (("expires_at",), "2026-06-15T12:00:00Z")),
            "LOCAL_POLICY_EXPIRED",
        ),
        (((("allowed_corpus", "allowed_source_sha256s"), ["bad"]),), "LOCAL_POLICY_CORPUS_INVALID"),
        (((("allowed_operations",), ["RETRIEVAL", "RETRIEVAL"]),), "LOCAL_POLICY_OPERATIONS_INVALID"),
        (((("allowed_workspaces",), ["relative/path"]),), "LOCAL_POLICY_WORKSPACES_INVALID"),
        (((("pinned_identities", "model_revision"), "short"),), "LOCAL_POLICY_IDENTITIES_INVALID"),
        (((("resource_ceilings", "max_encoded_inputs"), True),), "LOCAL_POLICY_RESOURCE_CEILINGS_INVALID"),
        (((("resource_ceilings", "max_model_loads"), 2),), "LOCAL_POLICY_RESOURCE_CEILINGS_INVALID"),
        (((("attempt_budget", "max_attempts"), True),), "LOCAL_POLICY_ATTEMPT_BUDGET_INVALID"),
        (((("containment", "require_offline_env"), False),), "LOCAL_POLICY_CONTAINMENT_INVALID"),
        (((("audit_ledger_path",), "relative/ledger.jsonl"),), "LOCAL_POLICY_AUDIT_LEDGER_PATH_INVALID"),
        (
            ((("allowed_corpus", "corpus_id"), ""), (("allowed_operations",), ["RETRIEVAL", "RETRIEVAL"])),
            "LOCAL_POLICY_CORPUS_INVALID",
        ),
    ],
)
def test_load_pinned_local_policy_validation_errors_and_precedence(
    tmp_path: Path, patches: tuple[tuple[tuple[str, ...], Any], ...], expected_code: str,
) -> None:
    doc = _valid_policy_doc(tmp_path)
    _apply_patches(doc, patches)
    path, digest = _write_policy(tmp_path, doc)
    with pytest.raises(ValueError, match=expected_code):
        lpa.load_pinned_local_policy_authority(path, digest, now_utc=_NOW)


@pytest.mark.parametrize("peak_rss_bytes", [0, -1])
def test_elapsed_validation_precedes_memory_ceiling(tmp_path: Path, peak_rss_bytes: int) -> None:
    path, digest = _write_policy(tmp_path, _valid_policy_doc(tmp_path))
    policy = lpa.load_pinned_local_policy_authority(path, digest, now_utc=_NOW)
    # The deployed validator converts elapsed time before examining memory.
    with pytest.raises(OverflowError):
        lpa.require_local_policy_resource_and_budget(
            policy, elapsed_seconds=10**400, peak_rss_bytes=peak_rss_bytes,
        )


def test_require_resource_and_budget_accepts_boundary_values(tmp_path: Path) -> None:
    path, digest = _write_policy(tmp_path, _valid_policy_doc(tmp_path))
    policy = lpa.load_pinned_local_policy_authority(path, digest, now_utc=_NOW)
    lpa.require_local_policy_resource_and_budget(
        policy,
        model_loads=1,
        encoded_inputs=10,
        elapsed_seconds=300.0,
        peak_rss_bytes=1024**3,
        mps_driver_bytes=1024**3,
        temp_bytes=1024**3,
        cumulative_derived_bytes=1024**3,
        attempts_used=3,
        queries_used=5,
    )


@pytest.mark.parametrize(
    ("kwargs", "expected_code"),
    [
        ({"model_loads": True}, "LOCAL_POLICY_RESOURCE_CEILING_EXCEEDED"),
        ({"model_loads": 2}, "LOCAL_POLICY_RESOURCE_CEILING_EXCEEDED"),
        ({"encoded_inputs": -1}, "LOCAL_POLICY_RESOURCE_CEILING_EXCEEDED"),
        ({"elapsed_seconds": True}, "LOCAL_POLICY_RESOURCE_CEILING_EXCEEDED"),
        ({"elapsed_seconds": float("nan")}, "LOCAL_POLICY_RESOURCE_CEILING_EXCEEDED"),
        ({"elapsed_seconds": float("inf")}, "LOCAL_POLICY_RESOURCE_CEILING_EXCEEDED"),
        ({"elapsed_seconds": -0.1}, "LOCAL_POLICY_RESOURCE_CEILING_EXCEEDED"),
        ({"elapsed_seconds": 300.1}, "LOCAL_POLICY_RESOURCE_CEILING_EXCEEDED"),
        ({"peak_rss_bytes": True}, "LOCAL_POLICY_RESOURCE_CEILING_EXCEEDED"),
        ({"mps_driver_bytes": -1}, "LOCAL_POLICY_RESOURCE_CEILING_EXCEEDED"),
        ({"temp_bytes": 1024**3 + 1}, "LOCAL_POLICY_RESOURCE_CEILING_EXCEEDED"),
        ({"cumulative_derived_bytes": 1024**3 + 1}, "LOCAL_POLICY_RESOURCE_CEILING_EXCEEDED"),
        ({"attempts_used": True}, "LOCAL_POLICY_ATTEMPT_BUDGET_EXCEEDED"),
        ({"attempts_used": 4}, "LOCAL_POLICY_ATTEMPT_BUDGET_EXCEEDED"),
        ({"queries_used": -1}, "LOCAL_POLICY_ATTEMPT_BUDGET_EXCEEDED"),
        ({"queries_used": 6}, "LOCAL_POLICY_ATTEMPT_BUDGET_EXCEEDED"),
        ({"model_loads": 2, "attempts_used": 99}, "LOCAL_POLICY_RESOURCE_CEILING_EXCEEDED"),
    ],
)
def test_require_resource_and_budget_rejects_invalid_and_preserves_precedence(
    tmp_path: Path, kwargs: dict[str, Any], expected_code: str,
) -> None:
    path, digest = _write_policy(tmp_path, _valid_policy_doc(tmp_path))
    policy = lpa.load_pinned_local_policy_authority(path, digest, now_utc=_NOW)
    with pytest.raises(ValueError, match=expected_code):
        lpa.require_local_policy_resource_and_budget(policy, **kwargs)
