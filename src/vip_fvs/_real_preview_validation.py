"""Schema, identity, and evidence integrity validation for preview receipts."""
from __future__ import annotations

from dataclasses import dataclass
import os
from typing import Any, Callable, Mapping

from ._preview_auth_io import check_fixture_evidence, validate_succeeded_real_receipt
from ._real_preview_common import (
    FIXTURE_NOT_OBSERVED_REQUIRED, FIXTURE_SCHEMA_V2, FIXTURE_SCOPE,
    RealPreviewReceiptError, SCHEMA_V2, SCOPE, _ATTESTATION_FIELDS,
    _AUTHORIZATION_FIELDS, _DIGEST_FIELDS, _FIELDS, _FIXTURE_LIFECYCLE_FIELDS,
    _FIXTURE_SCHEMAS, _PREVIEW_FIELDS, _REAL_LIFECYCLE_FIELDS, _REAL_SCHEMAS,
    _SOURCE_FIELDS, _TIMEBASE_FIELDS, _TOOLING_FIELDS,
    _allowed_statuses_for_schema, _require_int_at_least,
    _require_non_empty_text, _required_map, _scan, _sha,
    _success_artifact_boundary,
)

_HEADER_TEXT_KEYS = ("receipt_id", "run_id", "attempt_id", "status")
_REAL_CONTAINERS = (
    "source", "lifecycle", "authorization", "preview", "verifier", "technical_qc", "tooling",
)
_SOURCE_NON_NEGATIVE_KEYS = ("source_byte_count", "selected_stream_index")
_PREVIEW_NON_NEGATIVE_KEYS = (
    "output_byte_count", "source_byte_count_before", "source_byte_count_after",
    "source_start_pts", "source_end_pts",
)
_FIXTURE_LIFECYCLE_TEXT_KEYS = ("decision_id", "refinement_id", "plan_ref")
_FIXTURE_LIFECYCLE_DIGEST_KEYS = (
    "decision_digest", "refinement_evidence_digest",
    "plan_digest", "placement_digest", "mapping_digest",
)
_FIXTURE_PREVIEW_DIGEST_KEYS = (
    "output_sha256", "source_sha256_before", "source_sha256_after", "preview_digest",
)
_TOOLING_DIGEST_KEYS = ("ffprobe_digest", "ffmpeg_digest", "configuration_digest")


@dataclass(frozen=True)
class _EnvelopeProfile:
    fields_error: str
    allowed_schemas: frozenset[str]
    v2_schema: str
    expected_scope: str
    identity_error: str
    status_error: str
    authority_error: str


_REAL_ENVELOPE = _EnvelopeProfile(
    fields_error="real preview receipt fields mismatch",
    allowed_schemas=_REAL_SCHEMAS,
    v2_schema=SCHEMA_V2,
    expected_scope=SCOPE,
    identity_error="unexpected real preview receipt identity",
    status_error="invalid preview status",
    authority_error="preview receipt cannot grant production/export authority",
)
_FIXTURE_ENVELOPE = _EnvelopeProfile(
    fields_error="fixture preview receipt fields mismatch",
    allowed_schemas=_FIXTURE_SCHEMAS,
    v2_schema=FIXTURE_SCHEMA_V2,
    expected_scope=FIXTURE_SCOPE,
    identity_error="unexpected fixture preview receipt identity",
    status_error="invalid fixture preview status",
    authority_error="fixture preview receipt cannot grant production/export authority",
)


def _validate_envelope_identity(value: Mapping[str, Any], profile: _EnvelopeProfile) -> None:
    if set(value) != _FIELDS:
        raise ValueError(profile.fields_error)
    if value["schema"] not in profile.allowed_schemas or value["scope"] != profile.expected_scope:
        raise ValueError(profile.identity_error)


def _require_non_production_flags(value: Mapping[str, Any], error_message: str) -> None:
    if value["production_eligible"] is not False or value["export_eligible"] is not False:
        raise ValueError(error_message)


