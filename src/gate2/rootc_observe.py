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

Ordinary observation unavailability (a generation that was never persisted, a
manifest persisted before its database, a vector file shorter than the committed
length, an unreadable database) is therefore *returned* as a reasoned
``not_observed`` entry rather than raised.  One small, explicit translation
boundary owns that classification; genuine contract mismatches stay loud and
still raise.

The write-boundary oracle at the foot of this module is no longer Task 5's
five-path allowlist.  ``ALLOWED_WRITE_PATHS`` and ``FORBIDDEN_WRITE_PREFIXES``
now express Root L's own authority (contract decision D-L-10; owner prompt
section 6), and ``classify_write_path`` is the single normalisation and
classification step that ``reject_write_attempt`` enforces.  Both constants are
private to Gate 2 and have no external consumer.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from persistent_local_index.model_space import (
    GenerationSpec as RootCGenerationSpec,
)
from persistent_local_index.model_space import (
    load_manifest,
    validate_manifest_compatibility,
)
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

#: Paths Root L may create or change, as a closed set of directory prefixes
#: (trailing ``"/"``) and exact files (no trailing slash).  Authority:
#:
#: * ``src/gate2/``, ``schemas/gate2/``, ``tests/gate2/`` -- the owner prompt
#:   section 6 exclusive write domains, granted as subtrees rather than as an
#:   enumerated file list.  That is why the five Root-L-new modules
#:   (``faults.py``, ``recovery.py``, ``decision.py``, ``artifacts.py``,
#:   ``verify.py``) are lawful even though the historical Root-F verifier
#:   allowlist enumerated only six existing modules (decision D-L-15).
#: * ``config/gate2/`` -- section 6 permits it "if justified".  It is listed so
#:   the boundary expresses the grant, but Root L decided NOT to create one
#:   (decision D-L-14: bounded parameters belong in each sealed preregistration,
#:   not in a second mutable configuration authority).  Permissible, not used.
#: * the four ``experiments/persistent_local_index`` paths -- the owner prompt's
#:   section 6 *narrow amendment* for the Root-K DEF-4 single-writer repair.
#:   That amendment is DEF-4 ONLY and confers no general ownership of Root-C.
#: * ``.orchestration/.../goals/root-l/`` -- Root L's own durable execution
#:   state (AGENTS.md 24/30; classified ``AUTHORIZED_ROOTL_STATE`` by
#:   ``.orchestration/.../goals/root-l/scope_audit.sh``).
#:
#: The historical Task-5 five-path allowlist is a subset of this domain, so
#: re-scoping widened the allowlist without revoking any earlier grant.
ALLOWED_WRITE_PATHS: tuple[str, ...] = (
    "src/gate2/",
    "schemas/gate2/",
    "tests/gate2/",
    "config/gate2/",
    "experiments/persistent_local_index/indexer.py",
    "experiments/persistent_local_index/storage.py",
    "experiments/persistent_local_index/tests/test_indexer.py",
    "experiments/persistent_local_index/tests/test_storage.py",
    ".orchestration/software-architecture-completion-20260925-v1/goals/root-l/",
)

