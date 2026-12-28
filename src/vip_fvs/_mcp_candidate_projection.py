"""Project discovery candidates onto the MCP response contract."""
from __future__ import annotations

from typing import Mapping


_CANDIDATE_FIELDS = (
    "candidate_ref",
    "generation_ref",
    "semantic_space_ref",
    "source_revision_ref",
    "source_occurrence_ref",
    "query",
    "rank",
    "score",
    "candidate_type",
    "interval_availability",
    "interval_start_pts",
    "interval_end_pts_exclusive",
    "interval_timebase_num",
    "interval_timebase_den",
    "interval_provenance",
    "evidence_class",
    "binding_eligible",
    "source_sample_pts",
    "source_timebase_num",
    "source_timebase_den",
    "selected_stream_index",
    "stream_attribution_state",
    "occurrence_identity_state",
    "source_availability",
    "source_availability_evidence",
    "preview_availability",
)


_APPROVED_EVIDENCE_CLASSES = frozenset({
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
})
_INT_COORDINATE_FIELDS = (
    "source_sample_pts",
    "interval_start_pts",
    "interval_end_pts_exclusive",
)
_POS_INT_COORDINATE_FIELDS = (
    "source_timebase_num",
    "source_timebase_den",
    "interval_timebase_num",
    "interval_timebase_den",
)


def _thaw_json_value(value: object) -> object:
    if isinstance(value, Mapping):
        return {key: _thaw_json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_thaw_json_value(item) for item in value]
    return value


def _validate_integer_coordinates(coords):
    for field in _INT_COORDINATE_FIELDS:
        val = coords.get(field)
        if val is not None and type(val) is not int:
            raise ValueError("INVALID_TEMPORAL_COORDINATES")


def _validate_temporal_and_evidence(
    *,
    evidence_class: object,
    coords: Mapping[str, object],
    stream_index: object,
) -> None:
    if evidence_class is not None and (
        type(evidence_class) is not str or evidence_class not in _APPROVED_EVIDENCE_CLASSES
    ):
        raise ValueError("INVALID_EVIDENCE_CLASS")
    _validate_integer_coordinates(coords)
    for field in _POS_INT_COORDINATE_FIELDS:
        val = coords.get(field)
        if val is not None and (type(val) is not int or val <= 0):
            raise ValueError("INVALID_TEMPORAL_COORDINATES")
    if stream_index is not None and (type(stream_index) is not int or stream_index < 0):
        raise ValueError("INVALID_TEMPORAL_COORDINATES")


def _project_candidate(candidate: object) -> dict[str, object]:
    projected = {
        field: getattr(candidate, field, "UNAVAILABLE" if field == "interval_availability" else None)
        for field in _CANDIDATE_FIELDS
        if field not in {"source_availability", "source_availability_evidence"}
    }
    _validate_temporal_and_evidence(
        evidence_class=projected.get("evidence_class"),
        coords=projected,
        stream_index=projected.get("selected_stream_index"),
    )
    evidence = getattr(candidate, "source_availability", None)
    if evidence is None:
        evidence = "NOT_OBSERVED"
    if evidence not in {"AVAILABLE", "UNAVAILABLE", "NOT_OBSERVED"}:
        raise ValueError("INVALID_DISCOVERY_AVAILABILITY")
    projected["source_availability_evidence"] = evidence
    projected["source_availability"] = "UNKNOWN" if evidence == "NOT_OBSERVED" else evidence
    return projected
