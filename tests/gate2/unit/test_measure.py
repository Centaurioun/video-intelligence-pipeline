import re
from fractions import Fraction

import pytest

from gate2.measure import (
    CANONICAL_EVIDENCE_CLASSES,
    NOT_OBSERVED,
    Measurement,
    MeasurementSet,
)
from gate2.preregistration import FrozenPreregistration, Preregistration, PreregistrationError
from gate0.identity import digest_json


def test_evidence_classes_are_exactly_the_canonical_five():
    assert CANONICAL_EVIDENCE_CLASSES == {
        "MEASURED", "MATCHED", "VISUALLY_OBSERVED",
        "AUDIO_OBSERVED", "EDITORIAL_INFERENCE",
    }


def test_measurement_requires_evidence_and_derivation():
    m = Measurement.measured(metric_id="duration", value=2.5, unit="s", derivation="PTS delta")
    assert m.evidence_class == "MEASURED"
    with pytest.raises(ValueError):
        Measurement.measured(metric_id="duration", value=2.5, unit="s", derivation="", evidence_class="NOT_OBSERVED")


def test_not_observed_is_status_without_class_and_requires_non_decision_reason():
    m = Measurement.not_observed(metric_id="duration", reason="stream unavailable")
    assert m.value is NOT_OBSERVED
    assert m.evidence_class is None
    item = MeasurementSet([m]).to_dict()["not_observed"][0]
    assert item["status"] == "NOT_OBSERVED"
    assert "evidence_class" not in item
    with pytest.raises(ValueError):
        Measurement.not_observed(metric_id="duration", reason="C3")
    with pytest.raises(ValueError):
        Measurement.not_observed(metric_id="duration", reason="C3 selected")
    with pytest.raises(ValueError):
        Measurement.not_observed(metric_id="duration", reason="")


def test_decision_label_cannot_be_recorded_as_measurement():
    with pytest.raises(ValueError):
        Measurement.measured(metric_id="decision", value="C3", unit="label", derivation="copied")
    with pytest.raises(ValueError):
        Measurement.measured(metric_id="duration", value=True, unit="s", derivation="copied")


def test_single_sample_summary_does_not_claim_distribution():
    values = MeasurementSet([Measurement.measured(metric_id="fps", value=24, unit="fps", derivation="frame count / duration")])
    summary = values.summarize("fps")
    assert summary["n"] == 1
    assert summary["is_distribution"] is False


def test_serialization_is_deterministic_and_digest_bearing():
    m = Measurement.measured(metric_id="fps", value=24, unit="fps", derivation="frame count / duration")
    values = MeasurementSet([m])
    doc = values.to_dict()
    assert doc["schema_version"] == "gate2.measurement.v1"
    digest = doc.pop("measurement_set_digest")
    assert re.fullmatch(r"[0-9a-f]{64}", digest)
    assert digest == digest_json(doc)
    assert values.to_dict()["measurement_set_digest"] == digest


def test_measurement_collection_is_a_snapshot_and_cannot_be_mutated_through_accessor():
    measurement = Measurement.measured(
        metric_id="fps", value=24, unit="fps", derivation="frame count / duration"
    )
    source = [measurement]
    values = MeasurementSet(source)
    before = values.to_dict()

    source.clear()
    assert values.to_dict() == before
    with pytest.raises(AttributeError):
        values.measurements.append(
            Measurement.measured(
                metric_id="fps", value=30, unit="fps", derivation="second sample"
            )
        )
    assert values.to_dict() == before


@pytest.mark.parametrize("value", [[1, 2], {"sample": 1}])
def test_public_measurement_constructor_rejects_mutable_nested_values(value):
    with pytest.raises(ValueError, match="numeric or NOT_OBSERVED"):
        Measurement(
            metric_id="fps",
            unit="fps",
            value=value,
            evidence_class="MEASURED",
            derivation="direct constructor",
        )


@pytest.mark.parametrize("field", ["metric_id", "unit", "derivation"])
@pytest.mark.parametrize("blank", ["", " \t\n "])
def test_public_measurement_constructor_rejects_blank_required_text_fields(field, blank):
    fields = {
        "metric_id": "duration",
        "unit": "s",
        "value": 2.5,
        "evidence_class": "MEASURED",
        "derivation": "PTS delta",
    }
    fields[field] = blank
    with pytest.raises(ValueError):
        Measurement(**fields)


