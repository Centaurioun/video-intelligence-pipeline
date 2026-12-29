"""Verification and pinned revalidation for BUILD and RETRIEVAL phase authorities."""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
from typing import Any, Mapping

from vip_fvs.source_authority.verification_policy import VerificationDenied

from ._pilot_authority_budget import BudgetRegistrationSpec, get_or_register_run_budget
from ._pilot_authority_common import (
    IssuerStatus, PILOT_PHASE_SCHEMA_VERSION, PILOT_PHASE_SIGNATURE_DOMAIN, PilotAuthorityError,
    PilotAuthorityUnavailable, PilotBuildAuthority, PilotRetrievalAuthority, PilotTrustSnapshot,
    VerifiedPilotOperationalRelease, _FACADE_MODULE, _VERIFIED_AUTHORITY_SEAL,
    _VERIFIED_OPERATIONAL_RELEASE_SEAL, _canonical_bytes_hook, _decode_signature_bytes, _deep_freeze,
    _digest, _facade_attr, _is_sha256_hex, _mapping, _parse_time_hook, _plain_authority_value, _text,
    _verify_domain_signature,
)
from ._pilot_authority_release import (
    _parse_canonical_envelope, _require, revalidate_pilot_operational_release,
)

_PHASE_SECTIONS = ("corpus", "sampling", "representation", "planned_index", "queries", "limits", "handling")
_PHASE_HEADER_TEXT_FIELDS = (
    "authority_id", "issuer_ref", "issued_at", "expires_at", "status_ref", "operation",
)
_PHASE_BASE_FIELDS = frozenset({
    "schema_version", "phase", "issuer_fingerprint", *_PHASE_HEADER_TEXT_FIELDS, *_PHASE_SECTIONS,
})
_RETRIEVAL_EXTRA_FIELDS = frozenset({
    "build_authority_sha256", "pilot_admission_receipt_sha256", "artifact_inventory",
    "sealed_index",
})
_PHASE_LIMIT_KEYS = ("max_assets", "max_windows", "max_queries", "max_runtime_seconds")
_EXACT_SECTION_FIELDS: tuple[tuple[str, frozenset[str]], ...] = (
    ("corpus", frozenset({"assets", "declared_inventory_sha256", "rights_evidence_digest"})),
    ("sampling", frozenset({"window_construction_id", "sampling_policy_id", "sampling_policy_version"})),
    ("representation", frozenset({"profile_fingerprint", "technical_identity_sha256"})),
    ("planned_index", frozenset({"identity", "window_fingerprints"})),
    ("queries", frozenset({"query_sha256"})),
    ("limits", frozenset(_PHASE_LIMIT_KEYS)),
    ("handling", frozenset({"retention_until", "recipients"})),
)
_ASSET_ITEM_FIELDS = frozenset({"source_sha256", "source_revision_id", "authorization_ref"})
_PLANNED_IDENTITY_DIGESTS = (
    "generation_id", "space_id", "policy_id", "declared_inventory_sha256",
    "expected_coverage_sha256",
)
_PLANNED_IDENTITY_FIELDS = frozenset({"revision_id", *_PLANNED_IDENTITY_DIGESTS})
_BUILD_FORBIDDEN_TOKENS = ("seal", "artifact", "admission_receipt", "post_build")
_ARTIFACT_INVENTORY_FIELDS = frozenset({"manifest", "database", "vectors", "seal"})


def _expected_phase_fields(phase: str) -> frozenset[str]:
    if phase == "RETRIEVAL":
        return _PHASE_BASE_FIELDS | _RETRIEVAL_EXTRA_FIELDS
    return _PHASE_BASE_FIELDS


