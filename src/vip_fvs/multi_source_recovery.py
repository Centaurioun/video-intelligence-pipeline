"""Atomic, manifest-bound restart journal for multi-source reconciliation."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
from typing import Any, Callable, Iterator, Mapping, Sequence

from .multi_source_lifecycle import plan_multi_source_reconciliation
from .multi_source_state_lock import (
    DEFAULT_MAX_STATE_BYTES,
    MultiSourceStateLock,
    atomic_write_regular_file,
    read_regular_file_bytes,
)

SCHEMA = "vip_fvs.multi_source_run_journal.v1"
DEFAULT_MAX_JOURNAL_BYTES = DEFAULT_MAX_STATE_BYTES
_TOP_KEYS = {"schema", "previous_manifest_digest", "current_manifest_digest", "generation_id", "space_id", "operations"}
_OP_KEYS = {"operation_id", "action", "locator", "old_digest", "old_revision", "new_digest", "new_revision", "state", "error"}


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


def _validate_saved_operation(saved: Any, derived: OperationRecord) -> OperationRecord:
    if not isinstance(saved, dict) or set(saved) != _OP_KEYS:
        raise ValueError("operation closed schema mismatch")
    if any(saved[key] != derived.to_dict()[key] for key in _OP_KEYS - {"state", "error"}):
        raise ValueError("operation identity mismatch")
    if saved["state"] not in {"PENDING", "COMPLETE", "FAILED", "DEFERRED"}:
        raise ValueError("invalid operation state")
    return OperationRecord(**saved)


def _parse_journal_operations(
    raw_bytes: bytes,
    expected: Sequence[OperationRecord],
    identity: tuple[str, str, str, str],
) -> list[OperationRecord]:
    try:
        raw = json.loads(raw_bytes.decode("utf-8"))
        if not isinstance(raw, dict) or set(raw) != _TOP_KEYS or raw.get("schema") != SCHEMA:
            raise ValueError("closed schema mismatch")
        found = (raw["previous_manifest_digest"], raw["current_manifest_digest"], raw["generation_id"], raw["space_id"])
        if found != identity:
            raise JournalRefusal("journal identity mismatch")
        if not isinstance(raw["operations"], list) or len(raw["operations"]) != len(expected):
            raise ValueError("operation set mismatch")
        return [_validate_saved_operation(saved, derived) for saved, derived in zip(raw["operations"], expected)]
    except JournalRefusal:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError, KeyError) as exc:
        raise JournalRefusal(f"invalid journal: {exc}") from exc


def _load_or_initialize_operations(
    target: Path,
    expected: list[OperationRecord],
    identity: tuple[str, str, str, str],
) -> tuple[list[OperationRecord], bool]:
    try:
        raw_bytes = read_regular_file_bytes(
            target, max_bytes=DEFAULT_MAX_JOURNAL_BYTES, code_prefix="JOURNAL"
        )
    except FileNotFoundError:
        return expected, True
    except (OSError, ValueError) as exc:
        raise JournalRefusal(f"invalid journal: {exc}") from exc
    return _parse_journal_operations(raw_bytes, expected, identity), False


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

    def _persist(self) -> None:
        payload = _canonical(self.to_dict())
        try:
            with MultiSourceStateLock(journal_path=self.path):
                atomic_write_regular_file(
                    self.path,
                    payload,
                    temp_prefix=f".{self.path.name}.",
                    code_prefix="JOURNAL",
                )
        except (OSError, ValueError) as exc:
            raise JournalRefusal(f"failed to persist journal: {exc}") from exc

    @staticmethod
    def _planned_operation_id(planned: Any) -> str:
        payload = _operation_payload(planned.kind, planned.locator, planned.previous_entry, planned.current_entry)
        return hashlib.sha256(_canonical(payload)).hexdigest()

    def _mark(self, record: OperationRecord, state: str, error: str | None = None) -> None:
        if record.state == state and record.error == error:
            return
        record.state, record.error = state, error
        self._persist()

    def _complete_unchanged(self, plan_operations: Sequence[Any], records: Mapping[str, OperationRecord]) -> None:
        unchanged_updated = False
        for planned in plan_operations:
            if planned.kind != "UNCHANGED":
                continue
            record = records[self._planned_operation_id(planned)]
            if record.state != "COMPLETE" or record.error is not None:
                record.state, record.error = "COMPLETE", None
                unchanged_updated = True
        if unchanged_updated:
            self._persist()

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
        except JournalRefusal:
            raise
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
        except JournalRefusal:
            raise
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

    def run(self, index_entry: Callable[[Any], Any], remove_location: Callable[[str], Any]) -> "MultiSourceRunJournal":
        if not callable(index_entry) or not callable(remove_location):
            raise ValueError("index_entry and remove_location callbacks are required")
        self._require_fresh_preflight()
        records = {item.operation_id: item for item in self.operations}
        # Existing deterministic plan orders additions/changes before removals.
        plan = plan_multi_source_reconciliation(self._previous, self._current)
        with _journal_lock(self.path):
            self._complete_unchanged(plan.operations, records)
            errors = self._run_index_operations(plan.operations, records, index_entry)
            errors.extend(self._run_removal_operations(plan.operations, records, remove_location))
        if errors:
            raise errors[0]
        return self


def _expected_operations(plan: Any) -> list[OperationRecord]:
    expected = []
    for item in plan.operations:
        payload = _operation_payload(item.kind, item.locator, item.previous_entry, item.current_entry)
        expected.append(OperationRecord(hashlib.sha256(_canonical(payload)).hexdigest(), **payload))
    return expected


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
    old_digest, new_digest = previous.manifest_digest, current.manifest_digest
    if not all(isinstance(value, str) and value for value in (old_digest, new_digest, generation_id, space_id)):
        raise JournalRefusal("manifest, generation, and space identities are required")
    expected = _expected_operations(plan_multi_source_reconciliation(previous, current))
    with _journal_lock(target):
        try:
            raw_bytes = read_regular_file_bytes(
                target, max_bytes=DEFAULT_MAX_JOURNAL_BYTES, code_prefix="JOURNAL"
            )
        except FileNotFoundError:
            return None
        except (OSError, ValueError) as exc:
            raise JournalRefusal(f"invalid journal: {exc}") from exc
        operations = _parse_journal_operations(
            raw_bytes, expected, (old_digest, new_digest, generation_id, space_id)
        )
        if not all(item.state == "COMPLETE" for item in operations):
            return None
        return MultiSourceRunJournal(
            target, old_digest, new_digest, generation_id, space_id, operations, previous, current
        )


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
    expected = _expected_operations(plan)
    with _journal_lock(target):
        operations, needs_persist = _load_or_initialize_operations(
            target, expected, (old_digest, new_digest, generation_id, space_id)
        )
        journal = MultiSourceRunJournal(
            target, old_digest, new_digest, generation_id, space_id, operations, previous, current,
            synthetic_attestations, synthetic_authorizations, authorize_source,
            Path(preflight_output_root) if preflight_output_root is not None else None,
        )
        if needs_persist:
            journal._persist()
        return journal


__all__ = ["JournalRefusal", "MultiSourceRunJournal", "OperationRecord", "start_or_resume"]
