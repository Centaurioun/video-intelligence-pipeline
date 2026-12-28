"""Atomic, manifest-bound restart journal for multi-source reconciliation."""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Callable, Mapping, Sequence

from .multi_source_lifecycle import plan_multi_source_reconciliation

SCHEMA = "vip_fvs.multi_source_run_journal.v1"
SIDECAR_SCHEMA = "vip_fvs.multi_source_run_journal_transitions.v1"
_TOP_KEYS = {"schema", "previous_manifest_digest", "current_manifest_digest", "generation_id", "space_id", "operations"}
_OP_KEYS = {"operation_id", "action", "locator", "old_digest", "old_revision", "new_digest", "new_revision", "state", "error"}
_OP_IDENTITY_KEYS = _OP_KEYS - {"state", "error"}
_VALID_STATES = {"PENDING", "COMPLETE", "FAILED", "DEFERRED"}
_SIDECAR_HEADER_KEYS = {
    "kind",
    "schema",
    "previous_manifest_digest",
    "current_manifest_digest",
    "generation_id",
    "space_id",
    "checksum",
}
_SIDECAR_TRANSITION_KEYS = {"kind", "operation_id", "state", "error", "checksum"}
_SIDECAR_BATCH_KEYS = {"kind", "operation_ids", "state", "error", "checksum"}


class JournalRefusal(RuntimeError):
    """Journal is corrupt, incompatible, or bound to different inputs."""


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _sidecar_path(journal_path: Path) -> Path:
    return journal_path.with_name(f"{journal_path.name}.transitions.ndjson")


def _fsync_dir(directory: Path) -> None:
    try:
        dir_fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except OSError:
        pass


def _signed_line(body: Mapping[str, Any]) -> bytes:
    payload = dict(body)
    payload["checksum"] = hashlib.sha256(_canonical(body)).hexdigest()
    return _canonical(payload) + b"\n"


def _verify_line_checksum(parsed: Mapping[str, Any]) -> None:
    checksum = parsed.get("checksum")
    if not isinstance(checksum, str) or len(checksum) != 64:
        raise ValueError("invalid sidecar line checksum")
    body = {key: value for key, value in parsed.items() if key != "checksum"}
    expected = hashlib.sha256(_canonical(body)).hexdigest()
    if checksum != expected:
        raise ValueError("sidecar line checksum mismatch")


def _require_schema_dict(raw: Any, expected_keys: set[str], message: str) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError(message)
    if set(raw) != expected_keys:
        raise ValueError(message)
    return raw


def _require_known_str(value: Any, allowed: Mapping[str, Any] | set[str], message: str) -> str:
    if not isinstance(value, str) or value not in allowed:
        raise ValueError(message)
    return value


def _validate_error_field(error: Any, message: str) -> str | None:
    if error is not None and not isinstance(error, str):
        raise ValueError(message)
    return error


def _extract_identity(mapping: Mapping[str, Any]) -> tuple[Any, Any, Any, Any]:
    return (
        mapping["previous_manifest_digest"],
        mapping["current_manifest_digest"],
        mapping["generation_id"],
        mapping["space_id"],
    )


def _read_sidecar_lines(sidecar_path: Path) -> list[bytes]:
    raw_bytes = sidecar_path.read_bytes()
    if not raw_bytes:
        raise ValueError("empty transition log")
    if not raw_bytes.endswith(b"\n"):
        raise ValueError("truncated transition log")
    lines = raw_bytes[:-1].split(b"\n")
    if b"" in lines:
        raise ValueError("empty line in transition log")
    return lines


def _validate_sidecar_header(raw_line: bytes, expected_identity: tuple[str, str, str, str]) -> None:
    header_raw = _require_schema_dict(
        json.loads(raw_line.decode("utf-8")),
        _SIDECAR_HEADER_KEYS,
        "sidecar header closed schema mismatch",
    )
    if (header_raw["kind"], header_raw["schema"]) != ("header", SIDECAR_SCHEMA):
        raise ValueError("sidecar header schema mismatch")
    _verify_line_checksum(header_raw)
    if _extract_identity(header_raw) != expected_identity:
        raise JournalRefusal("transition log identity mismatch")


def _fold_single_transition(
    entry: Mapping[str, Any],
    by_id: Mapping[str, OperationRecord],
    folded: dict[str, tuple[str, str | None]],
) -> None:
    _require_schema_dict(entry, _SIDECAR_TRANSITION_KEYS, "sidecar transition closed schema mismatch")
    _verify_line_checksum(entry)
    op_id = _require_known_str(entry["operation_id"], by_id, "unknown operation_id in transition log")
    state = _require_known_str(entry["state"], _VALID_STATES, "invalid transition state")
    error = _validate_error_field(entry["error"], "invalid transition error")
    folded[op_id] = (state, error)


