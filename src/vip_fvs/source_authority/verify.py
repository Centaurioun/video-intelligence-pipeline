"""Pure grant verification boundary. Revocation is deliberately not implemented."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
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
        if value.tzinfo is None or value.utcoffset() is None:
            raise VerificationDenied("invalid use time: timezone required")
        return value.astimezone(__import__("datetime").timezone.utc).replace(tzinfo=None)
    try:
        if not isinstance(value, str) or len(value) != 20 or not value.endswith("Z"):
            raise ValueError
        parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        if parsed.strftime("%Y-%m-%dT%H:%M:%SZ") != value:
            raise ValueError
        return parsed
    except ValueError as exc:
        raise VerificationDenied("invalid use time: expected canonical UTC seconds") from exc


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
    try:
        envelope = parse_envelope(envelope_bytes)
    except GrantContractError as exc:
        raise VerificationDenied(f"invalid grant: {exc}") from exc
    payload = envelope.payload
    if payload.signature_domain != "vip-source-authority/grant/v1":
        raise VerificationDenied("signature domain mismatch")
    if payload.purpose != expected_scope.purpose or payload.operations != expected_scope.operations or payload.artifact_types != expected_scope.artifact_types or payload.retention_scope != expected_scope.retention_scope:
        raise VerificationDenied("purpose or permission scope mismatch")
    if payload.scope != expected_scope.scope:
        raise VerificationDenied("grant scope mismatch")
    use_time = _parse_time(now)
    issued = _parse_time(payload.issued_at)
    expires = _parse_time(payload.expires_at)
    if use_time < issued:
        raise VerificationDenied("grant is not yet valid")
    if use_time >= expires:
        raise VerificationDenied("grant expired")
    anchor = trust_store.get(payload.issuer_ref)
    if anchor is None:
        raise VerificationDenied("unknown issuer")
    if anchor.issuer_ref != payload.issuer_ref:
        raise VerificationDenied("issuer reference mismatch")
    actual_fingerprint = fingerprint_public_key(anchor.public_key)
    if anchor.fingerprint != actual_fingerprint or payload.issuer_fingerprint != actual_fingerprint:
        raise VerificationDenied("issuer fingerprint mismatch")
    try:
        valid = verifier.verify(anchor.public_key, payload.to_signing_bytes(), envelope.signature)
    except Exception as exc:
        raise VerificationDenied("signature verification failed") from exc
    if valid is not True:
        raise VerificationDenied("signature verification failed")
    return VerifiedGrant(payload=payload, signature_verified=True)
