"""I-R2 / FALSIFY-F2-003: assertion-level evidence-class discipline on gold events.

AGENTS.md items 6 and 13 fix the assertion-level evidence-class vocabulary at EXACTLY

    MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED, EDITORIAL_INFERENCE

``NOT_OBSERVED`` is an availability/STATUS marker and is never an evidence class.

The adjudicated defect is ``gate0.labels.build_gold_events`` doing

    "evidence_class": event.get("evidence_class", "VISUALLY_OBSERVED")

which (a) fabricates a visual observation the reviewer never made when the field is
absent and (b) copies a caller-supplied ``"NOT_OBSERVED"`` (or any junk) verbatim
into the assertion-level field.

These tests are behaviour tests against the public builder; they assert nothing
about the internal shape of the message beyond the contract in the adjudication
(the refusal must be named, deterministic, and must name the offending field and
value).
"""
from __future__ import annotations

import pytest

from gate0 import labels
from gate0.labels import build_gold_events, build_queries

CANONICAL_EVIDENCE_CLASSES = (
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
)
# Availability/status marker that must never be accepted as an evidence class.
NOT_OBSERVED_STATUS = "NOT_OBSERVED"
# Required named refusal. Pre-fix the module exports no such name, so the
# fallback lets every behaviour test fail on behaviour (DID NOT RAISE) rather
# than on a collection-time ImportError.
_REFUSAL = getattr(labels, "EvidenceClassError", ValueError)
_VOCABULARY = getattr(labels, "CANONICAL_EVIDENCE_CLASSES", None)


def _queries():
    specs = (
        [(f"q{i}", f"query {i}", ("APPEARANCE", "POSITIVE")) for i in range(24)]
        + [(f"a{i}", f"absent {i}", ("VISIBLE_ACTION", "ABSENT")) for i in range(8)]
        + [(f"d{i}", f"dev {i}", ("INTERACTION", "POSITIVE")) for i in range(8)]
    )
    split = {
        **{f"q{i}": "EVALUATION" for i in range(24)},
        **{f"a{i}": "EVALUATION" for i in range(8)},
        **{f"d{i}": "DEVELOPMENT" for i in range(8)},
    }
    return build_queries(specs, split, "q-v1")


def _base_event():
    return {
        "query_id": "q0",
        "revision_id": "r1",
        "grade": 2,
        "rationale": "visible",
        "stream_index": 0,
        "start": (0, 1),
        "end": (1, 1),
    }


def _reviewer_pair(**extra):
    """Two distinct reviewers for the same typed assertion.

    ``extra`` is applied to EVERY reviewer record, which is how an omitted
    ``evidence_class`` is expressed: it is simply not in ``extra``.
    """
    event = dict(_base_event(), **extra)
    return [dict(event, reviewer_id="u1"), dict(event, reviewer_id="u2")]


def _emitted(events):
    return build_gold_events(events, _queries(), "gold-v1")


# --------------------------------------------------------------------------
# 1. A missing evidence_class must fail closed, never default to a class.
# --------------------------------------------------------------------------

def test_missing_evidence_class_fails_closed_instead_of_defaulting():
    with pytest.raises(_REFUSAL) as excinfo:
        _emitted(_reviewer_pair())
    message = str(excinfo.value)
    assert "evidence_class" in message, "refusal must name the offending field"
    assert NOT_OBSERVED_STATUS in message, (
        "refusal must state that NOT_OBSERVED is a status, not an evidence class"
    )


def test_missing_evidence_class_never_becomes_visually_observed():
    with pytest.raises(_REFUSAL) as excinfo:
        _emitted(_reviewer_pair())
    assert "value=None" in str(excinfo.value), (
        "a missing value must be reported as absent, not as an observed class"
    )


def test_one_reviewer_omitting_evidence_class_fails_the_whole_build():
    events = [
        dict(_base_event(), reviewer_id="u1", evidence_class="MEASURED"),
        dict(_base_event(), reviewer_id="u2"),
    ]
    with pytest.raises(_REFUSAL):
        _emitted(events)


# --------------------------------------------------------------------------
# 2. NOT_OBSERVED is a status marker, never an assertion-level evidence class.
# --------------------------------------------------------------------------

def test_not_observed_is_refused_as_an_evidence_class():
    with pytest.raises(_REFUSAL) as excinfo:
        _emitted(_reviewer_pair(evidence_class=NOT_OBSERVED_STATUS))
    message = str(excinfo.value)
    assert "evidence_class" in message
    assert NOT_OBSERVED_STATUS in message


def test_not_observed_alone_refuses_the_whole_build():
    events = [
        dict(_base_event(), reviewer_id="u1", evidence_class="MEASURED"),
        dict(_base_event(), reviewer_id="u2", evidence_class=NOT_OBSERVED_STATUS),
    ]
    with pytest.raises(_REFUSAL):
        _emitted(events)


