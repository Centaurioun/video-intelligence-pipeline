"""Declarative MCP tool schemas and validation constants for VIP discovery."""
from __future__ import annotations

from typing import Any

import mcp.types as types

# The pinned MCP SDK serializes the aliased JSON field as ``inputSchema`` but
# exposes it as ``input_schema`` in Python. Keep the existing adapter's public
# camelCase access compatible with the SDK model without changing wire output.
if not hasattr(types.Tool, "inputSchema"):
    types.Tool.inputSchema = property(lambda self: self.input_schema)


_FILTER_PROPERTIES = {
    "codec": {"type": "string"},
    "min_width": {"type": "integer", "minimum": 1},
    "max_width": {"type": "integer", "minimum": 1},
    "min_height": {"type": "integer", "minimum": 1},
    "max_height": {"type": "integer", "minimum": 1},
    "stream_index": {"type": "integer", "minimum": 0},
}
_FILTER_SCHEMA = {
    "type": "object",
    "properties": _FILTER_PROPERTIES,
    "additionalProperties": False,
}
_TOP_K = {"type": "integer", "minimum": 1, "maximum": 100}
_READ_ONLY = types.ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    openWorldHint=False,
)
_MUTATING_NON_DESTRUCTIVE = types.ToolAnnotations(
    readOnlyHint=False,
    destructiveHint=False,
    openWorldHint=False,
)
_MAX_QUERY_BYTES = 1024
_MAX_ID_BYTES = 256
_MAX_CURSOR_BYTES = 512
DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES = 256 * 1024
_CURSOR_SCHEMA = {"type": "string", "minLength": 1, "maxLength": _MAX_CURSOR_BYTES}
_FOLDER_SCHEMA = {
    "type": "string",
    "minLength": 1,
    "maxLength": 64,
    "pattern": "^[A-Za-z0-9_-]{1,64}$",
}
_LIBRARY_IDS_SCHEMA = {
    "type": "array",
    "items": {"type": "string", "minLength": 1, "maxLength": _MAX_ID_BYTES},
    "minItems": 1,
    "maxItems": 8,
    "uniqueItems": True,
}
_REVIEW_REF_PATTERN = "^[0-9a-f]{32}$"
_REVIEW_REF_SCHEMA = {
    "type": "string",
    "minLength": 32,
    "maxLength": 32,
    "pattern": _REVIEW_REF_PATTERN,
}
_REVIEWED_REFS_SCHEMA = {
    "type": "array",
    "items": _REVIEW_REF_SCHEMA,
    "minItems": 1,
    "maxItems": 100,
    "uniqueItems": True,
}
_ID_ARGUMENT_KEYS = frozenset({
    "library_id",
    "candidate_ref",
    "reference_id",
    "source_ref",
    "source_sha256",
    "window_fingerprint",
    "generation",
    "occurrence_id",
    "context_generation",
})
_PERSONAL_LIBRARY_TOOLS = frozenset({
    "library_list",
    "library_status",
    "library_search",
    "library_inspect_frame",
    "library_filmstrip",
    "library_contact_sheet",
    "library_open_moment",
    "library_shortlist",
    "library_folders",
    "library_register",
    "library_index",
    "library_cancel",
    "library_retry",
    "collection_list",
    "collection_detail",
    "collection_save",
})
_VISUAL_EVIDENCE_CANDIDATE_PROPERTIES = {
    "candidate_type": {"type": "string", "enum": ["POINT", "VIDEO_WINDOW"]},
    "generation_id": {"type": "string"},
    "source_sha256": {"type": "string"},
    "occurrence_id": {"type": "string"},
    "selected_stream_index": {"type": "integer", "minimum": 0},
    "coordinate_domain": {"type": "string"},
    "timebase_num": {"type": "integer", "minimum": 1},
    "timebase_den": {"type": "integer", "minimum": 1},
    "semantic_space_id": {"type": "string"},
    "point_key": {"type": "string"},
    "source_revision_id": {"type": "string"},
    "source_sample_pts": {"type": "integer"},
    "revision_id": {"type": "string"},
    "video_space_id": {"type": "string"},
    "profile_fingerprint": {"type": "string"},
    "window_fingerprint": {"type": "string"},
    "start_pts": {"type": "integer"},
    "end_pts_exclusive": {"type": "integer"},
}
_VISUAL_EVIDENCE_CANDIDATE_REQUIRED = [
    "candidate_type",
    "generation_id",
    "source_sha256",
    "occurrence_id",
    "selected_stream_index",
    "coordinate_domain",
    "timebase_num",
    "timebase_den",
]
_VISUAL_EVIDENCE_CANDIDATE_SCHEMA = {
    "type": "object",
    "properties": _VISUAL_EVIDENCE_CANDIDATE_PROPERTIES,
    "required": _VISUAL_EVIDENCE_CANDIDATE_REQUIRED,
    "additionalProperties": False,
}
_IMAGE_REFERENCE_PERMISSION_CODES = frozenset({
    "IMAGE_REFERENCE_DISABLED",
    "REFERENCE_UNKNOWN_OR_EXPIRED",
    "REFERENCE_MODALITY_MISMATCH",
})
_IMAGE_REFERENCE_EXTRA_VALUE_CODES = frozenset({
    "REFERENCE_ADMISSION_FAILED",
    "INVALID_TOP_K",
})

