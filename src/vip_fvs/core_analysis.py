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
from .pilot_authorization import PilotAuthorization, PilotAuthorizationError, load_pilot_authorization
from .query_analysis_authorization import (
    QueryAnalysisScope,
    SyntheticFixtureGrant,
    load_synthetic_fixture_grant,
    require_query_analysis_authorization,
    require_synthetic_fixture_grant,
)
from .semantic_index import SemanticSpace
from .source_snapshot import VerifiedSourceSnapshot, verify_snapshot_evidence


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
    fixture_grant: SyntheticFixtureGrant | None = None
    fixture_grant_path: Path | None = None
    source_snapshot: VerifiedSourceSnapshot | None = None
    authorization: Any = None
    authorization_path: Path | None = None
    model_root: Path | None = None


@dataclass(frozen=True)
class CoreAnalysisOutcome:
    report: dict[str, Any]
    report_path: Path
    summary: dict[str, Any]


class CoreAnalysisRefusal(ValueError):
    """A named, non-success outcome with no report publication."""
    exit_code: int = 2


def _refuse(code: str) -> CoreAnalysisRefusal:
    return CoreAnalysisRefusal(code)


def _field(value: Any, name: str, default: Any = None) -> Any:
    return value.get(name, default) if isinstance(value, Mapping) else getattr(value, name, default)


def _summary_count(summary: Any, key: str) -> int:
    value = _field(summary, key)
    if type(value) is not int or value < 0:
        raise _refuse("INDEX_SUMMARY_UNPROVABLE")
    return value


