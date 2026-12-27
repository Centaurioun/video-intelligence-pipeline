"""Snapshot validation and opt-in preflight helpers for MultiSourceRunJournal."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from ._multi_source_wal import VALID_STATES, canonical_json_bytes

SCHEMA = "vip_fvs.multi_source_run_journal.v1"
TOP_KEYS = frozenset({
    "schema",
    "previous_manifest_digest",
    "current_manifest_digest",
    "generation_id",
    "space_id",
    "operations",
})
OP_KEYS = frozenset({
    "operation_id",
    "action",
    "locator",
    "old_digest",
    "old_revision",
    "new_digest",
    "new_revision",
    "state",
    "error",
})
_OP_IDENTITY_KEYS = tuple(sorted(OP_KEYS - {"state", "error"}))


@dataclass(frozen=True)
class PreflightConfig:
    attestations: Sequence[Mapping[str, Any]] | None
    authorizations: Sequence[Mapping[str, Any]] | None
    authorize_source: Callable[[Any], bool] | None
    output_root: Path | None


def _plan_digest(plan: Any) -> str:
    body = [
        {
            "locator": op.locator,
            "kind": op.kind,
            "old_revision": getattr(op.previous_entry, "revision_id", None),
            "old_digest": getattr(op.previous_entry, "source_sha256", None),
            "new_revision": getattr(op.current_entry, "revision_id", None),
            "new_digest": getattr(op.current_entry, "source_sha256", None),
        }
        for op in plan.operations
    ]
    return hashlib.sha256(canonical_json_bytes(body)).hexdigest()


def _is_opted_in(config: PreflightConfig) -> bool:
    return config.attestations is not None or config.authorizations is not None


def run_preflight(plan: Any, current: Any, config: PreflightConfig) -> None:
    if not _is_opted_in(config):
        return
    if config.authorize_source is None or config.output_root is None:
        from .corpus_admission import CorpusAdmissionError
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    from .multi_source_index import _preflight_batch, _preflight_source_bytes
    _preflight_batch(
        current.entries,
        attestations=config.attestations,
        authorizations=config.authorizations,
        operation="multi-source-reconcile",
        output_root=config.output_root,
        manifest_digest=current.manifest_digest,
        plan_digest=_plan_digest(plan),
        schema_version=getattr(current, "schema_version", None),
    )
    _preflight_source_bytes(current.entries, config.authorize_source)


def validate_identities(identities: tuple[Any, ...], refusal_cls: type[Exception]) -> None:
    if not all(isinstance(value, str) and value for value in identities):
        raise refusal_cls("manifest, generation, and space identities are required")


def _is_valid_batch_size(batch_size: Any) -> bool:
    if isinstance(batch_size, bool):
        return False
    if not isinstance(batch_size, int):
        return False
    return batch_size >= 1


def _is_valid_interval(interval_seconds: Any) -> bool:
    if interval_seconds is None:
        return True
    if isinstance(interval_seconds, bool):
        return False
    if not isinstance(interval_seconds, (int, float)):
        return False
    if not math.isfinite(interval_seconds):
        return False
    return interval_seconds >= 0


def validate_checkpoint_config(batch_size: int, interval_seconds: float | None) -> None:
    if not _is_valid_batch_size(batch_size):
        raise ValueError("checkpoint_batch_size must be an integer >= 1")
    if not _is_valid_interval(interval_seconds):
        raise ValueError("checkpoint_interval_seconds must be a finite non-negative number or None")


def _op_identity_tuple(mapping: Mapping[str, Any]) -> tuple[Any, ...]:
    return tuple(mapping[key] for key in _OP_IDENTITY_KEYS)


def _require_valid_dict(raw: Any, expected_keys: frozenset[str], message: str) -> dict[str, Any]:
    if not isinstance(raw, dict) or set(raw) != expected_keys:
        raise ValueError(message)
    return raw


def _validate_operation_dict(saved: Any, derived: Mapping[str, Any]) -> dict[str, Any]:
    entry = _require_valid_dict(saved, OP_KEYS, "operation closed schema mismatch")
    if _op_identity_tuple(entry) != _op_identity_tuple(derived):
        raise ValueError("operation identity mismatch")
    if entry["state"] not in VALID_STATES:
        raise ValueError("invalid operation state")
    return entry


def _snapshot_identities(raw: Mapping[str, Any]) -> tuple[Any, ...]:
    return (
        raw["previous_manifest_digest"],
        raw["current_manifest_digest"],
        raw["generation_id"],
        raw["space_id"],
    )


def _extract_snapshot_operations(
    raw: Any,
    identities: tuple[str, str, str, str],
    refusal_cls: type[Exception],
) -> Any:
    payload = _require_valid_dict(raw, TOP_KEYS, "closed schema mismatch")
    if payload["schema"] != SCHEMA:
        raise ValueError("closed schema mismatch")
    if _snapshot_identities(payload) != identities:
        raise refusal_cls("journal identity mismatch")
    return payload["operations"]


def _parse_snapshot_operations(
    raw_ops: Any,
    expected_dicts: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    if not isinstance(raw_ops, list) or len(raw_ops) != len(expected_dicts):
        raise ValueError("operation set mismatch")
    return [_validate_operation_dict(saved, derived) for saved, derived in zip(raw_ops, expected_dicts)]


def read_snapshot_operations(
    target: Path,
    identities: tuple[str, str, str, str],
    expected_dicts: Sequence[Mapping[str, Any]],
    refusal_cls: type[Exception],
) -> list[dict[str, Any]]:
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
        raw_ops = _extract_snapshot_operations(raw, identities, refusal_cls)
        return _parse_snapshot_operations(raw_ops, expected_dicts)
    except refusal_cls:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError, KeyError) as exc:
        raise refusal_cls(f"invalid journal: {exc}") from exc