_JOB_CONTROL_SPECS = (
    ("library_index", ("library_id",), "Start or reuse an authorized local index. Poll library_status."),
    ("library_cancel", ("library_id", "job_id"), "Request cancellation of the matching current index job."),
    ("library_retry", ("library_id", "job_id"), "Retry the latest failed or cancelled local job."),
)

_SIMPLE_QUERY_TOOL_SPECS = (
    ("search_video", "Search admitted ordered-video windows."),
    ("search_video_v2", "Search through the selected supervised local V2 session."),
    ("search_personal_local", "Search the already authorized Personal Local generation."),
    ("search_personal_local_library", "Search the already authorized Personal Local library snapshot."),
    (
        "search_actual_pilot_video",
        "Search the explicitly configured local video index (personal or historical pilot mode).",
    ),
)

_REFERENCE_TOOL_SPECS = (
    ("search_by_image", "Find POINT candidates for a registered image reference."),
    ("search_by_video", "Find VIDEO_WINDOW candidates for a registered video reference."),
)


def _job_control_tool(name: str, keys: tuple[str, ...], description: str) -> types.Tool:
    return types.Tool(
        name=name,
        description=description,
        inputSchema={
            "type": "object",
            "properties": {key: {"type": "string"} for key in keys},
            "required": list(keys),
            "additionalProperties": False,
        },
        annotations=types.ToolAnnotations(
            readOnlyHint=False,
            destructiveHint=name == "library_cancel",
            openWorldHint=False,
        ),
    )


def _simple_search_tool(name: str, description: str, key: str) -> types.Tool:
    return types.Tool(
        name=name,
        description=description,
        inputSchema={
            "type": "object",
            "properties": {key: {"type": "string"}, "top_k": _TOP_K},
            "required": [key],
            "additionalProperties": False,
        },
        annotations=_READ_ONLY,
    )


