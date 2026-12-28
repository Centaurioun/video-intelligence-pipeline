from __future__ import annotations

import hashlib

from gate0.canonical_json import canonical_bytes
from vip_fvs.pilot_authority import IssuerStatus, PILOT_PHASE_SIGNATURE_DOMAIN, PilotTrustSnapshot
from vip_fvs.source_authority.contracts import TrustAnchor, fingerprint_public_key
from vip_fvs.source_authority.signature_check import TrustStore


_KEY = b"r231-pilot-index-test-key"
_NOW = "2026-12-10T12:00:00Z"


class _AcceptSignature:
    def verify(self, public_key, message, signature):
        assert public_key == _KEY
        assert message.startswith(PILOT_PHASE_SIGNATURE_DOMAIN)
        assert signature == b"r231-signature"
        return True


def _sign(payload):
    fingerprint = fingerprint_public_key(_KEY)
    envelope = canonical_bytes({"algorithm": "ECDSA_P256_SHA256", "payload": payload,
                                "signature": "cjIzMS1zaWduYXR1cmU="})
    trust = PilotTrustSnapshot(
        TrustStore({"r231-test": TrustAnchor("r231-test", fingerprint, _KEY)}, _AcceptSignature()),
        {"r231-test": IssuerStatus("r231-test", fingerprint, "r231-status", "ACTIVE", _NOW)},
    )
    return envelope, trust
