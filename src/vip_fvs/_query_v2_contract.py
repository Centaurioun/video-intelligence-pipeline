"""Shared query_result.v2 envelope, thumbnail_status, and preview status helpers."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

QUERY_RESULT_V2_SCHEMA = "vip_fvs.query_result.v2"
ALLOWED_THUMBNAIL_STATUSES = frozenset({"PRESENT", "MISSING", "NOT_OBSERVED", "NOT_REQUESTED"})


def _is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _require_valid_thumbnail_status(thumbnail_status: Any) -> str:
    if not isinstance(thumbnail_status, str):
        raise ValueError("THUMBNAIL_STATUS_INVALID")
    if thumbnail_status not in ALLOWED_THUMBNAIL_STATUSES:
        raise ValueError("THUMBNAIL_STATUS_INVALID")
    return thumbnail_status


def _validate_present_thumbnail(thumbnail_path: Any) -> str:
    if not _is_non_empty_str(thumbnail_path):
        raise ValueError("THUMBNAIL_PATH_REQUIRED_FOR_PRESENT")
    return thumbnail_path


def validate_thumbnail_status(thumbnail_status: Any, thumbnail_path: Any) -> tuple[str, str | None]:
    """Enforce strict thumbnail_status vocabulary and thumbnail_path consistency."""
    status = _require_valid_thumbnail_status(thumbnail_status)
    if status == "PRESENT":
        return status, _validate_present_thumbnail(thumbnail_path)
    if thumbnail_path is not None:
        raise ValueError("THUMBNAIL_PATH_MUST_BE_NONE")
    return status, None


def _pick_field(hit: Mapping[str, Any], primary: str, fallback: str, default: Any = None) -> Any:
    if primary in hit:
        return hit[primary]
    return hit.get(fallback, default)


def normalize_local_hit_to_candidate(
    hit: Mapping[str, Any], *, generation_id: str, space_id: str
) -> dict[str, Any]:
    """Normalize a query-local hit mapping into the canonical v2 candidate shape."""
    thumb_status, thumb_path = validate_thumbnail_status(
        hit.get("thumbnail_status", "NOT_OBSERVED"),
        hit.get("thumbnail_path"),
    )
    return {
        "query": hit["query"],
        "rank": hit["rank"],
        "score": hit["score"],
        "row_id": hit.get("row_id"),
        "source_path": hit.get("source_path"),
        "source_sha256": hit["source_sha256"],
        "generation_id": generation_id,
        "space_id": space_id,
        "source_sample_pts": _pick_field(hit, "source_sample_pts", "pts"),
        "source_timebase_num": _pick_field(hit, "source_timebase_num", "timebase_num"),
        "source_timebase_den": _pick_field(hit, "source_timebase_den", "timebase_den"),
        "timestamp_human": hit.get("timestamp_human", ""),
        "selected_stream_index": _pick_field(hit, "selected_stream_index", "stream_index"),
        "candidate_type": "POINT",
        "evidence_class": "MATCHED",
        "binding_eligible": False,
        "thumbnail_path": thumb_path,
        "thumbnail_status": thumb_status,
    }


def runtime_provenance_dict(runtime: Any) -> dict[str, Any]:
    """Return canonical runtime provenance dictionary for query responses."""
    return {
        "fake": bool(getattr(runtime, "fake", False)),
        "runtime_identity": getattr(runtime, "runtime_identity", None),
    }


def build_query_result_v2(
    operation: str,
    result: Mapping[str, Any],
    runtime: Any,
    candidates: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Assemble the canonical vip_fvs.query_result.v2 envelope."""
    envelope: dict[str, Any] = {
        "schema": QUERY_RESULT_V2_SCHEMA,
        "operation": operation,
        "generation_id": result["generation_id"],
        "space_id": result["space_id"],
        "query_count": int(result.get("query_count", 1)),
        "runtime": dict(result.get("runtime", runtime_provenance_dict(runtime))),
        "runtime_mode": "fake" if getattr(runtime, "fake", False) else "real",
        "candidates": [dict(candidate) for candidate in candidates],
    }
    if result.get("manifest_digest") is not None:
        envelope["manifest_digest"] = result["manifest_digest"]
    return envelope


def preview_cli_status(receipt_status: str, verifier_status: str, qc_status: str) -> str:
    """Map preview receipt/verifier/QC statuses to CLI PASS, BLOCKED, or FAIL."""
    if (receipt_status, verifier_status, qc_status) == ("SUCCEEDED", "PASS", "PASS"):
        return "PASS"
    all_statuses = {receipt_status, verifier_status, qc_status}
    if all_statuses & {"FAIL", "FAILED"}:
        return "FAIL"
    return "BLOCKED" if "BLOCKED" in all_statuses else "FAIL"


__all__ = [
    "ALLOWED_THUMBNAIL_STATUSES",
    "QUERY_RESULT_V2_SCHEMA",
    "build_query_result_v2",
    "normalize_local_hit_to_candidate",
    "preview_cli_status",
    "runtime_provenance_dict",
    "validate_thumbnail_status",
]
