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


def _replay_sidecar(
    sidecar_path: Path,
    expected_identity: tuple[str, str, str, str],
    operations: list[OperationRecord],
) -> None:
    """Validate and fold an append-only transition sidecar log onto base operations."""
    try:
        raw_bytes = sidecar_path.read_bytes()
        if not raw_bytes:
            raise ValueError("empty transition log")
        if not raw_bytes.endswith(b"\n"):
            raise ValueError("truncated transition log")
        lines = raw_bytes[:-1].split(b"\n")
        if not lines or any(not line for line in lines):
            raise ValueError("empty line in transition log")

        header_raw = json.loads(lines[0].decode("utf-8"))
        if not isinstance(header_raw, dict) or set(header_raw) != _SIDECAR_HEADER_KEYS:
            raise ValueError("sidecar header closed schema mismatch")
        if header_raw["kind"] != "header" or header_raw["schema"] != SIDECAR_SCHEMA:
            raise ValueError("sidecar header schema mismatch")
        _verify_line_checksum(header_raw)
        actual_identity = (
            header_raw["previous_manifest_digest"],
            header_raw["current_manifest_digest"],
            header_raw["generation_id"],
            header_raw["space_id"],
        )
        if actual_identity != expected_identity:
            raise JournalRefusal("transition log identity mismatch")

        by_id = {record.operation_id: record for record in operations}
        folded: dict[str, tuple[str, str | None]] = {}

        for raw_line in lines[1:]:
            entry = json.loads(raw_line.decode("utf-8"))
            if not isinstance(entry, dict):
                raise ValueError("sidecar line must be a JSON object")
            kind = entry.get("kind")
            if kind == "transition":
                if set(entry) != _SIDECAR_TRANSITION_KEYS:
                    raise ValueError("sidecar transition closed schema mismatch")
                _verify_line_checksum(entry)
                op_id = entry["operation_id"]
                state = entry["state"]
                error = entry["error"]
                if not isinstance(op_id, str) or op_id not in by_id:
                    raise ValueError("unknown operation_id in transition log")
                if not isinstance(state, str) or state not in _VALID_STATES:
                    raise ValueError("invalid transition state")
                if error is not None and not isinstance(error, str):
                    raise ValueError("invalid transition error")
                folded[op_id] = (state, error)
            elif kind == "batch_transition":
                if set(entry) != _SIDECAR_BATCH_KEYS:
                    raise ValueError("sidecar batch transition closed schema mismatch")
                _verify_line_checksum(entry)
                op_ids = entry["operation_ids"]
                state = entry["state"]
                error = entry["error"]
                if not isinstance(op_ids, list) or not op_ids:
                    raise ValueError("invalid batch operation_ids")
                if state != "COMPLETE" or error is not None:
                    raise ValueError("invalid batch transition state")
                seen: set[str] = set()
                for op_id in op_ids:
                    if not isinstance(op_id, str) or op_id not in by_id or op_id in seen:
                        raise ValueError("invalid operation_id in batch transition")
                    if by_id[op_id].action != "UNCHANGED":
                        raise ValueError("non-UNCHANGED operation in batch transition")
                    seen.add(op_id)
                    folded[op_id] = (state, error)
            else:
                raise ValueError("invalid sidecar record kind")

        for op_id, (state, error) in folded.items():
            record = by_id[op_id]
            if record.state != "PENDING" or record.error is not None:
                if (record.state, record.error) != (state, error):
                    raise JournalRefusal("transition log conflicts with compacted journal state")
            else:
                record.state = state
                record.error = error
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

    def run(self, index_entry: Callable[[Any], Any], remove_location: Callable[[str], Any]) -> "MultiSourceRunJournal":
        if not callable(index_entry) or not callable(remove_location):
            raise ValueError("index_entry and remove_location callbacks are required")
        self._require_fresh_preflight()
        current = {str(item.source_path): item for item in self._current.entries}
        errors: list[Exception] = []
        records = {item.operation_id: item for item in self.operations}

        # Existing deterministic plan orders additions/changes before unchanged and removals.
        plan = plan_multi_source_reconciliation(self._previous, self._current)
        planned_records: list[tuple[Any, OperationRecord]] = []
        for planned in plan.operations:
            payload = _operation_payload(planned.kind, planned.locator, planned.previous_entry, planned.current_entry)
            operation_id = hashlib.sha256(_canonical(payload)).hexdigest()
            planned_records.append((planned, records[operation_id]))

        pending_unchanged = [
            record for planned, record in planned_records
            if planned.kind == "UNCHANGED" and record.state != "COMPLETE"
        ]
        has_pending_mutated = any(
            planned.kind in {"ADDED", "CHANGED", "REMOVED"} and record.state != "COMPLETE"
            for planned, record in planned_records
        )

        if not has_pending_mutated:
            if pending_unchanged:
                for record in pending_unchanged:
                    record.state = "COMPLETE"
                    record.error = None
                self._compact_and_cleanup()
            elif self.transition_log_path.exists():
                self._compact_and_cleanup()
            return self

        sidecar = self.transition_log_path
        sidecar_stream = None

        def ensure_sidecar_stream():
            nonlocal sidecar_stream
            if sidecar_stream is not None:
                return sidecar_stream
            sidecar.parent.mkdir(parents=True, exist_ok=True)
            creating = not sidecar.exists()
            sidecar_stream = open(sidecar, "ab")
            if creating:
                sidecar_stream.write(self._sidecar_header_line())
                sidecar_stream.flush()
                os.fsync(sidecar_stream.fileno())
                _fsync_dir(sidecar.parent)
            return sidecar_stream

        def write_sidecar_line(line: bytes) -> None:
            stream = ensure_sidecar_stream()
            stream.write(line)
            stream.flush()
            os.fsync(stream.fileno())

        def mark(record: OperationRecord, state: str, error: str | None = None) -> None:
            record.state, record.error = state, error
            write_sidecar_line(
                _signed_line(
                    {
                        "kind": "transition",
                        "operation_id": record.operation_id,
                        "state": state,
                        "error": error,
                    }
                )
            )

        def mark_unchanged_batch(batch: list[OperationRecord]) -> None:
            if not batch:
                return
            for record in batch:
                record.state = "COMPLETE"
                record.error = None
            write_sidecar_line(
                _signed_line(
                    {
                        "kind": "batch_transition",
                        "operation_ids": [record.operation_id for record in batch],
                        "state": "COMPLETE",
                        "error": None,
                    }
                )
            )

        try:
            for planned, record in planned_records:
                if planned.kind not in {"ADDED", "CHANGED"} or record.state == "COMPLETE":
                    continue
                # FAILED/DEFERRED are visible durable outcomes but are eligible for replay.
                mark(record, "PENDING")
                try:
                    outcome = index_entry(current[planned.locator])
                    disposition = getattr(outcome, "disposition", outcome)
                    if disposition in {"FAILED", "REFUSED"}:
                        detail = getattr(outcome, "error", None)
                        reason = f"{disposition}:{detail}" if detail else str(disposition)
                        mark(record, "FAILED", reason)
                        errors.append(RuntimeError(reason))
                    else:
                        mark(record, "COMPLETE")
                except Exception as exc:
                    mark(record, "FAILED", f"{type(exc).__name__}:{exc}")
                    errors.append(exc)

            if pending_unchanged:
                mark_unchanged_batch(pending_unchanged)

            replacements: dict[str, list[OperationRecord]] = {}
            for planned, record in planned_records:
                if planned.kind in {"ADDED", "CHANGED"} and planned.current_entry is not None:
                    replacements.setdefault(planned.current_entry.source_sha256, []).append(record)

            for planned, record in planned_records:
                if planned.kind != "REMOVED" or record.state == "COMPLETE":
                    continue
                alternatives = replacements.get(planned.previous_entry.source_sha256, [])
                if alternatives and not any(item.state == "COMPLETE" for item in alternatives):
                    mark(record, "DEFERRED", "DEFERRED_REPLACEMENT_FAILED")
                    continue
                try:
                    mark(record, "PENDING")
                    remove_location(planned.locator)
                    mark(record, "COMPLETE")
                except Exception as exc:
                    mark(record, "FAILED", f"{type(exc).__name__}:{exc}")
                    errors.append(exc)
        finally:
            if sidecar_stream is not None:
                sidecar_stream.close()

        if errors:
            raise errors[0]
        self._compact_and_cleanup()
        return self


def start_or_resume(path: str | Path, previous: Any, current: Any, *, generation_id: str, space_id: str,
                    synthetic_attestations: Sequence[Mapping[str, Any]] | None = None,
                    synthetic_authorizations: Sequence[Mapping[str, Any]] | None = None,
                    authorize_source: Callable[[Any], bool] | None = None,
                    preflight_output_root: str | Path | None = None) -> MultiSourceRunJournal:
    """Load only a closed, exact-input journal or atomically create one."""
    target = Path(path)
    sidecar = _sidecar_path(target)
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
                if saved["state"] not in _VALID_STATES:
                    raise ValueError("invalid operation state")
                if saved["error"] is not None and not isinstance(saved["error"], str):
                    raise ValueError("invalid operation error")
                operations.append(OperationRecord(**saved))
        except JournalRefusal:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError, KeyError) as exc:
            raise JournalRefusal(f"invalid journal: {exc}") from exc
        if sidecar.exists():
            _replay_sidecar(sidecar, (old_digest, new_digest, generation_id, space_id), operations)
    else:
        if sidecar.exists():
            raise JournalRefusal("transition log exists without base journal")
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
