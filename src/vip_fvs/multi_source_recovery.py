"""Atomic, manifest-bound restart journal for multi-source reconciliation."""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import os
from pathlib import Path
import tempfile
import time
from typing import Any, Callable, Mapping, Sequence

from ._multi_source_journal_io import (
    OP_KEYS as _OP_KEYS,
    PreflightConfig,
    SCHEMA,
    read_snapshot_operations,
    run_preflight,
    validate_checkpoint_config,
    validate_identities,
)
from ._multi_source_wal import (
    JournalWalWriter,
    WAL_SCHEMA,
    WalReplayState,
    canonical_json_bytes as _canonical,
    fsync_dir,
    reject_orphan_wal,
    replay_wal,
    wal_path_for,
)
from .multi_source_lifecycle import plan_multi_source_reconciliation

_MIN_WAL_COMPACTION_THRESHOLD = 256


class JournalRefusal(RuntimeError):
    """Journal is corrupt, incompatible, or bound to different inputs."""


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
    checkpoint_batch_size: int = 1
    checkpoint_interval_seconds: float | None = None
    _wal_state: WalReplayState = field(default_factory=WalReplayState, repr=False)
    _wal_writer: JournalWalWriter | None = field(default=None, repr=False)
    _snapshot_dirty: bool = field(default=False, repr=False)
    _dirty_count: int = field(default=0, init=False, repr=False)
    _has_dirty: bool = field(default=False, init=False, repr=False)
    _last_flush_monotonic: float = field(default_factory=time.monotonic, init=False, repr=False)

    def __post_init__(self) -> None:
        validate_checkpoint_config(self.checkpoint_batch_size, self.checkpoint_interval_seconds)

    def _require_fresh_preflight(self) -> None:
        if self._synthetic_attestations is None and self._synthetic_authorizations is None:
            return
        plan = plan_multi_source_reconciliation(self._previous, self._current)
        config = PreflightConfig(
            self._synthetic_attestations,
            self._synthetic_authorizations,
            self._authorize_source,
            self._preflight_output_root,
        )
        run_preflight(plan, self._current, config)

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
            fsync_dir(self.path.parent)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

    @staticmethod
    def _planned_operation_id(planned: Any) -> str:
        payload = _operation_payload(planned.kind, planned.locator, planned.previous_entry, planned.current_entry)
        return hashlib.sha256(_canonical(payload)).hexdigest()

    def _wal_compaction_threshold(self) -> int:
        return max(len(self.operations), _MIN_WAL_COMPACTION_THRESHOLD)

    def _compact_wal(self) -> None:
        writer = self._wal_writer
        if writer is not None:
            writer.close()
        self._persist()
        if writer is not None:
            writer.remove()
        else:
            wal_path_for(self.path).unlink(missing_ok=True)
        self._wal_state = WalReplayState()
        self._snapshot_dirty = False

    def _reset_flush_counters(self) -> None:
        self._dirty_count = 0
        self._has_dirty = False
        self._last_flush_monotonic = time.monotonic()

    def _should_flush_checkpoint(self) -> bool:
        if self._dirty_count >= self.checkpoint_batch_size:
            return True
        if self.checkpoint_interval_seconds is None:
            return False
        return (time.monotonic() - self._last_flush_monotonic) >= self.checkpoint_interval_seconds

    def _flush_dirty(self) -> None:
        if not self._has_dirty:
            return
        if self._wal_writer is not None:
            self._wal_writer.flush()
        else:
            self._persist()
        self._reset_flush_counters()

    def _append_wal_or_dirty(self, record: OperationRecord, state: str, error: str | None) -> bool:
        record.state, record.error = state, error
        writer = self._wal_writer
        if writer is None:
            self._has_dirty = True
            return False
        entry_count = writer.append(record.operation_id, state, error)
        self._wal_state = writer.state
        if entry_count > self._wal_compaction_threshold():
            self._compact_wal()
            self._reset_flush_counters()
            return True
        self._has_dirty = True
        return False

    def _record_transition(self, record: OperationRecord, state: str, error: str | None = None) -> None:
        if record.state == state and record.error == error:
            return
        if self._append_wal_or_dirty(record, state, error):
            return
        self._dirty_count += 1
        if self._should_flush_checkpoint():
            self._flush_dirty()

    def _defer_record(self, record: OperationRecord) -> None:
        if record.state == "DEFERRED" and record.error == "DEFERRED_REPLACEMENT_FAILED":
            return
        self._append_wal_or_dirty(record, "DEFERRED", "DEFERRED_REPLACEMENT_FAILED")

    def _reset_records_pending(self, candidates: Sequence[OperationRecord]) -> None:
        for record in candidates:
            if record.state != "PENDING" or record.error is not None:
                self._append_wal_or_dirty(record, "PENDING", None)
        self._flush_dirty()

    def _complete_unchanged(self, plan_operations: Sequence[Any], records: Mapping[str, OperationRecord]) -> None:
        for planned in plan_operations:
            if planned.kind != "UNCHANGED":
                continue
            record = records[self._planned_operation_id(planned)]
            if record.state != "COMPLETE" or record.error is not None:
                record.state, record.error = "COMPLETE", None
                self._snapshot_dirty = True

    def _run_index_operation(
        self,
        record: OperationRecord,
        entry: Any,
        index_entry: Callable[[Any], Any],
    ) -> Exception | None:
        try:
            outcome = index_entry(entry)
            disposition = getattr(outcome, "disposition", outcome)
            successful = disposition in {"INDEXED", "SKIPPED_UNCHANGED", "REUSED_DUPLICATE"}
            if successful and getattr(outcome, "error", None) is None:
                self._record_transition(record, "COMPLETE")
                return None
            if disposition in {"FAILED", "REFUSED"}:
                reason = str(disposition)
            elif successful:
                reason = "INDEX_RESULT_ERROR"
            else:
                reason = "UNKNOWN_INDEX_DISPOSITION"
            self._record_transition(record, "FAILED", reason)
            return RuntimeError(reason)
        except Exception as exc:
            self._record_transition(record, "FAILED", type(exc).__name__)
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
            self._record_transition(record, "FAILED", type(exc).__name__)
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

    def _needs_final_compaction(self, writer: JournalWalWriter) -> bool:
        return self._snapshot_dirty or writer.dirty or writer.wal_path.exists()

    def _finalize_wal(self, writer: JournalWalWriter) -> None:
        try:
            if self._needs_final_compaction(writer):
                self._compact_wal()
            else:
                writer.close()
        finally:
            self._wal_writer = None

    def run(self, index_entry: Callable[[Any], Any], remove_location: Callable[[str], Any]) -> "MultiSourceRunJournal":
        if not callable(index_entry) or not callable(remove_location):
            raise ValueError("index_entry and remove_location callbacks are required")
        self._require_fresh_preflight()
        self._reset_flush_counters()
        records = {item.operation_id: item for item in self.operations}
        # Existing deterministic plan orders additions/changes before removals.
        plan = plan_multi_source_reconciliation(self._previous, self._current)
        writer = JournalWalWriter(wal_path_for(self.path), self._wal_state, auto_flush=False)
        self._wal_writer = writer
        try:
            self._complete_unchanged(plan.operations, records)
            errors = self._run_index_operations(plan.operations, records, index_entry)
            errors.extend(self._run_removal_operations(plan.operations, records, remove_location))
        finally:
            self._finalize_wal(writer)
        if errors:
            raise errors[0]
        return self


