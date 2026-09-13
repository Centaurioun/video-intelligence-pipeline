"""Protocol inputs I1-I10, freeze sealing (I10) and preconditions P1-P8."""
import unittest

from gate2.protocol import ProtocolError, ProtocolInputs, check_preconditions

BINDINGS = {
    "shared_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
    "approved_design_blob": "0fee9ae94c1640e665edd98ac11305838fd099ec",
}


def inputs(**overrides):
    base = dict(
        workload_identity={"jobs": 4, "stages": 3, "artifact_bytes": 128},
        configuration_identity={"config_digest": "a" * 64, "tool_environment_digest": "b" * 64,
                                "producer": "deterministic_tool"},
        fault_capacity_protocol={"fault_class": "a", "boundary": "before_stage_start",
                                 "seed": 7, "repetitions": 2, "concurrency": 1},
        metric_definitions={"metric_id": "duplicate_work_count", "population_id": "targets"},
        experiment_bounds={"duplicate_work_count": 0},
        classification_rule={"duplicate_work_count": "C4-concurrency"},
        evidence_class_declaration={"duplicate_work_count": "MEASURED"},
        run_attempt_identity={"run_id": "run_gate2_synth_1",
                              "attempt_id": "attempt_gate2_synth_1"},
        policy_authority={"policy_decision_id": "policy_gate2_synth", "decision": "ALLOW"},
        bindings=BINDINGS,
    )
    base.update(overrides)
    return ProtocolInputs(**base)


class TestSeal(unittest.TestCase):
    def test_freeze_digest_is_deterministic_and_hex64(self):
        first = inputs().seal().freeze_digest
        second = inputs().seal().freeze_digest
        self.assertEqual(first, second)
        self.assertEqual(len(first), 64)
        self.assertTrue(all(c in "0123456789abcdef" for c in first))

    def test_seal_ignores_field_insertion_order(self):
        a = inputs().seal().freeze_digest
        b = inputs(workload_identity={"artifact_bytes": 128, "stages": 3, "jobs": 4}).seal().freeze_digest
        self.assertEqual(a, b)

    def test_any_input_change_changes_the_seal(self):
        a = inputs().seal().freeze_digest
        b = inputs(experiment_bounds={"duplicate_work_count": 1}).seal().freeze_digest
        self.assertNotEqual(a, b)

    def test_verify_seal_accepts_the_original_payload(self):
        sealed = inputs().seal()
        self.assertTrue(sealed.verify({}))

    def test_verify_seal_rejects_a_tampered_input(self):
        sealed = inputs().seal()
        with self.assertRaises(ProtocolError):
            sealed.verify({"workload_identity": {"jobs": 5, "stages": 3, "artifact_bytes": 128}})

    def test_verify_seal_rejects_an_unknown_input(self):
        sealed = inputs().seal()
        with self.assertRaises(ProtocolError):
            sealed.verify({"not_an_input": {}})

    def test_placeholder_input_is_rejected(self):
        with self.assertRaises(ProtocolError):
            inputs(classification_rule={"x": "TODO"}).seal()

    def test_null_input_is_rejected(self):
        with self.assertRaises(ProtocolError):
            inputs(metric_definitions={"metric_id": None}).seal()

    def test_mechanism_preselection_is_rejected(self):
        with self.assertRaises(ProtocolError):
            inputs(classification_rule={"note": "adopt redis for durability"}).seal()

    def test_invalid_evidence_class_is_rejected(self):
        with self.assertRaises(ProtocolError):
            inputs(evidence_class_declaration={"duplicate_work_count": "BR-1"}).seal()


class TestPreconditions(unittest.TestCase):
    def test_all_preconditions_hold_when_upstream_bindings_are_frozen(self):
        sealed = inputs(upstream_bindings_frozen=True).seal()
        result = check_preconditions(sealed)
        self.assertTrue(result.all_met, msg=f"unmet={result.unmet}")

    def test_p6_is_unmet_when_upstream_bindings_are_not_frozen(self):
        result = check_preconditions(inputs(upstream_bindings_frozen=False).seal())
        self.assertIn("P6", result.unmet)
        self.assertFalse(result.all_met)

    def test_p4_is_unmet_without_a_bound_policy_decision(self):
        result = check_preconditions(
            inputs(policy_authority={}, upstream_bindings_frozen=True).seal())
        self.assertIn("P4", result.unmet)

    def test_p4_is_met_by_a_denied_decision_so_that_BR2_stays_reachable(self):
        result = check_preconditions(
            inputs(policy_authority={"policy_decision_id": "p", "decision": "DENY"},
                   upstream_bindings_frozen=True).seal())
        self.assertNotIn("P4", result.unmet)

    def test_p5_is_unmet_without_a_numeric_bound(self):
        result = check_preconditions(
            inputs(experiment_bounds={}, upstream_bindings_frozen=True).seal())
        self.assertIn("P5", result.unmet)

    def test_p8_is_unmet_above_the_resource_ceiling(self):
        result = check_preconditions(
            inputs(fault_capacity_protocol={"fault_class": "a", "boundary": "b", "seed": 1,
                                            "repetitions": 1, "concurrency": 2},
                   upstream_bindings_frozen=True).seal())
        self.assertIn("P8", result.unmet)


class TestRemainingPreconditions(unittest.TestCase):
    """P1, P2, P3 and P7 must be exercisable, not merely hardcoded."""

    def test_p1_is_unmet_without_a_workload_identity(self):
        self.assertIn("P1", check_preconditions(inputs(workload_identity={}).seal()).unmet)

    def test_p2_is_unmet_without_a_configuration_identity(self):
        self.assertIn("P2", check_preconditions(inputs(configuration_identity={}).seal()).unmet)

    def test_p3_is_unmet_without_an_integer_seed_and_a_repetition(self):
        result = check_preconditions(inputs(
            fault_capacity_protocol={"fault_class": "a", "boundary": "b",
                                     "seed": "not-an-int", "repetitions": 0,
                                     "concurrency": 1}).seal())
        self.assertIn("P3", result.unmet)

    def test_p7_is_unmet_for_a_non_deterministic_producer(self):
        result = check_preconditions(inputs(
            configuration_identity={"config_digest": "a" * 64,
                                    "tool_environment_digest": "b" * 64,
                                    "producer": "model"}).seal())
        self.assertIn("P7", result.unmet)

    def test_an_ordinary_word_containing_lease_is_not_preselection(self):
        sealed = inputs(classification_rule={"note": "initial release"}).seal()
        self.assertEqual(len(sealed.freeze_digest), 64)

    def test_the_concurrency_ceiling_has_a_single_authority(self):
        import gate2
        from gate2 import protocol
        self.assertIs(protocol.MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT,
                      gate2.MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT)
