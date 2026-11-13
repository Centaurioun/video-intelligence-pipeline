"""Canonical, evidence-limited V1 reports for query-driven semantic retrieval."""
from __future__ import annotations

import hashlib
import json
import math
import os
from fractions import Fraction
import secrets
from pathlib import Path
from typing import Any, Mapping


CORE_REPORT_SCHEMA_VERSION = 1
CORE_REPORT_KIND = "vip_fvs.query_driven_semantic_report.v1"
_EVIDENCE_CLASSES = {"MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE"}
_RESULTS = {"MATCHES_FOUND", "ZERO_MATCH", "REFUSED", "FAILED"}


def _positive_int(value: Any, code: str) -> int:
    if type(value) is not int or value <= 0:
        raise ValueError(code)
    return value


def format_rational_seconds(pts: int, timebase_num: int, timebase_den: int) -> dict[str, Any]:
    if type(pts) is not int:
        raise ValueError("SOURCE_PTS_INVALID")
    num = _positive_int(timebase_num, "TIMEBASE_INVALID")
    den = _positive_int(timebase_den, "TIMEBASE_INVALID")
    value = Fraction(pts * num, den)
    return {"num": value.numerator, "den": value.denominator, "canonical": f"{value.numerator}/{value.denominator}"}


def build_point_semantic_location(pts: int, timebase_num: int, timebase_den: int) -> dict[str, Any]:
    return {
        "location_kind": "POINT",
        "time_domain": "semantic_seconds",
        "position_seconds": format_rational_seconds(pts, timebase_num, timebase_den),
        "window_width_seconds": "NOT_OBSERVED",
    }


