"""Deterministic orchestration for an explicit multi-source manifest.

This module checks each manifest entry's use authorization and current bytes,
then delegates indexing to the stable semantic engine. It never discovers
sources or performs query, refinement, editorial, or render work.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import secrets
import stat
import tempfile
from typing import Callable, Mapping, Sequence, Any

from .semantic_index import ImageEmbedder, SemanticIndexEngine, SemanticSpace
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


def _validate_index_root_nofollow(index_root: str | Path) -> None:
    raw_text = os.fspath(index_root)
    if "\x00" in raw_text:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    root = Path(raw_text)
    if ".." in root.parts or root.name in {"", ".", ".."}:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    abs_root = Path(os.path.normpath((Path.cwd() / root) if not root.is_absolute() else root))
    parts = _macos_system_root_parts(abs_root)
    fd = os.open(os.sep, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC)
    try:
        for part in parts[1:]:
            try:
                info = os.lstat(part, dir_fd=fd)
            except FileNotFoundError:
                break
            except OSError as exc:
                raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
                raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
            try:
                child = os.open(
                    part,
                    os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC,
                    dir_fd=fd,
                )
            except OSError as exc:
                raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc
            os.close(fd)
            fd = child
    finally:
        os.close(fd)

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
    try:
        binding = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc
    if (not isinstance(binding, dict)
            or set(binding) != {"schema_version", "manifest_digest", "generation_id", "space_id"}
            or binding.get("schema_version") != _MANIFEST_BINDING_SCHEMA
            or any(not isinstance(binding.get(key), str) or not binding[key]
                   for key in ("manifest_digest", "generation_id", "space_id"))):
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    return binding


def _check_manifest_binding(index_root: str | Path, manifest: MultiSourceManifest,
                            generation_id: str | None = None,
                            space_id: str | None = None) -> None:
    existing = _read_manifest_binding(index_root)
    if existing is None:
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
    expected = _manifest_binding(manifest, generation_id, space_id)
    if (existing["manifest_digest"] != manifest.manifest_digest
            or (expected is not None and existing != expected)):
        raise ValueError("MULTI_SOURCE_MANIFEST_IDENTITY_MISMATCH")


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
        for _ in range(10):
            candidate_tmp = f".vip-fvs-binding-{secrets.token_hex(12)}.tmp"
            try:
                descriptor = os.open(
                    candidate_tmp,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                    0o600,
                    dir_fd=parent_fd,
                )
                tmp_name = candidate_tmp
                break
            except FileExistsError:
                continue
        else:
            raise FileExistsError("MULTI_SOURCE_BINDING_TEMP_EXHAUSTED")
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
    if schema_version is None:
        if all(
            entry.occurrence_id is not None and entry.occurrence_identity_state == "VERIFIED"
            for entry in entries
        ):
            resolved_schema = _MULTI_SOURCE_SCHEMA_V1_1
        elif all(entry.occurrence_id is None for entry in entries):
            resolved_schema = _MULTI_SOURCE_SCHEMA
        else:
            from .corpus_admission import CorpusAdmissionError
            raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    elif schema_version in (_MULTI_SOURCE_SCHEMA, _MULTI_SOURCE_SCHEMA_V1_1):
        resolved_schema = schema_version
    else:
        from .corpus_admission import CorpusAdmissionError
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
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


def _summary_entries(summary, expected_count: int):
    """Extract ordered per-source results from a batch engine summary."""
    results = getattr(summary, "results", None)
    if results is None:
        if expected_count == 1:
            return (summary,)
        raise ValueError("ENGINE_RESULT_CARDINALITY_MISMATCH")
    if len(results) != expected_count:
        raise ValueError("ENGINE_RESULT_CARDINALITY_MISMATCH")
    return tuple(results)


def _validate_indexed_entry(
    entry: SourceManifestEntry,
    indexed: Any,
    *,
    opted_in: bool,
) -> MultiSourceEntryResult:
    disposition = getattr(indexed, "disposition", None)
    if not isinstance(disposition, str) or not disposition:
        raise ValueError("ENGINE_DISPOSITION_MISSING")
    observed_digest = getattr(indexed, "source_sha256", None)
    if observed_digest != entry.source_sha256:
        if opted_in:
            raise ValueError("SOURCE_DIGEST_MISMATCH_AFTER_INDEX")
        return _entry_result(
            entry,
            "REFUSED",
            error="SOURCE_DIGEST_MISMATCH_AFTER_INDEX",
        )
    source_path = getattr(indexed, "path", str(entry.source_path))
    if str(source_path) != str(entry.source_path):
        raise ValueError("ENGINE_SOURCE_PATH_MISMATCH")
    return _entry_result(
        entry,
        disposition,
        row_start=getattr(indexed, "row_start", None),
        row_end=getattr(indexed, "row_end", None),
        error=getattr(indexed, "error", None),
    )


def _engine_supports_batch(engine: SemanticIndexEngine) -> bool:
    if not callable(getattr(engine, "index_sources", None)):
        return False
    instance_dict = getattr(engine, "__dict__", None)
    if (
        isinstance(instance_dict, dict)
        and "index_source" in instance_dict
        and "index_sources" not in instance_dict
    ):
        return False
    return True


def _invoke_engine_batch(
    engine: SemanticIndexEngine,
    paths: Sequence[Path],
    index_root: Path,
    spec: Any,
    image_embedder: ImageEmbedder,
    *,
    base_attestation_sha256: str | None = None,
    execution_authorization_ref: str | None = None,
):
    batch_fn = getattr(engine, "index_sources")
    kwargs: dict[str, Any] = {}
    if base_attestation_sha256 is not None:
        kwargs["base_attestation_sha256"] = base_attestation_sha256
    if execution_authorization_ref is not None:
        kwargs["execution_authorization_ref"] = execution_authorization_ref
    return batch_fn(paths, Path(index_root), spec, image_embedder, **kwargs)


def _invoke_engine_single(
    engine: SemanticIndexEngine,
    path: Path,
    index_root: Path,
    spec: Any,
    image_embedder: ImageEmbedder,
    *,
    base_attestation_sha256: str | None = None,
    execution_authorization_ref: str | None = None,
):
    kwargs: dict[str, Any] = {}
    if base_attestation_sha256 is not None:
        kwargs["base_attestation_sha256"] = base_attestation_sha256
    if execution_authorization_ref is not None:
        kwargs["execution_authorization_ref"] = execution_authorization_ref
    return engine.index_source(path, Path(index_root), spec, image_embedder, **kwargs)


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
    base_attestation_sha256: str | None = None,
    execution_authorization_ref: str | None = None,
    _defer_manifest_binding: bool = False,
) -> MultiSourceIndexResult:
    """Index exactly the authorized, digest-current files in ``manifest``.

    ``authorize_source`` is mandatory and is called before inspecting or reading
    each source path. A false decision records a refusal row and proceeds to the
    next independent manifest entry. Manifest membership never grants source-use
    authorization.
    """
    if not isinstance(manifest, MultiSourceManifest):
        raise TypeError("manifest must be MultiSourceManifest")
    if not callable(authorize_source):
        raise ValueError("explicit source-use authorization is required")
    if not callable(getattr(engine, "build_generation_spec", None)) or not callable(
        getattr(engine, "index_source", None)
    ):
        raise ValueError("engine must provide generation and single-source indexing")
    _manifest_binding(manifest)
    _validate_index_root_nofollow(index_root)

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
    generation_id = getattr(spec, "generation_id", None)
    space_id = getattr(spec, "space_id", None)
    if not isinstance(generation_id, str) or not generation_id:
        raise ValueError("ENGINE_GENERATION_ID_MISSING")
    if not isinstance(space_id, str) or not space_id:
        raise ValueError("ENGINE_SPACE_ID_MISSING")
    _validate_generation_tree_nofollow(index_root, generation_id)

    has_batch_engine = _engine_supports_batch(engine)
    ordered_results: list[MultiSourceEntryResult | None] = [None] * len(manifest.entries)

    if opted_in:
        # Authorization and digest checks were completed for the whole batch.
        if has_batch_engine and manifest.entries:
            try:
                summary = _invoke_engine_batch(
                    engine,
                    [Path(entry.source_path) for entry in manifest.entries],
                    Path(index_root),
                    spec,
                    image_embedder,
                    base_attestation_sha256=base_attestation_sha256,
                    execution_authorization_ref=execution_authorization_ref,
                )
                indexed_entries = _summary_entries(summary, len(manifest.entries))
                for idx, (entry, indexed) in enumerate(zip(manifest.entries, indexed_entries)):
                    try:
                        ordered_results[idx] = _validate_indexed_entry(
                            entry, indexed, opted_in=True
                        )
                    except Exception as exc:  # noqa: BLE001 - preserve ordered batch result
                        ordered_results[idx] = _entry_result(
                            entry, "FAILED", error=f"INDEX_FAILED:{type(exc).__name__}:{exc}"
                        )
            except Exception as exc:  # noqa: BLE001 - preserve ordered batch result
                error_text = f"INDEX_FAILED:{type(exc).__name__}:{exc}"
                for idx, entry in enumerate(manifest.entries):
                    ordered_results[idx] = _entry_result(entry, "FAILED", error=error_text)
        else:
            for idx, entry in enumerate(manifest.entries):
                try:
                    summary = _invoke_engine_single(
                        engine,
                        Path(entry.source_path),
                        Path(index_root),
                        spec,
                        image_embedder,
                        base_attestation_sha256=base_attestation_sha256,
                        execution_authorization_ref=execution_authorization_ref,
                    )
                    indexed = _summary_entry(summary)
                    ordered_results[idx] = _validate_indexed_entry(
                        entry, indexed, opted_in=True
                    )
                except Exception as exc:  # noqa: BLE001 - preserve ordered batch result
                    ordered_results[idx] = _entry_result(
                        entry, "FAILED", error=f"INDEX_FAILED:{type(exc).__name__}:{exc}"
                    )
    else:
        eligible: list[tuple[int, SourceManifestEntry]] = []
        for idx, entry in enumerate(manifest.entries):
            try:
                authorized = authorize_source(entry)
            except Exception as exc:  # noqa: BLE001 - this source must fail closed
                ordered_results[idx] = _entry_result(
                    entry, "FAILED", error=f"AUTHORIZATION_CHECK_FAILED:{type(exc).__name__}"
                )
                continue
            if authorized is not True:
                ordered_results[idx] = _entry_result(
                    entry, "REFUSED", error="SOURCE_USE_NOT_AUTHORIZED"
                )
                continue

            path = entry.source_path
            try:
                actual_digest = _digest_file(path)
            except ValueError as exc:
                code = str(exc)
                if code in {"SOURCE_SYMLINK_REFUSED", "SOURCE_HARDLINK_REFUSED", "SOURCE_UNREADABLE"}:
                    ordered_results[idx] = _entry_result(
                        entry, "FAILED", error="SOURCE_NOT_REGULAR_FILE"
                    )
                else:
                    ordered_results[idx] = _entry_result(
                        entry, "FAILED", error=f"SOURCE_UNREADABLE:{code}"
                    )
                continue
            except OSError as exc:
                ordered_results[idx] = _entry_result(
                    entry, "FAILED", error=f"SOURCE_UNREADABLE:{type(exc).__name__}"
                )
                continue
            if actual_digest != entry.source_sha256:
                ordered_results[idx] = _entry_result(
                    entry, "REFUSED", error="SOURCE_DIGEST_MISMATCH"
                )
                continue
            eligible.append((idx, entry))

        if has_batch_engine and eligible:
            try:
                summary = _invoke_engine_batch(
                    engine,
                    [Path(entry.source_path) for _, entry in eligible],
                    Path(index_root),
                    spec,
                    image_embedder,
                    base_attestation_sha256=base_attestation_sha256,
                    execution_authorization_ref=execution_authorization_ref,
                )
                indexed_entries = _summary_entries(summary, len(eligible))
                for (idx, entry), indexed in zip(eligible, indexed_entries):
                    try:
                        ordered_results[idx] = _validate_indexed_entry(
                            entry, indexed, opted_in=False
                        )
                    except Exception as exc:  # noqa: BLE001 - isolate independent source errors
                        ordered_results[idx] = _entry_result(
                            entry, "FAILED", error=f"INDEX_FAILED:{type(exc).__name__}:{exc}"
                        )
            except Exception as exc:  # noqa: BLE001 - isolate independent source errors
                error_text = f"INDEX_FAILED:{type(exc).__name__}:{exc}"
                for idx, entry in eligible:
                    ordered_results[idx] = _entry_result(entry, "FAILED", error=error_text)
        else:
            for idx, entry in eligible:
                path = entry.source_path
                try:
                    summary = _invoke_engine_single(
                        engine,
                        path,
                        Path(index_root),
                        spec,
                        image_embedder,
                        base_attestation_sha256=base_attestation_sha256,
                        execution_authorization_ref=execution_authorization_ref,
                    )
                    indexed = _summary_entry(summary)
                    ordered_results[idx] = _validate_indexed_entry(
                        entry, indexed, opted_in=False
                    )
                except Exception as exc:  # noqa: BLE001 - isolate independent source errors
                    ordered_results[idx] = _entry_result(
                        entry, "FAILED", error=f"INDEX_FAILED:{type(exc).__name__}:{exc}"
                    )

    results = [item for item in ordered_results if item is not None]

    result = MultiSourceIndexResult(
        manifest_digest=manifest.manifest_digest,
        generation_id=generation_id,
        space_id=space_id,
        results=tuple(results),
    )
    if not _defer_manifest_binding and result.results and all(
        item.error is None and item.disposition in {"INDEXED", "SKIPPED_UNCHANGED", "REUSED_DUPLICATE"}
        for item in result.results
    ):
        _bind_completed_manifest(manifest, index_root, generation_id, space_id)
    return result


__all__ = [
    "MultiSourceEntryResult",
    "MultiSourceIndexResult",
    "SourceUseAuthorizer",
    "index_multi_source_manifest",
]