def _validate_phase_header(payload: Any, phase: str) -> dict[str, Any]:
    _require(type(payload) is dict, "pilot phase payload is invalid")
    _require(set(payload) == _expected_phase_fields(phase), "pilot phase payload fields or phase are invalid")
    _require(payload.get("phase") == phase, "pilot phase payload fields or phase are invalid")
    _require(payload.get("schema_version") == PILOT_PHASE_SCHEMA_VERSION, "pilot phase schema is unsupported")
    for name in _PHASE_HEADER_TEXT_FIELDS:
        _text(payload.get(name), name)
    _digest(payload.get("issuer_fingerprint"), "issuer_fingerprint")
    _require(payload["operation"] == f"PILOT_{phase}", "pilot phase operation mismatch")
    return payload


def _validate_closed_section_shapes(payload: dict[str, Any]) -> None:
    for key in _PHASE_SECTIONS:
        _mapping(payload.get(key), key)
    for section, fields in _EXACT_SECTION_FIELDS:
        _require(set(payload[section]) == fields, f"pilot phase {section} fields are not closed")


def _is_non_empty_str(value: Any) -> bool:
    return type(value) is str and bool(value)


def _is_valid_phase_asset_item(item: Any) -> bool:
    if type(item) is not dict or set(item) != _ASSET_ITEM_FIELDS:
        return False
    if not _is_sha256_hex(item.get("source_sha256")):
        return False
    return _is_non_empty_str(item.get("source_revision_id")) and _is_non_empty_str(
        item.get("authorization_ref")
    )


def _is_valid_asset_list(assets: Any) -> bool:
    if type(assets) is not list or not assets:
        return False
    return all(_is_valid_phase_asset_item(item) for item in assets)


def _validate_phase_corpus(corpus: Mapping[str, Any]) -> list[dict[str, Any]]:
    _digest(corpus["declared_inventory_sha256"], "declared_inventory_sha256")
    _digest(corpus["rights_evidence_digest"], "rights_evidence_digest")
    assets = corpus["assets"]
    _require(_is_valid_asset_list(assets), "pilot phase exact asset/revision scope is invalid")
    unique_pairs = {(item["source_sha256"], item["source_revision_id"]) for item in assets}
    _require(len(unique_pairs) == len(assets), "pilot phase exact asset/revision scope is duplicated")
    return assets


def _is_positive_int(value: Any) -> bool:
    return type(value) is int and value > 0


def _validate_phase_representation_and_sampling(payload: Mapping[str, Any]) -> None:
    _digest(payload["representation"]["profile_fingerprint"], "representation.profile_fingerprint")
    _digest(payload["queries"]["query_sha256"], "queries.query_sha256")
    _digest(
        payload["representation"]["technical_identity_sha256"],
        "representation.technical_identity_sha256",
    )
    sampling = payload["sampling"]
    _text(sampling["window_construction_id"], "sampling.window_construction_id")
    _text(sampling["sampling_policy_id"], "sampling.sampling_policy_id")
    _require(
        _is_positive_int(sampling["sampling_policy_version"]),
        "pilot sampling policy version is invalid",
    )


def _is_unique_window_list(windows: Any) -> bool:
    if type(windows) is not list or not windows:
        return False
    if not all(_is_sha256_hex(value) for value in windows):
        return False
    return len(windows) == len(set(windows))


def _validate_phase_planned_index(planned_index: Mapping[str, Any]) -> list[str]:
    windows = planned_index["window_fingerprints"]
    _require(_is_unique_window_list(windows), "pilot expected window coverage is invalid")
    _mapping(planned_index.get("identity"), "planned_index.identity")
    identity = planned_index["identity"]
    _require(set(identity) == _PLANNED_IDENTITY_FIELDS, "planned index identity fields are not closed")
    for key in _PLANNED_IDENTITY_DIGESTS:
        _digest(identity[key], f"planned_index.identity.{key}")
    _text(identity["revision_id"], "planned_index.identity.revision_id")
    return windows


def _is_valid_recipient_list(recipients: Any) -> bool:
    if type(recipients) is not list or not recipients:
        return False
    return all(_is_non_empty_str(item) for item in recipients)


