"""Hardening, concurrency, DDL fingerprinting, and row-integrity tests for JobStore."""
from __future__ import annotations

from contextlib import closing
import os
from pathlib import Path
import sqlite3
import stat
import threading

import pytest

from vip_fvs.personal_library_jobs import JobError, JobStore

_LIB_ID = "lib_" + "a" * 32


def _exec_script(db_path: Path, sql: str) -> bytes:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys=OFF")
        conn.executescript(sql)
        conn.commit()
    finally:
        conn.close()
    return db_path.read_bytes()


def _create_populated_job_store(tmp_path: Path) -> tuple[Path, str]:
    db_path = tmp_path / "jobs.sqlite3"
    store = JobStore(db_path)
    try:
        job = store.create_job(_LIB_ID, unit_ids=("u1", "u2"))
        store.transition(job.job_id, "RUNNING", execution_id="exec-1")
        store.checkpoint(job.job_id, "u1", artifact_ref="art-1")
        return db_path, job.job_id
    finally:
        store.close()


def test_new_job_store_is_private_0o600_under_0o022_umask(tmp_path: Path) -> None:
    db_path = tmp_path / "jobs.sqlite3"
    prior_umask = os.umask(0o022)
    try:
        store = JobStore(db_path)
    finally:
        os.umask(prior_umask)
    try:
        assert stat.S_IMODE(db_path.stat().st_mode) == 0o600
    finally:
        store.close()


def test_job_store_supports_in_memory_database() -> None:
    store = JobStore(":memory:")
    try:
        job = store.create_job(_LIB_ID, unit_ids=("unit-1",))
        assert store.get(job.job_id).total_units == 1
    finally:
        store.close()


def test_missing_parent_still_raises_job_error(tmp_path: Path) -> None:
    with pytest.raises(JobError, match="JOB_STORE_CORRUPT"):
        JobStore(tmp_path / "absent" / "jobs.sqlite3")


def test_failed_sqlite_connection_still_raises_job_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*_args, **_kwargs):
        raise sqlite3.OperationalError("cannot connect")

    monkeypatch.setattr(sqlite3, "connect", refuse)
    with pytest.raises(JobError, match="JOB_STORE_CORRUPT"):
        JobStore(tmp_path / "jobs.sqlite3")


def _open_job_store_after_barrier(
    db_path: Path, barrier: threading.Barrier, errors: list[Exception]
) -> None:
    barrier.wait()
    try:
        store = JobStore(db_path)
        store.close()
    except Exception as exc:
        errors.append(exc)


