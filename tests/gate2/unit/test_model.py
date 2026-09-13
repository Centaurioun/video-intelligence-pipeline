"""Gate-2 synthetic job/attempt/projection model and restart-recovery predicates."""
import unittest

from gate2.model import (
    Attempt,
    JobLedger,
    LogicalJob,
    detect_referential_divergence,
    rebuild_projection,
    recovery_predicates,
)


def job(stage="extract"):
    return LogicalJob(run_id="run_gate2_synth_1", stage=stage,
                      input_digest="a" * 64, config_digest="b" * 64,
                      tool_environment_digest="c" * 64, target_set_digest="d" * 64)


def ledger_with(stage_status="SUCCEEDED", planned=1, stage="extract", **attempt_kwargs):
    ledger = JobLedger(planned=planned)
    ledger.record(Attempt.for_job(job(stage), stage_status=stage_status, **attempt_kwargs))
    return ledger


class TestIdentity(unittest.TestCase):
    def test_two_attempts_of_one_logical_job_share_the_key_not_the_id(self):
        first = Attempt.for_job(job())
        second = Attempt.for_job(job(), retry_of=first.attempt_id)
        self.assertEqual(first.idempotency_key, second.idempotency_key)
        self.assertNotEqual(first.attempt_id, second.attempt_id)

    def test_target_set_digest_survives_serialization(self):
        self.assertEqual(Attempt.for_job(job()).to_dict()["target_set_digest"], "d" * 64)

    def test_error_class_and_sealed_survive_serialization(self):
        row = Attempt.for_job(job(), error_class="TRANSIENT_IO").to_dict()
        self.assertEqual(row["error_class"], "TRANSIENT_IO")
        self.assertIn("sealed", row)


class TestRetrySemantics(unittest.TestCase):
    def test_legal_retry(self):
        previous = Attempt.for_job(job(), stage_status="FAILED", error_class="TRANSIENT_IO")
        candidate = Attempt.for_job(job(), retry_of=previous.attempt_id,
                                    error_class="TRANSIENT_IO")
        self.assertTrue(candidate.is_legal_retry_of(previous))

    def test_retry_of_a_non_transient_failure_is_illegal(self):
        previous = Attempt.for_job(job(), stage_status="FAILED", error_class="POLICY_DENIED")
        candidate = Attempt.for_job(job(), retry_of=previous.attempt_id,
                                    error_class="POLICY_DENIED")
        self.assertFalse(candidate.is_legal_retry_of(previous))

    def test_retry_chaining_is_illegal(self):
        first = Attempt.for_job(job(), stage_status="FAILED", error_class="TRANSIENT_IO")
        second = Attempt.for_job(job(), retry_of=first.attempt_id, error_class="TRANSIENT_IO")
        third = Attempt.for_job(job(), retry_of=second.attempt_id, error_class="TRANSIENT_IO")
        self.assertFalse(third.is_legal_retry_of(second))

    def test_retry_where_the_target_set_changed_is_illegal(self):
        previous = Attempt.for_job(job(), stage_status="FAILED", error_class="TRANSIENT_IO")
        other = LogicalJob(run_id="run_gate2_synth_1", stage="extract", input_digest="a" * 64,
                           config_digest="b" * 64, tool_environment_digest="c" * 64,
                           target_set_digest="e" * 64)
        candidate = Attempt.for_job(other, retry_of=previous.attempt_id,
                                    error_class="TRANSIENT_IO")
        self.assertFalse(candidate.is_legal_retry_of(previous))

    def test_parked_upstream_marker_is_recorded_on_a_retry(self):
        first = Attempt.for_job(job())
        self.assertIn("UPSTREAM_PARKED_DEP-2", Attempt.for_job(job(), retry_of=first.attempt_id).markers)


class TestLedgerPredicates(unittest.TestCase):
    def test_duplicate_work_is_detected(self):
        ledger = JobLedger(planned=2)
        ledger.record(Attempt.for_job(job(), stage_status="SUCCEEDED"))
        ledger.record(Attempt.for_job(job(), stage_status="SUCCEEDED"))
        self.assertEqual(ledger.duplicate_work_count(), 1)

    def test_incomplete_work_requires_conservation_plus_a_residual(self):
        ledger = JobLedger(planned=2)
        ledger.record(Attempt.for_job(job("s1"), stage_status="SUCCEEDED"))
        ledger.record(Attempt.for_job(job("s2"), stage_status="FAILED"))
        self.assertTrue(ledger.conservation_holds())
        self.assertTrue(ledger.has_incomplete_work())

    def test_unaccounted_residual_is_a_conservation_violation(self):
        ledger = JobLedger(planned=4)
        ledger.record(Attempt.for_job(job(), stage_status="SUCCEEDED"))
        self.assertFalse(ledger.conservation_holds())

    def test_orphan_and_inconsistent_artifacts_are_detected(self):
        ledger = JobLedger(planned=1)
        ledger.record(Attempt.for_job(job(), stage_status="SUCCEEDED"))
        ledger.declare_file("stray.tmp")
        ledger.declare_file("artifact-1")
        ledger.claim("artifact-1")
        self.assertEqual(ledger.orphan_files(), ("stray.tmp",))
        ledger.declare_inconsistent("artifact-2")
        self.assertEqual(ledger.inconsistent_artifacts(), ("artifact-2",))

    def test_referential_divergence_is_detected(self):
        attempts = [Attempt.for_job(job())]
        self.assertEqual(
            detect_referential_divergence(attempts, [attempts[0].attempt_id, "attempt_ghost"]),
            ("attempt_ghost",),
        )


