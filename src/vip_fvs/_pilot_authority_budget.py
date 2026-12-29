"""In-memory authority-bound runtime and query accounting for pilot authorities."""
from __future__ import annotations

from dataclasses import dataclass
import threading
import time
from types import MappingProxyType
from typing import Any, Mapping

from ._pilot_authority_common import (
    PilotAuthorityError,
    PilotBudgetSnapshot,
    _FACADE_MODULE,
    _facade_attr,
    _is_sha256_hex,
)

_RUN_BUDGETS: dict[str, "PilotRunBudget"] = {}
_RUN_BUDGETS_LOCK = threading.Lock()
_MAX_REFUSAL_REASONS = 128
_MAX_REASON_LENGTH = 96


def _is_refusal_code_char(char: str) -> bool:
    if char.isupper() or char.isdigit():
        return True
    return char in "_:-"


def _normalize_refusal_code(reason: Any, fallback: str) -> str:
    if type(reason) is not str or not reason:
        return fallback
    if not all(_is_refusal_code_char(char) for char in reason):
        return fallback
    return reason


def _resolve_bound_query_sha256(query_sha256: str | None, allow_open_queries: bool) -> str | None:
    if type(allow_open_queries) is not bool:
        raise ValueError("PILOT_RUN_BUDGET_QUERY_SCOPE_EXCEEDED")
    if allow_open_queries:
        if query_sha256 is not None:
            raise ValueError("PILOT_RUN_BUDGET_QUERY_SCOPE_EXCEEDED")
        return None
    if not _is_sha256_hex(query_sha256):
        raise ValueError("PILOT_RUN_BUDGET_QUERY_SCOPE_EXCEEDED")
    return query_sha256


def _is_valid_window_count(count: Any, maximum: int | None) -> bool:
    if type(count) is not int or count <= 0:
        return False
    return maximum is None or count <= maximum