def _expected_operations(plan: Any) -> list[OperationRecord]:
    expected = []
    for item in plan.operations:
        payload = _operation_payload(item.kind, item.locator, item.previous_entry, item.current_entry)
        expected.append(OperationRecord(hashlib.sha256(_canonical(payload)).hexdigest(), **payload))
    return expected


def _load_or_init_operations(
    target: Path,
    identities: tuple[str, str, str, str],
    expected: list[OperationRecord],
) -> tuple[list[OperationRecord], WalReplayState]:
    if not target.exists():
        return expected, reject_orphan_wal(wal_path_for(target), JournalRefusal)
    expected_dicts = [item.to_dict() for item in expected]
    saved_dicts = read_snapshot_operations(target, identities, expected_dicts, JournalRefusal)
    operations = [OperationRecord(**item) for item in saved_dicts]
    records = {item.operation_id: item for item in operations}
    return operations, replay_wal(wal_path_for(target), records, JournalRefusal)


def start_or_resume(path: str | Path, previous: Any, current: Any, *, generation_id: str, space_id: str,
                    synthetic_attestations: Sequence[Mapping[str, Any]] | None = None,
                    synthetic_authorizations: Sequence[Mapping[str, Any]] | None = None,
                    authorize_source: Callable[[Any], bool] | None = None,
                    preflight_output_root: str | Path | None = None,
                    checkpoint_batch_size: int = 1,
                    checkpoint_interval_seconds: float | None = None) -> MultiSourceRunJournal:
    """Load only a closed, exact-input journal or atomically create one."""
    validate_checkpoint_config(checkpoint_batch_size, checkpoint_interval_seconds)
    target = Path(path)
    identities = (previous.manifest_digest, current.manifest_digest, generation_id, space_id)
    validate_identities(identities, JournalRefusal)
    plan = plan_multi_source_reconciliation(previous, current)
    output_root = Path(preflight_output_root) if preflight_output_root is not None else None
    preflight = PreflightConfig(synthetic_attestations, synthetic_authorizations, authorize_source, output_root)
    run_preflight(plan, current, preflight)
    operations, wal_state = _load_or_init_operations(target, identities, _expected_operations(plan))
    journal = MultiSourceRunJournal(
        target, identities[0], identities[1], generation_id, space_id, operations, previous, current,
        synthetic_attestations, synthetic_authorizations, authorize_source, output_root,
        checkpoint_batch_size=checkpoint_batch_size,
        checkpoint_interval_seconds=checkpoint_interval_seconds,
        _wal_state=wal_state,
    )
    if not target.exists():
        journal._persist()
    return journal


__all__ = ["JournalRefusal", "MultiSourceRunJournal", "OperationRecord", "WAL_SCHEMA", "start_or_resume"]
