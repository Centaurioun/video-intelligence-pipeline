from __future__ import annotations

import os
from pathlib import Path

import pytest


def _install_fd_lifecycle_tracker(monkeypatch):
    from vip_fvs import ordinary_v2_output_evidence as evidence

    opened: list[int] = []
    closed: set[int] = set()
    real_open = evidence._open_regular_nofollow
    real_close = os.close

    def tracked_open(path: Path) -> tuple[int, os.stat_result]:
        fd, info = real_open(path)
        opened.append(fd)
        return fd, info

    def tracked_close(fd: int) -> None:
        closed.add(fd)
        real_close(fd)

    monkeypatch.setattr(evidence, "_open_regular_nofollow", tracked_open)
    monkeypatch.setattr(os, "close", tracked_close)
    return opened, closed


def _install_post_open_read_hook(monkeypatch, target: Path, on_read):
    from vip_fvs import ordinary_v2_output_evidence as evidence

    opened: list[int] = []
    closed: set[int] = set()
    watched_fds: dict[int, os.stat_result] = {}
    real_open = evidence._open_regular_nofollow
    real_read = os.read
    real_close = os.close

    def hooked_open(path: Path) -> tuple[int, os.stat_result]:
        fd, info = real_open(path)
        opened.append(fd)
        if Path(path) == target:
            watched_fds[fd] = info
        return fd, info

    def hooked_read(fd: int, length: int) -> bytes:
        data = real_read(fd, length)
        before = watched_fds.pop(fd, None)
        if before is not None:
            on_read(target, before)
        return data

    def hooked_close(fd: int) -> None:
        closed.add(fd)
        watched_fds.pop(fd, None)
        real_close(fd)

    monkeypatch.setattr(evidence, "_open_regular_nofollow", hooked_open)
    monkeypatch.setattr(os, "read", hooked_read)
    monkeypatch.setattr(os, "close", hooked_close)
    return opened, closed


def _read_unbounded(path: Path):
    from vip_fvs.ordinary_v2_output_evidence import _read_stable

    return _read_stable(path)


def _read_bounded(path: Path):
    from vip_fvs.ordinary_v2_output_evidence import _read_stable_bounded

    meter = [0]
    data, after = _read_stable_bounded(path, 1024, meter=meter, max_total=1024)
    assert meter[0] == len(data)
    return data, after


@pytest.mark.parametrize("reader", [_read_unbounded, _read_bounded], ids=["unbounded", "bounded"])
def test_read_stable_succeeds_when_unchanged_and_closes_fd(monkeypatch, tmp_path, reader):
    opened, closed = _install_fd_lifecycle_tracker(monkeypatch)
    target = tmp_path / "artifact.bin"
    payload = b"stable-output-bytes-v1"
    target.write_bytes(payload)

    raw, after = reader(target)

    assert raw == payload
    assert after.st_size == len(payload)
    assert after.st_nlink == 1
    assert opened and set(opened).issubset(closed)


@pytest.mark.parametrize("reader", [_read_unbounded, _read_bounded], ids=["unbounded", "bounded"])
def test_read_stable_rejects_post_open_append(monkeypatch, tmp_path, reader):
    from vip_fvs.ordinary_v2_output_evidence import OrdinaryV2OutputInspectionDenied

    target = tmp_path / "artifact.bin"
    target.write_bytes(b"initial-payload")

    def mutate(path: Path, _before: os.stat_result) -> None:
        with open(path, "ab") as handle:
            handle.write(b"-appended")

    opened, closed = _install_post_open_read_hook(monkeypatch, target, mutate)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_CHANGED_DURING_READ"):
        reader(target)
    assert opened and set(opened).issubset(closed)


@pytest.mark.parametrize("reader", [_read_unbounded, _read_bounded], ids=["unbounded", "bounded"])
def test_read_stable_rejects_post_open_overwrite_same_size(monkeypatch, tmp_path, reader):
    from vip_fvs.ordinary_v2_output_evidence import OrdinaryV2OutputInspectionDenied

    target = tmp_path / "artifact.bin"
    initial = b"initial-payload"
    target.write_bytes(initial)

    def mutate(path: Path, before: os.stat_result) -> None:
        with open(path, "r+b") as handle:
            handle.write(b"changed-payload")
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns + 1_000_000))

    opened, closed = _install_post_open_read_hook(monkeypatch, target, mutate)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_CHANGED_DURING_READ"):
        reader(target)
    assert opened and set(opened).issubset(closed)


