"""Candidate ingress and byte-bound Gate-3 refinement for the FVS.

Retrieval metadata remains a non-binding MATCHED candidate. Only the named
source bytes' freshly measured PTS table can support a source-native refinement.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from gate3.refinement_request import RefinementRequest


@dataclass(frozen=True)
class RefinementResult:
    candidate: Mapping[str, Any]
    measured_refinement: Mapping[str, Any]
    binding_eligible: bool
    source_digest_before: str
    source_digest_after: str


class RefinementRefusal(ValueError):
    """Fail-closed refusal before a source can produce a binding refinement."""


def _get(value: Any, name: str, default: Any = None) -> Any:
    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


def _sha256_regular_file(path: Path) -> str:
    """Hash a named regular file without following a final-component symlink."""
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise RefinementRefusal(f"named source is unavailable or a symlink: {path}") from exc
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise RefinementRefusal(f"named source is not a regular file: {path}")
        digest = hashlib.sha256()
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    finally:
        os.close(descriptor)


# Preserve the historical helper seam used by existing adapter regression tests.
_sha256 = _sha256_regular_file


def _candidate_record(
    hit: Any,
    request: RefinementRequest,
    source_digest: str,
) -> Mapping[str, Any]:
    """Retain candidate provenance while pinning its evidence as non-binding MATCHED."""
    incoming_revision = _get(hit, "source_revision_id")
    if incoming_revision is not None and incoming_revision != request.source_revision_id:
        raise RefinementRefusal("candidate source revision does not match refinement request")
    incoming_digest = _get(hit, "source_sha256", _get(hit, "source_content_digest"))
    if incoming_digest is not None and incoming_digest != request.expected_source_sha256:
        raise RefinementRefusal("candidate source digest does not match refinement request")
    incoming_path = _get(hit, "source_path")
    if incoming_path:
        try:
            if Path(incoming_path).resolve(strict=True) != Path(request.source_locator).resolve(strict=True):
                raise RefinementRefusal("candidate source locator does not match refinement request")
        except OSError as exc:
            raise RefinementRefusal("candidate source locator is unavailable") from exc

    timebase_num = _get(hit, "timebase_num", _get(hit, "time_base_num", 1))
    timebase_den = _get(hit, "timebase_den", _get(hit, "time_base_den", 1))
    raw = {
        "assertion_id": request.candidate_assertion_ref,
        "source_revision_id": request.source_revision_id,
        "interval_id": f"interval:{request.request_id}",
        "stream_index": request.selected_stream_index,
        "time_domain": "semantic_seconds",
        "origin_description": "semantic retrieval candidate; timing is non-binding",
        # Gate-3 A.1 requires integer endpoints even for a semantic candidate. These are
        # envelope placeholders only; the untouched retrieval claim is retained below.
        "start": 0,
        "end": 1,
        "endpoint_semantics": "half_open",
        "evidence_assertion_refs": [],
        "producer_attempt_id": request.producer_attempt_id,
        "evidence_class": "MATCHED",
        "producer_kind": "model",
        "invocation_ref": str(_get(hit, "invocation_ref", request.producer_attempt_id)),
        "precision": "semantic-window",
        "uncertainty": "unknown",
        "assertion_status": "ACTIVE",
        "refinement_eligibility": "NOT_ELIGIBLE",
        "binding_eligible": False,
        "time_base_or_rate": {"num": timebase_num, "den": timebase_den},
        "config_digest": str(_get(hit, "config_digest", "fvs-retrieval")),
        "source_content_digest": source_digest,
        "source_path": request.source_locator,
        "input_coverage": [],
        "method": {
            "method_kind": "model_scored",
            "tool": "persistent_local_index",
            "derivation": "semantic retrieval locator",
            "config_digest": str(_get(hit, "config_digest", "fvs-retrieval")),
        },
        "rank": _get(hit, "rank"),
        "score": _get(hit, "score"),
        "original_claim": dict(hit) if isinstance(hit, Mapping) else {
            key: getattr(hit, key)
            for key in ("pts", "timestamp_human", "rank", "score", "source_path")
            if hasattr(hit, key)
        },
    }
    for key in ("rank", "score"):
        if raw[key] is None:
            raw.pop(key)
    return raw


def _request_identity(request: RefinementRequest) -> dict[str, str]:
    payload = json.dumps(asdict(request), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return {
        "request_id": request.request_id,
        "candidate_assertion_ref": request.candidate_assertion_ref,
        "producer_attempt_id": request.producer_attempt_id,
        "idempotency_key": request.idempotency_key,
        "request_digest": hashlib.sha256(payload.encode("utf-8")).hexdigest(),
        "request": asdict(request),
    }


@dataclass(frozen=True)
class _Gate3Deps:
    container_module: Any
    parse_iso_bmff_timing: Any
    validate_candidate: Any
    pts_table_cls: Any
    time_base_cls: Any
    refine: Any
    is_binding_eligible: Any
    stream_identity_unproven: type[Exception]
    require_bound_stream_identity: Any


def _load_gate3_deps() -> _Gate3Deps:
    from gate3 import container as container_module
    from gate3.container import parse_iso_bmff_timing
    from gate3.ingress import validate_candidate
    from gate3.pts import PtsTable
    from gate3.rational import TimeBase
    from gate3.refinement import is_binding_eligible, refine
    from gate3.stream_identity import StreamIdentityUnproven
    from vip_fvs.stream_identity_gate import require_bound_stream_identity

    return _Gate3Deps(
        container_module=container_module,
        parse_iso_bmff_timing=parse_iso_bmff_timing,
        validate_candidate=validate_candidate,
        pts_table_cls=PtsTable,
        time_base_cls=TimeBase,
        refine=refine,
        is_binding_eligible=is_binding_eligible,
        stream_identity_unproven=StreamIdentityUnproven,
        require_bound_stream_identity=require_bound_stream_identity,
    )


def _is_exact_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _verify_source_digest(path: Path, expected_sha256: str) -> str:
    source_digest = _sha256(path)
    if source_digest != expected_sha256:
        raise RefinementRefusal("named source digest does not match refinement request")
    return source_digest


def _is_non_binding_matched(admitted: Any) -> bool:
    if not isinstance(admitted, Mapping):
        return False
    return (
        admitted.get("evidence_class") == "MATCHED"
        and admitted.get("binding_eligible") is False
    )


def _admit_semantic_candidate(
    candidate_provenance: Any,
    request: RefinementRequest,
    source_digest: str,
    validate_candidate: Any,
) -> Mapping[str, Any]:
    candidate = _candidate_record(candidate_provenance, request, source_digest)
    validation = validate_candidate(candidate, stage_idempotency_key=request.idempotency_key)
    if validation.get("disposition") == "REJECTED":
        raise RefinementRefusal(
            "Gate-3 ingress rejected candidate: " + ",".join(validation.get("reason_codes", ()))
        )
    admitted = validation.get("record")
    if not _is_non_binding_matched(admitted):
        raise RefinementRefusal("semantic candidate must remain MATCHED and non-binding")
    return admitted


def _verify_measured_digest(
    measured: Mapping[str, Any],
    path: Path,
    request: RefinementRequest,
    source_digest_before: str,
) -> None:
    measured_digest = measured.get("source_bytes_sha256")
    if measured_digest is None:
        if _sha256(path) != source_digest_before:
            # Older test seams omit the parser's byte digest. Require a stable named
            # file across that measurement boundary; production parsing supplies it.
            raise RefinementRefusal("source changed during refinement")
        return
    if not isinstance(measured_digest, str) or measured_digest != request.expected_source_sha256:
        raise RefinementRefusal("measured source digest does not match refinement request")


def _measure_source_timing(
    path: Path,
    request: RefinementRequest,
    source_digest_before: str,
    parse_iso_bmff_timing: Any,
) -> Mapping[str, Any]:
    try:
        measured = parse_iso_bmff_timing(path, selected_stream_index=request.selected_stream_index)
    except (OSError, ValueError) as exc:
        raise RefinementRefusal("named source timing could not be measured") from exc
    _verify_measured_digest(measured, path, request, source_digest_before)
    return measured


def _requires_stream_identity_proof(
    measured: Mapping[str, Any],
    container_module: Any,
) -> bool:
    explicit_ordinal = getattr(
        container_module,
        "EXPLICIT_SELECTION_DERIVATION",
        "explicitly_selected_trak_ordinal",
    )
    if measured.get("stream_identity_derivation") != explicit_ordinal:
        return False
    measured_stream_count = measured.get("stream_count")
    return _is_exact_int(measured_stream_count) and measured_stream_count > 1


def _require_proven_stream_identity(
    request: RefinementRequest,
    probe_artifact_path: str | Path | None,
    probe_digest: str | None,
    deps: _Gate3Deps,
) -> None:
    try:
        identity = deps.require_bound_stream_identity(
            container_path=request.source_locator,
            container_sha256=request.expected_source_sha256,
            probe_artifact_path=probe_artifact_path,
            probe_digest=probe_digest,
            selected_stream_index=request.selected_stream_index,
        )
    except deps.stream_identity_unproven as exc:
        raise RefinementRefusal(f"stream identity is unproven: {exc.reason}") from exc
    if identity.state != "PROVEN":
        reason = identity.reason or "BOUND-EVIDENCE-UNAVAILABLE"
        raise RefinementRefusal(f"stream identity is unproven: {reason}")


def _verify_stream_identity(
    request: RefinementRequest,
    measured: Mapping[str, Any],
    probe_binding: tuple[str | Path | None, str | None],
    deps: _Gate3Deps,
) -> None:
    # Explicit container ordinals require the integrated S2/S3 identity proof
    # before they can bind to the FFprobe stream namespace.
    if _requires_stream_identity_proof(measured, deps.container_module):
        probe_artifact_path, probe_digest = probe_binding
        _require_proven_stream_identity(request, probe_artifact_path, probe_digest, deps)
    measured_stream = measured.get("stream_index")
    if not _is_exact_int(measured_stream) or measured_stream != request.selected_stream_index:
        raise RefinementRefusal("measured stream does not match requested stream")


def _validate_media_timescale(
    measured: Mapping[str, Any],
    request: RefinementRequest,
) -> int:
    media_timescale = measured.get("media_timescale")
    if not _is_exact_int(media_timescale) or media_timescale <= 0:
        raise RefinementRefusal("measured media timebase is invalid")
    if request.expected_timebase is not None:
        expected_num, expected_den = request.expected_timebase
        if expected_num * media_timescale != expected_den:
            raise RefinementRefusal("declared expected timebase contradicts measured source timebase")
    return media_timescale


def _extract_exact_pts_ticks(measured: Mapping[str, Any]) -> tuple[int, ...]:
    measured_ticks = measured.get("pts_ticks")
    if not isinstance(measured_ticks, (tuple, list)):
        raise RefinementRefusal("measured source PTS table must contain exact integers")
    if not all(_is_exact_int(tick) for tick in measured_ticks):
        raise RefinementRefusal("measured source PTS table must contain exact integers")
    return tuple(measured_ticks)


def _build_validated_pts_table(
    measured: Mapping[str, Any],
    request: RefinementRequest,
    deps: _Gate3Deps,
) -> Any:
    media_timescale = _validate_media_timescale(measured, request)
    ticks = _extract_exact_pts_ticks(measured)
    try:
        table = deps.pts_table_cls(deps.time_base_cls(1, media_timescale), ticks)
    except ValueError as exc:
        raise RefinementRefusal("measured source PTS table is invalid") from exc
    if not table.is_boundary_member(request.requested_start_pts):
        raise RefinementRefusal("requested start endpoint is not a measured source PTS")
    return table


def _verify_refinement_result(
    path: Path,
    source_digest_before: str,
    refinement: Mapping[str, Any],
    is_binding_eligible: Any,
) -> str:
    source_digest_after = _sha256(path)
    if source_digest_after != source_digest_before:
        raise RefinementRefusal("source changed during refinement")
    if not is_binding_eligible(refinement):
        raise RefinementRefusal(
            "Gate-3 refinement is not binding-eligible: "
            + str(refinement.get("blocked", "authority predicate refused"))
        )
    if refinement.get("evidence_class") != "MEASURED":
        raise RefinementRefusal("binding-eligible refinement lacks MEASURED evidence class")
    return source_digest_after


def refine_requested_candidate(
    request: RefinementRequest,
    candidate_provenance: Any,
    *,
    tool_identity: Mapping[str, Any] | None = None,
    declared_rate: Any = None,
    snapshot_evidence: Mapping[str, Any] | None = None,
    probe_artifact_path: str | Path | None = None,
    probe_digest: str | None = None,
) -> RefinementResult:
    """Measure and bind a request against the exact named source bytes."""
    if not isinstance(request, RefinementRequest):
        raise TypeError("request must be a RefinementRequest")

    deps = _load_gate3_deps()
    path = Path(request.source_locator)
    source_digest_before = _verify_source_digest(path, request.expected_source_sha256)
    admitted = _admit_semantic_candidate(
        candidate_provenance, request, source_digest_before, deps.validate_candidate
    )
    measured = _measure_source_timing(
        path, request, source_digest_before, deps.parse_iso_bmff_timing
    )
    _verify_stream_identity(request, measured, (probe_artifact_path, probe_digest), deps)
    table = _build_validated_pts_table(measured, request, deps)
    requested_pts = (request.requested_start_pts, request.requested_end_pts)

    refinement = deps.refine(
        table,
        requested_pts,
        attempt_id=request.producer_attempt_id,
        tool_identity=dict(tool_identity or {"name": "gate3.refinement", "version": "pinned"}),
        time_domain="source_pts",
        precision="source-pts",
        retain_enumeration=True,
        source_revision_id=request.source_revision_id,
        source_content_digest=source_digest_before,
        stream_index=request.selected_stream_index,
        declared_rate=declared_rate,
        container_path=str(path),
        selected_stream_index=request.selected_stream_index,
        request_identity=_request_identity(request),
        snapshot_evidence=snapshot_evidence,
    )
    source_digest_after = _verify_refinement_result(
        path, source_digest_before, refinement, deps.is_binding_eligible
    )
    return RefinementResult(admitted, refinement, True, source_digest_before, source_digest_after)


def refine_retrieval_candidate(
    hit: Any,
    *,
    source_path: str | Path | None = None,
    source_revision_id: str,
    requested_pts: tuple[int, int],
    stream_index: int = 0,
    attempt_id: str = "fvs-refinement-attempt",
    stage_idempotency_key: str | None = None,
    tool_identity: Mapping[str, Any] | None = None,
    selected_stream_index: int | None = None,
    declared_rate: Any = None,
    snapshot_evidence: Mapping[str, Any] | None = None,
    probe_artifact_path: str | Path | None = None,
    probe_digest: str | None = None,
) -> RefinementResult:
    """Compatibility wrapper; all authority work goes through RefinementRequest."""
    path_value = source_path if source_path is not None else _get(hit, "source_path")
    if not path_value:
        raise RefinementRefusal("retrieval hit has no named source path")
    expected_digest = _get(hit, "source_sha256", _get(hit, "source_content_digest"))
    if not isinstance(expected_digest, str):
        raise RefinementRefusal("retrieval hit must carry an expected source digest")
    if selected_stream_index is not None and stream_index != selected_stream_index:
        raise RefinementRefusal("candidate stream does not match selected refinement stream")
    expected_timebase = None
    timebase_num = _get(hit, "timebase_num", _get(hit, "time_base_num"))
    timebase_den = _get(hit, "timebase_den", _get(hit, "time_base_den"))
    if timebase_num is not None or timebase_den is not None:
        if timebase_num is None or timebase_den is None:
            raise RefinementRefusal("candidate timebase declaration is incomplete")
        expected_timebase = (timebase_num, timebase_den)
    try:
        request = RefinementRequest(
            request_id=str(_get(hit, "request_id", f"request:{attempt_id}")),
            candidate_assertion_ref=str(_get(hit, "assertion_id", f"candidate:{attempt_id}")),
            source_revision_id=source_revision_id,
            source_locator=str(path_value),
            expected_source_sha256=expected_digest,
            selected_stream_index=stream_index,
            requested_start_pts=requested_pts[0],
            requested_end_pts=requested_pts[1],
            producer_attempt_id=attempt_id,
            idempotency_key=stage_idempotency_key or f"refinement:{attempt_id}",
            expected_timebase=expected_timebase,
        )
    except (TypeError, ValueError) as exc:
        raise RefinementRefusal(str(exc)) from exc
    return refine_requested_candidate(
        request, hit, tool_identity=tool_identity, declared_rate=declared_rate,
        snapshot_evidence=snapshot_evidence, probe_artifact_path=probe_artifact_path,
        probe_digest=probe_digest,
    )


# Short boundary name retained as a thin compatibility alias.
refine_candidate = refine_retrieval_candidate
