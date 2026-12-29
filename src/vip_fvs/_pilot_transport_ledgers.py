"""Durable, lock-protected pilot query and model-load accounting."""
from __future__ import annotations

from contextlib import contextmanager
import fcntl
import hashlib
import os
from pathlib import Path
import stat
import time
from typing import Any

from ._pilot_transport_config import (
    ActualPilotRetrievalConfig,
    HARD_MAX_CAMPAIGN_MODEL_LOADS,
    _are_nonempty_strs,
    _canonical_ascii_json_line,
    _is_hex64,
    _is_nonnegative_int,
    _is_positive_int,
    _parse_strict_json_dict,
    _read_pinned_regular_file,
)

_QUERY_LEDGER_SCHEMA_ID = "vip07.actual-pilot-query-ledger.v1"
_OPEN_QUERY_LEDGER_SCHEMA_ID = "vip07.actual-pilot-open-query-ledger.v1"
_OPEN_QUERY_MARKER_SCHEMA_ID = "vip07.actual-pilot-open-query-ledger-marker.v1"


_QUERY_LEDGER_FIELDS = frozenset({"schema_id", "authority_sha256", "queries_used", "max_queries"})


def _atomic_write_nofollow_0600(directory: Path, target: Path, payload: bytes) -> None:
    tmp_path = directory / f".{target.name}.{os.getpid()}.{time.monotonic_ns()}.tmp"
    tmp_flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    tmp_fd = os.open(tmp_path, tmp_flags, 0o600)
    try:
        offset = 0
        while offset < len(payload):
            offset += os.write(tmp_fd, payload[offset:])
        os.fsync(tmp_fd)
    finally:
        os.close(tmp_fd)
    os.replace(tmp_path, target)
    dir_fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)


def _open_regular_lock_fd(lock_path: Path, invalid_code: str, open_error_code: str | None) -> int:
    if lock_path.is_symlink():
        raise ValueError(invalid_code)
    flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    try:
        return os.open(lock_path, flags, 0o600)
    except OSError as exc:
        if open_error_code is not None:
            raise ValueError(open_error_code) from exc
        raise


@contextmanager
def _exclusive_regular_file_lock(
    lock_path: Path,
    *,
    invalid_code: str,
    open_error_code: str | None = None,
):
    lock_fd = _open_regular_lock_fd(lock_path, invalid_code, open_error_code)
    try:
        lock_info = os.fstat(lock_fd)
        if not stat.S_ISREG(lock_info.st_mode) or lock_info.st_nlink != 1:
            raise ValueError(invalid_code)
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        yield
    finally:
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
        finally:
            os.close(lock_fd)


def _extract_validated_query_ledger_used(doc: dict[str, Any], authority_sha256: str) -> int:
    if set(doc) != _QUERY_LEDGER_FIELDS or doc["schema_id"] != _QUERY_LEDGER_SCHEMA_ID:
        raise ValueError("ACTUAL_PILOT_QUERY_LEDGER_INVALID")
    if doc["authority_sha256"] != authority_sha256:
        raise ValueError("ACTUAL_PILOT_QUERY_LEDGER_INVALID")
    if not _is_nonnegative_int(doc["queries_used"]) or not _is_positive_int(doc["max_queries"]):
        raise ValueError("ACTUAL_PILOT_QUERY_LEDGER_INVALID")
    return doc["queries_used"]


