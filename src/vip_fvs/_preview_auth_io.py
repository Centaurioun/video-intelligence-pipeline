"""Private I/O and validation helpers for preview authorization and evidence sealing.

Keeps symlink-safe file I/O, atomic evidence publication, and field validation
decomposed into small, flat helpers outside the larger preview/CLI modules.
"""
from __future__ import annotations

import dataclasses
import errno
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
from typing import Any, Callable, Mapping

_DARWIN_SYSTEM_ALIASES = frozenset({(os.sep, "tmp"), (os.sep, "var"), (os.sep, "etc")})
_DIGEST_RE = re.compile(r"[0-9a-f]{64}\Z")
_LEGACY_DIGEST_FIELDS = ("plan_digest", "source_sha256", "placement_digest", "mapping_digest")
_TOOL_DIGEST_FIELDS = ("ffprobe_tool_digest", "ffmpeg_tool_digest", "tool_config_digest")
_OPTIONAL_PROVENANCE_FIELDS = (
    "review_bundle_record_digest",
    "review_bundle_dependency_digest",
    "human_decision_digest",
)
_V2_DIGEST_FIELDS = ("placement_set_digest", "source_set_digest", "composition_digest")
_V2_PIN_LIST_FIELDS = (
    "review_bundle_record_digests",
    "review_bundle_dependency_digests",
    "human_decision_digests",
)


def canonical_json_bytes(value: Any) -> bytes:
    """Serialize ``value`` as canonical UTF-8 JSON bytes without NaN."""
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def require_sha256_digest(
    value: Any,
    name: str,
    *,
    suffix: str = "must be a lowercase SHA-256 digest",
) -> None:
    """Validate that ``value`` is a 64-character lowercase hexadecimal SHA-256 digest."""
    if not isinstance(value, str):
        raise ValueError(f"{name} {suffix}")
    if _DIGEST_RE.fullmatch(value) is None:
        raise ValueError(f"{name} {suffix}")


def _read_symlink_target(path: Path) -> str:
    try:
        return os.readlink(path)
    except OSError:
        return ""


def _is_darwin_alias_candidate(ancestors: tuple[str, ...]) -> bool:
    if sys.platform != "darwin":
        return False
    return ancestors[:2] in _DARWIN_SYSTEM_ALIASES


def _darwin_private_alias(ancestors: tuple[str, ...]) -> tuple[Path, int]:
    """Skip macOS system root aliases (/tmp, /var, /etc -> /private/*) when safe."""
    if not _is_darwin_alias_candidate(ancestors):
        return Path(ancestors[0]), 1
    target_link = _read_symlink_target(Path(os.sep, ancestors[1]))
    if target_link in (f"private/{ancestors[1]}", f"/private/{ancestors[1]}"):
        return Path(os.sep, "private", ancestors[1]), 2
    return Path(ancestors[0]), 1


def _handle_missing_ancestor(
    cur: Path,
    *,
    label: str,
    allow_missing: bool,
    exc: OSError,
) -> None:
    if not allow_missing:
        raise ValueError(f"cannot stat {label} parent: {cur}") from exc


def _lstat_ancestor(cur: Path, *, label: str, allow_missing: bool) -> os.stat_result | None:
    try:
        return os.lstat(cur)
    except FileNotFoundError as exc:
        _handle_missing_ancestor(cur, label=label, allow_missing=allow_missing, exc=exc)
        return None
    except OSError as exc:
        raise ValueError(f"cannot stat {label} parent: {cur}") from exc


def _check_ancestor_component(cur: Path, *, label: str, allow_missing: bool) -> None:
    """Ensure a single ancestor path component is not a symlink."""
    info = _lstat_ancestor(cur, label=label, allow_missing=allow_missing)
    if info is None:
        return
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"{label} parent is a symlink: {cur}")