def test_concurrent_first_run_openings_succeed_without_corrupt_error(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "jobs.sqlite3"
    barrier = threading.Barrier(4)
    errors: list[Exception] = []
    threads = [
        threading.Thread(
            target=_open_job_store_after_barrier, args=(db_path, barrier, errors)
        )
        for _ in range(4)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert not errors
    assert stat.S_IMODE(db_path.stat().st_mode) == 0o600


def _make_job_symlink(tmp_path: Path) -> Path:
    target = tmp_path / "real.sqlite3"
    JobStore(target).close()
    link = tmp_path / "link.sqlite3"
    link.symlink_to(target)
    return link


def _make_job_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "jobs_dir"
    directory.mkdir()
    return directory


def _make_job_file(tmp_path: Path, name: str, mode: int) -> Path:
    path = tmp_path / name
    JobStore(path).close()
    os.chmod(path, mode)
    return path


_UNSAFE_JOB_PATHS = {
    "symlink": _make_job_symlink,
    "directory": _make_job_dir,
    "open_perms": lambda root: _make_job_file(root, "open_perms.sqlite3", 0o644),
    "wrong_uid": lambda root: _make_job_file(root, "wrong_uid.sqlite3", 0o600),
}


def _forbid_connect(*_args, **_kwargs):
    raise AssertionError("sqlite3.connect must not run on unsafe paths")


@pytest.mark.parametrize(
    "kind,expected_code",
    [
        ("symlink", "JOB_STORE_PATH_UNSAFE"),
        ("directory", "JOB_STORE_PATH_UNSAFE"),
        ("open_perms", "JOB_STORE_PERMISSIONS_TOO_OPEN"),
        ("wrong_uid", "JOB_STORE_OWNER_MISMATCH"),
    ],
)
def test_job_store_rejects_unsafe_paths_before_sqlite_connect(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str, expected_code: str
) -> None:
    path = _UNSAFE_JOB_PATHS[kind](tmp_path)
    if kind == "wrong_uid":
        monkeypatch.setattr(os, "getuid", lambda: os.lstat(path).st_uid + 1)
    monkeypatch.setattr(sqlite3, "connect", _forbid_connect)
    with pytest.raises(JobError, match=expected_code):
        JobStore(path)


@pytest.mark.parametrize(
    "mutation",
    [
        "DROP TABLE job_units",
        "DROP TABLE job_checkpoints; DROP TABLE job_units; "
        "DROP TABLE jobs; DROP TABLE job_store_meta",
        "CREATE TABLE extra (x TEXT)",
        "CREATE TRIGGER sqliteExtra AFTER INSERT ON jobs BEGIN SELECT 1; END",
        "CREATE VIEW extra_view AS SELECT job_id FROM jobs",
        "CREATE TRIGGER t AFTER INSERT ON jobs BEGIN SELECT 1; END",
        "CREATE INDEX extra_idx ON jobs(library_id)",
        "ALTER TABLE jobs RENAME COLUMN error_code TO err",
        "UPDATE job_store_meta SET schema_version=99",
        "DROP TABLE job_store_meta;"
        "CREATE TABLE job_store_meta (schema_version REAL NOT NULL);"
        "INSERT INTO job_store_meta VALUES (1.0)",
        "DROP TABLE job_units;"
        "CREATE TABLE job_units ("
        "job_id TEXT NOT NULL, unit_id TEXT NOT NULL, PRIMARY KEY(job_id, unit_id))",
        "DROP TABLE jobs;"
        "CREATE TABLE jobs ("
        "job_id TEXT PRIMARY KEY, library_id TEXT NOT NULL, state TEXT NOT NULL, "
        "total_units INTEGER NOT NULL, execution_id TEXT, error_code TEXT, "
        "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
        "updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)",
    ],
)
def test_job_store_rejects_adversarial_schema_mutations_and_preserves_bytes(
    tmp_path: Path, mutation: str
) -> None:
    db_path = tmp_path / "jobs.sqlite3"
    JobStore(db_path).close()
    before = _exec_script(db_path, mutation)
    with pytest.raises(JobError, match="JOB_STORE_SCHEMA_UNSUPPORTED"):
        JobStore(db_path)
    assert db_path.read_bytes() == before


def test_job_store_rejects_foreign_key_violation_and_preserves_bytes(
    tmp_path: Path,
) -> None:
    db_path, job_id = _create_populated_job_store(tmp_path)
    before = _exec_script(
        db_path,
        f"INSERT INTO job_checkpoints(job_id,unit_id,artifact_ref) "
        f"VALUES ('{job_id}','orphan-unit','art-orphan')",
    )
    with pytest.raises(JobError, match="JOB_STORE_CORRUPT"):
        JobStore(db_path)
    assert db_path.read_bytes() == before


@pytest.mark.parametrize(
    "tamper_sql",
    [
        "UPDATE jobs SET library_id='not-a-library-id'",
        "UPDATE jobs SET state='BOGUS'",
        "UPDATE jobs SET execution_id=NULL",
        "UPDATE jobs SET state='COMPLETE'",
        "DELETE FROM job_units WHERE unit_id='u2'",
        "UPDATE jobs SET state='PREPARING'",
        "UPDATE jobs SET state='QUEUED'",
        "UPDATE job_checkpoints SET artifact_ref=''",
        "INSERT INTO job_units(job_id,unit_id) SELECT job_id,'' FROM jobs;"
        "UPDATE jobs SET total_units=3",
    ],
)
def test_job_store_rejects_invalid_stored_rows_and_preserves_bytes(
    tmp_path: Path, tamper_sql: str
) -> None:
    db_path, _job_id = _create_populated_job_store(tmp_path)
    before = _exec_script(db_path, tamper_sql)
    with pytest.raises(JobError, match="JOB_STORE_DATA_INVALID"):
        JobStore(db_path)
    assert db_path.read_bytes() == before


def test_interrupted_job_requires_execution_id_on_reopen(tmp_path: Path) -> None:
    path, job_id = _create_populated_job_store(tmp_path)
    with closing(JobStore(path)) as store:
        store.transition(job_id, "INTERRUPTED_UNCERTAIN")
    with closing(JobStore(path)) as reopened:
        assert reopened.get(job_id).execution_id == "exec-1"

    before = _exec_script(path, "UPDATE jobs SET execution_id=NULL")
    with pytest.raises(JobError, match="JOB_STORE_DATA_INVALID"):
        JobStore(path).close()
    assert path.read_bytes() == before


def test_reader_can_reopen_completed_reuse_during_publication(tmp_path: Path) -> None:
    path = tmp_path / "jobs.sqlite3"
    with closing(JobStore(path)) as publisher:
        pending = publisher.begin_preparation(_LIB_ID)
        publisher.complete_reuse(pending, {"u1": "art-1"})
        with publisher.publication_guard(_LIB_ID), closing(JobStore(path)) as reader:
            job = reader.get(pending.job_id)
            assert job.state == "COMPLETE"
            assert job.execution_id is None
            assert reader.checkpoint_refs(job.job_id) == {"u1": "art-1"}


@pytest.mark.parametrize("references", [{"": "art"}, {"unit": ""}])
def test_invalid_reuse_cannot_leave_an_unreadable_store(tmp_path: Path, references) -> None:
    path = tmp_path / "jobs.sqlite3"
    store = JobStore(path)
    try:
        pending = store.begin_preparation(_LIB_ID)
        with pytest.raises(JobError, match="JOB_CHECKPOINT_INVALID"):
            store.complete_reuse(pending, references)
    finally:
        store.close()
    reopened = JobStore(path)
    try:
        assert reopened.get(pending.job_id) == pending
    finally:
        reopened.close()


def test_empty_error_code_cannot_leave_an_unreadable_store(tmp_path: Path) -> None:
    path = tmp_path / "jobs.sqlite3"
    store = JobStore(path)
    try:
        pending = store.begin_preparation(_LIB_ID)
        with pytest.raises(JobError, match="JOB_ERROR_CODE_INVALID"):
            store.transition(pending.job_id, "FAILED", error_code="")
    finally:
        store.close()
    reopened = JobStore(path)
    try:
        assert reopened.get(pending.job_id) == pending
    finally:
        reopened.close()
