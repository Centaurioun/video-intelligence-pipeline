"""Low-level symlink-safe file I/O and direct-modality disk config checks for EG2 bundles."""
from __future__ import annotations

import hashlib
import json
import os
import stat
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .local_semantic import DirectModalityEG2Identity


_TOKENIZER_FILENAMES = frozenset({
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "spiece.model",
    "tokenizer.model",
    "added_tokens.json",
})


def _absolute_without_parent_traversal(path: Path, *, error_code: str) -> Path:
    if ".." in path.parts:
        raise ValueError(f"{error_code}:PARENT_TRAVERSAL")
    if path.is_absolute():
        return path
    return Path.cwd() / path


def _lstat_non_symlink(
    target: Path, *, full_path: Path, error_code: str, missing_code: str,
) -> None:
    try:
        info = os.lstat(target)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"{missing_code}:{full_path}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"{error_code}:SYMLINK:{target}")


def _reject_symlink_ancestors(
    path: Path, *, error_code: str, not_found_code: str | None = None,
) -> Path:
    """Walk every prefix from filesystem anchor and reject parent traversal or symlinks."""
    candidate = _absolute_without_parent_traversal(path, error_code=error_code)
    missing_code = error_code if not_found_code is None else not_found_code
    current = Path(candidate.anchor)
    for part in candidate.parts[1:]:
        current = current / part
        _lstat_non_symlink(
            current, full_path=path, error_code=error_code, missing_code=missing_code,
        )
    return candidate


def _nofollow_open_flags(extra_flag: int = 0) -> int:
    return (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
        | extra_flag
    )


def _open_dir_nofollow(canonical: Path, model_root: str | Path) -> int:
    flags = _nofollow_open_flags(getattr(os, "O_DIRECTORY", 0))
    try:
        return os.open(canonical, flags)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"EG2_MODEL_ROOT_NOT_FOUND:{model_root}") from exc
    except OSError as exc:
        raise ValueError(f"EG2_MODEL_ROOT_INVALID:{model_root}") from exc


def _fstat_and_close(fd: int) -> os.stat_result:
    try:
        return os.fstat(fd)
    finally:
        os.close(fd)


def _verify_model_root_dir(model_root: str | Path) -> Path:
    """Verify model_root has no symlink ancestors/leaf and is a real directory."""
    canonical = _reject_symlink_ancestors(
        Path(model_root),
        error_code="EG2_MODEL_ROOT_INVALID",
        not_found_code="EG2_MODEL_ROOT_NOT_FOUND",
    )
    info = _fstat_and_close(_open_dir_nofollow(canonical, model_root))
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"EG2_MODEL_ROOT_INVALID:{model_root}")
    return canonical


def _open_fd_nofollow(canonical: Path, *, original_path: Path, error_code: str) -> int:
    flags = _nofollow_open_flags()
    try:
        return os.open(canonical, flags)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"{error_code}:{original_path}") from exc
    except OSError as exc:
        raise ValueError(f"{error_code}:OPEN_FAILED:{original_path}") from exc


def _open_regular_file_nofollow(path: Path, *, error_code: str) -> tuple[int, os.stat_result]:
    """Open a regular file without following symlinks and without blocking on FIFOs."""
    canonical = _reject_symlink_ancestors(path, error_code=error_code)
    fd = _open_fd_nofollow(canonical, original_path=path, error_code=error_code)
    try:
        info = os.fstat(fd)
    except BaseException:
        os.close(fd)
        raise
    if not stat.S_ISREG(info.st_mode):
        os.close(fd)
        raise ValueError(f"{error_code}:NON_REGULAR_FILE:{path}")
    return fd, info


def _stat_identity(info: os.stat_result) -> tuple[int, int, int, int]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