def _validate_phase_handling_and_limits(
    payload: Mapping[str, Any], asset_count: int, window_count: int
) -> None:
    _text(payload["handling"]["retention_until"], "handling.retention_until")
    _require(
        _is_valid_recipient_list(payload["handling"]["recipients"]),
        "pilot handling recipients are invalid",
    )
    limits = payload["limits"]
    for key in _PHASE_LIMIT_KEYS:
        _require(_is_positive_int(limits.get(key)), f"pilot phase limits.{key} must be a positive integer")
    _require(
        limits["max_assets"] >= asset_count,
        "pilot phase signed resource ceiling is below its frozen scope",
    )
    _require(
        limits["max_windows"] >= window_count,
        "pilot phase signed resource ceiling is below its frozen scope",
    )


def _key_mentions_forbidden_token(key: Any) -> bool:
    lowered = str(key).lower()
    return any(token in lowered for token in _BUILD_FORBIDDEN_TOKENS)


def _validate_build_phase_specifics(payload: Mapping[str, Any]) -> None:
    for section in _PHASE_SECTIONS:
        has_forbidden = any(_key_mentions_forbidden_token(key) for key in payload[section])
        _require(not has_forbidden, "build authority cannot commit to future artifacts")


def _validate_retrieval_phase_specifics(payload: Mapping[str, Any]) -> None:
    _digest(payload.get("build_authority_sha256"), "build_authority_sha256")
    _digest(payload.get("pilot_admission_receipt_sha256"), "pilot_admission_receipt_sha256")
    inventory = _mapping(payload.get("artifact_inventory"), "artifact_inventory")
    _require(set(inventory) == _ARTIFACT_INVENTORY_FIELDS, "pilot artifact inventory fields are not closed")
    for key, value in inventory.items():
        _digest(value, f"artifact_inventory.{key}")
    sealed = _mapping(payload.get("sealed_index"), "sealed_index")
    planned_identity = payload["planned_index"]["identity"]
    _require(
        set(sealed) == set(planned_identity) | {"immutable_manifest_sha256"},
        "sealed index fields are not closed",
    )
    for key, value in planned_identity.items():
        _require(sealed[key] == value, "sealed index differs from planned index identity")
    _digest(sealed["immutable_manifest_sha256"], "sealed_index.immutable_manifest_sha256")


def _is_active_phase_issuer(status: Any, payload: Mapping[str, Any]) -> bool:
    if not isinstance(status, IssuerStatus) or status.status != "ACTIVE":
        return False
    if status.issuer_ref != payload["issuer_ref"]:
        return False
    return status.fingerprint == payload["issuer_fingerprint"] and status.status_ref == payload["status_ref"]


def _verify_phase_trust_and_validity(
    doc: Mapping[str, Any],
    payload: dict[str, Any],
    trust_snapshot: PilotTrustSnapshot,
    now: str | datetime,
) -> None:
    signature = _decode_signature_bytes(doc["signature"])
    trust_store = trust_snapshot.trust_store
    _require(trust_store.anchors.get(payload["issuer_ref"]) is not None, "unknown pilot phase issuer")
    status = trust_snapshot.issuer_status.get(payload["issuer_ref"])
    _require(_is_active_phase_issuer(status, payload), "pilot phase issuer is not active")
    _require(
        _parse_time_hook(status.checked_at) <= _parse_time_hook(now),
        "pilot phase issuer status is from the future",
    )
    _verify_domain_signature(trust_store, payload, PILOT_PHASE_SIGNATURE_DOMAIN, signature)
    current_time = _parse_time_hook(now)
    _require(
        _parse_time_hook(payload["issued_at"]) <= current_time,
        "pilot phase authority is not currently valid",
    )
    _require(
        _parse_time_hook(payload["expires_at"]) > current_time,
        "pilot phase authority is not currently valid",
    )


