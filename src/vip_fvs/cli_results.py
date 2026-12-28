"""Format discovery responses and redact product CLI failures."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from typing import Any


def _align_local_hit_metadata(hit: Mapping[str, Any]) -> dict[str, Any]:
    from ._thumbnail_state import validate_thumbnail_state

    thumb_path, thumb_status = validate_thumbnail_state(
        hit.get("thumbnail_path"),
        hit.get("thumbnail_status", "NOT_OBSERVED"),
    )
    aligned = dict(hit)
    aligned["location_kind"] = "POINT"
    aligned.setdefault("candidate_type", "POINT")
    aligned.setdefault("evidence_class", "MATCHED")
    aligned.setdefault("binding_eligible", False)
    aligned["thumbnail_path"] = thumb_path
    aligned["thumbnail_status"] = thumb_status
    return aligned


def _discovery_response(result: Any) -> Mapping[str, Any]:
    return {
        "operation": "query-multi",
        "response_version": "discovery-v1",
        "status": result.status,
        "index_availability": result.index_availability,
        "error_code": result.error_code,
        "metadata_filter_state": result.metadata_filter_state,
        "metadata_unknown_rows": result.metadata_unknown_rows,
        "candidates": [
            {
                "candidate_ref": candidate.candidate_ref,
                "generation_ref": candidate.generation_ref,
                "semantic_space_ref": candidate.semantic_space_ref,
                "source_revision_ref": candidate.source_revision_ref,
                "source_occurrence_ref": candidate.source_occurrence_ref,
                "query": candidate.query,
                "rank": candidate.rank,
                "score": candidate.score,
                "candidate_type": candidate.candidate_type,
                "interval_availability": getattr(candidate, "interval_availability", "UNAVAILABLE"),
                "interval_start_pts": getattr(candidate, "interval_start_pts", None),
                "interval_end_pts_exclusive": getattr(candidate, "interval_end_pts_exclusive", None),
                "interval_timebase_num": getattr(candidate, "interval_timebase_num", None),
                "interval_timebase_den": getattr(candidate, "interval_timebase_den", None),
                "interval_provenance": getattr(candidate, "interval_provenance", None),
                "evidence_class": candidate.evidence_class,
                "binding_eligible": candidate.binding_eligible,
                "source_sample_pts": candidate.source_sample_pts,
                "source_timebase_num": candidate.source_timebase_num,
                "source_timebase_den": candidate.source_timebase_den,
                "selected_stream_index": candidate.selected_stream_index,
                "stream_attribution_state": candidate.stream_attribution_state,
                "occurrence_identity_state": candidate.occurrence_identity_state,
                "source_availability": candidate.source_availability,
                "preview_availability": candidate.preview_availability,
            }
            for candidate in result.candidates
        ],
    }


def _index_command_succeeded(summary: Mapping[str, Any]) -> bool:
    for name in ("generation_id", "space_id"):
        if type(summary.get(name)) is not str or not summary[name].strip():
            return False
    failed = summary.get("failed", 0)
    if type(failed) is not int or failed != 0:
        return False
    return _valid_index_counts(summary)


def _valid_index_counts(summary: Mapping[str, Any]) -> bool:
    counts = [summary[key] for key in ("indexed", "skipped", "reused") if key in summary]
    return bool(counts) and all(type(count) is int and count >= 0 for count in counts)


def _runtime_mode(runtime: Any) -> str:
    from .local_semantic import CheckedRealEG2Runtime, CheckedSyntheticEG2Runtime

    if type(runtime) is CheckedRealEG2Runtime:
        return "synthetic-eg2-test-double" if runtime.is_test_double else "real-eg2"
    if type(runtime) is CheckedSyntheticEG2Runtime:
        return "synthetic-eg2"
    return "fake" if runtime.fake else "real"


def _emit_product_result(result: Any, runtime: Any, *, is_index: bool) -> int:
    if not isinstance(result, Mapping):
        raise ValueError("INDEX_LOCAL_INVALID_SUMMARY_SHAPE")
    summary = dict(result)
    summary["runtime_mode"] = _runtime_mode(runtime)
    print(json.dumps(summary, sort_keys=True, separators=(",", ":")))
    return 0 if not is_index or _index_command_succeeded(summary) else 1


_PRODUCT_ERROR_CODE_RE = re.compile(r"^[A-Z][A-Z0-9_-]{0,119}$")
_SAFE_ERROR_DETAIL_TOKEN_RE = re.compile(r"^(?:--[a-z][a-z0-9-]{0,63}|[A-Z][A-Z0-9_-]{1,119})$")


def _sanitize_cli_error_detail(raw_detail: str) -> str | None:
    """Retain only safe CLI flags or uppercase error tokens, stripping paths and query text."""
    safe_tokens: list[str] = []
    for part in raw_detail.split(","):
        token = part.strip()
        if ":" in token:
            token = token.partition(":")[0].strip()
        if _SAFE_ERROR_DETAIL_TOKEN_RE.fullmatch(token):
            safe_tokens.append(token)
    if not safe_tokens:
        return None
    joined = ",".join(safe_tokens)
    return joined if len(joined) <= 256 else joined[:256]


def _parse_product_cli_error(exc: Exception) -> tuple[str, str | None]:
    """Parse structured refusal code and optional sanitized detail from an exception."""
    message = str(exc).strip()
    raw_code, sep, raw_detail = message.partition(":")
    candidate = raw_code.strip()
    if not _PRODUCT_ERROR_CODE_RE.fullmatch(candidate):
        return "PRODUCT_COMMAND_FAILED", None
    detail = _sanitize_cli_error_detail(raw_detail) if sep == ":" and raw_detail.strip() else None
    return candidate, detail


def _emit_personal_hits(args: Any, result: Any, evidence: Any) -> int:
    print(json.dumps({
        "command": args.command, "status": "SUCCEEDED", "generation_id": result.generation_id,
        "revision_id": result.revision_id, "hit_count": len(result.hits),
        "query_evidence": {
            "authorization_sha256": evidence.authorization_sha256,
            "authorization_mode": evidence.authorization_mode,
            "authorization_reference": evidence.authorization_reference,
            "query_attempt_id": evidence.query_attempt_id,
            "completion_sha256": evidence.completion_sha256,
            "query_sha256": evidence.query_sha256, "artifact_inventory_sha256": evidence.artifact_inventory_sha256,
            "query_implementation_sha256": evidence.query_implementation_sha256,
        },
        "execution": {
            "constructor_entries": evidence.execution.constructor_entries,
            "query_encoding_attempts": evidence.execution.query_encoding_attempts,
            "query_encoding_successes": evidence.execution.query_encoding_successes,
            "elapsed_wall_clock_ms": evidence.execution.elapsed_wall_clock_ms,
            "resource_observations": evidence.execution.resource_observations,
        },
        "hits": [{
            "rank": hit.rank, "score": hit.score, "source_sha256": hit.source_sha256,
            "start_pts": hit.start_pts, "end_pts_exclusive": hit.end_pts_exclusive,
            "timebase_num": hit.timebase_num, "timebase_den": hit.timebase_den,
            "occurrences": [{"occurrence_id": binding.occurrence_id,
                             "source_revision_id": binding.source_revision_id,
                             "temporal_binding_sha256": binding.temporal_binding_sha256}
                            for binding in hit.occurrence_bindings],
        } for hit in result.hits],
    }, sort_keys=True, separators=(",", ":")))
    return 0


def _artifact_metadata(bundle):
    img_meta_by_ref: dict[str, dict[str, Any]] = {}
    for item in bundle.get("items", ()):
        for art in item.get("visual_artifacts", ()):
            ref = art.get("image_ref")
            if isinstance(ref, str):
                img_meta_by_ref[ref] = art
    return img_meta_by_ref


def encode_visual_response(command, bundle, image_bytes, budget) -> bytes:
    import base64
    import hashlib
    from .visual_rag_contracts import VisualRagBudget

    images_out: list[dict[str, Any]] = []
    img_meta_by_ref = _artifact_metadata(bundle)
    for idx, raw in enumerate(image_bytes):
        ref = f"image_content[{idx}]"
        art_meta = img_meta_by_ref.get(ref, {})
        images_out.append(
            {
                "image_ref": ref,
                "artifact_sha256": art_meta.get("artifact_sha256") or hashlib.sha256(raw).hexdigest(),
                "mime_type": art_meta.get("mime_type", "image/png"),
                "data_base64": base64.b64encode(raw).decode("ascii"),
            }
        )
    payload = dict(bundle)
    payload["command"] = command
    payload["images"] = images_out
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    max_resp = (
        budget.max_serialized_response_bytes
        if budget is not None
        else VisualRagBudget.max_serialized_response_bytes
    )
    if len(encoded) + 1 > max_resp:
        raise ValueError("VISUAL_RAG_BUDGET_EXCEEDED")
    return encoded


def run_reference_command(args, handler, fallback: str) -> int:
    try:
        return handler(args)
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        message = str(exc).partition(":")[0]
        safe_code = message if re.fullmatch(r"[A-Z][A-Z0-9_:-]{0,119}", message) else fallback
        separators = None if args.command == "search-by-image" else (",", ":")
        print(json.dumps({"command": args.command, "status": "ERROR",
                          "error_code": safe_code, "error_type": type(exc).__name__},
                         sort_keys=True, separators=separators))
        return 1


def emit_command_error(args, exc: Exception) -> int:
    if args.command in {"analyze-local", "index-local", "index-multi", "query-local", "query-multi", "similar-multi", "query-video"}:
        error_code, error_detail = _parse_product_cli_error(exc)
        error_payload: dict[str, Any] = {
            "command": args.command,
            "error_code": error_code,
            "error_type": type(exc).__name__,
            "error": error_code,
        }
        if error_detail is not None:
            error_payload["error_detail"] = error_detail
        print(json.dumps(error_payload, sort_keys=True))
    else:
        print(json.dumps({"all_checks_passed": False, "error": str(exc)}, sort_keys=True))
    return getattr(exc, "exit_code", 2 if args.command == "analyze-local" else 1)
