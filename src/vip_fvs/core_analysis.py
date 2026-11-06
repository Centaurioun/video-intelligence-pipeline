"""One-source query-driven semantic report orchestration."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping

from .core_generation_evidence import SourceGenerationExpectation, inspect_single_source_generation
from .core_report import build_point_semantic_location, publish_core_semantic_report
from .local_semantic import CheckedLocalSemanticRuntime
from .semantic_index import SemanticSpace


@dataclass(frozen=True)
class CoreAnalysisRequest:
    source_path: Path
    query: str
    index_root: Path
    output_root: Path
    report_path: Path
    attempt_id: str
    source_revision_id: str
    runtime: Any
    semantic_space: Any
    engine: Any
    selected_stream_index: int | None = None
    top_k: int = 5
    real_mode: bool = False
    probe_binding: Any = None


@dataclass(frozen=True)
class CoreAnalysisOutcome:
    report: dict[str, Any]
    report_path: Path
    summary: dict[str, Any]


class CoreAnalysisRefusal(ValueError):
    """A named, non-success outcome with no report publication."""


def _refuse(code: str) -> CoreAnalysisRefusal:
    return CoreAnalysisRefusal(code)


def _field(value: Any, name: str, default: Any = None) -> Any:
    return value.get(name, default) if isinstance(value, Mapping) else getattr(value, name, default)


def _summary_count(summary: Any, key: str) -> int:
    value = _field(summary, key)
    if type(value) is not int or value < 0:
        raise _refuse("INDEX_SUMMARY_UNPROVABLE")
    return value


def _preflight_report_target(report_path: str | Path, output_root: str | Path) -> Path:
    root = Path(output_root).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise _refuse("REPORT_OUTPUT_ROOT_INVALID")
    requested = Path(report_path).expanduser()
    target = requested if requested.is_absolute() else root / requested
    try:
        parent = target.parent.resolve(strict=True)
    except OSError as exc:
        raise _refuse("REPORT_OUTPUT_PATH_INVALID") from exc
    if parent != root and root not in parent.parents:
        raise _refuse("REPORT_OUTPUT_PATH_ESCAPE")
    target = parent / target.name
    if target.exists() or target.is_symlink():
        raise _refuse("REPORT_OUTPUT_EXISTS")
    return target


def analyze_local_video(request: CoreAnalysisRequest) -> CoreAnalysisOutcome:
    """Index and query one explicitly synthetic source; REAL is hard-disabled."""
    if request.real_mode:
        raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")
    if not isinstance(request.runtime, CheckedLocalSemanticRuntime) or not request.runtime.fake:
        raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")
    if not isinstance(request.semantic_space, SemanticSpace) or request.semantic_space != request.runtime.semantic_space:
        raise _refuse("SEMANTIC_SPACE_RUNTIME_MISMATCH")
    if type(request.top_k) is not int or request.top_k <= 0:
        raise _refuse("INVALID_TOP_K")
    if not isinstance(request.query, str) or not request.query.strip():
        raise _refuse("QUERY_REQUIRED")
    if not isinstance(request.attempt_id, str) or not request.attempt_id.strip() or not isinstance(request.source_revision_id, str) or not request.source_revision_id.strip():
        raise _refuse("SOURCE_REVISION_OR_ATTEMPT_REQUIRED")
    _preflight_report_target(request.report_path, request.output_root)
    source_path = Path(request.source_path).expanduser().absolute()
    if source_path.is_symlink() or not source_path.is_file():
        raise _refuse("LOCAL_SOURCE_REQUIRED")
    try:
        source_bytes_digest = hashlib.sha256()
        with source_path.open("rb") as source_file:
            for chunk in iter(lambda: source_file.read(1 << 20), b""):
                source_bytes_digest.update(chunk)
        source_sha256 = source_bytes_digest.hexdigest()
        source_byte_count = source_path.stat().st_size
    except OSError as exc:
        raise _refuse("LOCAL_SOURCE_UNREADABLE") from exc
    probe = request.probe_binding
    if probe is None:
        raise _refuse("SYNTHETIC_PROBE_BINDING_REQUIRED")
    probe_path = Path(_field(probe, "source_path", ""))
    selected_stream_index = request.selected_stream_index
    if selected_stream_index is None:
        selected_stream_index = _field(probe, "selected_stream_index")
    if (probe_path.resolve(strict=False) != source_path.resolve(strict=False)
            or _field(probe, "source_revision_id") != request.source_revision_id
            or _field(probe, "source_sha256") != source_sha256
            or _field(probe, "source_byte_count") != source_byte_count
            or type(selected_stream_index) is not int or selected_stream_index < 0
            or _field(probe, "selected_stream_index") != selected_stream_index):
        raise _refuse("SOURCE_PROBE_BINDING_MISMATCH")
    timebase_num, timebase_den = _field(probe, "timebase_num"), _field(probe, "timebase_den")
    if type(timebase_num) is not int or timebase_num <= 0 or type(timebase_den) is not int or timebase_den <= 0:
        raise _refuse("FILTER_TIMEBASE_MISSING")
    spec = request.engine.build_generation_spec(request.semantic_space)
    if _field(spec, "space") != request.semantic_space or not _field(spec, "generation_id") or not _field(spec, "space_id"):
        raise _refuse("GENERATION_IDENTITY_UNPROVABLE")
    index_root = Path(request.index_root)
    try:
        index_summary = request.engine.index_source(source_path, index_root, spec, request.runtime.image_embedder)
    except Exception as exc:
        raise _refuse("INDEXING_FAILED") from exc
    failed = _summary_count(index_summary, "failed")
    indexed = _summary_count(index_summary, "indexed")
    skipped = _summary_count(index_summary, "skipped")
    reused = _summary_count(index_summary, "reused")
    if failed or indexed + skipped + reused == 0:
        raise _refuse("INDEXING_FAILED" if failed else "INDEX_DISPOSITION_UNPROVABLE")
    generation_root = index_root / "generations" / spec.generation_id
    expectation = SourceGenerationExpectation(
        generation_id=spec.generation_id,
        semantic_space_id=spec.space_id,
        source_locator=str(source_path),
        source_revision_id=request.source_revision_id,
        source_sha256=source_sha256,
        source_byte_count=source_byte_count,
        selected_stream_index=selected_stream_index,
        timebase_num=timebase_num,
        timebase_den=timebase_den,
    )
    evidence = inspect_single_source_generation(generation_root / "index.sqlite", generation_root / "manifest.json", expected=expectation)
    if evidence.eligibility_state != "SINGLE_SOURCE_VERIFIED":
        raise _refuse("SOURCE_SCOPE_UNPROVABLE")
    try:
        results = request.engine.query(index_root, spec, [request.query], request.runtime.text_embedder, top_k=request.top_k)
        hits = results[request.query]
    except Exception as exc:
        raise _refuse("QUERY_FAILED") from exc
    if not isinstance(hits, (tuple, list)):
        raise _refuse("QUERY_RESULT_UNPROVABLE")
    report_hits: list[dict[str, Any]] = []
    for expected_rank, hit in enumerate(hits, 1):
        row_id = _field(hit, "row_id")
        if type(row_id) is not int or row_id not in evidence.sample_rows:
            raise _refuse("SEARCH_HIT_SAMPLE_ROW_UNPROVEN")
        row = evidence.sample_rows[row_id]
        rank, score = _field(hit, "rank"), _field(hit, "score")
        if rank != expected_rank or isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(float(score)):
            raise _refuse("SEARCH_HIT_RANK_OR_SCORE_INVALID")
        for attr, row_key in (("source_sha256", "source_sha256"), ("stream_index", "stream_index"), ("pts", "pts"), ("timebase_num", "timebase_num"), ("timebase_den", "timebase_den")):
            value = _field(hit, attr)
            if value is not None and value != row[row_key]:
                raise _refuse("SEARCH_HIT_SAMPLE_ROW_MISMATCH")
        report_hits.append({
            "row_id": row_id, "rank": rank, "score": float(score),
            "source_sha256": source_sha256, "source_revision_id": request.source_revision_id,
            "stream_index": row["stream_index"], "source_pts": row["pts"],
            "timebase": {"num": row["timebase_num"], "den": row["timebase_den"]},
            "approx_semantic_location": build_point_semantic_location(row["pts"], row["timebase_num"], row["timebase_den"]),
            "relevance": {"evidence_class": "MATCHED", "binding_eligible": False},
            "timing": {"evidence_class": "MEASURED", "availability": "OBSERVED"},
        })
    if len(report_hits) > request.top_k:
        raise _refuse("QUERY_TOP_K_CONTRACT_VIOLATION")
    result_kind = "MATCHES_FOUND" if report_hits else "ZERO_MATCH"
    saturated = len(report_hits) == request.top_k and request.top_k > 0
    count = {"returned": len(report_hits), "total_eligible": "NOT_OBSERVED" if saturated else len(report_hits),
             "total_eligible_state": "NOT_OBSERVED" if saturated else "OBSERVED"}
    report = {
        "schema_version": 1, "report_kind": "vip_fvs.query_driven_semantic_report.v1",
        "analysis_kind": "semantic_retrieval", "attempt_id": request.attempt_id,
        "stage_status": "SUCCEEDED", "result_kind": result_kind, "runtime_mode": "SYNTHETIC",
        "source": {"source_locator": str(source_path), "source_revision_id": request.source_revision_id,
                   "source_sha256": source_sha256, "source_byte_count": source_byte_count,
                   "stream_index": selected_stream_index,
                   "timebase": {"num": timebase_num, "den": timebase_den},
                   "probe_digest": _field(probe, "probe_digest", "NOT_OBSERVED"),
                   "snapshot_identity": "NOT_OBSERVED"},
        "model": {"identity": request.semantic_space.model_identity,
                  "revision": request.semantic_space.frozen_revision,
                  "weights_sha256": request.semantic_space.weights_sha256,
                  "semantic_space_id": spec.space_id, "runtime_identity": request.runtime.runtime_identity,
                  "runtime_mode": "SYNTHETIC"},
        "generation": {"generation_id": spec.generation_id, "semantic_space_id": spec.space_id,
                       "manifest_digest": evidence.manifest_digest,
                       "source_sample_count": evidence.source_sample_count,
                       "sampling_policy_id": spec.sampling_policy_id,
                       "sampling_policy_version": spec.sampling_policy_version,
                       "sampling_interval_seconds": spec.sampling_interval_seconds,
                       "selected_stream_policy": spec.selected_stream_policy},
        "query": {"text": request.query.strip(),
                  "digest": hashlib.sha256(json.dumps(request.query.strip(), ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()},
        "matches": report_hits, "match_count": count,
        "limitations": ["semantic similarity is not a probability, event boundary, or editorial instruction", "CORE01 legacy interval remains BLOCKED_BY_CONTRACT"],
        "NOT_OBSERVED": ["authentic model inference", "source snapshot identity", "semantic event bounds", "editorial suitability"],
    }
    # Recheck exact synthetic source bytes before publishing its report.
    if hashlib.sha256(source_path.read_bytes()).hexdigest() != source_sha256:
        raise _refuse("SOURCE_CHANGED_BEFORE_PUBLICATION")
    try:
        report_path = publish_core_semantic_report(report, request.report_path, output_root=request.output_root)
    except Exception as exc:
        raise _refuse("REPORT_PUBLICATION_FAILED") from exc
    return CoreAnalysisOutcome(report=report, report_path=report_path,
                               summary={"stage_status": "SUCCEEDED", "result_kind": result_kind,
                                        "returned_candidates": len(report_hits), "total_eligible_matches": count["total_eligible"],
                                        "total_eligible_state": count["total_eligible_state"], "report_path": str(report_path)})


__all__ = ["CoreAnalysisOutcome", "CoreAnalysisRefusal", "CoreAnalysisRequest", "analyze_local_video"]