def _validate_phase_payload_contents(payload: Any, phase: str) -> dict[str, Any]:
    checked = _validate_phase_header(payload, phase)
    _validate_closed_section_shapes(checked)
    assets = _validate_phase_corpus(checked["corpus"])
    _validate_phase_representation_and_sampling(checked)
    windows = _validate_phase_planned_index(checked["planned_index"])
    _validate_phase_handling_and_limits(checked, len(assets), len(windows))
    if phase == "BUILD":
        _validate_build_phase_specifics(checked)
    else:
        _validate_retrieval_phase_specifics(checked)
    return checked


def _parse_phase_payload_and_digest(
    envelope_bytes: bytes, expected_digest: str, phase: str
) -> tuple[dict[str, Any], dict[str, Any], str]:
    doc = _parse_canonical_envelope(
        envelope_bytes, "pilot phase envelope fields are invalid",
        "pilot phase envelope is not canonical",
    )
    payload = _validate_phase_payload_contents(doc["payload"], phase)
    digest = hashlib.sha256(_canonical_bytes_hook(payload)).hexdigest()
    _require(digest == expected_digest, "pilot phase digest differs from independent commitment")
    return doc, payload, digest


def _phase_payload(
    envelope_bytes: bytes,
    expected_digest: str,
    trust_snapshot: PilotTrustSnapshot,
    now: str | datetime,
    *,
    phase: str,
) -> tuple[dict[str, Any], str]:
    _require(type(envelope_bytes) is bytes, "pilot phase envelope and independent digest are required")
    _require(_is_sha256_hex(expected_digest), "pilot phase envelope and independent digest are required")
    _require(
        isinstance(trust_snapshot, PilotTrustSnapshot),
        "production signature verifier and issuer status are required",
        PilotAuthorityUnavailable,
    )
    _require(
        trust_snapshot.trust_store.verifier is not None,
        "production signature verifier and issuer status are required",
        PilotAuthorityUnavailable,
    )
    try:
        doc, payload, digest = _parse_phase_payload_and_digest(envelope_bytes, expected_digest, phase)
        _verify_phase_trust_and_validity(doc, payload, trust_snapshot, now)
        return payload, digest
    except PilotAuthorityError:
        raise
    except (
        VerificationDenied,
        KeyError,
        TypeError,
        ValueError,
        UnicodeDecodeError,
        json.JSONDecodeError,
    ) as exc:
        raise PilotAuthorityError("pilot phase authority verification failed closed") from exc


def verify_pilot_build_authority(
    envelope_bytes: bytes,
    *,
    expected_digest: str,
    trust_snapshot: PilotTrustSnapshot,
    now: str | datetime,
    expected_payload: Mapping[str, Any],
) -> PilotBuildAuthority:
    phase_fn = _facade_attr("_phase_payload", _phase_payload)
    payload, digest = phase_fn(envelope_bytes, expected_digest, trust_snapshot, now, phase="BUILD")
    _require(
        isinstance(expected_payload, Mapping),
        "pilot build authority differs from independent expected payload",
    )
    _require(
        dict(expected_payload) == payload,
        "pilot build authority differs from independent expected payload",
    )
    run_budget = get_or_register_run_budget(
        BudgetRegistrationSpec(
            run_key=f"pilot-phase:{digest}",
            authority_id=payload["authority_id"],
            authority_digest=digest,
            limits=payload["limits"],
            query_sha256=payload["queries"]["query_sha256"],
            source_sha256s=tuple(item["source_sha256"] for item in payload["corpus"]["assets"]),
            mismatch_message="existing phase run budget differs from BUILD authority",
        )
    )
    return PilotBuildAuthority(
        payload["authority_id"],
        digest,
        _deep_freeze(payload),
        run_budget,
        _seal=_VERIFIED_AUTHORITY_SEAL,
        test_only=True,
        envelope_bytes=envelope_bytes,
        expected_payload=_deep_freeze(dict(expected_payload)),
    )


def _is_sealed_operational_release(release: Any) -> bool:
    return (
        type(release) is VerifiedPilotOperationalRelease
        and release._seal is _VERIFIED_OPERATIONAL_RELEASE_SEAL
    )