class TestProjectionAndRecovery(unittest.TestCase):
    def test_projection_rebuild_is_deterministic(self):
        ledger = ledger_with(planned=2)
        self.assertEqual(rebuild_projection(ledger), rebuild_projection(ledger))

    def test_rebuild_does_not_mutate_retained_records(self):
        ledger = ledger_with()
        before = ledger.records_digest()
        rebuild_projection(ledger)
        self.assertEqual(ledger.records_digest(), before)

    def test_rebuild_marker_records_the_parked_upstream_dependency(self):
        self.assertIn("UPSTREAM_PARKED_DEP-4", rebuild_projection(ledger_with())["markers"])

    def test_all_six_recovery_predicates_hold_for_a_clean_ledger(self):
        ledger = ledger_with(planned=1)
        ledger.materialize()
        predicates = recovery_predicates(ledger)
        self.assertEqual(tuple(predicates), ("R-1", "R-2", "R-3", "R-4", "R-5", "R-6"))
        self.assertTrue(all(predicates.values()), msg=str(predicates))

    def test_r4_fails_when_conservation_breaks(self):
        ledger = JobLedger(planned=3)
        ledger.record(Attempt.for_job(job(), stage_status="SUCCEEDED"))
        self.assertFalse(recovery_predicates(ledger)["R-4"])

    def test_r3_fails_when_the_fault_is_an_absent_row(self):
        ledger = ledger_with(stage_status="FAILED")
        self.assertFalse(recovery_predicates(ledger)["R-3"])

    def test_r3_holds_when_the_fault_carries_its_error_record(self):
        ledger = ledger_with(stage_status="FAILED", error_class="TRANSIENT_IO")
        self.assertTrue(recovery_predicates(ledger)["R-3"])


class TestPredicateFalsification(unittest.TestCase):
    """Every R-predicate must be able to fail, and AR-5A must be guarded."""

    def test_r1_fails_on_a_duplicate_terminal_row(self):
        ledger = JobLedger(planned=1)
        attempt = Attempt.for_job(job(), stage_status="SUCCEEDED")
        ledger.record(attempt)
        ledger.record(attempt)
        self.assertFalse(recovery_predicates(ledger)["R-1"])

    def test_r2_fails_when_a_referenced_artifact_is_missing(self):
        ledger = JobLedger(planned=1)
        attempt = Attempt.for_job(job(), stage_status="SUCCEEDED")
        ledger.record(attempt)
        ledger.reference_artifact(attempt.attempt_id, "artifact-1")
        ledger.materialize()
        self.assertFalse(recovery_predicates(ledger)["R-2"])

    def test_r2_fails_when_a_rehash_disagrees_with_the_recorded_digest(self):
        ledger = JobLedger(planned=1)
        attempt = Attempt.for_job(job(), stage_status="SUCCEEDED")
        ledger.record(attempt)
        ledger.reference_artifact(attempt.attempt_id, "artifact-1")
        ledger.retain_artifact("artifact-1", "a" * 64)
        ledger.rehash_artifact("artifact-1", "b" * 64)
        ledger.materialize()
        self.assertFalse(recovery_predicates(ledger)["R-2"])

    def test_r2_holds_when_the_rehash_agrees(self):
        ledger = JobLedger(planned=1)
        attempt = Attempt.for_job(job(), stage_status="SUCCEEDED")
        ledger.record(attempt)
        ledger.reference_artifact(attempt.attempt_id, "artifact-1")
        ledger.retain_artifact("artifact-1", "a" * 64)
        ledger.rehash_artifact("artifact-1", "a" * 64)
        ledger.materialize()
        self.assertTrue(recovery_predicates(ledger)["R-2"])

    def test_r2_holds_for_an_explicitly_rebuildable_artifact(self):
        ledger = JobLedger(planned=1)
        attempt = Attempt.for_job(job(), stage_status="SUCCEEDED")
        ledger.record(attempt)
        ledger.reference_artifact(attempt.attempt_id, "artifact-1")
        ledger.declare_rebuildable("artifact-1")
        ledger.materialize()
        self.assertTrue(recovery_predicates(ledger)["R-2"])

    def test_r5_fails_before_materialization(self):
        self.assertFalse(recovery_predicates(ledger_with())["R-5"])

    def test_r5_fails_when_a_retained_record_changes_after_materialization(self):
        ledger = ledger_with(planned=1)
        ledger.materialize()
        self.assertTrue(recovery_predicates(ledger)["R-5"])
        ledger.record(Attempt.for_job(job("other"), stage_status="SUCCEEDED"))
        ledger.planned = 2
        self.assertFalse(recovery_predicates(ledger)["R-5"])

    def test_r6_fails_on_an_illegal_retention_skip(self):
        ledger = ledger_with()
        ledger.materialize()
        ledger.advance_retention("AVAILABLE")
        ledger.advance_retention("CLEANED")
        self.assertFalse(recovery_predicates(ledger)["R-6"])

    def test_r6_holds_for_a_legal_retention_chain(self):
        ledger = ledger_with()
        ledger.materialize()
        for status in ("AVAILABLE", "QUARANTINED", "CLEANUP_PENDING", "CLEANED"):
            ledger.advance_retention(status)
        self.assertTrue(recovery_predicates(ledger)["R-6"])

    def test_idempotency_key_excludes_target_set_digest(self):
        a = job("extract")
        b = LogicalJob(run_id=a.run_id, stage=a.stage, input_digest=a.input_digest,
                       config_digest=a.config_digest,
                       tool_environment_digest=a.tool_environment_digest,
                       target_set_digest="f" * 64)
        self.assertNotEqual(a.target_set_digest, b.target_set_digest)
        self.assertEqual(a.idempotency_key, b.idempotency_key)
