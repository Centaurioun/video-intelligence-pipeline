"""Pure grant verification boundary. Revocation is deliberately not implemented."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Mapping, Protocol

from .contracts import (
    ExpectedGrantScope, GrantContractError, GrantPayload, TrustAnchor,
    fingerprint_public_key, parse_envelope,
)


class VerificationDenied(ValueError):
    """Grant failed structural, scope, time, trust, or signature checks."""


class VerificationUnavailable(RuntimeError):
    """No production signature verifier has been configured."""


class SignatureVerifier(Protocol):
    def verify(self, public_key: bytes, message: bytes, signature: bytes) -> bool: ...


@dataclass(frozen=True)
class VerifiedGrant:
    payload: GrantPayload
    signature_verified: bool
    authority_status: str = "UNAUTHENTICATED_TEST_OR_INJECTED_VERIFIER"
    revocation_checked: bool = False


def _parse_time(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        return _parse_datetime(value)
    return _parse_timestamp(value)


def _parse_datetime(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise VerificationDenied("invalid use time: timezone required")
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def _parse_timestamp(value: str) -> datetime:
    try:
        if not isinstance(value, str) or len(value) != 20 or not value.endswith("Z"):
            raise ValueError
        parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        if parsed.strftime("%Y-%m-%dT%H:%M:%SZ") != value:
            raise ValueError
        return parsed
    except (TypeError, ValueError) as exc:
        raise VerificationDenied("invalid use time: expected canonical UTC seconds") from exc


def _validate_expected_scope(payload: GrantPayload, expected: ExpectedGrantScope) -> None:
    exact_match = (
        payload.purpose == expected.purpose
        and payload.operations == expected.operations
        and payload.artifact_types == expected.artifact_types
        and payload.retention_scope == expected.retention_scope
    )
    if not exact_match:
        raise VerificationDenied("purpose or permission scope mismatch")
    if payload.scope != expected.scope:
        raise VerificationDenied("grant scope mismatch")


def _validate_expiry(payload: GrantPayload, now: str | datetime) -> None:
    use_time = _parse_time(now)
    if use_time < _parse_time(payload.issued_at):
        raise VerificationDenied("grant is not yet valid")
    if use_time >= _parse_time(payload.expires_at):
        raise VerificationDenied("grant expired")


def _resolve_anchor(payload: GrantPayload, trust_store: Mapping[str, TrustAnchor]) -> TrustAnchor:
    anchor = trust_store.get(payload.issuer_ref)
    if anchor is None:
        raise VerificationDenied("unknown issuer")
    if anchor.issuer_ref != payload.issuer_ref:
        raise VerificationDenied("issuer reference mismatch")
    actual = fingerprint_public_key(anchor.public_key)
    if anchor.fingerprint != actual or payload.issuer_fingerprint != actual:
        raise VerificationDenied("issuer fingerprint mismatch")
    return anchor


def _parse_grant(envelope_bytes: bytes):
    try:
        return parse_envelope(envelope_bytes)
    except GrantContractError as exc:
        raise VerificationDenied(f"invalid grant: {exc}") from exc


def _verify_signature(verifier: SignatureVerifier, anchor: TrustAnchor, payload: GrantPayload, signature: bytes) -> None:
    try:
        valid = verifier.verify(anchor.public_key, payload.to_signing_bytes(), signature)
    except Exception as exc:
        raise VerificationDenied("signature verification failed") from exc
    if valid is not True:
        raise VerificationDenied("signature verification failed")


def verify_grant(
    envelope_bytes: bytes,
    trust_store: Mapping[str, TrustAnchor],
    now: str | datetime,
    expected_scope: ExpectedGrantScope,
    *,
    verifier: SignatureVerifier | None = None,
) -> VerifiedGrant:
    """Verify bytes against an explicit trust snapshot; does not access sources or network."""
    if verifier is None:
        raise VerificationUnavailable("production signature verification is unavailable")
    envelope = _parse_grant(envelope_bytes)
    payload = envelope.payload
    _validate_expected_scope(payload, expected_scope)
    _validate_expiry(payload, now)
    anchor = _resolve_anchor(payload, trust_store)
    _verify_signature(verifier, anchor, payload, envelope.signature)
    return VerifiedGrant(payload=payload, signature_verified=True)
