"""Deterministic synthetic workloads; no media, no Gate-0 stage bodies."""
import unittest

from gate2.workload import DIMENSIONS, WorkloadSpec, generate


def spec(**overrides):
    base = dict(jobs=4, stages=3, artifact_bytes=128, cost_units=5, fault_position=2, seed=11)
    base.update(overrides)
    return WorkloadSpec(**base)


class TestDeterminism(unittest.TestCase):
    def test_same_spec_yields_identical_fixture_digest(self):
        self.assertEqual(generate(spec()).fixture_digest, generate(spec()).fixture_digest)

    def test_different_seed_changes_the_digest(self):
        self.assertNotEqual(generate(spec()).fixture_digest,
                            generate(spec(seed=12)).fixture_digest)

    def test_declared_shape_is_honoured(self):
        fixture = generate(spec(jobs=3, stages=2, artifact_bytes=64, cost_units=1, fault_position=0))
        self.assertEqual(len(fixture.jobs), 3)
        for job in fixture.jobs:
            self.assertEqual(len(job.stages), 2)
            self.assertEqual(len(job.stages[0].artifact), 64)

    def test_declared_dimensions_are_exactly_the_approved_set(self):
        self.assertEqual(DIMENSIONS,
                         ("jobs", "stages", "artifact_bytes", "cost_units", "fault_position",
                          "concurrency", "repetitions"))

    def test_concurrency_above_the_resource_ceiling_is_rejected(self):
        with self.assertRaises(ValueError):
            generate(spec(jobs=2, stages=1, artifact_bytes=8, cost_units=1,
                          fault_position=0, concurrency=2))

    def test_scaling_law_is_declared(self):
        fixture = generate(spec(jobs=2, stages=2, artifact_bytes=16, cost_units=3, fault_position=1))
        self.assertEqual(fixture.scaling_law,
                         "linear_in_jobs_times_stages_times_artifact_bytes")

    def test_cost_is_synthetic_and_never_wall_clock(self):
        fixture = generate(spec(jobs=1, stages=1, artifact_bytes=8, cost_units=7, fault_position=0))
        self.assertEqual(fixture.jobs[0].stages[0].cost_units, 7)
        self.assertFalse(fixture.uses_wall_clock)

    def test_fault_position_must_index_a_declared_stage(self):
        with self.assertRaises(ValueError):
            generate(spec(stages=2, fault_position=5))

    def test_to_dict_is_stable(self):
        self.assertEqual(generate(spec()).to_dict(), generate(spec()).to_dict())


class TestSpecConstruction(unittest.TestCase):
    """An invalid spec must not be constructible, and the ceiling has one authority."""

    def test_an_over_ceiling_spec_cannot_be_constructed(self):
        with self.assertRaises(ValueError):
            WorkloadSpec(jobs=2, stages=1, artifact_bytes=8, cost_units=1,
                         fault_position=0, seed=1, concurrency=2)

    def test_concurrency_below_one_is_rejected_at_construction(self):
        for bad in (0, -1):
            with self.assertRaises(ValueError):
                WorkloadSpec(jobs=2, stages=1, artifact_bytes=8, cost_units=1,
                             fault_position=0, seed=1, concurrency=bad)

    def test_zero_jobs_is_rejected_at_construction(self):
        with self.assertRaises(ValueError):
            WorkloadSpec(jobs=0, stages=1, artifact_bytes=8, cost_units=1,
                         fault_position=0, seed=1)

    def test_the_concurrency_ceiling_has_a_single_authority(self):
        import gate2
        from gate2 import workload
        self.assertIs(workload.MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT,
                      gate2.MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT)
