from __future__ import annotations

import hashlib
import os
from dataclasses import replace
from pathlib import Path
import tempfile

import pytest

from vip_fvs.bounded_admission import (
    AdmissionError,
    AdmissionLimits,
    AdmittedFileBytes,
    TrustedRoot,
    admit_relative_file_bytes,
    open_trusted_root,
)


TEST_CAP = 4096
TEST_CHUNK = 1024
LIMITS = AdmissionLimits(max_bytes=TEST_CAP, chunk_bytes=TEST_CHUNK)


@pytest.fixture
def synthetic_root() -> Path:
    # The checked-out repository path has no symlinked ancestors; using it as
    # TemporaryDirectory's parent avoids the host's /var -> /private/var link.
    with tempfile.TemporaryDirectory(prefix=".vip-s5-t1-", dir=Path.cwd()) as path:
        yield Path(path)


def _admit(root_path: Path, name: str, data: bytes, expected: str | None = None):
    (root_path / name).write_bytes(data)
    with open_trusted_root(root_path) as root:
        return admit_relative_file_bytes(
            root, name, limits=LIMITS, expected_sha256=expected
        )


def test_admits_regular_file_as_immutable_digest_bound_bytes(
    synthetic_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    content = b"synthetic-media" * 97
    (synthetic_root / "source.bin").write_bytes(content)
    expected = hashlib.sha256(content).hexdigest()

    def forbidden_path_read(*_args: object, **_kwargs: object) -> bytes:
        raise AssertionError("unbounded Path.read_bytes fallback")

    monkeypatch.setattr(Path, "read_bytes", forbidden_path_read)
    with open_trusted_root(synthetic_root) as root:
        result = admit_relative_file_bytes(
            root, "source.bin", limits=LIMITS, expected_sha256=expected
        )

    assert isinstance(result, AdmittedFileBytes)
    assert result.data == content
    assert type(result.data) is bytes
    assert result.sha256 == expected
    assert result.digest_verified is True
    assert result.source_locator == "source.bin"
    assert result.byte_count == len(content)
    assert result.file_identity == (result.device, result.inode)


def test_admitted_bytes_replace_cannot_forge_digest(synthetic_root: Path) -> None:
    content = b"verified synthetic bytes"
    original = _admit(
        synthetic_root, "source.bin", content, hashlib.sha256(content).hexdigest()
    )

    with pytest.raises(AdmissionError, match="ADMISSION_OBJECT_UNVALIDATED"):
        replace(original, sha256=hashlib.sha256(b"forged").hexdigest())


def test_admitted_bytes_replace_cannot_introduce_mutable_data(
    synthetic_root: Path,
) -> None:
    content = b"verified synthetic bytes"
    original = _admit(
        synthetic_root, "source.bin", content, hashlib.sha256(content).hexdigest()
    )

    with pytest.raises(AdmissionError, match="ADMISSION_OBJECT_UNVALIDATED"):
        replace(original, data=bytearray(b"tampered"))


def test_digest_verified_requires_actual_authoritative_binding(
    synthetic_root: Path,
) -> None:
    unbound = _admit(synthetic_root, "source.bin", b"structural only")
    assert unbound.digest_verified is False

    with pytest.raises(AdmissionError, match="ADMISSION_OBJECT_UNVALIDATED"):
        replace(unbound, expected_sha256=unbound.sha256)


def test_oversize_refuses_before_read_or_allocation(
    synthetic_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    (synthetic_root / "large.bin").write_bytes(b"x" * (TEST_CAP + 1))
    reads: list[int] = []
    allocations: list[int] = []
    original_read = os.read

    def tracked_read(fd: int, count: int) -> bytes:
        reads.append(count)
        return original_read(fd, count)

    from vip_fvs import _bounded_admission_fs as bounded_fs

    monkeypatch.setattr(os, "read", tracked_read)
    monkeypatch.setattr(
        bounded_fs, "_allocate_staging_buffer",
        lambda size: allocations.append(size) or bytearray(size),
    )
    with open_trusted_root(synthetic_root) as root:
        with pytest.raises(AdmissionError, match="FILE_TOO_LARGE"):
            admit_relative_file_bytes(root, "large.bin", limits=LIMITS)

    assert reads == []
    assert allocations == []


def test_final_and_parent_symlinks_refuse(synthetic_root: Path) -> None:
    (synthetic_root / "real-dir").mkdir()
    (synthetic_root / "real-dir" / "source.bin").write_bytes(b"x")
    (synthetic_root / "parent-link").symlink_to(synthetic_root / "real-dir")
    (synthetic_root / "final-link").symlink_to(synthetic_root / "real-dir" / "source.bin")

    with open_trusted_root(synthetic_root) as root:
        for locator in ("parent-link/source.bin", "final-link"):
            with pytest.raises(AdmissionError, match="SYMLINK_REFUSED"):
                admit_relative_file_bytes(root, locator, limits=LIMITS)


def test_absolute_outside_root_and_dotdot_refuse(synthetic_root: Path) -> None:
    outside = synthetic_root.parent / "outside.bin"
    outside.write_bytes(b"outside")
    try:
        with open_trusted_root(synthetic_root) as root:
            for locator in (str(outside), "../outside.bin", "sub/../../outside.bin"):
                with pytest.raises(AdmissionError, match="INVALID_RELATIVE_PATH"):
                    admit_relative_file_bytes(root, locator, limits=LIMITS)
    finally:
        outside.unlink(missing_ok=True)


def test_trusted_root_refuses_symlink_in_any_ancestor_component(
    synthetic_root: Path,
) -> None:
    real = synthetic_root / "real-root"
    real.mkdir()
    (synthetic_root / "root-link").symlink_to(synthetic_root, target_is_directory=True)

    with pytest.raises(AdmissionError, match="SYMLINK_REFUSED"):
        open_trusted_root(synthetic_root / "root-link" / "real-root")


def test_trusted_root_cannot_be_forged_without_validated_factory(
    synthetic_root: Path,
) -> None:
    fd = os.open(synthetic_root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        with pytest.raises(AdmissionError, match="ROOT_CAPABILITY_UNVALIDATED"):
            TrustedRoot(synthetic_root, fd)
    finally:
        os.close(fd)


def test_admitted_bytes_cannot_be_forged_with_self_declared_digest() -> None:
    with pytest.raises(AdmissionError, match="ADMISSION_OBJECT_UNVALIDATED"):
        AdmittedFileBytes(
            source_locator="source.bin",
            data=b"forged",
            sha256=hashlib.sha256(b"forged").hexdigest(),
            expected_sha256=hashlib.sha256(b"forged").hexdigest(),
            device=1,
            inode=2,
        )


def test_missing_nofollow_capability_refuses_without_fallback(
    synthetic_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delattr(os, "O_NOFOLLOW", raising=False)
    with pytest.raises(AdmissionError, match="NOFOLLOW_UNAVAILABLE"):
        open_trusted_root(synthetic_root)


def test_root_descriptor_open_failure_is_a_typed_refusal(
    synthetic_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_open = os.open

    def deny_root(path: object, flags: int, *args: object, **kwargs: object) -> int:
        if path == "/":
            raise PermissionError("synthetic root-open refusal")
        return original_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", deny_root)
    monkeypatch.setattr(os, "supports_dir_fd", set(os.supports_dir_fd) | {deny_root})
    with pytest.raises(AdmissionError, match="ROOT_PATH_UNAVAILABLE"):
        open_trusted_root(synthetic_root)


def test_post_read_fstat_failure_is_a_typed_refusal(
    synthetic_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    (synthetic_root / "source.bin").write_bytes(b"synthetic")
    original_fstat = os.fstat
    original_open = os.open
    file_fd: int | None = None
    calls = 0

    def capture_file_open(
        path: str | bytes, flags: int, *args: object, **kwargs: object,
    ) -> int:
        nonlocal file_fd
        fd = original_open(path, flags, *args, **kwargs)
        if path == "source.bin":
            file_fd = fd
        return fd

    def fail_post_read(fd: int) -> os.stat_result:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise PermissionError("synthetic post-read metadata refusal")
        return original_fstat(fd)

    with open_trusted_root(synthetic_root) as root:
        monkeypatch.setattr(os, "open", capture_file_open)
        monkeypatch.setattr(os, "supports_dir_fd", set(os.supports_dir_fd) | {capture_file_open})
        monkeypatch.setattr(os, "fstat", fail_post_read)
        with pytest.raises(AdmissionError, match="FILE_METADATA_FAILED"):
            admit_relative_file_bytes(root, "source.bin", limits=LIMITS)
    assert calls == 2
    assert file_fd is not None
    with pytest.raises(OSError):
        original_fstat(file_fd)


def test_descriptor_close_failure_is_a_typed_refusal(
    synthetic_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    (synthetic_root / "source.bin").write_bytes(b"synthetic")
    original_open = os.open
    original_close = os.close
    admitted_fd: int | None = None

    def capture_file_open(
        path: str | bytes, flags: int, *args: object, **kwargs: object,
    ) -> int:
        nonlocal admitted_fd
        fd = original_open(path, flags, *args, **kwargs)
        if path == "source.bin":
            admitted_fd = fd
        return fd

    def fail_file_close(fd: int) -> None:
        if fd == admitted_fd:
            raise PermissionError("synthetic descriptor-close refusal")
        original_close(fd)

    with open_trusted_root(synthetic_root) as root:
        monkeypatch.setattr(os, "open", capture_file_open)
        monkeypatch.setattr(os, "supports_dir_fd", set(os.supports_dir_fd) | {capture_file_open})
        monkeypatch.setattr(os, "close", fail_file_close)
        with pytest.raises(AdmissionError, match="DESCRIPTOR_CLOSE_FAILED"):
            admit_relative_file_bytes(root, "source.bin", limits=LIMITS)
    assert admitted_fd is not None
    original_close(admitted_fd)


def test_invalid_limits_are_a_typed_refusal_before_file_access(
    synthetic_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    (synthetic_root / "source.bin").write_bytes(b"synthetic")
    from vip_fvs import _bounded_admission_fs as bounded_fs

    def forbidden_metadata_access(*_args: object, **_kwargs: object) -> os.stat_result:
        raise AssertionError("invalid limits must refuse before file access")

    with open_trusted_root(synthetic_root) as root:
        monkeypatch.setattr(bounded_fs, "_stat_at", forbidden_metadata_access)
        with pytest.raises(AdmissionError, match="LIMITS_INVALID"):
            admit_relative_file_bytes(root, "source.bin", limits=object())  # type: ignore[arg-type]


def test_fifo_refuses_without_blocking(
    synthetic_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    fifo = synthetic_root / "pipe"
    os.mkfifo(fifo)
    (synthetic_root / "pretend-regular").write_bytes(b"x")
    original_open = os.open
    from vip_fvs import _bounded_admission_fs as bounded_fs

    original_stat_at = bounded_fs._stat_at
    regular_info = os.stat(synthetic_root / "pretend-regular")
    observed = False

    def checked_open(path: object, flags: int, *args: object, **kwargs: object) -> int:
        nonlocal observed
        if path == "pipe":
            observed = True
            assert flags & getattr(os, "O_NONBLOCK", 0), "FIFO open could block"
        return original_open(path, flags, *args, **kwargs)

    def report_regular_before_fifo_swap(parent_fd: int, name: str) -> os.stat_result:
        if name == "pipe":
            return regular_info
        return original_stat_at(parent_fd, name)

    monkeypatch.setattr(os, "open", checked_open)
    monkeypatch.setattr(os, "supports_dir_fd", set(os.supports_dir_fd) | {checked_open})
    monkeypatch.setattr(bounded_fs, "_stat_at", report_regular_before_fifo_swap)
    with open_trusted_root(synthetic_root) as root:
        with pytest.raises(AdmissionError, match="NOT_REGULAR"):
            admit_relative_file_bytes(root, "pipe", limits=LIMITS)
    assert observed


def test_growth_refuses_without_reading_beyond_initial_admitted_size(
    synthetic_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = synthetic_root / "source.bin"
    path.write_bytes(b"a" * TEST_CAP)
    requests: list[int] = []
    total_read = 0
    changed = False
    original_read = os.read

    def grow_then_read(fd: int, count: int) -> bytes:
        nonlocal changed, total_read
        requests.append(count)
        if not changed:
            changed = True
            with path.open("ab") as stream:
                stream.write(b"growth")
        data = original_read(fd, count)
        total_read += len(data)
        return data

    monkeypatch.setattr(os, "read", grow_then_read)
    with open_trusted_root(synthetic_root) as root:
        with pytest.raises(AdmissionError, match="FILE_CHANGED"):
            admit_relative_file_bytes(root, "source.bin", limits=LIMITS)

    assert changed
    assert requests and all(size <= TEST_CHUNK for size in requests)
    assert total_read <= TEST_CAP


def test_truncation_refuses_without_partial_result(
    synthetic_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = synthetic_root / "source.bin"
    path.write_bytes(b"a" * 2048)
    truncated = False
    original_read = os.read

    def truncate_then_read(fd: int, count: int) -> bytes:
        nonlocal truncated
        if not truncated:
            truncated = True
            path.write_bytes(b"short")
        return original_read(fd, count)

    monkeypatch.setattr(os, "read", truncate_then_read)
    with open_trusted_root(synthetic_root) as root:
        with pytest.raises(AdmissionError, match="READ_INCOMPLETE"):
            admit_relative_file_bytes(root, "source.bin", limits=LIMITS)
    assert truncated


def test_path_replacement_refuses_after_descriptor_open(
    synthetic_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = synthetic_root / "source.bin"
    original = b"original-content"
    replacement = synthetic_root / "replacement.bin"
    path.write_bytes(original)
    replacement.write_bytes(b"replacement-data")
    replaced = False
    original_read = os.read

    def replace_then_read(fd: int, count: int) -> bytes:
        nonlocal replaced
        if not replaced:
            replaced = True
            os.replace(replacement, path)
        return original_read(fd, count)

    monkeypatch.setattr(os, "read", replace_then_read)
    with open_trusted_root(synthetic_root) as root:
        with pytest.raises(AdmissionError, match="PATH_IDENTITY_CHANGED"):
            admit_relative_file_bytes(
                root, "source.bin", limits=LIMITS,
                expected_sha256=hashlib.sha256(original).hexdigest(),
            )
    assert replaced


def test_visible_same_inode_mutation_refuses(
    synthetic_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = synthetic_root / "source.bin"
    original = b"a" * 1024
    path.write_bytes(original)
    changed = False
    original_read = os.read

    def mutate_then_read(fd: int, count: int) -> bytes:
        nonlocal changed
        if not changed:
            changed = True
            with path.open("r+b") as stream:
                stream.write(b"b" * len(original))
        return original_read(fd, count)

    monkeypatch.setattr(os, "read", mutate_then_read)
    with open_trusted_root(synthetic_root) as root:
        with pytest.raises(AdmissionError, match="FILE_CHANGED|DIGEST_MISMATCH"):
            admit_relative_file_bytes(
                root, "source.bin", limits=LIMITS,
                expected_sha256=hashlib.sha256(original).hexdigest(),
            )
    assert changed


def test_digest_mismatch_returns_no_buffer(synthetic_root: Path) -> None:
    (synthetic_root / "source.bin").write_bytes(b"synthetic")
    with open_trusted_root(synthetic_root) as root:
        with pytest.raises(AdmissionError, match="DIGEST_MISMATCH"):
            admit_relative_file_bytes(
                root, "source.bin", limits=LIMITS, expected_sha256="0" * 64
            )


def test_returned_buffer_has_no_mutable_alias(synthetic_root: Path) -> None:
    content = b"immutable-bytes"
    result = _admit(
        synthetic_root, "source.bin", content, hashlib.sha256(content).hexdigest()
    )

    assert isinstance(result, AdmittedFileBytes)
    assert type(result.data) is bytes
    with pytest.raises(TypeError):
        result.data[0] = 0  # type: ignore[index]
    assert result.data == content
