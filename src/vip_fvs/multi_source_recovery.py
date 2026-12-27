"""Atomic, manifest-bound restart journal for multi-source reconciliation."""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Callable, Mapping, Sequence

from ._multi_source_wal import (
    JournalWalWriter,
    VALID_STATES,
    WAL_SCHEMA,
    WalReplayState,
    canonical_json_bytes as _canonical,
    fsync_dir,
    reject_orphan_wal,
    replay_wal,
    wal_path_for,
)
from .multi_source_lifecycle import plan_multi_source_reconciliation

SCHEMA = "vip_fvs.multi_source_run_journal.v1"
_TOP_KEYS = {"schema", "previous_manifest_digest", "current_manifest_digest", "generation_id", "space_id", "operations"}
_OP_KEYS = {"operation_id", "action", "locator", "old_digest", "old_revision", "new_digest", "new_revision", "state", "error"}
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
    _wal_state: WalReplayState = field(default_factory=WalReplayState, repr=False)
    _wal_writer: JournalWalWriter | None = field(default=None, repr=False)
    _snapshot_dirty: bool = field(default=False, repr=False)

    def _require_fresh_preflight(self) -> None:
        opted_in = self._synthetic_attestations is not None or self._synthetic_authorizations is not None
        if not opted_in:
            return
        if self._authorize_source is None or self._preflight_output_root is None:
            from .corpus_admission import CorpusAdmissionError
            raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
        from .multi_source_index import _preflight_batch, _preflight_source_bytes
        plan = plan_multi_source_reconciliation(self._previous, self._current)
        body = [{"locator": op.locator, "kind": op.kind,
                 "old_revision": getattr(op.previous_entry, "revision_id", None),
                 "old_digest": getattr(op.previous_entry, "source_sha256", None),
                 "new_revision": getattr(op.current_entry, "revision_id", None),
                 "new_digest": getattr(op.current_entry, "source_sha256", None)}
                for op in plan.operations]
        plan_digest = hashlib.sha256(_canonical(body)).hexdigest()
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
            if disposition in {"FAILED", "REFUSED"}:
                detail = getattr(outcome, "error", None)
                reason = f"{disposition}:{detail}" if detail else str(disposition)
                self._mark(record, "FAILED", reason)
                return RuntimeError(reason)
            self._mark(record, "COMPLETE")
            return None
        except Exception as exc:
            self._mark(record, "FAILED", f"{type(exc).__name__}:{exc}")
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
        except Exception as exc:
            self._mark(record, "FAILED", f"{type(exc).__name__}:{exc}")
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
        writer = JournalWalWriter(wal_path_for(self.path), self._wal_state)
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


def start_or_resume(path: str | Path, previous: Any, current: Any, *, generation_id: str, space_id: str,
                    synthetic_attestations: Sequence[Mapping[str, Any]] | None = None,
                    synthetic_authorizations: Sequence[Mapping[str, Any]] | None = None,
                    authorize_source: Callable[[Any], bool] | None = None,
                    preflight_output_root: str | Path | None = None) -> MultiSourceRunJournal:
    """Load only a closed, exact-input journal or atomically create one."""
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
        body = [{"locator": op.locator, "kind": op.kind,
                 "old_revision": getattr(op.previous_entry, "revision_id", None),
                 "old_digest": getattr(op.previous_entry, "source_sha256", None),
                 "new_revision": getattr(op.current_entry, "revision_id", None),
                 "new_digest": getattr(op.current_entry, "source_sha256", None)}
                for op in plan.operations]
        plan_digest = hashlib.sha256(_canonical(body)).hexdigest()
        _preflight_batch(
            current.entries, attestations=synthetic_attestations,
            authorizations=synthetic_authorizations, operation="multi-source-reconcile",
            output_root=Path(preflight_output_root), manifest_digest=current.manifest_digest,
            plan_digest=plan_digest,
            schema_version=getattr(current, "schema_version", None),
        )
        _preflight_source_bytes(current.entries, authorize_source)
    expected = []
    for item in plan.operations:
        payload = _operation_payload(item.kind, item.locator, item.previous_entry, item.current_entry)
        expected.append(OperationRecord(hashlib.sha256(_canonical(payload)).hexdigest(), **payload))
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
                if saved["state"] not in VALID_STATES:
                    raise ValueError("invalid operation state")
                operations.append(OperationRecord(**saved))
        except JournalRefusal:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError, KeyError) as exc:
            raise JournalRefusal(f"invalid journal: {exc}") from exc
        records = {item.operation_id: item for item in operations}
        wal_state = replay_wal(wal_path_for(target), records, JournalRefusal)
    else:
        operations = expected
        wal_state = reject_orphan_wal(wal_path_for(target), JournalRefusal)
    journal = MultiSourceRunJournal(
        target, old_digest, new_digest, generation_id, space_id, operations, previous, current,
        synthetic_attestations, synthetic_authorizations, authorize_source,
        Path(preflight_output_root) if preflight_output_root is not None else None,
        _wal_state=wal_state,
    )
    if not target.exists():
        journal._persist()
    return journal


__all__ = ["JournalRefusal", "MultiSourceRunJournal", "OperationRecord", "WAL_SCHEMA", "start_or_resume"]
