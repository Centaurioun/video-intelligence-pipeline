import base64
import hashlib
import json
import os
import stat

import pytest

from gate0.canonical_json import canonical_bytes


ISSUER = "vip07-independent-issuer"
CONFIG = "a" * 64
RELEASE = "b" * 64
ATTEMPT = "attempt-001"
NOW = "2026-12-10T12:00:00Z"


def _key():
    return b"\x04" + bytes(range(1, 65))


def _fingerprint():
    from vip_fvs.source_authority.contracts import fingerprint_public_key

    return fingerprint_public_key(_key())


def _payload(sequence=1, status="ACTIVE", expires_at="2026-12-10T12:10:00Z"):
    return {
        "schema_id": "vip_fvs.operational_status.v1",
        "issuer_ref": ISSUER,
        "fingerprint": _fingerprint(),
        "config_sha256": CONFIG,
        "release_sha256": RELEASE,
        "status_ref": f"status-{sequence}",
        "attempt_id": ATTEMPT,
        "sequence": sequence,
        "status": status,
        "checked_at": "2026-12-10T11:59:00Z",
        "issued_at": "2026-12-10T11:59:00Z",
        "expires_at": expires_at,
    }


class _AcceptTestSignature:
    def verify(self, public_key, message, signature):
        assert message.startswith(b"VIP-FVS-PILOT-OPERATIONAL-STATUS/v1\x00")
        assert signature == b"test-status-signature"
        return True


def _trust():
    from vip_fvs.source_authority.contracts import TrustAnchor, fingerprint_public_key
    from vip_fvs.source_authority.signature_check import TrustStore

    key = _key()
    return TrustStore({ISSUER: TrustAnchor(ISSUER, fingerprint_public_key(key), key)}, _AcceptTestSignature())


def _envelope(payload=None):
    content = payload or _payload()
    return canonical_bytes({
        "algorithm": "ECDSA_P256_SHA256",
        "payload": content,
        "signature": base64.b64encode(b"test-status-signature").decode("ascii"),
    })


def test_signed_test_status_is_immutable_and_explicitly_nonqualifying():
    from vip_fvs.pilot_operational_status import verify_test_operational_status

    status = verify_test_operational_status(_envelope(), trust_store=_trust(), now_utc=NOW)
    assert status.sequence == 1
    assert status.status == "ACTIVE"
    assert status.test_only is True
    with pytest.raises((AttributeError, TypeError)):
        status.status = "REVOKED"


@pytest.mark.parametrize("mutate", [
    lambda payload: payload.update(extra="field"),
    lambda payload: payload.update(issuer_ref="attacker"),
    lambda payload: payload.update(config_sha256="0" * 64),
    lambda payload: payload.update(release_sha256="0" * 64),
    lambda payload: payload.update(attempt_id="other-attempt"),
    lambda payload: payload.update(sequence=0),
    lambda payload: payload.update(status="UNKNOWN"),
    lambda payload: payload.update(expires_at="2026-12-10T12:20:00Z"),
])
def test_status_verifier_rejects_malformed_or_mismatched_claims(mutate):
    from vip_fvs.pilot_operational_status import verify_test_operational_status

    payload = _payload()
    mutate(payload)
    with pytest.raises(ValueError):
        verify_test_operational_status(_envelope(payload), trust_store=_trust(), now_utc=NOW,
                                       expected_config_sha256=CONFIG,
                                       expected_release_sha256=RELEASE,
                                       expected_attempt_id=ATTEMPT)


def test_status_signature_is_bound_to_canonical_payload():
    from vip_fvs.pilot_operational_status import verify_test_operational_status

    envelope = json.dumps({"algorithm": "ECDSA_P256_SHA256", "payload": _payload(),
                           "signature": base64.b64encode(b"test-status-signature").decode()},
                          indent=2).encode()
    with pytest.raises(ValueError, match="canonical"):
        verify_test_operational_status(envelope, trust_store=_trust(), now_utc=NOW)