def reject_symlink_ancestors(
    target: Path,
    *,
    label: str = "preview evidence",
    allow_missing: bool = False,
) -> None:
    """Reject any symlink in ancestor directory components of ``target``."""
    raw = target if target.is_absolute() else Path(os.getcwd()) / target
    parts = raw.parts
    if len(parts) <= 2:
        return
    ancestors = parts[:-1]
    cur, start_idx = _darwin_private_alias(ancestors)
    for comp in ancestors[start_idx:]:
        cur = cur / comp
        _check_ancestor_component(cur, label=label, allow_missing=allow_missing)


def _raise_open_error(exc: OSError, target: Path, *, label: str) -> None:
    if exc.errno == errno.ELOOP:
        raise ValueError(f"{label} path is a symlink: {target}") from exc
    raise ValueError(f"cannot open {label} file: {target}") from exc


def _handle_missing_open(
    exc: OSError,
    target: Path,
    *,
    label: str,
    allow_missing: bool,
) -> None:
    if not allow_missing:
        raise ValueError(f"cannot open {label} file: {target}") from exc


def _open_nofollow_readonly(
    target: Path,
    *,
    label: str,
    allow_missing: bool = False,
) -> int | None:
    """Open ``target`` read-only without following symlinks or blocking on FIFOs."""
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        return os.open(os.fspath(target), flags)
    except FileNotFoundError as exc:
        _handle_missing_open(exc, target, label=label, allow_missing=allow_missing)
        return None
    except OSError as exc:
        _raise_open_error(exc, target, label=label)
        return None


def _read_regular_fd(fd: int, target: Path, *, label: str) -> bytes:
    """Verify ``fd`` refers to a regular file, read all bytes, and always close ``fd``."""
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError(f"{label} path must be a regular file: {target}")
        with os.fdopen(fd, "rb") as stream:
            fd = -1
            return stream.read()
    finally:
        if fd >= 0:
            os.close(fd)


def _verify_existing_evidence_target(target: Path, expected_data: bytes) -> bool:
    """Return True if ``target`` already holds ``expected_data``, False if absent."""
    fd = _open_nofollow_readonly(target, label="preview evidence target", allow_missing=True)
    if fd is None:
        return False
    existing = _read_regular_fd(fd, target, label="preview evidence target")
    if existing != expected_data:
        raise ValueError(f"sealed preview evidence differs: {target}")
    return True


def _reject_symlink_root(root_path: Path) -> None:
    try:
        root_lstat = os.lstat(root_path)
    except FileNotFoundError:
        return
    if stat.S_ISLNK(root_lstat.st_mode):
        raise ValueError(f"authorized_output_root is a symlink: {root_path}")


def _ensure_within_output_root(
    target: Path,
    authorized_output_root: str | os.PathLike[str],
) -> None:
    """Reject symlinked roots and paths escaping ``authorized_output_root``."""
    root_path = Path(authorized_output_root)
    reject_symlink_ancestors(root_path, label="preview evidence", allow_missing=True)
    _reject_symlink_root(root_path)
    candidate = target.parent.resolve() / target.name
    try:
        candidate.relative_to(root_path.resolve())
    except ValueError as exc:
        raise ValueError(f"preview evidence path outside authorized output root: {target}") from exc


def _prepare_evidence_parent(target: Path) -> None:
    """Create parent directory if needed and verify it is a real directory."""
    target.parent.mkdir(parents=True, exist_ok=True)
    parent_stat = os.lstat(target.parent)
    if stat.S_ISLNK(parent_stat.st_mode):
        raise ValueError(f"preview evidence parent must be a real directory: {target.parent}")
    if not stat.S_ISDIR(parent_stat.st_mode):
        raise ValueError(f"preview evidence parent must be a real directory: {target.parent}")


