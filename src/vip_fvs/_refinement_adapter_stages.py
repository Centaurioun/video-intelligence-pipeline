"""Private stage helpers for `vip_fvs.refinement_adapter`."""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gate3.refinement_request import RefinementRequest


class RefinementRefusal(ValueError):
    """Fail-closed refusal before a source can produce a binding refinement."""


@dataclass(frozen=True)
class Gate3Deps:
    container_module: Any
    parse_iso_bmff_timing: Any
    validate_candidate: Any
    pts_table_cls: Any
    time_base_cls: Any
    refine: Any
    is_binding_eligible: Any
    stream_identity_unproven: type[Exception]
    require_bound_stream_identity: Any


@dataclass(frozen=True)
class SourceContext:
    path: Path
    digest_before: str
    hash_file: Callable[[Path], str]


def load_gate3_deps() -> Gate3Deps:
    from gate3 import container as container_module
    from gate3.container import parse_iso_bmff_timing
    from gate3.ingress import validate_candidate
    from gate3.pts import PtsTable
    from gate3.rational import TimeBase
    from gate3.refinement import is_binding_eligible, refine
    from gate3.stream_identity import StreamIdentityUnproven
    from vip_fvs.stream_identity_gate import require_bound_stream_identity

    return Gate3Deps(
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


def verify_source_digest(
    path: Path,
    expected_sha256: str,
    hash_file: Callable[[Path], str],
) -> SourceContext:
    source_digest = hash_file(path)
    if source_digest != expected_sha256:
        raise RefinementRefusal("named source digest does not match refinement request")
    return SourceContext(path=path, digest_before=source_digest, hash_file=hash_file)


def _is_non_binding_matched(admitted: Any) -> bool:
    if not isinstance(admitted, Mapping):
        return False
    return (
        admitted.get("evidence_class") == "MATCHED"
        and admitted.get("binding_eligible") is False
    )


def admit_semantic_candidate(
    candidate: Mapping[str, Any],
    idempotency_key: str,
    validate_candidate: Any,
) -> Mapping[str, Any]:
    validation = validate_candidate(candidate, stage_idempotency_key=idempotency_key)
    if validation.get("disposition") == "REJECTED":
        reason_codes = ",".join(validation.get("reason_codes", ()))
        raise RefinementRefusal(f"Gate-3 ingress rejected candidate: {reason_codes}")
    admitted = validation.get("record")
    if not _is_non_binding_matched(admitted):
        raise RefinementRefusal("semantic candidate must remain MATCHED and non-binding")
    return admitted


def _verify_legacy_measured_digest(source_ctx: SourceContext) -> None:
    if source_ctx.hash_file(source_ctx.path) != source_ctx.digest_before:
        # Older test seams omit the parser's byte digest. Require a stable named
        # file across that measurement boundary; production parsing supplies it.
        raise RefinementRefusal("source changed during refinement")


def _verify_measured_digest(
    measured: Mapping[str, Any],
    source_ctx: SourceContext,
    expected_sha256: str,
) -> None:
    measured_digest = measured.get("source_bytes_sha256")
    if measured_digest is None:
        _verify_legacy_measured_digest(source_ctx)
        return
    if not isinstance(measured_digest, str) or measured_digest != expected_sha256:
        raise RefinementRefusal("measured source digest does not match refinement request")


def measure_source_timing(
    source_ctx: SourceContext,
    request: RefinementRequest,
    parse_iso_bmff_timing: Any,
) -> Mapping[str, Any]:
    try:
        measured = parse_iso_bmff_timing(
            source_ctx.path,
            selected_stream_index=request.selected_stream_index,
        )
    except (OSError, ValueError) as exc:
        raise RefinementRefusal("named source timing could not be measured") from exc
    _verify_measured_digest(measured, source_ctx, request.expected_source_sha256)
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
    probe_binding: tuple[str | Path | None, str | None],
    deps: Gate3Deps,
) -> None:
    probe_artifact_path, probe_digest = probe_binding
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


def verify_stream_identity(
    request: RefinementRequest,
    measured: Mapping[str, Any],
    probe_binding: tuple[str | Path | None, str | None],
    deps: Gate3Deps,
) -> None:
    # Explicit container ordinals require the integrated S2/S3 identity proof
    # before they can bind to the FFprobe stream namespace.
    if _requires_stream_identity_proof(measured, deps.container_module):
        _require_proven_stream_identity(request, probe_binding, deps)
    measured_stream = measured.get("stream_index")
    if not _is_exact_int(measured_stream) or measured_stream != request.selected_stream_index:
        raise RefinementRefusal("measured stream does not match requested stream")


def _validate_expected_timebase(
    expected_timebase: tuple[int, int] | None,
    media_timescale: int,
) -> None:
    if expected_timebase is None:
        return
    expected_num, expected_den = expected_timebase
    if expected_num * media_timescale != expected_den:
        raise RefinementRefusal("declared expected timebase contradicts measured source timebase")


def _validate_media_timescale(
    measured: Mapping[str, Any],
    request: RefinementRequest,
) -> int:
    media_timescale = measured.get("media_timescale")
    if not _is_exact_int(media_timescale) or media_timescale <= 0:
        raise RefinementRefusal("measured media timebase is invalid")
    _validate_expected_timebase(request.expected_timebase, media_timescale)
    return media_timescale


def _extract_exact_pts_ticks(measured: Mapping[str, Any]) -> tuple[int, ...]:
    measured_ticks = measured.get("pts_ticks")
    if not isinstance(measured_ticks, (tuple, list)):
        raise RefinementRefusal("measured source PTS table must contain exact integers")
    if not all(_is_exact_int(tick) for tick in measured_ticks):
        raise RefinementRefusal("measured source PTS table must contain exact integers")
    return tuple(measured_ticks)


def build_validated_pts_table(
    measured: Mapping[str, Any],
    request: RefinementRequest,
    deps: Gate3Deps,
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


def _ensure_measured_binding(
    refinement: Mapping[str, Any],
    is_binding_eligible: Any,
) -> None:
    if not is_binding_eligible(refinement):
        reason = refinement.get("blocked", "authority predicate refused")
        raise RefinementRefusal(f"Gate-3 refinement is not binding-eligible: {reason}")
    if refinement.get("evidence_class") != "MEASURED":
        raise RefinementRefusal("binding-eligible refinement lacks MEASURED evidence class")


def verify_refinement_result(
    source_ctx: SourceContext,
    refinement: Mapping[str, Any],
    is_binding_eligible: Any,
) -> str:
    source_digest_after = source_ctx.hash_file(source_ctx.path)
    if source_digest_after != source_ctx.digest_before:
        raise RefinementRefusal("source changed during refinement")
    _ensure_measured_binding(refinement, is_binding_eligible)
    return source_digest_after