@pytest.mark.parametrize(
    "changes",
    [
        {"evidence_class": "MEASURED"},
        {"reason": None},
        {"reason": "C3"},
        {"metric_id": "  "},
        {"unit": "seconds"},
        {"derivation": "copied"},
    ],
)
def test_public_not_observed_constructor_enforces_factory_invariants(changes):
    fields = {
        "metric_id": "duration",
        "unit": "n/a",
        "value": NOT_OBSERVED,
        "evidence_class": None,
        "derivation": "not measured",
        "reason": "stream unavailable",
    }
    fields.update(changes)
    with pytest.raises(ValueError):
        Measurement(**fields)


def test_public_not_observed_constructor_accepts_factory_shape():
    assert Measurement(
        metric_id="duration",
        unit="n/a",
        value=NOT_OBSERVED,
        evidence_class=None,
        derivation="not measured",
        reason="stream unavailable",
    ) == Measurement.not_observed(metric_id="duration", reason="stream unavailable")


def test_large_integer_measurement_is_finite_without_float_conversion():
    value = 10**1000
    measurement = Measurement.measured(
        metric_id="counter", value=value, unit="items", derivation="exact count"
    )
    assert measurement.value == value
    assert MeasurementSet([measurement]).to_dict()["measured"][0]["value"] == value


def test_public_numeric_measurement_constructor_rejects_noncanonical_evidence_class():
    with pytest.raises(ValueError, match="invalid evidence class"):
        Measurement(
            metric_id="fps",
            unit="fps",
            value=24,
            evidence_class="NOT_OBSERVED",
            derivation="direct constructor",
        )


@pytest.mark.parametrize("evidence_class", sorted(CANONICAL_EVIDENCE_CLASSES))
def test_public_numeric_measurement_constructor_accepts_canonical_evidence_classes(evidence_class):
    assert Measurement(
        metric_id="fps",
        unit="fps",
        value=24,
        evidence_class=evidence_class,
        derivation="direct constructor",
    ).evidence_class == evidence_class


def test_public_measurement_constructor_canonicalizes_metric_id():
    measurement = Measurement(
        metric_id=" duration ",
        unit="s",
        value=2.5,
        evidence_class="MEASURED",
        derivation="direct constructor",
    )

    assert measurement.to_dict()["metric_id"] == "duration"
    serialized = MeasurementSet([measurement]).to_dict()
    metric_id = serialized["measured"][0]["metric_id"]
    assert metric_id == "duration"
    assert metric_id == metric_id.strip()


@pytest.mark.parametrize(
    "upper_offset, expected_midpoint",
    [(2, 10**1000 + 1), (1, Fraction(2 * 10**1000 + 1, 2))],
)
def test_large_integer_median_uses_exact_midpoint_arithmetic(upper_offset, expected_midpoint):
    base = 10**1000
    values = MeasurementSet([
        Measurement.measured(metric_id="counter", value=base, unit="items", derivation="count"),
        Measurement.measured(metric_id="counter", value=base + upper_offset, unit="items", derivation="count"),
    ])
    assert values.summarize("counter")["median"] == expected_midpoint


def test_mixed_summary_overflow_is_reported_as_value_error():
    values = MeasurementSet([
        Measurement.measured(metric_id="counter", value=10**1000, unit="items", derivation="count"),
        Measurement.measured(metric_id="counter", value=1.0, unit="items", derivation="count"),
    ])
    with pytest.raises(ValueError, match="summary requires finite, mutually comparable values"):
        values.summarize("counter")


def test_measurement_set_reassignment_cannot_change_snapshot_or_digest():
    values = MeasurementSet(
        [Measurement.measured(metric_id="fps", value=24, unit="fps", derivation="count")]
    )
    before = values.to_dict()
    with pytest.raises(AttributeError):
        values._measurements = ()
    assert values.to_dict() == before
    values.add(Measurement.measured(metric_id="fps", value=30, unit="fps", derivation="second sample"))
    assert before["measured"][0]["value"] == 24
    assert values.to_dict()["measured"][-1]["value"] == 30


def test_descriptive_identity_is_permitted():
    m = Measurement.measured(metric_id="scene-17-duration", value=2.0, unit="s", derivation="PTS delta")
    assert m.metric_id == "scene-17-duration"


def test_gate2_package_exports_its_current_measurement_and_preregistration_seam():
    import gate2

    assert gate2.Measurement is Measurement
    assert gate2.MeasurementSet is MeasurementSet
    assert gate2.NOT_OBSERVED is NOT_OBSERVED
    assert gate2.Preregistration is Preregistration
    assert gate2.PreregistrationError is PreregistrationError
    assert gate2.FrozenPreregistration is FrozenPreregistration
