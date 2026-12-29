"""Strict vip_fvs discovery policy boundary and canonical inventory digest helpers.

Open Gate-0 freeze dependency (Finding OT-2026-014):
``src/gate0/inventory.py``, ``src/gate0/stages/inventory.py``, and
``src/gate0/execution.py`` remain frozen under ``EXPECTED_GATE0_TREE_HASH``.
Those direct Gate-0 entrypoints still self-validate omitted policy bounds and
hash unsorted ``auth_rows`` on multi-revision runs.  This private module
protects ``vip_fvs`` callers at the adapter boundary; direct Gate-0 callers are
not protected by this wrapper until a governed Gate-0 PR thaws and re-pins the
frozen tree.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from gate0.canonical_json import canonical_bytes
from gate0.contracts.types import record_digest
from gate0.identity import digest_bytes
from gate0.inventory import InventoryPayload
from gate0.policy import PolicyDecision, PolicyDenied

EXPECTED_PROVIDER_MODEL_BOUNDARY = "local_only"
EXPECTED_RETENTION_CLASS = "SOURCE_REFERENCE"


@dataclass(frozen=True)
class InventoryDigestInput:
    """Inputs required to verify Gate-0 inventory record and payload digests."""

    source_records: Sequence[Any]
    discovery_records: Sequence[Any]
    policy_decision_id: str
    inventory_digest: str


def require_expected_egress_digest(expected_digest: str | None) -> str:
    """Require callers to supply an explicit non-empty egress manifest digest."""
    if not isinstance(expected_digest, str):
        raise PolicyDenied("expected_egress_manifest_digest is required")
    if not expected_digest.strip():
        raise PolicyDenied("expected_egress_manifest_digest is required")
    return expected_digest


def _check_boundary_field(actual: str, expected: str, message: str) -> None:
    if actual != expected:
        raise PolicyDenied(message)


def precheck_discovery_policy_boundary(
    policy: PolicyDecision,
    expected_egress_manifest_digest: str | None,
) -> str:
    """Fail closed on hostile policy boundaries or omitted egress digests.

    Open Gate-0 freeze dependency (Finding OT-2026-014): direct callers of
    ``gate0.inventory.build_inventory``, ``gate0.stages.inventory.inventory``,
    and ``gate0.execution._stage_inventory`` bypass this check while
    ``src/gate0/`` remains frozen.
    """
    if not isinstance(policy, PolicyDecision):
        raise PolicyDenied("missing discovery policy")
    pinned_egress = require_expected_egress_digest(expected_egress_manifest_digest)
    _check_boundary_field(
        policy.provider_model_boundary,
        EXPECTED_PROVIDER_MODEL_BOUNDARY,
        "provider boundary mismatch",
    )
    _check_boundary_field(
        policy.retention_class,
        EXPECTED_RETENTION_CLASS,
        "retention class mismatch",
    )
    _check_boundary_field(
        policy.egress_manifest_digest,
        pinned_egress,
        "egress manifest mismatch",
    )
    return pinned_egress


def _is_valid_record_row(row: Any) -> bool:
    if not isinstance(row, dict):
        return False
    try:
        return row.get("record_digest") == record_digest(row)
    except (TypeError, ValueError):
        return False


def _records_have_valid_digests(
    source_records: Sequence[Any],
    discovery_records: Sequence[Any],
) -> bool:
    return all(_is_valid_record_row(row) for row in (*source_records, *discovery_records))


def _canonical_inventory_digest(
    source_records: Sequence[Any],
    discovery_records: Sequence[Any],
    policy_decision_id: str,
) -> str:
    body = {
        "source_records": list(source_records),
        "discovery_records": list(discovery_records),
        "policy_decision_id": policy_decision_id,
    }
    return digest_bytes(canonical_bytes(body))


def _row_auth_id(row: Any) -> Any:
    if not isinstance(row, dict):
        return None
    payload = row.get("payload")
    return payload.get("discovery_authorization_id") if isinstance(payload, dict) else None


def _index_discovery_by_auth_id(discovery_records: Sequence[Any]) -> dict[Any, Any]:
    indexed: dict[Any, Any] = {}
    for row in discovery_records:
        auth_id = _row_auth_id(row)
        if auth_id is not None:
            indexed[auth_id] = row
    return indexed


def _legacy_unsorted_discovery_records(
    source_records: Sequence[Any],
    discovery_records: Sequence[Any],
) -> list[Any] | None:
    auth_by_id = _index_discovery_by_auth_id(discovery_records)
    ordered = [auth_by_id.get(_row_auth_id(row)) for row in source_records]
    if not ordered or None in ordered:
        return None
    return ordered


def _matches_legacy_unsorted_digest(digest_input: InventoryDigestInput) -> bool:
    ordered_auth = _legacy_unsorted_discovery_records(
        digest_input.source_records,
        digest_input.discovery_records,
    )
    if ordered_auth is None:
        return False
    legacy_digest = _canonical_inventory_digest(
        digest_input.source_records,
        ordered_auth,
        digest_input.policy_decision_id,
    )
    return legacy_digest == digest_input.inventory_digest


def _digest_matches(
    digest_input: InventoryDigestInput,
    *,
    allow_legacy_unsorted_digest: bool,
) -> bool:
    canonical = _canonical_inventory_digest(
        digest_input.source_records,
        digest_input.discovery_records,
        digest_input.policy_decision_id,
    )
    if canonical == digest_input.inventory_digest:
        return True
    if allow_legacy_unsorted_digest:
        return _matches_legacy_unsorted_digest(digest_input)
    return False


def verify_inventory_digest_input(
    digest_input: InventoryDigestInput,
    *,
    allow_legacy_unsorted_digest: bool = False,
) -> bool:
    """Verify record digests and inventory_digest strictly unless legacy mode is enabled."""
    if not _records_have_valid_digests(
        digest_input.source_records,
        digest_input.discovery_records,
    ):
        return False
    return _digest_matches(
        digest_input,
        allow_legacy_unsorted_digest=allow_legacy_unsorted_digest,
    )


def verify_inventory_payload_digest(
    payload: InventoryPayload,
    *,
    allow_legacy_unsorted_digest: bool = False,
) -> None:
    """Verify record digests and canonical inventory_digest on an InventoryPayload.

    Rejects multi-revision payloads whose ``inventory_digest`` was hashed over
    unsorted ``auth_rows`` unless ``allow_legacy_unsorted_digest=True`` is
    explicitly requested.  Open Gate-0 freeze dependency (Finding OT-2026-014):
    ``src/gate0/inventory.py`` still hashes unsorted ``auth_rows`` while frozen.
    """
    if type(payload) is not InventoryPayload:
        raise ValueError("binding inventory has an invalid type")
    digest_input = InventoryDigestInput(
        source_records=payload.source_records,
        discovery_records=payload.discovery_records,
        policy_decision_id=payload.policy_decision.policy_decision_id,
        inventory_digest=payload.inventory_digest,
    )
    if not verify_inventory_digest_input(
        digest_input,
        allow_legacy_unsorted_digest=allow_legacy_unsorted_digest,
    ):
        raise ValueError("inventory digest mismatch")
