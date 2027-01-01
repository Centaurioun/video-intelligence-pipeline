"""Project verified retrieval evidence into Bridge and MCP responses."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

from ._pilot_transport_config import _is_nonnegative_int, _is_positive_int


_APPROVED_EVIDENCE_CLASSES = frozenset({
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
})


@dataclass(frozen=True)
class _SerializationOptions:
    admission_receipt_sha256: str
    operational_release_sha256: str | None
    runtime: object
    authority_mode: str = "HARDWARE_SE"
    local_policy_sha256: str | None = None
    query_scope_mode: str = "FIXED_QUERY"


_SERIALIZATION_REQUIRED_KEYS = frozenset({
    "admission_receipt_sha256", "operational_release_sha256", "runtime",
})
_SERIALIZATION_ALL_KEYS = _SERIALIZATION_REQUIRED_KEYS | {
    "authority_mode", "local_policy_sha256", "query_scope_mode",
}


def _bind_serialization_options(options: dict[str, Any]) -> _SerializationOptions:
    missing = _SERIALIZATION_REQUIRED_KEYS - set(options)
    if missing:
        raise TypeError(f"missing required keyword-only arguments: {sorted(missing)}")
    unknown = set(options) - _SERIALIZATION_ALL_KEYS
    if unknown:
        raise TypeError(f"unexpected keyword argument {sorted(unknown)[0]!r}")
    return _SerializationOptions(**options)


def _has_valid_pilot_hit_coordinates(hit: Any) -> bool:
    if not _is_positive_int(hit.rank) or not _is_nonnegative_int(hit.stream_index):
        return False
    if type(hit.start_pts) is not int or type(hit.end_pts_exclusive) is not int:
        return False
    if hit.end_pts_exclusive <= hit.start_pts:
        return False
    return _is_positive_int(hit.timebase_num) and _is_positive_int(hit.timebase_den)


def _has_valid_pilot_hit_score_and_evidence(hit: Any) -> bool:
    if not isinstance(hit.score, (int, float)) or isinstance(hit.score, bool):
        return False
    if not math.isfinite(float(hit.score)):
        return False
    return hit.evidence_class in _APPROVED_EVIDENCE_CLASSES


def _project_serialized_window_hit(hit: Any) -> dict[str, Any]:
    bindings = [
        {
            "occurrence_id": binding.occurrence_id,
            "source_revision_id": binding.source_revision_id,
            "authorization_ref": binding.authorization_ref,
            "temporal_binding_sha256": binding.temporal_binding_sha256,
        }
        for binding in hit.occurrence_bindings
    ]
    return {
        "rank": hit.rank,
        "score": float(hit.score),
        "window_fingerprint": hit.window_fingerprint,
        "source_sha256": hit.source_sha256,
        "occurrence_bindings": bindings,
        "stream_index": hit.stream_index,
        "start_pts": hit.start_pts,
        "end_pts_exclusive": hit.end_pts_exclusive,
        "timebase_num": hit.timebase_num,
        "timebase_den": hit.timebase_den,
        "evidence_class": hit.evidence_class,
    }


def _validate_and_project_pilot_hit(hit: Any) -> dict[str, Any]:
    if not _has_valid_pilot_hit_coordinates(hit) or not _has_valid_pilot_hit_score_and_evidence(hit):
        raise ValueError("ACTUAL_PILOT_HIT_PROVENANCE_INVALID")
    return _project_serialized_window_hit(hit)


def _build_pilot_authority_receipt(
    result: Any,
    opts: _SerializationOptions,
    is_open_query: bool,
    limitation_marker: str,
) -> dict[str, Any]:
    receipt: dict[str, Any] = {
        "authority_id": result.run_id,
        "authority_sha256": result.authority_sha256,
        "admission_receipt_sha256": opts.admission_receipt_sha256,
        "query_sha256": result.query_sha256,
        "operational_release_sha256": opts.operational_release_sha256,
        "limitation_marker": limitation_marker,
    }
    if opts.authority_mode == "LOCAL_POLICY":
        receipt["authority_mode"] = "LOCAL_POLICY"
        receipt["local_policy_sha256"] = opts.local_policy_sha256
        if is_open_query:
            receipt["query_scope_mode"] = "OPEN_QUERY"
    return receipt
