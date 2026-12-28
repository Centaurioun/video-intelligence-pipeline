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
import os
from pathlib import Path
import secrets
import stat
import tempfile
from typing import Callable, Mapping, Sequence, Any

from .semantic_index import (
    ImageEmbedder,
    PersistentLocalSemanticIndexEngine,
    SemanticIndexEngine,
    SemanticSpace,
    VerifiedSourceSnapshot,
    ensure_verified_snapshot_engine,
)
from ._snapshot_staging import (
    cleanup_staged_snapshot,
    stage_verified_source_snapshot,
)
from .source_adapter import (
    MultiSourceManifest,
    SourceManifestEntry,
    _MULTI_SOURCE_SCHEMA,
    _MULTI_SOURCE_SCHEMA_V1_1,
    _canonical_manifest_bytes,
    _macos_system_root_parts,
    _manifest_body,
    _read_regular_file_bytes,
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

_MANIFEST_BINDING = ".vip_fvs_multi_source_binding.json"
_MANIFEST_BINDING_SCHEMA = "vip_fvs.multi_source_index_binding.v1"


@dataclass(frozen=True)
class _ValidatedRecoveryContext:
    index_root: Path
    previous_manifest: Any
    current_manifest: Any
    generation_id: str
    space_id: str
    allow_unbound_initial_generation: bool = False


_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)


def _assert_optional_regular_nofollow(path: Path) -> None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    except OSError as exc:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")


def _assert_optional_dir_nofollow(path: Path) -> None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    except OSError as exc:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")


def _existing_directory_component(fd: int, part: str) -> bool:
    try:
        info = os.lstat(part, dir_fd=fd)
    except FileNotFoundError:
        return False
    except OSError as exc:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    return True


def _check_sandbox_directory(parts: tuple[str, ...], dir_flags: int, exc: OSError) -> None:
    import errno
    import sys
    from ._sandbox_fs import open_directory_sandbox_fallback_darwin

    if sys.platform == "darwin" and exc.errno in (errno.EPERM, errno.EACCES):
        try:
            fb_fd, _ = open_directory_sandbox_fallback_darwin(
                parts, flags=dir_flags, allow_missing_suffix=True
            )
        except OSError as fb_exc:
            raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from fb_exc
        os.close(fb_fd)
    else:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc


def _check_directory_chain(parts: tuple[str, ...]) -> None:
    dir_flags = os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC
    fd = -1
    try:
        fd = os.open(os.sep, dir_flags)
        for part in parts[1:]:
            if not _existing_directory_component(fd, part):
                break
            child = os.open(part, dir_flags, dir_fd=fd)
            os.close(fd)
            fd = child
    except OSError as exc:
        if fd >= 0:
            os.close(fd)
            fd = -1
        _check_sandbox_directory(parts, dir_flags, exc)
    finally:
        if fd >= 0:
            os.close(fd)


def _validate_index_root_nofollow(index_root: str | Path) -> None:
    raw_text = os.fspath(index_root)
    if "\x00" in raw_text:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    root = Path(raw_text)
    if ".." in root.parts or root.name in {"", ".", ".."}:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    abs_root = Path(os.path.normpath((Path.cwd() / root) if not root.is_absolute() else root))
    parts = _macos_system_root_parts(abs_root)
    _check_directory_chain(parts)
    _assert_optional_dir_nofollow(root)
    _assert_optional_regular_nofollow(root / _MANIFEST_BINDING)
    generations_dir = root / "generations"
    _assert_optional_dir_nofollow(generations_dir)
    _assert_optional_regular_nofollow(generations_dir / ".creation.lock")


def _validate_generation_tree_nofollow(index_root: str | Path, generation_id: str) -> None:
    _validate_index_root_nofollow(index_root)
    root = Path(index_root)
    gen_root = root / "generations" / generation_id
    _assert_optional_dir_nofollow(gen_root)
    try:
        gen_info = gen_root.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISDIR(gen_info.st_mode):
        for name in (
            "manifest.json",
            "index.sqlite",
            "index.sqlite-wal",
            "index.sqlite-shm",
            "vectors.f32",
            "writer.lock",
        ):
            _assert_optional_regular_nofollow(gen_root / name)
        for dirname in ("thumbs", "staging"):
            _assert_optional_dir_nofollow(gen_root / dirname)


