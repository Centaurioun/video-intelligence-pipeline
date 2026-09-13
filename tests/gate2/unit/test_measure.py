"""Measurement capture distinguishes MEASURED, NOT_OBSERVED and disposition."""
import unittest

from gate2.measure import NOT_OBSERVED, Measurement, MeasurementSet


def measured(metric_id, value, unit="count"):
    return Measurement.measured(metric_id=metric_id, value=value, unit=unit,
                                derivation="synthetic ledger")


class TestMeasurement(unittest.TestCase):
    def test_measured_carries_identity_and_evidence_class(self):
        measurement = measured("duplicate_work_count", 0)
        self.assertEqual(measurement.value, 0)
        self.assertEqual(measurement.evidence_class, "MEASURED")
        self.assertEqual(measurement.to_dict()["derivation"], "synthetic ledger")

    def test_not_observed_is_a_status_not_an_evidence_class(self):
        measurement = Measurement.not_observed(
            metric_id="contention_at_concurrency_gt_1",
            reason="no per-run aggregate accounting surface is available")
        self.assertIs(measurement.value, NOT_OBSERVED)
        self.assertIsNone(measurement.evidence_class)
        self.assertIsNone(measurement.to_dict()["value"])

    def test_decision_label_cannot_masquerade_as_a_measurement(self):
        with self.assertRaises(ValueError):
            Measurement.measured(metric_id="m", value=1, unit="count",
                                 derivation="d", evidence_class="BR-1")
        with self.assertRaises(ValueError):
            Measurement.measured(metric_id="m", value=1, unit="count",
                                 derivation="d", evidence_class="NOT_OBSERVED")

    def test_derivation_is_required(self):
        with self.assertRaises(ValueError):
            Measurement.measured(metric_id="m", value=1, unit="count", derivation="")

    def test_reason_is_required_for_not_observed(self):
        with self.assertRaises(ValueError):
            Measurement.not_observed(metric_id="m", reason="")

    def test_a_decision_label_may_not_stand_in_for_a_not_observed_reason(self):
        with self.assertRaises(ValueError):
            Measurement.not_observed(metric_id="m", reason="see BR-7")

    def test_a_measured_value_may_not_be_the_not_observed_sentinel(self):
        with self.assertRaises(ValueError):
            Measurement.measured(metric_id="m", value=NOT_OBSERVED, unit="count", derivation="d")


class TestDistribution(unittest.TestCase):
    def test_summary_reports_min_median_and_max(self):
        measurements = [measured("wall_units", v, unit="units") for v in (3, 5, 4)]
        summary = MeasurementSet(measurements).summarize("wall_units")
        self.assertEqual((summary["n"], summary["min"], summary["median"], summary["max"]),
                         (3, 3, 4, 5))
        self.assertTrue(summary["is_distribution"])

    def test_single_sample_is_flagged_as_not_a_result(self):
        summary = MeasurementSet([measured("wall_units", 9, unit="units")]).summarize("wall_units")
        self.assertFalse(summary["is_distribution"])

    def test_summarize_requires_at_least_one_value(self):
        with self.assertRaises(ValueError):
            MeasurementSet([]).summarize("wall_units")

    def test_not_observed_metrics_are_reported_separately(self):
        measurement_set = MeasurementSet([
            measured("retries", 0),
            Measurement.not_observed(metric_id="recovery_latency",
                                     reason="constant epoch timestamps"),
        ])
        self.assertEqual([m.metric_id for m in measurement_set.not_observed()], ["recovery_latency"])
        self.assertEqual([m.metric_id for m in measurement_set.measured()], ["retries"])

    def test_document_carries_a_digest(self):
        document = MeasurementSet([measured("retries", 0)]).to_dict()
        self.assertEqual(len(document["measurement_set_digest"]), 64)