def _fsync_directory(directory: Path) -> None:
    """Best-effort fsync of ``directory`` after linking a sealed artifact."""
    try:
        directory_fd = os.open(directory, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(directory_fd)
    finally:
        os.close(directory_fd)


def _confirm_existing_evidence(target: Path, data: bytes) -> None:
    if not _verify_existing_evidence_target(target, data):
        raise ValueError(f"sealed preview evidence conflict: {target}")


def _link_or_verify_existing(temporary: str, target: Path, data: bytes) -> None:
    try:
        os.link(temporary, target)
    except FileExistsError:
        _confirm_existing_evidence(target, data)


def _unlink_if_exists(path: str) -> None:
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass


def _write_temp_and_link(target: Path, data: bytes) -> None:
    """Write ``data`` to a sibling temp file, fsync, and link exclusively to ``target``."""
    fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            fd = -1
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        _link_or_verify_existing(temporary, target, data)
    finally:
        if fd >= 0:
            os.close(fd)
        _unlink_if_exists(temporary)


def seal_preview_evidence_file(
    record: Mapping[str, Any],
    path: str | os.PathLike[str],
    *,
    authorized_output_root: str | os.PathLike[str] | None = None,
) -> Path:
    """Publish one canonical JSON preview evidence file atomically without following symlinks."""
    if not isinstance(record, Mapping):
        raise TypeError("evidence record must be a mapping")
    data = canonical_json_bytes(dict(record)) + b"\n"
    target = Path(path)
    reject_symlink_ancestors(target, label="preview evidence", allow_missing=True)
    if authorized_output_root is not None:
        _ensure_within_output_root(target, authorized_output_root)
    _prepare_evidence_parent(target)
    if _verify_existing_evidence_target(target, data):
        return target
    _write_temp_and_link(target, data)
    _fsync_directory(target.parent)
    return target


def seal_preview_evidence_pair(
    verifier: Mapping[str, Any],
    technical_qc: Mapping[str, Any],
    *,
    output_root: Path,
) -> tuple[Path, Path]:
    """Seal verifier.json and technical-qc.json atomically inside ``output_root``."""
    verifier_path = seal_preview_evidence_file(
        verifier, output_root / "verifier.json", authorized_output_root=output_root,
    )
    qc_path = seal_preview_evidence_file(
        technical_qc, output_root / "technical-qc.json", authorized_output_root=output_root,
    )
    return verifier_path, qc_path


def _validate_required_digests(auth: Any, names: tuple[str, ...]) -> None:
    for name in names:
        require_sha256_digest(getattr(auth, name), name, suffix="must be a SHA-256 digest")


def _validate_optional_digest(auth: Any, name: str) -> None:
    value = getattr(auth, name)
    if value:
        require_sha256_digest(value, name, suffix="must be a SHA-256 digest when provided")


def _validate_optional_digests(auth: Any, names: tuple[str, ...]) -> None:
    for name in names:
        _validate_optional_digest(auth, name)


def _validate_non_production_flags(auth: Any) -> None:
    if auth.production_eligible:
        raise ValueError("preview authorization cannot grant production/export authority")
    if auth.export_eligible:
        raise ValueError("preview authorization cannot grant production/export authority")


def _validate_absolute_output_root(output_root: Any) -> None:
    if not isinstance(output_root, Path):
        raise ValueError("output_root must be an absolute Path")
    if not output_root.is_absolute():
        raise ValueError("output_root must be an absolute Path")


def _validate_max_output_bytes(value: Any) -> None:
    if isinstance(value, bool):
        raise ValueError("preview limits must be positive")
    if not isinstance(value, int):
        raise ValueError("preview limits must be positive")
    if value <= 0:
        raise ValueError("preview limits must be positive")


def _validate_timeout_seconds(value: Any) -> None:
    if value <= 0:
        raise ValueError("preview limits must be positive")
    if not math.isfinite(value):
        raise ValueError("preview timeout must be finite")


def _validate_limits_and_root(auth: Any) -> None:
    _validate_non_production_flags(auth)
    _validate_absolute_output_root(auth.output_root)
    _validate_max_output_bytes(auth.max_output_bytes)
    _validate_timeout_seconds(auth.timeout_seconds)


def _validate_pin_sequence(pins: Any, name: str) -> int:
    if not pins:
        raise ValueError(f"{name} must not be empty")
    for value in pins:
        require_sha256_digest(value, name)
    return len(pins)


def _validate_v2_pin_sequences(auth: Any) -> None:
    lengths = [_validate_pin_sequence(getattr(auth, name), name) for name in _V2_PIN_LIST_FIELDS]
    if len(set(lengths)) != 1:
        raise ValueError("ordered per-placement authorization pin cardinality mismatch")


def _validate_v2_digests_and_policy(auth: Any) -> None:
    for name in _V2_DIGEST_FIELDS:
        require_sha256_digest(getattr(auth, name), name)
    if auth.audio_policy != "VIDEO_ONLY_DROP_AUDIO_V1":
        raise ValueError("unsupported audio_policy")


def _validate_v2_source_pins(
    auth: Any,
    *,
    source_set_digest_fn: Callable[[Any], str],
) -> None:
    if not auth.ordered_source_pins:
        raise ValueError("v2 authorization requires ordered_source_pins")
    if source_set_digest_fn(auth.ordered_source_pins) != auth.source_set_digest:
        raise ValueError("source_set_digest does not match ordered_source_pins")


def _validate_v2_fields(
    auth: Any,
    *,
    source_set_digest_fn: Callable[[Any], str],
) -> None:
    _validate_v2_digests_and_policy(auth)
    _validate_v2_source_pins(auth, source_set_digest_fn=source_set_digest_fn)
    _validate_v2_pin_sequences(auth)
    if str(auth.output_root) != os.path.realpath(auth.output_root):
        raise ValueError("v2 output_root must be canonical absolute path")


def _validate_authorization_identity(auth: Any) -> None:
    if not auth.authorization_id.strip():
        raise ValueError("authorization identity is required")
    if not auth.policy_identity.strip():
        raise ValueError("authorization identity is required")


def _validate_authorization_header(auth: Any) -> None:
    _validate_authorization_identity(auth)
    if auth.scope != "NON_PRODUCTION_PREVIEW":
        raise ValueError("authorization scope must be NON_PRODUCTION_PREVIEW")
    if auth.schema_version not in {"v1", "v2"}:
        raise ValueError("unsupported authorization schema_version")


def validate_preview_authorization_fields(
    auth: Any,
    *,
    source_set_digest_fn: Callable[[Any], str],
) -> None:
    """Validate all non-digest fields of a ``PreviewAuthorization`` instance."""
    _validate_authorization_header(auth)
    primary_digests = _LEGACY_DIGEST_FIELDS if auth.schema_version == "v1" else ("plan_digest",)
    _validate_required_digests(auth, primary_digests + _TOOL_DIGEST_FIELDS)
    _validate_optional_digests(auth, _OPTIONAL_PROVENANCE_FIELDS)
    _validate_limits_and_root(auth)
    if auth.schema_version == "v2":
        _validate_v2_fields(auth, source_set_digest_fn=source_set_digest_fn)


def _resolve_field_default(f: dataclasses.Field[Any]) -> Any:
    if f.default is not dataclasses.MISSING:
        return f.default
    if f.default_factory is not dataclasses.MISSING:
        return f.default_factory()
    raise TypeError(f"PreviewAuthorization.create() missing required keyword argument {f.name!r}")


def _resolve_field_value(f: dataclasses.Field[Any], kwargs: Mapping[str, Any]) -> Any:
    if f.name == "record_digest":
        return ""
    if f.name in kwargs:
        return kwargs[f.name]
    return _resolve_field_default(f)


def _validate_create_kwargs(
    fields: tuple[dataclasses.Field[Any], ...],
    kwargs: Mapping[str, Any],
) -> None:
    if "record_digest" in kwargs:
        raise TypeError("PreviewAuthorization.create() got an unexpected keyword argument 'record_digest'")
    valid_names = {f.name for f in fields} - {"record_digest"}
    unknown = sorted(set(kwargs) - valid_names)
    if unknown:
        raise TypeError(f"PreviewAuthorization.create() got an unexpected keyword argument {unknown[0]!r}")


def create_preview_authorization(cls: type[Any], kwargs: Mapping[str, Any]) -> Any:
    """Validate fields once, compute ``record_digest``, and return a sealed instance."""
    fields = dataclasses.fields(cls)
    _validate_create_kwargs(fields, kwargs)
    candidate = object.__new__(cls)
    for f in fields:
        object.__setattr__(candidate, f.name, _resolve_field_value(f, kwargs))
    candidate._validate_fields()
    return cls(**kwargs, record_digest=candidate.compute_digest())


def _decode_json_object(raw_bytes: bytes) -> dict[str, Any]:
    try:
        raw = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("preview authorization JSON is invalid") from exc
    if not isinstance(raw, dict):
        raise ValueError("preview authorization must be an object")
    return raw


def _parse_authorization_json(raw_bytes: bytes) -> dict[str, Any]:
    raw = _decode_json_object(raw_bytes)
    record = raw.get("authorization", raw)
    if not isinstance(record, dict):
        raise ValueError("preview authorization record is missing")
    return dict(record)


def _coerce_source_pin(item: Any, pin_cls: type[Any]) -> Any:
    if isinstance(item, pin_cls):
        return item
    if isinstance(item, Mapping):
        return pin_cls(**item)
    raise ValueError("ordered_source_pins entries must be objects")


def _normalize_source_pins(raw_pins: Any, pin_cls: type[Any]) -> tuple[Any, ...]:
    return tuple(_coerce_source_pin(item, pin_cls) for item in raw_pins)


def _coerce_list_field_to_tuple(record: dict[str, Any], field_name: str) -> None:
    value = record.get(field_name)
    if isinstance(value, list):
        record[field_name] = tuple(value)


def _normalize_v2_record_sequences(record: dict[str, Any], *, pin_cls: type[Any]) -> None:
    raw_pins = record.get("ordered_source_pins")
    if isinstance(raw_pins, (list, tuple)):
        record["ordered_source_pins"] = _normalize_source_pins(raw_pins, pin_cls)
    for seq_field in _V2_PIN_LIST_FIELDS:
        _coerce_list_field_to_tuple(record, seq_field)


def _require_record_digest_field(record: Mapping[str, Any]) -> None:
    value = record.get("record_digest")
    if not isinstance(value, str):
        raise ValueError("preview authorization record_digest is required")
    if not value:
        raise ValueError("preview authorization record_digest is required")


def _require_output_root_field(record: Mapping[str, Any]) -> str:
    value = record.get("output_root")
    if not isinstance(value, str):
        raise ValueError("preview authorization output_root is required")
    if not value.strip():
        raise ValueError("preview authorization output_root is required")
    return value


def _normalize_authorization_record(record: dict[str, Any], *, pin_cls: type[Any]) -> dict[str, Any]:
    _require_record_digest_field(record)
    record["output_root"] = Path(_require_output_root_field(record))
    _normalize_v2_record_sequences(record, pin_cls=pin_cls)
    return record


def _validate_expected_output_root(expected_output_root: Any) -> None:
    if not isinstance(expected_output_root, Path):
        raise ValueError("expected_output_root must be an absolute Path")
    if not expected_output_root.is_absolute():
        raise ValueError("expected_output_root must be an absolute Path")


def _construct_authorization(cls: type[Any], record: Mapping[str, Any]) -> Any:
    try:
        return cls(**record)
    except TypeError as exc:
        raise ValueError(f"invalid preview authorization fields: {exc}") from exc


def load_preview_authorization_file(
    cls: type[Any],
    path: str | os.PathLike[str],
    *,
    expected_output_root: Path,
    pin_cls: type[Any],
) -> Any:
    """Load and digest-verify a sealed preview authorization file without following symlinks."""
    _validate_expected_output_root(expected_output_root)
    target = Path(path)
    reject_symlink_ancestors(target, label="preview authorization")
    fd = _open_nofollow_readonly(target, label="preview authorization")
    assert fd is not None
    raw_bytes = _read_regular_fd(fd, target, label="preview authorization")
    record = _normalize_authorization_record(_parse_authorization_json(raw_bytes), pin_cls=pin_cls)
    auth = _construct_authorization(cls, record)
    if auth.output_root != expected_output_root:
        raise ValueError("preview authorization output root mismatch")
    return auth
