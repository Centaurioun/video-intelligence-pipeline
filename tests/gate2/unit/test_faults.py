"""Deterministic fault injectors; no wall-clock, no sleeping, no thread races."""
import unittest

from gate2.faults import (
    FAULT_CLASSES,
    HARNESSED,
    NOT_YET_HARNESSED,
    UNREACHABLE_TODAY,
    FaultClass,
    InjectionError,
    inject,
)


class TestTaxonomy(unittest.TestCase):
    def test_the_approved_thirteen_classes_exist(self):
        self.assertEqual(len(FAULT_CLASSES), 13)
        self.assertEqual(FAULT_CLASSES[0], FaultClass.A_BEFORE_STAGE_START)
        self.assertEqual(FAULT_CLASSES[-1], FaultClass.M_REFERENTIAL_DIVERGENCE)

    def test_the_three_registers_are_disjoint_and_complete(self):
        harnessed = set(HARNESSED)
        not_yet = set(NOT_YET_HARNESSED)
        unreachable = set(UNREACHABLE_TODAY)
        self.assertTrue(harnessed.isdisjoint(not_yet))
        self.assertTrue(harnessed.isdisjoint(unreachable))
        self.assertTrue(not_yet.isdisjoint(unreachable))
        self.assertEqual(harnessed | not_yet | unreachable, set(FAULT_CLASSES))

    def test_structurally_unreachable_classes_are_recorded(self):
        self.assertIn(FaultClass.D_RETRY_FAILED_JOB, UNREACHABLE_TODAY)
        self.assertIn(FaultClass.G_PROJECTION_REBUILD, UNREACHABLE_TODAY)
        self.assertIn(FaultClass.L_CONCURRENT_WRITER, UNREACHABLE_TODAY)

    def test_live_injection_classes_are_not_structurally_excluded(self):
        self.assertIn(FaultClass.B_DURING_ATTEMPT, NOT_YET_HARNESSED)
        self.assertIn(FaultClass.C_PARTIAL_ARTIFACT, NOT_YET_HARNESSED)


class TestInjection(unittest.TestCase):
    def test_before_stage_start_blocks_without_mutation(self):
        result = inject(FaultClass.A_BEFORE_STAGE_START, {})
        self.assertEqual(result.fault_class, FaultClass.A_BEFORE_STAGE_START)
        self.assertEqual(result.disposition, "BLOCKED_PREREQUISITE")
        self.assertFalse(result.mutated)
        self.assertTrue(result.detected)

    def test_repeated_idempotency_key_reports_no_mutation(self):
        result = inject(FaultClass.E_REPEATED_IDEMPOTENCY_KEY, {"second_submission": True})
        self.assertEqual(result.disposition, "EQUAL_NO_MUTATION")
        self.assertFalse(result.mutated)

    def test_restart_reconstruction_matches_across_processes(self):
        result = inject(FaultClass.F_RESTART_RECONSTRUCTION,
                        {"decision_vector_a": ["allow", "block"], "decision_vector_b": ["allow", "block"]})
        self.assertEqual(result.disposition, "MATCHED")
        self.assertFalse(result.detected)

    def test_restart_reconstruction_detects_divergence(self):
        result = inject(FaultClass.F_RESTART_RECONSTRUCTION,
                        {"decision_vector_a": ["allow"], "decision_vector_b": ["block"]})
        self.assertTrue(result.detected)

    def test_interrupted_recovery_is_visible_when_not_swallowed(self):
        self.assertTrue(inject(FaultClass.H_INTERRUPTED_RECOVERY,
                               {"recovery_swallowed": False}).detected)

    def test_a_swallowed_recovery_failure_is_a_false_success(self):
        self.assertTrue(inject(FaultClass.H_INTERRUPTED_RECOVERY,
                               {"recovery_swallowed": True}).false_success)

    def test_corrupt_at_rest_is_detected(self):
        self.assertTrue(inject(FaultClass.I_CORRUPT_AT_REST, {"payload": "{truncated"}).detected)

    def test_post_success_invalidation_rejects_an_illegal_skip(self):
        result = inject(FaultClass.J_POST_SUCCESS_INVALIDATION, {"chain": ["AVAILABLE", "CLEANED"]})
        self.assertEqual(result.disposition, "ILLEGAL_TRANSITION")
        self.assertTrue(result.detected)

    def test_post_success_invalidation_accepts_a_legal_chain(self):
        result = inject(FaultClass.J_POST_SUCCESS_INVALIDATION,
                        {"chain": ["AVAILABLE", "QUARANTINED", "CLEANUP_PENDING", "CLEANED"]})
        self.assertEqual(result.disposition, "ADVANCED")
        self.assertFalse(result.detected)

    def test_identity_drift_is_detected(self):
        result = inject(FaultClass.K_IDENTITY_DRIFT,
                        {"sealed_digest": "a" * 64, "observed_digest": "b" * 64})
        self.assertTrue(result.detected)

    def test_referential_divergence_is_detected_and_parked(self):
        result = inject(FaultClass.M_REFERENTIAL_DIVERGENCE,
                        {"attempts": [{"attempt_id": "attempt_a"}],
                         "referenced_attempt_ids": ["attempt_ghost"]})
        self.assertEqual(result.divergent_attempt_ids, ("attempt_ghost",))
        self.assertIn("UPSTREAM_PARKED_DEP-10", result.markers)

    def test_referential_consistency_reports_no_divergence(self):
        result = inject(FaultClass.M_REFERENTIAL_DIVERGENCE,
                        {"attempts": [{"attempt_id": "attempt_a"}],
                         "referenced_attempt_ids": ["attempt_a"]})
        self.assertEqual(result.divergent_attempt_ids, ())
        self.assertFalse(result.detected)

    def test_unreachable_class_refuses_to_run_rather_than_passing(self):
        with self.assertRaises(InjectionError):
            inject(FaultClass.D_RETRY_FAILED_JOB, {})

    def test_not_yet_harnessed_class_refuses_to_run(self):
        with self.assertRaises(InjectionError):
            inject(FaultClass.B_DURING_ATTEMPT, {})

    def test_injection_is_repeatable(self):
        first = inject(FaultClass.I_CORRUPT_AT_REST, {"payload": "{truncated"})
        second = inject(FaultClass.I_CORRUPT_AT_REST, {"payload": "{truncated"})
        self.assertEqual(first.to_dict(), second.to_dict())


