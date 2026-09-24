"""Read-only Root-C observation adapters (Task 5).

The observer answers one question only: *what does the persisted Root-C state
say right now?*  Every function here is a reader.  Nothing in this module opens
a writable database, creates a generation, appends a vector segment, publishes a
thumbnail, repairs a vector tail, writes a manifest, or runs the multi-source
coordinator.  The mutating subject (``vip_fvs.coordinator.run_multi_source``)
is exercised by the tests and only ever asked to work inside ``tmp_path``.

Two distinct classes are named ``GenerationSpec`` in this repository.  The one
this module accepts is ``persistent_local_index.model_space.GenerationSpec``
(imported below as ``RootCGenerationSpec``); ``gate2.contracts.GenerationSpec``
is a different type and is never accepted in that position.

Anything the three permitted Root-C seams cannot express is reported as
``NOT_OBSERVED`` with a reason -- an availability/status condition, never a zero
measurement and never an evidence class.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from persistent_local_index.model_space import (
    GenerationSpec as RootCGenerationSpec,
)
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.search import (
    SearchHit,
    open_generation_for_query,
    query_generation,
)
from persistent_local_index.storage import read_committed_counts

#: Read-only observation scope marker for synthetic local fixtures.
SYNTHETIC_LOCAL = "SYNTHETIC_LOCAL"

#: Availability/status sentinel.  Never a measurement and never an evidence class.
NOT_OBSERVED = "NOT_OBSERVED"

#: Dispositions the coordinator can assign to a successfully handled source.
COMPLETED_DISPOSITIONS: tuple[str, ...] = (
    "INDEXED",
    "SKIPPED_UNCHANGED",
    "REUSED_DUPLICATE",
)

#: Only these paths may be created or changed by this task.
ALLOWED_WRITE_PATHS: tuple[str, ...] = (
    "src/gate2/rootc_observe.py",
    "tests/gate2/rootc_fixtures.py",
    "tests/gate2/conftest.py",
    "tests/gate2/integration/test_rootc_observe.py",
    "tests/gate2/adversarial/test_write_boundary.py",
)

#: Root-C / shared canonical paths that no observation lane may write.
FORBIDDEN_WRITE_PREFIXES: tuple[str, ...] = (
    "src/vip_fvs/",
    "experiments/persistent_local_index/",
    "src/gate2/contracts.py",
    "src/gate2/preregistration.py",
    "src/gate2/measurement.py",
    "src/gate2/workload.py",
    "tests/vip_fvs/",
    "schemas/",
)

_DEFAULT_QUERY = "synthetic observation query"


@dataclass(frozen=True)
class RootCObservation:
    """Typed, read-only view of one Root-C generation.

    ``committed_rows``/``committed_bytes`` are the SQLite-authoritative counts
    (``storage.read_committed_counts``).  A missing generation is reported as
    ``committed_rows is None`` plus ``NOT_OBSERVED`` in ``not_observed`` -- never
    as zero.
    """

    generation_id: str | None = None
    committed_rows: int | None = None
    committed_bytes: int | None = None
    query_result: Mapping[str, tuple[SearchHit, ...]] | None = None
    hits: tuple[SearchHit, ...] = ()
    scope: str = SYNTHETIC_LOCAL
    not_observed: Mapping[str, str] | None = None

    @property
    def committed_row_count(self) -> int | None:
        return self.committed_rows


@dataclass(frozen=True)
class MultiSourceSourceObservation:
    """Read-only view of one source outcome inside a multi-source attempt."""

    revision_id: str
    content_id: str | None = None
    disposition: str | None = None
    error: str | None = None
    source_sha256: str | None = None
    generation_id: str | None = None
    space_id: str | None = None
    invocation_ref: str | None = None
    completed: bool | None = None


@dataclass(frozen=True)
class MultiSourceObservation:
    """Typed, read-only view of one multi-source attempt outcome.

    ``attempts`` counts, per revision, how many times an outcome for that
    revision is present in the observed state (a repeated run is visible as an
    increment; a failed revision stays at 1 until it succeeds).
    ``attempt_log`` records the invocation ref of each observed attempt per
    revision, in observation order, so retry lineage is explicit instead of
    inferred from hidden cross-call state.
    ``retry_of`` maps a revision to the earlier invocation refs recorded for it
    in the observed state (empty when the attempt is the first for that
    revision).  ``not_observed`` maps a revision to the reason its state is
    unavailable.
    """

    generation_id: str | None = None
    space_id: str | None = None
    invocation_ref: str | None = None
    complete: bool | None = None
    sources: tuple[MultiSourceSourceObservation, ...] = ()
    hits: tuple[Any, ...] = ()
    attempts: Mapping[str, int] | None = None
    attempt_log: Mapping[str, tuple[str, ...]] | None = None
    retry_of: Mapping[str, tuple[str, ...]] | None = None
    not_observed: Mapping[str, str] | None = None


def _connect_readonly(index_root: Path, live_spec: RootCGenerationSpec) -> tuple[sqlite3.Connection, Path]:
    """Open the generation database read-only; never creates or migrates it.

    The path layout mirrors ``storage.generation_paths``/``search``.  No
    ``connect_db`` writer mode is used here: the observer must not be able to
    run the schema script or add a column.
    """
    database = (
        Path(index_root) / "generations" / live_spec.generation_id / "index.sqlite"
    )
    if not database.is_file():
        raise FileNotFoundError(f"NOT_OBSERVED:INDEX_MISSING:{database}")
    uri = f"file:{database}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn, database


def _embedder_for(live_spec: RootCGenerationSpec) -> Callable[[Sequence[str]], Any]:
    """Derive the text embedder from the live semantic space on the spec.

    A caller may attach the checked local runtime at ``live_spec.runtime`` when
    it wants its own embedder used; otherwise the frozen fake text embedder for
    the spec's semantic space is used.  An unavailable embedder is a
    ``NOT_OBSERVED`` condition for the query, never a fabricated hit list.
    """
    runtime = getattr(live_spec, "runtime", None)
    text_embedder = getattr(runtime, "text_embedder", None)
    if callable(text_embedder):
        return text_embedder
    try:
        from vip_fvs.retrieval_adapter import fake_text_embedder
    except Exception as exc:  # pragma: no cover - defensive; fake seam is local
        raise ValueError(f"NOT_OBSERVED:TEXT_EMBEDDER_UNAVAILABLE:{exc}") from exc
    return fake_text_embedder


def observe_generation(
    index_root: Path,
    live_spec: RootCGenerationSpec,
    *,
    query_text: str = _DEFAULT_QUERY,
    top_k: int = 5,
) -> RootCObservation:
    """Observe committed rows/bytes and one exact query, without writing.

    Reads only: ``storage.read_committed_counts`` through a read-only SQLite
    handle, ``search.open_generation_for_query`` for structural validation with
    the mandatory close callback, and ``search.query_generation`` for the exact
    search.  ``storage.reconcile_vector_tail`` is a writer and is never called.
    """
    if not isinstance(live_spec, RootCGenerationSpec):
        raise TypeError(
            "ROOT_C_GENERATION_SPEC_REQUIRED:"
            f"{type(live_spec).__name__}"
        )
    index_root = Path(index_root)
    spec = live_spec

    # 1. Structural validation of the committed prefix (read-only open).
    paths, _matrix, _active_mask, close = open_generation_for_query(index_root, spec)
    try:
        conn, _database = _connect_readonly(index_root, spec)
        try:
            committed_rows, committed_bytes = read_committed_counts(conn)
        finally:
            conn.close()
    finally:
        close()

    # 2. One genuine exact search, read-only, over the committed vectors.
    text_embedder = _embedder_for(spec)
    results = query_generation(
        index_root,
        spec,
        [query_text],
        text_embedder,
        top_k=top_k,
    )
    hits = tuple(results.get(query_text, ()))

    return RootCObservation(
        generation_id=spec.generation_id,
        committed_rows=int(committed_rows),
        committed_bytes=int(committed_bytes),
        query_result=results,
        hits=hits,
        scope=SYNTHETIC_LOCAL,
        not_observed={},
    )


def _disposition_completed(disposition: Any) -> bool:
    return isinstance(disposition, str) and disposition in COMPLETED_DISPOSITIONS


def observe_multisource_result(result: Any) -> MultiSourceObservation:
    """Observe a ``MultiSourceResult`` read-only, including retry accounting.

    ``run_multi_source`` has already run (the mutating subject).  This function
    only reads the returned result object; it never re-runs, retries, or
    mutates the coordinator, the index, or a receipt.
    """
    generation_id = getattr(result, "generation_id", None)
    space_id = getattr(result, "space_id", None)
    invocation_ref = getattr(result, "invocation_ref", None)

    sources: list[MultiSourceSourceObservation] = []
    attempts: dict[str, int] = {}
    attempt_log: dict[str, list[str]] = {}
    retry_of: dict[str, list[str]] = {}
    not_observed: dict[str, str] = {}

    for outcome in getattr(result, "sources", ()) or ():
        revision_id = str(getattr(outcome, "revision_id", "") or "")
        disposition = getattr(outcome, "disposition", None)
        error = getattr(outcome, "error", None)
        completed = _disposition_completed(disposition)
        outcome_invocation = str(
            getattr(outcome, "invocation_ref", None) or invocation_ref or ""
        )

        if revision_id:
            attempts[revision_id] = attempts.get(revision_id, 0) + 1
            seen = attempt_log.setdefault(revision_id, [])
            if outcome_invocation and outcome_invocation not in seen:
                if seen:
                    # Only a real prior attempt makes this outcome a retry; a
                    # first attempt contributes no retry entry at all (absent,
                    # never present-as-empty).
                    retry_of.setdefault(revision_id, []).extend(seen)
                seen.append(outcome_invocation)
        if not completed:
            if revision_id:
                not_observed[revision_id] = str(
                    error or f"DISPOSITION:{disposition!r}"
                )
        elif revision_id in retry_of:
            # A revision that failed earlier and is handled now is no longer an
            # unavailable state, but its retry lineage is retained.
            not_observed.pop(revision_id, None)

        sources.append(
            MultiSourceSourceObservation(
                revision_id=revision_id,
                content_id=getattr(outcome, "content_id", None),
                disposition=disposition,
                error=error,
                source_sha256=getattr(outcome, "source_sha256", None),
                generation_id=getattr(outcome, "generation_id", generation_id),
                space_id=getattr(outcome, "space_id", space_id),
                invocation_ref=getattr(outcome, "invocation_ref", invocation_ref),
                completed=completed,
            )
        )

    hits = tuple(getattr(result, "hits", ()) or ())

    return MultiSourceObservation(
        generation_id=generation_id,
        space_id=space_id,
        invocation_ref=invocation_ref,
        complete=getattr(result, "complete", None),
        sources=tuple(sources),
        hits=hits,
        attempts=attempts,
        attempt_log={key: tuple(value) for key, value in attempt_log.items()},
        retry_of={key: tuple(value) for key, value in retry_of.items()},
        not_observed=not_observed,
    )


def observe_source_binding(bindings: Sequence[Any], index_root: Path) -> None:
    """Validate binding identity read-only, before any indexing could begin.

    Uses only the accepted read-only ordering/validation of
    ``vip_fvs.source_adapter.order_source_bindings``.  It never runs the
    coordinator, never opens an index for write, and never creates
    ``index_root``.
    """
    from vip_fvs.coordinator import MultiSourceRequest
    from vip_fvs.source_adapter import order_source_bindings

    if not isinstance(bindings, (tuple, list)) or not bindings:
        raise ValueError("INVALID_SOURCE_BINDINGS")
    for binding in bindings:
        for required in ("source_path", "source_sha256", "policy_decision_ref"):
            if not hasattr(binding, required):
                raise ValueError(
                    f"NOT_OBSERVED:SOURCE_BINDING_MISSING_FIELD:{required}"
                )
    order_source_bindings(tuple(bindings))
    if isinstance(index_root, MultiSourceRequest):  # pragma: no cover - guard
        raise ValueError("OBSERVE_SOURCE_BINDING_TAKES_PATH_ONLY")
    # read-only: deliberately does not create, open, or write index_root


def observation_surface() -> tuple[str, ...]:
    """Names reachable from this read-only observation module.

    The adversarial boundary test asserts this never contains a Root-C writer.
    """
    return (
        "observe_generation",
        "observe_multisource_result",
        "observe_source_binding",
        "reject_write_attempt",
        "observation_surface",
        "RootCObservation",
        "MultiSourceObservation",
        "MultiSourceSourceObservation",
        "NOT_OBSERVED",
        "SYNTHETIC_LOCAL",
    )


def reject_write_attempt(changed_paths: Sequence[str]) -> None:
    """Fail closed if any changed path leaves the observation allowlist.

    ``None`` means accepted.  ``ValueError('NO_CHANGED_PATHS')`` rejects an empty
    claim, and ``PermissionError('WRITE_BOUNDARY_VIOLATION:...')`` rejects any
    Root-C, shared-contract, or otherwise unowned path -- including an absolute
    path that resolves underneath one.
    """
    paths = tuple(str(path) for path in changed_paths)
    if not paths:
        raise ValueError("NO_CHANGED_PATHS")

    for raw in paths:
        normalized = raw.replace("\\", "/").lstrip("./")
        if normalized.startswith("/"):
            normalized = str(Path(raw).resolve()).replace("\\", "/").lstrip("/")
        if normalized in ALLOWED_WRITE_PATHS:
            continue
        if any(normalized.startswith(prefix) for prefix in FORBIDDEN_WRITE_PREFIXES):
            raise PermissionError(f"WRITE_BOUNDARY_VIOLATION:ROOT_C_PATH:{raw}")
        raise PermissionError(f"WRITE_BOUNDARY_VIOLATION:UNAUTHORIZED_PATH:{raw}")
    return None


__all__ = (
    "ALLOWED_WRITE_PATHS",
    "FORBIDDEN_WRITE_PREFIXES",
    "MultiSourceObservation",
    "MultiSourceSourceObservation",
    "NOT_OBSERVED",
    "RootCObservation",
    "SYNTHETIC_LOCAL",
    "observe_generation",
    "observe_multisource_result",
    "observe_source_binding",
    "observation_surface",
    "reject_write_attempt",
)
