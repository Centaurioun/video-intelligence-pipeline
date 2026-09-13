"""T1-T9 outcomes must match the licences the approved design actually grants."""
import unittest

from gate2.experiments import (
    EXPERIMENTS,
    LICENSE_IS_A_MECHANISM,
    ExperimentOutcome,
    run_experiment,
)
from gate2.workload import WorkloadSpec, generate


def fixture():
    return generate(WorkloadSpec(jobs=2, stages=2, artifact_bytes=16, cost_units=2,
                                 fault_position=1, seed=21))


class TestRegistry(unittest.TestCase):
    def test_all_nine_experiments_are_declared_in_order(self):
        self.assertEqual([e.experiment_id for e in EXPERIMENTS],
                         ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9"])

    def test_every_experiment_names_owner_fixture_and_oracle(self):
        for experiment in EXPERIMENTS:
            self.assertTrue(experiment.owner, msg=experiment.experiment_id)
            self.assertTrue(experiment.fixture_kind, msg=experiment.experiment_id)
            self.assertTrue(experiment.oracle, msg=experiment.experiment_id)
            self.assertTrue(experiment.licensed_on_fail, msg=experiment.experiment_id)


class TestLicences(unittest.TestCase):
    def test_a_pass_licenses_nothing(self):
        for experiment in EXPERIMENTS:
            outcome = run_experiment(experiment.experiment_id, fixture(),
                                     simpler_design_pass=True)
            self.assertIsNone(outcome.licensed_on_fail_points_to, msg=experiment.experiment_id)
            self.assertFalse(outcome.adoption)

    def test_t8_fail_means_not_needed_and_pass_licenses_nothing(self):
        failed = run_experiment("T8", fixture(), simpler_design_pass=False)
        self.assertEqual(failed.licensed_on_fail_points_to, "NOT_NEEDED_BY_GATE2")
        passed = run_experiment("T8", fixture(), simpler_design_pass=True)
        self.assertIsNone(passed.licensed_on_fail_points_to)

    def test_t4_fail_licenses_a_digest_bound_successor_attempt_not_a_scheduler(self):
        outcome = run_experiment("T4", fixture(), simpler_design_pass=False)
        self.assertEqual(outcome.licensed_on_fail_points_to, "DIGEST_BOUND_SUCCESSOR_ATTEMPT")
        self.assertNotIn(outcome.licensed_on_fail_points_to, LICENSE_IS_A_MECHANISM)

    def test_t3_fail_maps_to_no_mechanism(self):
        outcome = run_experiment("T3", fixture(), simpler_design_pass=False)
        self.assertEqual(outcome.licensed_on_fail_points_to, "NO_MECHANISM_MAPPED")

    def test_t6_fail_is_limb_conditional(self):
        limb_a = run_experiment("T6", fixture(), simpler_design_pass=False, limb="a")
        limb_b = run_experiment("T6", fixture(), simpler_design_pass=False, limb="b")
        self.assertEqual(limb_a.licensed_on_fail_points_to, "ENFORCE_EXISTING_SERIAL_RULE")
        self.assertEqual(limb_b.licensed_on_fail_points_to, "lease")

    def test_t6_requires_a_limb_when_it_fails(self):
        with self.assertRaises(ValueError):
            run_experiment("T6", fixture(), simpler_design_pass=False)

    def test_the_four_design_faithful_mechanism_licences_are_exact(self):
        expected = {"T1": "persistence", "T2": "cache", "T5": "retry-backoff",
                    "T7": "vector-persistence", "T9": "proxy-lifecycle"}
        for experiment_id, mechanism in expected.items():
            outcome = run_experiment(experiment_id, fixture(), simpler_design_pass=False)
            self.assertEqual(outcome.licensed_on_fail_points_to, mechanism)

    def test_every_emitted_licence_is_one_of_the_declared_tokens(self):
        allowed = set(LICENSE_IS_A_MECHANISM) | {
            "NOT_NEEDED_BY_GATE2", "NO_MECHANISM_MAPPED",
            "DIGEST_BOUND_SUCCESSOR_ATTEMPT", "ENFORCE_EXISTING_SERIAL_RULE",
        }
        for experiment in EXPERIMENTS:
            outcome = run_experiment(experiment.experiment_id, fixture(),
                                     simpler_design_pass=False,
                                     limb="b" if experiment.experiment_id == "T6" else None)
            self.assertIn(outcome.licensed_on_fail_points_to, allowed)


class TestOutcome(unittest.TestCase):
    def test_outcome_carries_an_artifact_digest_and_never_adopts(self):
        outcome = run_experiment("T5", fixture())
        self.assertEqual(len(outcome.artifact_digest), 64)
        self.assertFalse(outcome.adoption)

    def test_unknown_experiment_is_rejected(self):
        with self.assertRaises(KeyError):
            run_experiment("T99", fixture())

    def test_outcome_is_serialisable(self):
        self.assertIsInstance(run_experiment("T1", fixture()).to_dict(), dict)