def _is_sealed_build_authority(authority: Any) -> bool:
    return type(authority) is PilotBuildAuthority and authority._seal is _VERIFIED_AUTHORITY_SEAL


def _phase_within_config_window(payload: Mapping[str, Any], config: Any) -> bool:
    issued_at = _parse_time_hook(payload["issued_at"])
    expires_at = _parse_time_hook(payload["expires_at"])
    effective_at = _parse_time_hook(config.parsed.effective_at)
    config_expires = _parse_time_hook(config.parsed.expires_at)
    return issued_at >= effective_at and expires_at <= config_expires


def _load_matching_pinned_role_config(
    release: VerifiedPilotOperationalRelease, role: str, now: str | datetime
) -> tuple[Any, PilotTrustSnapshot, IssuerStatus]:
    from vip_fvs.pilot_trust_config import (
        VerifiedOperationalTrustConfig, load_pinned_operational_trust_config,
        require_pinned_operational_role, require_pinned_operational_trust_active,
    )

    config = load_pinned_operational_trust_config()
    _require(
        type(config) is VerifiedOperationalTrustConfig,
        "pinned operational trust configuration changed",
        PilotAuthorityUnavailable,
    )
    _require(
        config.parsed.config_sha256 == release.trust_config_sha256,
        "pinned operational trust configuration changed",
        PilotAuthorityUnavailable,
    )
    require_pinned_operational_trust_active(config, now)
    require_pinned_operational_role(config, role)
    status = release.current_status
    _require(
        isinstance(status, IssuerStatus),
        "current release-bound issuer status is unavailable",
        PilotAuthorityUnavailable,
    )
    snapshot = PilotTrustSnapshot(
        config.trust_store, {status.issuer_ref: status}, config.parsed.config_sha256
    )
    return config, snapshot, status


def _release_binds_build_digest(release: VerifiedPilotOperationalRelease, build_digest: str) -> bool:
    return (
        release.payload.get("operation") == "BUILD"
        and release.payload.get("build_authority_sha256") == build_digest
    )


def verify_pinned_pilot_build_authority(
    envelope_bytes: bytes,
    *,
    expected_digest: str,
    expected_payload: Mapping[str, Any],
    operational_release: VerifiedPilotOperationalRelease,
    now: str | datetime,
) -> PilotBuildAuthority:
    """Verify BUILD phase authority under the explicit root-pinned BUILD role."""
    _require(
        _is_sealed_operational_release(operational_release),
        "pinned BUILD phase requires a verified operational release",
    )
    _require(
        not operational_release.test_only,
        "test-only operational release cannot establish BUILD authority",
    )
    revalidator = _facade_attr("revalidate_pilot_operational_release", revalidate_pilot_operational_release)
    release = revalidator(operational_release, now=now)
    config, snapshot, status = _load_matching_pinned_role_config(release, "BUILD", now)
    build_verifier = _facade_attr("verify_pilot_build_authority", verify_pilot_build_authority)
    verified = build_verifier(
        envelope_bytes,
        expected_digest=expected_digest,
        trust_snapshot=snapshot,
        now=now,
        expected_payload=expected_payload,
    )
    _require(
        _phase_within_config_window(verified.payload, config),
        "BUILD phase authority validity window exceeds pinned configuration",
    )
    _require(
        status.issuer_ref == verified.payload.get("issuer_ref"),
        "operational release does not bind this BUILD phase authority",
    )
    _require(
        _release_binds_build_digest(release, verified.digest),
        "operational release does not bind this BUILD phase authority",
    )
    return PilotBuildAuthority(
        verified.authority_id,
        verified.digest,
        verified.payload,
        verified.run_budget,
        _seal=_VERIFIED_AUTHORITY_SEAL,
        test_only=False,
        trust_config_sha256=config.parsed.config_sha256,
        envelope_bytes=envelope_bytes,
        expected_payload=_deep_freeze(dict(expected_payload)),
        operational_release=release,
    )