# --------------------------------------------------------------------------
# 3. Any value outside the five canonical classes is refused.
# --------------------------------------------------------------------------

@pytest.mark.parametrize(
    "offending",
    ["PROBABLY", "not_observed", "", "MEASURED ", "VISUALLY-OBSERVED", "MEASURED_UNVERIFIED"],
)
def test_unknown_evidence_class_values_are_refused(offending):
    with pytest.raises(_REFUSAL) as excinfo:
        _emitted(_reviewer_pair(evidence_class=offending))
    message = str(excinfo.value)
    assert "evidence_class" in message
    assert repr(offending) in message, "refusal must name the offending value"


@pytest.mark.parametrize("offending", [None, 1, b"MEASURED", ["MEASURED"]])
def test_non_string_evidence_classes_are_refused(offending):
    with pytest.raises(_REFUSAL):
        _emitted(_reviewer_pair(evidence_class=offending))


# --------------------------------------------------------------------------
# 4/5. Only the five canonical classes may be emitted, unchanged.
# --------------------------------------------------------------------------

@pytest.mark.parametrize("supplied", CANONICAL_EVIDENCE_CLASSES)
def test_each_canonical_class_is_accepted_and_emitted_unchanged(supplied):
    rows = _emitted(_reviewer_pair(evidence_class=supplied))
    assert len(rows) == 2
    for row in rows:
        payload = row["payload"]
        assert payload["evidence_class"] == supplied
        assert type(payload["evidence_class"]) is str


def test_no_canonical_class_is_upgraded_downgraded_or_aliased():
    emitted = {
        supplied: _emitted(_reviewer_pair(evidence_class=supplied))[0]["payload"]["evidence_class"]
        for supplied in CANONICAL_EVIDENCE_CLASSES
    }
    assert emitted == {supplied: supplied for supplied in CANONICAL_EVIDENCE_CLASSES}
    assert set(emitted.values()).issubset(set(CANONICAL_EVIDENCE_CLASSES))


def test_emitted_evidence_class_equals_the_reviewer_supplied_value():
    rows = _emitted(_reviewer_pair(evidence_class="AUDIO_OBSERVED"))
    assert [row["payload"]["evidence_class"] for row in rows] == ["AUDIO_OBSERVED", "AUDIO_OBSERVED"]


# --------------------------------------------------------------------------
# 6. Determinism: identical input -> identical result or identical error.
# --------------------------------------------------------------------------

def test_missing_evidence_class_refusal_is_deterministic():
    messages = []
    for _ in range(2):
        with pytest.raises(_REFUSAL) as excinfo:
            _emitted(_reviewer_pair())
        messages.append(str(excinfo.value))
    assert messages[0] == messages[1]


def test_not_observed_refusal_is_deterministic():
    messages = []
    for _ in range(2):
        with pytest.raises(_REFUSAL) as excinfo:
            _emitted(_reviewer_pair(evidence_class=NOT_OBSERVED_STATUS))
        messages.append(str(excinfo.value))
    assert messages[0] == messages[1]


def test_unknown_value_refusal_is_deterministic():
    messages = []
    for _ in range(2):
        with pytest.raises(_REFUSAL) as excinfo:
            _emitted(_reviewer_pair(evidence_class="PROBABLY"))
        messages.append(str(excinfo.value))
    assert messages[0] == messages[1]


def test_refusal_does_not_depend_on_mapping_key_order():
    ordered = _reviewer_pair()
    reversed_events = [dict(reversed(list(event.items()))) for event in ordered]
    messages = []
    for events in (ordered, reversed_events):
        with pytest.raises(_REFUSAL) as excinfo:
            _emitted(events)
        messages.append(str(excinfo.value))
    assert messages[0] == messages[1]


def test_successful_build_is_deterministic_for_the_same_input():
    events = _reviewer_pair(evidence_class="EDITORIAL_INFERENCE")
    assert _emitted(events) == _emitted(events)


# --------------------------------------------------------------------------
# 7. One frozen module-level authority for the five-class vocabulary.
# --------------------------------------------------------------------------

def test_named_refusal_type_is_exported_and_is_a_value_error():
    assert issubclass(labels.EvidenceClassError, ValueError)


def test_module_exposes_exactly_one_frozen_five_class_vocabulary():
    assert _VOCABULARY is not None, (
        "gate0.labels must expose one module-level frozen evidence-class vocabulary"
    )
    assert isinstance(_VOCABULARY, frozenset), "the vocabulary constant must be frozen"
    assert set(_VOCABULARY) == set(CANONICAL_EVIDENCE_CLASSES)
    assert NOT_OBSERVED_STATUS not in _VOCABULARY, (
        "NOT_OBSERVED is an availability status, never an evidence class"
    )
    with pytest.raises(AttributeError):
        _VOCABULARY.add("PROBABLY")