def _validate_batch_op_id(
    op_id: Any,
    by_id: Mapping[str, OperationRecord],
    seen: set[str],
) -> str:
    if not isinstance(op_id, str) or op_id not in by_id:
        raise ValueError("invalid operation_id in batch transition")
    if op_id in seen:
        raise ValueError("duplicate operation_id in batch transition")
    if by_id[op_id].action != "UNCHANGED":
        raise ValueError("non-UNCHANGED operation in batch transition")
    return op_id


def _fold_batch_transition(
    entry: Mapping[str, Any],
    by_id: Mapping[str, OperationRecord],
    folded: dict[str, tuple[str, str | None]],
) -> None:
    _require_schema_dict(entry, _SIDECAR_BATCH_KEYS, "sidecar batch transition closed schema mismatch")
    _verify_line_checksum(entry)
    op_ids = entry["operation_ids"]
    if not isinstance(op_ids, list) or not op_ids:
        raise ValueError("invalid batch operation_ids")
    if (entry["state"], entry["error"]) != ("COMPLETE", None):
        raise ValueError("invalid batch transition state")
    seen: set[str] = set()
    for raw_op_id in op_ids:
        op_id = _validate_batch_op_id(raw_op_id, by_id, seen)
        seen.add(op_id)
        folded[op_id] = ("COMPLETE", None)


def _fold_sidecar_entry(
    raw_line: bytes,
    by_id: Mapping[str, OperationRecord],
    folded: dict[str, tuple[str, str | None]],
) -> None:
    entry = json.loads(raw_line.decode("utf-8"))
    if not isinstance(entry, dict):
        raise ValueError("sidecar line must be a JSON object")
    kind = entry.get("kind")
    if kind == "transition":
        _fold_single_transition(entry, by_id, folded)
    elif kind == "batch_transition":
        _fold_batch_transition(entry, by_id, folded)
    else:
        raise ValueError("invalid sidecar record kind")


def _apply_folded_transitions(
    by_id: Mapping[str, OperationRecord],
    folded: Mapping[str, tuple[str, str | None]],
) -> None:
    for op_id, (state, error) in folded.items():
        record = by_id[op_id]
        if record.state != "COMPLETE":
            record.state = state
            record.error = error
        elif (record.state, record.error) != (state, error):
            raise JournalRefusal("transition log conflicts with compacted journal state")


def _replay_sidecar(
    sidecar_path: Path,
    expected_identity: tuple[str, str, str, str],
    operations: list[OperationRecord],
) -> None:
    """Validate and fold an append-only transition sidecar log onto base operations."""
    try:
        lines = _read_sidecar_lines(sidecar_path)
        _validate_sidecar_header(lines[0], expected_identity)
        by_id = {record.operation_id: record for record in operations}
        folded: dict[str, tuple[str, str | None]] = {}
        for raw_line in lines[1:]:
            _fold_sidecar_entry(raw_line, by_id, folded)
        _apply_folded_transitions(by_id, folded)
    except JournalRefusal:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError, KeyError) as exc:
        raise JournalRefusal(f"invalid transition log: {exc}") from exc


def _operation_payload(action: str, locator: str, old: Any, new: Any) -> dict[str, Any]:
    return {
        "action": action,
        "locator": locator,
        "old_digest": getattr(old, "source_sha256", None),
        "old_revision": getattr(old, "revision_id", None),
        "new_digest": getattr(new, "source_sha256", None),
        "new_revision": getattr(new, "revision_id", None),
    }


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


def _run_opt_in_preflight(
    current: Any,
    plan: Any,
    *,
    synthetic_attestations: Sequence[Mapping[str, Any]] | None,
    synthetic_authorizations: Sequence[Mapping[str, Any]] | None,
    authorize_source: Callable[[Any], bool] | None,
    preflight_output_root: str | Path | None,
) -> None:
    opted_in = synthetic_attestations is not None or synthetic_authorizations is not None
    if not opted_in:
        return
    if authorize_source is None or preflight_output_root is None:
        from .corpus_admission import CorpusAdmissionError
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    from .multi_source_index import _preflight_batch, _preflight_source_bytes
    _preflight_batch(
        current.entries,
        attestations=synthetic_attestations,
        authorizations=synthetic_authorizations,
        operation="multi-source-reconcile",
        output_root=Path(preflight_output_root),
        manifest_digest=current.manifest_digest,
        plan_digest=_plan_digest(plan),
        schema_version=getattr(current, "schema_version", None),
    )
    _preflight_source_bytes(current.entries, authorize_source)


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