def _manifest_binding(manifest: MultiSourceManifest, generation_id: str | None = None,
                      space_id: str | None = None) -> dict[str, str] | None:
    digest = manifest.manifest_digest
    if (not isinstance(digest, str) or len(digest) != 64
            or any(char not in "0123456789abcdef" for char in digest)):
        raise ValueError("MULTI_SOURCE_MANIFEST_DIGEST_INVALID")
    if generation_id is None or space_id is None:
        return None
    return {
        "schema_version": _MANIFEST_BINDING_SCHEMA,
        "manifest_digest": manifest.manifest_digest,
        "generation_id": generation_id,
        "space_id": space_id,
    }


def _validated_binding(binding: Any) -> dict[str, str]:
    fields = ("manifest_digest", "generation_id", "space_id")
    if not isinstance(binding, dict) or set(binding) != {"schema_version", *fields}:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    if binding["schema_version"] != _MANIFEST_BINDING_SCHEMA:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    for key in fields:
        if not isinstance(binding[key], str) or not binding[key]:
            raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    return binding


def _decode_manifest_binding(raw: bytes) -> dict[str, str]:
    try:
        binding = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc
    return _validated_binding(binding)


def _read_manifest_binding(index_root: str | Path) -> dict[str, str] | None:
    root = Path(index_root)
    try:
        root_info = root.lstat()
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc
    if stat.S_ISLNK(root_info.st_mode) or not stat.S_ISDIR(root_info.st_mode):
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")

    path = root / _MANIFEST_BINDING
    try:
        raw = _read_regular_file_bytes(path, code_prefix="BINDING")
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc
    return _decode_manifest_binding(raw)


def _check_missing_recovery_binding(index_root: str | Path, context: _ValidatedRecoveryContext) -> None:
    generations = Path(index_root) / "generations"
    has_published_generation = generations.is_dir() and any(
        (item / "manifest.json").is_file() for item in generations.iterdir()
    )
    if not has_published_generation:
        return
    if context.allow_unbound_initial_generation:
        if not context.previous_manifest.entries:
            return
        if context.previous_manifest.manifest_digest == context.current_manifest.manifest_digest:
            return
    raise ValueError("MULTI_SOURCE_INDEX_BINDING_MISSING")


def _require_recovery_membership(manifest: MultiSourceManifest, context: _ValidatedRecoveryContext) -> None:
    for entry in manifest.entries:
        if entry not in context.current_manifest.entries and entry not in context.previous_manifest.entries:
            raise ValueError("MULTI_SOURCE_RECOVERY_CONTEXT_INVALID")


def _check_recovery_binding(index_root, manifest, identity, context) -> None:
    expected = (context.index_root.absolute(), context.generation_id, context.space_id)
    if (Path(index_root).absolute(), *identity) != expected:
        raise ValueError("MULTI_SOURCE_RECOVERY_CONTEXT_INVALID")
    _require_recovery_membership(manifest, context)
    existing = _read_manifest_binding(index_root)
    expected_previous = _manifest_binding(
        context.previous_manifest, context.generation_id, context.space_id,
    )
    if existing is None:
        return _check_missing_recovery_binding(index_root, context)
    if existing != expected_previous:
        raise ValueError("MULTI_SOURCE_MANIFEST_IDENTITY_MISMATCH")
    return


def _reject_unbound_generation(index_root: str | Path) -> None:
    generations = Path(index_root) / "generations"
    try:
        gen_info = generations.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISLNK(gen_info.st_mode):
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    if stat.S_ISDIR(gen_info.st_mode) and any((item / "manifest.json").is_file() for item in generations.iterdir()):
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_MISSING")
    return  # Injected query seams may not use an on-disk persistent generation.


def _check_manifest_binding(index_root: str | Path, manifest: MultiSourceManifest,
                            generation_id: str | None = None,
                            space_id: str | None = None,
                            recovery_context: _ValidatedRecoveryContext | None = None) -> None:
    if recovery_context is not None:
        return _check_recovery_binding(index_root, manifest, (generation_id, space_id), recovery_context)

    existing = _read_manifest_binding(index_root)
    if existing is None:
        return _reject_unbound_generation(index_root)
    expected = _manifest_binding(manifest, generation_id, space_id)
    if (existing["manifest_digest"] != manifest.manifest_digest
            or (expected is not None and existing != expected)):
        raise ValueError("MULTI_SOURCE_MANIFEST_IDENTITY_MISMATCH")