class _DurableQueryBudgetLedger:
    """Durable, locked cumulative query counter surviving process restarts."""

    def __init__(self, reservation_dir: Path, authority_sha256: str) -> None:
        if not _is_hex64(authority_sha256):
            raise ValueError("ACTUAL_PILOT_AUTHORITY_DIGEST_INVALID")
        self.reservation_dir = Path(reservation_dir)
        self.authority_sha256 = authority_sha256
        self.ledger_path = self.reservation_dir / f"actual-pilot-query-ledger-{authority_sha256}.json"
        self.lock_path = self.reservation_dir / f".actual-pilot-query-ledger-{authority_sha256}.lock"

    def _prepare_dir(self) -> None:
        if self.reservation_dir.is_symlink() or not self.reservation_dir.is_dir():
            raise ValueError("ACTUAL_PILOT_RESERVATION_DIRECTORY_INVALID")

    def reserve_query_unit(self, *, max_queries: int) -> int:
        if not _is_positive_int(max_queries):
            raise ValueError("ACTUAL_PILOT_QUERY_BUDGET_INVALID")
        self._prepare_dir()
        with _exclusive_regular_file_lock(self.lock_path, invalid_code="ACTUAL_PILOT_QUERY_LEDGER_INVALID"):
            used = self._read_used_unlocked()
            if used >= max_queries:
                raise ValueError("ACTUAL_PILOT_QUERY_BUDGET_EXHAUSTED")
            next_used = used + 1
            self._write_used_unlocked(next_used, max_queries=max_queries)
            return next_used

    def _read_used_unlocked(self) -> int:
        if self.ledger_path.is_symlink():
            raise ValueError("ACTUAL_PILOT_QUERY_LEDGER_INVALID")
        if not self.ledger_path.exists():
            return 0
        raw = _read_pinned_regular_file(
            str(self.ledger_path), max_bytes=16_384, code="ACTUAL_PILOT_QUERY_LEDGER",
        )
        doc = _parse_strict_json_dict(raw, invalid_code="ACTUAL_PILOT_QUERY_LEDGER_INVALID")
        return _extract_validated_query_ledger_used(doc, self.authority_sha256)

    def _write_used_unlocked(self, queries_used: int, *, max_queries: int) -> None:
        payload = _canonical_ascii_json_line({
            "schema_id": _QUERY_LEDGER_SCHEMA_ID,
            "authority_sha256": self.authority_sha256,
            "queries_used": queries_used,
            "max_queries": max_queries,
        })
        _atomic_write_nofollow_0600(self.reservation_dir, self.ledger_path, payload)


def _require_positive_open_query_budgets(max_queries: object, max_campaign_model_loads: object) -> None:
    if not _is_positive_int(max_queries) or not _is_positive_int(max_campaign_model_loads):
        raise ValueError("ACTUAL_PILOT_QUERY_BUDGET_INVALID")


