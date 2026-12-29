from __future__ import annotations

import hashlib

import pytest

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


def test_authority_requires_canonical_nonempty_signature_encoding():
    from vip_fvs._pilot_authority_common import PilotAuthorityError, _decode_signature_bytes

    assert _decode_signature_bytes("YQ==") == b"a"
    for bad in ("", "YR==", b"YQ=="):
        with pytest.raises(PilotAuthorityError):
            _decode_signature_bytes(bad)


def test_release_revalidation_uses_most_recent_status_as_sequence_floor():
    from types import SimpleNamespace
    from vip_fvs import _pilot_authority_release as authority

    def status(sequence, digest):
        return authority.IssuerStatus("issuer", "fingerprint", "ref", "ACTIVE", "now", sequence, digest)

    initial = status(1, "a" * 64)
    current = status(3, "b" * 64)
    snapshot = SimpleNamespace(issuer_status={"issuer": initial}, config_sha256="c" * 64)
    release = SimpleNamespace(
        current_status=current, trust_snapshot=snapshot, test_only=False,
        trust_config_sha256=snapshot.config_sha256,
    )
    prior = authority._prior_release_status(release, "issuer")
    assert prior is current
    check = authority._validate_revalidated_status_binding
    check(current, prior, snapshot, release)
    check(status(4, "d" * 64), prior, snapshot, release)
    with pytest.raises(authority.PilotAuthorityUnavailable, match="rollback"):
        check(status(2, "a" * 64), prior, snapshot, release)
    with pytest.raises(authority.PilotAuthorityUnavailable, match="contradiction"):
        check(status(3, "d" * 64), prior, snapshot, release)