class PilotRunBudget:
    """One in-memory, authority-bound budget shared by startup and retrieval."""

    __slots__ = (
        "authority_id", "authority_sha256", "limits", "query_sha256", "allow_open_queries",
        "started_monotonic_ns", "_allowed_sources", "_assets", "_windows", "_queries",
        "_refusals", "_refusal_reasons", "_terminal_reason", "_lock", "_operation_lock", "_seal",
    )
    _SEAL = object()

    def __init__(
        self,
        authority_id: str,
        authority_sha256: str,
        limits: Mapping[str, Any],
        query_sha256: str | None,
        source_sha256s: tuple[str, ...],
        *,
        allow_open_queries: bool = False,
        _seal: Any = None,
    ) -> None:
        if _seal is not self._SEAL:
            raise TypeError("PilotRunBudget is authority-issued")
        bound_query_sha256 = _resolve_bound_query_sha256(query_sha256, allow_open_queries)
        self._initialize_slots({
            "authority_id": authority_id,
            "authority_sha256": authority_sha256,
            "limits": MappingProxyType(dict(limits)),
            "query_sha256": bound_query_sha256,
            "allow_open_queries": allow_open_queries,
            "started_monotonic_ns": time.monotonic_ns(),
            "_allowed_sources": frozenset(source_sha256s),
            "_assets": None,
            "_windows": 0,
            "_queries": 0,
            "_refusals": 0,
            "_refusal_reasons": [],
            "_terminal_reason": None,
            "_lock": threading.Lock(),
            "_operation_lock": threading.Lock(),
            "_seal": self._SEAL,
        })

    def _initialize_slots(self, initial: Mapping[str, Any]) -> None:
        for slot_name, slot_value in initial.items():
            object.__setattr__(self, slot_name, slot_value)

    def __setattr__(self, _name: str, _value: Any) -> None:
        raise AttributeError("PilotRunBudget is immutable outside its accounting methods")

    def _elapsed_ns(self) -> int:
        return max(0, time.monotonic_ns() - self.started_monotonic_ns)

    def _stop_if_expired(self) -> bool:
        if self._terminal_reason is not None:
            return True
        if self._elapsed_ns() >= self.limits["max_runtime_seconds"] * 1_000_000_000:
            object.__setattr__(self, "_terminal_reason", "MAX_RUNTIME_SECONDS_EXCEEDED")
            return True
        return False

    def _append_refusal_locked(self, code: str) -> None:
        object.__setattr__(self, "_refusals", self._refusals + 1)
        if len(self._refusal_reasons) < _MAX_REFUSAL_REASONS:
            self._refusal_reasons.append(code)

    def _fail_with_refusal_locked(self, code: str) -> None:
        self._append_refusal_locked(code)
        raise ValueError(code)

    def _raise_if_terminal_locked(self) -> None:
        if self._stop_if_expired():
            self._append_refusal_locked(self._terminal_reason or "RUN_BUDGET_TERMINAL")
            raise ValueError(f"PILOT_RUN_BUDGET_TERMINAL:{self._terminal_reason}")

    def _asset_pair_allowed(self, pair: tuple[str, str]) -> bool:
        source, revision = pair
        return source in self._allowed_sources and bool(revision)

    def _canonical_assets_within_scope(self, canonical: tuple[tuple[str, str], ...]) -> bool:
        if not canonical or len(canonical) > self.limits["max_assets"]:
            return False
        if not all(self._asset_pair_allowed(pair) for pair in canonical):
            return False
        return {source for source, _ in canonical} == self._allowed_sources

    def _bind_assets_locked(self, canonical: tuple[tuple[str, str], ...]) -> None:
        self._raise_if_terminal_locked()
        if not self._canonical_assets_within_scope(canonical):
            self._fail_with_refusal_locked("PILOT_RUN_BUDGET_ASSET_SCOPE_EXCEEDED")
        if self._assets is not None and self._assets != canonical:
            self._fail_with_refusal_locked("PILOT_RUN_BUDGET_ASSETS_ALREADY_BOUND")
        object.__setattr__(self, "_assets", canonical)

    def _query_digest_matches_scope(self, query_sha256: str) -> bool:
        if self.allow_open_queries:
            return _is_sha256_hex(query_sha256)
        return query_sha256 == self.query_sha256

    def _reserve_query_locked(self, query_sha256: str) -> None:
        self._raise_if_terminal_locked()
        if self._assets is None:
            self._fail_with_refusal_locked("PILOT_RUN_BUDGET_ASSETS_NOT_BOUND")
        if not self._query_digest_matches_scope(query_sha256):
            self._fail_with_refusal_locked("PILOT_RUN_BUDGET_QUERY_SCOPE_EXCEEDED")
        if self._queries >= self.limits["max_queries"]:
            object.__setattr__(self, "_terminal_reason", "MAX_QUERIES_EXCEEDED")
            self._fail_with_refusal_locked("PILOT_RUN_BUDGET_QUERY_LIMIT_EXCEEDED")
        object.__setattr__(self, "_queries", self._queries + 1)

    def _bind_windows_locked(self, count: int) -> None:
        self._raise_if_terminal_locked()
        if not _is_valid_window_count(count, self.limits.get("max_windows")):
            self._fail_with_refusal_locked("PILOT_RUN_BUDGET_WINDOW_SCOPE_EXCEEDED")
        if self._windows != 0:
            self._fail_with_refusal_locked("PILOT_RUN_BUDGET_BUILD_ALREADY_RESERVED")
        object.__setattr__(self, "_windows", count)

    def _latch_query_ceiling_locked(self) -> None:
        if self._terminal_reason is None and self._queries >= self.limits["max_queries"]:
            object.__setattr__(self, "_terminal_reason", "MAX_QUERIES_EXCEEDED")

    def _abort_query_locked(self) -> None:
        was_terminal = self._terminal_reason is not None
        if self._stop_if_expired() and not was_terminal:
            self._append_refusal_locked("MAX_RUNTIME_SECONDS_EXCEEDED")
        self._latch_query_ceiling_locked()

    def record_refusal(self, reason: str) -> None:
        """Record a bounded reason code without capturing query text or paths."""
        code = _normalize_refusal_code(reason, "UNCLASSIFIED_REFUSAL")[:_MAX_REASON_LENGTH]
        with self._lock:
            self._append_refusal_locked(code)

    def terminate(self, reason: str) -> None:
        """Latch revocation/change refusals for the rest of this in-process run."""
        code = _normalize_refusal_code(reason, "AUTHORITY_INVALID")[:_MAX_REASON_LENGTH]
        with self._lock:
            if self._terminal_reason is None:
                object.__setattr__(self, "_terminal_reason", code)
            self._append_refusal_locked(code)

    def check_runtime(self, stage: str) -> None:
        del stage
        with self._lock:
            self._raise_if_terminal_locked()

    def bind_assets(self, asset_ids: tuple[tuple[str, str], ...]) -> None:
        """Bind complete canonical (source digest, source revision) identities once."""
        canonical = tuple(sorted(set(asset_ids)))
        with self._lock:
            self._bind_assets_locked(canonical)

    def reserve_query(self, query_sha256: str) -> None:
        """Atomically consume a query unit before any query encoding begins."""
        self._operation_lock.acquire()
        try:
            with self._lock:
                self._reserve_query_locked(query_sha256)
        except BaseException:
            self._operation_lock.release()
            raise

    def bind_windows(self, count: int) -> None:
        """Account for the complete signed window workload once per run."""
        with self._lock:
            self._bind_windows_locked(count)

    def finish_query(self) -> None:
        """Complete a successful reserved query or fail terminally on deadline."""
        try:
            with self._lock:
                self._raise_if_terminal_locked()
                self._latch_query_ceiling_locked()
        finally:
            self._operation_lock.release()

    def abort_query(self) -> None:
        """Retain a failed reservation and release exclusive run ownership."""
        try:
            with self._lock:
                self._abort_query_locked()
        finally:
            self._operation_lock.release()

    def snapshot(self) -> PilotBudgetSnapshot:
        with self._lock:
            self._stop_if_expired()
            return PilotBudgetSnapshot(
                authority_id=self.authority_id,
                authority_sha256=self.authority_sha256,
                limits=MappingProxyType(dict(self.limits)),
                query_invocations=self._queries,
                asset_count=len(self._assets or ()),
                window_count=self._windows,
                elapsed_seconds=self._elapsed_ns() / 1_000_000_000,
                refusal_count=self._refusals,
                refusal_reasons=tuple(self._refusal_reasons),
                terminal=self._terminal_reason is not None,
                stop_reason=self._terminal_reason,
            )


