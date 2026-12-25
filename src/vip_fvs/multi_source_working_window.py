"""Working-window session helpers for multi-source v2 indexing and reconciliation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence

_CLEAN_INDEX_DISPOSITIONS = frozenset({"INDEXED", "SKIPPED_UNCHANGED", "REUSED_DUPLICATE"})
_CLEAN_RECONCILE_DISPOSITIONS = frozenset({
    "INDEXED", "SKIPPED_UNCHANGED", "REUSED_DUPLICATE",
    "UNCHANGED", "REMOVED", "ALREADY_ABSENT",
})


def supports_working_window(engine: Any, spec: Any, *, require_remove: bool = False) -> bool:
    if getattr(spec, "schema_version", 1) != 2:
        return False
    required = ("open_working_generation", "index_source_in_working_generation", "seal_working_generation")
    if require_remove:
        required = (*required, "remove_source_location_in_working_generation")
    return all(callable(getattr(engine, name, None)) for name in required)


def is_clean_index_batch(results: Sequence[Any]) -> bool:
    return bool(results) and all(
        item.error is None and item.disposition in _CLEAN_INDEX_DISPOSITIONS
        for item in results
    )


def maybe_seal_reconciliation_checkpoint(
    outcomes: Sequence[Any],
    deferred: Sequence[str],
    seal_checkpoint: Callable[[], Any] | None,
) -> str | None:
    if seal_checkpoint is None or deferred:
        return None
    if not all(item.disposition in _CLEAN_RECONCILE_DISPOSITIONS for item in outcomes):
        return None
    sealed = seal_checkpoint()
    return getattr(sealed, "receipt_sha256", sealed if isinstance(sealed, str) else None)


def _abort_if_supported(engine: Any, window: Any) -> None:
    abort_fn = getattr(engine, "abort_working_generation", None)
    if callable(abort_fn):
        abort_fn(window)


@dataclass
class MultiSourceWorkingSession:
    """Encapsulates optional v2 working-window open/index/remove/seal/abort lifecycle."""

    engine: Any
    index_root: Path
    spec: Any
    image_embedder: Any
    base_attestation_sha256: str | None
    window: Any | None = None
    owns_window: bool = False
    _finalized: bool = False

    def index_source(self, source_path: Path) -> Any:
        if self.window is not None:
            return self.engine.index_source_in_working_generation(
                source_path, self.window, self.image_embedder
            )
        return self.engine.index_source(source_path, self.index_root, self.spec, self.image_embedder)

    def remove_location(self, locator: str, fallback_remove: Callable[[Path, Any, Path], Any]) -> Any:
        if self.window is not None:
            return self.engine.remove_source_location_in_working_generation(self.window, Path(locator))
        return fallback_remove(self.index_root, self.spec, Path(locator))

    def seal_callback(self) -> Callable[[], Any] | None:
        if self.window is None:
            return None
        return self._seal_once

    def _seal_once(self) -> Any:
        self._finalized = True
        return self.engine.seal_working_generation(
            self.window,
            self.image_embedder,
            base_attestation_sha256=self.base_attestation_sha256,
        )

    def finalize_index_batch(self, results: Sequence[Any]) -> tuple[str | None, bool]:
        all_clean = is_clean_index_batch(results)
        if not self.owns_window:
            return None, all_clean
        self._finalized = True
        if not all_clean:
            _abort_if_supported(self.engine, self.window)
            return None, False
        sealed = self._seal_once()
        return getattr(sealed, "receipt_sha256", None), True

    def abort_if_unfinalized(self) -> None:
        if self.owns_window and not self._finalized:
            self._finalized = True
            _abort_if_supported(self.engine, self.window)


@dataclass(frozen=True)
class WorkingSessionRequest:
    """Parameters for opening a multi-source v2 working-window session."""

    engine: Any
    index_root: Path
    spec: Any
    image_embedder: Any
    base_attestation_sha256: str | None = None
    execution_authorization_ref: str | None = None
    existing_window: Any | None = None
    require_remove: bool = False


def open_working_session(request: WorkingSessionRequest) -> MultiSourceWorkingSession:
    session = MultiSourceWorkingSession(
        engine=request.engine, index_root=Path(request.index_root), spec=request.spec,
        image_embedder=request.image_embedder,
        base_attestation_sha256=request.base_attestation_sha256,
    )
    if not supports_working_window(request.engine, request.spec, require_remove=request.require_remove):
        return session
    if request.existing_window is not None:
        session.window = request.existing_window
        return session
    session.window = request.engine.open_working_generation(
        Path(request.index_root), request.spec, request.image_embedder,
        base_attestation_sha256=request.base_attestation_sha256,
        execution_authorization_ref=request.execution_authorization_ref,
    )
    session.owns_window = True
    return session


def run_index_in_session(
    session: MultiSourceWorkingSession,
    runner: Callable[[], Sequence[Any]],
) -> tuple[Sequence[Any], str | None, bool]:
    try:
        results = runner()
        sealed_sha, all_clean = session.finalize_index_batch(results)
        return results, sealed_sha, all_clean
    except BaseException:
        session.abort_if_unfinalized()
        raise


def run_reconcile_in_session(
    session: MultiSourceWorkingSession,
    runner: Callable[[], Any],
) -> Any:
    try:
        result = runner()
        if getattr(result, "sealed_receipt_sha256", None) is None:
            session.abort_if_unfinalized()
        return result
    except BaseException:
        session.abort_if_unfinalized()
        raise