def test_status_freshness_future_skew_and_max_window_are_enforced():
    from vip_fvs.pilot_operational_status import verify_test_operational_status

    future = _payload()
    future["checked_at"] = "2026-12-10T12:02:00Z"
    future["issued_at"] = "2026-12-10T12:02:00Z"
    with pytest.raises(ValueError, match="future"):
        verify_test_operational_status(_envelope(future), trust_store=_trust(), now_utc=NOW)
    stale = _payload()
    stale["checked_at"] = "2026-12-10T11:54:59Z"
    stale["issued_at"] = "2026-12-10T11:54:59Z"
    stale["expires_at"] = "2026-12-10T12:09:59Z"
    with pytest.raises(ValueError, match="fresh"):
        verify_test_operational_status(_envelope(stale), trust_store=_trust(), now_utc=NOW)
    too_long = _payload(expires_at="2026-12-10T12:15:01Z")
    with pytest.raises(ValueError, match="validity"):
        verify_test_operational_status(_envelope(too_long), trust_store=_trust(), now_utc=NOW)


def test_initial_status_commitment_is_immutable_across_refresh():
    from vip_fvs.pilot_operational_status import status_snapshot_sha256

    initial = _payload(sequence=1)
    current = _payload(sequence=2)
    committed = status_snapshot_sha256(initial)
    assert status_snapshot_sha256(current) != committed
    release = {"status_snapshot_sha256": committed}
    refreshed = {**release, "current_status_snapshot_sha256": status_snapshot_sha256(current)}
    assert refreshed["status_snapshot_sha256"] == committed


def test_initial_status_digest_preserves_r240_projection_exactly():
    from vip_fvs.pilot_authority import IssuerStatus, PilotTrustSnapshot, _operational_release_status_snapshot
    from vip_fvs.pilot_operational_status import status_snapshot_sha256

    payload = _payload()
    status = IssuerStatus(ISSUER, payload["fingerprint"], payload["status_ref"],
                          payload["status"], payload["checked_at"])
    frozen_r240 = _operational_release_status_snapshot(
        {"issuer_ref": ISSUER, "issuer_fingerprint": payload["fingerprint"],
         "status_ref": payload["status_ref"]},
        PilotTrustSnapshot(_trust(), {ISSUER: status}),
    )
    assert status_snapshot_sha256(payload) == hashlib.sha256(canonical_bytes(frozen_r240)).hexdigest()


def test_equal_sequence_requires_identical_authenticated_content():
    from vip_fvs.pilot_operational_status import check_status_progress

    first = _payload(sequence=4)
    same = dict(first)
    changed = {**first, "status": "REVOKED"}
    assert check_status_progress(first, same) == hashlib.sha256(canonical_bytes(first)).hexdigest()
    with pytest.raises(ValueError, match="same-sequence"):
        check_status_progress(first, changed)


def test_lower_status_sequence_refuses_rollback():
    from vip_fvs.pilot_operational_status import check_status_progress

    with pytest.raises(ValueError, match="rollback"):
        check_status_progress(_payload(sequence=4), _payload(sequence=3))


def test_high_water_state_persists_and_never_lowers_or_rewrites_equal_sequence(tmp_path):
    from vip_fvs.pilot_operational_status import StatusHighWaterStore

    store = StatusHighWaterStore(tmp_path / "state")
    first = _payload(sequence=2)
    digest = hashlib.sha256(canonical_bytes(first)).hexdigest()
    assert store.advance(ISSUER, 2, digest) == (2, digest)
    assert StatusHighWaterStore(tmp_path / "state").read(ISSUER) == (2, digest)
    assert StatusHighWaterStore(tmp_path / "state").advance(ISSUER, 2, digest) == (2, digest)
    with pytest.raises(ValueError, match="same-sequence"):
        store.advance(ISSUER, 2, "c" * 64)
    with pytest.raises(ValueError, match="rollback"):
        store.advance(ISSUER, 1, "d" * 64)
    path = next((tmp_path / "state").glob("*.json"))
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE((tmp_path / "state").stat().st_mode) == 0o700


def test_high_water_refuses_symlinked_state_file(tmp_path):
    from vip_fvs.pilot_operational_status import StatusHighWaterStore

    state_dir = tmp_path / "state"
    state_dir.mkdir(mode=0o700)
    target = tmp_path / "other.json"
    target.write_text("{}")
    state_file = state_dir / (hashlib.sha256(ISSUER.encode()).hexdigest() + ".json")
    state_file.symlink_to(target)
    with pytest.raises(ValueError, match="symlink"):
        StatusHighWaterStore(state_dir).advance(ISSUER, 1, "e" * 64)