PilotRunBudget.__module__ = _FACADE_MODULE


@dataclass(frozen=True)
class BudgetRegistrationSpec:
    run_key: str
    authority_id: str
    authority_digest: str
    limits: Mapping[str, Any]
    query_sha256: str
    source_sha256s: tuple[str, ...]
    mismatch_message: str


def _matches_existing_budget(budget: PilotRunBudget, spec: BudgetRegistrationSpec) -> bool:
    if budget.authority_id != spec.authority_id or budget.authority_sha256 != spec.authority_digest:
        return False
    if budget.allow_open_queries is not False or dict(budget.limits) != spec.limits:
        return False
    if budget._allowed_sources != frozenset(spec.source_sha256s):
        return False
    return budget.query_sha256 == spec.query_sha256


def _resolve_or_create_budget_locked(
    budgets: dict[str, PilotRunBudget],
    budget_cls: Any,
    spec: BudgetRegistrationSpec,
) -> PilotRunBudget:
    existing = budgets.get(spec.run_key)
    if existing is None:
        created = budget_cls(
            spec.authority_id,
            spec.authority_digest,
            spec.limits,
            spec.query_sha256,
            spec.source_sha256s,
            _seal=budget_cls._SEAL,
        )
        budgets[spec.run_key] = created
        return created
    if not _matches_existing_budget(existing, spec):
        raise PilotAuthorityError(spec.mismatch_message)
    return existing


def get_or_register_run_budget(spec: BudgetRegistrationSpec) -> PilotRunBudget:
    budgets = _facade_attr("_RUN_BUDGETS", _RUN_BUDGETS)
    lock = _facade_attr("_RUN_BUDGETS_LOCK", _RUN_BUDGETS_LOCK)
    budget_cls = _facade_attr("PilotRunBudget", PilotRunBudget)
    with lock:
        return _resolve_or_create_budget_locked(budgets, budget_cls, spec)
