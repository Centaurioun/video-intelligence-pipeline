import os
import sqlite3
import stat
import subprocess
import sys
import threading
from types import SimpleNamespace

import pytest

from vip_fvs.personal_library_jobs import (
    ExecutionObservation,
    JobError,
    JobStore,
    reconcile_interrupted_job,
)


def test_job_transition_and_checkpoint_are_transactional_and_progress_counts_completed(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    job = store.create_job("lib_" + "a" * 32, unit_ids=("unit-1", "unit-2", "unit-3"))
    store.transition(job.job_id, "RUNNING", execution_id="exec-generated-1")
    store.checkpoint(job.job_id, "unit-1", artifact_ref="artifact-generated-1")
    current = store.get(job.job_id)
    assert current.completed_units == 1
    assert current.progress == pytest.approx(1 / 3)
    store.close()

    reopened = JobStore(tmp_path / "jobs.sqlite3")
    persisted = reopened.get(job.job_id)
    assert persisted.completed_unit_ids == ("unit-1",)
    assert persisted.execution_id == "exec-generated-1"
    reopened.close()


def test_job_exposes_immutable_declared_units_for_adapter_binding(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    job = store.create_job("lib_" + "f" * 32, unit_ids=("unit-2", "unit-1"))
    assert hasattr(store, "declared_unit_ids"), "adapter needs the job's frozen unit declaration"
    assert store.declared_unit_ids(job.job_id) == ("unit-1", "unit-2")
    store.close()


def test_invalid_state_transition_is_rejected(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    job = store.create_job("lib_" + "b" * 32, unit_ids=("unit-1",))
    with pytest.raises(JobError, match="JOB_TRANSITION_INVALID"):
        store.transition(job.job_id, "COMPLETE")
    store.close()


def test_restart_reconciliation_requires_live_owner_observation(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    job = store.create_job("lib_" + "c" * 32, unit_ids=("unit-1", "unit-2"))
    store.transition(job.job_id, "RUNNING", execution_id="exec-generated-2")
    recovered = reconcile_interrupted_job(store, job.job_id, owner=None)
    assert recovered.state == "INTERRUPTED_UNCERTAIN"
    assert recovered.execution_id == "exec-generated-2"
    assert recovered.error_code == "LIVE_OWNERSHIP_UNCONFIRMED"
    store.close()


def test_reconciliation_only_retains_running_when_owner_confirms_same_execution(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    job = store.create_job("lib_" + "d" * 32, unit_ids=("unit-1",))
    store.transition(job.job_id, "RUNNING", execution_id="exec-generated-3")

    class GeneratedOwner:
        def inspect(self, job_id, execution_id):
            return ExecutionObservation(True, job_id, execution_id, running=True)

    recovered = reconcile_interrupted_job(store, job.job_id, owner=GeneratedOwner())
    assert recovered.state == "RUNNING"
    assert recovered.execution_id == "exec-generated-3"
    store.close()


def test_cancel_keeps_verified_completed_unit_checkpoints(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    job = store.create_job("lib_" + "e" * 32, unit_ids=("unit-1", "unit-2"))
    store.transition(job.job_id, "RUNNING", execution_id="exec-generated-4")
    store.checkpoint(job.job_id, "unit-1", artifact_ref="artifact-1")
    store.transition(job.job_id, "CANCELLING")
    class GeneratedStoppedOwner:
        def inspect(self, job_id, execution_id):
            return ExecutionObservation(True, job_id, execution_id, running=False)

    cancelled = store.complete_cancellation(job.job_id, GeneratedStoppedOwner())
    assert cancelled.completed_unit_ids == ("unit-1",)
    assert cancelled.completed_units == 1
    store.close()


def test_cancellation_requires_matching_execution_stop_evidence(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    job = store.create_job("lib_" + "3" * 32, unit_ids=("unit-1",))
    store.transition(job.job_id, "RUNNING", execution_id="exec-generated-7")
    store.transition(job.job_id, "CANCELLING")
    with pytest.raises(JobError, match="JOB_CANCELLATION_UNCONFIRMED"):
        class MismatchedOwner:
            def inspect(self, job_id, execution_id):
                return ExecutionObservation(True, job_id, "different-execution", running=False)
        store.complete_cancellation(job.job_id, MismatchedOwner())
    assert store.get(job.job_id).state == "CANCELLING"
    store.close()


def test_corrupt_job_database_is_not_reinitialized_or_overwritten(tmp_path):
    path = tmp_path / "jobs.sqlite3"
    path.write_bytes(b"not a sqlite database")
    os.chmod(path, 0o600)
    original = path.read_bytes()
    with pytest.raises(JobError, match="JOB_STORE_CORRUPT"):
        JobStore(path)
    assert path.read_bytes() == original


def test_failed_inflight_checkpoint_does_not_increment_progress(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    job = store.create_job("lib_" + "f" * 32, unit_ids=("unit-1", "unit-2"))
    store.transition(job.job_id, "RUNNING", execution_id="exec-generated-5")
    with pytest.raises(JobError, match="JOB_CHECKPOINT_INVALID"):
        store.checkpoint(job.job_id, "unit-1", artifact_ref="")
    assert store.get(job.job_id).completed_units == 0
    store.close()


def test_job_cannot_complete_until_every_unit_has_a_checkpoint(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    job = store.create_job("lib_" + "2" * 32, unit_ids=("unit-1", "unit-2"))
    store.transition(job.job_id, "RUNNING", execution_id="exec-generated-6")
    store.checkpoint(job.job_id, "unit-1", artifact_ref="artifact-1")
    with pytest.raises(JobError, match="JOB_COMPLETION_INCOMPLETE"):
        store.transition(job.job_id, "COMPLETE")
    store.close()


def test_checkpoint_rejects_undeclared_unit_id(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    job = store.create_job("lib_" + "4" * 32, unit_ids=("unit-1",))
    store.transition(job.job_id, "RUNNING", execution_id="exec-generated-8")
    with pytest.raises(JobError, match="JOB_CHECKPOINT_UNDECLARED_UNIT"):
        store.checkpoint(job.job_id, "invented-unit", artifact_ref="artifact")
    assert store.get(job.job_id).completed_units == 0
    store.close()


class StoppedOwner:
    def __init__(self, lifetime="ctrl-1", running=False, auth=True, exec_id=None):
        self.lifetime = lifetime
        self.running = running
        self.auth = auth
        self.exec_id = exec_id

    def inspect(self, job_id, execution_id):
        return ExecutionObservation(
            self.auth,
            job_id,
            self.exec_id if self.exec_id is not None else execution_id,
            running=self.running,
            controller_lifetime=self.lifetime,
        )


def _assert_reconciliation_refusals(store, job, lib_id):
    # Missing identity fields fail closed
    with pytest.raises(JobError, match="RECONCILIATION_IDENTITY_REQUIRED"):
        store.reconcile_interrupted(
            job.job_id, StoppedOwner(),
            library_id=None, execution_id="exec-recon-1", controller_lifetime="ctrl-1",
            lock_free_confirmed=True,
        )
    with pytest.raises(JobError, match="RECONCILIATION_IDENTITY_REQUIRED"):
        store.reconcile_interrupted(
            job.job_id, StoppedOwner(),
            library_id=lib_id, execution_id="exec-recon-1", controller_lifetime="",
            lock_free_confirmed=True,
        )

    # Lock not confirmed fails closed
    with pytest.raises(JobError, match="RECONCILIATION_LOCK_NOT_CONFIRMED"):
        store.reconcile_interrupted(
            job.job_id, StoppedOwner(),
            library_id=lib_id, execution_id="exec-recon-1", controller_lifetime="ctrl-1",
            lock_free_confirmed=False,
        )
    with pytest.raises(JobError, match="RECONCILIATION_LOCK_NOT_CONFIRMED"):
        store.reconcile_interrupted(
            job.job_id, StoppedOwner(),
            library_id=lib_id, execution_id="exec-recon-1", controller_lifetime="ctrl-1",
            lock_free_confirmed=True, preparation_lock_free=False,
        )

    # Owner missing / running / mismatched controller_lifetime fail closed
    with pytest.raises(JobError, match="RECONCILIATION_OWNER_UNCONFIRMED"):
        store.reconcile_interrupted(
            job.job_id, None,
            library_id=lib_id, execution_id="exec-recon-1", controller_lifetime="ctrl-1",
            lock_free_confirmed=True,
        )
    with pytest.raises(JobError, match="RECONCILIATION_OWNER_UNCONFIRMED"):
        store.reconcile_interrupted(
            job.job_id, StoppedOwner(running=True),
            library_id=lib_id, execution_id="exec-recon-1", controller_lifetime="ctrl-1",
            lock_free_confirmed=True,
        )
    with pytest.raises(JobError, match="RECONCILIATION_OWNER_UNCONFIRMED"):
        store.reconcile_interrupted(
            job.job_id, StoppedOwner(lifetime="stale-ctrl"),
            library_id=lib_id, execution_id="exec-recon-1", controller_lifetime="ctrl-1",
            lock_free_confirmed=True,
        )

    # Mismatched library_id fails closed
    with pytest.raises(JobError, match="RECONCILIATION_IDENTITY_MISMATCH"):
        store.reconcile_interrupted(
            job.job_id, StoppedOwner(),
            library_id="lib_" + "8" * 32, execution_id="exec-recon-1", controller_lifetime="ctrl-1",
            lock_free_confirmed=True,
        )


def test_reconcile_interrupted_requires_exact_identity_and_preserves_checkpoints(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    lib_id = "lib_" + "7" * 32
    job = store.create_job(lib_id, unit_ids=("unit-1", "unit-2"))
    store.transition(job.job_id, "RUNNING", execution_id="exec-recon-1")
    store.checkpoint(job.job_id, "unit-1", artifact_ref="artifact-1")
    interrupted = reconcile_interrupted_job(store, job.job_id, owner=None)
    assert interrupted.state == "INTERRUPTED_UNCERTAIN"
    assert interrupted.execution_id == "exec-recon-1"
    assert interrupted.error_code == "LIVE_OWNERSHIP_UNCONFIRMED"

    _assert_reconciliation_refusals(store, job, lib_id)
    assert store.get(job.job_id).state == "INTERRUPTED_UNCERTAIN"

    # Exact authenticated identity transitions to FAILED and preserves checkpoints
    reconciled = store.reconcile_interrupted(
        job.job_id, StoppedOwner(),
        library_id=lib_id, execution_id="exec-recon-1", controller_lifetime="ctrl-1",
        lock_free_confirmed=True, preparation_lock_free=True,
    )
    assert reconciled.state == "FAILED"
    assert reconciled.error_code == "RECONCILED_AFTER_INTERRUPTION"
    assert reconciled.execution_id == "exec-recon-1"
    assert reconciled.completed_unit_ids == ("unit-1",)
    assert store.checkpoint_refs(job.job_id) == {"unit-1": "artifact-1"}
    store.close()


def test_preparation_requires_active_owner_and_valid_unique_fingerprints(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    library_id = "lib_" + "8" * 32
    pending = store.begin_preparation(library_id)
    fingerprints = ("a" * 64, "b" * 64)

    with pytest.raises(JobError, match="INVALID_FINGERPRINTS"):
        store.finish_preparation(pending.job_id, pending.execution_id, ("not-a-fingerprint",))
    with pytest.raises(JobError, match="INVALID_FINGERPRINTS"):
        store.finish_preparation(pending.job_id, pending.execution_id, (fingerprints[0], fingerprints[0]))
    with pytest.raises(JobError, match="PREPARATION_NOT_ACTIVE"):
        store.finish_preparation(pending.job_id, "different-owner", fingerprints)

    queued = store.finish_preparation(pending.job_id, pending.execution_id, fingerprints)
    assert queued.state == "QUEUED"
    assert queued.total_units == 2
    assert queued.execution_id is None
    assert store.declared_unit_ids(pending.job_id) == tuple(sorted(fingerprints))
    store.close()


def test_complete_reuse_persists_exact_unit_references_and_completes_preparation(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    pending = store.begin_preparation("lib_" + "9" * 32)
    references = {"unit-b": "artifact-b", "unit-a": "artifact-a"}

    store.complete_reuse(pending, references)
    completed = store.get(pending.job_id)

    assert completed.state == "COMPLETE"
    assert completed.total_units == 2
    assert completed.completed_unit_ids == ("unit-a", "unit-b")
    assert completed.execution_id is None
    assert store.checkpoint_refs(pending.job_id) == references
    store.close()


def test_publication_guard_is_method_level_gate_for_unresolved_jobs(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    library_id = "lib_" + "a" * 32
    pending = store.begin_preparation(library_id)

    with pytest.raises(JobError, match="JOB_EXECUTION_UNRESOLVED"):
        with store.publication_guard(library_id):
            pass

    store.complete_reuse(pending, {"unit-a": "artifact-a"})
    with store.publication_guard(library_id):
        assert store.latest(library_id).state == "COMPLETE"
    store.close()


def _create_custom_job_db(path, *statements):
    conn = sqlite3.connect(path)
    try:
        for statement in statements:
            conn.executescript(statement)
        conn.commit()
    finally:
        conn.close()
    os.chmod(path, 0o600)


def _assert_open_fails_and_preserves_bytes(path, expected_code):
    before = path.read_bytes()
    with pytest.raises(JobError, match=expected_code):
        JobStore(path)
    assert path.read_bytes() == before


def test_in_memory_job_store_is_supported():
    store = JobStore(":memory:")
    try:
        job = store.create_job("lib_" + "1" * 32, unit_ids=("unit-1",))
        store.transition(job.job_id, "RUNNING", execution_id="exec-mem-1")
        store.checkpoint(job.job_id, "unit-1", artifact_ref="artifact-mem-1")
        assert store.get(job.job_id).completed_unit_ids == ("unit-1",)
    finally:
        store.close()


def test_new_job_store_is_private_under_permissive_umask(tmp_path):
    db = tmp_path / "jobs.sqlite3"
    prior_umask = os.umask(0o022)
    try:
        store = JobStore(db)
    finally:
        os.umask(prior_umask)
    try:
        assert stat.S_IMODE(db.stat().st_mode) == 0o600
    finally:
        store.close()


def test_concurrent_first_run_threads_succeed_without_corrupt_error(tmp_path):
    db = tmp_path / "jobs.sqlite3"
    worker_count = 8
    barrier = threading.Barrier(worker_count)
    errors = []

    def open_store():
        barrier.wait()
        try:
            store = JobStore(db)
            store.close()
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=open_store) for _ in range(worker_count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert not errors
    assert stat.S_IMODE(db.stat().st_mode) == 0o600
    verified = JobStore(db)
    verified.close()


def test_concurrent_first_run_processes_succeed_without_corrupt_error(tmp_path):
    db = tmp_path / "jobs.sqlite3"
    script = (
        "import sys; "
        "from vip_fvs.personal_library_jobs import JobStore; "
        "store = JobStore(sys.argv[1]); "
        "store.close()"
    )
    procs = [
        subprocess.Popen(
            [sys.executable, "-c", script, str(db)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for _ in range(4)
    ]
    outputs = [proc.communicate(timeout=15) for proc in procs]
    for proc, (stdout, stderr) in zip(procs, outputs):
        assert proc.returncode == 0, f"stdout={stdout!r} stderr={stderr!r}"
    assert stat.S_IMODE(db.stat().st_mode) == 0o600
    verified = JobStore(db)
    verified.close()


def test_job_store_rejects_symlink_and_preserves_target(tmp_path):
    target = tmp_path / "real_jobs.sqlite3"
    target.write_bytes(b"target-sentinel-bytes")
    os.chmod(target, 0o600)
    link = tmp_path / "jobs_link.sqlite3"
    link.symlink_to(target)

    with pytest.raises(JobError, match="JOB_STORE_PATH_UNSAFE"):
        JobStore(link)
    assert target.read_bytes() == b"target-sentinel-bytes"


def test_job_store_rejects_directory_and_fifo(tmp_path):
    directory = tmp_path / "jobs_dir"
    directory.mkdir()
    with pytest.raises(JobError, match="JOB_STORE_PATH_UNSAFE"):
        JobStore(directory)

    fifo = tmp_path / "jobs_fifo"
    os.mkfifo(fifo, 0o600)
    with pytest.raises(JobError, match="JOB_STORE_PATH_UNSAFE"):
        JobStore(fifo)


def test_job_store_rejects_wrong_owner_uid(tmp_path, monkeypatch):
    db = tmp_path / "jobs.sqlite3"
    JobStore(db).close()
    original = db.read_bytes()
    real_stat = os.lstat(db)
    fake_stat = SimpleNamespace(st_mode=real_stat.st_mode, st_uid=os.getuid() + 1)
    monkeypatch.setattr(os, "lstat", lambda _path: fake_stat)

    with pytest.raises(JobError, match="JOB_STORE_OWNER_MISMATCH"):
        JobStore(db)
    assert db.read_bytes() == original


def test_job_store_rejects_overly_open_permissions(tmp_path):
    db = tmp_path / "jobs.sqlite3"
    JobStore(db).close()
    os.chmod(db, 0o644)
    _assert_open_fails_and_preserves_bytes(db, "JOB_STORE_PERMISSIONS_TOO_OPEN")


@pytest.mark.parametrize("mutation", [
    "DROP TABLE job_checkpoints;",
    "CREATE TABLE extra (x TEXT);",
    "ALTER TABLE jobs RENAME COLUMN error_code TO err;",
    "CREATE INDEX extra_idx ON jobs(library_id);",
    "CREATE TRIGGER extra_trg AFTER INSERT ON jobs BEGIN SELECT 1; END;",
    "CREATE VIEW extra_view AS SELECT job_id FROM jobs;",
])
def test_adversarial_schema_mutations_rejected_without_altering_file(tmp_path, mutation):
    db = tmp_path / "jobs.sqlite3"
    JobStore(db).close()
    conn = sqlite3.connect(db)
    conn.executescript(mutation)
    conn.commit()
    conn.close()
    _assert_open_fails_and_preserves_bytes(db, "JOB_STORE_SCHEMA_UNSUPPORTED")


_CANONICAL_META = "CREATE TABLE job_store_meta (schema_version INTEGER NOT NULL); INSERT INTO job_store_meta VALUES (1);"
_CANONICAL_JOBS = """CREATE TABLE jobs (
    job_id TEXT PRIMARY KEY,
    library_id TEXT NOT NULL,
    state TEXT NOT NULL,
    total_units INTEGER NOT NULL CHECK(total_units > 0),
    execution_id TEXT,
    error_code TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);"""
_CANONICAL_CHECKPOINTS = """CREATE TABLE job_checkpoints (
    job_id TEXT NOT NULL,
    unit_id TEXT NOT NULL,
    artifact_ref TEXT NOT NULL,
    completed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(job_id, unit_id),
    FOREIGN KEY(job_id, unit_id) REFERENCES job_units(job_id, unit_id) ON DELETE CASCADE
);"""
_CANONICAL_UNITS = """CREATE TABLE job_units (
    job_id TEXT NOT NULL REFERENCES jobs(job_id) ON DELETE CASCADE,
    unit_id TEXT NOT NULL,
    PRIMARY KEY(job_id, unit_id)
);"""


@pytest.mark.parametrize("case,statements", [
    ("retyped_column", (
        _CANONICAL_META,
        _CANONICAL_JOBS.replace("total_units INTEGER NOT NULL", "total_units TEXT NOT NULL"),
        _CANONICAL_CHECKPOINTS,
        _CANONICAL_UNITS,
    )),
    ("missing_check_constraint", (
        _CANONICAL_META,
        _CANONICAL_JOBS.replace(" CHECK(total_units > 0)", ""),
        _CANONICAL_CHECKPOINTS,
        _CANONICAL_UNITS,
    )),
    ("dropped_primary_key", (
        _CANONICAL_META,
        _CANONICAL_JOBS.replace("job_id TEXT PRIMARY KEY", "job_id TEXT NOT NULL"),
        _CANONICAL_CHECKPOINTS,
        _CANONICAL_UNITS,
    )),
    ("dropped_checkpoint_foreign_key", (
        _CANONICAL_META,
        _CANONICAL_JOBS,
        _CANONICAL_CHECKPOINTS.replace(
            ",\n    FOREIGN KEY(job_id, unit_id) REFERENCES job_units(job_id, unit_id) ON DELETE CASCADE",
            "",
        ),
        _CANONICAL_UNITS,
    )),
    ("dropped_units_foreign_key", (
        _CANONICAL_META,
        _CANONICAL_JOBS,
        _CANONICAL_CHECKPOINTS,
        _CANONICAL_UNITS.replace(" REFERENCES jobs(job_id) ON DELETE CASCADE", ""),
    )),
    ("without_rowid", (
        _CANONICAL_META,
        _CANONICAL_JOBS[:-1] + " WITHOUT ROWID;",
        _CANONICAL_CHECKPOINTS,
        _CANONICAL_UNITS,
    )),
    ("real_schema_version", (
        "CREATE TABLE job_store_meta (schema_version REAL NOT NULL); INSERT INTO job_store_meta VALUES (1.0);",
        _CANONICAL_JOBS,
        _CANONICAL_CHECKPOINTS,
        _CANONICAL_UNITS,
    )),
    ("unsupported_schema_version", (
        "CREATE TABLE job_store_meta (schema_version INTEGER NOT NULL); INSERT INTO job_store_meta VALUES (2);",
        _CANONICAL_JOBS,
        _CANONICAL_CHECKPOINTS,
        _CANONICAL_UNITS,
    )),
])
def test_adversarial_ddl_mutations_rejected_without_altering_file(tmp_path, case, statements):
    db = tmp_path / f"{case}.sqlite3"
    _create_custom_job_db(db, *statements)
    _assert_open_fails_and_preserves_bytes(db, "JOB_STORE_SCHEMA_UNSUPPORTED")


_VALID_LIB = "lib_" + "a" * 32


@pytest.mark.parametrize("case,tamper_sql,expected_code", [
    (
        "invalid_library_id",
        "INSERT INTO jobs(job_id,library_id,state,total_units) VALUES('job_1','bad-lib','QUEUED',1);"
        "INSERT INTO job_units(job_id,unit_id) VALUES('job_1','u1');",
        "JOB_STORE_DATA_INVALID",
    ),
    (
        "unknown_state",
        f"INSERT INTO jobs(job_id,library_id,state,total_units) VALUES('job_1','{_VALID_LIB}','BOGUS',1);"
        "INSERT INTO job_units(job_id,unit_id) VALUES('job_1','u1');",
        "JOB_STORE_DATA_INVALID",
    ),
    (
        "non_positive_total_units",
        "PRAGMA ignore_check_constraints=ON;"
        f"INSERT INTO jobs(job_id,library_id,state,total_units) VALUES('job_1','{_VALID_LIB}','PREPARING',0);",
        "JOB_STORE_CORRUPT",
    ),
    (
        "non_integer_total_units",
        f"INSERT INTO jobs(job_id,library_id,state,total_units) VALUES('job_1','{_VALID_LIB}','PREPARING','bad');",
        "JOB_STORE_DATA_INVALID",
    ),
    (
        "empty_unit_id",
        f"INSERT INTO jobs(job_id,library_id,state,total_units) VALUES('job_1','{_VALID_LIB}','QUEUED',1);"
        "INSERT INTO job_units(job_id,unit_id) VALUES('job_1','');",
        "JOB_STORE_DATA_INVALID",
    ),
    (
        "empty_artifact_ref",
        f"INSERT INTO jobs(job_id,library_id,state,total_units) VALUES('job_1','{_VALID_LIB}','RUNNING',1);"
        "INSERT INTO job_units(job_id,unit_id) VALUES('job_1','u1');"
        "INSERT INTO job_checkpoints(job_id,unit_id,artifact_ref) VALUES('job_1','u1','');",
        "JOB_STORE_DATA_INVALID",
    ),
    (
        "inconsistent_unit_count",
        f"INSERT INTO jobs(job_id,library_id,state,total_units) VALUES('job_1','{_VALID_LIB}','QUEUED',2);"
        "INSERT INTO job_units(job_id,unit_id) VALUES('job_1','u1');",
        "JOB_STORE_DATA_INVALID",
    ),
    (
        "inconsistent_complete_checkpoint_count",
        f"INSERT INTO jobs(job_id,library_id,state,total_units) VALUES('job_1','{_VALID_LIB}','COMPLETE',2);"
        "INSERT INTO job_units(job_id,unit_id) VALUES('job_1','u1'),('job_1','u2');"
        "INSERT INTO job_checkpoints(job_id,unit_id,artifact_ref) VALUES('job_1','u1','art-1');",
        "JOB_STORE_DATA_INVALID",
    ),
    (
        "preparing_with_units",
        f"INSERT INTO jobs(job_id,library_id,state,total_units) VALUES('job_1','{_VALID_LIB}','PREPARING',1);"
        "INSERT INTO job_units(job_id,unit_id) VALUES('job_1','u1');",
        "JOB_STORE_DATA_INVALID",
    ),
    (
        "foreign_key_orphan_unit",
        "PRAGMA foreign_keys=OFF;"
        "INSERT INTO job_units(job_id,unit_id) VALUES('missing_job','u1');",
        "JOB_STORE_CORRUPT",
    ),
])
def test_stored_row_tampering_rejected_without_altering_file(tmp_path, case, tamper_sql, expected_code):
    db = tmp_path / f"{case}.sqlite3"
    JobStore(db).close()
    conn = sqlite3.connect(db)
    conn.executescript(tamper_sql)
    conn.commit()
    conn.close()
    _assert_open_fails_and_preserves_bytes(db, expected_code)