class TestFaultRobustness(unittest.TestCase):
    """Non-adversarial payloads must not be reported as detected."""

    def test_negative_direction_for_corrupt_at_rest(self):
        result = inject(FaultClass.I_CORRUPT_AT_REST, {"payload": '{"ok": 1}'})
        self.assertFalse(result.detected)
        self.assertEqual(result.disposition, "ACCEPTED")

    def test_negative_direction_for_identity_drift(self):
        result = inject(FaultClass.K_IDENTITY_DRIFT,
                        {"sealed_digest": "a" * 64, "observed_digest": "a" * 64})
        self.assertFalse(result.detected)
        self.assertEqual(result.disposition, "EQUAL")

    def test_negative_direction_for_repeated_idempotency_key(self):
        result = inject(FaultClass.E_REPEATED_IDEMPOTENCY_KEY, {"second_submission": False})
        self.assertFalse(result.detected)
        self.assertEqual(result.disposition, "FIRST_SUBMISSION")

    def test_class_a_admits_when_the_predecessor_succeeded(self):
        result = inject(FaultClass.A_BEFORE_STAGE_START, {"predecessor_succeeded": True})
        self.assertEqual(result.disposition, "ADMITTED")
        self.assertFalse(result.detected)

    def test_inject_accepts_a_string_class_and_coerces_it(self):
        result = inject("i", {"payload": "{truncated"})
        self.assertIs(result.fault_class, FaultClass.I_CORRUPT_AT_REST)
        self.assertEqual(result.to_dict()["fault_class"], "i")

    def test_inject_rejects_an_unknown_class_with_InjectionError(self):
        with self.assertRaises(InjectionError):
            inject("zz", {})

    def test_builder_registry_equals_harnessed_asserted_from_a_test(self):
        # Asserted from a test so the guard survives `python -O`.
        from gate2.faults import _BUILDERS
        self.assertEqual(set(_BUILDERS), set(HARNESSED))

    def test_class_h_models_a_swallowed_failure_as_an_undetected_false_success(self):
        result = inject(FaultClass.H_INTERRUPTED_RECOVERY, {"recovery_swallowed": True})
        self.assertTrue(result.false_success)
        self.assertFalse(result.detected)