class _StatWithCtimeBump:
    def __init__(self, base: os.stat_result, *, ctime_ns: int) -> None:
        for attr in (
            "st_mode", "st_ino", "st_dev", "st_nlink", "st_uid", "st_gid",
            "st_size", "st_atime", "st_mtime", "st_ctime",
            "st_atime_ns", "st_mtime_ns",
        ):
            setattr(self, attr, getattr(base, attr))
        self.st_ctime_ns = ctime_ns


@pytest.mark.parametrize("reader", [_read_unbounded, _read_bounded], ids=["unbounded", "bounded"])
def test_read_stable_detects_ctime_ns_only_change(monkeypatch, tmp_path, reader):
    from vip_fvs import ordinary_v2_output_evidence as evidence

    target = tmp_path / "artifact.bin"
    target.write_bytes(b"initial-payload")

    opened, closed = _install_fd_lifecycle_tracker(monkeypatch)
    read_seen: set[int] = set()
    real_read = os.read
    real_fstat = os.fstat

    def track_read(fd: int, length: int) -> bytes:
        if fd in opened:
            read_seen.add(fd)
        return real_read(fd, length)

    def bumped_ctime_fstat(fd: int):
        st = real_fstat(fd)
        if fd in read_seen:
            return _StatWithCtimeBump(st, ctime_ns=st.st_ctime_ns + 1)
        return st

    monkeypatch.setattr(os, "read", track_read)
    monkeypatch.setattr(os, "fstat", bumped_ctime_fstat)

    with pytest.raises(evidence.OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_CHANGED_DURING_READ"):
        reader(target)
    assert opened and set(opened).issubset(closed)


@pytest.mark.parametrize("reader", [_read_unbounded, _read_bounded], ids=["unbounded", "bounded"])
def test_read_stable_rejects_post_open_lstat_inode_mismatch(monkeypatch, tmp_path, reader):
    from vip_fvs.ordinary_v2_output_evidence import OrdinaryV2OutputInspectionDenied

    target = tmp_path / "artifact.bin"
    target.write_bytes(b"initial-payload")
    other = tmp_path / "other.bin"
    other.write_bytes(b"initial-payload")
    other_stat = os.lstat(other)

    opened, closed = _install_fd_lifecycle_tracker(monkeypatch)
    read_seen: set[int] = set()
    real_read = os.read
    real_lstat = os.lstat

    def track_read(fd: int, length: int) -> bytes:
        if fd in opened:
            read_seen.add(fd)
        return real_read(fd, length)

    def swapped_lstat(path, *args, **kwargs):
        if Path(path) == target and read_seen:
            return other_stat
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(os, "read", track_read)
    monkeypatch.setattr(os, "lstat", swapped_lstat)

    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_CHANGED_DURING_READ"):
        reader(target)
    assert opened and set(opened).issubset(closed)


@pytest.mark.parametrize("reader", [_read_unbounded, _read_bounded], ids=["unbounded", "bounded"])
def test_read_stable_rejects_post_open_os_replace(monkeypatch, tmp_path, reader):
    from vip_fvs.ordinary_v2_output_evidence import OrdinaryV2OutputInspectionDenied

    target = tmp_path / "artifact.bin"
    initial = b"initial-payload"
    target.write_bytes(initial)
    replacement = tmp_path / "replacement.bin"

    def mutate(path: Path, before: os.stat_result) -> None:
        replacement.write_bytes(initial)
        os.utime(replacement, ns=(before.st_atime_ns, before.st_mtime_ns))
        os.replace(replacement, path)

    opened, closed = _install_post_open_read_hook(monkeypatch, target, mutate)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_CHANGED_DURING_READ"):
        reader(target)
    assert opened and set(opened).issubset(closed)


@pytest.mark.parametrize("reader", [_read_unbounded, _read_bounded], ids=["unbounded", "bounded"])
def test_read_stable_rejects_post_open_unlink(monkeypatch, tmp_path, reader):
    from vip_fvs.ordinary_v2_output_evidence import OrdinaryV2OutputInspectionDenied

    target = tmp_path / "artifact.bin"
    target.write_bytes(b"initial-payload")

    def mutate(path: Path, _before: os.stat_result) -> None:
        os.unlink(path)

    opened, closed = _install_post_open_read_hook(monkeypatch, target, mutate)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_CHANGED_DURING_READ"):
        reader(target)
    assert opened and set(opened).issubset(closed)


@pytest.mark.parametrize("reader", [_read_unbounded, _read_bounded], ids=["unbounded", "bounded"])
def test_read_stable_rejects_initial_and_post_open_symlink(monkeypatch, tmp_path, reader):
    from vip_fvs.ordinary_v2_output_evidence import OrdinaryV2OutputInspectionDenied

    real_file = tmp_path / "real.bin"
    real_file.write_bytes(b"real-bytes")
    symlink_path = tmp_path / "link.bin"
    symlink_path.symlink_to(real_file)

    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_UNAVAILABLE_OR_UNSAFE"):
        reader(symlink_path)

    target = tmp_path / "swapped.bin"
    target.write_bytes(b"initial-payload")

    def mutate(path: Path, _before: os.stat_result) -> None:
        os.unlink(path)
        os.symlink(real_file, path)

    opened, closed = _install_post_open_read_hook(monkeypatch, target, mutate)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_CHANGED_DURING_READ"):
        reader(target)
    assert opened and set(opened).issubset(closed)


@pytest.mark.parametrize("reader", [_read_unbounded, _read_bounded], ids=["unbounded", "bounded"])
def test_read_stable_rejects_preexisting_and_post_open_hardlink(monkeypatch, tmp_path, reader):
    from vip_fvs.ordinary_v2_output_evidence import OrdinaryV2OutputInspectionDenied

    opened_raw: list[int] = []
    closed_raw: set[int] = set()
    real_os_open = os.open
    real_os_close = os.close

    def track_open(path, flags, *args, **kwargs):
        fd = real_os_open(path, flags, *args, **kwargs)
        opened_raw.append(fd)
        return fd

    def track_close(fd: int) -> None:
        closed_raw.add(fd)
        real_os_close(fd)

    monkeypatch.setattr(os, "open", track_open)
    monkeypatch.setattr(os, "close", track_close)

    preexisting = tmp_path / "preexisting.bin"
    preexisting.write_bytes(b"hardlinked")
    preexisting_alias = tmp_path / "preexisting-alias.bin"
    os.link(preexisting, preexisting_alias)

    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_NOT_REGULAR"):
        reader(preexisting)
    assert opened_raw and set(opened_raw).issubset(closed_raw)

    monkeypatch.undo()

    target = tmp_path / "postopen.bin"
    target.write_bytes(b"initial-payload")
    post_alias = tmp_path / "postopen-alias.bin"

    def mutate(path: Path, _before: os.stat_result) -> None:
        os.link(path, post_alias)

    opened, closed = _install_post_open_read_hook(monkeypatch, target, mutate)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_CHANGED_DURING_READ"):
        reader(target)
    assert opened and set(opened).issubset(closed)


def test_read_stable_bounded_enforces_limits_and_closes_fd(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied, _read_stable_bounded,
    )

    opened, closed = _install_fd_lifecycle_tracker(monkeypatch)
    target = tmp_path / "bounded.bin"
    target.write_bytes(b"0123456789")

    meter = [0]
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED"):
        _read_stable_bounded(target, 5, meter=meter, max_total=100)
    assert meter == [0]

    meter = [95]
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED"):
        _read_stable_bounded(target, 100, meter=meter, max_total=100)
    assert opened and set(opened).issubset(closed)


def test_open_regular_nofollow_closes_fd_on_non_regular_and_fstat_error(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied, _open_regular_nofollow,
    )

    opened: list[int] = []
    closed: set[int] = set()
    real_open = os.open
    real_close = os.close

    monkeypatch.setattr(
        os,
        "open",
        lambda path, flags, *a, **kw: (fd := real_open(path, flags, *a, **kw), opened.append(fd), fd)[2],
    )
    monkeypatch.setattr(os, "close", lambda fd: (closed.add(fd), real_close(fd))[1])

    subdir = tmp_path / "dir"
    subdir.mkdir()
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_NOT_REGULAR"):
        _open_regular_nofollow(subdir)
    assert opened and set(opened).issubset(closed)

    regular = tmp_path / "file.bin"
    regular.write_bytes(b"ok")
    opened.clear()
    closed.clear()

    def failing_fstat(_fd: int) -> os.stat_result:
        raise OSError("synthetic fstat failure")

    monkeypatch.setattr(os, "fstat", failing_fstat)
    with pytest.raises(OSError, match="synthetic fstat failure"):
        _open_regular_nofollow(regular)
    assert opened and set(opened).issubset(closed)