#: Genuinely read-only surfaces: no Root-L lane may create or change one.
#:
#: Authority: the three section 6 subtree domains above plus the narrow DEF-4
#: amendment are the ONLY grants Root L holds, so everything below is refused.
#: Naming these surfaces explicitly (instead of relying solely on the
#: fail-closed default) keeps the refusal reason legible.
#:
#: * the Root-C operational surfaces -- read-only inputs whose amendment is
#:   DEF-4 only;
#: * ``src/vip_fvs/`` in full -- the consumed Root-C contract, which includes
#:   the Root-G protected surfaces ``real_source_service.py``, ``real_plan.py``
#:   and ``review_bundle.py``;
#: * ``tests/vip_fvs/`` -- the K-owned VIP-FVS tests, which the owner prompt
#:   names explicitly as read-only for Root L.  They are the falsification lanes
#:   that pin Root-K behaviour, including the DEF-4 strict-xfail pin recorded as
#:   DELTA-L-1, so Root L must never edit one to make its own work look green;
#: * ``src/gate0|gate1|gate3/`` and ``schemas/gate0/``, ``schemas/vip_fvs/`` --
#:   sibling gates, outside Root L's write domains;
#: * ``scripts/``, ``docs/`` -- shared canonical surfaces (the Root-H workspace
#:   verifier and the architecture handoff);
#: * the sibling-root orchestration state under
#:   ``.orchestration/.../goals/{root-k,root-i,root-j,root-m}/`` -- Root K's
#:   public interface digest tool lives there and must stay byte-identical.
#:
#: The historical Task-5 oracle listed a blanket ``"schemas/"`` here.  That
#: entry is deliberately GONE (decision D-L-10): it contradicted the owner's
#: explicit subtree grant of ``schemas/gate2/**``.  Only the two read-only
#: schema subtrees named above remain forbidden.
FORBIDDEN_WRITE_PREFIXES: tuple[str, ...] = (
    # Root-C operational surfaces (the DEF-4 amendment is DEF-4 ONLY)
    "experiments/persistent_local_index/search.py",
    "experiments/persistent_local_index/cli.py",
    "experiments/persistent_local_index/embedding.py",
    "experiments/persistent_local_index/local_model.py",
    "experiments/persistent_local_index/media.py",
    "experiments/persistent_local_index/model_space.py",
    "experiments/persistent_local_index/__init__.py",
    "experiments/persistent_local_index/tests/test_search.py",
    "experiments/persistent_local_index/tests/test_cli_e2e.py",
    "experiments/persistent_local_index/tests/test_source_lifecycle.py",
    "experiments/persistent_local_index/tests/test_search_materialization.py",
    "experiments/persistent_local_index/tests/test_media_pts.py",
    "experiments/persistent_local_index/tests/test_model_space.py",
    "experiments/persistent_local_index/tests/test_local_model.py",
    "experiments/persistent_local_index/tests/test_embedding.py",
    "experiments/persistent_local_index/tests/conftest.py",
    # consumed Root-C / VIP-FVS contract, Root-G protected surfaces included
    "src/vip_fvs/",
    # K-owned VIP-FVS tests (owner prompt section 6 lists these as READ-ONLY)
    "tests/vip_fvs/",
    # sibling gates
    "src/gate0/",
    "src/gate1/",
    "src/gate3/",
    "schemas/gate0/",
    "schemas/vip_fvs/",
    # shared canonical surfaces
    "scripts/",
    "docs/",
    # sibling-root orchestration state
    ".orchestration/software-architecture-completion-20260925-v1/goals/root-k/",
    ".orchestration/software-architecture-completion-20260925-v1/goals/root-i/",
    ".orchestration/software-architecture-completion-20260925-v1/goals/root-j/",
    ".orchestration/software-architecture-completion-20260925-v1/goals/root-m/",
)

_DEFAULT_QUERY = "synthetic observation query"

#: Root-C reasons that name an ordinary, unobservable state -- an absent
#: artifact or a physical state a reader cannot open -- rather than a genuine
#: contract violation.  Only these become a reasoned ``not_observed`` entry.
#:
#: Identity/consistency tokens are deliberately absent (``MANIFEST_MISMATCH``,
#: ``MANIFEST_SPACE_NOT_OBJECT``, ``MANIFEST_FIELD_MISSING``,
#: ``SEMANTIC_SPACE_MISMATCH``, ``GENERATION_MISMATCH``): a real mismatch must
#: stay loud, and ``NOT_OBSERVED`` is an availability state, not a catch-all.
_AVAILABILITY_REASONS: tuple[str, ...] = (
    "COMMITTED_BYTES_NOT_ROW_ALIGNED",
    "GENERATION_STATE_MISSING",
    "MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE",
    "MANIFEST_MISSING",
    "MANIFEST_UNREADABLE",
    "VECTOR_FILE_SHORTER_THAN_COMMITTED",
)