def _is_revalidatable_pinned_phase(authority: Any, expected_cls: type[Any]) -> bool:
    if type(authority) is not expected_cls or authority._seal is not _VERIFIED_AUTHORITY_SEAL:
        return False
    if authority.test_only or type(authority.envelope_bytes) is not bytes:
        return False
    if not isinstance(authority.expected_payload, Mapping):
        return False
    return type(authority.operational_release) is VerifiedPilotOperationalRelease


def revalidate_pinned_pilot_build_authority(
    authority: PilotBuildAuthority, *, now: str | datetime | None = None
) -> PilotBuildAuthority:
    """Refresh BUILD release status, role and retained phase signature."""
    _require(
        _is_revalidatable_pinned_phase(authority, PilotBuildAuthority),
        "pinned BUILD phase proof required",
    )
    effective_now = datetime.now().astimezone() if now is None else now
    verifier = _facade_attr("verify_pinned_pilot_build_authority", verify_pinned_pilot_build_authority)
    refreshed = verifier(
        authority.envelope_bytes,
        expected_digest=authority.digest,
        expected_payload=_plain_authority_value(authority.expected_payload),
        operational_release=authority.operational_release,
        now=effective_now,
    )
    _require(refreshed.digest == authority.digest, "pinned BUILD phase authority changed during refresh")
    _require(
        refreshed.run_budget is authority.run_budget,
        "pinned BUILD phase authority changed during refresh",
    )
    _require(
        refreshed.trust_config_sha256 == authority.trust_config_sha256,
        "pinned BUILD phase authority changed during refresh",
    )
    return refreshed


def _retrieval_scope_matches_build(payload: Mapping[str, Any], build_payload: Mapping[str, Any]) -> bool:
    for key in _PHASE_SECTIONS:
        expected_bytes = _canonical_bytes_hook(_plain_authority_value(build_payload[key]))
        if _canonical_bytes_hook(payload[key]) != expected_bytes:
            return False
    return True


def verify_pilot_retrieval_authority(
    envelope_bytes: bytes,
    *,
    expected_digest: str,
    trust_snapshot: PilotTrustSnapshot,
    now: str | datetime,
    expected_payload: Mapping[str, Any],
    build_authority: PilotBuildAuthority,
) -> PilotRetrievalAuthority:
    phase_fn = _facade_attr("_phase_payload", _phase_payload)
    payload, digest = phase_fn(envelope_bytes, expected_digest, trust_snapshot, now, phase="RETRIEVAL")
    _require(
        type(build_authority) is PilotBuildAuthority,
        "pilot retrieval authority references another build",
    )
    _require(
        payload.get("build_authority_sha256") == build_authority.digest,
        "pilot retrieval authority references another build",
    )
    _require(
        _retrieval_scope_matches_build(payload, build_authority.payload),
        "pilot retrieval authority widens or changes build scope",
    )
    _require(
        isinstance(expected_payload, Mapping),
        "pilot retrieval authority differs from independent expected payload",
    )
    _require(
        dict(expected_payload) == payload,
        "pilot retrieval authority differs from independent expected payload",
    )
    _require(
        build_authority.run_budget.authority_sha256 == build_authority.digest,
        "pilot build run budget is not bound to its authority",
    )
    return PilotRetrievalAuthority(
        payload["authority_id"],
        digest,
        build_authority.digest,
        _deep_freeze(payload),
        build_authority,
        build_authority.run_budget,
        _seal=_VERIFIED_AUTHORITY_SEAL,
        test_only=True,
        envelope_bytes=envelope_bytes,
        expected_payload=_deep_freeze(dict(expected_payload)),
    )


