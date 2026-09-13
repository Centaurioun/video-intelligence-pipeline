"""S0-S9 steps run; BR-1/BR-2/BR-3/BR-9 are all reachable; runs are reproducible."""
import unittest

from gate2.runner import (
    IDENTITY_SURFACES,
    NON_IDENTITY_OBSERVATIONS,
    STEP_IDS,
    run_synthetic_protocol,
)
from gate2.workload import WorkloadSpec


def spec(**overrides):
    base = dict(jobs=3, stages=3, artifact_bytes=32, cost_units=2, fault_position=1,
                seed=41, repetitions=2)
    base.update(overrides)
    return WorkloadSpec(**base)


class TestSteps(unittest.TestCase):
    def test_all_ten_steps_are_executed_and_recorded(self):
        run = run_synthetic_protocol(spec())
        self.assertEqual(tuple(row["step"] for row in run["steps"]), STEP_IDS)

    def test_every_step_records_an_outcome(self):
        for row in run_synthetic_protocol(spec())["steps"]:
            self.assertTrue(row["outcome"], msg=row["step"])

    def test_step_s2_forced_invalid_reaches_BR3(self):
        run = run_synthetic_protocol(spec(), protocol_valid=False)
        self.assertEqual(run["disposition"]["disposition"], "BR-3")


class TestDeterminism(unittest.TestCase):
    def test_two_runs_agree_on_every_identity_surface(self):
        first, second = run_synthetic_protocol(spec()), run_synthetic_protocol(spec())
        for surface in IDENTITY_SURFACES:
            self.assertEqual(first["identity"][surface], second["identity"][surface],
                             msg=surface)

    def test_identity_surfaces_are_exactly_the_declared_set(self):
        self.assertEqual(IDENTITY_SURFACES,
                         ("fixture_digest", "freeze_digest", "projection_digest",
                          "disposition_digest", "measurement_set_digest", "attempt_id_vector"))

    def test_runtime_observations_are_outside_identity(self):
        self.assertEqual(NON_IDENTITY_OBSERVATIONS,
                         ("synthetic_cost_units", "wall_clock_seconds"))
        run = run_synthetic_protocol(spec())
        for name in NON_IDENTITY_OBSERVATIONS:
            self.assertIn(name, run["observations"])

    def test_run_reports_at_least_two_repetitions_and_a_distribution(self):
        run = run_synthetic_protocol(spec())
        self.assertGreaterEqual(run["repetitions"], 2)
        self.assertTrue(run["measurements"]["synthetic_cost_units"]["is_distribution"])


class TestBranchReachability(unittest.TestCase):
    def test_clean_negative_BR1_is_reachable(self):
        run = run_synthetic_protocol(spec())
        self.assertEqual(run["disposition"]["disposition"], "BR-1")
        self.assertFalse(run["disposition"]["mechanism_eligible"])
        self.assertTrue(all(row["adoption"] is False
                            for row in run["disposition"]["mechanisms"]))

    def test_BR9_is_reachable_when_upstream_bindings_are_not_frozen(self):
        run = run_synthetic_protocol(spec(), upstream_bindings_frozen=False)
        self.assertEqual(run["disposition"]["disposition"], "BR-9")

    def test_BR2_is_reachable_on_a_denied_policy(self):
        run = run_synthetic_protocol(spec(), policy_decision="DENY")
        self.assertEqual(run["disposition"]["disposition"], "BR-2")


class TestProjection(unittest.TestCase):
    def test_projection_rebuild_reproduces_state_and_keeps_records(self):
        run = run_synthetic_protocol(spec())
        self.assertEqual(run["rebuild"]["projection_digest"], run["identity"]["projection_digest"])
        self.assertTrue(run["rebuild"]["records_unchanged"])

    def test_projection_rebuild_carries_the_parked_marker(self):
        self.assertIn("UPSTREAM_PARKED_DEP-4",
                      run_synthetic_protocol(spec())["rebuild"]["markers"])

    def test_metaguard_passes_for_the_sealed_protocol(self):
        run = run_synthetic_protocol(spec())
        self.assertTrue(run["metaguard"]["reachable"])

    def test_fault_closure_register_is_reported(self):
        self.assertEqual(len(run_synthetic_protocol(spec())["branch_closure"]), 13)
