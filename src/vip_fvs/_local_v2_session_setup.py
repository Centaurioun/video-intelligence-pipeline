"""Session setup, admission verification, and query execution helpers for local_v2_session."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
from typing import Callable, Mapping

from gate0.canonical_json import canonical_bytes

from ._local_v2_session_types import (
    LocalV2SessionError,
    _MAX_ENCODED_INPUTS,
    _MAX_MPS_DRIVER_BYTES,
    _MAX_QUERIES,
    _MAX_RSS_BYTES,
    _MAX_SESSION_SECONDS,
    _MAX_TEMP_BYTES,
    _PrivateModelFreeFixtureContext,
    _ProductionContext,
    _ResourceContext,
    _enforce_sampled_resources,
    _minimum_authority_expiry,
    _read_pinned_file,
    _require_construction_deadline,
)


def _parse_grant(raw: bytes) -> object:
    from .source_authority.contracts import parse_envelope

    return parse_envelope(raw)


def _load_trust_snapshot(
    config_path: object,
    config_sha256: str,
    status_path: object,
    status_sha256: str,
    *,
    issuer_ref: str,
    fingerprint: str,
    purpose: str,
    now: datetime,
) -> object:
    from .local_v2_authority import load_local_v2_trust_snapshot

    return load_local_v2_trust_snapshot(
        _read_pinned_file(config_path, config_sha256),
        _read_pinned_file(status_path, status_sha256),
        expected_config_sha256=config_sha256,
        expected_status_sha256=status_sha256,
        expected_issuer_ref=issuer_ref,
        expected_fingerprint=fingerprint,
        expected_purpose=purpose,
        now_utc=now,
    )


def _expected_scope(envelope: object) -> object:
    from .source_authority.contracts import ExpectedGrantScope

    payload = envelope.payload
    return ExpectedGrantScope(
        payload.purpose,
        payload.operations,
        payload.artifact_types,
        payload.retention_scope,
        payload.scope,
    )


def _read_ordinary_snapshot(config: object, commitment: object, now: datetime) -> tuple[object, ...]:
    from persistent_local_index.video_persistence import (
        read_admitted_ordinary_v2_video_revision,
        video_revision_paths,
    )
    from . import ordinary_v2_admission as ordinary

    rights_raw = _read_pinned_file(config.source_rights_path, config.source_rights_sha256)
    output_raw = _read_pinned_file(config.output_attestation_path, config.output_attestation_sha256)
    rights_envelope = _parse_grant(rights_raw)
    output_envelope = _parse_grant(output_raw)
    rights_trust = _load_trust_snapshot(
        config.source_rights_trust_config_path,
        commitment.source_rights_trust_config_sha256,
        config.source_rights_trust_status_path,
        commitment.source_rights_trust_status_sha256,
        issuer_ref=commitment.source_rights_issuer_ref,
        fingerprint=commitment.source_rights_issuer_fingerprint,
        purpose="ORDINARY_V2_SOURCE_RIGHTS",
        now=now,
    )
    output_trust = _load_trust_snapshot(
        config.output_trust_config_path,
        commitment.output_trust_config_sha256,
        config.output_trust_status_path,
        commitment.output_trust_status_sha256,
        issuer_ref=commitment.output_issuer_ref,
        fingerprint=commitment.output_issuer_fingerprint,
        purpose="ORDINARY_V2_OUTPUT_ATTESTATION",
        now=now,
    )
    rights = ordinary.verify_ordinary_v2_source_rights(
        rights_raw,
        expected_sha256=commitment.source_rights_grant_sha256,
        expected_trust_config_sha256=commitment.source_rights_trust_config_sha256,
        expected_status_sha256=commitment.source_rights_trust_status_sha256,
        expected_scope=_expected_scope(rights_envelope),
        trust=rights_trust,
        now_utc=now,
    )
    output = ordinary.verify_ordinary_v2_output_attestation(
        output_raw,
        expected_sha256=commitment.output_attestation_sha256,
        expected_trust_config_sha256=commitment.output_trust_config_sha256,
        expected_status_sha256=commitment.output_trust_status_sha256,
        expected_scope=_expected_scope(output_envelope),
        trust=output_trust,
        now_utc=now,
    )
    paths = video_revision_paths(config.index_root_path, commitment.generation_id, commitment.revision_id)
    snapshot, capability = read_admitted_ordinary_v2_video_revision(
        paths,
        commitment=commitment,
        source_rights=rights,
        output_evidence=output,
        source_rights_trust=rights_trust,
        output_trust=output_trust,
        source_rights_expected_scope=_expected_scope(rights_envelope),
        output_expected_scope=_expected_scope(output_envelope),
        now_utc=now,
    )
    return (
        snapshot,
        capability,
        rights,
        output,
        rights_trust,
        output_trust,
        _expected_scope(rights_envelope),
        _expected_scope(output_envelope),
    )


def _ordinary_admission_snapshot(config: object, commitment: object, now: datetime) -> tuple[object, object]:
    """Validate the complete ordinary-admission tuple and return its authenticated pair."""
    admission = _read_ordinary_snapshot(config, commitment, now)
    if type(admission) is not tuple or len(admission) != 8:
        raise LocalV2SessionError("LOCAL_V2_ADMISSION_SNAPSHOT_CONTRACT_INVALID")
    return admission[0], admission[1]


def _revalidate_serving_grant(context: _ProductionContext, now: datetime) -> None:
    """Refresh the purpose grant/status before every query; fail closed on revocation or expiry."""
    from . import local_v2_authority as authority

    raw = _read_pinned_file(context.config.grant_path, context.config.grant_sha256)
    envelope = _parse_grant(raw)
    scope = envelope.payload.scope
    trust = _load_trust_snapshot(
        context.config.trust_config_path,
        context.config.trust_config_sha256,
        context.config.trust_status_path,
        context.config.trust_status_sha256,
        issuer_ref=envelope.payload.issuer_ref,
        fingerprint=envelope.payload.issuer_fingerprint,
        purpose="LOCAL_V2_SERVING",
        now=now,
    )
    current = authority.verify_local_v2_serving_grant(
        raw,
        expected_grant_sha256=context.config.grant_sha256,
        expected_trust_config_sha256=context.config.trust_config_sha256,
        expected_status_sha256=context.config.trust_status_sha256,
        expected_commitments=scope.to_dict(),
        trust=trust,
        now_utc=now,
    )
    authority.require_production_local_v2_grant(current)
    if (
        current.grant_sha256 != context.reservation.grant_sha256
        or current.payload.scope.session_namespace != context.reservation.session_namespace
    ):
        raise LocalV2SessionError("LOCAL_V2_RESERVATION_AUTHORITY_CHANGED")


def _load_verified_commitment(config: object) -> object:
    from . import ordinary_v2_admission as ordinary

    commitment_raw = _read_pinned_file(config.admission_expectation_path, config.admission_expectation_sha256)
    try:
        commitment_doc = json.loads(commitment_raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LocalV2SessionError("LOCAL_V2_ADMISSION_EXPECTATION_INVALID") from exc
    commitment = ordinary.OrdinaryV2AdmissionCommitmentV1.from_mapping(commitment_doc)
    if canonical_bytes(commitment_doc) != commitment_raw:
        raise LocalV2SessionError("LOCAL_V2_ADMISSION_EXPECTATION_NONCANONICAL")
    trust_pins_match = (
        config.source_rights_trust_config_sha256 == commitment.source_rights_trust_config_sha256
        and config.source_rights_trust_status_sha256 == commitment.source_rights_trust_status_sha256
        and config.output_trust_config_sha256 == commitment.output_trust_config_sha256
        and config.output_trust_status_sha256 == commitment.output_trust_status_sha256
    )
    if not trust_pins_match:
        raise LocalV2SessionError("LOCAL_V2_ADMISSION_TRUST_PIN_MISMATCH")
    owner_manifest = _read_pinned_file(config.owner_manifest_path, config.owner_manifest_sha256)
    if hashlib.sha256(owner_manifest).hexdigest() != commitment.owner_manifest_sha256:
        raise LocalV2SessionError("LOCAL_V2_OWNER_MANIFEST_MISMATCH")
    if not _read_pinned_file(config.admission_policy_path, config.admission_policy_sha256):
        raise LocalV2SessionError("LOCAL_V2_ADMISSION_POLICY_EMPTY")
    return commitment


def _verify_serving_grant_and_trust(config: object, now: datetime) -> tuple[object, object, object]:
    from . import local_v2_authority as authority
    from .source_authority.contracts import LocalV2ServingExactQueryScope

    grant_raw = _read_pinned_file(config.grant_path, config.grant_sha256)
    grant_envelope = _parse_grant(grant_raw)
    scope = grant_envelope.payload.scope
    if type(scope) is not LocalV2ServingExactQueryScope:
        raise LocalV2SessionError("LOCAL_V2_GRANT_SCOPE_INVALID")
    serving_trust = _load_trust_snapshot(
        config.trust_config_path,
        config.trust_config_sha256,
        config.trust_status_path,
        config.trust_status_sha256,
        issuer_ref=grant_envelope.payload.issuer_ref,
        fingerprint=grant_envelope.payload.issuer_fingerprint,
        purpose="LOCAL_V2_SERVING",
        now=now,
    )
    grant = authority.verify_local_v2_serving_grant(
        grant_raw,
        expected_grant_sha256=config.grant_sha256,
        expected_trust_config_sha256=config.trust_config_sha256,
        expected_status_sha256=config.trust_status_sha256,
        expected_commitments=scope.to_dict(),
        trust=serving_trust,
        now_utc=now,
    )
    authority.require_production_local_v2_grant(grant)
    return grant, scope, serving_trust


def _require_grant_matches_admission(
    scope: object,
    config: object,
    commitment: object,
    binding: object,
) -> None:
    identity_matches = (
        scope.index_root_id == str(config.index_root_path),
        scope.generation_id == commitment.generation_id,
        scope.revision_id == commitment.revision_id,
        scope.admission_receipt_sha256 == commitment.admission_receipt_sha256,
        scope.source_id == commitment.source_id,
        scope.source_revision == commitment.source_revision,
        scope.source_rights_grant_sha256 == commitment.source_rights_grant_sha256,
        dict(scope.implementation_digests) == binding.canonical_record()["application_implementation_digests"],
        scope.model_revision == commitment.model_revision,
        scope.model_inventory_sha256 == commitment.model_inventory_sha256,
        scope.weights_sha256 == commitment.weights_sha256,
        scope.processor_digest == commitment.processor_digest,
        scope.runtime_lock_sha256 == commitment.runtime_lock_sha256,
        scope.package_set_sha256 == commitment.package_set_sha256,
        scope.effective_modality_config_sha256 == commitment.effective_modality_config_sha256,
    )
    bounds_match = (
        scope.max_model_loads == 1,
        scope.max_queries <= _MAX_QUERIES,
        scope.max_encoded_inputs <= _MAX_ENCODED_INPUTS,
        scope.max_wall_clock_seconds <= _MAX_SESSION_SECONDS,
        scope.max_rss_bytes <= _MAX_RSS_BYTES,
        scope.max_mps_driver_bytes <= _MAX_MPS_DRIVER_BYTES,
        scope.max_temp_bytes <= _MAX_TEMP_BYTES,
    )
    if not (all(identity_matches) and all(bounds_match)):
        raise LocalV2SessionError("LOCAL_V2_GRANT_ADMISSION_MISMATCH")


def _extract_signed_limits(scope: object) -> dict[str, int]:
    limits = {
        "max_queries": scope.max_queries,
        "max_encoded_inputs": scope.max_encoded_inputs,
        "max_wall_clock_seconds": scope.max_wall_clock_seconds,
        "max_rss_bytes": scope.max_rss_bytes,
        "max_mps_driver_bytes": scope.max_mps_driver_bytes,
        "max_temp_bytes": scope.max_temp_bytes,
    }
    valid = (
        scope.max_model_loads == 1
        and all(type(value) is int and value > 0 for value in limits.values())
        and limits["max_queries"] <= _MAX_QUERIES
        and limits["max_encoded_inputs"] <= _MAX_ENCODED_INPUTS
    )
    if not valid:
        raise LocalV2SessionError("LOCAL_V2_SIGNED_RESOURCE_CEILINGS_INVALID")
    return limits


def open_production_context_impl(
    config: object,
    *,
    verify_app_identity_fn: Callable[[Mapping[str, object]], None],
    started: float | None = None,
    before_construct: object = None,
) -> _ProductionContext:
    """Independently verify startup authority and construct one child-owned runtime."""
    from persistent_local_index.video_persistence import video_revision_paths
    from . import local_v2_authority as authority
    from .eg2_candidate_identity import load_local_v2_serving_binding
    from .eg2_model_loader import load_controlled_local_eg2_v2_runtime
    from .pilot_runtime import verify_qualified_technical_identity

    if type(config) is not authority.LocalV2StartupConfig:
        raise LocalV2SessionError("LOCAL_V2_STARTUP_CONFIG_UNVERIFIED")
    now = datetime.now(timezone.utc)
    commitment = _load_verified_commitment(config)
    binding = load_local_v2_serving_binding(
        config.serving_binding_path,
        expected_digest=config.serving_binding_sha256,
    )
    verify_app_identity_fn(binding.canonical_record())
    technical = verify_qualified_technical_identity(
        preflight_path=config.qualification_preflight_path,
        expected_preflight_sha256=config.qualification_preflight_sha256,
        receipt_path=config.qualification_receipt_path,
        binding_path=config.historical_binding_path,
    )
    grant, scope, serving_trust = _verify_serving_grant_and_trust(config, now)
    paths = video_revision_paths(config.index_root_path, commitment.generation_id, commitment.revision_id)
    admission = _read_ordinary_snapshot(config, commitment, now)
    if type(admission) is not tuple or len(admission) != 8:
        raise LocalV2SessionError("LOCAL_V2_ADMISSION_SNAPSHOT_CONTRACT_INVALID")
    _, _, rights, output, rights_trust, output_trust = admission[:6]
    _require_grant_matches_admission(scope, config, commitment, binding)
    reservation = authority.reserve_local_v2_construction(grant)
    scope = grant.payload.scope
    limits = _extract_signed_limits(scope)
    _enforce_sampled_resources(_ResourceContext(config.reservation_root, limits), time.monotonic())
    authority_expires_at = _minimum_authority_expiry(
        grant, serving_trust, rights, output, rights_trust, output_trust
    )
    construction_started = time.monotonic() if started is None else started
    _require_construction_deadline(construction_started, limits["max_wall_clock_seconds"], authority_expires_at)
    if before_construct is not None:
        now_before_construct = datetime.now(timezone.utc)
        before_construct(
            limits["max_wall_clock_seconds"],
            time.monotonic() - construction_started,
            (authority_expires_at - now_before_construct).total_seconds(),
        )
    _require_construction_deadline(construction_started, limits["max_wall_clock_seconds"], authority_expires_at)
    point_runtime, video_runtime = load_controlled_local_eg2_v2_runtime(
        startup_config=config,
        technical_identity=technical,
        grant=grant,
        precall_binding=binding,
        reservation=reservation,
    )
    _require_construction_deadline(construction_started, limits["max_wall_clock_seconds"], authority_expires_at)
    result = _ProductionContext(
        config,
        commitment,
        point_runtime,
        video_runtime,
        paths,
        limits,
        reservation,
        authority_expires_at,
        scope.exact_query_commitment,
    )
    _enforce_sampled_resources(result, time.monotonic())
    return result


def _open_private_model_free_fixture_context() -> _PrivateModelFreeFixtureContext:
    """Nonqualifying spawned fixture exercising one constructor and shared session flow."""
    constructor_invocations: list[object] = []

    class ConstructorDouble:
        def __init__(self) -> None:
            constructor_invocations.append(self)
            self.calls = 0

        def encode(self, query: str) -> tuple[str, ...]:
            self.calls += 1
            return (query,)

    constructor = ConstructorDouble()
    return _PrivateModelFreeFixtureContext(
        {
            "max_queries": 3,
            "max_encoded_inputs": 16,
            "max_wall_clock_seconds": 60,
            "max_rss_bytes": 6 * 1024**3,
            "max_mps_driver_bytes": 8 * 1024**3,
            "max_temp_bytes": 64 * 1024**2,
        },
        constructor_calls=len(constructor_invocations),
        temp_root=Path("/tmp"),
        encoder=constructor,
    )


def _search_production_context(context: object, *, query: str, top_k: int) -> Mapping[str, object]:
    if type(context) is not _ProductionContext:
        raise LocalV2SessionError("LOCAL_V2_PRODUCTION_CONTEXT_INVALID")
    from .video_serving import search_admitted_ordinary_v2_video

    _revalidate_serving_grant(context, datetime.now(timezone.utc))
    fresh = _read_ordinary_snapshot(context.config, context.commitment, datetime.now(timezone.utc))
    return search_admitted_ordinary_v2_video(
        paths=context.paths,
        commitment=context.commitment,
        source_rights=fresh[2],
        output_evidence=fresh[3],
        source_rights_trust=fresh[4],
        output_trust=fresh[5],
        source_rights_expected_scope=fresh[6],
        output_expected_scope=fresh[7],
        runtime=context.video_runtime,
        query=query,
        top_k=top_k,
        now_utc=datetime.now(timezone.utc),
    )


def _search_context(context: object, *, query: str, top_k: int) -> Mapping[str, object]:
    if type(context) is _PrivateModelFreeFixtureContext:
        encoded = context.encoder.encode(query)
        return {
            "status": "NO_MATCH",
            "query": query,
            "hits": [],
            "top_k": top_k,
            "qualification": "TEST_ONLY_NONQUALIFYING",
            "physical_constructor_calls": context.constructor_calls,
            "encoded_fixture_inputs": len(encoded),
        }
    return _search_production_context(context, query=query, top_k=top_k)
