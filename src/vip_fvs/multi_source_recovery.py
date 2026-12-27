"""Atomic, manifest-bound restart journal for multi-source reconciliation."""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
import time
from typing import Any, Callable, Mapping, Sequence

from .multi_source_lifecycle import plan_multi_source_reconciliation

SCHEMA = "vip_fvs.multi_source_run_journal.v1"
_TOP_KEYS = {"schema", "previous_manifest_digest", "current_manifest_digest", "generation_id", "space_id", "operations"}
_OP_KEYS = {"operation_id", "action", "locator", "old_digest", "old_revision", "new_digest", "new_revision", "state", "error"}


class JournalRefusal(RuntimeError):
    """Journal is corrupt, incompatible, or bound to different inputs."""


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _operation_payload(action: str, locator: str, old: Any, new: Any) -> dict[str, Any]:
    return {
        "action": action,
        "locator": locator,
        "old_digest": getattr(old, "source_sha256", None),
        "old_revision": getattr(old, "revision_id", None),
        "new_digest": getattr(new, "source_sha256", None),
        "new_revision": getattr(new, "revision_id", None),
    }


@dataclass
class OperationRecord:
    operation_id: str
    action: str
    locator: str
    old_digest: str | None
    old_revision: str | None
    new_digest: str | None
    new_revision: str | None
    state: str = "PENDING"
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {key: getattr(self, key) for key in sorted(_OP_KEYS)}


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


def _validate_checkpoint_config(batch_size: int, interval_seconds: float | None) -> None:
    if not _is_valid_batch_size(batch_size):
        raise ValueError("checkpoint_batch_size must be an integer >= 1")
    if not _is_valid_interval(interval_seconds):
        raise ValueError("checkpoint_interval_seconds must be a finite non-negative number or None")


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
    return hashlib.sha256(_canonical(body)).hexdigest()


def _build_expected_operations(plan: Any) -> list[OperationRecord]:
    expected: list[OperationRecord] = []
    for item in plan.operations:
        payload = _operation_payload(item.kind, item.locator, item.previous_entry, item.current_entry)
        expected.append(OperationRecord(hashlib.sha256(_canonical(payload)).hexdigest(), **payload))
    return expected


