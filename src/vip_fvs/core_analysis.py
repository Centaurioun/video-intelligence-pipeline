"""One-source query-driven semantic report orchestration."""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .core_generation_evidence import (
    SourceGenerationExpectation,
    inspect_single_source_generation,
)
from .core_report import build_point_semantic_location, publish_core_semantic_report
from .local_semantic import CheckedLocalSemanticRuntime
from .pilot_authorization import (
    PilotAuthorization,
    PilotAuthorizationError,
    load_pilot_authorization,
)
from .query_analysis_authorization import (
    QueryAnalysisScope,
    SyntheticFixtureGrant,
    load_synthetic_fixture_grant,
    require_query_analysis_authorization,
    require_synthetic_fixture_grant,
)
from .semantic_index import SemanticSpace
from .source_snapshot import VerifiedSourceSnapshot, verify_snapshot_evidence

_HIT_COMPARISON_FIELDS = (
    ("source_sha256", "source_sha256"),
    ("stream_index", "stream_index"),
    ("pts", "pts"),
    ("timebase_num", "timebase_num"),
    ("timebase_den", "timebase_den"),
)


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


@dataclass(frozen=True)
class _VerifiedSourceContext:
    source_path: Path
    source_sha256: str
    source_byte_count: int
    snapshot: VerifiedSourceSnapshot
    snapshot_evidence: dict[str, Any]


@dataclass(frozen=True)
class _ValidatedProbe:
    probe: Any
    selected_stream_index: int
    timebase_num: int
    timebase_den: int


@dataclass(frozen=True)
class _RealAuthorizationContext:
    auth: PilotAuthorization
    real_scope: QueryAnalysisScope
    source_ctx: _VerifiedSourceContext


@dataclass(frozen=True)
class _SyntheticGrantContext:
    grant: SyntheticFixtureGrant
    initial_scope: dict[str, Any]
    source_ctx: _VerifiedSourceContext


@dataclass(frozen=True)
class _QueryExecutionResult:
    spec: Any
    evidence: Any
    hits: tuple[Any, ...] | list[Any]


@dataclass(frozen=True)
class _ProjectedHits:
    report_hits: list[dict[str, Any]]
    result_kind: str
    match_count: dict[str, Any]


def _refuse(code: str) -> CoreAnalysisRefusal:
    return CoreAnalysisRefusal(code)


def _field(value: Any, name: str, default: Any = None) -> Any:
    return value.get(name, default) if isinstance(value, Mapping) else getattr(value, name, default)


def _is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_non_negative_int(value: Any) -> bool:
    return type(value) is int and value >= 0


def _is_positive_int(value: Any) -> bool:
    return type(value) is int and value > 0


