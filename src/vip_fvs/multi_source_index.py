"""Deterministic orchestration for an explicit multi-source manifest.

This module checks each manifest entry's use authorization and current bytes,
then delegates indexing to the stable semantic engine. It never discovers
sources or performs query, refinement, editorial, or render work.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import stat
from typing import Callable, Iterator, Mapping, Sequence, Any

from .multi_source_state_lock import (
    CAS_UNSET as _UNSET,
    DEFAULT_MAX_BINDING_BYTES,
    INDEX_STATE_LOCK_NAME,
    MultiSourceStateLock,
    atomic_write_regular_file,
    read_regular_file_bytes,
)
from .semantic_index import ImageEmbedder, SemanticIndexEngine, SemanticSpace
from .source_adapter import (
    MultiSourceManifest,
    SourceManifestEntry,
    _MULTI_SOURCE_SCHEMA,
    _MULTI_SOURCE_SCHEMA_V1_1,
    _canonical_manifest_bytes,
    _macos_system_root_parts,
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

_MANIFEST_BINDING = ".vip_fvs_multi_source_binding.json"
_MANIFEST_BINDING_SCHEMA_V1 = "vip_fvs.multi_source_index_binding.v1"
_MANIFEST_BINDING_SCHEMA_V2 = "vip_fvs.multi_source_index_binding.v2"
# New writes emit v2 with monotonic `binding_epoch`. Readers continue to accept
# closed v1 files as epoch 0 and upgrade to v2 epoch 1 on the next valid write.
_MANIFEST_BINDING_SCHEMA = _MANIFEST_BINDING_SCHEMA_V2
_MANIFEST_BINDING_V1_KEYS = frozenset({"schema_version", "manifest_digest", "generation_id", "space_id"})
_MANIFEST_BINDING_V2_KEYS = frozenset({"schema_version", "manifest_digest", "generation_id", "space_id", "binding_epoch"})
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
    _assert_optional_regular_nofollow(root / INDEX_STATE_LOCK_NAME)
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


def _validate_manifest_digest(digest: Any) -> None:
    if not isinstance(digest, str) or len(digest) != 64:
        raise ValueError("MULTI_SOURCE_MANIFEST_DIGEST_INVALID")
    if any(char not in "0123456789abcdef" for char in digest):
        raise ValueError("MULTI_SOURCE_MANIFEST_DIGEST_INVALID")


def _validate_binding_epoch(epoch: Any, *, min_epoch: int = 0) -> int:
    if type(epoch) is not int or epoch < min_epoch:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    return epoch


def _has_valid_binding_strings(binding: Mapping[str, Any]) -> bool:
    return all(
        isinstance(binding.get(key), str) and bool(binding[key])
        for key in ("manifest_digest", "generation_id", "space_id")
    )


def _manifest_binding(
    manifest: MultiSourceManifest,
    generation_id: str | None = None,
    space_id: str | None = None,
    *,
    binding_epoch: int = 1,
) -> dict[str, Any] | None:
    _validate_manifest_digest(manifest.manifest_digest)
    _validate_binding_epoch(binding_epoch, min_epoch=0)
    if generation_id is None or space_id is None:
        return None
    return {
        "schema_version": _MANIFEST_BINDING_SCHEMA_V2,
        "manifest_digest": manifest.manifest_digest,
        "generation_id": generation_id,
        "space_id": space_id,
        "binding_epoch": binding_epoch,
    }


def _load_binding_dict(raw: bytes) -> dict[str, Any]:
    try:
        binding = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc
    if not isinstance(binding, dict):
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    return binding


def _resolve_binding_schema_epoch(binding: Mapping[str, Any]) -> tuple[str, int]:
    schema_version = binding.get("schema_version")
    keys = set(binding)
    if schema_version == _MANIFEST_BINDING_SCHEMA_V1 and keys == _MANIFEST_BINDING_V1_KEYS:
        return schema_version, 0
    if schema_version == _MANIFEST_BINDING_SCHEMA_V2 and keys == _MANIFEST_BINDING_V2_KEYS:
        return schema_version, _validate_binding_epoch(binding.get("binding_epoch"), min_epoch=0)
    raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")


def _parse_binding_payload(raw: bytes) -> dict[str, Any]:
    binding = _load_binding_dict(raw)
    schema_version, epoch = _resolve_binding_schema_epoch(binding)
    if not _has_valid_binding_strings(binding):
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    return {
        "schema_version": schema_version,
        "manifest_digest": binding["manifest_digest"],
        "generation_id": binding["generation_id"],
        "space_id": binding["space_id"],
        "binding_epoch": epoch,
    }


def _read_manifest_binding(index_root: str | Path) -> dict[str, Any] | None:
    root = Path(index_root)
    try:
        root_info = root.lstat()
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc
    if stat.S_ISLNK(root_info.st_mode) or not stat.S_ISDIR(root_info.st_mode):
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    try:
        raw = read_regular_file_bytes(
            root / _MANIFEST_BINDING, max_bytes=DEFAULT_MAX_BINDING_BYTES, code_prefix="BINDING"
        )
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc
    return _parse_binding_payload(raw)


def _binding_identity_matches(
    existing: Mapping[str, Any],
    manifest: MultiSourceManifest,
    expected: Mapping[str, Any] | None,
) -> bool:
    if existing["manifest_digest"] != manifest.manifest_digest:
        return False
    if expected is None:
        return True
    return all(existing[key] == expected[key] for key in ("manifest_digest", "generation_id", "space_id"))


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
    if not _binding_identity_matches(existing, manifest, expected):
        raise ValueError("MULTI_SOURCE_MANIFEST_IDENTITY_MISMATCH")


def _verify_expected_epoch(current: dict[str, Any] | None, expected_binding_epoch: Any) -> None:
    if expected_binding_epoch is _UNSET:
        return
    if expected_binding_epoch is None:
        if current is not None:
            raise ValueError("MULTI_SOURCE_BINDING_EPOCH_CONFLICT")
        return
    _validate_binding_epoch(expected_binding_epoch, min_epoch=0)
    observed_epoch = 0 if current is None else current["binding_epoch"]
    if observed_epoch != expected_binding_epoch:
        raise ValueError("MULTI_SOURCE_BINDING_EPOCH_CONFLICT")


def _verify_expected_digest(current: dict[str, Any] | None, expected_manifest_digest: Any) -> None:
    if expected_manifest_digest is _UNSET:
        return
    if expected_manifest_digest is not None:
        if not isinstance(expected_manifest_digest, str) or not expected_manifest_digest:
            raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    observed_digest = None if current is None else current["manifest_digest"]
    if observed_digest != expected_manifest_digest:
        raise ValueError("MULTI_SOURCE_BINDING_EPOCH_CONFLICT")


def _verify_binding_cas(
    current: dict[str, Any] | None,
    *,
    expected_binding_epoch: Any = _UNSET,
    expected_manifest_digest: Any = _UNSET,
) -> None:
    _verify_expected_epoch(current, expected_binding_epoch)
    _verify_expected_digest(current, expected_manifest_digest)


def _snapshot_binding_cas(
    index_root: str | Path,
    *,
    expected_binding_epoch: Any = _UNSET,
    expected_manifest_digest: Any = _UNSET,
) -> tuple[Any, Any]:
    """Verify explicit CAS expectations or snapshot current on-disk binding state under lock."""
    current = _read_manifest_binding(index_root)
    if expected_binding_epoch is not _UNSET or expected_manifest_digest is not _UNSET:
        _verify_binding_cas(
            current,
            expected_binding_epoch=expected_binding_epoch,
            expected_manifest_digest=expected_manifest_digest,
        )
        return expected_binding_epoch, expected_manifest_digest
    if current is None:
        return None, None
    return current["binding_epoch"], current["manifest_digest"]


@dataclass(frozen=True)
class _BindingTransitionPlan:
    """Validated predecessor and CAS decision captured under MultiSourceStateLock."""

    expected_binding_epoch: Any
    expected_manifest_digest: Any
    already_bound: bool = False


def _binding_matches_identity(
    binding: Mapping[str, Any] | None,
    manifest_digest: Any,
    generation_id: str,
    space_id: str,
) -> bool:
    if binding is None or not isinstance(manifest_digest, str) or not manifest_digest:
        return False
    return (
        binding["manifest_digest"] == manifest_digest
        and binding["generation_id"] == generation_id
        and binding["space_id"] == space_id
    )


def _plan_reconciliation_transition(
    index_root: str | Path,
    previous: Any,
    current: Any,
    generation_id: str,
    space_id: str,
    *,
    expected_binding_epoch: Any = _UNSET,
    expected_manifest_digest: Any = _UNSET,
) -> _BindingTransitionPlan:
    """Validate explicit CAS and authoritative predecessor state under lock."""
    current_binding = _read_manifest_binding(index_root)
    _verify_binding_cas(
        current_binding,
        expected_binding_epoch=expected_binding_epoch,
        expected_manifest_digest=expected_manifest_digest,
    )
    if current_binding is None:
        if getattr(previous, "entries", ()):
            raise ValueError("MULTI_SOURCE_BINDING_EPOCH_CONFLICT")
        return _BindingTransitionPlan(None, None, already_bound=False)
    curr_digest = getattr(current, "manifest_digest", None)
    if _binding_matches_identity(current_binding, curr_digest, generation_id, space_id):
        return _BindingTransitionPlan(
            current_binding["binding_epoch"],
            current_binding["manifest_digest"],
            already_bound=True,
        )
    prev_digest = getattr(previous, "manifest_digest", None)
    if not _binding_matches_identity(current_binding, prev_digest, generation_id, space_id):
        raise ValueError("MULTI_SOURCE_BINDING_EPOCH_CONFLICT")
    return _BindingTransitionPlan(
        current_binding["binding_epoch"],
        current_binding["manifest_digest"],
        already_bound=False,
    )


@contextmanager
def _locked_reconciliation_transaction(
    index_root: str | Path,
    previous: Any,
    current: Any,
    generation_id: str,
    space_id: str,
    *,
    journal_path: str | Path | None = None,
    expected_binding_epoch: Any = _UNSET,
    expected_manifest_digest: Any = _UNSET,
) -> Iterator[_BindingTransitionPlan]:
    """Acquire canonical locks and validate predecessor + CAS before side effects."""
    with MultiSourceStateLock(index_root=index_root, journal_path=journal_path):
        yield _plan_reconciliation_transition(
            index_root,
            previous,
            current,
            generation_id,
            space_id,
            expected_binding_epoch=expected_binding_epoch,
            expected_manifest_digest=expected_manifest_digest,
        )


@contextmanager
def _locked_binding_transaction(
    index_root: str | Path,
    *,
    journal_path: str | Path | None = None,
    expected_binding_epoch: Any = _UNSET,
    expected_manifest_digest: Any = _UNSET,
) -> Iterator[tuple[Any, Any]]:
    """Acquire canonical multi-source locks and snapshot or validate binding CAS state."""
    with MultiSourceStateLock(index_root=index_root, journal_path=journal_path):
        yield _snapshot_binding_cas(
            index_root,
            expected_binding_epoch=expected_binding_epoch,
            expected_manifest_digest=expected_manifest_digest,
        )


def _validate_v2_binding_for_write(binding: Any) -> None:
    if not isinstance(binding, dict) or set(binding) != _MANIFEST_BINDING_V2_KEYS:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    if binding.get("schema_version") != _MANIFEST_BINDING_SCHEMA_V2:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    if not _has_valid_binding_strings(binding):
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    _validate_binding_epoch(binding.get("binding_epoch"), min_epoch=1)


def _persist_manifest_binding(
    index_root: str | Path,
    binding: dict[str, Any],
    *,
    expected_binding_epoch: Any = _UNSET,
    expected_manifest_digest: Any = _UNSET,
) -> dict[str, Any]:
    _validate_index_root_nofollow(index_root)
    _validate_v2_binding_for_write(binding)
    with MultiSourceStateLock(index_root=index_root):
        _validate_index_root_nofollow(index_root)
        current = _read_manifest_binding(index_root)
        _verify_binding_cas(
            current,
            expected_binding_epoch=expected_binding_epoch,
            expected_manifest_digest=expected_manifest_digest,
        )
        expected_next_epoch = 1 if current is None else current["binding_epoch"] + 1
        if binding["binding_epoch"] != expected_next_epoch:
            raise ValueError("MULTI_SOURCE_BINDING_EPOCH_CONFLICT")
        payload = json.dumps(binding, sort_keys=True, separators=(",", ":")).encode("utf-8")
        try:
            atomic_write_regular_file(
                Path(index_root) / _MANIFEST_BINDING,
                payload,
                temp_prefix=".vip-fvs-binding-",
                code_prefix="BINDING",
            )
        except ValueError as exc:
            raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc
    return dict(binding)


def _bind_completed_manifest(
    manifest: MultiSourceManifest,
    index_root: str | Path,
    generation_id: str,
    space_id: str,
    *,
    expected_binding_epoch: Any = _UNSET,
    expected_manifest_digest: Any = _UNSET,
) -> dict[str, Any]:
    _validate_index_root_nofollow(index_root)
    with MultiSourceStateLock(index_root=index_root):
        current = _read_manifest_binding(index_root)
        _verify_binding_cas(
            current,
            expected_binding_epoch=expected_binding_epoch,
            expected_manifest_digest=expected_manifest_digest,
        )
        next_epoch = 1 if current is None else current["binding_epoch"] + 1
        binding = _manifest_binding(
            manifest, generation_id, space_id, binding_epoch=next_epoch
        )
        assert binding is not None
        return _persist_manifest_binding(
            index_root,
            binding,
            expected_binding_epoch=expected_binding_epoch,
            expected_manifest_digest=expected_manifest_digest,
        )


def _maybe_bind_completed_manifest(
    manifest: MultiSourceManifest,
    index_root: str | Path,
    generation_id: str,
    space_id: str,
    *,
    expected_binding_epoch: Any,
    expected_manifest_digest: Any,
) -> None:
    current_binding = _read_manifest_binding(index_root)
    if (
        current_binding is not None
        and current_binding["binding_epoch"] == expected_binding_epoch
        and _binding_matches_identity(current_binding, manifest.manifest_digest, generation_id, space_id)
    ):
        return
    _bind_completed_manifest(
        manifest,
        index_root,
        generation_id,
        space_id,
        expected_binding_epoch=expected_binding_epoch,
        expected_manifest_digest=expected_manifest_digest,
    )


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


def _checked_opted_in_result(entry: SourceManifestEntry, summary: Any) -> MultiSourceEntryResult:
    indexed = _summary_entry(summary)
    disposition = getattr(indexed, "disposition", None)
    if not isinstance(disposition, str) or not disposition:
        raise ValueError("ENGINE_DISPOSITION_MISSING")
    if getattr(indexed, "source_sha256", None) != entry.source_sha256:
        raise ValueError("SOURCE_DIGEST_MISMATCH_AFTER_INDEX")
    if str(getattr(indexed, "path", str(entry.source_path))) != str(entry.source_path):
        raise ValueError("ENGINE_SOURCE_PATH_MISMATCH")
    return _entry_result(
        entry,
        disposition,
        row_start=getattr(indexed, "row_start", None),
        row_end=getattr(indexed, "row_end", None),
        error=getattr(indexed, "error", None),
    )


def _index_opted_in_entry(
    entry: SourceManifestEntry,
    index_fn: Callable[[Path], Any],
) -> MultiSourceEntryResult:
    try:
        return _checked_opted_in_result(entry, index_fn(Path(entry.source_path)))
    except Exception as exc:  # noqa: BLE001 - preserve ordered batch result
        return _entry_result(entry, "FAILED", error=f"INDEX_FAILED:{type(exc).__name__}:{exc}")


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
    expected_binding_epoch: Any = _UNSET,
    expected_manifest_digest: Any = _UNSET,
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

    with _locked_binding_transaction(
        index_root,
        expected_binding_epoch=expected_binding_epoch,
        expected_manifest_digest=expected_manifest_digest,
    ) as (tracked_epoch, tracked_digest):
        results: list[MultiSourceEntryResult] = []
        for entry in manifest.entries:
            if opted_in:
                # Authorization and digest checks were completed for the whole batch.
                results.append(
                    _index_opted_in_entry(
                        entry,
                        lambda source_path: engine.index_source(source_path, Path(index_root), spec, image_embedder),
                    )
                )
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

            path = entry.source_path
            try:
                actual_digest = _digest_file(path)
            except ValueError as exc:
                code = str(exc)
                if code in {"SOURCE_SYMLINK_REFUSED", "SOURCE_HARDLINK_REFUSED", "SOURCE_UNREADABLE"}:
                    results.append(_entry_result(entry, "FAILED", error="SOURCE_NOT_REGULAR_FILE"))
                else:
                    results.append(_entry_result(entry, "FAILED", error=f"SOURCE_UNREADABLE:{code}"))
                continue
            except OSError as exc:
                results.append(_entry_result(
                    entry, "FAILED", error=f"SOURCE_UNREADABLE:{type(exc).__name__}"
                ))
                continue
            if actual_digest != entry.source_sha256:
                results.append(_entry_result(entry, "REFUSED", error="SOURCE_DIGEST_MISMATCH"))
                continue

            try:
                summary = engine.index_source(
                    path, Path(index_root), spec, image_embedder
                )
                indexed = _summary_entry(summary)
                disposition = getattr(indexed, "disposition", None)
                if not isinstance(disposition, str) or not disposition:
                    raise ValueError("ENGINE_DISPOSITION_MISSING")
                observed_digest = getattr(indexed, "source_sha256", None)
                if observed_digest != entry.source_sha256:
                    results.append(_entry_result(
                        entry,
                        "REFUSED",
                        error="SOURCE_DIGEST_MISMATCH_AFTER_INDEX",
                    ))
                    continue
                row_start = getattr(indexed, "row_start", None)
                row_end = getattr(indexed, "row_end", None)
                source_path = getattr(indexed, "path", str(path))
                if str(source_path) != str(path):
                    raise ValueError("ENGINE_SOURCE_PATH_MISMATCH")
                results.append(_entry_result(
                    entry,
                    disposition,
                    row_start=row_start,
                    row_end=row_end,
                    error=getattr(indexed, "error", None),
                ))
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
        if not _defer_manifest_binding and result.results and all(
            item.error is None and item.disposition in {"INDEXED", "SKIPPED_UNCHANGED", "REUSED_DUPLICATE"}
            for item in result.results
        ):
            _maybe_bind_completed_manifest(
                manifest, index_root, generation_id, space_id,
                expected_binding_epoch=tracked_epoch,
                expected_manifest_digest=tracked_digest,
            )
        return result


__all__ = [
    "MultiSourceEntryResult",
    "MultiSourceIndexResult",
    "SourceUseAuthorizer",
    "index_multi_source_manifest",
]
