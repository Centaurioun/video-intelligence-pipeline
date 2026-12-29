"""Verification, revalidation, projection, and reservation consumption for operational releases."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping

from vip_fvs.source_authority.contracts import ALGORITHM
from vip_fvs.source_authority.signature_check import TrustStore
from vip_fvs.source_authority.verification_policy import VerificationDenied

from ._pilot_authority_common import (
    IssuerStatus, PILOT_OPERATIONAL_RELEASE_DOMAIN, PILOT_OPERATIONAL_RELEASE_SCHEMA,
    PilotAuthorityError, PilotAuthorityUnavailable, PilotTrustSnapshot, VerifiedPilotOperationalRelease,
    _ENVELOPE_FIELDS, _FACADE_MODULE, _VERIFIED_OPERATIONAL_RELEASE_SEAL, _canonical_bytes_hook,
    _decode_signature_bytes, _deep_freeze, _deep_thaw, _digest, _facade_attr, _is_sha1_hex,
    _is_sha256_hex, _load_strict_json, _parse_time_hook, _text, _trust_is_test_only,
    _verify_domain_signature,
)

_RELEASE_TEXT_FIELDS = (
    "release_id", "issuer_ref", "status_ref", "operation", "source_id", "corpus_id",
    "attempt_id", "reservation_id", "evidence_namespace",
)
_RELEASE_DIGEST_FIELDS = (
    "status_snapshot_sha256", "operational_scope_sha256", "build_authority_sha256",
    "workload_sha256", "operational_validator_sha256", "execution_identity_sha256",
    "runtime_representation_identity_sha256", "source_window_authorization_sha256",
)
_RELEASE_TIME_FIELDS = ("issued_at", "valid_from", "expires_at")
_OPERATIONAL_RELEASE_FIELDS = frozenset({
    "schema_version", "issuer_fingerprint", "authorization_refs", "source_commit", "source_tree",
    "source_implementation_digests", "resource_ceilings", *_RELEASE_TEXT_FIELDS,
    *_RELEASE_DIGEST_FIELDS, *_RELEASE_TIME_FIELDS,
})
_OPERATIONAL_RELEASE_RESOURCE_FIELDS = frozenset({
    "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds", "max_rss_bytes",
    "max_mps_driver_bytes", "max_temp_bytes",
})
_PROJECTION_PASSTHROUGH_FIELDS = (
    "operational_scope_sha256", "status_snapshot_sha256", "valid_from", "expires_at",
    "attempt_id", "workload_sha256", "reservation_id", "evidence_namespace", "source_id",
    "corpus_id", "authorization_refs", "source_commit", "source_tree",
    "source_implementation_digests", "operational_validator_sha256", "build_authority_sha256",
    "execution_identity_sha256", "runtime_representation_identity_sha256",
    "source_window_authorization_sha256", "resource_ceilings",
)
_OPERATIONAL_RELEASE_STATUS_PROJECTION_FIELDS = frozenset({
    "release_sha256", "issuer_id", "issuer_status", "revoked", "consumed", "test_only",
    *_PROJECTION_PASSTHROUGH_FIELDS,
})
_SOURCE_IMPL_KEYS = frozenset({"local_semantic", "model_loader", "qualification", "observer"})


def _require(condition: bool, message: str, exc_cls: type[Exception] = PilotAuthorityError) -> None:
    if not condition:
        raise exc_cls(message)


def _parse_canonical_envelope(raw: bytes, fields_err: str, canon_err: str) -> dict[str, Any]:
    document = _load_strict_json(raw)
    _require(type(document) is dict, fields_err)
    _require(set(document) == _ENVELOPE_FIELDS, fields_err)
    _require(document["algorithm"] == ALGORITHM, canon_err)
    _require(_canonical_bytes_hook(document) == raw, canon_err)
    return document


def _operational_release_status_snapshot(
    payload: Mapping[str, Any], trust: PilotTrustSnapshot
) -> dict[str, Any]:
    return {
        "issuer_ref": payload["issuer_ref"],
        "fingerprint": payload["issuer_fingerprint"],
        "status_ref": payload["status_ref"],
        "status": "ACTIVE",
        "checked_at": trust.issuer_status[payload["issuer_ref"]].checked_at,
    }


def _is_canonical_evidence_namespace(raw_path: str) -> bool:
    namespace = Path(raw_path)
    if not namespace.is_absolute() or str(namespace) != raw_path:
        return False
    if namespace == namespace.parent:
        return False
    return not any(part in {".", ".."} for part in namespace.parts)


def _is_valid_implementation_digests(implementations: Any) -> bool:
    if type(implementations) is not dict or set(implementations) != _SOURCE_IMPL_KEYS:
        return False
    return all(_is_sha256_hex(digest) for digest in implementations.values())


def _is_valid_authorization_refs(refs: Any) -> bool:
    if type(refs) is not list or not refs:
        return False
    return all(type(ref) is str and bool(ref) for ref in refs)


def _is_valid_resource_ceilings(ceilings: Any) -> bool:
    if type(ceilings) is not dict or set(ceilings) != _OPERATIONAL_RELEASE_RESOURCE_FIELDS:
        return False
    if any(type(value) is not int or value <= 0 for value in ceilings.values()):
        return False
    return ceilings["max_model_loads"] == 1


def _validate_release_identities(payload: Mapping[str, Any]) -> None:
    for key in _RELEASE_TEXT_FIELDS:
        _text(payload[key], key)
    _require(
        _is_canonical_evidence_namespace(payload["evidence_namespace"]),
        "operational release evidence namespace must be canonical absolute path",
    )
    _digest(payload["issuer_fingerprint"], "issuer_fingerprint")
    for key in _RELEASE_DIGEST_FIELDS:
        _digest(payload[key], key)
    for key in ("source_commit", "source_tree"):
        _require(_is_sha1_hex(payload[key]), f"{key} must be lowercase SHA-1 hex")


def _parse_release_times(payload: Mapping[str, Any], now: str | datetime) -> tuple[Any, Any, Any, Any]:
    try:
        return (
            _parse_time_hook(payload["issued_at"]),
            _parse_time_hook(payload["valid_from"]),
            _parse_time_hook(payload["expires_at"]),
            _parse_time_hook(now),
        )
    except VerificationDenied as exc:
        raise PilotAuthorityError("operational release time is invalid") from exc


def _validate_release_time_window(payload: Mapping[str, Any], now: str | datetime) -> None:
    issued, start, end, current = _parse_release_times(payload, now)
    _require(issued <= current, "operational release is not currently valid")
    _require(start <= current, "operational release is not currently valid")
    _require(end > current, "operational release is not currently valid")
    _require(end > start, "operational release is not currently valid")


def _validate_release_commitments_and_time(payload: Mapping[str, Any], now: str | datetime) -> None:
    _require(
        _is_valid_implementation_digests(payload["source_implementation_digests"]),
        "operational release implementation commitments are invalid",
    )
    _require(
        _is_valid_authorization_refs(payload["authorization_refs"]),
        "operational release source authorization refs are invalid",
    )
    _require(
        _is_valid_resource_ceilings(payload["resource_ceilings"]),
        "operational release resource ceilings are invalid",
    )
    _require(payload["operation"] == "BUILD", "operational release operation must be BUILD")
    for key in _RELEASE_TIME_FIELDS:
        _text(payload[key], key)
    _validate_release_time_window(payload, now)


def _validate_operational_release_payload(payload: Mapping[str, Any], now: str | datetime) -> None:
    _require(type(payload) is dict, "operational release fields are not closed")
    _require(set(payload) == _OPERATIONAL_RELEASE_FIELDS, "operational release fields are not closed")
    _require(
        payload["schema_version"] == PILOT_OPERATIONAL_RELEASE_SCHEMA,
        "unsupported operational release schema",
    )
    _validate_release_identities(payload)
    _validate_release_commitments_and_time(payload, now)


def _is_active_release_status(status: Any, payload: Mapping[str, Any]) -> bool:
    if not isinstance(status, IssuerStatus) or status.status != "ACTIVE":
        return False
    if status.issuer_ref != payload["issuer_ref"]:
        return False
    return status.fingerprint == payload["issuer_fingerprint"] and status.status_ref == payload["status_ref"]


def _check_release_envelope_and_scope(
    envelope_bytes: bytes,
    expected_digest: str,
    now: str | datetime,
    expected_payload: Mapping[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], str]:
    document = _parse_canonical_envelope(
        envelope_bytes, "operational release envelope fields are invalid",
        "operational release envelope is not canonical",
    )
    payload = document["payload"]
    _validate_operational_release_payload(payload, now)
    digest = hashlib.sha256(_canonical_bytes_hook(payload)).hexdigest()
    _require(digest == expected_digest, "operational release digest or independent scope mismatch")
    _require(
        isinstance(expected_payload, Mapping),
        "operational release digest or independent scope mismatch",
    )
    _require(dict(expected_payload) == payload, "operational release digest or independent scope mismatch")
    return document, payload, digest


def _check_release_trust_and_signature(
    document: Mapping[str, Any],
    payload: dict[str, Any],
    trust_snapshot: PilotTrustSnapshot,
    now: str | datetime,
) -> None:
    _require(
        trust_snapshot.trust_store.anchors.get(payload["issuer_ref"]) is not None,
        "unknown operational release issuer",
    )
    status = trust_snapshot.issuer_status.get(payload["issuer_ref"])
    _require(
        _is_active_release_status(status, payload),
        "operational release issuer status is unavailable or inactive",
        PilotAuthorityUnavailable,
    )
    _require(
        _parse_time_hook(status.checked_at) <= _parse_time_hook(now),
        "operational release issuer status is from the future",
    )
    signature = _decode_signature_bytes(document["signature"])
    _verify_domain_signature(trust_snapshot.trust_store, payload, PILOT_OPERATIONAL_RELEASE_DOMAIN, signature)
    snapshot_fn = _facade_attr("_operational_release_status_snapshot", _operational_release_status_snapshot)
    expected_status_sha = hashlib.sha256(
        _canonical_bytes_hook(snapshot_fn(payload, trust_snapshot))
    ).hexdigest()
    _require(
        payload["status_snapshot_sha256"] == expected_status_sha,
        "operational release status snapshot digest mismatch",
    )


def _verify_operational_release_signature(
    envelope_bytes: bytes,
    *,
    expected_digest: str,
    trust_snapshot: PilotTrustSnapshot,
    now: str | datetime,
    expected_payload: Mapping[str, Any],
) -> tuple[dict[str, Any], str]:
    _require(type(envelope_bytes) is bytes, "operational release bytes and independent digest are required")
    _require(_is_sha256_hex(expected_digest), "operational release bytes and independent digest are required")
    _require(
        isinstance(trust_snapshot, PilotTrustSnapshot),
        "operational release trust verifier is unavailable",
        PilotAuthorityUnavailable,
    )
    _require(
        trust_snapshot.trust_store.verifier is not None,
        "operational release trust verifier is unavailable",
        PilotAuthorityUnavailable,
    )
    try:
        document, payload, digest = _check_release_envelope_and_scope(
            envelope_bytes, expected_digest, now, expected_payload
        )
        _check_release_trust_and_signature(document, payload, trust_snapshot, now)
        return payload, digest
    except (PilotAuthorityUnavailable, PilotAuthorityError):
        raise
    except (
        VerificationDenied,
        KeyError,
        TypeError,
        ValueError,
        UnicodeDecodeError,
        json.JSONDecodeError,
    ) as exc:
        raise PilotAuthorityError("operational release verification failed closed") from exc


def verify_pilot_operational_release(
    envelope_bytes: bytes,
    *,
    expected_digest: str,
    trust_snapshot: PilotTrustSnapshot,
    now: str | datetime,
    expected_payload: Mapping[str, Any],
    current_trust_snapshot: Any,
) -> VerifiedPilotOperationalRelease:
    """Verify an exact one-run BUILD release using independent digest/scope/trust inputs."""
    _require(
        callable(current_trust_snapshot),
        "current operational issuer status provider is required",
        PilotAuthorityUnavailable,
    )
    sig_verifier = _facade_attr(
        "_verify_operational_release_signature", _verify_operational_release_signature
    )
    payload, digest = sig_verifier(
        envelope_bytes,
        expected_digest=expected_digest,
        trust_snapshot=trust_snapshot,
        now=now,
        expected_payload=expected_payload,
    )
    test_only_fn = _facade_attr("_trust_is_test_only", _trust_is_test_only)
    return VerifiedPilotOperationalRelease(
        release_id=payload["release_id"],
        digest=digest,
        envelope_bytes=envelope_bytes,
        payload=payload,
        trust_snapshot=trust_snapshot,
        status_revalidator=current_trust_snapshot,
        test_only=test_only_fn(trust_snapshot),
        current_status=trust_snapshot.issuer_status[payload["issuer_ref"]],
        _seal=_VERIFIED_OPERATIONAL_RELEASE_SEAL,
    )


def _pilot_issuer_status_from_operational_status(status: object) -> IssuerStatus:
    from vip_fvs.pilot_operational_status import VerifiedOperationalStatus

    _require(
        type(status) is VerifiedOperationalStatus,
        "independently verified operational issuer status is required",
        PilotAuthorityUnavailable,
    )
    _require(
        not status.test_only,
        "independently verified operational issuer status is required",
        PilotAuthorityUnavailable,
    )
    return IssuerStatus(
        status.issuer_ref,
        status.claims["fingerprint"],
        status.claims["status_ref"],
        status.status,
        status.checked_at,
        status.sequence,
        status.authenticated_sha256,
        status.config_sha256,
        status.release_sha256,
        status.attempt_id,
        status.expires_at,
    )


def _release_within_config_window(payload: Mapping[str, Any], config: Any) -> bool:
    valid_from = _parse_time_hook(payload["valid_from"])
    expires_at = _parse_time_hook(payload["expires_at"])
    effective_at = _parse_time_hook(config.parsed.effective_at)
    config_expires = _parse_time_hook(config.parsed.expires_at)
    return valid_from >= effective_at and expires_at <= config_expires


class _PinnedStatusRefresher:
    """Refresh pinned trust config and signed status using an optional verification time."""

    def __init__(self, config: Any, digest: str, attempt_id: str) -> None:
        self._config = config
        self._digest = digest
        self._attempt_id = attempt_id

    def __call__(self, now_utc: str | datetime | None = None) -> PilotTrustSnapshot:
        from vip_fvs.pilot_operational_status import load_current_operational_status
        from vip_fvs.pilot_trust_config import (
            VerifiedOperationalTrustConfig,
            load_pinned_operational_trust_config,
            require_pinned_operational_trust_active,
        )

        effective_now = datetime.now(timezone.utc) if now_utc is None else now_utc
        fresh_config = load_pinned_operational_trust_config()
        _require(
            type(fresh_config) is VerifiedOperationalTrustConfig,
            "independently approved operational trust config changed",
            PilotAuthorityUnavailable,
        )
        _require(
            fresh_config.parsed.config_sha256 == self._config.parsed.config_sha256,
            "independently approved operational trust config changed",
            PilotAuthorityUnavailable,
        )
        require_pinned_operational_trust_active(fresh_config, effective_now)
        fresh_status = load_current_operational_status(
            expected_release_sha256=self._digest,
            expected_attempt_id=self._attempt_id,
        )
        current = _facade_attr(
            "_pilot_issuer_status_from_operational_status",
            _pilot_issuer_status_from_operational_status,
        )(fresh_status)
        return PilotTrustSnapshot(
            fresh_config.trust_store,
            {current.issuer_ref: current},
            fresh_config.parsed.config_sha256,
        )


def _make_pinned_status_refresher(config: Any, digest: str, attempt_id: str) -> Any:
    return _PinnedStatusRefresher(config, digest, attempt_id)


def _load_active_pinned_build_config(now: str | datetime) -> Any:
    from vip_fvs.pilot_trust_config import (
        VerifiedOperationalTrustConfig,
        load_pinned_operational_trust_config,
        require_pinned_operational_role,
        require_pinned_operational_trust_active,
    )

    config = load_pinned_operational_trust_config()
    _require(
        type(config) is VerifiedOperationalTrustConfig,
        "independent operational trust deployment is unavailable",
        PilotAuthorityUnavailable,
    )
    _require(
        type(config.trust_store) is TrustStore,
        "independent operational trust deployment is unavailable",
        PilotAuthorityUnavailable,
    )
    require_pinned_operational_trust_active(config, now)
    require_pinned_operational_role(config, "BUILD")
    return config


def _verify_release_matches_pinned_config(payload: Mapping[str, Any], config: Any) -> None:
    _require(
        payload["issuer_ref"] == config.parsed.issuer_ref,
        "operational release issuer does not match pinned configuration",
    )
    _require(
        payload["issuer_fingerprint"] == config.parsed.fingerprint_sha256,
        "operational release issuer does not match pinned configuration",
    )
    _require(
        _release_within_config_window(payload, config),
        "operational release validity window exceeds pinned configuration",
    )


def verify_pinned_pilot_operational_release(
    envelope_bytes: bytes,
    *,
    expected_digest: str,
    now: str | datetime,
    expected_payload: Mapping[str, Any],
) -> VerifiedPilotOperationalRelease:
    """Verify a release using only fixed deployment trust and signed status inputs."""
    from vip_fvs.pilot_operational_status import load_current_operational_status

    _require(
        isinstance(expected_payload, Mapping),
        "operational release digest or independent scope mismatch",
    )
    config = _load_active_pinned_build_config(now)
    initial_status = load_current_operational_status(
        expected_release_sha256=expected_digest,
        expected_attempt_id=str(expected_payload.get("attempt_id", "")),
    )
    status = _facade_attr(
        "_pilot_issuer_status_from_operational_status",
        _pilot_issuer_status_from_operational_status,
    )(initial_status)
    initial_snapshot = PilotTrustSnapshot(
        config.trust_store, {status.issuer_ref: status}, config.parsed.config_sha256
    )
    sig_verifier = _facade_attr(
        "_verify_operational_release_signature", _verify_operational_release_signature
    )
    payload, digest = sig_verifier(
        envelope_bytes,
        expected_digest=expected_digest,
        trust_snapshot=initial_snapshot,
        now=now,
        expected_payload=expected_payload,
    )
    _verify_release_matches_pinned_config(payload, config)
    refresher = _make_pinned_status_refresher(config, digest, payload["attempt_id"])
    return VerifiedPilotOperationalRelease(
        payload["release_id"],
        digest,
        envelope_bytes,
        payload,
        initial_snapshot,
        refresher,
        False,
        status,
        config.parsed.config_sha256,
        _seal=_VERIFIED_OPERATIONAL_RELEASE_SEAL,
    )


def _anchors_match_payload(
    payload: Mapping[str, Any],
    fresh: PilotTrustSnapshot,
    release: VerifiedPilotOperationalRelease,
) -> bool:
    issuer_ref = payload["issuer_ref"]
    current_anchor = fresh.trust_store.anchors.get(issuer_ref)
    original_anchor = release.trust_snapshot.trust_store.anchors.get(issuer_ref)
    if current_anchor is None or original_anchor is None:
        return False
    expected_fp = payload["issuer_fingerprint"]
    return current_anchor.fingerprint == original_anchor.fingerprint == expected_fp


def _is_active_revalidated_issuer(
    status: Any,
    payload: Mapping[str, Any],
    fresh: PilotTrustSnapshot,
    release: VerifiedPilotOperationalRelease,
) -> bool:
    if not isinstance(status, IssuerStatus) or status.status != "ACTIVE":
        return False
    if status.issuer_ref != payload["issuer_ref"]:
        return False
    if status.fingerprint != payload["issuer_fingerprint"]:
        return False
    return _anchors_match_payload(payload, fresh, release)


def _is_sequenced_issuer_status(candidate: Any) -> bool:
    if not isinstance(candidate, IssuerStatus):
        return False
    return type(candidate.sequence) is int and candidate.sequence >= 1


def _prior_release_status(
    release: VerifiedPilotOperationalRelease, issuer_ref: str
) -> Any:
    if isinstance(release.current_status, IssuerStatus):
        return release.current_status
    return release.trust_snapshot.issuer_status.get(issuer_ref)


def _has_valid_status_sequence_and_digest(status: IssuerStatus) -> bool:
    if type(status.sequence) is not int or status.sequence < 1:
        return False
    return _is_sha256_hex(status.authenticated_sha256)


def _status_binds_release_and_attempt(status: IssuerStatus, release: VerifiedPilotOperationalRelease) -> bool:
    if status.config_sha256 != release.trust_config_sha256:
        return False
    if status.release_sha256 != release.digest:
        return False
    return status.attempt_id == release.payload["attempt_id"]


def _has_valid_production_status_fields(
    status: IssuerStatus,
    prior_status: Any,
    release: VerifiedPilotOperationalRelease,
    now: str | datetime,
) -> bool:
    if not _has_valid_status_sequence_and_digest(status):
        return False
    if not _status_binds_release_and_attempt(status, release):
        return False
    if status.expires_at is None or _parse_time_hook(status.expires_at) <= _parse_time_hook(now):
        return False
    initial_status = release.trust_snapshot.issuer_status.get(release.payload["issuer_ref"])
    return _is_sequenced_issuer_status(initial_status) and _is_sequenced_issuer_status(prior_status)


def _validate_revalidated_status_binding(
    status: IssuerStatus,
    prior_status: Any,
    fresh: PilotTrustSnapshot,
    release: VerifiedPilotOperationalRelease,
) -> None:
    if release.test_only:
        same_ref = not isinstance(prior_status, IssuerStatus) or prior_status.status_ref == status.status_ref
        _require(same_ref, "test-only issuer status reference changed", PilotAuthorityUnavailable)
        return
    _require(
        fresh.config_sha256 == release.trust_config_sha256,
        "operational trust config changed during revalidation",
        PilotAuthorityUnavailable,
    )
    _require(
        status.sequence >= prior_status.sequence,
        "operational issuer status sequence rollback",
        PilotAuthorityUnavailable,
    )
    same_seq_ok = (
        status.sequence != prior_status.sequence
        or status.authenticated_sha256 == prior_status.authenticated_sha256
    )
    _require(same_seq_ok, "operational issuer status same-sequence contradiction", PilotAuthorityUnavailable)


def _invoke_status_revalidator(
    release: VerifiedPilotOperationalRelease, now: str | datetime
) -> Any:
    if isinstance(release.status_revalidator, _PinnedStatusRefresher):
        return release.status_revalidator(now)
    return release.status_revalidator()


def revalidate_pilot_operational_release(
    release: VerifiedPilotOperationalRelease, *, now: str | datetime
) -> VerifiedPilotOperationalRelease:
    """Revalidate expiry, revocation/status and immutable release identity at each use."""
    _require(type(release) is VerifiedPilotOperationalRelease, "verified operational release required")
    fresh = _invoke_status_revalidator(release, now)
    _require(
        isinstance(fresh, PilotTrustSnapshot),
        "current operational issuer status is unavailable",
        PilotAuthorityUnavailable,
    )
    payload = _deep_thaw(release.payload)
    status = fresh.issuer_status.get(payload["issuer_ref"])
    prior_status = _prior_release_status(release, payload["issuer_ref"])
    _require(
        _is_active_revalidated_issuer(status, payload, fresh, release),
        "operational issuer status is no longer active",
        PilotAuthorityUnavailable,
    )
    _require(
        _parse_time_hook(status.checked_at) <= _parse_time_hook(now),
        "operational issuer status is no longer active",
        PilotAuthorityUnavailable,
    )
    if not release.test_only:
        _require(
            _has_valid_production_status_fields(status, prior_status, release, now),
            "operational issuer status binding is invalid",
            PilotAuthorityUnavailable,
        )
    _validate_revalidated_status_binding(status, prior_status, fresh, release)
    sig_verifier = _facade_attr(
        "_verify_operational_release_signature", _verify_operational_release_signature
    )
    fresh_payload, digest = sig_verifier(
        release.envelope_bytes,
        expected_digest=release.digest,
        trust_snapshot=release.trust_snapshot,
        now=now,
        expected_payload=payload,
    )
    return VerifiedPilotOperationalRelease(
        release.release_id,
        digest,
        release.envelope_bytes,
        fresh_payload,
        release.trust_snapshot,
        release.status_revalidator,
        release.test_only,
        status,
        release.trust_config_sha256,
        _seal=_VERIFIED_OPERATIONAL_RELEASE_SEAL,
    )


def revalidate_operational_release_status(release: object) -> VerifiedPilotOperationalRelease:
    """Exact scope callback: return a fresh sealed proof after current status checks."""
    revalidator = _facade_attr("revalidate_pilot_operational_release", revalidate_pilot_operational_release)
    return revalidator(release, now=datetime.now().astimezone())  # type: ignore[arg-type]


def _build_release_projection(
    proof: VerifiedPilotOperationalRelease, payload: Mapping[str, Any]
) -> dict[str, Any]:
    projection = {key: payload[key] for key in _PROJECTION_PASSTHROUGH_FIELDS}
    projection.update({
        "release_sha256": proof.digest,
        "issuer_id": payload["issuer_ref"],
        "issuer_status": "ACTIVE_VERIFIED",
        "revoked": False,
        "consumed": False,
        "test_only": proof.test_only,
    })
    return projection


def verify_operational_release_snapshot(proof: object) -> Mapping[str, Any]:
    """Return an immutable current-claims projection only from a signed proof object."""
    _require(type(proof) is VerifiedPilotOperationalRelease, "verified operational release proof required")
    _require(proof._seal is _VERIFIED_OPERATIONAL_RELEASE_SEAL, "verified operational release proof required")
    revalidator = _facade_attr("revalidate_pilot_operational_release", revalidate_pilot_operational_release)
    refreshed = revalidator(proof, now=datetime.now().astimezone())
    payload = _deep_thaw(refreshed.payload)
    status = refreshed.current_status or refreshed.trust_snapshot.issuer_status.get(payload["issuer_ref"])
    _require(
        isinstance(status, IssuerStatus),
        "operational release issuer status is not active",
        PilotAuthorityUnavailable,
    )
    _require(
        status.status == "ACTIVE",
        "operational release issuer status is not active",
        PilotAuthorityUnavailable,
    )
    projection = _build_release_projection(refreshed, payload)
    _require(
        set(projection) == _OPERATIONAL_RELEASE_STATUS_PROJECTION_FIELDS,
        "operational release proof projection is incomplete",
    )
    return MappingProxyType(_deep_freeze(projection))


def consume_operational_reservation(proof: object, *, reservation_dir: str) -> bool:
    """Consume the proof's exact durable run reservation once; failures are not refunded."""
    _require(type(proof) is VerifiedPilotOperationalRelease, "verified operational release proof required")
    snapshot_fn = _facade_attr("verify_operational_release_snapshot", verify_operational_release_snapshot)
    projection = snapshot_fn(proof)
    from vip_fvs.pilot_execution import PilotAttemptError, consume_operational_reservation as consume

    try:
        return consume(projection, reservation_dir=reservation_dir)
    except PilotAttemptError as exc:
        raise PilotAuthorityError(str(exc)) from exc


for _exported_fn in (
    _operational_release_status_snapshot, _pilot_issuer_status_from_operational_status,
    _validate_operational_release_payload, _verify_operational_release_signature,
    consume_operational_reservation, revalidate_operational_release_status,
    revalidate_pilot_operational_release, verify_operational_release_snapshot,
    verify_pilot_operational_release, verify_pinned_pilot_operational_release,
):
    _exported_fn.__module__ = _FACADE_MODULE