@dataclass(frozen=True)
class RootCObservation:
    """Typed, read-only view of one Root-C generation.

    ``committed_rows``/``committed_bytes`` are the SQLite-authoritative counts
    (``storage.read_committed_counts``).  An unobservable measurement is reported
    as ``None`` plus a reasoned entry in ``not_observed`` -- never as zero.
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


def _availability_reason(exc: Exception) -> str | None:
    """Classify a failure as observed unavailability, or ``None`` to re-raise.

    ``None`` is the honest answer for anything that is not an availability
    condition: genuine caller misuse and genuine contract mismatches keep
    propagating instead of being reported as unavailable observation state.

    Deliberately NOT classified here: ``FileNotFoundError`` (a bare missing file
    says nothing about *which* artifact is missing, so the one real call site
    classifies its own database path explicitly) and every persisted-identity
    token (``MANIFEST_MISMATCH``, ``MANIFEST_SPACE_NOT_OBJECT``,
    ``MANIFEST_FIELD_MISSING``, ``SEMANTIC_SPACE_MISMATCH``,
    ``GENERATION_MISMATCH``).
    """
    if isinstance(exc, sqlite3.DatabaseError):
        # Includes sqlite3.OperationalError: a database the reader cannot open
        # is an unobservable state, not a measurement.
        return f"INDEX_UNREADABLE:{exc}"
    if isinstance(exc, ValueError):
        if str(exc).split(":", 1)[0] in _AVAILABILITY_REASONS:
            return str(exc)
    return None


def _unavailable(
    spec: RootCGenerationSpec,
    unavailable: str,
    reason: str,
    *,
    committed_rows: int | None = None,
    committed_bytes: int | None = None,
) -> RootCObservation:
    """Availability record for one unobservable measurement.

    Absence stays absent: ``committed_rows``/``committed_bytes`` are ``None``
    unless they were genuinely observed, ``query_result`` is ``None`` and
    ``hits`` is empty.  ``NOT_OBSERVED`` itself never appears inside ``hits``,
    and no unavailable leg is ever reported as ``0``.
    """
    return RootCObservation(
        generation_id=spec.generation_id,
        committed_rows=committed_rows,
        committed_bytes=committed_bytes,
        query_result=None,
        hits=(),
        scope=SYNTHETIC_LOCAL,
        not_observed={unavailable: reason},
    )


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
        # A plain availability signal.  Translating it into a reasoned
        # ``not_observed`` entry is the caller's boundary, not an exception
        # message: an availability label must never be smuggled through a raise.
        raise FileNotFoundError(str(database))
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
    handle, ``search.open_generation_for_query`` for structural validation (via
    ``search.query_generation``) and ``search.query_generation`` for the exact
    search.  ``storage.reconcile_vector_tail`` is a writer and is never called.

    Persisted identity is validated first, in Root-C's own order, so a genuine
    manifest mismatch or a conflicting sibling space/generation still raises.
    Ordinary unavailability is then returned as a reasoned ``not_observed``
    entry: a generation that was never persisted
    (``GENERATION_NOT_PERSISTED``), a manifest persisted before its database
    (``INDEX_MISSING``), an unreadable database (``INDEX_UNREADABLE``), and a
    query leg that cannot open the committed prefix.  The counts are read before
    the query so that a query-leg failure preserves the counts that were already
    observed.  Genuine invalid caller input still raises.
    """
    if not isinstance(live_spec, RootCGenerationSpec):
        raise TypeError(
            "ROOT_C_GENERATION_SPEC_REQUIRED:"
            f"{type(live_spec).__name__}"
        )
    index_root = Path(index_root)
    spec = live_spec
    generation_root = index_root / "generations" / spec.generation_id
    manifest_path = generation_root / "manifest.json"
    database = generation_root / "index.sqlite"

    # 0. PERSISTED IDENTITY FIRST, in Root-C's own order, before any
    # availability shortcut.  Otherwise a genuine mismatch would be reported as
    # unavailable observation state instead of staying loud.
    if not manifest_path.is_file():
        # Root-C's reader rejects a conflicting sibling generation/space before
        # it reports a plain missing manifest.  Delegate that decision to
        # Root-C so a real mismatch is never masked by GENERATION_NOT_PERSISTED.
        try:
            _paths, _matrix, _active_mask, _close = open_generation_for_query(
                index_root, spec
            )
        except Exception as exc:
            if _availability_reason(exc) is None:
                raise
            return _unavailable(
                spec,
                "generation",
                f"GENERATION_NOT_PERSISTED:{manifest_path}",
            )
        # Raced with a writer that persisted the manifest after the check above;
        # release the reader's handles and continue on the persisted path.
        _close()

    manifest = load_manifest(manifest_path)
    validate_manifest_compatibility(manifest, spec)

    # 1. Availability: a manifest persisted before its database (a partial write).
    if not database.is_file():
        return _unavailable(
            spec,
            "committed_counts",
            f"INDEX_MISSING:{database}",
        )

    # 2. Committed counts are read independently of the query leg, so that a
    # later query failure preserves what has already been observed.
    try:
        conn, _database = _connect_readonly(index_root, spec)
        try:
            committed_rows, committed_bytes = read_committed_counts(conn)
        finally:
            conn.close()
    except FileNotFoundError:
        # The only FileNotFoundError on this path is _connect_readonly's own
        # database path (checked just above, so this is a removal race).
        return _unavailable(spec, "committed_counts", f"INDEX_MISSING:{database}")
    except Exception as exc:
        reason = _availability_reason(exc)
        if reason is None:
            raise
        return _unavailable(spec, "committed_counts", reason)

    committed_rows = int(committed_rows)
    committed_bytes = int(committed_bytes)

    # 2. One genuine exact search, read-only, over the committed vectors.
    try:
        text_embedder = _embedder_for(spec)
        results = query_generation(
            index_root,
            spec,
            [query_text],
            text_embedder,
            top_k=top_k,
        )
    except Exception as exc:
        reason = _availability_reason(exc)
        if reason is None:
            raise
        # Only the query leg is unavailable; the observed counts are kept.
        return _unavailable(
            spec,
            "query_result",
            reason,
            committed_rows=committed_rows,
            committed_bytes=committed_bytes,
        )

    hits = tuple(results.get(query_text, ()))
    # Computed, not hardcoded: empty exactly when every measurement above was
    # genuinely observed.
    not_observed: dict[str, str] = {}

    return RootCObservation(
        generation_id=spec.generation_id,
        committed_rows=committed_rows,
        committed_bytes=committed_bytes,
        query_result=results,
        hits=hits,
        scope=SYNTHETIC_LOCAL,
        not_observed=not_observed,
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
        "classify_write_path",
        "observation_surface",
        "RootCObservation",
        "MultiSourceObservation",
        "MultiSourceSourceObservation",
        "NOT_OBSERVED",
        "SYNTHETIC_LOCAL",
    )