def _validate_envelope_status_and_flags(
    value: Mapping[str, Any], profile: _EnvelopeProfile
) -> None:
    allowed_receipt_statuses, _ = _allowed_statuses_for_schema(
        value["schema"], v2_schema=profile.v2_schema
    )
    for key in _HEADER_TEXT_KEYS:
        _require_non_empty_text(value[key], f"{key} must be non-empty")
    if value["status"] not in allowed_receipt_statuses:
        raise ValueError(profile.status_error)
    _require_non_production_flags(value, profile.authority_error)


def _validate_timebase(timebase: Any, error_message: str) -> None:
    _required_map(timebase, _TIMEBASE_FIELDS, "source.timebase")
    _require_int_at_least(timebase["num"], 1, error_message)
    _require_int_at_least(timebase["den"], 1, error_message)


def _validate_non_negative_fields(
    container: Mapping[str, Any], keys: tuple[str, ...], prefix: str
) -> None:
    for key in keys:
        _require_int_at_least(container[key], 0, f"{prefix}.{key} must be a non-negative integer")


def _require_ordered_pts_interval(preview: Mapping[str, Any]) -> None:
    if preview["source_end_pts"] < preview["source_start_pts"]:
        raise ValueError("preview.source_end_pts must not precede preview.source_start_pts")


def _require_positive_succeeded_pts_span(preview: Mapping[str, Any]) -> None:
    if preview["source_end_pts"] <= preview["source_start_pts"]:
        raise ValueError("SUCCEEDED preview requires source_end_pts > source_start_pts")


def _validate_digest_fields(
    container: Mapping[str, Any], keys: tuple[str, ...], prefix: str
) -> None:
    for key in keys:
        _sha(container[key], f"{prefix}.{key}")


def _require_non_empty_list(value: Any, error_message: str) -> list[Any]:
    if not isinstance(value, list) or not value:
        raise ValueError(error_message)
    return value


def _validate_real_section_maps(value: Mapping[str, Any]) -> None:
    _required_map(value["source"], _SOURCE_FIELDS, "source")
    _required_map(value["lifecycle"], _REAL_LIFECYCLE_FIELDS, "lifecycle")
    _required_map(value["authorization"], _AUTHORIZATION_FIELDS, "authorization")
    _required_map(value["preview"], _PREVIEW_FIELDS, "preview")
    _required_map(value["verifier"], _ATTESTATION_FIELDS, "verifier")
    _required_map(value["technical_qc"], _ATTESTATION_FIELDS, "technical_qc")


def _validate_real_attestations(value: Mapping[str, Any]) -> None:
    _, allowed_attestation_statuses = _allowed_statuses_for_schema(
        value["schema"], v2_schema=SCHEMA_V2
    )
    classes = (value["verifier"]["evidence_class"], value["technical_qc"]["evidence_class"])
    if classes != ("MEASURED", "MEASURED"):
        raise ValueError("preview verifier and QC must be MEASURED evidence")
    for name in ("verifier", "technical_qc"):
        if value[name]["status"] not in allowed_attestation_statuses:
            raise ValueError(f"{name}.status is not schema-compatible")


def _validate_real_policy_and_tooling(value: Mapping[str, Any]) -> None:
    _required_map(value["tooling"], _TOOLING_FIELDS, "tooling")
    if value["authorization"]["scope"] != "NON_PRODUCTION_PREVIEW":
        raise ValueError("invalid preview authorization scope")
    _require_non_empty_list(value["NOT_OBSERVED"], "NOT_OBSERVED must record unavailable inspection")


def _validate_container_digests(container: Mapping[str, Any], container_name: str) -> None:
    for key, item in container.items():
        if key in _DIGEST_FIELDS:
            _sha(item, f"{container_name}.{key}")


def _validate_real_digests_and_metrics(value: Mapping[str, Any]) -> None:
    for container_name in _REAL_CONTAINERS:
        _validate_container_digests(value[container_name], container_name)
    _validate_non_negative_fields(value["source"], _SOURCE_NON_NEGATIVE_KEYS, "source")
    _validate_non_negative_fields(value["preview"], _PREVIEW_NON_NEGATIVE_KEYS, "preview")
    _require_ordered_pts_interval(value["preview"])
    _validate_timebase(value["source"]["timebase"], "timebase must be positive integers")


