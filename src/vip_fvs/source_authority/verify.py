"""Public, fail-closed orchestration for pure source-authority grant verification."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .contracts import ExpectedGrantScope, GrantPayload
from .signature_check import (
    SignatureVerifier,
    TrustStore,
    resolve_anchor,
    verify_signature,
)
from .verification_policy import (
    VerificationDenied,
    parse_grant,
    validate_expected_scope,
    validate_expiry,
)


class VerificationUnavailable(RuntimeError):
    """No production signature verifier has been configured."""


@dataclass(frozen=True)
class VerifiedGrant:
    payload: GrantPayload
    signature_verified: bool
    authority_status: str = "UNAUTHENTICATED_TEST_OR_INJECTED_VERIFIER"
    revocation_checked: bool = False


def verify_grant(
    envelope_bytes: bytes,
    trust_store: TrustStore,
    now: str | datetime,
    expected_scope: ExpectedGrantScope,
) -> VerifiedGrant:
    """Verify a grant using an explicit trust snapshot without accessing sources or network."""
    verifier = trust_store.verifier
    if verifier is None:
        raise VerificationUnavailable("production signature verification is unavailable")
    envelope = parse_grant(envelope_bytes)
    payload = envelope.payload
    validate_expected_scope(payload, expected_scope)
    validate_expiry(payload, now)
    anchor = resolve_anchor(payload, trust_store)
    verify_signature(verifier, anchor, payload, envelope.signature)
    return VerifiedGrant(payload=payload, signature_verified=True)