#: Repository root, used to judge absolute path attempts deterministically from
#: this file's own location (``src/gate2/rootc_observe.py`` -> repository root)
#: instead of from the process CWD.
_REPO_ROOT = Path(__file__).resolve().parents[2]

#: Classification results returned by :func:`classify_write_path`.
WRITE_ALLOWED = "ALLOWED"
WRITE_FORBIDDEN = "FORBIDDEN"
WRITE_UNAUTHORIZED = "UNAUTHORIZED"


#: Returned by :func:`_normalized_path` when lexical normalization would climb
#: above the path's own start (a relative ``..`` past the beginning, or an
#: absolute ``/..``).  The sentinel deliberately matches no allowlist entry and
#: no forbidden prefix, so such an attempt falls through to the fail-closed
#: ``UNAUTHORIZED`` default instead of being silently allowed.
_ESCAPES_ROOT = "<escapes-write-root>"


def _decoded_dot_segment(segment: str) -> str:
    """Collapse percent-encoded dots for the traversal check only.

    The filesystem does not decode ``%2e``, but a write-boundary oracle must not
    let a URL-encoded dot segment smuggle ``..`` past a lexical comparison that
    a downstream consumer may perform after decoding.  Only the traversal
    classification decodes; the retained path text is unchanged.
    """
    if "%" not in segment:
        return segment
    return segment.replace("%2e", ".").replace("%2E", ".")