class _TransitionLogWriter:
    """Lazy, fsync-backed writer for the append-only transition sidecar log."""

    def __init__(self, sidecar: Path, header_line: bytes) -> None:
        self._sidecar = sidecar
        self._header_line = header_line
        self._stream: Any = None

    def __enter__(self) -> "_TransitionLogWriter":
        return self

    def __exit__(self, _exc_type: Any, _exc: Any, _tb: Any) -> None:
        if self._stream is not None:
            self._stream.close()
            self._stream = None

    def _ensure_stream(self) -> Any:
        if self._stream is not None:
            return self._stream
        self._sidecar.parent.mkdir(parents=True, exist_ok=True)
        creating = not self._sidecar.exists()
        self._stream = open(self._sidecar, "ab")
        if creating:
            self._stream.write(self._header_line)
            self._stream.flush()
            os.fsync(self._stream.fileno())
            _fsync_dir(self._sidecar.parent)
        return self._stream

    def write_line(self, line: bytes) -> None:
        stream = self._ensure_stream()
        stream.write(line)
        stream.flush()
        os.fsync(stream.fileno())

    def mark(self, record: OperationRecord, state: str, error: str | None = None) -> None:
        record.state, record.error = state, error
        self.write_line(
            _signed_line(
                {
                    "kind": "transition",
                    "operation_id": record.operation_id,
                    "state": state,
                    "error": error,
                }
            )
        )

    def mark_unchanged_batch(self, batch: list[OperationRecord]) -> None:
        if not batch:
            return
        for record in batch:
            record.state = "COMPLETE"
            record.error = None
        self.write_line(
            _signed_line(
                {
                    "kind": "batch_transition",
                    "operation_ids": [record.operation_id for record in batch],
                    "state": "COMPLETE",
                    "error": None,
                }
            )
        )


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

    def _require_fresh_preflight(self) -> None:
        if self._synthetic_attestations is None and self._synthetic_authorizations is None:
            return
        plan = plan_multi_source_reconciliation(self._previous, self._current)
        _run_opt_in_preflight(
            self._current,
            plan,
            synthetic_attestations=self._synthetic_attestations,
            synthetic_authorizations=self._synthetic_authorizations,
            authorize_source=self._authorize_source,
            preflight_output_root=self._preflight_output_root,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA,
            "previous_manifest_digest": self.previous_manifest_digest,
            "current_manifest_digest": self.current_manifest_digest,
            "generation_id": self.generation_id,
            "space_id": self.space_id,
            "operations": [item.to_dict() for item in self.operations],
        }

    @property
    def transition_log_path(self) -> Path:
        return _sidecar_path(self.path)

    def _sidecar_header_line(self) -> bytes:
        return _signed_line(
            {
                "kind": "header",
                "schema": SIDECAR_SCHEMA,
                "previous_manifest_digest": self.previous_manifest_digest,
                "current_manifest_digest": self.current_manifest_digest,
                "generation_id": self.generation_id,
                "space_id": self.space_id,
            }
        )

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
            _fsync_dir(self.path.parent)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

    def _compact_and_cleanup(self) -> None:
        self._persist()
        sidecar = self.transition_log_path
        if sidecar.exists():
            sidecar.unlink()
            _fsync_dir(sidecar.parent)

    def _planned_records(self) -> list[tuple[Any, OperationRecord]]:
        records = {item.operation_id: item for item in self.operations}
        # Existing deterministic plan orders additions/changes before unchanged and removals.
        plan = plan_multi_source_reconciliation(self._previous, self._current)
        planned_records: list[tuple[Any, OperationRecord]] = []
        for planned in plan.operations:
            payload = _operation_payload(planned.kind, planned.locator, planned.previous_entry, planned.current_entry)
            operation_id = hashlib.sha256(_canonical(payload)).hexdigest()
            planned_records.append((planned, records[operation_id]))
        return planned_records

    def _complete_noop_run(self, pending_unchanged: list[OperationRecord]) -> None:
        if pending_unchanged:
            for record in pending_unchanged:
                record.state = "COMPLETE"
                record.error = None
            self._compact_and_cleanup()
        elif self.transition_log_path.exists():
            self._compact_and_cleanup()

    @staticmethod
    def _classify_index_outcome(outcome: Any) -> str | None:
        disposition = getattr(outcome, "disposition", outcome)
        successful = disposition in {"INDEXED", "SKIPPED_UNCHANGED", "REUSED_DUPLICATE"}
        if successful and getattr(outcome, "error", None) is None:
            return None
        if disposition in {"FAILED", "REFUSED"}:
            return str(disposition)
        if successful:
            return "INDEX_RESULT_ERROR"
        return "UNKNOWN_INDEX_DISPOSITION"

    def _execute_index_operation(
        self,
        planned: Any,
        record: OperationRecord,
        current: Mapping[str, Any],
        index_entry: Callable[[Any], Any],
        writer: _TransitionLogWriter,
        errors: list[Exception],
    ) -> None:
        # FAILED/DEFERRED are visible durable outcomes but are eligible for replay.
        writer.mark(record, "PENDING")
        try:
            failure_reason = self._classify_index_outcome(index_entry(current[planned.locator]))
            if failure_reason is None:
                writer.mark(record, "COMPLETE")
            else:
                writer.mark(record, "FAILED", failure_reason)
                errors.append(RuntimeError(failure_reason))
        except Exception as exc:
            writer.mark(record, "FAILED", type(exc).__name__)
            errors.append(exc)

    def _run_index_operations(
        self,
        planned_records: list[tuple[Any, OperationRecord]],
        current: Mapping[str, Any],
        index_entry: Callable[[Any], Any],
        writer: _TransitionLogWriter,
        errors: list[Exception],
    ) -> None:
        for planned, record in planned_records:
            if planned.kind in {"ADDED", "CHANGED"} and record.state != "COMPLETE":
                self._execute_index_operation(planned, record, current, index_entry, writer, errors)

    def _build_replacement_map(
        self,
        planned_records: list[tuple[Any, OperationRecord]],
    ) -> dict[str, list[OperationRecord]]:
        replacements: dict[str, list[OperationRecord]] = {}
        for planned, record in planned_records:
            if planned.kind in {"ADDED", "CHANGED"} and planned.current_entry is not None:
                replacements.setdefault(planned.current_entry.source_sha256, []).append(record)
        return replacements

    def _execute_remove_operation(
        self,
        planned: Any,
        record: OperationRecord,
        replacements: Mapping[str, list[OperationRecord]],
        remove_location: Callable[[str], Any],
        writer: _TransitionLogWriter,
        errors: list[Exception],
    ) -> None:
        alternatives = replacements.get(planned.previous_entry.source_sha256, [])
        if alternatives and not any(item.state == "COMPLETE" for item in alternatives):
            writer.mark(record, "DEFERRED", "DEFERRED_REPLACEMENT_FAILED")
            return
        try:
            writer.mark(record, "PENDING")
            remove_location(planned.locator)
            writer.mark(record, "COMPLETE")
        except Exception as exc:
            writer.mark(record, "FAILED", type(exc).__name__)
            errors.append(exc)

    def _run_remove_operations(
        self,
        planned_records: list[tuple[Any, OperationRecord]],
        remove_location: Callable[[str], Any],
        writer: _TransitionLogWriter,
        errors: list[Exception],
    ) -> None:
        replacements = self._build_replacement_map(planned_records)
        for planned, record in planned_records:
            if planned.kind == "REMOVED" and record.state != "COMPLETE":
                self._execute_remove_operation(planned, record, replacements, remove_location, writer, errors)

    def _partition_pending(
        self,
        planned_records: list[tuple[Any, OperationRecord]],
    ) -> tuple[list[OperationRecord], bool]:
        pending_unchanged: list[OperationRecord] = []
        has_pending_mutated = False
        for planned, record in planned_records:
            if record.state == "COMPLETE":
                continue
            if planned.kind == "UNCHANGED":
                pending_unchanged.append(record)
            elif planned.kind in {"ADDED", "CHANGED", "REMOVED"}:
                has_pending_mutated = True
        return pending_unchanged, has_pending_mutated

    def _current_entries_by_path(self) -> dict[str, Any]:
        return {str(item.source_path): item for item in self._current.entries}

    def run(self, index_entry: Callable[[Any], Any], remove_location: Callable[[str], Any]) -> "MultiSourceRunJournal":
        if not callable(index_entry) or not callable(remove_location):
            raise ValueError("index_entry and remove_location callbacks are required")
        self._require_fresh_preflight()
        planned_records = self._planned_records()
        pending_unchanged, has_pending_mutated = self._partition_pending(planned_records)
        if not has_pending_mutated:
            self._complete_noop_run(pending_unchanged)
            return self

        current = self._current_entries_by_path()
        errors: list[Exception] = []
        with _TransitionLogWriter(self.transition_log_path, self._sidecar_header_line()) as writer:
            self._run_index_operations(planned_records, current, index_entry, writer, errors)
            writer.mark_unchanged_batch(pending_unchanged)
            self._run_remove_operations(planned_records, remove_location, writer, errors)

        self._compact_and_cleanup()
        if errors:
            raise errors[0]
        return self