def verify_pinned_pilot_retrieval_authority(
    envelope_bytes: bytes,
    *,
    expected_digest: str,
    expected_payload: Mapping[str, Any],
    build_authority: PilotBuildAuthority,
    operational_release: VerifiedPilotOperationalRelease,
    now: str | datetime,
) -> PilotRetrievalAuthority:
    """Verify RETRIEVAL under its explicit role in the root-pinned local config."""
    _require(
        _is_sealed_build_authority(build_authority),
        "pinned retrieval requires verifier-issued BUILD and release proofs",
    )
    _require(
        _is_sealed_operational_release(operational_release),
        "pinned retrieval requires verifier-issued BUILD and release proofs",
    )
    _require(not operational_release.test_only, "test-only operational proof cannot authorize retrieval")
    _require(not build_authority.test_only, "test-only operational proof cannot authorize retrieval")
    revalidator = _facade_attr("revalidate_pilot_operational_release", revalidate_pilot_operational_release)
    current_release = revalidator(operational_release, now=now)
    _require(
        _release_binds_build_digest(current_release, build_authority.digest),
        "operational BUILD release does not match retrieval BUILD authority",
    )
    config, snapshot, status = _load_matching_pinned_role_config(current_release, "RETRIEVAL", now)
    retrieval_verifier = _facade_attr("verify_pilot_retrieval_authority", verify_pilot_retrieval_authority)
    verified = retrieval_verifier(
        envelope_bytes,
        expected_digest=expected_digest,
        trust_snapshot=snapshot,
        now=now,
        expected_payload=expected_payload,
        build_authority=build_authority,
    )
    _require(
        _phase_within_config_window(verified.payload, config),
        "RETRIEVAL phase authority validity window exceeds pinned configuration",
    )
    _require(
        status.issuer_ref == verified.payload.get("issuer_ref"),
        "retrieval phase issuer differs from pinned release status",
    )
    return PilotRetrievalAuthority(
        verified.authority_id,
        verified.digest,
        verified.build_authority_sha256,
        verified.payload,
        verified.build_authority,
        verified.run_budget,
        _seal=_VERIFIED_AUTHORITY_SEAL,
        test_only=False,
        trust_config_sha256=config.parsed.config_sha256,
        envelope_bytes=envelope_bytes,
        expected_payload=_deep_freeze(dict(expected_payload)),
        operational_release=current_release,
    )


def revalidate_pinned_pilot_retrieval_authority(
    authority: PilotRetrievalAuthority, *, now: str | datetime | None = None
) -> PilotRetrievalAuthority:
    """Refresh release status, config role and the exact retained RETRIEVAL signature."""
    _require(
        _is_revalidatable_pinned_phase(authority, PilotRetrievalAuthority),
        "pinned retrieval proof required",
    )
    effective_now = datetime.now().astimezone() if now is None else now
    verifier = _facade_attr(
        "verify_pinned_pilot_retrieval_authority", verify_pinned_pilot_retrieval_authority
    )
    refreshed = verifier(
        authority.envelope_bytes,
        expected_digest=authority.digest,
        expected_payload=_plain_authority_value(authority.expected_payload),
        build_authority=authority.build_authority,
        operational_release=authority.operational_release,
        now=effective_now,
    )
    _require(refreshed.digest == authority.digest, "pinned retrieval authority changed during refresh")
    _require(
        refreshed.build_authority is authority.build_authority,
        "pinned retrieval authority changed during refresh",
    )
    _require(
        refreshed.run_budget is authority.run_budget,
        "pinned retrieval authority changed during refresh",
    )
    _require(
        refreshed.trust_config_sha256 == authority.trust_config_sha256,
        "pinned retrieval authority changed during refresh",
    )
    return refreshed


for _exported_fn in (
    _phase_payload, revalidate_pinned_pilot_build_authority,
    revalidate_pinned_pilot_retrieval_authority, verify_pilot_build_authority,
    verify_pilot_retrieval_authority, verify_pinned_pilot_build_authority,
    verify_pinned_pilot_retrieval_authority,
):
    _exported_fn.__module__ = _FACADE_MODULE