def _read_open_query_ledger_docs(
    ledger_path: Path,
    marker_path: Path,
) -> tuple[bytes, dict[str, Any], dict[str, Any]]:
    try:
        raw = _read_pinned_regular_file(
            str(ledger_path), max_bytes=16_384, code="ACTUAL_PILOT_OPEN_QUERY_LEDGER",
        )
        marker_raw = _read_pinned_regular_file(
            str(marker_path), max_bytes=4_096, code="ACTUAL_PILOT_OPEN_QUERY_LEDGER",
        )
        doc = _parse_strict_json_dict(raw, invalid_code="ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
        marker_doc = _parse_strict_json_dict(
            marker_raw, invalid_code="ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED",
        )
        return raw, doc, marker_doc
    except ValueError as exc:
        raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED") from exc


def _validate_open_query_marker_doc(
    marker_doc: dict[str, Any],
    expected_fields: frozenset[str],
    binding_sha256: str,
    raw_ledger: bytes,
) -> None:
    if set(marker_doc) != expected_fields or marker_doc["schema_id"] != _OPEN_QUERY_MARKER_SCHEMA_ID:
        raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
    if marker_doc["binding_sha256"] != binding_sha256:
        raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
    if marker_doc["ledger_sha256"] != hashlib.sha256(raw_ledger).hexdigest():
        raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")


def _validate_open_query_ledger_identity(doc: dict[str, Any], ledger: _DurableOpenQueryLedger) -> None:
    if set(doc) != ledger._LEDGER_FIELDS or doc["schema_id"] != _OPEN_QUERY_LEDGER_SCHEMA_ID:
        raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
    expected_pairs = (
        ("policy_id", ledger.policy_id),
        ("retrieval_authority_id", ledger.retrieval_authority_id),
        ("generation_id", ledger.generation_id),
        ("binding_sha256", ledger.binding_sha256),
    )
    if any(doc[key] != expected for key, expected in expected_pairs):
        raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")


def _extract_open_query_ledger_counters(doc: dict[str, Any]) -> dict[str, int]:
    counter_keys = ("queries_consumed", "model_loads_consumed", "sessions_opened")
    limit_keys = ("max_queries", "max_campaign_model_loads")
    if not all(_is_nonnegative_int(doc[key]) for key in counter_keys):
        raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
    if not all(_is_positive_int(doc[key]) for key in limit_keys):
        raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
    return {key: doc[key] for key in counter_keys}


class _DurableOpenQueryLedger:
    """Canonical cross-restart ledger bound to (policy_id, retrieval_authority_id, generation_id).

    Tracks cumulative queries_consumed, model_loads_consumed, and sessions_opened
    with fcntl.flock, O_NOFOLLOW, 0o600 atomic writes, and a companion integrity
    marker so deletion or external tampering fails closed.
    """

    _LEDGER_FIELDS = frozenset({
        "schema_id",
        "policy_id",
        "retrieval_authority_id",
        "generation_id",
        "binding_sha256",
        "queries_consumed",
        "model_loads_consumed",
        "sessions_opened",
        "max_queries",
        "max_campaign_model_loads",
    })
    _MARKER_FIELDS = frozenset({
        "schema_id",
        "binding_sha256",
        "ledger_sha256",
    })

    def __init__(
        self,
        state_root: Path,
        *,
        policy_id: str,
        retrieval_authority_id: str,
        generation_id: str,
    ) -> None:
        if not _are_nonempty_strs((policy_id, retrieval_authority_id, generation_id)):
            raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
        self.state_root = Path(state_root)
        self.policy_id = policy_id
        self.retrieval_authority_id = retrieval_authority_id
        self.generation_id = generation_id
        binding_raw = f"{policy_id}|{retrieval_authority_id}|{generation_id}".encode("utf-8")
        self.binding_sha256 = hashlib.sha256(binding_raw).hexdigest()
        short = self.binding_sha256[:24]
        self.ledger_path = self.state_root / f"open-query-ledger-{short}.json"
        self.lock_path = self.state_root / f".open-query-ledger-{short}.lock"
        self.marker_path = self.state_root / f".open-query-ledger-{short}.established"

    def _prepare_dir(self) -> None:
        if self.state_root.is_symlink():
            raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
        if not self.state_root.exists():
            try:
                self.state_root.mkdir(mode=0o700, parents=True, exist_ok=True)
            except OSError as exc:
                raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED") from exc
        if self.state_root.is_symlink() or not self.state_root.is_dir():
            raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")

    @contextmanager
    def _locked(self):
        self._prepare_dir()
        corrupted = "ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED"
        with _exclusive_regular_file_lock(self.lock_path, invalid_code=corrupted, open_error_code=corrupted):
            yield

    def _read_state_unlocked(self) -> dict[str, int]:
        if self.ledger_path.is_symlink() or self.marker_path.is_symlink():
            raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
        ledger_exists, marker_exists = self.ledger_path.exists(), self.marker_path.exists()
        if not ledger_exists and not marker_exists:
            return {"queries_consumed": 0, "model_loads_consumed": 0, "sessions_opened": 0}
        if ledger_exists != marker_exists:
            raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
        raw, doc, marker_doc = _read_open_query_ledger_docs(self.ledger_path, self.marker_path)
        _validate_open_query_marker_doc(marker_doc, self._MARKER_FIELDS, self.binding_sha256, raw)
        _validate_open_query_ledger_identity(doc, self)
        return _extract_open_query_ledger_counters(doc)

    def _write_state_unlocked(self, **fields: int) -> None:
        ledger_payload = _canonical_ascii_json_line({
            "schema_id": _OPEN_QUERY_LEDGER_SCHEMA_ID,
            "policy_id": self.policy_id,
            "retrieval_authority_id": self.retrieval_authority_id,
            "generation_id": self.generation_id,
            "binding_sha256": self.binding_sha256,
            "queries_consumed": fields["queries_consumed"],
            "model_loads_consumed": fields["model_loads_consumed"],
            "sessions_opened": fields["sessions_opened"],
            "max_queries": fields["max_queries"],
            "max_campaign_model_loads": fields["max_campaign_model_loads"],
        })
        marker_payload = _canonical_ascii_json_line({
            "schema_id": _OPEN_QUERY_MARKER_SCHEMA_ID,
            "binding_sha256": self.binding_sha256,
            "ledger_sha256": hashlib.sha256(ledger_payload).hexdigest(),
        })
        _atomic_write_nofollow_0600(self.state_root, self.ledger_path, ledger_payload)
        _atomic_write_nofollow_0600(self.state_root, self.marker_path, marker_payload)

    def record_session_opened(
        self,
        *,
        max_queries: int,
        max_campaign_model_loads: int,
    ) -> dict[str, int]:
        _require_positive_open_query_budgets(max_queries, max_campaign_model_loads)
        with self._locked():
            state = self._read_state_unlocked()
            exhausted = (
                state["model_loads_consumed"] >= max_campaign_model_loads
                or state["sessions_opened"] >= max_campaign_model_loads
            )
            if exhausted:
                raise ValueError("ACTUAL_PILOT_MODEL_LOAD_BUDGET_EXHAUSTED")
            next_sessions = state["sessions_opened"] + 1
            self._write_state_unlocked(
                queries_consumed=state["queries_consumed"],
                model_loads_consumed=state["model_loads_consumed"],
                sessions_opened=next_sessions,
                max_queries=max_queries,
                max_campaign_model_loads=max_campaign_model_loads,
            )
            return {
                "queries_consumed": state["queries_consumed"],
                "model_loads_consumed": state["model_loads_consumed"],
                "sessions_opened": next_sessions,
            }

    def reserve_model_load(
        self,
        *,
        max_queries: int,
        max_campaign_model_loads: int,
    ) -> int:
        _require_positive_open_query_budgets(max_queries, max_campaign_model_loads)
        with self._locked():
            state = self._read_state_unlocked()
            if state["model_loads_consumed"] >= max_campaign_model_loads:
                raise ValueError("ACTUAL_PILOT_MODEL_LOAD_BUDGET_EXHAUSTED")
            next_loads = state["model_loads_consumed"] + 1
            self._write_state_unlocked(
                queries_consumed=state["queries_consumed"],
                model_loads_consumed=next_loads,
                sessions_opened=max(state["sessions_opened"], next_loads),
                max_queries=max_queries,
                max_campaign_model_loads=max_campaign_model_loads,
            )
            return next_loads

    def reserve_query_and_optional_model_load(
        self,
        *,
        need_model_load: bool,
        max_queries: int,
        max_campaign_model_loads: int,
    ) -> int:
        """Atomically enforce & reserve query budget before/with any campaign model load."""
        if type(need_model_load) is not bool:
            raise ValueError("ACTUAL_PILOT_QUERY_BUDGET_INVALID")
        _require_positive_open_query_budgets(max_queries, max_campaign_model_loads)
        with self._locked():
            state = self._read_state_unlocked()
            if state["queries_consumed"] >= max_queries:
                raise ValueError("ACTUAL_PILOT_QUERY_BUDGET_EXHAUSTED")
            if need_model_load and state["model_loads_consumed"] >= max_campaign_model_loads:
                raise ValueError("ACTUAL_PILOT_MODEL_LOAD_BUDGET_EXHAUSTED")
            next_used = state["queries_consumed"] + 1
            next_loads = state["model_loads_consumed"] + int(need_model_load)
            self._write_state_unlocked(
                queries_consumed=next_used,
                model_loads_consumed=next_loads,
                sessions_opened=max(state["sessions_opened"], next_loads),
                max_queries=max_queries,
                max_campaign_model_loads=max_campaign_model_loads,
            )
            return next_used


def _compute_open_query_budgets(
    config: ActualPilotRetrievalConfig,
    *,
    authority_max_queries: int,
    local_policy: object,
) -> tuple[int, int]:
    """Compute effective (max_queries, max_campaign_model_loads) bounded by config/authority/policy."""
    effective_max_queries = min(
        config.max_queries,
        authority_max_queries,
        local_policy.payload["attempt_budget"]["max_queries"],
    )
    if not _is_positive_int(effective_max_queries):
        raise ValueError("ACTUAL_PILOT_QUERY_BUDGET_EXHAUSTED")
    campaign_load_candidates = [
        config.max_campaign_model_loads,
        effective_max_queries,
        HARD_MAX_CAMPAIGN_MODEL_LOADS,
    ]
    policy_max_attempts = local_policy.payload["attempt_budget"].get("max_attempts")
    if _is_positive_int(policy_max_attempts):
        campaign_load_candidates.append(policy_max_attempts)
    return effective_max_queries, min(campaign_load_candidates)
