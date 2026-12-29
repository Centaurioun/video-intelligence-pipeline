"""Database file-descriptor mutation, ctime-bump, and hardlink safety tests for output evidence."""
from __future__ import annotations

import os

import pytest

from test_ordinary_v2_build_authority import NOW
from test_ordinary_v2_output_evidence import (
    _published_personal_local_reader_inputs,
    _sealed_fixture,
)
from vip_fvs import ordinary_v2_output_evidence as evidence
from vip_fvs.ordinary_v2_output_evidence import (
    OrdinaryV2OutputInspectionDenied,
    inspect_sealed_ordinary_v2_build_output,
    read_persistent_personal_local_video_snapshot,
)
from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryReadBounds


def _mutate_replace(tmp_path, db_path, before, original_bytes: bytes) -> None:
    staging_tmp = tmp_path / "db-swap.tmp"
    staging_tmp.write_bytes(original_bytes)
    os.utime(staging_tmp, ns=(before.st_atime_ns, before.st_mtime_ns))
    os.replace(staging_tmp, db_path)


def _mutate_symlink(tmp_path, db_path, _before, original_bytes: bytes) -> None:
    symlink_target = tmp_path / "db-sym-target.sqlite"
    symlink_target.write_bytes(original_bytes)
    os.unlink(db_path)
    os.symlink(symlink_target, db_path)


def _mutate_append(_tmp_path, db_path, _before, _original_bytes: bytes) -> None:
    with open(db_path, "ab") as handle:
        handle.write(b"extra")


def _mutate_overwrite_same_size(_tmp_path, db_path, before, original_bytes: bytes) -> None:
    with open(db_path, "r+b") as handle:
        handle.write(b"X" * min(16, len(original_bytes)))
    os.utime(db_path, ns=(before.st_atime_ns, before.st_mtime_ns + 1_000_000))


_DB_MUTATORS = {
    "replace": _mutate_replace,
    "unlink": lambda _tmp, db_path, _before, _orig: os.unlink(db_path),
    "symlink": _mutate_symlink,
    "hardlink_post_open": lambda tmp_path, db_path, _before, _orig: os.link(db_path, tmp_path / "db-alias.sqlite"),
    "append": _mutate_append,
    "overwrite_same_size": _mutate_overwrite_same_size,
}


def _mutate_database_file(tmp_path, db_path, before, mode: str) -> None:
    original_bytes = db_path.read_bytes()
    _DB_MUTATORS[mode](tmp_path, db_path, before, original_bytes)


def _arm_ctime_bump_hook(monkeypatch, db_path):
    opened_db_fds: list[int] = []
    closed_fds: set[int] = set()
    read_seen: set[int] = set()
    real_open = evidence._open_regular_nofollow
    real_read = os.read
    real_fstat = os.fstat
    real_close = os.close

    def track_open(path):
        fd, info = real_open(path)
        if path == db_path:
            opened_db_fds.append(fd)
        return fd, info

    def track_read(fd, length):
        if fd in opened_db_fds:
            read_seen.add(fd)
        return real_read(fd, length)

    def bumped_ctime_fstat(fd):
        st = real_fstat(fd)
        if fd in read_seen:
            return _StatWithCtimeBump(st, ctime_ns=st.st_ctime_ns + 1)
        return st

    monkeypatch.setattr(evidence, "_open_regular_nofollow", track_open)
    monkeypatch.setattr(os, "read", track_read)
    monkeypatch.setattr(os, "fstat", bumped_ctime_fstat)
    monkeypatch.setattr(os, "close", lambda fd: (closed_fds.add(fd), real_close(fd))[1])
    return opened_db_fds, closed_fds


def _arm_database_fd_hook(monkeypatch, db_path, on_read):
    from vip_fvs import ordinary_v2_output_evidence as evidence

    opened_db_fds: list[int] = []
    closed_fds: set[int] = set()
    armed_fds: dict[int, os.stat_result] = {}
    real_open = evidence._open_regular_nofollow
    real_read = os.read
    real_close = os.close

    def hooked_open(path):
        fd, info = real_open(path)
        if path == db_path:
            opened_db_fds.append(fd)
            armed_fds[fd] = info
        return fd, info

    def hooked_read(fd, length):
        data = real_read(fd, length)
        before = armed_fds.pop(fd, None)
        if before is not None:
            on_read(db_path, before)
        return data

    def hooked_close(fd):
        closed_fds.add(fd)
        armed_fds.pop(fd, None)
        real_close(fd)

    monkeypatch.setattr(evidence, "_open_regular_nofollow", hooked_open)
    monkeypatch.setattr(os, "read", hooked_read)
    monkeypatch.setattr(os, "close", hooked_close)
    return opened_db_fds, closed_fds


