"""Deterministic orchestration for an explicit multi-source manifest.

This module checks each manifest entry's use authorization and current bytes,
then delegates indexing to the stable semantic engine. It never discovers
sources or performs query, refinement, editorial, or render work.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import inspect
import json
from pathlib import Path
from typing import Callable, Mapping, Sequence, Any

from .multi_source_binding import (
    BindingCasExpectation,
    ManifestBindingTarget,
    ReconciliationBindingRequest,
    _BindingTransitionPlan,
    _MANIFEST_BINDING,
    _MANIFEST_BINDING_SCHEMA,
    _MANIFEST_BINDING_SCHEMA_V1,
    _MANIFEST_BINDING_SCHEMA_V2,
    _MANIFEST_BINDING_V1_KEYS,
    _MANIFEST_BINDING_V2_KEYS,
    _ValidatedRecoveryContext,
    _assert_optional_dir_nofollow,
    _assert_optional_regular_nofollow,
    _bind_completed_manifest,
    _binding_identity_matches,
    _binding_matches_identity,
    _check_manifest_binding,
    _commit_manifest_binding,
    _has_valid_binding_strings,
    _load_binding_dict,
    _locked_binding_transaction,
    _locked_reconciliation_transaction,
    _manifest_binding,
    _maybe_bind_completed_manifest,
    _parse_binding_payload,
    _persist_manifest_binding,
    _plan_reconciliation_transition,
    _read_manifest_binding,
    _resolve_binding_schema_epoch,
    _snapshot_binding_cas,
    _validate_binding_epoch,
    _validate_generation_tree_nofollow,
    _validate_index_root_nofollow,
    _validate_manifest_digest,
    _validate_v2_binding_for_write,
    _verify_binding_cas,
    _verify_expected_digest,
    _verify_expected_epoch,
)
from .multi_source_state_lock import CAS_UNSET as _UNSET
from .semantic_index import (
    ImageEmbedder, PersistentLocalSemanticIndexEngine, SemanticIndexEngine, SemanticSpace,
)
from .source_adapter import (
    MultiSourceManifest,
    SourceManifestEntry,
    _MULTI_SOURCE_SCHEMA,
    _MULTI_SOURCE_SCHEMA_V1_1,
    _canonical_manifest_bytes,
    _manifest_body,
    _stream_source_sha256_nofollow,
)
from .corpus_admission import (
    AdmissionBinding, SyntheticPreflightContext, check_synthetic_preflight,
    require_synthetic_preflight,
)


@dataclass(frozen=True)
class MultiSourceEntryResult:
    """Observed indexing outcome for one manifest entry."""

    revision_id: str
    source_path: Path
    source_sha256: str
    disposition: str
    row_start: int | None
    row_end: int | None
    error: str | None


@dataclass(frozen=True)
class MultiSourceIndexResult:
    """Deterministic generation identity and ordered per-entry outcomes."""

    manifest_digest: str
    generation_id: str
    space_id: str
    results: tuple[MultiSourceEntryResult, ...]


SourceUseAuthorizer = Callable[[SourceManifestEntry], bool]

def _resolve_batch_schema(entries: Sequence[SourceManifestEntry], schema_version: str | None) -> str:
    from .corpus_admission import CorpusAdmissionError

    if schema_version is None:
        return _infer_batch_schema(entries)
    if schema_version not in (_MULTI_SOURCE_SCHEMA, _MULTI_SOURCE_SCHEMA_V1_1):
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    return schema_version


def _infer_batch_schema(entries: Sequence[SourceManifestEntry]) -> str:
    from .corpus_admission import CorpusAdmissionError

    if all(entry.occurrence_id is not None and entry.occurrence_identity_state == "VERIFIED"
           for entry in entries):
        return _MULTI_SOURCE_SCHEMA_V1_1
    if all(entry.occurrence_id is None for entry in entries):
        return _MULTI_SOURCE_SCHEMA
    raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")


def _preflight_batch(
    entries: Sequence[SourceManifestEntry], *, attestations: Sequence[Mapping[str, Any]] | None,
    authorizations: Sequence[Mapping[str, Any]] | None, operation: str,
    output_root: Path, manifest_digest: str, plan_digest: str | None = None,
    schema_version: str | None = None,
) -> SyntheticPreflightContext | None:
    """Check an optional synthetic-only admission envelope before source I/O."""
    if attestations is None and authorizations is None:
        return None
    if attestations is None or authorizations is None or len(entries) != len(authorizations):
        from .corpus_admission import CorpusAdmissionError
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    if not entries or any(not isinstance(entry, SourceManifestEntry) for entry in entries):
        from .corpus_admission import CorpusAdmissionError
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    resolved_schema = _resolve_batch_schema(entries, schema_version)
    try:
        expected_manifest_digest = hashlib.sha256(
            _canonical_manifest_bytes(_manifest_body(tuple(entries), schema_version=resolved_schema))
        ).hexdigest()
    except (TypeError, ValueError, AttributeError) as exc:
        from .corpus_admission import CorpusAdmissionError
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID") from exc
    if manifest_digest != expected_manifest_digest:
        from .corpus_admission import CorpusAdmissionError
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    bindings = tuple(AdmissionBinding(
        revision_id=entry.revision_id, source_sha256=entry.source_sha256,
        authorization=authorization, locator=str(entry.source_path),
    ) for entry, authorization in zip(entries, authorizations))
    context = check_synthetic_preflight(
        attestations, bindings=bindings, operation=operation, output_root=output_root,
        plan_digest=plan_digest, manifest_digest=expected_manifest_digest,
    )
    require_synthetic_preflight(
        context, bindings=bindings, operation=operation, output_root=output_root,
        plan_digest=plan_digest, manifest_digest=expected_manifest_digest,
    )
    return context


def _preflight_source_bytes(
    entries: Sequence[SourceManifestEntry], authorize_source: SourceUseAuthorizer,
) -> None:
    """Validate every source in an opted-in batch before any engine write."""
    from .corpus_admission import CorpusAdmissionError
    for entry in entries:
        try:
            if authorize_source(entry) is not True:
                raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
        except CorpusAdmissionError:
            raise
        except Exception as exc:
            raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID") from exc
        path = entry.source_path
        try:
            if path.is_symlink() or not path.is_file() or _digest_file(path) != entry.source_sha256:
                raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
        except CorpusAdmissionError:
            raise
        except (OSError, ValueError) as exc:
            raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID") from exc


def _digest_file(path: Path) -> str:
    digest, _ = _stream_source_sha256_nofollow(path)
    return digest


def _entry_result(
    entry: SourceManifestEntry,
    disposition: str,
    *,
    row_start: int | None = None,
    row_end: int | None = None,
    error: str | None = None,
) -> MultiSourceEntryResult:
    return MultiSourceEntryResult(
        revision_id=entry.revision_id,
        source_path=entry.source_path,
        source_sha256=entry.source_sha256,
        disposition=disposition,
        row_start=row_start,
        row_end=row_end,
        error=error,
    )


def _summary_entry(summary):
    """Accept the stable engine's one-source summary and small test seams."""
    results = getattr(summary, "results", None)
    if results is not None:
        if len(results) != 1:
            raise ValueError("ENGINE_RESULT_CARDINALITY_MISMATCH")
        return results[0]
    return summary