def _create_binding_temp(parent_fd: int) -> tuple[int, str]:
    for _ in range(10):
        candidate_tmp = f".vip-fvs-binding-{secrets.token_hex(12)}.tmp"
        try:
            descriptor = os.open(
                candidate_tmp,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                0o600,
                dir_fd=parent_fd,
            )
            return descriptor, candidate_tmp
        except FileExistsError:
            continue
    raise FileExistsError("MULTI_SOURCE_BINDING_TEMP_EXHAUSTED")


def _persist_manifest_binding(index_root: str | Path, binding: dict[str, str]) -> None:
    _validate_index_root_nofollow(index_root)
    root = Path(index_root)
    try:
        info = root.lstat()
    except FileNotFoundError:
        root.mkdir(parents=True, exist_ok=True)
        info = root.lstat()
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    destination = root / _MANIFEST_BINDING
    try:
        dst_info = destination.lstat()
    except FileNotFoundError:
        dst_info = None
    if dst_info is not None and (
        stat.S_ISLNK(dst_info.st_mode) or not stat.S_ISREG(dst_info.st_mode) or dst_info.st_nlink != 1
    ):
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    payload = json.dumps(binding, sort_keys=True, separators=(",", ":")).encode("utf-8")
    resolved_root = root.resolve(strict=True)
    parent_fd = os.open(
        os.fspath(resolved_root),
        os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
    )
    tmp_name = ""
    try:
        descriptor, tmp_name = _create_binding_temp(parent_fd)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp_name, _MANIFEST_BINDING, src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
        tmp_name = ""
        os.fsync(parent_fd)
    finally:
        if tmp_name:
            try:
                os.unlink(tmp_name, dir_fd=parent_fd)
            except FileNotFoundError:
                pass
        os.close(parent_fd)


def _bind_completed_manifest(
    manifest: MultiSourceManifest, index_root: str | Path, generation_id: str, space_id: str,
) -> None:
    binding = _manifest_binding(manifest, generation_id, space_id)
    assert binding is not None
    _persist_manifest_binding(index_root, binding)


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


@dataclass(frozen=True)
class _IndexRunContext:
    index_root: Path
    spec: object
    image_embedder: ImageEmbedder
    engine: SemanticIndexEngine


def _staging_failure_result(
    entry: SourceManifestEntry,
    exc: Exception,
    *,
    opted_in: bool,
) -> MultiSourceEntryResult:
    if isinstance(exc, ValueError):
        code = str(exc)
        if code == "SOURCE_DIGEST_MISMATCH":
            return _entry_result(entry, "REFUSED", error="SOURCE_DIGEST_MISMATCH")
        if opted_in:
            return _entry_result(entry, "FAILED", error=f"INDEX_FAILED:{type(exc).__name__}:{exc}")
        if code in {"SOURCE_SYMLINK_REFUSED", "SOURCE_HARDLINK_REFUSED", "SOURCE_UNREADABLE"}:
            return _entry_result(entry, "FAILED", error="SOURCE_NOT_REGULAR_FILE")
        return _entry_result(entry, "FAILED", error=f"SOURCE_UNREADABLE:{code}")
    if opted_in:
        return _entry_result(entry, "FAILED", error=f"INDEX_FAILED:{type(exc).__name__}:{exc}")
    return _entry_result(entry, "FAILED", error=f"SOURCE_UNREADABLE:{type(exc).__name__}")


def _invoke_index_source(
    ctx: _IndexRunContext,
    path: Path,
    entry: SourceManifestEntry,
    snapshot: VerifiedSourceSnapshot,
) -> Any:
    if isinstance(ctx.engine, PersistentLocalSemanticIndexEngine):
        try:
            params = inspect.signature(ctx.engine.index_source).parameters
        except (TypeError, ValueError):
            params = {}
        if "expected_source_sha256" in params and "expected_stream_index" in params:
            return ctx.engine.index_source(
                path, ctx.index_root, ctx.spec, ctx.image_embedder,
                expected_source_sha256=entry.source_sha256,
                expected_stream_index=entry.selected_stream_index,
                verified_snapshot=snapshot,
            )
    return ctx.engine.index_source(
        path, ctx.index_root, ctx.spec, ctx.image_embedder,
        verified_snapshot=snapshot,
    )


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