_TOOLS: tuple[types.Tool, ...] = (
    types.Tool(
        name="library_list",
        description="List authorized personal libraries.",
        inputSchema={
            "type": "object",
            "properties": {"limit": _TOP_K, "cursor": _CURSOR_SCHEMA},
            "required": [],
            "additionalProperties": False,
        },
        annotations=_READ_ONLY,
    ),
    types.Tool(
        name="library_status",
        description=(
            "Check job progress and verified coverage. INVALID means the index cannot be trusted. "
            "For a completed job with LIBRARY_INDEX_VERIFICATION_FAILED, check folder access "
            "and suggest Rebuild index in Index & System. Never retry indexing automatically."
        ),
        inputSchema={
            "type": "object",
            "properties": {"library_id": {"type": "string"}},
            "required": ["library_id"],
            "additionalProperties": False,
        },
        annotations=_READ_ONLY,
    ),
    types.Tool(
        name="library_search",
        description=(
            "Translate the visual intent from any language into concise English before searching. "
            "Preserve names and visual constraints. Reply in the user language. "
            "Use occurrence_id as source_ref for inspection. Omit library_id to search all authorized folders. Pass library_id from library_list to restrict to one folder. Use the returned library_id and generation for follow-up. Use VIDEO for distinct source occurrences or MOMENT "
            "for ranked time windows. Matches are candidates, not verified frames. "
            "On LIBRARY_INDEX_VERIFICATION_FAILED, check library_status and report unavailable "
            "coverage instead of returning no matches."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "library_id": {"type": "string"},
                "query": {"type": "string"},
                "top_k": _TOP_K,
                "cursor": _CURSOR_SCHEMA,
                "expand_terms": {
                    "type": "boolean",
                    "default": False,
                    "description": (
                        "Opt in to local terminology variants for unambiguous standalone terms. "
                        "Keep the original query first and return query_assistance. "
                        "Use the same setting for every cursor page."
                    ),
                },
                "compact": {
                    "type": "boolean",
                    "default": False,
                    "description": (
                        "Omit paths, hashes and repeated index metadata from hits. "
                        "Keep native PTS, evidence and opaque source references."
                    ),
                },
                "mode": {"type": "string", "enum": ["MOMENT", "VIDEO"], "default": "MOMENT"},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
        annotations=_READ_ONLY,
    ),
    types.Tool(
        name="library_folders",
        description="List pre-approved local folder aliases only.",
        inputSchema={
            "type": "object",
            "properties": {"limit": _TOP_K, "cursor": _CURSOR_SCHEMA},
            "required": [],
            "additionalProperties": False,
        },
        annotations=_READ_ONLY,
    ),
    types.Tool(
        name="library_register",
        description="Register one approved folder alias without starting indexing.",
        inputSchema={
            "type": "object",
            "properties": {"folder": _FOLDER_SCHEMA},
            "required": ["folder"],
            "additionalProperties": False,
        },
        annotations=_MUTATING_NON_DESTRUCTIVE,
    ),
    *(_job_control_tool(name, keys, desc) for name, keys, desc in _JOB_CONTROL_SPECS),
    types.Tool(
        name="collection_list",
        description="List shared desktop collections with 1-100 authorized windows.",
        inputSchema={
            "type": "object",
            "properties": {"limit": _TOP_K, "cursor": _CURSOR_SCHEMA},
            "required": [],
            "additionalProperties": False,
        },
        annotations=_READ_ONLY,
    ),
    types.Tool(
        name="collection_detail",
        description="Read ordered authorized desktop collection hits.",
        inputSchema={
            "type": "object",
            "properties": {"collection_id": {"type": "string"}},
            "required": ["collection_id"],
            "additionalProperties": False,
        },
        annotations=_READ_ONLY,
    ),
    types.Tool(
        name="collection_save",
        description=(
            "Create a desktop collection from reviewed shortlist refs in order. "
            "Repeat the original English query and library IDs. Never overwrite."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "title": {"type": "string", "minLength": 1, "maxLength": 100},
                "english_query": {"type": "string"},
                "library_ids": _LIBRARY_IDS_SCHEMA,
                "reviewed_refs": _REVIEWED_REFS_SCHEMA,
            },
            "required": ["title", "english_query", "library_ids", "reviewed_refs"],
            "additionalProperties": False,
        },
        annotations=_MUTATING_NON_DESTRUCTIVE,
    ),
    types.Tool(
        name="library_shortlist",
        description=(
            "Translate any brief into concise visual English. Search 1-8 authorized library IDs by local "
            "rank for distinct source pools. Selections contain zero-based hits indices, not edits. "
            "Up to 100 candidates. Inspect context_generation for each candidate before recommending. "
            "Available seconds are indexed coverage, not verified action duration. "
            "For variety set diverse=true to space out lookalikes in batches of eight (up to 24 sources across alternatives). "
            "Do not combine with reviewed_refs or similar_to. Use similar_to with one review_ref to "
            "compare up to 24 other hits across alternatives by thumbnail color and layout distance "
            "(lower is closer) while keeping remaining semantic hits for grouping. "
            "This does not identify people or actions. To curate, "
            "repeat the same query with reviewed_refs in preferred order to keep only reviewed candidates."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "library_ids": _LIBRARY_IDS_SCHEMA,
                "english_query": {"type": "string"},
                "diverse": {"type": "boolean", "default": False},
                "similar_to": _REVIEW_REF_SCHEMA,
                "reviewed_refs": _REVIEWED_REFS_SCHEMA,
                "alternatives": {"type": "integer", "minimum": 1, "maximum": 15, "default": 1},
                "seconds": {"type": "integer", "enum": [30, 45], "default": 30},
            },
            "required": ["library_ids", "english_query"],
            "additionalProperties": False,
        },
        annotations=_READ_ONLY,
    ),
    types.Tool(
        name="library_open_moment",
        description=(
            "Open a paused, muted local player ONLY on an explicit request to show a specific hit. "
            "Never invoke for search, visual analysis, recommendations or Reels preparation. "
            "Use generation from the search response and occurrence_id and window_fingerprint from the hit."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                key: {"type": "string", "minLength": 1}
                for key in ("library_id", "generation", "occurrence_id", "window_fingerprint")
            },
            "required": ["library_id", "generation", "occurrence_id", "window_fingerprint"],
            "additionalProperties": False,
        },
        annotations=_MUTATING_NON_DESTRUCTIVE,
    ),
    *(types.Tool(
        name=name,
        description=(
            "Review cached CARD samples for one source in chronological native PTS order. "
            "Pass library_id and generation from search, occurrence_id as source_ref, and stream_index. "
            "Contact sheet without frame_offset returns one grid. Otherwise up to four images per page. Pass next_offset as frame_offset until null."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                **{key: {"type": "string", "minLength": 1}
                   for key in ("library_id", "generation", "source_ref")},
                "stream_index": {"type": "integer", "minimum": 0},
                "frame_offset": frame_offset_schema,
            },
            "required": ["library_id", "generation", "source_ref", "stream_index"],
            "additionalProperties": False,
        },
        annotations=_READ_ONLY,
    ) for name, frame_offset_schema in (
        ("library_filmstrip", {"type": "integer", "minimum": 0, "maximum": 11, "default": 0}),
        ("library_contact_sheet", {"type": "integer", "minimum": 0, "maximum": 11}),
    )),
    types.Tool(
        name="library_inspect_frame",
        description=(
            "Inspect bounded JPEG frame evidence (<= 40,960 B per frame) for an authorized "
            "personal library using opaque source references. Requires explicit session visual "
            "disclosure authorization. For before/hit/after, pass context_generation from search generation, "
            "source_ref, window_fingerprint and max_frames=3 without timestamp_ms. These are indexed "
            "window samples. For fine motion use the same IDs, max_frames=4 and motion_offset_ms. "
            "Optionally set motion_peak=true to scan up to 8 seconds and prefer localized change after shift compensation. "
            "motion_hint is a pixel estimate, never a confirmed action. Offset is relative to the window start. Four 500ms slots. Pixel change includes camera movement. Check missing_positions and PTS gaps before inferring motion."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "library_id": {"type": "string"},
                "source_ref": {"type": "string"},
                "source_sha256": {"type": "string"},
                "window_fingerprint": {"type": "string"},
                "motion_peak": {"type": "boolean", "default": False},
                "motion_offset_ms": {"type": "integer", "minimum": 0, "maximum": 86400000},
                "context_generation": {"type": "string", "minLength": 1},
                "timestamp_ms": {"type": "integer", "minimum": 0},
                "max_frames": {"type": "integer", "minimum": 1, "maximum": 4, "default": 1},
                "profile": {"type": "string", "enum": ["CARD", "SELECTED"], "default": "CARD"},
            },
            "required": ["library_id"],
            "additionalProperties": False,
        },
        annotations=_READ_ONLY,
    ),
    types.Tool(
        name="search",
        description="Search the trusted local VIP index.",
        inputSchema={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "top_k": _TOP_K,
                "metadata_filter": _FILTER_SCHEMA,
            },
            "required": ["query"],
            "additionalProperties": False,
        },
        annotations=_READ_ONLY,
    ),
    types.Tool(
        name="search_intelligence",
        description="Expand terminology and search the trusted local VIP index.",
        inputSchema={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "top_k": _TOP_K,
                "per_query_top_k": _TOP_K,
                "metadata_filter": _FILTER_SCHEMA,
            },
            "required": ["query"],
            "additionalProperties": False,
        },
        annotations=_READ_ONLY,
    ),
    types.Tool(
        name="similarity",
        description="Find similar moments or videos in the trusted local VIP index.",
        inputSchema={
            "type": "object",
            "properties": {
                "candidate_ref": {"type": "string"},
                "mode": {"type": "string", "enum": ["MOMENT", "VIDEO"]},
                "top_k": _TOP_K,
            },
            "required": ["candidate_ref", "mode"],
            "additionalProperties": False,
        },
        annotations=_READ_ONLY,
    ),
    types.Tool(
        name="candidate_detail",
        description="Resolve a candidate reference from this server session.",
        inputSchema={
            "type": "object",
            "properties": {"candidate_ref": {"type": "string"}},
            "required": ["candidate_ref"],
            "additionalProperties": False,
        },
        annotations=_READ_ONLY,
    ),
    types.Tool(
        name="search_hybrid",
        description="Run trusted hybrid dense and FTS5 lexical POINT search.",
        inputSchema={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "top_k": _TOP_K,
                "per_query_top_k": _TOP_K,
            },
            "required": ["query"],
            "additionalProperties": False,
        },
        annotations=_READ_ONLY,
    ),
    *(_simple_search_tool(name, desc, "query") for name, desc in _SIMPLE_QUERY_TOOL_SPECS),
    *(_simple_search_tool(name, desc, "reference_id") for name, desc in _REFERENCE_TOOL_SPECS),
    types.Tool(
        name="inspect_visual_evidence",
        description="Inspect bounded candidate-bound native-PTS visual evidence.",
        inputSchema={
            "type": "object",
            "properties": {
                "candidates": {
                    "type": "array",
                    "items": _VISUAL_EVIDENCE_CANDIDATE_SCHEMA,
                    "minItems": 1,
                    "maxItems": 4,
                },
                "include_images": {"type": "boolean"},
                "request_source_context_preview": {"type": "string"},
            },
            "required": ["candidates"],
            "additionalProperties": False,
        },
        annotations=_READ_ONLY,
    ),
)

_TOOL_SCHEMAS: dict[str, dict[str, Any]] = {
    tool.name: tool.inputSchema for tool in _TOOLS
}
