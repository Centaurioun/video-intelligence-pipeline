"""Explicit trust snapshot and signature-check boundary for source-authority grants."""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping, Protocol

from .contracts import GrantPayload, TrustAnchor, fingerprint_public_key
from .verification_policy import VerificationDenied


class SignatureVerifier(Protocol):
    def verify(self, public_key: bytes, message: bytes, signature: bytes) -> bool: ...


@dataclass(frozen=True)
class TrustStore:
    anchors: Mapping[str, TrustAnchor]
    verifier: SignatureVerifier | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "anchors", MappingProxyType(dict(self.anchors)))


def resolve_anchor(payload: GrantPayload, trust_store: TrustStore) -> TrustAnchor:
    anchor = trust_store.anchors.get(payload.issuer_ref)
    if anchor is None:
        raise VerificationDenied("unknown issuer")
    if anchor.issuer_ref != payload.issuer_ref:
        raise VerificationDenied("issuer reference mismatch")
    actual = fingerprint_public_key(anchor.public_key)
    if anchor.fingerprint != actual or payload.issuer_fingerprint != actual:
        raise VerificationDenied("issuer fingerprint mismatch")
    return anchor


def verify_signature(verifier: SignatureVerifier, anchor: TrustAnchor, payload: GrantPayload, signature: bytes) -> None:
    try:
        valid = verifier.verify(anchor.public_key, payload.to_signing_bytes(), signature)
    except Exception as exc:
        raise VerificationDenied("signature verification failed") from exc
    if valid is not True:
        raise VerificationDenied("signature verification failed")
