"""Immutable Gate-0 failure, invalidation, retention, and rollback records."""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from gate0.identity import digest_bytes, opaque_id, validate_digest

RETENTION_CLASSES = ("SOURCE_REFERENCE", "DERIVED_REPLAYABLE", "DERIVED_RESTRICTED", "AUDIT_MINIMUM", "TOMBSTONE")
ROLLBACK_STATES = ("AVAILABLE", "QUARANTINED", "CLEANUP_PENDING", "CLEANED", "TOMBSTONED")


def membership_digest(refs: tuple[str, ...] | list[str]) -> str:
    values = tuple(sorted(set(refs)))
    if len(values) != len(refs):
        raise ValueError("affected membership must be unique")
    return digest_bytes(("\n".join(values)).encode("utf-8"))


def retention_transition(before: str, after: str) -> str:
    legal = {"AVAILABLE": {"QUARANTINED"}, "QUARANTINED": {"CLEANUP_PENDING"}, "CLEANUP_PENDING": {"CLEANED", "TOMBSTONED"}}
    if after not in ROLLBACK_STATES or after not in legal.get(before, set()):
        raise ValueError(f"illegal retention transition {before}->{after}")
    return after


def rollback_status(status: str, *, cleanup_succeeded: bool, rebuildable: bool = True) -> str:
    if status == "AVAILABLE":
        return retention_transition(status, "QUARANTINED")
    if status == "QUARANTINED":
        return retention_transition(status, "CLEANUP_PENDING")
    if status == "CLEANUP_PENDING":
        if not cleanup_succeeded:
            return status
        return retention_transition(status, "CLEANED" if rebuildable else "TOMBSTONED")
    if status in {"CLEANED", "TOMBSTONED"}:
        return status
    raise ValueError("unknown rollback state")


@dataclass(frozen=True)
class AttemptRecord:
    attempt_id: str
    run_id: str
    stage: str
    idempotency_key: str
    input_digest: str
    config_digest: str
    tool_environment_digest: str
    target_set_digest: str
    error_class: str | None = None
    retry_of: str | None = None
    sealed: bool = True
    stage_status: str = "FAILED"
    exit_code: int = 40
    policy_decision_id: str | None = None
    started_at: str = "1970-01-01T00:00:00Z"
    ended_at: str | None = None
    output_artifact_refs: tuple[Any, ...] = ()
    failure_refs: tuple[str, ...] = ()

    @classmethod
    def create(cls, run_id: str, stage: str, input_digest: str, config_digest: str, tool_environment_digest: str, target_set_digest: str, *, retry_of: str | None = None, error_class: str | None = None, attempt_id: str | None = None, stage_status: str = "FAILED", exit_code: int = 40) -> "AttemptRecord":
        parts = (run_id, stage, input_digest, config_digest, tool_environment_digest)
        joined = b"".join(len(part.encode("utf-8")).to_bytes(8, "big") + part.encode("utf-8") for part in parts)
        key = digest_bytes(joined)
        return cls(attempt_id or opaque_id("attempt", key), run_id, stage, key, input_digest, config_digest, tool_environment_digest, target_set_digest, error_class, retry_of, True, stage_status, exit_code)

    def to_dict(self) -> dict[str, Any]:
        return {"attempt_id": self.attempt_id, "run_id": self.run_id, "stage": self.stage, "idempotency_key": self.idempotency_key, "input_digest": self.input_digest, "config_digest": self.config_digest, "policy_decision_id": self.policy_decision_id, "started_at": self.started_at, "ended_at": self.ended_at, "exit_code": self.exit_code, "stage_status": self.stage_status, "output_artifact_refs": list(self.output_artifact_refs), "retry_of": self.retry_of, "failure_refs": list(self.failure_refs), "tool_environment_digest": self.tool_environment_digest}


@dataclass(frozen=True)
class FailureEvent:
    event_id: str
    event_type: str
    attempt_id: str
    affected_refs: tuple[str, ...]
    reason: str
    before_status: str | None
    after_status: str | None
    authority: str | None
    occurred_at: str
    idempotency_key: str | None = None
    membership_digest: str | None = None
    payload_ref: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"event_id": self.event_id, "event_type": self.event_type, "attempt_id": self.attempt_id, "affected_refs": list(self.affected_refs), "reason": self.reason, "before_status": self.before_status, "after_status": self.after_status, "authority": self.authority, "occurred_at": self.occurred_at, "idempotency_key": self.idempotency_key, "membership_digest": self.membership_digest, "payload_ref": self.payload_ref}


def invalidation_event(attempt_id: str, affected_refs: list[str] | tuple[str, ...], *, reason: str, authority: str, now: str) -> FailureEvent:
    refs = tuple(sorted(affected_refs))
    digest = membership_digest(refs)
    return FailureEvent(opaque_id("event", {"attempt": attempt_id, "type": "INVALIDATION", "refs": refs}), "INVALIDATION", attempt_id, refs, reason, "AVAILABLE", "QUARANTINED", authority, now, membership_digest=digest)


def conserve_targets(planned: int, *, succeeded: int, failed: int, omitted: int, quarantined: int) -> bool:
    values = (planned, succeeded, failed, omitted, quarantined)
    if any(not isinstance(value, int) or value < 0 for value in values):
        raise ValueError("target counts must be non-negative integers")
    if planned != succeeded + failed + omitted + quarantined:
        raise ValueError("target conservation violated")
    return True


def preserve_source(source_before: bytes | str, source_after: bytes | str) -> bool:
    if source_before != source_after:
        raise ValueError("source media was modified")
    return True


@dataclass(frozen=True)
class Tombstone:
    tombstone_id: str
    artifact_id: str
    revision_id: str
    parent_refs: tuple[str, ...]
    permitted_digest: str
    byte_count: int
    reason: str
    policy_ref: str
    run_id: str
    attempt_id: str
    deleted_at: str
    rebuildability: str
    searchable: bool = False

    @classmethod
    def create(cls, artifact_id: str, revision_id: str, parent_refs: tuple[str, ...], *, digest: str, byte_count: int, reason: str, policy_ref: str, run_id: str, attempt_id: str, deleted_at: str, rebuildability: str, raw_media: bytes | None = None, locator: str | None = None) -> "Tombstone":
        validate_digest(digest)
        if raw_media is not None or locator is not None:
            raise ValueError("tombstone cannot contain raw media or locator")
        if byte_count < 0 or rebuildability not in {"rebuildable", "not_rebuildable"}:
            raise ValueError("invalid tombstone")
        seed = {"artifact_id": artifact_id, "revision_id": revision_id, "digest": digest, "deleted_at": deleted_at}
        return cls(opaque_id("tombstone", seed), artifact_id, revision_id, tuple(sorted(parent_refs)), digest, byte_count, reason, policy_ref, run_id, attempt_id, deleted_at, rebuildability)

    def to_dict(self) -> dict[str, Any]:
        return {"tombstone_id": self.tombstone_id, "artifact_id": self.artifact_id, "revision_id": self.revision_id, "parent_refs": list(self.parent_refs), "permitted_digest": self.permitted_digest, "byte_count": self.byte_count, "reason": self.reason, "policy_ref": self.policy_ref, "run_id": self.run_id, "attempt_id": self.attempt_id, "deleted_at": self.deleted_at, "rebuildability": self.rebuildability, "searchable": False}