def _require_succeeded_real_source_bytes(value: Mapping[str, Any]) -> None:
    preview = value["preview"]
    if (
        preview["source_byte_count_before"] == preview["source_byte_count_after"]
        and value["source"]["source_byte_count"] != preview["source_byte_count_before"]
    ):
        raise ValueError("SUCCEEDED preview source byte-count mismatch")


def _validate_real_succeeded(
    value: Mapping[str, Any],
    authorized_output_root: str | os.PathLike[str] | None,
    boundary_checker: Callable[..., None],
) -> None:
    _require_positive_succeeded_pts_span(value["preview"])
    _require_succeeded_real_source_bytes(value)
    validate_succeeded_real_receipt(
        value,
        authorized_output_root=authorized_output_root,
        boundary_checker=boundary_checker,
        receipt_error_cls=RealPreviewReceiptError,
    )


def validate_real_preview_record(
    record: Mapping[str, Any],
    *,
    authorized_output_root: str | os.PathLike[str] | None = None,
    boundary_checker: Callable[..., None] = _success_artifact_boundary,
) -> dict[str, Any]:
    """Validate a REAL preview receipt mapping in fail-closed contract order."""
    value = dict(record)
    _validate_envelope_identity(value, _REAL_ENVELOPE)
    _validate_envelope_status_and_flags(value, _REAL_ENVELOPE)
    _validate_real_section_maps(value)
    _validate_real_attestations(value)
    _validate_real_policy_and_tooling(value)
    _validate_real_digests_and_metrics(value)
    if value["status"] == "SUCCEEDED":
        _validate_real_succeeded(value, authorized_output_root, boundary_checker)
    _scan(value)
    return value


def _validate_fixture_source(source: Any) -> None:
    _required_map(source, _SOURCE_FIELDS, "source")
    _sha(source["source_sha256"], "source.source_sha256")
    _validate_non_negative_fields(source, _SOURCE_NON_NEGATIVE_KEYS, "source")
    _validate_timebase(source["timebase"], "source.timebase must be positive integers")


def _validate_fixture_lifecycle(lifecycle: Any) -> None:
    _required_map(lifecycle, _FIXTURE_LIFECYCLE_FIELDS, "lifecycle")
    if lifecycle["principal_kind"] != "SYNTHETIC_HUMAN":
        raise ValueError(
            "FIXTURE_PRINCIPAL_REQUIRED: fixture receipts cannot claim a human principal"
        )
    scopes = (lifecycle["fixture_scope"], lifecycle["plan_scope"])
    if scopes != ("SYNTHETIC_FIXTURE", "SYNTHETIC_FIXTURE"):
        raise ValueError(
            "FIXTURE_PLAN_SCOPE_REQUIRED: fixture receipts require SYNTHETIC_FIXTURE scope"
        )
    for key in _FIXTURE_LIFECYCLE_TEXT_KEYS:
        _require_non_empty_text(lifecycle[key], f"lifecycle.{key} must be non-empty")
    _validate_digest_fields(lifecycle, _FIXTURE_LIFECYCLE_DIGEST_KEYS, "lifecycle")


def _validate_fixture_authorization(authorization: Any) -> None:
    _required_map(authorization, _AUTHORIZATION_FIELDS, "authorization")
    if authorization["scope"] != "NON_PRODUCTION_PREVIEW":
        raise ValueError("fixture preview authorization scope must be NON_PRODUCTION_PREVIEW")
    _sha(authorization["authorization_digest"], "authorization.authorization_digest")


