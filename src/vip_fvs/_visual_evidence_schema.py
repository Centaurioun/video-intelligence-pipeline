"""Strict JSON Schema and argument validation for inspect_visual_evidence."""
from __future__ import annotations

_MAX_FIELD_BYTES = 256
_CANDIDATE_TYPES = frozenset({"POINT", "VIDEO_WINDOW", "PERSONAL_WINDOW"})
_COORDINATE_DOMAINS = frozenset({"SOURCE_PTS", "SYNTHETIC_PTS", "synthetic-pts-v1"})
_PREVIEW_PROFILES = frozenset({"CARD", "SELECTED"})

_CANDIDATE_STRING_FIELDS = frozenset({
    "generation_id",
    "occurrence_id",
    "library_id",
    "window_fingerprint",
    "revision_id",
    "video_space_id",
    "profile_fingerprint",
    "source_sha256",
    "semantic_space_id",
    "point_key",
    "source_revision_id",
})
_CANDIDATE_INT_MINIMUMS: dict[str, int | None] = {
    "selected_stream_index": 0,
    "source_sample_pts": 0,
    "start_pts": None,
    "end_pts_exclusive": None,
    "timebase_num": 1,
    "timebase_den": 1,
}
_CANDIDATE_ENUMS: dict[str, frozenset[str]] = {
    "candidate_type": _CANDIDATE_TYPES,
    "coordinate_domain": _COORDINATE_DOMAINS,
    "profile": _PREVIEW_PROFILES,
}
_CANDIDATE_REQUIRED = frozenset({"candidate_type", "generation_id", "occurrence_id"})

_CANDIDATE_PROPERTIES: dict[str, dict[str, object]] = {
    "candidate_type": {"type": "string", "enum": ["POINT", "VIDEO_WINDOW", "PERSONAL_WINDOW"]},
    "generation_id": {"type": "string", "minLength": 1},
    "occurrence_id": {"type": "string", "minLength": 1},
    "library_id": {"type": "string", "minLength": 1},
    "window_fingerprint": {"type": "string", "minLength": 1},
    "profile": {"type": "string", "enum": ["CARD", "SELECTED"]},
    "revision_id": {"type": "string", "minLength": 1},
    "video_space_id": {"type": "string", "minLength": 1},
    "profile_fingerprint": {"type": "string", "minLength": 1},
    "source_sha256": {"type": "string", "minLength": 1},
    "semantic_space_id": {"type": "string", "minLength": 1},
    "point_key": {"type": "string", "minLength": 1},
    "source_revision_id": {"type": "string", "minLength": 1},
    "selected_stream_index": {"type": "integer", "minimum": 0},
    "coordinate_domain": {
        "type": "string",
        "enum": ["SOURCE_PTS", "SYNTHETIC_PTS", "synthetic-pts-v1"],
    },
    "source_sample_pts": {"type": "integer", "minimum": 0},
    "start_pts": {"type": "integer"},
    "end_pts_exclusive": {"type": "integer"},
    "timebase_num": {"type": "integer", "minimum": 1},
    "timebase_den": {"type": "integer", "minimum": 1},
}

_CANDIDATE_ITEM_SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": _CANDIDATE_PROPERTIES,
    "required": ["candidate_type", "generation_id", "occurrence_id"],
    "additionalProperties": False,
}

INSPECT_VISUAL_EVIDENCE_INPUT_SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {
        "candidates": {
            "type": "array",
            "items": _CANDIDATE_ITEM_SCHEMA,
            "minItems": 1,
            "maxItems": 4,
        },
        "include_images": {"type": "boolean"},
        "request_source_context_preview": {"type": "string", "minLength": 1},
    },
    "required": ["candidates"],
    "additionalProperties": False,
}


def _valid_candidate_field(key: str, value: object) -> bool:
    if key in _CANDIDATE_ENUMS:
        return type(value) is str and value in _CANDIDATE_ENUMS[key]
    if key in _CANDIDATE_STRING_FIELDS:
        return type(value) is str and 1 <= len(value.encode("utf-8")) <= _MAX_FIELD_BYTES
    minimum = _CANDIDATE_INT_MINIMUMS[key]
    return type(value) is int and (minimum is None or value >= minimum)


def is_valid_visual_evidence_candidate(item: object) -> bool:
    """Validate one inspect_visual_evidence candidate dict against the strict schema."""
    if type(item) is not dict:
        return False
    keys = set(item)
    if keys - set(_CANDIDATE_PROPERTIES) or not _CANDIDATE_REQUIRED.issubset(keys):
        return False
    return all(_valid_candidate_field(k, v) for k, v in item.items())


def is_valid_visual_evidence_candidates(value: object) -> bool:
    """Validate the candidates array argument for inspect_visual_evidence."""
    if type(value) is not list or not (1 <= len(value) <= 4):
        return False
    return all(is_valid_visual_evidence_candidate(item) for item in value)