@dataclass
class MultiSourceRunJournal:
    path: Path
    previous_manifest_digest: str
    current_manifest_digest: str
    generation_id: str
    space_id: str
    operations: list[OperationRecord]
    _previous: Any = field(repr=False)
    _current: Any = field(repr=False)
    _synthetic_attestations: Sequence[Mapping[str, Any]] | None = field(default=None, repr=False)
    _synthetic_authorizations: Sequence[Mapping[str, Any]] | None = field(default=None, repr=False)
    _authorize_source: Callable[[Any], bool] | None = field(default=None, repr=False)
    _preflight_output_root: Path | None = field(default=None, repr=False)
    checkpoint_batch_size: int = 16
    checkpoint_interval_seconds: float | None = None
    _dirty_count: int = field(default=0, init=False, repr=False)
    _has_dirty: bool = field(default=False, init=False, repr=False)
    _last_persist_monotonic: float = field(default_factory=time.monotonic, init=False, repr=False)

    def __post_init__(self) -> None:
        _validate_checkpoint_config(self.checkpoint_batch_size, self.checkpoint_interval_seconds)

    def _require_fresh_preflight(self) -> None:
        opted_in = self._synthetic_attestations is not None or self._synthetic_authorizations is not None
        if not opted_in:
            return
        if self._authorize_source is None or self._preflight_output_root is None:
            from .corpus_admission import CorpusAdmissionError
            raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
        from .multi_source_index import _preflight_batch, _preflight_source_bytes
        plan = plan_multi_source_reconciliation(self._previous, self._current)
        plan_digest = _plan_digest(plan)
        _preflight_batch(
            self._current.entries, attestations=self._synthetic_attestations,
            authorizations=self._synthetic_authorizations, operation="multi-source-reconcile",
            output_root=self._preflight_output_root,
            manifest_digest=self._current.manifest_digest, plan_digest=plan_digest,
            schema_version=getattr(self._current, "schema_version", None),
        )
        _preflight_source_bytes(self._current.entries, self._authorize_source)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA,
            "previous_manifest_digest": self.previous_manifest_digest,
            "current_manifest_digest": self.current_manifest_digest,
            "generation_id": self.generation_id,
            "space_id": self.space_id,
            "operations": [item.to_dict() for item in self.operations],
        }

    def _persist(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = _canonical(self.to_dict())
        fd, temp_name = tempfile.mkstemp(prefix=f".{self.path.name}.", suffix=".tmp", dir=self.path.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_name, self.path)
            try:
                dir_fd = os.open(self.path.parent, os.O_RDONLY)
                try:
                    os.fsync(dir_fd)
                finally:
                    os.close(dir_fd)
            except OSError:
                pass
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

    @staticmethod
    def _planned_operation_id(planned: Any) -> str:
        payload = _operation_payload(planned.kind, planned.locator, planned.previous_entry, planned.current_entry)
        return hashlib.sha256(_canonical(payload)).hexdigest()

    def _should_flush_checkpoint(self) -> bool:
        if self._dirty_count >= self.checkpoint_batch_size:
            return True
        if self.checkpoint_interval_seconds is None:
            return False
        return (time.monotonic() - self._last_persist_monotonic) >= self.checkpoint_interval_seconds

    def _flush_dirty(self) -> None:
        if not self._has_dirty:
            return
        self._persist()
        self._dirty_count = 0
        self._has_dirty = False
        self._last_persist_monotonic = time.monotonic()

    def _record_transition(self, record: OperationRecord, state: str, error: str | None = None) -> None:
        if record.state == state and record.error == error:
            return
        record.state, record.error = state, error
        self._has_dirty = True
        self._dirty_count += 1
        if self._should_flush_checkpoint():
            self._flush_dirty()

    def _defer_record(self, record: OperationRecord) -> None:
        if record.state == "DEFERRED" and record.error == "DEFERRED_REPLACEMENT_FAILED":
            return
        record.state, record.error = "DEFERRED", "DEFERRED_REPLACEMENT_FAILED"
        self._has_dirty = True

    def _reset_records_pending(self, candidates: Sequence[OperationRecord]) -> None:
        for record in candidates:
            if record.state != "PENDING" or record.error is not None:
                record.state, record.error = "PENDING", None
                self._has_dirty = True
        self._flush_dirty()

    def _complete_unchanged(self, plan_operations: Sequence[Any], records: Mapping[str, OperationRecord]) -> None:
        for planned in plan_operations:
            if planned.kind != "UNCHANGED":
                continue
            record = records[self._planned_operation_id(planned)]
            if record.state != "COMPLETE" or record.error is not None:
                record.state, record.error = "COMPLETE", None
                self._has_dirty = True
        self._flush_dirty()

    def _run_index_operation(
        self,
        record: OperationRecord,
        entry: Any,
        index_entry: Callable[[Any], Any],
    ) -> Exception | None:
        try:
            outcome = index_entry(entry)
            disposition = getattr(outcome, "disposition", outcome)
            if disposition in {"FAILED", "REFUSED"}:
                detail = getattr(outcome, "error", None)
                reason = f"{disposition}:{detail}" if detail else str(disposition)
                self._record_transition(record, "FAILED", reason)
                return RuntimeError(reason)
            self._record_transition(record, "COMPLETE")
            return None
        except Exception as exc:
            self._record_transition(record, "FAILED", f"{type(exc).__name__}:{exc}")
            return exc

    def _eligible_index_operations(
        self,
        plan_operations: Sequence[Any],
        records: Mapping[str, OperationRecord],
    ) -> list[tuple[Any, OperationRecord]]:
        eligible: list[tuple[Any, OperationRecord]] = []
        for planned in plan_operations:
            if planned.kind not in {"ADDED", "CHANGED"}:
                continue
            record = records[self._planned_operation_id(planned)]
            if record.state != "COMPLETE":
                eligible.append((planned, record))
        return eligible

    def _execute_index_batch(
        self,
        eligible: Sequence[tuple[Any, OperationRecord]],
        current: Mapping[str, Any],
        index_entry: Callable[[Any], Any],
    ) -> list[Exception]:
        errors: list[Exception] = []
        for planned, record in eligible:
            err = self._run_index_operation(record, current[planned.locator], index_entry)
            if err is not None:
                errors.append(err)
        return errors

    def _run_index_operations(
        self,
        plan_operations: Sequence[Any],
        records: Mapping[str, OperationRecord],
        index_entry: Callable[[Any], Any],
    ) -> list[Exception]:
        current = {str(item.source_path): item for item in self._current.entries}
        eligible = self._eligible_index_operations(plan_operations, records)
        # FAILED/DEFERRED are visible durable outcomes but are eligible for replay.
        self._reset_records_pending([record for _, record in eligible])
        try:
            return self._execute_index_batch(eligible, current, index_entry)
        finally:
            self._flush_dirty()

    def _build_replacements(
        self,
        plan_operations: Sequence[Any],
        records: Mapping[str, OperationRecord],
    ) -> dict[str, list[OperationRecord]]:
        replacements: dict[str, list[OperationRecord]] = {}
        for planned in plan_operations:
            if planned.kind in {"ADDED", "CHANGED"} and planned.current_entry is not None:
                replacements.setdefault(planned.current_entry.source_sha256, []).append(
                    records[self._planned_operation_id(planned)]
                )
        return replacements

    @staticmethod
    def _is_removal_deferred(
        planned: Any,
        replacements: Mapping[str, Sequence[OperationRecord]],
    ) -> bool:
        alternatives = replacements.get(planned.previous_entry.source_sha256, [])
        return bool(alternatives) and not any(item.state == "COMPLETE" for item in alternatives)

    def _partition_removals(
        self,
        plan_operations: Sequence[Any],
        records: Mapping[str, OperationRecord],
    ) -> tuple[list[OperationRecord], list[tuple[Any, OperationRecord]]]:
        replacements = self._build_replacements(plan_operations, records)
        deferred: list[OperationRecord] = []
        removable: list[tuple[Any, OperationRecord]] = []
        for planned in plan_operations:
            if planned.kind != "REMOVED":
                continue
            record = records[self._planned_operation_id(planned)]
            if record.state == "COMPLETE":
                continue
            if self._is_removal_deferred(planned, replacements):
                deferred.append(record)
            else:
                removable.append((planned, record))
        return deferred, removable

    def _run_removal_operation(
        self,
        record: OperationRecord,
        locator: str,
        remove_location: Callable[[str], Any],
    ) -> Exception | None:
        try:
            remove_location(locator)
            self._record_transition(record, "COMPLETE")
            return None
        except Exception as exc:
            self._record_transition(record, "FAILED", f"{type(exc).__name__}:{exc}")
            return exc

    def _run_removal_operations(
        self,
        plan_operations: Sequence[Any],
        records: Mapping[str, OperationRecord],
        remove_location: Callable[[str], Any],
    ) -> list[Exception]:
        deferred, removable = self._partition_removals(plan_operations, records)
        self._reset_records_pending([record for _, record in removable])
        errors: list[Exception] = []
        try:
            for record in deferred:
                self._defer_record(record)
            for planned, record in removable:
                err = self._run_removal_operation(record, planned.locator, remove_location)
                if err is not None:
                    errors.append(err)
        finally:
            self._flush_dirty()
        return errors

    def run(self, index_entry: Callable[[Any], Any], remove_location: Callable[[str], Any]) -> "MultiSourceRunJournal":
        if not callable(index_entry) or not callable(remove_location):
            raise ValueError("index_entry and remove_location callbacks are required")
        self._require_fresh_preflight()
        self._dirty_count = 0
        self._has_dirty = False
        self._last_persist_monotonic = time.monotonic()
        records = {item.operation_id: item for item in self.operations}
        # Existing deterministic plan orders additions/changes before removals.
        plan = plan_multi_source_reconciliation(self._previous, self._current)
        self._complete_unchanged(plan.operations, records)
        errors = self._run_index_operations(plan.operations, records, index_entry)
        errors.extend(self._run_removal_operations(plan.operations, records, remove_location))
        if errors:
            raise errors[0]
        return self


def start_or_resume(path: str | Path, previous: Any, current: Any, *, generation_id: str, space_id: str,
                    synthetic_attestations: Sequence[Mapping[str, Any]] | None = None,
                    synthetic_authorizations: Sequence[Mapping[str, Any]] | None = None,
                    authorize_source: Callable[[Any], bool] | None = None,
                    preflight_output_root: str | Path | None = None,
                    checkpoint_batch_size: int = 16,
                    checkpoint_interval_seconds: float | None = None) -> MultiSourceRunJournal:
    """Load only a closed, exact-input journal or atomically create one."""
    _validate_checkpoint_config(checkpoint_batch_size, checkpoint_interval_seconds)
    target = Path(path)
    old_digest, new_digest = previous.manifest_digest, current.manifest_digest
    if not all(isinstance(value, str) and value for value in (old_digest, new_digest, generation_id, space_id)):
        raise JournalRefusal("manifest, generation, and space identities are required")
    plan = plan_multi_source_reconciliation(previous, current)
    opted_in = synthetic_attestations is not None or synthetic_authorizations is not None
    if opted_in:
        if authorize_source is None or preflight_output_root is None:
            from .corpus_admission import CorpusAdmissionError
            raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
        from .multi_source_index import _preflight_batch, _preflight_source_bytes
        plan_digest = _plan_digest(plan)
        _preflight_batch(
            current.entries, attestations=synthetic_attestations,
            authorizations=synthetic_authorizations, operation="multi-source-reconcile",
            output_root=Path(preflight_output_root), manifest_digest=current.manifest_digest,
            plan_digest=plan_digest,
            schema_version=getattr(current, "schema_version", None),
        )
        _preflight_source_bytes(current.entries, authorize_source)
    expected = _build_expected_operations(plan)
    if target.exists():
        try:
            raw = json.loads(target.read_text(encoding="utf-8"))
            if not isinstance(raw, dict) or set(raw) != _TOP_KEYS or raw.get("schema") != SCHEMA:
                raise ValueError("closed schema mismatch")
            if (raw["previous_manifest_digest"], raw["current_manifest_digest"], raw["generation_id"], raw["space_id"]) != (old_digest, new_digest, generation_id, space_id):
                raise JournalRefusal("journal identity mismatch")
            if not isinstance(raw["operations"], list) or len(raw["operations"]) != len(expected):
                raise ValueError("operation set mismatch")
            operations = []
            for saved, derived in zip(raw["operations"], expected):
                if not isinstance(saved, dict) or set(saved) != _OP_KEYS:
                    raise ValueError("operation closed schema mismatch")
                if any(saved[key] != derived.to_dict()[key] for key in _OP_KEYS - {"state", "error"}):
                    raise ValueError("operation identity mismatch")
                if saved["state"] not in {"PENDING", "COMPLETE", "FAILED", "DEFERRED"}:
                    raise ValueError("invalid operation state")
                operations.append(OperationRecord(**saved))
        except JournalRefusal:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError, KeyError) as exc:
            raise JournalRefusal(f"invalid journal: {exc}") from exc
    else:
        operations = expected
    journal = MultiSourceRunJournal(
        target, old_digest, new_digest, generation_id, space_id, operations, previous, current,
        synthetic_attestations, synthetic_authorizations, authorize_source,
        Path(preflight_output_root) if preflight_output_root is not None else None,
        checkpoint_batch_size=checkpoint_batch_size,
        checkpoint_interval_seconds=checkpoint_interval_seconds,
    )
    if not target.exists():
        journal._persist()
    return journal


__all__ = ["JournalRefusal", "MultiSourceRunJournal", "OperationRecord", "start_or_resume"]