def _invoke_index_source(
    engine: SemanticIndexEngine,
    path: Path,
    index_root: Path,
    spec: Any,
    image_embedder: ImageEmbedder,
    entry: SourceManifestEntry,
) -> Any:
    if isinstance(engine, PersistentLocalSemanticIndexEngine):
        try:
            params = inspect.signature(engine.index_source).parameters
        except (TypeError, ValueError):
            params = {}
        if "expected_source_sha256" in params and "expected_stream_index" in params:
            return engine.index_source(
                path, index_root, spec, image_embedder,
                expected_source_sha256=entry.source_sha256,
                expected_stream_index=entry.selected_stream_index,
            )
    return engine.index_source(path, index_root, spec, image_embedder)


def _source_refusal(entry: SourceManifestEntry, authorize_source: SourceUseAuthorizer) -> MultiSourceEntryResult | None:
    try:
        authorized = authorize_source(entry)
    except Exception as exc:  # noqa: BLE001 - this source must fail closed
        return _entry_result(
            entry, "FAILED", error=f"AUTHORIZATION_CHECK_FAILED:{type(exc).__name__}"
        )
    if authorized is not True:
        return _entry_result(entry, "REFUSED", error="SOURCE_USE_NOT_AUTHORIZED")

    path = entry.source_path
    try:
        actual_digest = _digest_file(path)
    except ValueError as exc:
        code = str(exc)
        if code in {"SOURCE_SYMLINK_REFUSED", "SOURCE_HARDLINK_REFUSED", "SOURCE_UNREADABLE"}:
            return _entry_result(entry, "FAILED", error="SOURCE_NOT_REGULAR_FILE")
        else:
            return _entry_result(entry, "FAILED", error=f"SOURCE_UNREADABLE:{code}")
    except OSError as exc:
        return _entry_result(
            entry, "FAILED", error=f"SOURCE_UNREADABLE:{type(exc).__name__}"
        )
    if actual_digest != entry.source_sha256:
        return _entry_result(entry, "REFUSED", error="SOURCE_DIGEST_MISMATCH")
    return None


