"""Receipt builders and upstream lineage verification for REAL and FIXTURE previews."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping

from ._preview_auth_io import lstat_path_exists, reject_symlink_ancestors
from ._real_preview_common import (
    FIXTURE_NOT_OBSERVED_REQUIRED, FIXTURE_SCHEMA_V2, FIXTURE_SCOPE,
    REAL_NOT_OBSERVED_DEFAULT, SCHEMA_V2, SCOPE,
    _digest, _resolve_preview_receipt_status, _validated_attestation_status,
)

_REQUIRED_PROVENANCE_ATTRS = (
    "review_bundle_record_digest",
    "review_bundle_dependency_digest",
    "human_decision_digest",
)
_LINEAGE_MISMATCH = "UPSTREAM_LIFECYCLE_LINEAGE_MISMATCH"


@dataclass(frozen=True)
class PreviewBuildRequest:
    """Immutable inputs required to compose a preview receipt."""

    plan_artifacts: Any
    authorization: Any
    preview: Any
    verifier: Mapping[str, Any]
    technical_qc: Mapping[str, Any]
    run_id: str
    attempt_id: str
    plan_ref: str
    verifier_ref: str = "verifier.json"
    technical_qc_ref: str = "technical-qc.json"


@dataclass(frozen=True)
class RealPreviewBuildDeps:
    """Injectable collaborators for REAL preview receipt composition."""

    load_plan: Callable[[str], Any]
    load_bundle: Callable[[str], Any]
    load_decision: Callable[..., Any]
    file_sha256: Callable[[str | Path], str]
    create_receipt: Callable[..., Any]


@dataclass(frozen=True)
class FixturePreviewBuildDeps:
    """Injectable collaborators for FIXTURE preview receipt composition."""

    file_sha256: Callable[[str | Path], str]
    create_receipt: Callable[..., Any]


def _require_equal(actual: Any, expected: Any, error_code: str) -> None:
    if actual != expected:
        raise ValueError(error_code)


def _require_real_provenance_pins(authorization: Any) -> None:
    for name in _REQUIRED_PROVENANCE_ATTRS:
        if not getattr(authorization, name, ""):
            raise ValueError("PREVIEW_PROVENANCE_REQUIRED:" + name)


def _both_attestations_pass(verifier: Mapping[str, Any], technical_qc: Mapping[str, Any]) -> bool:
    return verifier.get("status") == "PASS" and technical_qc.get("status") == "PASS"


def _require_existing_file(ref: str, error_code: str) -> None:
    if not ref or not Path(ref).is_file():
        raise ValueError(error_code)


def _resolve_upstream_refs(authorization: Any, plan_ref: str) -> tuple[str, str]:
    bundle_ref = getattr(authorization, "review_bundle_ref", "")
    decision_ref = getattr(authorization, "decision_ref", "")
    if not bundle_ref or not decision_ref:
        raise ValueError("UPSTREAM_LIFECYCLE_UNRESOLVED")
    for ref in (bundle_ref, decision_ref, plan_ref):
        _require_existing_file(ref, "UPSTREAM_LIFECYCLE_UNRESOLVED")
    return bundle_ref, decision_ref


def _verify_sealed_plan_digests(sealed_plan: Any, plan_artifacts: Any) -> None:
    _require_equal(sealed_plan.plan_digest, plan_artifacts.plan_digest, "PLAN_DIGEST_MISMATCH")
    _require_equal(
        sealed_plan.placement_digest, plan_artifacts.placement_digest, "PLAN_DIGEST_MISMATCH"
    )
    _require_equal(
        sealed_plan.mapping_digest, plan_artifacts.mapping_digest, "PLAN_DIGEST_MISMATCH"
    )


def _verify_bundle_and_decision_digests(bundle: Any, decision: Any, authorization: Any) -> None:
    _require_equal(
        bundle.record_digest,
        authorization.review_bundle_record_digest,
        "REVIEW_BUNDLE_DIGEST_MISMATCH",
    )
    _require_equal(
        bundle.dependency_digest,
        authorization.review_bundle_dependency_digest,
        "REVIEW_BUNDLE_DIGEST_MISMATCH",
    )
    _require_equal(
        decision.record_digest,
        authorization.human_decision_digest,
        "HUMAN_DECISION_DIGEST_MISMATCH",
    )


def _verify_decision_source_lineage(
    decision_payload: Mapping[str, Any],
    bundle: Any,
    authorization: Any,
    refinement_id: str,
) -> None:
    src = bundle.payload["source"]
    dp = decision_payload
    _require_equal(dp.get("decision_class"), "ACCEPT", _LINEAGE_MISMATCH)
    _require_equal(dp.get("disposition"), "ACCEPTED_FOR_PLAN", _LINEAGE_MISMATCH)
    _require_equal(dp.get("bundle_record_digest"), bundle.record_digest, _LINEAGE_MISMATCH)
    _require_equal(dp.get("bundle_dependency_digest"), bundle.dependency_digest, _LINEAGE_MISMATCH)
    _require_equal(dp.get("refinement_id"), refinement_id, _LINEAGE_MISMATCH)
    _require_equal(dp.get("source_revision_id"), src["source_revision_id"], _LINEAGE_MISMATCH)
    _require_equal(dp.get("source_sha256"), src["source_sha256"], _LINEAGE_MISMATCH)
    _require_equal(src["source_sha256"], getattr(authorization, "source_sha256", None), _LINEAGE_MISMATCH)


def _verify_refinement_and_projected_decision(
    plan_artifacts: Any,
    bundle_payload: Mapping[str, Any],
    decision_payload: Mapping[str, Any],
    refinement: Any,
) -> None:
    if refinement is None:
        raise ValueError(_LINEAGE_MISMATCH)
    src = bundle_payload["source"]
    ev_digest = bundle_payload["refinement"]["evidence_digest"]
    _require_equal(refinement.get("evidence_digest"), ev_digest, _LINEAGE_MISMATCH)
    _require_equal(decision_payload.get("refinement_evidence_digest"), ev_digest, _LINEAGE_MISMATCH)
    _require_equal(refinement.get("source_revision_id"), src["source_revision_id"], _LINEAGE_MISMATCH)
    _require_equal(refinement.get("selected_stream_index"), src["selected_stream_index"], _LINEAGE_MISMATCH)
    _require_equal(refinement.get("timebase"), src["timebase"], _LINEAGE_MISMATCH)
    projected_id = getattr(plan_artifacts.projected_decision, "decision_id", None)
    _require_equal(projected_id, decision_payload["decision_id"], _LINEAGE_MISMATCH)


def _verify_real_upstream_lifecycle(
    request: PreviewBuildRequest, deps: RealPreviewBuildDeps
) -> None:
    bundle_ref, decision_ref = _resolve_upstream_refs(request.authorization, request.plan_ref)
    sealed_plan = deps.load_plan(request.plan_ref)
    _verify_sealed_plan_digests(sealed_plan, request.plan_artifacts)
    bundle = deps.load_bundle(bundle_ref)
    decision = deps.load_decision(decision_ref, bundle_path=bundle_ref)
    _verify_bundle_and_decision_digests(bundle, decision, request.authorization)
    refinement_id = getattr(request.plan_artifacts.mapping, "source_refinement_id", "")
    refinement = request.plan_artifacts.plan.pinned_refinements.get(refinement_id)
    _verify_decision_source_lineage(decision.payload, bundle, request.authorization, refinement_id)
    _verify_refinement_and_projected_decision(
        request.plan_artifacts, bundle.payload, decision.payload, refinement
    )


def _check_single_attempt_id(
    name: str, evidence: Mapping[str, Any], attempt_id: str, prefix: str
) -> None:
    if "attempt_id" in evidence and evidence.get("attempt_id") != attempt_id:
        raise ValueError(f"{prefix}{name.upper()}_ATTEMPT_MISMATCH")


def _verify_evidence_attempt_ids(request: PreviewBuildRequest, *, prefix: str = "") -> None:
    _check_single_attempt_id("verifier", request.verifier, request.attempt_id, prefix)
    _check_single_attempt_id("technical_qc", request.technical_qc, request.attempt_id, prefix)


def _build_source_section(preview: Any, *, source_sha256: str) -> dict[str, Any]:
    return {
        "source_revision_id": preview.source_revision_id,
        "source_sha256": source_sha256,
        "source_byte_count": preview.source_byte_count_before,
        "selected_stream_index": preview.selected_stream_index,
        "timebase": {"num": preview.source_timebase_num, "den": preview.source_timebase_den},
    }


def _build_authorization_section(authorization: Any) -> dict[str, Any]:
    return {
        "authorization_id": authorization.authorization_id,
        "authorization_digest": authorization.record_digest,
        "policy_identity": authorization.policy_identity,
        "scope": authorization.scope,
    }


def _default_preview_digest(preview: Any, plan_digest: str) -> str:
    return _digest({
        "output_sha256": preview.output_sha256,
        "output_bytes": preview.output_bytes,
        "plan_digest": plan_digest,
    })


def _build_preview_section(preview: Any, *, preview_digest: str) -> dict[str, Any]:
    return {
        "output_ref": str(preview.output_path),
        "output_sha256": preview.output_sha256,
        "output_byte_count": preview.output_bytes,
        "source_sha256_before": preview.source_sha256_before,
        "source_sha256_after": preview.source_sha256_after,
        "source_byte_count_before": preview.source_byte_count_before,
        "source_byte_count_after": preview.source_byte_count_after,
        "source_start_pts": preview.source_start_pts,
        "source_end_pts": preview.source_end_pts,
        "preview_digest": preview_digest,
    }


def _default_configuration_digest(preview: Any) -> str:
    return _digest({
        "ffprobe_argv": list(preview.ffprobe_argv),
        "ffmpeg_argv": list(preview.ffmpeg_argv),
    })


def _build_tooling_section(preview: Any, *, configuration_digest: str) -> dict[str, Any]:
    return {
        "ffprobe_digest": preview.ffprobe_tool["sha256"],
        "ffmpeg_digest": preview.ffmpeg_tool["sha256"],
        "configuration_digest": configuration_digest,
    }


def _build_attestation_entry(
    status: str, attempt_id: str, digest_value: str, artifact_ref: str
) -> dict[str, Any]:
    return {
        "status": status,
        "attempt_id": attempt_id,
        "digest": digest_value,
        "artifact_ref": artifact_ref,
        "evidence_class": "MEASURED",
    }


def _check_explicit_ref_ancestors(path: Path) -> None:
    if len(path.parts) > 1:
        reject_symlink_ancestors(path, label="preview artifact", allow_missing=True)


def _evidence_artifact_digest(
    ref: str,
    evidence: Mapping[str, Any],
    file_sha256: Callable[[str | Path], str],
) -> str:
    path = Path(ref)
    _check_explicit_ref_ancestors(path)
    if lstat_path_exists(path):
        return file_sha256(path)
    return _digest(dict(evidence))


def _build_real_lifecycle(request: PreviewBuildRequest, *, is_v2: bool) -> dict[str, Any]:
    auth, artifacts = request.authorization, request.plan_artifacts
    ordered_review = _digest(list(getattr(auth, "review_bundle_record_digests", ())))
    ordered_deps = _digest(list(getattr(auth, "review_bundle_dependency_digests", ())))
    ordered_decisions = _digest(list(getattr(auth, "human_decision_digests", ())))
    return {
        "review_bundle_ref": getattr(auth, "review_bundle_ref", "review-bundle:sealed"),
        "review_bundle_digest": ordered_review if is_v2 else auth.review_bundle_record_digest,
        "review_bundle_dependency_digest": (
            ordered_deps if is_v2 else auth.review_bundle_dependency_digest
        ),
        "decision_ref": getattr(auth, "decision_ref", "human-decision:sealed"),
        "decision_digest": ordered_decisions if is_v2 else auth.human_decision_digest,
        "plan_ref": request.plan_ref,
        "plan_digest": artifacts.plan_digest,
        "placement_digest": (
            getattr(auth, "placement_set_digest", "") if is_v2 else artifacts.placement_digest
        ),
        "mapping_digest": (
            getattr(auth, "composition_digest", "") if is_v2 else artifacts.mapping_digest
        ),
    }


def compose_real_preview_receipt(
    request: PreviewBuildRequest, deps: RealPreviewBuildDeps
) -> Any:
    """Compose and seal a REAL preview receipt from measured chain observations."""
    _require_real_provenance_pins(request.authorization)
    if _both_attestations_pass(request.verifier, request.technical_qc):
        _verify_real_upstream_lifecycle(request, deps)
    _verify_evidence_attempt_ids(request)
    preview = request.preview
    is_v2 = getattr(preview, "schema_version", "v1") == "v2"
    source_sha = (
        getattr(request.authorization, "source_set_digest", "")
        if is_v2
        else preview.source_sha256_before
    )
    verifier_status = _validated_attestation_status(request.verifier, "verifier")
    qc_status = _validated_attestation_status(request.technical_qc, "technical_qc")
    preview_digest = (
        preview.record_digest
        if is_v2
        else _default_preview_digest(preview, request.plan_artifacts.plan_digest)
    )
    config_digest = preview.tool_config_digest if is_v2 else _default_configuration_digest(preview)
    record = {
        "schema": SCHEMA_V2,
        "receipt_id": f"preview-receipt:{request.attempt_id}",
        "run_id": request.run_id,
        "attempt_id": request.attempt_id,
        "status": _resolve_preview_receipt_status(verifier_status, qc_status),
        "scope": SCOPE,
        "source": _build_source_section(preview, source_sha256=source_sha),
        "lifecycle": _build_real_lifecycle(request, is_v2=is_v2),
        "authorization": _build_authorization_section(request.authorization),
        "preview": _build_preview_section(preview, preview_digest=preview_digest),
        "verifier": _build_attestation_entry(
            verifier_status, request.attempt_id,
            _evidence_artifact_digest(request.verifier_ref, request.verifier, deps.file_sha256),
            request.verifier_ref,
        ),
        "technical_qc": _build_attestation_entry(
            qc_status, request.attempt_id,
            _evidence_artifact_digest(
                request.technical_qc_ref, request.technical_qc, deps.file_sha256
            ),
            request.technical_qc_ref,
        ),
        "tooling": _build_tooling_section(preview, configuration_digest=config_digest),
        "production_eligible": False,
        "export_eligible": False,
        "NOT_OBSERVED": list(REAL_NOT_OBSERVED_DEFAULT),
    }
    return deps.create_receipt(record, authorized_output_root=request.authorization.output_root)


def _validate_fixture_plan_and_decision(plan: Any, decision: Any) -> None:
    if getattr(plan, "plan_scope", None) != "SYNTHETIC_FIXTURE":
        raise ValueError("FIXTURE_PLAN_SCOPE_REQUIRED")
    if (
        getattr(decision, "principal_kind", None) != "SYNTHETIC_HUMAN"
        or getattr(decision, "fixture_scope", None) != "SYNTHETIC_FIXTURE"
    ):
        raise ValueError("FIXTURE_PRINCIPAL_REQUIRED")


def _extract_fixture_refinement(plan_artifacts: Any, plan: Any) -> tuple[str, Mapping[str, Any]]:
    refinement_id = getattr(plan_artifacts.mapping, "source_refinement_id", "")
    refinement = plan.pinned_refinements.get(refinement_id)
    if not isinstance(refinement, Mapping):
        raise ValueError("FIXTURE_REFINEMENT_AUTHORITY_MISSING")
    return refinement_id, refinement


def _decision_record(decision: Any) -> dict[str, Any]:
    to_record = getattr(decision, "to_record", None)
    return to_record() if callable(to_record) else dict(decision)


def _build_fixture_lifecycle(
    request: PreviewBuildRequest, refinement_id: str, refinement: Mapping[str, Any]
) -> dict[str, Any]:
    plan, decision = request.plan_artifacts.plan, request.plan_artifacts.projected_decision
    return {
        "decision_digest": _digest(_decision_record(decision)),
        "decision_id": getattr(decision, "decision_id", ""),
        "principal_kind": getattr(decision, "principal_kind", ""),
        "fixture_scope": getattr(decision, "fixture_scope", ""),
        "refinement_id": refinement_id,
        "refinement_evidence_digest": refinement["evidence_digest"],
        "plan_ref": request.plan_ref,
        "plan_digest": request.plan_artifacts.plan_digest,
        "placement_digest": request.plan_artifacts.placement_digest,
        "mapping_digest": request.plan_artifacts.mapping_digest,
        "plan_scope": plan.plan_scope,
    }


def compose_fixture_preview_receipt(
    request: PreviewBuildRequest, deps: FixturePreviewBuildDeps
) -> Any:
    """Compose and seal a FIXTURE preview receipt from synthetic fixture observations."""
    plan = getattr(request.plan_artifacts, "plan", None)
    decision = getattr(request.plan_artifacts, "projected_decision", None)
    _validate_fixture_plan_and_decision(plan, decision)
    _verify_evidence_attempt_ids(request, prefix="FIXTURE_")
    refinement_id, refinement = _extract_fixture_refinement(request.plan_artifacts, plan)
    verifier_status = _validated_attestation_status(request.verifier, "verifier")
    qc_status = _validated_attestation_status(request.technical_qc, "technical_qc")
    preview = request.preview
    preview_digest = _default_preview_digest(preview, request.plan_artifacts.plan_digest)
    record = {
        "schema": FIXTURE_SCHEMA_V2,
        "receipt_id": f"fixture-preview-receipt:{request.attempt_id}",
        "run_id": request.run_id,
        "attempt_id": request.attempt_id,
        "status": _resolve_preview_receipt_status(verifier_status, qc_status),
        "scope": FIXTURE_SCOPE,
        "source": _build_source_section(preview, source_sha256=preview.source_sha256_before),
        "lifecycle": _build_fixture_lifecycle(request, refinement_id, refinement),
        "authorization": _build_authorization_section(request.authorization),
        "preview": _build_preview_section(preview, preview_digest=preview_digest),
        "verifier": _build_attestation_entry(
            verifier_status, request.attempt_id,
            _evidence_artifact_digest(request.verifier_ref, request.verifier, deps.file_sha256),
            request.verifier_ref,
        ),
        "technical_qc": _build_attestation_entry(
            qc_status, request.attempt_id,
            _evidence_artifact_digest(
                request.technical_qc_ref, request.technical_qc, deps.file_sha256
            ),
            request.technical_qc_ref,
        ),
        "tooling": _build_tooling_section(
            preview, configuration_digest=_default_configuration_digest(preview)
        ),
        "production_eligible": False,
        "export_eligible": False,
        "NOT_OBSERVED": list(FIXTURE_NOT_OBSERVED_REQUIRED),
    }
    return deps.create_receipt(record, authorized_output_root=request.authorization.output_root)