def _build_expected_operations(plan: Any) -> list[OperationRecord]:
    expected: list[OperationRecord] = []
    for item in plan.operations:
        payload = _operation_payload(item.kind, item.locator, item.previous_entry, item.current_entry)
        expected.append(OperationRecord(hashlib.sha256(_canonical(payload)).hexdigest(), **payload))
    return expected


def _parse_saved_operation(saved: Any, derived: OperationRecord) -> OperationRecord:
    saved_dict = _require_schema_dict(saved, _OP_KEYS, "operation closed schema mismatch")
    derived_dict = derived.to_dict()
    if any(saved_dict[key] != derived_dict[key] for key in _OP_IDENTITY_KEYS):
        raise ValueError("operation identity mismatch")
    _require_known_str(saved_dict["state"], _VALID_STATES, "invalid operation state")
    _validate_error_field(saved_dict["error"], "invalid operation error")
    return OperationRecord(**saved_dict)


def _parse_base_journal_payload(
    raw: Any,
    expected_identity: tuple[str, str, str, str],
    expected: list[OperationRecord],
) -> list[OperationRecord]:
    payload = _require_schema_dict(raw, _TOP_KEYS, "closed schema mismatch")
    if payload["schema"] != SCHEMA:
        raise ValueError("closed schema mismatch")
    if _extract_identity(payload) != expected_identity:
        raise JournalRefusal("journal identity mismatch")
    saved_ops = payload["operations"]
    if not isinstance(saved_ops, list) or len(saved_ops) != len(expected):
        raise ValueError("operation set mismatch")
    return list(map(_parse_saved_operation, saved_ops, expected))


