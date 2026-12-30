"""Durable aggregate authorization and query/constructor debit leases.

This module owns authorization consumption and accounting only. Retrieval, artifact
verification, embedding, ranking and runtime construction belong to other layers.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import time
from types import MappingProxyType
from typing import Mapping
import uuid

from gate0.canonical_json import canonical_bytes


_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_AUTH_FIELDS = frozenset({
    "schema_id", "authorization_reference", "session_id", "snapshot_sha256", "members",
    "compatibility_sha256", "runtime_identity", "query_implementation_sha256", "library_implementation_sha256",
    "direct_modality_identity_path", "direct_modality_identity_sha256", "state_root_path",
    "state_root_device", "state_root_inode", "operation_scope", "issued_at", "expires_at",
    "max_query_seconds", "max_query_chars", "max_members", "max_occurrences", "max_window_rows",
    "max_result_candidates", "max_vector_bytes", "max_artifact_bytes", "max_member_artifact_bytes",
    "max_top_k", "query_budget", "constructor_budget", "max_rss_bytes",
    "max_mps_driver_bytes", "max_temp_bytes",
})
_ARTIFACTS = frozenset({
    "manifest.json", "index.sqlite", "vectors.f32", "committed-mirror.json",
    "finalization-intent.json", "seal-receipt.json",
})
_AUTH_DIGEST_FIELDS = (
    "snapshot_sha256", "compatibility_sha256", "query_implementation_sha256",
    "library_implementation_sha256", "direct_modality_identity_sha256",
)
_AUTH_INT_FIELDS = (
    "state_root_device", "state_root_inode", "max_query_chars", "max_members",
    "max_occurrences", "max_window_rows", "max_result_candidates", "max_vector_bytes",
    "max_artifact_bytes", "max_member_artifact_bytes", "max_top_k", "query_budget",
    "constructor_budget", "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
)
_MEMBER_DIGEST_FIELDS = (
    "startup_sha256", "workload_manifest_sha256", "reservation_sha256",
    "completion_sha256", "terminal_sha256", "source_sha256", "temporal_binding_sha256",
)
_LEDGER_EVENTS = frozenset({
    "RESERVED", "CONSTRUCTOR_CLAIMED", "CONSTRUCTOR_COMPLETED", "OUTCOME",
})
_OUTCOME_DISPOSITIONS = frozenset({
    "COMPLETED", "REFUSED_BEFORE_CONSTRUCTOR", "FAILED_BEFORE_CONSTRUCTOR",
    "FAILED_AFTER_CONSTRUCTOR", "UNKNOWN_AFTER_CRASH",
})
_PRE_CONSTRUCTOR_DISPOSITIONS = frozenset({
    "REFUSED_BEFORE_CONSTRUCTOR", "FAILED_BEFORE_CONSTRUCTOR",
})
_LEASE_READ_BOUND_KEYS = (
    "max_window_rows", "max_result_candidates", "max_vector_bytes",
    "max_artifact_bytes", "max_member_artifact_bytes", "max_members", "max_occurrences",
)
_MAX_INT = (1 << 63) - 1
_MAX_LEDGER_BYTES = 64 * 1024 * 1024
_MAX_LEDGER_EVENT_BYTES = 1024
_MAX_EFFECTIVE_DEBITS = _MAX_LEDGER_BYTES // (4 * _MAX_LEDGER_EVENT_BYTES)
_LEDGER = "debits.jsonl"
_AUTH_FILE = "authorization.json"
_LOCK_FILE = ".session.lock"
_SESSION_SEAL = object()
_GATE_SEAL = object()
_LEASE_SEAL = object()


class PersonalLocalLibrarySearchDenied(ValueError):
    """An aggregate authorization, session or debit failed closed."""


def _digest(value: object, label: str) -> str:
    if type(value) is not str or _DIGEST.fullmatch(value) is None:
        raise PersonalLocalLibrarySearchDenied(f"{label}_INVALID")
    return value


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("DUPLICATE_FIELD")
        result[key] = value
    return result


def _parse_time(value: object) -> datetime:
    if type(value) is not str:
        raise ValueError("TIME_INVALID")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("TIME_INVALID")
    return parsed.astimezone(timezone.utc)


def _safe_int(value: object, name: str) -> int:
    if type(value) is not int or not 0 < value <= _MAX_INT:
        raise PersonalLocalLibrarySearchDenied(f"{name}_INVALID")
    return value


def _freeze(value: object) -> object:
    if type(value) is dict:
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if type(value) is list:
        return tuple(_freeze(item) for item in value)
    return value


@dataclass(slots=True)
class _AuthorizationMemberAccumulator:
    seen_ids: set[tuple[object, object, object]] = field(default_factory=set)
    seen_occurrences: set[object] = field(default_factory=set)
    ordered_identities: list[tuple[bytes, bytes, bytes]] = field(default_factory=list)
    total_rows: int = 0
    total_vector_bytes: int = 0
    total_artifact_bytes: int = 0
    retention_deadlines: list[datetime] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class _OutcomeObservation:
    disposition: str
    constructor_entries: int | None
    query_encoding_attempts: int | None
    query_encoding_successes: int | None


def _decode_authorization_bytes(raw: bytes, expected_sha256: str) -> dict[str, object]:
    if type(raw) is not bytes or len(raw) > 1_048_576:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_BYTES_INVALID")
    expected = _digest(expected_sha256, "LIBRARY_AUTHORIZATION_EXPECTED_DIGEST")
    if hashlib.sha256(raw).hexdigest() != expected:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_DIGEST_MISMATCH")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_JSON_INVALID") from exc
    if type(value) is not dict or frozenset(value) != _AUTH_FIELDS:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_FIELDS_INVALID")
    if canonical_bytes(value) != raw:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_NONCANONICAL")
    return value


def _validate_authorization_header(value: dict[str, object]) -> None:
    if value["schema_id"] != "vip.personal-local.library-search-session-authorization.v1":
        raise PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_SCHEMA_INVALID")
    if value["operation_scope"] != "SEARCH_ONLY":
        raise PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_SCOPE_INVALID")
    for name in ("authorization_reference", "session_id"):
        text = value[name]
        if type(text) is not str or not text.strip():
            raise PersonalLocalLibrarySearchDenied(f"LIBRARY_{name.upper()}_INVALID")
        if len(text) > 240 or any(ord(character) < 0x20 for character in text):
            raise PersonalLocalLibrarySearchDenied(f"LIBRARY_{name.upper()}_INVALID")
    if _ID.fullmatch(value["session_id"]) is None:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_SESSION_ID_INVALID")


def _validate_authorization_references(value: dict[str, object]) -> None:
    for name in _AUTH_DIGEST_FIELDS:
        _digest(value[name], f"LIBRARY_{name.upper()}")
    if type(value["runtime_identity"]) is not str or not value["runtime_identity"]:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_RUNTIME_IDENTITY_INVALID")
    for name in ("direct_modality_identity_path", "state_root_path"):
        raw_path = value[name]
        if type(raw_path) is not str:
            raise PersonalLocalLibrarySearchDenied(f"LIBRARY_{name.upper()}_INVALID")
        path = Path(raw_path)
        if not path.is_absolute() or ".." in path.parts:
            raise PersonalLocalLibrarySearchDenied(f"LIBRARY_{name.upper()}_INVALID")


def _validate_authorization_bounds(value: dict[str, object]) -> None:
    for name in _AUTH_INT_FIELDS:
        _safe_int(value[name], f"LIBRARY_{name.upper()}")
    if value["max_query_chars"] > 65536 or value["max_members"] > 100000:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_BOUND_UNSUPPORTED")
    relations = (
        (value["max_result_candidates"], value["max_window_rows"]),
        (value["max_vector_bytes"], value["max_artifact_bytes"]),
        (value["max_member_artifact_bytes"], value["max_artifact_bytes"]),
        (value["max_top_k"], value["max_result_candidates"]),
        (value["max_occurrences"], value["max_members"]),
    )
    if any(left > right for left, right in relations):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_BOUND_RELATION_INVALID")


def _validate_authorization_window(value: dict[str, object]) -> datetime:
    seconds = value["max_query_seconds"]
    if type(seconds) not in (int, float) or not 0 < seconds < float("inf"):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_QUERY_DEADLINE_INVALID")
    try:
        issued, expires = _parse_time(value["issued_at"]), _parse_time(value["expires_at"])
    except (TypeError, ValueError) as exc:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_TIME_INVALID") from exc
    if expires <= issued:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_TIME_INVALID")
    if datetime.now(timezone.utc) < issued:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_NOT_YET_VALID")
    return expires


def _parse_member_contract(member: object) -> tuple[dict[str, object], object, object]:
    from .personal_local_library_snapshot import LibraryMemberRef
    from .personal_local_video import PersonalLocalCompletionReceipt, PersonalLocalStartupConfig

    try:
        normalized = LibraryMemberRef.from_dict(member).to_dict()
        startup_raw = canonical_bytes(normalized["startup_config"])
        startup_record = PersonalLocalStartupConfig.from_canonical_bytes(
            startup_raw, expected_sha256=normalized["startup_sha256"],
        )
        completion_raw = canonical_bytes(normalized["completion_record"])
        completion_record = PersonalLocalCompletionReceipt.from_canonical_bytes(
            completion_raw, expected_sha256=normalized["completion_sha256"],
        )
    except (TypeError, ValueError, KeyError) as exc:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_CANONICAL_CONTRACT_INVALID") from exc
    return normalized, startup_record, completion_record


def _record_member_identity(
    member: dict[str, object], acc: _AuthorizationMemberAccumulator,
) -> None:
    identity = (member["attempt_id"], member["video_generation_id"], member["video_revision_id"])
    occurrence = member["occurrence_id"]
    if identity in acc.seen_ids or occurrence in acc.seen_occurrences:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_DUPLICATE")
    acc.seen_ids.add(identity)
    acc.seen_occurrences.add(occurrence)
    if type(identity[0]) is not str or not identity[0]:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_IDENTITY_INVALID")
    if _DIGEST.fullmatch(identity[1]) is None:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_IDENTITY_INVALID")
    if type(identity[2]) is not str or str(uuid.UUID(identity[2])) != identity[2]:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_IDENTITY_INVALID")
    acc.ordered_identities.append(tuple(part.encode("utf-8") for part in identity))
    if type(occurrence) is not str or not occurrence:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_OCCURRENCE_INVALID")


def _validate_member_evidence_binding(member: dict[str, object], state_root_path: str) -> None:
    startup = member["startup_config"]
    completion = member["completion_record"]
    expected_pairs = (
        (hashlib.sha256(canonical_bytes(startup)).hexdigest(), member["startup_sha256"]),
        (startup.get("workload_manifest_sha256"), member["workload_manifest_sha256"]),
        (startup.get("output_root"), state_root_path),
        (completion.get("attempt_id"), member["attempt_id"]),
        (completion.get("terminal_disposition"), "SUCCEEDED"),
        (completion.get("source_identity"), member["occurrence_id"]),
        (completion.get("source_revision_id"), member["source_revision_id"]),
        (completion.get("source_sha256"), member["source_sha256"]),
        (completion.get("temporal_binding_sha256"), member["temporal_binding_sha256"]),
        (hashlib.sha256(canonical_bytes(completion)).hexdigest(), member["completion_sha256"]),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_EVIDENCE_BINDING_INVALID")


def _validate_member_artifacts(
    member: dict[str, object], max_member_artifact_bytes: int,
) -> tuple[int, int]:
    inventory = member["artifact_inventory"]
    sizes = member["artifact_sizes"]
    if type(inventory) is not dict or frozenset(inventory) != _ARTIFACTS:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_ARTIFACTS_INVALID")
    if type(sizes) is not dict or frozenset(sizes) != _ARTIFACTS:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_ARTIFACTS_INVALID")
    for digest in inventory.values():
        _digest(digest, "LIBRARY_MEMBER_ARTIFACT_DIGEST")
    logical_inventory = {
        "manifest": inventory["manifest.json"], "database": inventory["index.sqlite"],
        "vectors": inventory["vectors.f32"], "committed_mirror": inventory["committed-mirror.json"],
        "finalization_intent": inventory["finalization-intent.json"],
        "seal": inventory["seal-receipt.json"],
    }
    expected_inventory = hashlib.sha256(canonical_bytes(logical_inventory)).hexdigest()
    if member["completion_record"].get("artifact_inventory_sha256") != expected_inventory:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_INVENTORY_BINDING_INVALID")
    member_artifact_sum = 0
    for size in sizes.values():
        _safe_int(size, "LIBRARY_MEMBER_ARTIFACT_SIZE")
        if size > max_member_artifact_bytes:
            raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_ARTIFACT_BOUND_EXCEEDED")
        member_artifact_sum += size
    if member_artifact_sum > max_member_artifact_bytes:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_ARTIFACT_BOUND_EXCEEDED")
    return sizes["vectors.f32"], member_artifact_sum


def _accumulate_member_totals(
    member: dict[str, object], vector_sum: int, artifact_sum: int,
    acc: _AuthorizationMemberAccumulator,
) -> None:
    rows = member["persisted_window_count"]
    _safe_int(rows, "LIBRARY_MEMBER_WINDOW_COUNT")
    deltas = (
        (acc.total_rows, rows),
        (acc.total_vector_bytes, vector_sum),
        (acc.total_artifact_bytes, artifact_sum),
    )
    if any(current > _MAX_INT - delta for current, delta in deltas):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_AGGREGATE_BOUND_OVERFLOW")
    acc.total_rows += rows
    acc.total_vector_bytes += vector_sum
    acc.total_artifact_bytes += artifact_sum


def _validate_member_retention(member: dict[str, object], value: dict[str, object]) -> datetime:
    startup = member["startup_config"]
    try:
        ceilings = startup["resource_ceilings"]
        if type(ceilings) is not dict:
            raise ValueError("resource ceilings")
        ceiling_checks = (
            (value["max_query_seconds"], startup["max_wall_clock_seconds"]),
            (value["max_rss_bytes"], ceilings["max_rss_bytes"]),
            (value["max_mps_driver_bytes"], ceilings["max_mps_driver_bytes"]),
            (value["max_temp_bytes"], ceilings["max_temp_bytes"]),
        )
        if any(requested > allowed for requested, allowed in ceiling_checks):
            raise ValueError("resource ceilings")
        retention = startup["retention_policy"]
        if type(retention) is not dict or retention.get("retain_vectors") is not True:
            raise ValueError("retention")
        days = retention.get("expires_after_days")
        if type(days) is not int or days <= 0:
            raise ValueError("retention")
        return _parse_time(member["finished_at"]) + timedelta(days=days)
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_RETENTION_INVALID") from exc


def _validate_member_terminal(member: dict[str, object]) -> None:
    for name in _MEMBER_DIGEST_FIELDS:
        _digest(member[name], f"LIBRARY_MEMBER_{name.upper()}")
    terminal = {
        "schema_id": "vip.personal-local.attempt-terminal.v1",
        "attempt_id": member["attempt_id"],
        "disposition": "SUCCEEDED",
        "reservation_sha256": member["reservation_sha256"],
        "finished_at": member["finished_at"],
        "completion_sha256": member["completion_sha256"],
    }
    if hashlib.sha256(canonical_bytes(terminal)).hexdigest() != member["terminal_sha256"]:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_TERMINAL_BINDING_INVALID")


def _validate_member(
    raw_member: object, value: dict[str, object], acc: _AuthorizationMemberAccumulator,
) -> None:
    member, startup_record, completion_record = _parse_member_contract(raw_member)
    _record_member_identity(member, acc)
    _validate_member_evidence_binding(member, value["state_root_path"])
    vector_sum, artifact_sum = _validate_member_artifacts(member, value["max_member_artifact_bytes"])
    if (startup_record.output_root != value["state_root_path"]
            or completion_record.attempt_id != member["attempt_id"]):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_RECORD_BINDING_INVALID")
    _accumulate_member_totals(member, vector_sum, artifact_sum, acc)
    acc.retention_deadlines.append(_validate_member_retention(member, value))
    _validate_member_terminal(member)


def _validate_authorization_aggregates(
    value: dict[str, object], expires: datetime, acc: _AuthorizationMemberAccumulator,
) -> None:
    if len(acc.seen_occurrences) > value["max_occurrences"]:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_OCCURRENCE_BOUND_EXCEEDED")
    if acc.ordered_identities != sorted(acc.ordered_identities):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_ORDER_INVALID")
    aggregate_checks = (
        (acc.total_rows, value["max_window_rows"]),
        (acc.total_rows, value["max_result_candidates"]),
        (acc.total_vector_bytes, value["max_vector_bytes"]),
        (acc.total_artifact_bytes, value["max_artifact_bytes"]),
    )
    if any(total > limit for total, limit in aggregate_checks):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_AGGREGATE_BOUND_EXCEEDED")
    if expires > min(acc.retention_deadlines):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_EXCEEDS_RETENTION")
    if min(value["query_budget"], value["constructor_budget"]) > _MAX_EFFECTIVE_DEBITS:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_SESSION_BUDGET_EXCEEDS_LEDGER_CAPACITY")


def _parse_ledger_entry(line: bytes, sequence: int, previous: str) -> dict[str, object]:
    try:
        item = json.loads(line.decode("utf-8"), object_pairs_hook=_unique_fields)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_LEDGER_INVALID") from exc
    if type(item) is not dict or canonical_bytes(item) != line:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_LEDGER_NONCANONICAL")
    digest = item.pop("sha256", None)
    if item.get("sequence") != sequence or item.get("previous_sha256") != previous:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_LEDGER_CHAIN_INVALID")
    if hashlib.sha256(canonical_bytes(item)).hexdigest() != digest:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_LEDGER_CHAIN_INVALID")
    item["sha256"] = digest
    if item.get("event") not in _LEDGER_EVENTS:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_LEDGER_EVENT_INVALID")
    return item


def _validate_reserved_ledger_entry(
    item: dict[str, object], debit_ids: set[str],
    authorization: PersonalLocalLibrarySearchSessionAuthorization | None,
) -> None:
    payload = item.get("payload")
    if type(payload) is not dict or type(payload.get("debit_id")) is not str:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_LEDGER_RESERVATION_INVALID")
    if payload["debit_id"] in debit_ids:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_LEDGER_DUPLICATE_DEBIT")
    debit_ids.add(payload["debit_id"])
    if authorization is None:
        return
    auth_value = authorization.to_dict()
    if (payload.get("authorization_sha256") != authorization.sha256
            or payload.get("snapshot_sha256") != auth_value["snapshot_sha256"]):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_LEDGER_AUTHORIZATION_MISMATCH")


def _has_debit_event(entries: list[dict[str, object]], debit_id: str, event: str) -> bool:
    return any(
        entry["event"] == event and entry["payload"]["debit_id"] == debit_id
        for entry in entries
    )


def _validate_outcome_observations(obs: _OutcomeObservation) -> None:
    if obs.disposition not in _OUTCOME_DISPOSITIONS:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_OUTCOME_INVALID")
    values = (obs.constructor_entries, obs.query_encoding_attempts, obs.query_encoding_successes)
    if any(value is not None and (type(value) is not int or value < 0) for value in values):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_OUTCOME_OBSERVATION_INVALID")
    if any(value is not None and value > 1 for value in values):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_OUTCOME_OBSERVATION_EXCEEDS_SINGLE_QUERY")
    attempts, successes = obs.query_encoding_attempts, obs.query_encoding_successes
    if None not in (attempts, successes) and successes > attempts:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_OUTCOME_OBSERVATION_RELATION_INVALID")


def _validate_completed_outcome(
    obs: _OutcomeObservation, claimed: bool, constructor_completed: bool,
) -> None:
    if not claimed or not constructor_completed:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_OUTCOME_CONSTRUCTOR_INCOMPLETE")
    completed_counts = (
        obs.constructor_entries, obs.query_encoding_attempts, obs.query_encoding_successes,
    )
    if completed_counts != (1, 1, 1):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_OUTCOME_COMPLETION_OBSERVATIONS_INVALID")


def _validate_outcome_ledger_state(
    entries: list[dict[str, object]], debit_id: str, obs: _OutcomeObservation,
) -> None:
    claimed = _has_debit_event(entries, debit_id, "CONSTRUCTOR_CLAIMED")
    constructor_completed = _has_debit_event(entries, debit_id, "CONSTRUCTOR_COMPLETED")
    if obs.disposition in _PRE_CONSTRUCTOR_DISPOSITIONS and claimed:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_OUTCOME_CONSTRUCTOR_STATE_MISMATCH")
    if obs.disposition == "FAILED_AFTER_CONSTRUCTOR" and not claimed:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_OUTCOME_CONSTRUCTOR_STATE_MISMATCH")
    if obs.disposition == "COMPLETED":
        _validate_completed_outcome(obs, claimed, constructor_completed)
    if obs.constructor_entries == 1 and not claimed:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_OUTCOME_CONSTRUCTOR_STATE_MISMATCH")
    if _has_debit_event(entries, debit_id, "OUTCOME"):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_OUTCOME_REPLAY")


def _validate_query_request(
    value: dict[str, object], query: str, top_k: int, executor: object,
) -> None:
    if type(query) is not str or not query.strip():
        raise PersonalLocalLibrarySearchDenied("LIBRARY_QUERY_INVALID")
    if len(query) > value["max_query_chars"]:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_QUERY_INVALID")
    max_top_k = min(value["max_top_k"], value["max_result_candidates"])
    if type(top_k) is not int or not 1 <= top_k <= max_top_k:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_TOP_K_INVALID")
    if not callable(getattr(executor, "execute", None)):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_EXECUTOR_INVALID")


@dataclass(frozen=True, slots=True, init=False)
class PersonalLocalLibrarySearchSessionAuthorization:
    _raw: bytes
    _value: object

    def __init__(self, *args: object, **kwargs: object) -> None:
        raise TypeError("LIBRARY_SEARCH_AUTHORIZATION_REQUIRES_CANONICAL_VALIDATION")

    @classmethod
    def from_canonical_bytes(cls, raw: bytes, *, expected_sha256: str
                             ) -> "PersonalLocalLibrarySearchSessionAuthorization":
        value = _decode_authorization_bytes(raw, expected_sha256)
        _validate_authorization_header(value)
        _validate_authorization_references(value)
        _validate_authorization_bounds(value)
        expires = _validate_authorization_window(value)
        members = value["members"]
        if type(members) is not list or not members:
            raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_COUNT_INVALID")
        if len(members) > value["max_members"]:
            raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_COUNT_INVALID")
        acc = _AuthorizationMemberAccumulator()
        for member in members:
            _validate_member(member, value, acc)
        _validate_authorization_aggregates(value, expires, acc)
        auth = object.__new__(cls)
        object.__setattr__(auth, "_raw", raw)
        object.__setattr__(auth, "_value", _freeze(value))
        return auth

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self._raw).hexdigest()

    def to_dict(self) -> dict[str, object]:
        return json.loads(self._raw.decode("utf-8"))


@dataclass(frozen=True, slots=True, init=False)
class PersonalLocalLibrarySearchConstructionGate:
    authorization_sha256: str
    snapshot_sha256: str
    query_id: str
    debit_id: str
    runtime_identity: str
    compatibility_sha256: str
    query_implementation_sha256: str
    library_implementation_sha256: str
    monotonic_deadline: float
    _session: "PersonalLocalLibrarySearchSession"
    _seal: object

    def __init__(self, *args: object, **kwargs: object) -> None:
        raise TypeError("LIBRARY_CONSTRUCTION_GATE_REQUIRES_SESSION")

    def claim_constructor(self) -> None:
        if self._seal is not _GATE_SEAL:
            raise PersonalLocalLibrarySearchDenied("LIBRARY_CONSTRUCTION_GATE_INVALID")
        self._session._claim_constructor(self.debit_id)

    def record_constructor_completion(self) -> None:
        if self._seal is not _GATE_SEAL:
            raise PersonalLocalLibrarySearchDenied("LIBRARY_CONSTRUCTION_GATE_INVALID")
        self._session._record_constructor_completion(self.debit_id)


@dataclass(frozen=True, slots=True, init=False)
class AuthorizedLibraryQuery:
    query_id: str
    authorization_sha256: str
    snapshot_sha256: str
    query_implementation_sha256: str
    library_implementation_sha256: str
    members: tuple[Mapping[str, object], ...]
    query: str
    top_k: int
    monotonic_deadline: float
    read_bounds: Mapping[str, int]
    construction_gate: PersonalLocalLibrarySearchConstructionGate
    _session: "PersonalLocalLibrarySearchSession"
    _debit_id: str
    _seal: object

    def __init__(self, *args: object, **kwargs: object) -> None:
        raise TypeError("AUTHORIZED_LIBRARY_QUERY_REQUIRES_SESSION")

    def record_outcome(self, disposition: str, *, constructor_entries: int | None,
                       query_encoding_attempts: int | None, query_encoding_successes: int | None) -> None:
        if self._seal is not _LEASE_SEAL:
            raise PersonalLocalLibrarySearchDenied("AUTHORIZED_LIBRARY_QUERY_INVALID")
        self._session._record_outcome(
            self._debit_id, disposition, constructor_entries=constructor_entries,
            query_encoding_attempts=query_encoding_attempts,
            query_encoding_successes=query_encoding_successes,
        )


class PersonalLocalLibrarySearchSession:
    def __init__(self, *, authorization: PersonalLocalLibrarySearchSessionAuthorization,
                 directory: Path, initialize: bool):
        if type(authorization) is not PersonalLocalLibrarySearchSessionAuthorization:
            raise TypeError("LIBRARY_SEARCH_AUTHORIZATION_REQUIRED")
        value = authorization.to_dict()
        root = Path(value["state_root_path"])
        from .personal_local_video import _open_personal_local_directory, _read_regular_file_at
        root_fd = _open_personal_local_directory(root, create=False)
        try:
            root_info = os.fstat(root_fd)
        finally:
            os.close(root_fd)
        if (root_info.st_dev, root_info.st_ino) != (value["state_root_device"], value["state_root_inode"]):
            raise PersonalLocalLibrarySearchDenied("LIBRARY_STATE_ROOT_IDENTITY_CHANGED")
        direct_path = Path(value["direct_modality_identity_path"])
        direct_parent_fd = _open_personal_local_directory(direct_path.parent, create=False)
        try:
            direct_raw = _read_regular_file_at(direct_parent_fd, direct_path.name, max_bytes=1_048_576)
        finally:
            os.close(direct_parent_fd)
        if hashlib.sha256(direct_raw).hexdigest() != value["direct_modality_identity_sha256"]:
            raise PersonalLocalLibrarySearchDenied("LIBRARY_DIRECT_MODALITY_IDENTITY_CHANGED")
        directory_fd = _open_personal_local_directory(directory, create=initialize)
        if initialize:
            try:
                self._write_new(directory_fd, _AUTH_FILE, authorization._raw)
                self._write_new(directory_fd, _LEDGER, b"")
                self._write_new(directory_fd, _LOCK_FILE, b"")
                os.fsync(directory_fd)
            except BaseException:
                os.close(directory_fd)
                raise
        else:
            stored = self._read_file_at(directory_fd, _AUTH_FILE, 1_048_576)
            if stored != authorization._raw:
                os.close(directory_fd)
                raise PersonalLocalLibrarySearchDenied("LIBRARY_SESSION_AUTHORIZATION_CHANGED")
            self.authorization = authorization
            self._read_ledger_at(directory_fd, authorization)
        self.authorization = authorization
        self._directory = directory
        self._directory_fd = directory_fd
        self._closed = False
        self._active_deadlines: dict[str, float] = {}

    @staticmethod
    def _write_new(directory_fd: int, name: str, raw: bytes) -> None:
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600,
                     dir_fd=directory_fd)
        try:
            offset = 0
            while offset < len(raw):
                offset += os.write(fd, raw[offset:])
            os.fsync(fd)
        finally:
            os.close(fd)

    @staticmethod
    def _read_file_at(directory_fd: int, name: str, maximum: int) -> bytes:
        fd = os.open(name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0),
                     dir_fd=directory_fd)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_size > maximum:
                raise PersonalLocalLibrarySearchDenied("LIBRARY_SESSION_FILE_INVALID")
            raw = bytearray()
            while len(raw) < info.st_size:
                chunk = os.read(fd, min(65536, info.st_size - len(raw)))
                if not chunk:
                    break
                raw.extend(chunk)
            after = os.fstat(fd)
            if (len(raw) != info.st_size or
                    (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns) !=
                    (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)):
                raise PersonalLocalLibrarySearchDenied("LIBRARY_SESSION_FILE_CHANGED")
            return bytes(raw)
        finally:
            os.close(fd)

    @staticmethod
    def _directory_for(authorization: PersonalLocalLibrarySearchSessionAuthorization) -> Path:
        value = authorization.to_dict()
        return Path(value["state_root_path"]) / "library-search-sessions-v1" / value["session_id"]

    def _read_ledger(self) -> list[dict[str, object]]:
        return self._read_ledger_at(self._directory_fd, self.authorization)

    @classmethod
    def _read_ledger_at(cls, directory_fd: int,
                        authorization: PersonalLocalLibrarySearchSessionAuthorization | None = None
                        ) -> list[dict[str, object]]:
        raw = cls._read_file_at(directory_fd, _LEDGER, _MAX_LEDGER_BYTES)
        if not raw:
            return []
        if not raw.endswith(b"\n"):
            raise PersonalLocalLibrarySearchDenied("LIBRARY_LEDGER_TORN_RECORD")
        entries: list[dict[str, object]] = []
        previous = "0" * 64
        debit_ids: set[str] = set()
        for sequence, line in enumerate(raw.splitlines(), 1):
            item = _parse_ledger_entry(line, sequence, previous)
            if item["event"] == "RESERVED":
                _validate_reserved_ledger_entry(item, debit_ids, authorization)
            previous = item["sha256"]
            entries.append(item)
        return entries

    def _append(self, event: str, payload: dict[str, object]) -> dict[str, object]:
        entries = self._read_ledger()
        previous = entries[-1]["sha256"] if entries else "0" * 64
        body = {"sequence": len(entries) + 1, "event": event, "payload": payload,
                "previous_sha256": previous}
        digest = hashlib.sha256(canonical_bytes(body)).hexdigest()
        raw = self._read_file_at(self._directory_fd, _LEDGER, _MAX_LEDGER_BYTES)
        record = canonical_bytes({**body, "sha256": digest}) + b"\n"
        if len(record) > _MAX_LEDGER_EVENT_BYTES:
            raise PersonalLocalLibrarySearchDenied("LIBRARY_LEDGER_EVENT_TOO_LARGE")
        if len(raw) > _MAX_LEDGER_BYTES - len(record):
            raise PersonalLocalLibrarySearchDenied("LIBRARY_LEDGER_CAPACITY_EXCEEDED")
        raw += record
        directory_fd = self._directory_fd
        temp_name = f".ledger-{secrets.token_hex(12)}.tmp"
        try:
            fd = os.open(temp_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                         0o600, dir_fd=directory_fd)
            try:
                offset = 0
                while offset < len(raw):
                    written = os.write(fd, raw[offset:])
                    if written <= 0:
                        raise OSError("LIBRARY_LEDGER_SHORT_WRITE")
                    offset += written
                os.fsync(fd)
            finally:
                os.close(fd)
            os.replace(temp_name, _LEDGER, src_dir_fd=directory_fd, dst_dir_fd=directory_fd)
            os.fsync(directory_fd)
        finally:
            try:
                os.unlink(temp_name, dir_fd=directory_fd)
            except FileNotFoundError:
                pass
            # The session retains this descriptor until close().
        return {**body, "sha256": digest}

    def _reserve(self, query: str, top_k: int) -> str:
        value = self.authorization.to_dict()
        query_id = secrets.token_hex(16)
        now = datetime.now(timezone.utc)
        if now >= _parse_time(value["expires_at"]):
            raise PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_EXPIRED")
        with self._locked():
            entries = self._read_ledger()
            reservations = [item for item in entries if item["event"] == "RESERVED"]
            if len(reservations) >= value["query_budget"] or len(reservations) >= value["constructor_budget"]:
                raise PersonalLocalLibrarySearchDenied("LIBRARY_QUERY_OR_CONSTRUCTOR_BUDGET_EXHAUSTED")
            self._append("RESERVED", {"debit_id": query_id, "authorization_sha256": self.authorization.sha256,
                "snapshot_sha256": value["snapshot_sha256"], "query_sha256": hashlib.sha256(query.encode()).hexdigest(),
                "top_k": top_k, "reserved_at": now.isoformat().replace("+00:00", "Z"),
                "constructor_entries": None, "query_encoding_attempts": None,
                "query_encoding_successes": None, "terminal_outcome": "UNKNOWN_AFTER_CRASH"})
        return query_id

    @contextmanager
    def _locked(self):
        fd = os.open(_LOCK_FILE, os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), dir_fd=self._directory_fd)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)

    def _find_debit(self, debit_id: str) -> dict[str, object]:
        for entry in self._read_ledger():
            payload = entry["payload"]
            if entry["event"] == "RESERVED" and payload["debit_id"] == debit_id:
                return {**payload, "sequence": entry["sequence"]}
        raise PersonalLocalLibrarySearchDenied("LIBRARY_DEBIT_UNKNOWN")

    def _claim_constructor(self, debit_id: str) -> None:
        with self._locked():
            if time.monotonic() >= self._active_deadlines.get(debit_id, float("inf")):
                raise PersonalLocalLibrarySearchDenied("LIBRARY_QUERY_DEADLINE_EXCEEDED")
            if datetime.now(timezone.utc) >= _parse_time(self.authorization.to_dict()["expires_at"]):
                raise PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_EXPIRED")
            reservation = self._find_debit(debit_id)
            entries = self._read_ledger()
            claims = [entry for entry in entries if entry["event"] == "CONSTRUCTOR_CLAIMED"
                      and entry["payload"]["debit_id"] == debit_id]
            outcomes = [entry for entry in entries if entry["event"] == "OUTCOME"
                        and entry["payload"]["debit_id"] == debit_id]
            if claims or outcomes:
                raise PersonalLocalLibrarySearchDenied("LIBRARY_CONSTRUCTOR_ALREADY_CLAIMED_OR_TERMINAL")
            self._append("CONSTRUCTOR_CLAIMED", {"debit_id": debit_id,
                "reservation_sequence": reservation.get("sequence"),
                "claimed_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")})

    def _record_constructor_completion(self, debit_id: str) -> None:
        with self._locked():
            entries = self._read_ledger()
            if not any(entry["event"] == "CONSTRUCTOR_CLAIMED" and entry["payload"]["debit_id"] == debit_id
                       for entry in entries):
                raise PersonalLocalLibrarySearchDenied("LIBRARY_CONSTRUCTOR_NOT_CLAIMED")
            if any(entry["event"] == "CONSTRUCTOR_COMPLETED" and entry["payload"]["debit_id"] == debit_id
                   for entry in entries):
                raise PersonalLocalLibrarySearchDenied("LIBRARY_CONSTRUCTOR_COMPLETION_REPLAY")
            if any(entry["event"] == "OUTCOME" and entry["payload"]["debit_id"] == debit_id
                   for entry in entries):
                raise PersonalLocalLibrarySearchDenied("LIBRARY_CONSTRUCTOR_ALREADY_TERMINAL")
            self._append("CONSTRUCTOR_COMPLETED", {"debit_id": debit_id,
                "completed_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")})

    def _record_outcome(self, debit_id: str, disposition: str, *, constructor_entries: int | None,
                        query_encoding_attempts: int | None, query_encoding_successes: int | None) -> None:
        obs = _OutcomeObservation(
            disposition=disposition,
            constructor_entries=constructor_entries,
            query_encoding_attempts=query_encoding_attempts,
            query_encoding_successes=query_encoding_successes,
        )
        _validate_outcome_observations(obs)
        with self._locked():
            entries = self._read_ledger()
            reservation = self._find_debit(debit_id)
            _validate_outcome_ledger_state(entries, debit_id, obs)
            self._append("OUTCOME", {"debit_id": debit_id, "disposition": disposition,
                "constructor_entries": constructor_entries,
                "query_encoding_attempts": query_encoding_attempts,
                "query_encoding_successes": query_encoding_successes,
                "reservation_sequence": reservation.get("sequence"),
                "recorded_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")})

    def _build_construction_gate(
        self, value: dict[str, object], debit_id: str, deadline: float,
    ) -> PersonalLocalLibrarySearchConstructionGate:
        gate = object.__new__(PersonalLocalLibrarySearchConstructionGate)
        for name, item in {
            "authorization_sha256": self.authorization.sha256,
            "snapshot_sha256": value["snapshot_sha256"],
            "query_id": debit_id, "debit_id": debit_id,
            "runtime_identity": value["runtime_identity"],
            "compatibility_sha256": value["compatibility_sha256"],
            "query_implementation_sha256": value["query_implementation_sha256"],
            "library_implementation_sha256": value["library_implementation_sha256"],
            "monotonic_deadline": deadline, "_session": self, "_seal": _GATE_SEAL,
        }.items():
            object.__setattr__(gate, name, item)
        return gate

    def _build_authorized_query(
        self, value: dict[str, object], gate: PersonalLocalLibrarySearchConstructionGate,
        query: str, top_k: int,
    ) -> AuthorizedLibraryQuery:
        lease = object.__new__(AuthorizedLibraryQuery)
        read_bounds = MappingProxyType({key: value[key] for key in _LEASE_READ_BOUND_KEYS})
        for name, item in {
            "query_id": gate.query_id, "authorization_sha256": self.authorization.sha256,
            "snapshot_sha256": value["snapshot_sha256"],
            "query_implementation_sha256": value["query_implementation_sha256"],
            "library_implementation_sha256": value["library_implementation_sha256"],
            "members": tuple(_freeze(member) for member in value["members"]),
            "query": query, "top_k": top_k, "monotonic_deadline": gate.monotonic_deadline,
            "read_bounds": read_bounds, "construction_gate": gate,
            "_session": self, "_debit_id": gate.debit_id, "_seal": _LEASE_SEAL,
        }.items():
            object.__setattr__(lease, name, item)
        return lease

    def _record_executor_exception(self, debit_id: str) -> None:
        entries = self._read_ledger()
        claimed = _has_debit_event(entries, debit_id, "CONSTRUCTOR_CLAIMED")
        disposition = "FAILED_AFTER_CONSTRUCTOR" if claimed else "FAILED_BEFORE_CONSTRUCTOR"
        try:
            self._record_outcome(
                debit_id, disposition, constructor_entries=None if claimed else 0,
                query_encoding_attempts=None, query_encoding_successes=None,
            )
        except PersonalLocalLibrarySearchDenied:
            pass

    def _verify_executor_outcome(self, debit_id: str) -> None:
        entries = self._read_ledger()
        outcome = next(
            (entry["payload"] for entry in entries
             if entry["event"] == "OUTCOME" and entry["payload"]["debit_id"] == debit_id),
            None,
        )
        if outcome is None:
            entries = self._read_ledger()
            claimed = _has_debit_event(entries, debit_id, "CONSTRUCTOR_CLAIMED")
            disposition = "FAILED_AFTER_CONSTRUCTOR" if claimed else "REFUSED_BEFORE_CONSTRUCTOR"
            self._record_outcome(
                debit_id, disposition, constructor_entries=None if claimed else 0,
                query_encoding_attempts=None, query_encoding_successes=None,
            )
            raise PersonalLocalLibrarySearchDenied("LIBRARY_EXECUTOR_OUTCOME_MISSING")
        completed_fields = (
            outcome["disposition"], outcome["constructor_entries"],
            outcome["query_encoding_attempts"], outcome["query_encoding_successes"],
        )
        if completed_fields != ("COMPLETED", 1, 1, 1):
            raise PersonalLocalLibrarySearchDenied("LIBRARY_EXECUTOR_COMPLETION_NOT_VALIDATED")

    def execute_authorized_query(self, query: str, *, top_k: int, executor: object) -> object:
        if self._closed:
            raise PersonalLocalLibrarySearchDenied("LIBRARY_SESSION_CLOSED")
        value = self.authorization.to_dict()
        _validate_query_request(value, query, top_k, executor)
        debit_id = self._reserve(query, top_k)
        started = time.monotonic()
        authorization_seconds = max(0.0, (_parse_time(value["expires_at"])
            - datetime.now(timezone.utc)).total_seconds())
        if authorization_seconds <= 0:
            raise PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_EXPIRED")
        deadline = started + min(float(value["max_query_seconds"]), authorization_seconds)
        self._active_deadlines[debit_id] = deadline
        gate = self._build_construction_gate(value, debit_id, deadline)
        lease = self._build_authorized_query(value, gate, query, top_k)
        try:
            result = executor.execute(lease)
        except Exception:
            self._record_executor_exception(debit_id)
            raise
        self._verify_executor_outcome(debit_id)
        return result

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            os.close(self._directory_fd)

    def read_ledger_for_test(self) -> list[dict[str, object]]:
        return self._read_ledger()


def initialize_new_authorized_library_session(
    *, trusted_local_preview: Mapping[str, object], stable_authorization_record: bytes,
    expected_authorization_sha256: str | None = None,
) -> PersonalLocalLibrarySearchSession:
    """Consume an existing stable local authorization exactly once."""
    if expected_authorization_sha256 is None:
        expected_authorization_sha256 = hashlib.sha256(stable_authorization_record).hexdigest()
    authorization = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        stable_authorization_record, expected_sha256=expected_authorization_sha256,
    )
    if type(trusted_local_preview) is not dict or frozenset(trusted_local_preview) != frozenset({
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path", "state_root_device",
        "state_root_inode", "direct_modality_identity_path", "direct_modality_identity_sha256",
    }):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_TRUSTED_PREVIEW_INVALID")
    value = authorization.to_dict()
    if datetime.now(timezone.utc) >= _parse_time(value["expires_at"]):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_EXPIRED")
    for name in ("snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
                 "state_root_device", "state_root_inode", "direct_modality_identity_path",
                 "direct_modality_identity_sha256"):
        if canonical_bytes(value[name]) != canonical_bytes(trusted_local_preview[name]):
            raise PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_PREVIEW_MISMATCH")
    directory = PersonalLocalLibrarySearchSession._directory_for(authorization)
    parent = directory.parent
    root = Path(value["state_root_path"])
    from .personal_local_video import _open_personal_local_directory
    root_fd = _open_personal_local_directory(root, create=False)
    try:
        root_info = os.fstat(root_fd)
    finally:
        os.close(root_fd)
    if (root_info.st_dev, root_info.st_ino) != (value["state_root_device"], value["state_root_inode"]):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_STATE_ROOT_IDENTITY_CHANGED")
    parent_fd = _open_personal_local_directory(parent, create=True)
    os.close(parent_fd)
    return PersonalLocalLibrarySearchSession(authorization=authorization, directory=directory, initialize=True)


def open_existing_authorized_library_session(
    *, stable_authorization_record: bytes, expected_authorization_sha256: str,
) -> PersonalLocalLibrarySearchSession:
    authorization = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        stable_authorization_record, expected_sha256=expected_authorization_sha256,
    )
    return PersonalLocalLibrarySearchSession(
        authorization=authorization, directory=PersonalLocalLibrarySearchSession._directory_for(authorization),
        initialize=False,
    )
