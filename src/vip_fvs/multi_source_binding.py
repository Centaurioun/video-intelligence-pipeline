"""Manifest binding validation, monotonic binding_epoch CAS, and transition planning.

Centralizes `.vip_fvs_multi_source_binding.json` v1/v2 parsing, link-safe
index-root validation, compare-and-swap epoch guards, and authoritative
predecessor validation under `MultiSourceStateLock`.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import stat
from typing import Any, Callable, Iterator, Mapping

from .multi_source_state_lock import (
    CAS_UNSET as _UNSET,
    DEFAULT_MAX_BINDING_BYTES,
    INDEX_STATE_LOCK_NAME,
    MultiSourceStateLock,
    atomic_write_regular_file,
    read_regular_file_bytes,
)
from .source_adapter import MultiSourceManifest, _macos_system_root_parts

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
_DIR_OPEN_FLAGS = os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC
_GENERATION_REGULAR_FILES = (
    "manifest.json",
    "index.sqlite",
    "index.sqlite-wal",
    "index.sqlite-shm",
    "vectors.f32",
    "writer.lock",
)
_GENERATION_SUBDIRS = ("thumbs", "staging")
_HEX_CHARS = frozenset("0123456789abcdef")


@dataclass(frozen=True)
class BindingCasExpectation:
    """Optional compare-and-swap expectations for binding writes."""

    expected_binding_epoch: Any = _UNSET
    expected_manifest_digest: Any = _UNSET

    @property
    def is_explicit(self) -> bool:
        return self.expected_binding_epoch is not _UNSET or self.expected_manifest_digest is not _UNSET


_DEFAULT_CAS = BindingCasExpectation()


@dataclass(frozen=True)
class ManifestBindingTarget:
    """Immutable binding identity and destination for a completed manifest."""

    manifest: MultiSourceManifest
    index_root: str | Path
    generation_id: str
    space_id: str


@dataclass(frozen=True)
class ReconciliationBindingRequest:
    """Parameters for locked predecessor + CAS validation of a reconciliation."""

    index_root: str | Path
    previous: Any
    current: Any
    generation_id: str
    space_id: str
    journal_path: str | Path | None = None
    cas: BindingCasExpectation = field(default_factory=BindingCasExpectation)


@dataclass(frozen=True)
class _BindingTransitionPlan:
    """Validated predecessor and CAS decision captured under MultiSourceStateLock."""

    cas: BindingCasExpectation
    already_bound: bool = False


@dataclass(frozen=True)
class _ValidatedRecoveryContext:
    index_root: Path
    previous_manifest: Any
    current_manifest: Any
    generation_id: str
    space_id: str
    allow_unbound_initial_generation: bool = False


@dataclass(frozen=True)
class _ResumeReconciliationContext:
    """Bundled inputs for executing a locked resume reconciliation."""

    journal_path: str | Path
    previous_manifest: Any
    current_manifest: Any
    index_root: Path
    engine: Any
    semantic_space: Any
    image_embedder: Any
    authorize_source: Any
    synthetic_attestations: Any = None
    synthetic_authorizations: Any = None
    cas: BindingCasExpectation = field(default_factory=BindingCasExpectation)


def _assert_optional_regular_nofollow(path: Path) -> None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    except OSError as exc:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")


def _assert_optional_dir_nofollow(path: Path) -> bool:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    except OSError as exc:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    return True


def _step_dir_nofollow(parent_fd: int, part: str) -> int | None:
    try:
        info = os.lstat(part, dir_fd=parent_fd)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    try:
        return os.open(part, _DIR_OPEN_FLAGS, dir_fd=parent_fd)
    except OSError as exc:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc


def _check_sandbox_directory(parts: tuple[str, ...], exc: OSError) -> None:
    import errno
    import sys
    from ._sandbox_fs import open_directory_sandbox_fallback_darwin

    if sys.platform == "darwin" and exc.errno in (errno.EPERM, errno.EACCES):
        try:
            fb_fd, _ = open_directory_sandbox_fallback_darwin(
                parts, flags=_DIR_OPEN_FLAGS, allow_missing_suffix=True
            )
        except OSError as fb_exc:
            raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from fb_exc
        os.close(fb_fd)
    else:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID") from exc


def _walk_existing_root_nofollow(abs_root: Path) -> None:
    parts = _macos_system_root_parts(abs_root)
    fd = -1
    try:
        fd = os.open(os.sep, _DIR_OPEN_FLAGS)
        for part in parts[1:]:
            child = _step_dir_nofollow(fd, part)
            if child is None:
                break
            os.close(fd)
            fd = child
    except OSError as exc:
        if fd >= 0:
            os.close(fd)
            fd = -1
        _check_sandbox_directory(parts, exc)
    finally:
        if fd >= 0:
            os.close(fd)


def _validate_index_root_nofollow(index_root: str | Path) -> None:
    raw_text = os.fspath(index_root)
    root = Path(raw_text)
    if "\x00" in raw_text or ".." in root.parts or root.name in {"", ".", ".."}:
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    abs_root = Path(os.path.normpath(Path.cwd() / root))
    _walk_existing_root_nofollow(abs_root)
    _assert_optional_dir_nofollow(root)
    _assert_optional_regular_nofollow(root / _MANIFEST_BINDING)
    _assert_optional_regular_nofollow(root / INDEX_STATE_LOCK_NAME)
    generations_dir = root / "generations"
    _assert_optional_dir_nofollow(generations_dir)
    _assert_optional_regular_nofollow(generations_dir / ".creation.lock")


def _validate_generation_tree_nofollow(index_root: str | Path, generation_id: str) -> None:
    _validate_index_root_nofollow(index_root)
    gen_root = Path(index_root) / "generations" / generation_id
    if not _assert_optional_dir_nofollow(gen_root):
        return
    for name in _GENERATION_REGULAR_FILES:
        _assert_optional_regular_nofollow(gen_root / name)
    for dirname in _GENERATION_SUBDIRS:
        _assert_optional_dir_nofollow(gen_root / dirname)


def _validate_manifest_digest(digest: Any) -> None:
    if not isinstance(digest, str) or len(digest) != 64:
        raise ValueError("MULTI_SOURCE_MANIFEST_DIGEST_INVALID")
    if not _HEX_CHARS.issuperset(digest):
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
    if not _assert_optional_dir_nofollow(root):
        return None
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


def _check_missing_binding_generations(index_root: str | Path) -> None:
    generations = Path(index_root) / "generations"
    try:
        gen_info = generations.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISLNK(gen_info.st_mode):
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_INVALID")
    if stat.S_ISDIR(gen_info.st_mode) and any((item / "manifest.json").is_file() for item in generations.iterdir()):
        raise ValueError("MULTI_SOURCE_INDEX_BINDING_MISSING")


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


def _check_recovery_binding(
    index_root: str | Path,
    manifest: MultiSourceManifest,
    identity: tuple[str | None, str | None],
    context: _ValidatedRecoveryContext,
) -> None:
    expected = (context.index_root.absolute(), context.generation_id, context.space_id)
    if (Path(index_root).absolute(), *identity) != expected:
        raise ValueError("MULTI_SOURCE_RECOVERY_CONTEXT_INVALID")
    _require_recovery_membership(manifest, context)
    existing = _read_manifest_binding(index_root)
    expected_previous = _manifest_binding(
        context.previous_manifest, context.generation_id, context.space_id,
    )
    if existing is None:
        _check_missing_recovery_binding(index_root, context)
        return
    if not _binding_identity_matches(existing, context.previous_manifest, expected_previous):
        raise ValueError("MULTI_SOURCE_MANIFEST_IDENTITY_MISMATCH")


def _check_manifest_binding(
    index_root: str | Path,
    manifest: MultiSourceManifest,
    generation_id: str | None = None,
    space_id: str | None = None,
    recovery_context: _ValidatedRecoveryContext | None = None,
) -> None:
    if recovery_context is not None:
        _check_recovery_binding(index_root, manifest, (generation_id, space_id), recovery_context)
        return
    existing = _read_manifest_binding(index_root)
    if existing is None:
        _check_missing_binding_generations(index_root)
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
    cas: BindingCasExpectation = _DEFAULT_CAS,
) -> None:
    _verify_expected_epoch(current, cas.expected_binding_epoch)
    _verify_expected_digest(current, cas.expected_manifest_digest)


def _snapshot_binding_cas(
    index_root: str | Path,
    cas: BindingCasExpectation = _DEFAULT_CAS,
) -> BindingCasExpectation:
    """Verify explicit CAS expectations or snapshot current on-disk binding state under lock."""
    current = _read_manifest_binding(index_root)
    if cas.is_explicit:
        _verify_binding_cas(current, cas)
        return cas
    if current is None:
        return BindingCasExpectation(None, None)
    return BindingCasExpectation(current["binding_epoch"], current["manifest_digest"])


def _binding_matches_identity(
    binding: Mapping[str, Any] | None,
    manifest_digest: Any,
    generation_id: str,
    space_id: str,
) -> bool:
    if binding is None or not manifest_digest:
        return False
    if not isinstance(manifest_digest, str):
        return False
    return (
        binding["manifest_digest"],
        binding["generation_id"],
        binding["space_id"],
    ) == (manifest_digest, generation_id, space_id)


def _plan_reconciliation_transition(request: ReconciliationBindingRequest) -> _BindingTransitionPlan:
    """Validate explicit CAS and authoritative predecessor state under lock."""
    current_binding = _read_manifest_binding(request.index_root)
    _verify_binding_cas(current_binding, request.cas)
    if current_binding is None:
        prev_digest = getattr(request.previous, "manifest_digest", None)
        curr_digest = getattr(request.current, "manifest_digest", None)
        if getattr(request.previous, "entries", ()) and prev_digest != curr_digest:
            generations = Path(request.index_root) / "generations"
            has_published_generation = generations.is_dir() and any(
                (item / "manifest.json").is_file() for item in generations.iterdir()
            )
            if has_published_generation:
                raise ValueError("MULTI_SOURCE_BINDING_EPOCH_CONFLICT")
        return _BindingTransitionPlan(BindingCasExpectation(None, None), already_bound=False)
    observed_cas = BindingCasExpectation(current_binding["binding_epoch"], current_binding["manifest_digest"])
    curr_digest = getattr(request.current, "manifest_digest", None)
    if _binding_matches_identity(current_binding, curr_digest, request.generation_id, request.space_id):
        return _BindingTransitionPlan(observed_cas, already_bound=True)
    prev_digest = getattr(request.previous, "manifest_digest", None)
    if not _binding_matches_identity(current_binding, prev_digest, request.generation_id, request.space_id):
        raise ValueError("MULTI_SOURCE_BINDING_EPOCH_CONFLICT")
    return _BindingTransitionPlan(observed_cas, already_bound=False)


@contextmanager
def _locked_reconciliation_transaction(
    request: ReconciliationBindingRequest,
) -> Iterator[_BindingTransitionPlan]:
    """Acquire canonical locks and validate predecessor + CAS before side effects."""
    with MultiSourceStateLock(index_root=request.index_root, journal_path=request.journal_path):
        yield _plan_reconciliation_transition(request)


@contextmanager
def _locked_binding_transaction(
    index_root: str | Path,
    *,
    journal_path: str | Path | None = None,
    cas: BindingCasExpectation = _DEFAULT_CAS,
) -> Iterator[BindingCasExpectation]:
    """Acquire canonical multi-source locks and snapshot or validate binding CAS state."""
    with MultiSourceStateLock(index_root=index_root, journal_path=journal_path):
        yield _snapshot_binding_cas(index_root, cas)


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
    cas: BindingCasExpectation = _DEFAULT_CAS,
) -> dict[str, Any]:
    _validate_index_root_nofollow(index_root)
    _validate_v2_binding_for_write(binding)
    with MultiSourceStateLock(index_root=index_root):
        _validate_index_root_nofollow(index_root)
        current = _read_manifest_binding(index_root)
        _verify_binding_cas(current, cas)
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


def _commit_manifest_binding(
    target: ManifestBindingTarget,
    cas: BindingCasExpectation = _DEFAULT_CAS,
) -> dict[str, Any]:
    _validate_index_root_nofollow(target.index_root)
    with MultiSourceStateLock(index_root=target.index_root):
        current = _read_manifest_binding(target.index_root)
        _verify_binding_cas(current, cas)
        next_epoch = 1 if current is None else current["binding_epoch"] + 1
        binding = _manifest_binding(
            target.manifest, target.generation_id, target.space_id, binding_epoch=next_epoch
        )
        assert binding is not None
        return _persist_manifest_binding(target.index_root, binding, cas=cas)


def _bind_completed_manifest(
    manifest: MultiSourceManifest,
    index_root: str | Path,
    generation_id: str,
    space_id: str,
) -> dict[str, Any]:
    return _commit_manifest_binding(ManifestBindingTarget(manifest, index_root, generation_id, space_id))


def _maybe_bind_completed_manifest(
    target: ManifestBindingTarget,
    cas: BindingCasExpectation,
) -> None:
    current_binding = _read_manifest_binding(target.index_root)
    if current_binding is not None and current_binding["binding_epoch"] == cas.expected_binding_epoch:
        if _binding_matches_identity(
            current_binding, target.manifest.manifest_digest, target.generation_id, target.space_id
        ):
            return
    _commit_manifest_binding(target, cas)


_COMPLETE_INDEX_DISPOSITIONS = frozenset({"INDEXED", "SKIPPED_UNCHANGED", "REUSED_DUPLICATE"})


def _validate_single_entry_index_result(result: Any, expected_manifest_digest: str, spec: Any) -> Any:
    expected_identity = (expected_manifest_digest, spec.generation_id, spec.space_id)
    actual_identity = (result.manifest_digest, result.generation_id, result.space_id)
    if actual_identity != expected_identity:
        raise ValueError("ENGINE_RESULT_IDENTITY_MISMATCH")
    if len(result.results) != 1:
        raise ValueError("ENGINE_RESULT_CARDINALITY_MISMATCH")
    item = result.results[0]
    if item.error is not None or item.disposition not in _COMPLETE_INDEX_DISPOSITIONS:
        raise ValueError("SOURCE_INDEX_NOT_COMPLETE")
    return item


def _make_single_entry_indexer(
    ctx: _ResumeReconciliationContext,
    spec: Any,
    recovery_context: _ValidatedRecoveryContext,
) -> Callable[[Any], Any]:
    from .multi_source_index import index_multi_source_manifest

    def index_entry(entry: Any) -> Any:
        body = {"locator": str(entry.source_path), "revision_id": entry.revision_id, "source_sha256": entry.source_sha256}
        digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        one = MultiSourceManifest((entry,), digest)
        result = index_multi_source_manifest(
            one, index_root=Path(ctx.index_root), engine=ctx.engine,
            semantic_space=ctx.semantic_space, image_embedder=ctx.image_embedder,
            authorize_source=ctx.authorize_source, _defer_manifest_binding=True,
            _recovery_context=recovery_context,
        )
        return _validate_single_entry_index_result(result, one.manifest_digest, spec)

    return index_entry


def _resolve_already_bound_resume(
    ctx: _ResumeReconciliationContext,
    generation_id: str,
    space_id: str,
) -> Any:
    from .multi_source_recovery import _load_completed_journal

    completed = _load_completed_journal(
        ctx.journal_path,
        ctx.previous_manifest,
        ctx.current_manifest,
        generation_id=generation_id,
        space_id=space_id,
    )
    if completed is None:
        raise ValueError("MULTI_SOURCE_BINDING_EPOCH_CONFLICT")
    return completed


def _run_locked_resume_reconciliation(ctx: _ResumeReconciliationContext) -> Any:
    """Execute resume_multi_source_reconciliation under canonical state locks."""
    from persistent_local_index.indexer import remove_source_location
    from .multi_source_recovery import start_or_resume

    spec = ctx.engine.build_generation_spec(ctx.semantic_space)
    request = ReconciliationBindingRequest(
        index_root=ctx.index_root,
        previous=ctx.previous_manifest,
        current=ctx.current_manifest,
        generation_id=spec.generation_id,
        space_id=spec.space_id,
        journal_path=ctx.journal_path,
        cas=ctx.cas,
    )
    opted_in = ctx.synthetic_attestations is not None or ctx.synthetic_authorizations is not None
    prestarted_journal = None
    if opted_in:
        prestarted_journal = start_or_resume(
            ctx.journal_path, ctx.previous_manifest, ctx.current_manifest,
            generation_id=spec.generation_id, space_id=spec.space_id,
            synthetic_attestations=ctx.synthetic_attestations,
            synthetic_authorizations=ctx.synthetic_authorizations,
            authorize_source=ctx.authorize_source,
            preflight_output_root=Path(ctx.index_root),
        )
    with _locked_reconciliation_transaction(request) as transition:
        if transition.already_bound and ctx.previous_manifest.manifest_digest != ctx.current_manifest.manifest_digest:
            return _resolve_already_bound_resume(ctx, spec.generation_id, spec.space_id)
        journal = prestarted_journal if prestarted_journal is not None else start_or_resume(
            ctx.journal_path, ctx.previous_manifest, ctx.current_manifest,
            generation_id=spec.generation_id, space_id=spec.space_id,
        )
        same_digest = journal.previous_manifest_digest == journal.current_manifest_digest
        recovery_context = _ValidatedRecoveryContext(
            index_root=Path(ctx.index_root),
            previous_manifest=ctx.previous_manifest,
            current_manifest=ctx.current_manifest,
            generation_id=spec.generation_id,
            space_id=spec.space_id,
            allow_unbound_initial_generation=same_digest or not ctx.previous_manifest.entries,
        )
        _check_manifest_binding(
            ctx.index_root,
            ctx.previous_manifest,
            spec.generation_id,
            spec.space_id,
            recovery_context=recovery_context,
        )
        index_entry = _make_single_entry_indexer(ctx, spec, recovery_context)
        journal.run(index_entry, lambda locator: remove_source_location(Path(ctx.index_root), spec, Path(locator)))
        if not transition.already_bound and all(item.state == "COMPLETE" for item in journal.operations):
            _commit_manifest_binding(
                ManifestBindingTarget(ctx.current_manifest, ctx.index_root, spec.generation_id, spec.space_id),
                transition.cas,
            )
        return journal
