"""Atomic, manifest-bound restart journal for multi-source reconciliation."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
import hashlib
from pathlib import Path
from typing import Any, Callable, Iterator, Mapping, Sequence

from ._multi_source_journal_io import (
    OP_KEYS as _OP_KEYS,
    PreflightConfig,
    SCHEMA,
    parse_snapshot_operations_bytes,
    run_preflight,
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
from .multi_source_state_lock import (
    DEFAULT_MAX_STATE_BYTES,
    MultiSourceStateLock,
    atomic_write_regular_file,
    read_regular_file_bytes,
)

DEFAULT_MAX_JOURNAL_BYTES = DEFAULT_MAX_STATE_BYTES
_MIN_WAL_COMPACTION_THRESHOLD = 256


@contextmanager
def _journal_lock(path: Path) -> Iterator[MultiSourceStateLock]:
    try:
        lock = MultiSourceStateLock(journal_path=path)
        lock.__enter__()
    except (OSError, ValueError) as exc:
        raise JournalRefusal(f"journal lock unavailable: {exc}") from exc
    try:
        yield lock
    finally:
        lock.__exit__(None, None, None)


def _read_journal_bytes_optional(target: Path) -> bytes | None:
    try:
        return read_regular_file_bytes(target, max_bytes=DEFAULT_MAX_JOURNAL_BYTES, code_prefix="JOURNAL")
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise JournalRefusal(f"invalid journal: {exc}") from exc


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
    _wal_state: WalReplayState = field(default_factory=WalReplayState, repr=False)
    _wal_writer: JournalWalWriter | None = field(default=None, repr=False)
    _snapshot_dirty: bool = field(default=False, repr=False)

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
        payload = _canonical(self.to_dict())
        try:
            with MultiSourceStateLock(journal_path=self.path):
                atomic_write_regular_file(
                    self.path,
                    payload,
                    temp_prefix=f".{self.path.name}.",
                    code_prefix="JOURNAL",
                    dir_fsync=lambda _fd: fsync_dir(self.path.parent),
                )
        except (OSError, ValueError) as exc:
            raise JournalRefusal(f"failed to persist journal: {exc}") from exc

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

    def _mark(self, record: OperationRecord, state: str, error: str | None = None) -> None:
        if record.state == state and record.error == error:
            return
        record.state, record.error = state, error
        writer = self._wal_writer
        if writer is None:
            self._persist()
            return
        entry_count = writer.append(record.operation_id, state, error)
        self._wal_state = writer.state
        if entry_count > self._wal_compaction_threshold():
            self._compact_wal()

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
        self._mark(record, "PENDING")
        try:
            outcome = index_entry(entry)
            disposition = getattr(outcome, "disposition", outcome)
            successful = disposition in {"INDEXED", "SKIPPED_UNCHANGED", "REUSED_DUPLICATE"}
            if successful and getattr(outcome, "error", None) is None:
                self._mark(record, "COMPLETE")
                return None
            if disposition in {"FAILED", "REFUSED"}:
                reason = str(disposition)
            elif successful:
                reason = "INDEX_RESULT_ERROR"
            else:
                reason = "UNKNOWN_INDEX_DISPOSITION"
            self._mark(record, "FAILED", reason)
            return RuntimeError(reason)
        except JournalRefusal:
            raise
        except Exception as exc:
            self._mark(record, "FAILED", type(exc).__name__)
            return exc

    def _run_index_operations(
        self,
        plan_operations: Sequence[Any],
        records: Mapping[str, OperationRecord],
        index_entry: Callable[[Any], Any],
    ) -> list[Exception]:
        current = {str(item.source_path): item for item in self._current.entries}
        errors: list[Exception] = []
        for planned in plan_operations:
            if planned.kind not in {"ADDED", "CHANGED"}:
                continue
            record = records[self._planned_operation_id(planned)]
            if record.state == "COMPLETE":
                continue
            # FAILED/DEFERRED are visible durable outcomes but are eligible for replay.
            err = self._run_index_operation(record, current[planned.locator], index_entry)
            if err is not None:
                errors.append(err)
        return errors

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

    def _run_removal_operation(
        self,
        record: OperationRecord,
        locator: str,
        remove_location: Callable[[str], Any],
    ) -> Exception | None:
        try:
            self._mark(record, "PENDING")
            remove_location(locator)
            self._mark(record, "COMPLETE")
            return None
        except JournalRefusal:
            raise
        except Exception as exc:
            self._mark(record, "FAILED", type(exc).__name__)
            return exc

    def _run_removal_operations(
        self,
        plan_operations: Sequence[Any],
        records: Mapping[str, OperationRecord],
        remove_location: Callable[[str], Any],
    ) -> list[Exception]:
        replacements = self._build_replacements(plan_operations, records)
        errors: list[Exception] = []
        for planned in plan_operations:
            if planned.kind != "REMOVED":
                continue
            record = records[self._planned_operation_id(planned)]
            if record.state == "COMPLETE":
                continue
            alternatives = replacements.get(planned.previous_entry.source_sha256, [])
            if alternatives and not any(item.state == "COMPLETE" for item in alternatives):
                self._mark(record, "DEFERRED", "DEFERRED_REPLACEMENT_FAILED")
                continue
            err = self._run_removal_operation(record, planned.locator, remove_location)
            if err is not None:
                errors.append(err)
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
        records = {item.operation_id: item for item in self.operations}
        # Existing deterministic plan orders additions/changes before removals.
        plan = plan_multi_source_reconciliation(self._previous, self._current)
        with _journal_lock(self.path):
            writer = JournalWalWriter(wal_path_for(self.path), self._wal_state, refusal_cls=JournalRefusal)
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
) -> tuple[list[OperationRecord], WalReplayState, bool]:
    raw_bytes = _read_journal_bytes_optional(target)
    if raw_bytes is None:
        return expected, reject_orphan_wal(wal_path_for(target), JournalRefusal), True
    expected_dicts = [item.to_dict() for item in expected]
    saved_dicts = parse_snapshot_operations_bytes(raw_bytes, identities, expected_dicts, JournalRefusal)
    operations = [OperationRecord(**item) for item in saved_dicts]
    records = {item.operation_id: item for item in operations}
    wal_state = replay_wal(
        wal_path_for(target), records, JournalRefusal, max_bytes=DEFAULT_MAX_JOURNAL_BYTES
    )
    return operations, wal_state, False


def _load_completed_journal(
    path: str | Path,
    previous: Any,
    current: Any,
    *,
    generation_id: str,
    space_id: str,
) -> MultiSourceRunJournal | None:
    """Load an existing completed journal without creating or mutating it."""
    target = Path(path)
    identities = (previous.manifest_digest, current.manifest_digest, generation_id, space_id)
    validate_identities(identities, JournalRefusal)
    expected = _expected_operations(plan_multi_source_reconciliation(previous, current))
    with _journal_lock(target):
        raw_bytes = _read_journal_bytes_optional(target)
        if raw_bytes is None:
            return None
        expected_dicts = [item.to_dict() for item in expected]
        saved_dicts = parse_snapshot_operations_bytes(raw_bytes, identities, expected_dicts, JournalRefusal)
        operations = [OperationRecord(**item) for item in saved_dicts]
        records = {item.operation_id: item for item in operations}
        wal_state = replay_wal(
            wal_path_for(target), records, JournalRefusal, max_bytes=DEFAULT_MAX_JOURNAL_BYTES
        )
        if not all(item.state == "COMPLETE" for item in operations):
            return None
        return MultiSourceRunJournal(target, *identities, operations, previous, current, _wal_state=wal_state)


def start_or_resume(path: str | Path, previous: Any, current: Any, *, generation_id: str, space_id: str,
                    synthetic_attestations: Sequence[Mapping[str, Any]] | None = None,
                    synthetic_authorizations: Sequence[Mapping[str, Any]] | None = None,
                    authorize_source: Callable[[Any], bool] | None = None,
                    preflight_output_root: str | Path | None = None) -> MultiSourceRunJournal:
    """Load only a closed, exact-input journal or atomically create one."""
    target = Path(path)
    identities = (previous.manifest_digest, current.manifest_digest, generation_id, space_id)
    validate_identities(identities, JournalRefusal)
    plan = plan_multi_source_reconciliation(previous, current)
    output_root = Path(preflight_output_root) if preflight_output_root is not None else None
    preflight = PreflightConfig(synthetic_attestations, synthetic_authorizations, authorize_source, output_root)
    run_preflight(plan, current, preflight)
    expected = _expected_operations(plan)
    with _journal_lock(target):
        operations, wal_state, needs_persist = _load_or_init_operations(target, identities, expected)
        journal = MultiSourceRunJournal(
            target, identities[0], identities[1], generation_id, space_id, operations, previous, current,
            synthetic_attestations, synthetic_authorizations, authorize_source, output_root,
            _wal_state=wal_state,
        )
        if needs_persist:
            journal._persist()
        return journal


__all__ = ["JournalRefusal", "MultiSourceRunJournal", "OperationRecord", "WAL_SCHEMA", "start_or_resume"]