def _checked_entry_result(entry: SourceManifestEntry, indexed: Any, *, batch: bool) -> MultiSourceEntryResult:
    disposition = getattr(indexed, "disposition", None)
    if not isinstance(disposition, str) or not disposition:
        raise ValueError("ENGINE_DISPOSITION_MISSING")
    if getattr(indexed, "source_sha256", None) != entry.source_sha256:
        if batch:
            raise ValueError("SOURCE_DIGEST_MISMATCH_AFTER_INDEX")
        return _entry_result(entry, "REFUSED", error="SOURCE_DIGEST_MISMATCH_AFTER_INDEX")
    if str(getattr(indexed, "path", str(entry.source_path))) != str(entry.source_path):
        raise ValueError("ENGINE_SOURCE_PATH_MISMATCH")
    return _entry_result(
        entry, disposition, row_start=getattr(indexed, "row_start", None),
        row_end=getattr(indexed, "row_end", None), error=getattr(indexed, "error", None),
    )


def _validate_index_contract(manifest: MultiSourceManifest, authorize_source: SourceUseAuthorizer, engine: SemanticIndexEngine) -> None:
    if not isinstance(manifest, MultiSourceManifest):
        raise TypeError("manifest must be MultiSourceManifest")
    if not callable(authorize_source):
        raise ValueError("explicit source-use authorization is required")
    if not callable(getattr(engine, "build_generation_spec", None)) or not callable(
        getattr(engine, "index_source", None)
    ):
        raise ValueError("engine must provide generation and single-source indexing")
    _manifest_binding(manifest)


def _validate_binding_request(
    index_root: Path,
    manifest: MultiSourceManifest,
    _defer_manifest_binding: bool,
    _recovery_context: _ValidatedRecoveryContext | None,
    cas: BindingCasExpectation = BindingCasExpectation(),
) -> None:
    _validate_index_root_nofollow(index_root)
    if _defer_manifest_binding and _recovery_context is None:
        raise ValueError("MULTI_SOURCE_RECOVERY_CONTEXT_REQUIRED")
    if not _defer_manifest_binding and _recovery_context is not None:
        raise ValueError("MULTI_SOURCE_RECOVERY_CONTEXT_UNEXPECTED")
    if cas.is_explicit:
        _verify_binding_cas(_read_manifest_binding(index_root), cas)
    _check_manifest_binding(
        index_root, manifest,
        generation_id=_recovery_context.generation_id if _recovery_context else None,
        space_id=_recovery_context.space_id if _recovery_context else None,
        recovery_context=_recovery_context,
    )