def _validate_fixture_preview(preview: Any, source: Mapping[str, Any]) -> None:
    _required_map(preview, _PREVIEW_FIELDS, "preview")
    _validate_digest_fields(preview, _FIXTURE_PREVIEW_DIGEST_KEYS, "preview")
    _validate_non_negative_fields(preview, _PREVIEW_NON_NEGATIVE_KEYS, "preview")
    _require_ordered_pts_interval(preview)
    expected_bytes = (source["source_byte_count"], source["source_byte_count"])
    if (preview["source_byte_count_before"], preview["source_byte_count_after"]) != expected_bytes:
        raise ValueError("fixture preview source byte-count mismatch")
    expected_sha = (source["source_sha256"], source["source_sha256"])
    if (preview["source_sha256_before"], preview["source_sha256_after"]) != expected_sha:
        raise ValueError("fixture preview source digest mismatch")


def _validate_single_fixture_attestation(
    attestation: Any, name: str, allowed_attestation_statuses: frozenset[str]
) -> None:
    _required_map(attestation, _ATTESTATION_FIELDS, name)
    if attestation["evidence_class"] != "MEASURED":
        raise ValueError(f"fixture preview {name} evidence_class must be MEASURED")
    if attestation["status"] not in allowed_attestation_statuses:
        raise ValueError(f"invalid fixture preview {name} status")
    _sha(attestation["digest"], f"{name}.digest")


def _validate_fixture_attestations_and_tooling(value: Mapping[str, Any]) -> None:
    _, allowed_attestation_statuses = _allowed_statuses_for_schema(
        value["schema"], v2_schema=FIXTURE_SCHEMA_V2
    )
    for name in ("verifier", "technical_qc"):
        _validate_single_fixture_attestation(value[name], name, allowed_attestation_statuses)
    _required_map(value["tooling"], _TOOLING_FIELDS, "tooling")
    _validate_digest_fields(value["tooling"], _TOOLING_DIGEST_KEYS, "tooling")


def _validate_fixture_not_observed(not_observed: Any) -> None:
    entries = _require_non_empty_list(
        not_observed, "fixture preview NOT_OBSERVED must be a non-empty list"
    )
    missing = [entry for entry in FIXTURE_NOT_OBSERVED_REQUIRED if entry not in entries]
    if missing:
        raise ValueError("FIXTURE_NOT_OBSERVED_INCOMPLETE: " + ", ".join(missing))


def _validate_fixture_succeeded(
    value: Mapping[str, Any],
    authorized_output_root: str | os.PathLike[str] | None,
    boundary_checker: Callable[..., None],
) -> None:
    if (value["verifier"]["status"], value["technical_qc"]["status"]) != ("PASS", "PASS"):
        raise ValueError("SUCCEEDED fixture preview requires PASS attestations")
    for name in ("verifier", "technical_qc"):
        if value[name]["attempt_id"] != value["attempt_id"]:
            raise ValueError(f"FIXTURE_{name.upper()}_ATTEMPT_MISMATCH")
    _require_positive_succeeded_pts_span(value["preview"])
    boundary_checker(value, authorized_output_root=authorized_output_root)
    check_fixture_evidence(value["verifier"], value["attempt_id"], value, "verifier")
    check_fixture_evidence(value["technical_qc"], value["attempt_id"], value, "technical_qc")


def validate_fixture_preview_record(
    record: Mapping[str, Any],
    *,
    authorized_output_root: str | os.PathLike[str] | None = None,
    boundary_checker: Callable[..., None] = _success_artifact_boundary,
) -> dict[str, Any]:
    """Validate a FIXTURE preview receipt mapping in fail-closed contract order."""
    value = dict(record)
    _validate_envelope_identity(value, _FIXTURE_ENVELOPE)
    _validate_envelope_status_and_flags(value, _FIXTURE_ENVELOPE)
    _validate_fixture_source(value["source"])
    _validate_fixture_lifecycle(value["lifecycle"])
    _validate_fixture_authorization(value["authorization"])
    _validate_fixture_preview(value["preview"], value["source"])
    _validate_fixture_attestations_and_tooling(value)
    _validate_fixture_not_observed(value["NOT_OBSERVED"])
    if value["status"] == "SUCCEEDED":
        _validate_fixture_succeeded(value, authorized_output_root, boundary_checker)
    _scan(value)
    return value