def _load_base_journal(
    target: Path,
    expected_identity: tuple[str, str, str, str],
    expected: list[OperationRecord],
) -> list[OperationRecord]:
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
        return _parse_base_journal_payload(raw, expected_identity, expected)
    except JournalRefusal:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError, KeyError) as exc:
        raise JournalRefusal(f"invalid journal: {exc}") from exc


def start_or_resume(path: str | Path, previous: Any, current: Any, *, generation_id: str, space_id: str,
                    synthetic_attestations: Sequence[Mapping[str, Any]] | None = None,
                    synthetic_authorizations: Sequence[Mapping[str, Any]] | None = None,
                    authorize_source: Callable[[Any], bool] | None = None,
                    preflight_output_root: str | Path | None = None) -> MultiSourceRunJournal:
    """Load only a closed, exact-input journal or atomically create one."""
    target = Path(path)
    sidecar = _sidecar_path(target)
    old_digest, new_digest = previous.manifest_digest, current.manifest_digest
    expected_identity = (old_digest, new_digest, generation_id, space_id)
    if not all(isinstance(value, str) and value for value in expected_identity):
        raise JournalRefusal("manifest, generation, and space identities are required")
    plan = plan_multi_source_reconciliation(previous, current)
    _run_opt_in_preflight(
        current,
        plan,
        synthetic_attestations=synthetic_attestations,
        synthetic_authorizations=synthetic_authorizations,
        authorize_source=authorize_source,
        preflight_output_root=preflight_output_root,
    )
    expected = _build_expected_operations(plan)
    if target.exists():
        operations = _load_base_journal(target, expected_identity, expected)
        if sidecar.exists():
            _replay_sidecar(sidecar, expected_identity, operations)
    elif sidecar.exists():
        raise JournalRefusal("transition log exists without base journal")
    else:
        operations = expected
    journal = MultiSourceRunJournal(
        target, old_digest, new_digest, generation_id, space_id, operations, previous, current,
        synthetic_attestations, synthetic_authorizations, authorize_source,
        Path(preflight_output_root) if preflight_output_root is not None else None,
    )
    if not target.exists():
        journal._persist()
    return journal


__all__ = ["JournalRefusal", "MultiSourceRunJournal", "OperationRecord", "start_or_resume"]