class _StatWithCtimeBump:
    def __init__(self, base, *, ctime_ns: int) -> None:
        for attr in (
            "st_mode", "st_ino", "st_dev", "st_nlink", "st_uid", "st_gid",
            "st_size", "st_atime", "st_mtime", "st_ctime",
            "st_atime_ns", "st_mtime_ns",
        ):
            setattr(self, attr, getattr(base, attr))
        self.st_ctime_ns = ctime_ns


@pytest.mark.parametrize("mode", ["replace", "unlink", "symlink", "hardlink_post_open", "append", "overwrite_same_size"])
def test_inspect_sealed_ordinary_v2_build_output_rejects_database_fd_mutation(monkeypatch, tmp_path, mode):
    paths, identity, rights, scope, _, _, _, _ = _sealed_fixture(monkeypatch, tmp_path)
    opened_db_fds, closed_fds = _arm_database_fd_hook(
        monkeypatch, paths.database, lambda db_path, before: _mutate_database_file(tmp_path, db_path, before, mode),
    )
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_CHANGED_DURING_READ"):
        inspect_sealed_ordinary_v2_build_output(
            paths, expected_scope=scope, independently_pinned_workload=identity,
            source_rights_proof=rights, now_utc=NOW,
        )
    assert opened_db_fds and set(opened_db_fds).issubset(closed_fds)


def test_inspect_sealed_ordinary_v2_build_output_detects_database_ctime_only_change(monkeypatch, tmp_path):
    paths, identity, rights, scope, _, _, _, _ = _sealed_fixture(monkeypatch, tmp_path)
    opened_db_fds, closed_fds = _arm_ctime_bump_hook(monkeypatch, paths.database)

    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_CHANGED_DURING_READ"):
        inspect_sealed_ordinary_v2_build_output(
            paths, expected_scope=scope, independently_pinned_workload=identity,
            source_rights_proof=rights, now_utc=NOW,
        )
    assert opened_db_fds and set(opened_db_fds).issubset(closed_fds)


@pytest.mark.parametrize("use_bounds", [False, True], ids=["unbounded", "bounded"])
@pytest.mark.parametrize("mode", ["replace", "unlink", "symlink", "hardlink_post_open"])
def test_persistent_snapshot_reader_rejects_database_fd_mutation(monkeypatch, tmp_path, use_bounds, mode):
    paths, reader_args = _published_personal_local_reader_inputs(monkeypatch, tmp_path)
    opened_db_fds, closed_fds = _arm_database_fd_hook(
        monkeypatch, paths.database, lambda db_path, before: _mutate_database_file(tmp_path, db_path, before, mode),
    )
    bounds = PersonalLocalLibraryReadBounds(2_000_000, 4_000_000, 1, 1, 2_000_000) if use_bounds else None
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_CHANGED_DURING_READ"):
        read_persistent_personal_local_video_snapshot(paths, **reader_args, aggregate_read_bounds=bounds)
    assert opened_db_fds and set(opened_db_fds).issubset(closed_fds)


def test_persistent_snapshot_reader_unbounded_detects_database_ctime_only_change(monkeypatch, tmp_path):
    paths, reader_args = _published_personal_local_reader_inputs(monkeypatch, tmp_path, "attempt-ctime-unbounded")
    opened_db_fds, closed_fds = _arm_ctime_bump_hook(monkeypatch, paths.database)

    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_CHANGED_DURING_READ"):
        read_persistent_personal_local_video_snapshot(paths, **reader_args, aggregate_read_bounds=None)
    assert opened_db_fds and set(opened_db_fds).issubset(closed_fds)


@pytest.mark.parametrize("use_bounds", [False, True], ids=["unbounded", "bounded"])
def test_persistent_snapshot_reader_rejects_preexisting_hardlink_on_database(monkeypatch, tmp_path, use_bounds):
    paths, reader_args = _published_personal_local_reader_inputs(
        monkeypatch, tmp_path, f"attempt-hardlink-{use_bounds}",
    )
    os.link(paths.database, tmp_path / "preexisting-db-hardlink.sqlite")
    bounds = PersonalLocalLibraryReadBounds(2_000_000, 4_000_000, 1, 1, 2_000_000) if use_bounds else None
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_NOT_REGULAR"):
        read_persistent_personal_local_video_snapshot(paths, **reader_args, aggregate_read_bounds=bounds)