def _generation_identity(spec: Any, index_root: Path) -> tuple[str, str]:
    generation_id = getattr(spec, "generation_id", None)
    space_id = getattr(spec, "space_id", None)
    if not isinstance(generation_id, str) or not generation_id:
        raise ValueError("ENGINE_GENERATION_ID_MISSING")
    if not isinstance(space_id, str) or not space_id:
        raise ValueError("ENGINE_SPACE_ID_MISSING")
    _validate_generation_tree_nofollow(index_root, generation_id)
    return generation_id, space_id


def _all_sources_complete(result: MultiSourceIndexResult) -> bool:
    complete = {"INDEXED", "SKIPPED_UNCHANGED", "REUSED_DUPLICATE"}
    return bool(result.results) and all(
        item.error is None and item.disposition in complete for item in result.results
    )


def index_multi_source_manifest(
    manifest: MultiSourceManifest,
    *,
    index_root: Path,
    engine: SemanticIndexEngine,
    semantic_space: SemanticSpace,
    image_embedder: ImageEmbedder,
    authorize_source: SourceUseAuthorizer,
    synthetic_attestations: Sequence[Mapping[str, Any]] | None = None,
    synthetic_authorizations: Sequence[Mapping[str, Any]] | None = None,
    _defer_manifest_binding: bool = False,
    _recovery_context: _ValidatedRecoveryContext | None = None,
    expected_binding_epoch: Any = _UNSET,
    expected_manifest_digest: Any = _UNSET,
) -> MultiSourceIndexResult:
    """Index exactly the authorized, digest-current files in ``manifest``.

    ``authorize_source`` is mandatory and is called before inspecting or reading
    each source path. A false decision records a refusal row and proceeds to the
    next independent manifest entry. Manifest membership never grants source-use
    authorization.
    """
    _validate_index_contract(manifest, authorize_source, engine)
    cas = BindingCasExpectation(expected_binding_epoch, expected_manifest_digest)
    _validate_binding_request(index_root, manifest, _defer_manifest_binding, _recovery_context, cas)
    opted_in = synthetic_attestations is not None or synthetic_authorizations is not None
    if opted_in:
        _preflight_batch(
            manifest.entries, attestations=synthetic_attestations,
            authorizations=synthetic_authorizations, operation="multi-source-index",
            output_root=Path(index_root), manifest_digest=manifest.manifest_digest,
            schema_version=manifest.schema_version,
        )
        _preflight_source_bytes(manifest.entries, authorize_source)

    spec = engine.build_generation_spec(semantic_space)
    if opted_in:
        # Generation setup is caller controlled. Recheck the complete batch
        # after it returns so a source change during setup cannot reach the
        # first index write or leave a partially indexed generation.
        _preflight_source_bytes(manifest.entries, authorize_source)
    generation_id, space_id = _generation_identity(spec, index_root)
    with _locked_binding_transaction(
        index_root,
        cas=BindingCasExpectation(expected_binding_epoch, expected_manifest_digest),
    ) as tracked_cas:
        results: list[MultiSourceEntryResult] = []
        for entry in manifest.entries:
            if not opted_in:
                refusal = _source_refusal(entry, authorize_source)
                if refusal is not None:
                    results.append(refusal)
                    continue
            try:
                summary = _invoke_index_source(
                    engine, Path(entry.source_path) if opted_in else entry.source_path,
                    Path(index_root), spec, image_embedder, entry,
                )
                results.append(_checked_entry_result(entry, _summary_entry(summary), batch=opted_in))
            except Exception as exc:  # noqa: BLE001 - isolate independent source errors
                results.append(_entry_result(
                    entry, "FAILED", error=f"INDEX_FAILED:{type(exc).__name__}:{exc}"
                ))

        result = MultiSourceIndexResult(
            manifest_digest=manifest.manifest_digest,
            generation_id=generation_id,
            space_id=space_id,
            results=tuple(results),
        )
        if not _defer_manifest_binding and _all_sources_complete(result):
            _maybe_bind_completed_manifest(
                ManifestBindingTarget(manifest, index_root, generation_id, space_id),
                tracked_cas,
            )
        return result


__all__ = [
    "MultiSourceEntryResult",
    "MultiSourceIndexResult",
    "SourceUseAuthorizer",
    "index_multi_source_manifest",
]