def _collapse_segments(text: str) -> str:
    """Lexically collapse ``.`` and ``..`` segments of a forward-slash path.

    Returns the collapsed path, or :data:`_ESCAPES_ROOT` when a ``..`` would
    climb above the path's own start.  This is a pure string operation:
    ``Path.resolve()`` is deliberately NOT used, because it consults the real
    filesystem, follows symlinks, and can depend on the process CWD -- none of
    which a lexical boundary may rely on.
    """
    absolute = text.startswith("/")
    segments: list[str] = []
    for segment in text.split("/"):
        if segment in ("", "."):
            continue
        decoded = _decoded_dot_segment(segment)
        if decoded == ".":
            continue
        if decoded == "..":
            if not segments:
                return _ESCAPES_ROOT
            segments.pop()
            continue
        segments.append(segment)
    body = "/".join(segments)
    return f"/{body}" if absolute else body


def _normalized_path(raw: str) -> str:
    """Return a repository-relative, forward-slash form of one changed path.

    Both relative and absolute inputs are normalised LEXICALLY (``.``/``..``
    collapsed, ``%2e`` decoded for the traversal check), so classification never
    depends on the process CWD, never touches the disk, and never follows a
    symlink.  A path whose ``..`` segments climb above its own start -- including
    a ``relative/allowed-prefix/../forbidden`` traversal -- normalises to
    :data:`_ESCAPES_ROOT` and is therefore classified fail-closed.  An absolute
    path is re-expressed relative to the repository root when it lies inside it,
    so an absolute attempt at a read-only surface is classified as that surface
    rather than slipping into the generic fail-closed default.
    """
    text = str(raw).replace("\\", "/")
    collapsed = _collapse_segments(text)
    if collapsed == _ESCAPES_ROOT:
        return _ESCAPES_ROOT
    if text.startswith("/"):
        resolved = Path(collapsed)
        try:
            return resolved.relative_to(_REPO_ROOT).as_posix()
        except ValueError:
            return resolved.as_posix().lstrip("/")
    return collapsed


def _is_allowed(normalized: str) -> bool:
    """Directory prefixes (trailing ``/``) cover a subtree; other entries are exact."""
    for entry in ALLOWED_WRITE_PATHS:
        if entry.endswith("/"):
            if normalized.startswith(entry):
                return True
        elif normalized == entry:
            return True
    return False


def _is_forbidden(normalized: str) -> bool:
    return any(normalized.startswith(prefix) for prefix in FORBIDDEN_WRITE_PREFIXES)


def classify_write_path(raw_path: str) -> str:
    """Classify one changed path against Root L's write boundary.

    ``ALLOWED`` -- inside an authorized Root-L domain (owner prompt section 6,
    its narrow DEF-4 amendment, or Root L's durable state domain).
    ``FORBIDDEN`` -- one of the named read-only surfaces in
    ``FORBIDDEN_WRITE_PREFIXES``.
    ``UNAUTHORIZED`` -- in neither set.  Fail-closed: a path this function
    cannot place is never silently allowed.
    """
    normalized = _normalized_path(raw_path)
    if _is_allowed(normalized):
        return WRITE_ALLOWED
    if _is_forbidden(normalized):
        return WRITE_FORBIDDEN
    return WRITE_UNAUTHORIZED


def reject_write_attempt(changed_paths: Sequence[str]) -> None:
    """Fail closed if any changed path leaves Root L's authorized write domain.

    ``None`` means accepted.  ``ValueError('NO_CHANGED_PATHS')`` rejects an
    empty claim, and ``PermissionError('WRITE_BOUNDARY_VIOLATION:...')`` rejects
    a named read-only surface (``READONLY_PATH``) or any other unowned path
    (``UNAUTHORIZED_PATH``) -- including an absolute path that resolves
    underneath one.
    """
    paths = tuple(str(path) for path in changed_paths)
    if not paths:
        raise ValueError("NO_CHANGED_PATHS")

    for raw in paths:
        classification = classify_write_path(raw)
        if classification == WRITE_ALLOWED:
            continue
        if classification == WRITE_FORBIDDEN:
            raise PermissionError(f"WRITE_BOUNDARY_VIOLATION:READONLY_PATH:{raw}")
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
    "WRITE_ALLOWED",
    "WRITE_FORBIDDEN",
    "WRITE_UNAUTHORIZED",
    "classify_write_path",
    "observe_generation",
    "observe_multisource_result",
    "observe_source_binding",
    "observation_surface",
    "reject_write_attempt",
)