def _is_finite_score(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(float(value))


def _summary_count(summary: Any, key: str) -> int:
    value = _field(summary, key)
    if not _is_non_negative_int(value):
        raise _refuse("INDEX_SUMMARY_UNPROVABLE")
    return value


def _query_digest(query: str) -> str:
    canonical = json.dumps(query.strip(), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _sha256_file_streaming(source_path: Path) -> str:
    """Compute SHA-256 of ``source_path`` in bounded 1 MiB streaming chunks."""
    digest = hashlib.sha256()
    with source_path.open("rb") as source_file:
        for chunk in iter(lambda: source_file.read(1 << 20), b""):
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


def _validate_common_request(request: CoreAnalysisRequest) -> None:
    if not isinstance(request.semantic_space, SemanticSpace):
        raise _refuse("SEMANTIC_SPACE_RUNTIME_MISMATCH")
    if request.semantic_space != request.runtime.semantic_space:
        raise _refuse("SEMANTIC_SPACE_RUNTIME_MISMATCH")
    if not _is_positive_int(request.top_k):
        raise _refuse("INVALID_TOP_K")
    if not _is_non_empty_str(request.query):
        raise _refuse("QUERY_REQUIRED")
    if not _is_non_empty_str(request.attempt_id) or not _is_non_empty_str(request.source_revision_id):
        raise _refuse("SOURCE_REVISION_OR_ATTEMPT_REQUIRED")
    _preflight_report_target(request.report_path, request.output_root)


def _read_source_digest_and_size(source_path: Path) -> tuple[str, int]:
    try:
        return _sha256_file_streaming(source_path), source_path.stat().st_size
    except OSError as exc:
        raise _refuse("LOCAL_SOURCE_UNREADABLE") from exc


def _verify_source_unchanged(source_path: Path, expected_sha256: str) -> None:
    if _sha256_file_streaming(source_path) != expected_sha256:
        raise _refuse("SOURCE_CHANGED_BEFORE_PUBLICATION")


def _validate_probe_binding(
    request: CoreAnalysisRequest,
    source_ctx: _VerifiedSourceContext,
    *,
    missing_probe_code: str,
) -> _ValidatedProbe:
    probe = request.probe_binding
    if probe is None:
        raise _refuse(missing_probe_code)
    selected_stream_index = request.selected_stream_index
    if selected_stream_index is None:
        selected_stream_index = _field(probe, "selected_stream_index")
    probe_path = Path(_field(probe, "source_path", ""))
    actual_binding = (
        probe_path.resolve(strict=False),
        _field(probe, "source_locator", str(source_ctx.source_path)),
        _field(probe, "source_revision_id"),
        _field(probe, "source_sha256"),
        _field(probe, "source_byte_count"),
        _field(probe, "selected_stream_index"),
    )
    expected_binding = (
        source_ctx.snapshot.snapshot_path.resolve(strict=False),
        str(source_ctx.source_path),
        request.source_revision_id,
        source_ctx.source_sha256,
        source_ctx.source_byte_count,
        selected_stream_index,
    )
    if not _is_non_negative_int(selected_stream_index) or actual_binding != expected_binding:
        raise _refuse("SOURCE_PROBE_BINDING_MISMATCH")
    timebase_num, timebase_den = _field(probe, "timebase_num"), _field(probe, "timebase_den")
    if not _is_positive_int(timebase_num) or not _is_positive_int(timebase_den):
        raise _refuse("FILTER_TIMEBASE_MISSING")
    return _ValidatedProbe(probe, selected_stream_index, timebase_num, timebase_den)


def _validate_real_mode_entry(request: CoreAnalysisRequest) -> None:
    if request.fixture_grant is not None or request.fixture_grant_path is not None:
        raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")
    if request.authorization is None and request.authorization_path is None:
        raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")
    if not isinstance(request.runtime, CheckedLocalSemanticRuntime) or request.runtime.fake:
        raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")


def _load_pilot_authorization_from_path(authorization_path: Path) -> PilotAuthorization:
    try:
        loaded = load_pilot_authorization(authorization_path)
    except (OSError, ValueError, PilotAuthorizationError) as exc:
        raise _refuse(str(exc)) from exc
    if not isinstance(loaded, PilotAuthorization):
        raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")
    return loaded


def _authorizations_conflict(
    auth_from_obj: PilotAuthorization | None,
    auth_from_path: PilotAuthorization | None,
) -> bool:
    if auth_from_obj is None or auth_from_path is None:
        return False
    if auth_from_obj != auth_from_path:
        return True
    if auth_from_obj.record_digest is None or auth_from_path.record_digest is None:
        return True
    return auth_from_obj.record_digest != auth_from_path.record_digest


def _load_real_pilot_authorization(request: CoreAnalysisRequest) -> PilotAuthorization:
    auth_from_obj = request.authorization
    if auth_from_obj is not None and not isinstance(auth_from_obj, PilotAuthorization):
        raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")
    auth_from_path = (
        _load_pilot_authorization_from_path(request.authorization_path)
        if request.authorization_path is not None
        else None
    )
    if _authorizations_conflict(auth_from_obj, auth_from_path):
        raise _refuse("QUERY_ANALYSIS_AUTHORIZATION_CONFLICT")
    auth = auth_from_path if auth_from_path is not None else auth_from_obj
    if not isinstance(auth, PilotAuthorization):
        raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")
    return auth


def _build_real_query_scope(
    request: CoreAnalysisRequest,
    auth: PilotAuthorization,
    source_path: Path,
) -> QueryAnalysisScope:
    from persistent_local_index.model_space import semantic_space_id

    return QueryAnalysisScope(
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


def _verify_real_snapshot_and_source(
    request: CoreAnalysisRequest,
    auth: PilotAuthorization,
    source_path: Path,
) -> _VerifiedSourceContext:
    snapshot = request.source_snapshot
    try:
        snapshot_evidence = snapshot.as_evidence()
        verify_snapshot_evidence(snapshot_evidence)
    except Exception as exc:
        code = str(exc) if str(exc).isupper() else "SNAPSHOT_EVIDENCE_INVALID"
        raise _refuse(code) from exc
    actual = (snapshot.source_locator, snapshot.source_revision_id, snapshot.sha256, snapshot.authorization_id)
    expected = (str(source_path), auth.source_revision_id, auth.source_sha256, str(auth.authorization_id))
    if actual != expected:
        raise _refuse("QUERY_ANALYSIS_SNAPSHOT_BINDING_MISMATCH")
    source_sha256, source_byte_count = _read_source_digest_and_size(source_path)
    if source_sha256 != auth.source_sha256 or source_byte_count != snapshot.byte_count:
        raise _refuse("QUERY_ANALYSIS_SOURCE_DIGEST_MISMATCH")
    return _VerifiedSourceContext(source_path, source_sha256, source_byte_count, snapshot, snapshot_evidence)


def _prepare_real_analysis_context(request: CoreAnalysisRequest) -> _RealAuthorizationContext:
    auth = _load_real_pilot_authorization(request)
    if request.model_root is None or request.source_snapshot is None:
        raise _refuse("QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED")
    if request.selected_stream_index is None:
        raise _refuse("QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED")
    source_path = Path(request.source_path).expanduser().absolute()
    if source_path.is_symlink():
        raise _refuse("LOCAL_SOURCE_REQUIRED")
    real_scope = _build_real_query_scope(request, auth, source_path)
    try:
        require_query_analysis_authorization(auth, real_scope)
    except PilotAuthorizationError as exc:
        raise _refuse(str(exc)) from exc
    if not source_path.is_file():
        raise _refuse("LOCAL_SOURCE_REQUIRED")
    source_ctx = _verify_real_snapshot_and_source(request, auth, source_path)
    return _RealAuthorizationContext(auth=auth, real_scope=real_scope, source_ctx=source_ctx)


def _recheck_real_authorization(
    request: CoreAnalysisRequest,
    real_ctx: _RealAuthorizationContext,
) -> None:
    if request.authorization_path is None:
        require_query_analysis_authorization(real_ctx.auth, real_ctx.real_scope)
        return
    current_auth = load_pilot_authorization(request.authorization_path)
    if current_auth != real_ctx.auth or current_auth.record_digest != real_ctx.auth.record_digest:
        raise ValueError("AUTHORIZATION_CHANGED_BEFORE_PUBLICATION")
    require_query_analysis_authorization(current_auth, real_ctx.real_scope)


def _recheck_real_before_publication(
    request: CoreAnalysisRequest,
    real_ctx: _RealAuthorizationContext,
) -> None:
    _verify_source_unchanged(real_ctx.source_ctx.source_path, real_ctx.source_ctx.source_sha256)
    try:
        _recheck_real_authorization(request, real_ctx)
    except Exception as exc:
        raise _refuse("QUERY_ANALYSIS_AUTHORIZATION_RECHECK_FAILED") from exc
    try:
        verify_snapshot_evidence(real_ctx.source_ctx.snapshot_evidence)
    except Exception as exc:
        raise _refuse("SNAPSHOT_EVIDENCE_RECHECK_FAILED") from exc


def _validate_synthetic_mode_entry(request: CoreAnalysisRequest) -> None:
    if request.authorization is not None or request.authorization_path is not None:
        raise _refuse("FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS")
    if not isinstance(request.runtime, CheckedLocalSemanticRuntime) or not request.runtime.fake:
        raise _refuse("QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED")


def _load_synthetic_grant(request: CoreAnalysisRequest) -> SyntheticFixtureGrant:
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
    return grant


def _build_synthetic_initial_scope(
    request: CoreAnalysisRequest,
    grant: SyntheticFixtureGrant,
    source_path: Path,
) -> dict[str, Any]:
    from persistent_local_index.model_space import semantic_space_id

    return {
        "occurrence_id": grant.occurrence_id,
        "authorization_id": grant.authorization_id,
        "source_locator": str(source_path),
        "source_revision_id": request.source_revision_id,
        "source_sha256": grant.source_sha256,
        "source_byte_count": grant.source_byte_count,
        "selected_stream_index": request.selected_stream_index,
        "timebase_num": grant.timebase_num,
        "timebase_den": grant.timebase_den,
        "query_digest": _query_digest(request.query),
        "model_identity": request.semantic_space.model_identity,
        "model_revision": request.semantic_space.frozen_revision,
        "weights_sha256": request.semantic_space.weights_sha256,
        "semantic_space_id": semantic_space_id(request.semantic_space),
        "output_root": str(Path(request.output_root).expanduser().resolve(strict=True)),
        "operation": "analyze-local",
    }


def _verify_synthetic_snapshot_and_source(
    request: CoreAnalysisRequest,
    grant: SyntheticFixtureGrant,
    source_path: Path,
    snapshot_evidence: dict[str, Any],
) -> _VerifiedSourceContext:
    snapshot = request.source_snapshot
    actual = (
        snapshot.source_locator,
        snapshot.source_revision_id,
        snapshot.sha256,
        snapshot.byte_count,
        snapshot.authorization_id,
    )
    expected = (
        str(source_path),
        grant.source_revision_id,
        grant.source_sha256,
        grant.source_byte_count,
        grant.authorization_id,
    )
    if actual != expected:
        raise _refuse("SYNTHETIC_FIXTURE_SNAPSHOT_BINDING_MISMATCH")
    if source_path.is_symlink() or not source_path.is_file():
        raise _refuse("LOCAL_SOURCE_REQUIRED")
    source_sha256, source_byte_count = _read_source_digest_and_size(source_path)
    if source_sha256 != grant.source_sha256 or source_byte_count != grant.source_byte_count:
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_SOURCE_MISMATCH")
    return _VerifiedSourceContext(source_path, source_sha256, source_byte_count, snapshot, snapshot_evidence)


def _prepare_synthetic_analysis_context(request: CoreAnalysisRequest) -> _SyntheticGrantContext:
    source_path = Path(request.source_path).expanduser().absolute()
    grant = _load_synthetic_grant(request)
    initial_scope = _build_synthetic_initial_scope(request, grant, source_path)
    try:
        require_synthetic_fixture_grant(grant, initial_scope, real_mode=request.real_mode)
        snapshot_evidence = request.source_snapshot.as_evidence()
        verify_snapshot_evidence(snapshot_evidence)
    except Exception as exc:
        code = str(exc) if str(exc).isupper() else "SYNTHETIC_FIXTURE_GRANT_INVALID"
        raise _refuse(code) from exc
    source_ctx = _verify_synthetic_snapshot_and_source(request, grant, source_path, snapshot_evidence)
    return _SyntheticGrantContext(grant=grant, initial_scope=initial_scope, source_ctx=source_ctx)


def _recheck_synthetic_before_publication(
    request: CoreAnalysisRequest,
    synthetic_ctx: _SyntheticGrantContext,
) -> None:
    _verify_source_unchanged(
        synthetic_ctx.source_ctx.source_path,
        synthetic_ctx.source_ctx.source_sha256,
    )
    try:
        current_grant = (
            load_synthetic_fixture_grant(request.fixture_grant_path)
            if request.fixture_grant_path is not None
            else synthetic_ctx.grant
        )
        require_synthetic_fixture_grant(
            current_grant,
            synthetic_ctx.initial_scope,
            real_mode=request.real_mode,
        )
        verify_snapshot_evidence(synthetic_ctx.source_ctx.snapshot_evidence)
    except Exception as exc:
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_RECHECK_FAILED") from exc


def _index_and_verify_generation(
    request: CoreAnalysisRequest,
    source_ctx: _VerifiedSourceContext,
    validated_probe: _ValidatedProbe,
) -> tuple[Any, Any]:
    spec = request.engine.build_generation_spec(request.semantic_space)
    if _field(spec, "space") != request.semantic_space:
        raise _refuse("GENERATION_IDENTITY_UNPROVABLE")
    if not _field(spec, "generation_id") or not _field(spec, "space_id"):
        raise _refuse("GENERATION_IDENTITY_UNPROVABLE")
    index_root = Path(request.index_root)
    try:
        index_summary = request.engine.index_source(
            source_ctx.snapshot.snapshot_path, index_root, spec, request.runtime.image_embedder
        )
    except Exception as exc:
        raise _refuse("INDEXING_FAILED") from exc
    failed = _summary_count(index_summary, "failed")
    indexed = _summary_count(index_summary, "indexed")
    skipped = _summary_count(index_summary, "skipped")
    reused = _summary_count(index_summary, "reused")
    if failed:
        raise _refuse("INDEXING_FAILED")
    if indexed + skipped + reused == 0:
        raise _refuse("INDEX_DISPOSITION_UNPROVABLE")
    generation_root = index_root / "generations" / spec.generation_id
    expectation = SourceGenerationExpectation(
        generation_id=spec.generation_id,
        semantic_space_id=spec.space_id,
        source_locator=str(source_ctx.snapshot.snapshot_path),
        source_revision_id=request.source_revision_id,
        source_sha256=source_ctx.source_sha256,
        source_byte_count=source_ctx.source_byte_count,
        selected_stream_index=validated_probe.selected_stream_index,
        timebase_num=validated_probe.timebase_num,
        timebase_den=validated_probe.timebase_den,
        snapshot_evidence=source_ctx.snapshot_evidence,
    )
    evidence = inspect_single_source_generation(
        generation_root / "index.sqlite", generation_root / "manifest.json", expected=expectation
    )
    if evidence.eligibility_state != "SINGLE_SOURCE_VERIFIED":
        raise _refuse("SOURCE_SCOPE_UNPROVABLE")
    return spec, evidence


def _execute_semantic_query(request: CoreAnalysisRequest, spec: Any) -> tuple[Any, ...] | list[Any]:
    try:
        results = request.engine.query(
            Path(request.index_root), spec, [request.query], request.runtime.text_embedder, top_k=request.top_k
        )
        hits = results[request.query]
    except Exception as exc:
        raise _refuse("QUERY_FAILED") from exc
    if not isinstance(hits, (tuple, list)):
        raise _refuse("QUERY_RESULT_UNPROVABLE")
    return hits


def _run_index_and_query(
    request: CoreAnalysisRequest,
    source_ctx: _VerifiedSourceContext,
    validated_probe: _ValidatedProbe,
) -> _QueryExecutionResult:
    spec, evidence = _index_and_verify_generation(request, source_ctx, validated_probe)
    hits = _execute_semantic_query(request, spec)
    return _QueryExecutionResult(spec=spec, evidence=evidence, hits=hits)


def _validate_hit_row(hit: Any, expected_rank: int, row: Mapping[str, Any]) -> tuple[int, float]:
    rank, score = _field(hit, "rank"), _field(hit, "score")
    if rank != expected_rank or not _is_finite_score(score):
        raise _refuse("SEARCH_HIT_RANK_OR_SCORE_INVALID")
    for attr, row_key in _HIT_COMPARISON_FIELDS:
        value = _field(hit, attr)
        if value is not None and value != row[row_key]:
            raise _refuse("SEARCH_HIT_SAMPLE_ROW_MISMATCH")
    return rank, float(score)


def _project_verified_hits(
    request: CoreAnalysisRequest,
    source_ctx: _VerifiedSourceContext,
    execution: _QueryExecutionResult,
) -> _ProjectedHits:
    report_hits: list[dict[str, Any]] = []
    for expected_rank, hit in enumerate(execution.hits, 1):
        row_id = _field(hit, "row_id")
        if type(row_id) is not int or row_id not in execution.evidence.sample_rows:
            raise _refuse("SEARCH_HIT_SAMPLE_ROW_UNPROVEN")
        row = execution.evidence.sample_rows[row_id]
        rank, score = _validate_hit_row(hit, expected_rank, row)
        report_hits.append({
            "row_id": row_id,
            "rank": rank,
            "score": score,
            "source_sha256": source_ctx.source_sha256,
            "source_revision_id": request.source_revision_id,
            "stream_index": row["stream_index"],
            "source_pts": row["pts"],
            "timebase": {"num": row["timebase_num"], "den": row["timebase_den"]},
            "approx_semantic_location": build_point_semantic_location(
                row["pts"], row["timebase_num"], row["timebase_den"]
            ),
            "relevance": {"evidence_class": "MATCHED", "binding_eligible": False},
            "timing": {"evidence_class": "MEASURED", "availability": "OBSERVED"},
        })
    if len(report_hits) > request.top_k:
        raise _refuse("QUERY_TOP_K_CONTRACT_VIOLATION")
    result_kind = "MATCHES_FOUND" if report_hits else "ZERO_MATCH"
    saturated = len(report_hits) == request.top_k
    match_count = {
        "returned": len(report_hits),
        "total_eligible": "NOT_OBSERVED" if saturated else len(report_hits),
        "total_eligible_state": "NOT_OBSERVED" if saturated else "OBSERVED",
    }
    return _ProjectedHits(report_hits=report_hits, result_kind=result_kind, match_count=match_count)


def _build_common_source_section(
    source_ctx: _VerifiedSourceContext,
    validated_probe: _ValidatedProbe,
) -> dict[str, Any]:
    return {
        "source_locator": str(source_ctx.source_path),
        "source_sha256": source_ctx.source_sha256,
        "source_byte_count": source_ctx.source_byte_count,
        "stream_index": validated_probe.selected_stream_index,
        "timebase": {"num": validated_probe.timebase_num, "den": validated_probe.timebase_den},
        "probe_digest": _field(validated_probe.probe, "probe_digest", "NOT_OBSERVED"),
    }


def _build_report_envelope(
    request: CoreAnalysisRequest,
    execution: _QueryExecutionResult,
    projected: _ProjectedHits,
    mode_sections: Mapping[str, Any],
) -> dict[str, Any]:
    spec, evidence = execution.spec, execution.evidence
    runtime_mode = mode_sections["runtime_mode"]
    return {
        "schema_version": 1,
        "report_kind": "vip_fvs.query_driven_semantic_report.v1",
        "analysis_kind": "semantic_retrieval",
        "attempt_id": request.attempt_id,
        "stage_status": "SUCCEEDED",
        "result_kind": projected.result_kind,
        "runtime_mode": runtime_mode,
        "source": mode_sections["source"],
        "model": {
            "identity": request.semantic_space.model_identity,
            "revision": request.semantic_space.frozen_revision,
            "weights_sha256": request.semantic_space.weights_sha256,
            "semantic_space_id": spec.space_id,
            "runtime_identity": request.runtime.runtime_identity,
            "runtime_mode": runtime_mode,
        },
        "generation": {
            "generation_id": spec.generation_id,
            "semantic_space_id": spec.space_id,
            "manifest_digest": evidence.manifest_digest,
            "source_sample_count": evidence.source_sample_count,
            "sampling_policy_id": spec.sampling_policy_id,
            "sampling_policy_version": spec.sampling_policy_version,
            "sampling_interval_seconds": spec.sampling_interval_seconds,
            "selected_stream_policy": spec.selected_stream_policy,
        },
        "query": {"text": request.query.strip(), "digest": _query_digest(request.query)},
        "matches": projected.report_hits,
        "match_count": projected.match_count,
        "limitations": mode_sections["limitations"],
        "NOT_OBSERVED": mode_sections["NOT_OBSERVED"],
    }


def _build_real_report_sections(
    request: CoreAnalysisRequest,
    real_ctx: _RealAuthorizationContext,
    validated_probe: _ValidatedProbe,
) -> dict[str, Any]:
    auth, source_ctx = real_ctx.auth, real_ctx.source_ctx
    source = {
        **_build_common_source_section(source_ctx, validated_probe),
        "source_revision_id": request.source_revision_id,
        "occurrence_id": f"real-occurrence:{auth.authorization_id}:{request.attempt_id}",
        "pilot_authorization_digest": auth.record_digest,
        "authorization_id": str(auth.authorization_id),
        "snapshot_identity": {
            "snapshot_id": source_ctx.snapshot_evidence["snapshot_id"],
            "manifest_sha256": source_ctx.snapshot_evidence["snapshot_manifest_sha256"],
            "authorization_id": str(auth.authorization_id),
            "evidence_state": "REAL_SNAPSHOT_VERIFIED",
        },
    }
    return {
        "runtime_mode": "REAL",
        "source": source,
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


def _build_synthetic_report_sections(
    synthetic_ctx: _SyntheticGrantContext,
    validated_probe: _ValidatedProbe,
) -> dict[str, Any]:
    grant, source_ctx = synthetic_ctx.grant, synthetic_ctx.source_ctx
    source = {
        **_build_common_source_section(source_ctx, validated_probe),
        "source_revision_id": grant.source_revision_id,
        "occurrence_id": grant.occurrence_id,
        "synthetic_fixture_grant_digest": grant.record_digest,
        "synthetic_fixture_generator": grant.generator,
        "snapshot_identity": {
            "snapshot_id": source_ctx.snapshot_evidence["snapshot_id"],
            "manifest_sha256": source_ctx.snapshot_evidence["snapshot_manifest_sha256"],
            "authorization_id": grant.authorization_id,
            "evidence_state": "SYNTHETIC_VERIFIED",
        },
    }
    return {
        "runtime_mode": "SYNTHETIC",
        "source": source,
        "limitations": [
            "semantic similarity is not a probability, event boundary, or editorial instruction",
            "CORE01 legacy interval remains BLOCKED_BY_CONTRACT",
        ],
        "NOT_OBSERVED": [
            "authentic model inference",
            "semantic event bounds",
            "editorial suitability",
        ],
    }


def _publish_analysis_outcome(
    request: CoreAnalysisRequest,
    report: dict[str, Any],
    projected: _ProjectedHits,
) -> CoreAnalysisOutcome:
    try:
        report_path = publish_core_semantic_report(
            report, request.report_path, output_root=request.output_root
        )
    except Exception as exc:
        raise _refuse("REPORT_PUBLICATION_FAILED") from exc
    return CoreAnalysisOutcome(
        report=report,
        report_path=report_path,
        summary={
            "stage_status": "SUCCEEDED",
            "result_kind": projected.result_kind,
            "returned_candidates": len(projected.report_hits),
            "total_eligible_matches": projected.match_count["total_eligible"],
            "total_eligible_state": projected.match_count["total_eligible_state"],
            "report_path": str(report_path),
        },
    )


def _analyze_real_local_video(request: CoreAnalysisRequest) -> CoreAnalysisOutcome:
    _validate_real_mode_entry(request)
    _validate_common_request(request)
    real_ctx = _prepare_real_analysis_context(request)
    validated_probe = _validate_probe_binding(
        request, real_ctx.source_ctx, missing_probe_code="SOURCE_PROBE_BINDING_MISMATCH"
    )
    if validated_probe.selected_stream_index != real_ctx.auth.selected_stream_index:
        raise _refuse("SOURCE_PROBE_BINDING_MISMATCH")
    execution = _run_index_and_query(request, real_ctx.source_ctx, validated_probe)
    projected = _project_verified_hits(request, real_ctx.source_ctx, execution)
    mode_sections = _build_real_report_sections(request, real_ctx, validated_probe)
    report = _build_report_envelope(request, execution, projected, mode_sections)
    _recheck_real_before_publication(request, real_ctx)
    return _publish_analysis_outcome(request, report, projected)


def analyze_local_video(request: CoreAnalysisRequest) -> CoreAnalysisOutcome:
    """Index and query one explicitly synthetic or authorized real source."""
    if request.real_mode:
        return _analyze_real_local_video(request)
    _validate_synthetic_mode_entry(request)
    _validate_common_request(request)
    synthetic_ctx = _prepare_synthetic_analysis_context(request)
    validated_probe = _validate_probe_binding(
        request, synthetic_ctx.source_ctx, missing_probe_code="SYNTHETIC_PROBE_BINDING_REQUIRED"
    )
    grant = synthetic_ctx.grant
    actual_scope = (
        validated_probe.timebase_num,
        validated_probe.timebase_den,
        validated_probe.selected_stream_index,
    )
    expected_scope = (grant.timebase_num, grant.timebase_den, grant.selected_stream_index)
    if actual_scope != expected_scope:
        raise _refuse("SYNTHETIC_FIXTURE_GRANT_PROBE_MISMATCH")
    execution = _run_index_and_query(request, synthetic_ctx.source_ctx, validated_probe)
    projected = _project_verified_hits(request, synthetic_ctx.source_ctx, execution)
    mode_sections = _build_synthetic_report_sections(synthetic_ctx, validated_probe)
    report = _build_report_envelope(request, execution, projected, mode_sections)
    _recheck_synthetic_before_publication(request, synthetic_ctx)
    return _publish_analysis_outcome(request, report, projected)


__all__ = ["CoreAnalysisOutcome", "CoreAnalysisRefusal", "CoreAnalysisRequest", "analyze_local_video"]