def _sha256_file_with_stat(
    path: Path, *, error_code: str = "EG2_ARTIFACT_INVALID",
) -> tuple[str, tuple[int, int, int, int]]:
    fd, info = _open_regular_file_nofollow(path, error_code=error_code)
    digest = hashlib.sha256()
    with os.fdopen(fd, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest(), _stat_identity(info)


def _read_regular_bytes_nofollow(path: Path, *, error_code: str) -> bytes:
    fd, _info = _open_regular_file_nofollow(path, error_code=error_code)
    with os.fdopen(fd, "rb") as handle:
        return handle.read()


def _sha256_file(path: Path) -> str:
    digest, _stat_id = _sha256_file_with_stat(path)
    return digest


def _canonical_sha256(payload: object, *, allow_nan: bool = True) -> str:
    raw = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=allow_nan,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _extract_effective_modality_config(modality_config: object) -> dict[str, object]:
    if not isinstance(modality_config, dict):
        raise ValueError("EG2_DIRECT_MODALITY_CONFIG_INVALID")
    if "message" not in modality_config:
        raise ValueError("EG2_DIRECT_MODALITY_CONFIG_INVALID")
    effective = dict(modality_config)
    effective.pop("message")
    return effective


def _read_json_utf8(path: Path, *, error_code: str) -> dict[str, object]:
    raw = _read_regular_bytes_nofollow(path, error_code=error_code)
    return json.loads(raw.decode("utf-8"))


def _verify_sentence_bert_modality_config(canonical_root: Path, expected_sha256: str) -> None:
    sentence_config = _read_json_utf8(
        canonical_root / "sentence_bert_config.json",
        error_code="EG2_DIRECT_MODALITY_CONFIG_INVALID",
    )
    effective_config = _extract_effective_modality_config(sentence_config.get("modality_config"))
    if _canonical_sha256(effective_config, allow_nan=False) != expected_sha256:
        raise ValueError("EG2_DIRECT_MODALITY_CONFIG_DIGEST_MISMATCH")


def _verify_sentence_transformers_prompt(
    canonical_root: Path, prompt_name: str, prompt_text: str,
) -> None:
    st_config = _read_json_utf8(
        canonical_root / "config_sentence_transformers.json",
        error_code="EG2_DIRECT_MODALITY_PROMPT_CONFIG_INVALID",
    )
    prompts = st_config.get("prompts")
    if not isinstance(prompts, dict):
        raise ValueError("EG2_DIRECT_MODALITY_PROMPT_MISMATCH")
    if prompts.get(prompt_name) != prompt_text:
        raise ValueError("EG2_DIRECT_MODALITY_PROMPT_MISMATCH")


def _assert_non_symlink_subdir(subdir: Path) -> None:
    if stat.S_ISLNK(os.lstat(subdir).st_mode):
        raise ValueError("EG2_DIRECT_MODALITY_TOKENIZER_INVALID")


def _reject_symlink_subdirs(dir_root: Path, dirnames: list[str]) -> None:
    for dirname in dirnames:
        _assert_non_symlink_subdir(dir_root / dirname)


def _hash_tokenizer_file(canonical_root: Path, target: Path) -> dict[str, str]:
    raw = _read_regular_bytes_nofollow(
        target, error_code="EG2_DIRECT_MODALITY_TOKENIZER_INVALID",
    )
    return {
        "path": target.relative_to(canonical_root).as_posix(),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def _collect_dir_tokenizer_entries(
    canonical_root: Path, dir_root: Path, filenames: list[str],
) -> list[dict[str, str]]:
    matching = sorted(_TOKENIZER_FILENAMES.intersection(filenames))
    return [_hash_tokenizer_file(canonical_root, dir_root / name) for name in matching]


def _collect_tokenizer_entries(canonical_root: Path) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for dirpath, dirnames, filenames in os.walk(canonical_root, followlinks=False):
        dir_root = Path(dirpath)
        _reject_symlink_subdirs(dir_root, dirnames)
        dirnames.sort()
        entries.extend(_collect_dir_tokenizer_entries(canonical_root, dir_root, filenames))
    entries.sort(key=lambda item: item["path"])
    return entries


def _verify_tokenizer_inventory(canonical_root: Path, expected_sha256: str) -> None:
    entries = _collect_tokenizer_entries(canonical_root)
    if not entries:
        raise ValueError("EG2_DIRECT_MODALITY_TOKENIZER_INVENTORY_MISSING")
    if _canonical_sha256(entries) != expected_sha256:
        raise ValueError("EG2_DIRECT_MODALITY_TOKENIZER_DIGEST_MISMATCH")


def _verify_direct_modality_disk_configs(
    canonical_root: Path, direct_modality_identity: DirectModalityEG2Identity,
) -> None:
    """Read and verify direct-modality config, prompt, and tokenizer files without following symlinks."""
    _verify_sentence_bert_modality_config(
        canonical_root, direct_modality_identity.effective_modality_config_sha256,
    )
    _verify_sentence_transformers_prompt(
        canonical_root,
        direct_modality_identity.prompt_name,
        direct_modality_identity.prompt_text,
    )
    _verify_tokenizer_inventory(
        canonical_root, direct_modality_identity.tokenizer_inventory_sha256,
    )
