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
    assert recovered.execution_id is None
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