def _query_digest(query: str) -> str:
    canonical = json.dumps(query.strip(), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _sha256_file_streaming(path: Path) -> str:
    """Compute SHA-256 of ``path`` using bounded 1 MiB streaming chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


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


def _analyze_real_local_video(request: CoreAnalysisRequest) -> CoreAnalysisOutcome:
    if request.fixture_grant is not None or request.fixture_grant_path is not None:
        raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")
    if request.authorization is None and request.authorization_path is None:
        raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")
    if not isinstance(request.runtime, CheckedLocalSemanticRuntime) or request.runtime.fake:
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

    auth_from_obj = request.authorization
    if auth_from_obj is not None and not isinstance(auth_from_obj, PilotAuthorization):
        raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")
    auth_from_path: PilotAuthorization | None = None
    if request.authorization_path is not None:
        try:
            auth_from_path = load_pilot_authorization(request.authorization_path)
        except (OSError, ValueError, PilotAuthorizationError) as exc:
            raise _refuse(str(exc)) from exc
        if not isinstance(auth_from_path, PilotAuthorization):
            raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")
    if auth_from_obj is not None and auth_from_path is not None:
        if (
            auth_from_obj != auth_from_path
            or auth_from_obj.record_digest is None
            or auth_from_path.record_digest is None
            or auth_from_obj.record_digest != auth_from_path.record_digest
        ):
            raise _refuse("QUERY_ANALYSIS_AUTHORIZATION_CONFLICT")
    auth = auth_from_path if auth_from_path is not None else auth_from_obj
    if not isinstance(auth, PilotAuthorization):
        raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")

    if request.model_root is None or request.source_snapshot is None or request.selected_stream_index is None:
        raise _refuse("QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED")

    source_path = Path(request.source_path).expanduser().absolute()
    if source_path.is_symlink():
        raise _refuse("LOCAL_SOURCE_REQUIRED")

    from persistent_local_index.model_space import semantic_space_id
    real_scope = QueryAnalysisScope(
        source_path=source_path,
        source_revision_id=request.source_revision_id,
        source_sha256=auth.source_sha256,
        query_digest=_query_digest(request.query),
        model_root=Path(request.model_root).expanduser().resolve(strict=False),
        model_identity=request.semantic_space.model_identity,
        model_revision=request.semantic_space.frozen_revision,
        weights_sha256=request.semantic_space.weights_sha256,
        semantic_space_id=semantic_space_id(request.semantic_space),
        index_root=Path(request.index_root).expanduser().resolve(strict=False),
        output_root=Path(request.output_root).expanduser().resolve(strict=True),
        selected_stream_index=request.selected_stream_index,
    )
    try:
        require_query_analysis_authorization(auth, real_scope)
    except PilotAuthorizationError as exc:
        raise _refuse(str(exc)) from exc

    if not source_path.is_file():
        raise _refuse("LOCAL_SOURCE_REQUIRED")

    snapshot = request.source_snapshot
    try:
        snapshot_evidence = snapshot.as_evidence()
        verify_snapshot_evidence(snapshot_evidence)
    except Exception as exc:
        raise _refuse(str(exc) if str(exc).isupper() else "SNAPSHOT_EVIDENCE_INVALID") from exc
    if (snapshot.source_locator != str(source_path)
            or snapshot.source_revision_id != auth.source_revision_id
            or snapshot.sha256 != auth.source_sha256
            or snapshot.authorization_id != str(auth.authorization_id)):
        raise _refuse("QUERY_ANALYSIS_SNAPSHOT_BINDING_MISMATCH")

    try:
        source_sha256 = _sha256_file_streaming(source_path)
        source_byte_count = source_path.stat().st_size
    except OSError as exc:
        raise _refuse("LOCAL_SOURCE_UNREADABLE") from exc
    if source_sha256 != auth.source_sha256 or source_byte_count != snapshot.byte_count:
        raise _refuse("QUERY_ANALYSIS_SOURCE_DIGEST_MISMATCH")

    probe = request.probe_binding
    if probe is None:
        raise _refuse("SOURCE_PROBE_BINDING_MISMATCH")
    probe_path = Path(_field(probe, "source_path", ""))
    selected_stream_index = request.selected_stream_index
    if (probe_path.resolve(strict=False) != snapshot.snapshot_path.resolve(strict=False)
            or _field(probe, "source_locator", str(source_path)) != str(source_path)
            or _field(probe, "source_revision_id") != request.source_revision_id
            or _field(probe, "source_sha256") != source_sha256
            or _field(probe, "source_byte_count") != source_byte_count
            or type(selected_stream_index) is not int or selected_stream_index < 0
            or _field(probe, "selected_stream_index") != selected_stream_index):
        raise _refuse("SOURCE_PROBE_BINDING_MISMATCH")
    timebase_num, timebase_den = _field(probe, "timebase_num"), _field(probe, "timebase_den")
    if type(timebase_num) is not int or timebase_num <= 0 or type(timebase_den) is not int or timebase_den <= 0:
        raise _refuse("FILTER_TIMEBASE_MISSING")
    if selected_stream_index != auth.selected_stream_index:
        raise _refuse("SOURCE_PROBE_BINDING_MISMATCH")

    spec = request.engine.build_generation_spec(request.semantic_space)
    if _field(spec, "space") != request.semantic_space or not _field(spec, "generation_id") or not _field(spec, "space_id"):
        raise _refuse("GENERATION_IDENTITY_UNPROVABLE")
    index_root = Path(request.index_root)
    try:
        index_summary = request.engine.index_source(snapshot.snapshot_path, index_root, spec, request.runtime.image_embedder)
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
        source_locator=str(snapshot.snapshot_path),
        source_revision_id=request.source_revision_id,
        source_sha256=source_sha256,
        source_byte_count=source_byte_count,
        selected_stream_index=selected_stream_index,
        timebase_num=timebase_num,
        timebase_den=timebase_den,
        snapshot_evidence=snapshot_evidence,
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
    occurrence_id = f"real-occurrence:{auth.authorization_id}:{request.attempt_id}"
    report = {
        "schema_version": 1, "report_kind": "vip_fvs.query_driven_semantic_report.v1",
        "analysis_kind": "semantic_retrieval", "attempt_id": request.attempt_id,
        "stage_status": "SUCCEEDED", "result_kind": result_kind, "runtime_mode": "REAL",
        "source": {
            "source_locator": str(source_path), "source_revision_id": request.source_revision_id,
            "occurrence_id": occurrence_id,
            "pilot_authorization_digest": auth.record_digest,
            "authorization_id": str(auth.authorization_id),
            "source_sha256": source_sha256, "source_byte_count": source_byte_count,
            "stream_index": selected_stream_index,
            "timebase": {"num": timebase_num, "den": timebase_den},
            "probe_digest": _field(probe, "probe_digest", "NOT_OBSERVED"),
            "snapshot_identity": {
                "snapshot_id": snapshot_evidence["snapshot_id"],
                "manifest_sha256": snapshot_evidence["snapshot_manifest_sha256"],
                "authorization_id": str(auth.authorization_id),
                "evidence_state": "REAL_SNAPSHOT_VERIFIED",
            },
        },
        "model": {
            "identity": request.semantic_space.model_identity,
            "revision": request.semantic_space.frozen_revision,
            "weights_sha256": request.semantic_space.weights_sha256,
            "semantic_space_id": spec.space_id, "runtime_identity": request.runtime.runtime_identity,
            "runtime_mode": "REAL",
        },
        "generation": {
            "generation_id": spec.generation_id, "semantic_space_id": spec.space_id,
            "manifest_digest": evidence.manifest_digest,
            "source_sample_count": evidence.source_sample_count,
            "sampling_policy_id": spec.sampling_policy_id,
            "sampling_policy_version": spec.sampling_policy_version,
            "sampling_interval_seconds": spec.sampling_interval_seconds,
            "selected_stream_policy": spec.selected_stream_policy,
        },
        "query": {
            "text": request.query.strip(),
            "digest": _query_digest(request.query),
        },
        "matches": report_hits, "match_count": count,
        "limitations": [
            "semantic similarity is not a probability, event boundary, or editorial instruction",
            "CORE01 legacy interval remains BLOCKED_BY_CONTRACT",
            "structural PilotAuthorization validation does not by itself prove external Owner origin",
        ],
        "NOT_OBSERVED": [
            "cryptographic external owner signature",
            "semantic event bounds",
            "editorial suitability",
        ],
    }
    try:
        current_source_sha256 = _sha256_file_streaming(source_path)
    except OSError as exc:
        raise _refuse("SOURCE_CHANGED_BEFORE_PUBLICATION") from exc
    if current_source_sha256 != source_sha256:
        raise _refuse("SOURCE_CHANGED_BEFORE_PUBLICATION")
    try:
        if request.authorization_path is not None:
            current_auth = load_pilot_authorization(request.authorization_path)
            if current_auth != auth or current_auth.record_digest != auth.record_digest:
                raise ValueError("AUTHORIZATION_CHANGED_BEFORE_PUBLICATION")
            require_query_analysis_authorization(current_auth, real_scope)
        else:
            require_query_analysis_authorization(auth, real_scope)
    except Exception as exc:
        raise _refuse("QUERY_ANALYSIS_AUTHORIZATION_RECHECK_FAILED") from exc
    try:
        verify_snapshot_evidence(snapshot_evidence)
    except Exception as exc:
        raise _refuse("SNAPSHOT_EVIDENCE_RECHECK_FAILED") from exc
    try:
        report_path = publish_core_semantic_report(report, request.report_path, output_root=request.output_root)
    except Exception as exc:
        raise _refuse("REPORT_PUBLICATION_FAILED") from exc
    return CoreAnalysisOutcome(
        report=report, report_path=report_path,
        summary={"stage_status": "SUCCEEDED", "result_kind": result_kind,
                 "returned_candidates": len(report_hits), "total_eligible_matches": count["total_eligible"],
                 "total_eligible_state": count["total_eligible_state"], "report_path": str(report_path)},
    )


def analyze_local_video(request: CoreAnalysisRequest) -> CoreAnalysisOutcome:
    """Index and query one explicitly synthetic or authorized real source."""
    if request.real_mode:
        return _analyze_real_local_video(request)
    if request.authorization is not None or request.authorization_path is not None:
        raise _refuse("FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS")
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
    grant = request.fixture_grant
    if request.fixture_grant_path is not None:
        try:
            grant = load_synthetic_fixture_grant(request.fixture_grant_path)
        except ValueError as exc:
            raise _refuse(str(exc)) from exc
    if not isinstance(grant, SyntheticFixtureGrant) or request.source_snapshot is None:
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_REQUIRED")
    if request.selected_stream_index is None:
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_SCOPE_MISMATCH")
    from persistent_local_index.model_space import semantic_space_id
    initial_scope = {
        "occurrence_id": grant.occurrence_id, "authorization_id": grant.authorization_id,
        "source_locator": str(source_path), "source_revision_id": request.source_revision_id,
        "source_sha256": grant.source_sha256, "source_byte_count": grant.source_byte_count,
        "selected_stream_index": request.selected_stream_index,
        "timebase_num": grant.timebase_num, "timebase_den": grant.timebase_den,
        "query_digest": _query_digest(request.query),
        "model_identity": request.semantic_space.model_identity,
        "model_revision": request.semantic_space.frozen_revision,
        "weights_sha256": request.semantic_space.weights_sha256,
        "semantic_space_id": semantic_space_id(request.semantic_space),
        "output_root": str(Path(request.output_root).expanduser().resolve(strict=True)),
        "operation": "analyze-local",
    }
    try:
        require_synthetic_fixture_grant(grant, initial_scope, real_mode=request.real_mode)
        snapshot_evidence = request.source_snapshot.as_evidence()
        verify_snapshot_evidence(snapshot_evidence)
    except Exception as exc:
        raise _refuse(str(exc) if str(exc).isupper() else "SYNTHETIC_FIXTURE_GRANT_INVALID") from exc
    snapshot = request.source_snapshot
    if (snapshot.source_locator != str(source_path) or snapshot.source_revision_id != grant.source_revision_id
            or snapshot.sha256 != grant.source_sha256 or snapshot.byte_count != grant.source_byte_count
            or snapshot.authorization_id != grant.authorization_id):
        raise _refuse("SYNTHETIC_FIXTURE_SNAPSHOT_BINDING_MISMATCH")
    if source_path.is_symlink() or not source_path.is_file():
        raise _refuse("LOCAL_SOURCE_REQUIRED")
    try:
        source_sha256 = _sha256_file_streaming(source_path)
        source_byte_count = source_path.stat().st_size
    except OSError as exc:
        raise _refuse("LOCAL_SOURCE_UNREADABLE") from exc
    if source_sha256 != grant.source_sha256 or source_byte_count != grant.source_byte_count:
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_SOURCE_MISMATCH")
    probe = request.probe_binding
    if probe is None:
        raise _refuse("SYNTHETIC_PROBE_BINDING_REQUIRED")
    probe_path = Path(_field(probe, "source_path", ""))
    selected_stream_index = request.selected_stream_index
    if selected_stream_index is None:
        selected_stream_index = _field(probe, "selected_stream_index")
    if (probe_path.resolve(strict=False) != snapshot.snapshot_path.resolve(strict=False)
            or _field(probe, "source_locator", str(source_path)) != str(source_path)
            or _field(probe, "source_revision_id") != request.source_revision_id
            or _field(probe, "source_sha256") != source_sha256
            or _field(probe, "source_byte_count") != source_byte_count
            or type(selected_stream_index) is not int or selected_stream_index < 0
            or _field(probe, "selected_stream_index") != selected_stream_index):
        raise _refuse("SOURCE_PROBE_BINDING_MISMATCH")
    timebase_num, timebase_den = _field(probe, "timebase_num"), _field(probe, "timebase_den")
    if type(timebase_num) is not int or timebase_num <= 0 or type(timebase_den) is not int or timebase_den <= 0:
        raise _refuse("FILTER_TIMEBASE_MISSING")
    if (timebase_num != grant.timebase_num or timebase_den != grant.timebase_den
            or selected_stream_index != grant.selected_stream_index):
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_PROBE_MISMATCH")
    spec = request.engine.build_generation_spec(request.semantic_space)
    if _field(spec, "space") != request.semantic_space or not _field(spec, "generation_id") or not _field(spec, "space_id"):
        raise _refuse("GENERATION_IDENTITY_UNPROVABLE")
    index_root = Path(request.index_root)
    try:
        index_summary = request.engine.index_source(snapshot.snapshot_path, index_root, spec, request.runtime.image_embedder)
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
        source_locator=str(snapshot.snapshot_path),
        source_revision_id=request.source_revision_id,
        source_sha256=source_sha256,
        source_byte_count=source_byte_count,
        selected_stream_index=selected_stream_index,
        timebase_num=timebase_num,
        timebase_den=timebase_den,
        snapshot_evidence=snapshot_evidence,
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
        "source": {"source_locator": str(source_path), "source_revision_id": grant.source_revision_id,
                   "occurrence_id": grant.occurrence_id,
                   "synthetic_fixture_grant_digest": grant.record_digest,
                   "synthetic_fixture_generator": grant.generator,
                   "source_sha256": source_sha256, "source_byte_count": source_byte_count,
                   "stream_index": selected_stream_index,
                   "timebase": {"num": timebase_num, "den": timebase_den},
                   "probe_digest": _field(probe, "probe_digest", "NOT_OBSERVED"),
                   "snapshot_identity": {"snapshot_id": snapshot_evidence["snapshot_id"],
                                         "manifest_sha256": snapshot_evidence["snapshot_manifest_sha256"],
                                         "authorization_id": grant.authorization_id,
                                         "evidence_state": "SYNTHETIC_VERIFIED"}},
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
        "NOT_OBSERVED": ["authentic model inference", "semantic event bounds", "editorial suitability"],
    }
    # Recheck exact synthetic source bytes before publishing its report.
    try:
        current_source_sha256 = _sha256_file_streaming(source_path)
    except OSError as exc:
        raise _refuse("SOURCE_CHANGED_BEFORE_PUBLICATION") from exc
    if current_source_sha256 != source_sha256:
        raise _refuse("SOURCE_CHANGED_BEFORE_PUBLICATION")
    try:
        if request.fixture_grant_path is not None:
            current_grant = load_synthetic_fixture_grant(request.fixture_grant_path)
            require_synthetic_fixture_grant(current_grant, initial_scope, real_mode=request.real_mode)
        else:
            require_synthetic_fixture_grant(grant, initial_scope, real_mode=request.real_mode)
        verify_snapshot_evidence(snapshot_evidence)
    except Exception as exc:
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_RECHECK_FAILED") from exc
    try:
        report_path = publish_core_semantic_report(report, request.report_path, output_root=request.output_root)
    except Exception as exc:
        raise _refuse("REPORT_PUBLICATION_FAILED") from exc
    return CoreAnalysisOutcome(report=report, report_path=report_path,
                               summary={"stage_status": "SUCCEEDED", "result_kind": result_kind,
                                        "returned_candidates": len(report_hits), "total_eligible_matches": count["total_eligible"],
                                        "total_eligible_state": count["total_eligible_state"], "report_path": str(report_path)})


__all__ = ["CoreAnalysisOutcome", "CoreAnalysisRefusal", "CoreAnalysisRequest", "analyze_local_video"]
