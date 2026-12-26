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


def test_job_store_default_open_runs_integrity_checks_and_fast_open_skips_them(tmp_path, monkeypatch):
    import sqlite3

    path = tmp_path / "jobs.sqlite3"
    seed = JobStore(path)
    lib_id = "lib_" + "9" * 32
    job = seed.create_job(lib_id, unit_ids=("unit-1", "unit-2"))
    seed.transition(job.job_id, "RUNNING", execution_id="exec-fast-1")
    seed.checkpoint(job.job_id, "unit-1", artifact_ref="art-1")
    seed.close()

    traced_default: list[str] = []
    real_connect = sqlite3.connect

    def tracing_connect(*args, **kwargs):
        conn = real_connect(*args, **kwargs)
        conn.set_trace_callback(traced_default.append)
        return conn

    monkeypatch.setattr("vip_fvs.personal_library_jobs.sqlite3.connect", tracing_connect)
    default_store = JobStore(path)
    try:
        assert default_store.latest(lib_id).job_id == job.job_id
    finally:
        default_store.close()
    assert any("PRAGMA quick_check" in sql for sql in traced_default)
    assert any("PRAGMA foreign_key_check" in sql for sql in traced_default)

    traced_fast: list[str] = []

    def tracing_connect_fast(*args, **kwargs):
        conn = real_connect(*args, **kwargs)
        conn.set_trace_callback(traced_fast.append)
        return conn

    monkeypatch.setattr("vip_fvs.personal_library_jobs.sqlite3.connect", tracing_connect_fast)
    fast_store = JobStore(path, verify_integrity=False, read_only=True)
    try:
        latest = fast_store.latest(lib_id)
        assert latest is not None
        assert latest.job_id == job.job_id
        assert latest.completed_unit_ids == ("unit-1",)
        assert not any("PRAGMA quick_check" in sql for sql in traced_fast)
        assert not any("PRAGMA foreign_key_check" in sql for sql in traced_fast)
        assert not any("BEGIN IMMEDIATE" in sql for sql in traced_fast)
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            fast_store.create_job("lib_" + "8" * 32, unit_ids=("unit-3",))
    finally:
        fast_store.close()


def test_job_store_fast_open_guards_schema_missing_symlink_and_writable_skip(tmp_path):
    import sqlite3

    path = tmp_path / "jobs.sqlite3"
    with pytest.raises(ValueError, match="READ_ONLY_REQUIRED_TO_SKIP_INTEGRITY"):
        JobStore(path, verify_integrity=False, read_only=False)

    with pytest.raises(JobError, match="JOB_STORE_CORRUPT"):
        JobStore(path, verify_integrity=False, read_only=True)
    assert not path.exists()

    JobStore(path).close()
    link = tmp_path / "jobs-link.sqlite3"
    link.symlink_to(path)
    with pytest.raises(JobError, match="JOB_STORE_CORRUPT"):
        JobStore(link, verify_integrity=False, read_only=True)

    conn = sqlite3.connect(path)
    conn.execute("UPDATE job_store_meta SET schema_version = 99")
    conn.commit()
    conn.close()
    with pytest.raises(JobError, match="JOB_STORE_SCHEMA_UNSUPPORTED"):
        JobStore(path, verify_integrity=False, read_only=True)