def _json_bytes(payload: Mapping[str, Any]) -> bytes:
    try:
        return (json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("CORE_REPORT_NOT_JSON_SAFE") from exc


def _canonical_bytes(report: Mapping[str, Any]) -> bytes:
    payload = dict(report)
    payload.pop("report_digest", None)
    return _json_bytes(payload)


def compute_core_report_digest(report: Mapping[str, Any]) -> str:
    if not isinstance(report, Mapping):
        raise ValueError("CORE_REPORT_INVALID")
    return hashlib.sha256(_canonical_bytes(report)).hexdigest()


def validate_core_semantic_report(report: Mapping[str, Any]) -> None:
    if not isinstance(report, Mapping):
        raise ValueError("CORE_REPORT_INVALID")
    required = {"schema_version", "report_kind", "analysis_kind", "attempt_id", "stage_status", "result_kind", "runtime_mode", "source", "model", "generation", "query", "matches", "match_count", "limitations", "NOT_OBSERVED"}
    if not required.issubset(report):
        raise ValueError("CORE_REPORT_REQUIRED_FIELD_MISSING")
    if report["schema_version"] != CORE_REPORT_SCHEMA_VERSION or report["report_kind"] != CORE_REPORT_KIND or report["analysis_kind"] != "semantic_retrieval":
        raise ValueError("CORE_REPORT_SCHEMA_UNSUPPORTED")
    if report["stage_status"] not in {"SUCCEEDED", "FAILED", "PARTIAL", "BLOCKED"} or report["result_kind"] not in _RESULTS:
        raise ValueError("CORE_REPORT_STATUS_INVALID")
    if report["runtime_mode"] not in {"SYNTHETIC", "REAL"}:
        raise ValueError("CORE_REPORT_RUNTIME_MODE_INVALID")
    if not isinstance(report["attempt_id"], str) or not report["attempt_id"].strip():
        raise ValueError("CORE_REPORT_ATTEMPT_ID_INVALID")
    if not isinstance(report["source"], Mapping) or not isinstance(report["model"], Mapping) or not isinstance(report["generation"], Mapping):
        raise ValueError("CORE_REPORT_IDENTITY_INVALID")
    source = report["source"]
    for key in ("source_locator", "source_revision_id", "source_sha256"):
        if not isinstance(source.get(key), str) or not source[key].strip():
            raise ValueError("CORE_REPORT_SOURCE_IDENTITY_REQUIRED")
    if len(source["source_sha256"]) != 64 or any(c not in "0123456789abcdef" for c in source["source_sha256"]):
        raise ValueError("CORE_REPORT_SOURCE_DIGEST_INVALID")
    if type(source.get("source_byte_count")) is not int or source["source_byte_count"] < 0:
        raise ValueError("CORE_REPORT_SOURCE_SIZE_INVALID")
    if type(source.get("stream_index")) is not int or source["stream_index"] < 0:
        raise ValueError("CORE_REPORT_STREAM_INVALID")
    timebase = source.get("timebase")
    if not isinstance(timebase, Mapping):
        raise ValueError("CORE_REPORT_TIMEBASE_REQUIRED")
    _positive_int(timebase.get("num"), "CORE_REPORT_TIMEBASE_INVALID")
    _positive_int(timebase.get("den"), "CORE_REPORT_TIMEBASE_INVALID")
    if not isinstance(report["model"].get("identity"), str) or not isinstance(report["model"].get("semantic_space_id"), str):
        raise ValueError("CORE_REPORT_MODEL_IDENTITY_REQUIRED")
    if report["model"].get("runtime_mode", report["runtime_mode"]) != report["runtime_mode"]:
        raise ValueError("CORE_REPORT_RUNTIME_MODE_MISMATCH")
    if not isinstance(report["generation"].get("generation_id"), str) or not report["generation"]["generation_id"]:
        raise ValueError("CORE_REPORT_GENERATION_ID_REQUIRED")
    if not isinstance(report["query"], Mapping) or not isinstance(report["query"].get("text"), str) or not report["query"]["text"].strip():
        raise ValueError("CORE_REPORT_QUERY_REQUIRED")
    matches = report["matches"]
    if not isinstance(matches, list):
        raise ValueError("CORE_REPORT_MATCHES_INVALID")
    counts = report["match_count"]
    if not isinstance(counts, Mapping) or counts.get("returned") != len(matches):
        raise ValueError("CORE_REPORT_MATCH_COUNT_INVALID")
    total_state = counts.get("total_eligible_state")
    if total_state not in {"OBSERVED", "NOT_OBSERVED"}:
        raise ValueError("CORE_REPORT_MATCH_COUNT_INVALID")
    total = counts.get("total_eligible")
    if total_state == "NOT_OBSERVED":
        if total != "NOT_OBSERVED":
            raise ValueError("CORE_REPORT_MATCH_TOTAL_INVALID")
    elif type(total) is not int or total < len(matches):
        raise ValueError("CORE_REPORT_MATCH_TOTAL_INVALID")
    if report["result_kind"] == "ZERO_MATCH":
        if report["stage_status"] != "SUCCEEDED" or matches or total_state != "OBSERVED" or total != 0:
            raise ValueError("CORE_REPORT_ZERO_MATCH_INVALID")
    elif report["result_kind"] == "MATCHES_FOUND" and (not matches or report["stage_status"] != "SUCCEEDED"):
        raise ValueError("CORE_REPORT_MATCH_RESULT_INVALID")
    for expected_rank, hit in enumerate(matches, 1):
        if not isinstance(hit, Mapping) or hit.get("rank") != expected_rank:
            raise ValueError("CORE_REPORT_MATCH_RANK_INVALID")
        if type(hit.get("row_id")) is not int or hit["row_id"] < 0:
            raise ValueError("CORE_REPORT_SAMPLE_ROW_REQUIRED")
        score = hit.get("score")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(float(score)):
            raise ValueError("CORE_REPORT_SCORE_INVALID")
        if hit.get("source_sha256") != source["source_sha256"] or hit.get("source_revision_id") != source["source_revision_id"] or hit.get("stream_index") != source["stream_index"]:
            raise ValueError("CORE_REPORT_MATCH_SOURCE_MISMATCH")
        if type(hit.get("source_pts")) is not int:
            raise ValueError("CORE_REPORT_SOURCE_PTS_INVALID")
        hit_tb = hit.get("timebase")
        if not isinstance(hit_tb, Mapping) or dict(hit_tb) != dict(timebase):
            raise ValueError("CORE_REPORT_MATCH_TIMEBASE_MISMATCH")
        point = hit.get("approx_semantic_location")
        if not isinstance(point, Mapping) or point.get("location_kind") != "POINT" or point.get("time_domain") != "semantic_seconds":
            raise ValueError("CORE_REPORT_SEMANTIC_LOCATION_INVALID")
        if "start" in point or "end" in point or point.get("window_width_seconds") != "NOT_OBSERVED" or point.get("position_seconds") != format_rational_seconds(hit["source_pts"], hit_tb["num"], hit_tb["den"]):
            raise ValueError("CORE_REPORT_SEMANTIC_POINT_INVALID")
        relevance = hit.get("relevance")
        if not isinstance(relevance, Mapping) or relevance.get("evidence_class") != "MATCHED" or relevance.get("binding_eligible") is not False:
            raise ValueError("CORE_REPORT_MATCH_EVIDENCE_INVALID")
        timing = hit.get("timing")
        if not isinstance(timing, Mapping) or timing.get("evidence_class") != "MEASURED" or timing.get("availability") != "OBSERVED":
            raise ValueError("CORE_REPORT_TIMING_EVIDENCE_INVALID")
    if not isinstance(report["limitations"], list) or not isinstance(report["NOT_OBSERVED"], list):
        raise ValueError("CORE_REPORT_AVAILABILITY_INVALID")
    digest = report.get("report_digest")
    if digest is not None and digest != compute_core_report_digest(report):
        raise ValueError("CORE_REPORT_DIGEST_MISMATCH")


def publish_core_semantic_report(report: Mapping[str, Any], report_path: str | Path, *, output_root: str | Path) -> Path:
    validate_core_semantic_report(report)
    root = Path(output_root).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("CORE_REPORT_OUTPUT_ROOT_INVALID")
    requested = Path(report_path).expanduser()
    target = requested if requested.is_absolute() else root / requested
    parent = target.parent.resolve(strict=True)
    if parent != root and root not in parent.parents:
        raise ValueError("CORE_REPORT_OUTPUT_PATH_ESCAPE")
    target = parent / target.name
    if target.is_symlink():
        raise ValueError("CORE_REPORT_OUTPUT_SYMLINK_REFUSED")
    payload_report = dict(report)
    payload_report["report_digest"] = compute_core_report_digest(payload_report)
    validate_core_semantic_report(payload_report)
    payload = _json_bytes(payload_report)
    parent_fd = os.open(parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    temporary_name = ""
    try:
        for _ in range(10):
            temporary_name = f".core-report-{secrets.token_hex(12)}.tmp"
            try:
                fd = os.open(temporary_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600, dir_fd=parent_fd)
                break
            except FileExistsError:
                continue
        else:
            raise FileExistsError("CORE_REPORT_TEMP_NAME_EXHAUSTED")
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary_name, target.name, src_dir_fd=parent_fd, dst_dir_fd=parent_fd, follow_symlinks=False)
        os.fsync(parent_fd)
    finally:
        if temporary_name:
            try:
                os.unlink(temporary_name, dir_fd=parent_fd)
            except FileNotFoundError:
                pass
        os.close(parent_fd)
    return target


__all__ = ["CORE_REPORT_KIND", "CORE_REPORT_SCHEMA_VERSION", "build_point_semantic_location", "compute_core_report_digest", "format_rational_seconds", "publish_core_semantic_report", "validate_core_semantic_report"]