def _index_verified_entry(
    entry: SourceManifestEntry,
    ctx: _IndexRunContext,
    *,
    opted_in: bool,
) -> MultiSourceEntryResult:
    path = Path(entry.source_path)
    try:
        snapshot = stage_verified_source_snapshot(path, expected_sha256=entry.source_sha256)
    except (ValueError, OSError) as exc:
        return _staging_failure_result(entry, exc, opted_in=opted_in)

    try:
        summary = _invoke_index_source(ctx, path, entry, snapshot)
        return _checked_entry_result(entry, _summary_entry(summary), batch=opted_in)
    except Exception as exc:  # noqa: BLE001 - isolate independent source errors
        return _entry_result(entry, "FAILED", error=f"INDEX_FAILED:{type(exc).__name__}:{exc}")
    finally:
        cleanup_staged_snapshot(snapshot)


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


def _validate_binding_request(index_root: Path, manifest: MultiSourceManifest, _defer_manifest_binding: bool, _recovery_context: _ValidatedRecoveryContext | None) -> None:
    _validate_index_root_nofollow(index_root)
    if _defer_manifest_binding and _recovery_context is None:
        raise ValueError("MULTI_SOURCE_RECOVERY_CONTEXT_REQUIRED")
    if not _defer_manifest_binding and _recovery_context is not None:
        raise ValueError("MULTI_SOURCE_RECOVERY_CONTEXT_UNEXPECTED")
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
) -> MultiSourceIndexResult:
    """Index exactly the authorized, digest-current files in ``manifest``.

    ``authorize_source`` is mandatory and is called before inspecting or reading
    each source path. A false decision records a refusal row and proceeds to the
    next independent manifest entry. Manifest membership never grants source-use
    authorization.
    """
    _validate_index_contract(manifest, authorize_source, engine)
    _validate_binding_request(index_root, manifest, _defer_manifest_binding, _recovery_context)
    opted_in = synthetic_attestations is not None or synthetic_authorizations is not None
    if opted_in:
        _preflight_batch(
            manifest.entries, attestations=synthetic_attestations,
            authorizations=synthetic_authorizations, operation="multi-source-index",
            output_root=Path(index_root), manifest_digest=manifest.manifest_digest,
            schema_version=manifest.schema_version,
        )
        _preflight_source_bytes(manifest.entries, authorize_source)

    ensure_verified_snapshot_engine(engine)

    spec = engine.build_generation_spec(semantic_space)
    if opted_in:
        # Generation setup is caller controlled. Recheck the complete batch
        # after it returns so a source change during setup cannot reach the
        # first index write or leave a partially indexed generation.
        _preflight_source_bytes(manifest.entries, authorize_source)
    generation_id, space_id = _generation_identity(spec, index_root)
    run_ctx = _IndexRunContext(
        index_root=Path(index_root),
        spec=spec,
        image_embedder=image_embedder,
        engine=engine,
    )
    results: list[MultiSourceEntryResult] = []
    for entry in manifest.entries:
        if opted_in:
            # Authorization and digest checks were completed for the whole batch.
            results.append(_index_verified_entry(entry, run_ctx, opted_in=True))
            continue
        try:
            authorized = authorize_source(entry)
        except Exception as exc:  # noqa: BLE001 - this source must fail closed
            results.append(_entry_result(
                entry, "FAILED", error=f"AUTHORIZATION_CHECK_FAILED:{type(exc).__name__}"
            ))
            continue
        if authorized is not True:
            results.append(_entry_result(entry, "REFUSED", error="SOURCE_USE_NOT_AUTHORIZED"))
            continue
        results.append(_index_verified_entry(entry, run_ctx, opted_in=False))

    result = MultiSourceIndexResult(
        manifest_digest=manifest.manifest_digest,
        generation_id=generation_id,
        space_id=space_id,
        results=tuple(results),
    )
    if not _defer_manifest_binding and _all_sources_complete(result):
        _bind_completed_manifest(manifest, index_root, generation_id, space_id)
    return result


__all__ = [
    "MultiSourceEntryResult",
    "MultiSourceIndexResult",
    "SourceUseAuthorizer",
    "VerifiedSourceSnapshot",
    "index_multi_source_manifest",
]
