from __future__ import annotations

import base64
from datetime import datetime, timezone
import hashlib
import inspect
import json
import multiprocessing
from pathlib import Path

import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs.source_authority.contracts import (
    ALGORITHM, ExpectedGrantScope, GrantEnvelope, GrantPayload, OrdinaryV2BuildScope,
    OrdinaryV2SourceRightsScope, fingerprint_public_key,
)


NOW = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
PUBLIC_KEY = b"\x04" + b"k" * 64
FINGERPRINT = fingerprint_public_key(PUBLIC_KEY)


class _TestVerifier:
    def verify(self, public_key, message, signature):
        return signature == b"test-signature"


def _trust(purpose: str, monkeypatch):
    import vip_fvs.local_v2_authority as authority
    from vip_fvs.local_v2_authority import load_local_v2_trust_snapshot

    config = {
        "schema_id": "vip_fvs.local_v2_trust_config.v1", "config_id": f"test-{purpose}",
        "issuer_ref": "local-owner-1", "algorithm": "ECDSA_P256_SHA256",
        "public_key_x963": base64.b64encode(PUBLIC_KEY).decode("ascii"), "fingerprint_sha256": FINGERPRINT,
        "provenance_ref": "test-fixture", "classification": "TEST_ONLY", "permitted_purposes": [purpose],
        "helper_path": "/test/SourceAuthorityHelper", "helper_bundle_identifier": "org.example.SourceAuthorityHelper",
        "helper_team_identifier": "ABCDE12345", "effective_at": "2026-12-11T00:00:00Z",
        "expires_at": "2026-12-31T13:00:00Z",
    }
    status = {
        "schema_id": "vip_fvs.local_v2_trust_status.v1", "issuer_ref": "local-owner-1",
        "fingerprint_sha256": FINGERPRINT, "status": "ACTIVE", "checked_at": "2026-12-11T11:00:00Z",
        "valid_until": "2026-12-31T12:30:00Z", "sequence": 1, "revoked_grant_ids": [],
    }
    config_raw, status_raw = canonical_bytes(config), canonical_bytes(status)
    monkeypatch.setattr(authority, "_build_signature_verifier", lambda _runtime: _TestVerifier())
    return load_local_v2_trust_snapshot(
        config_raw, status_raw, expected_config_sha256=hashlib.sha256(config_raw).hexdigest(),
        expected_status_sha256=hashlib.sha256(status_raw).hexdigest(), expected_issuer_ref="local-owner-1",
        expected_fingerprint=FINGERPRINT, expected_purpose=purpose, now_utc=NOW,
    )


def _trust_bytes(purpose: str) -> tuple[bytes, bytes]:
    config = {
        "schema_id": "vip_fvs.local_v2_trust_config.v1", "config_id": f"test-{purpose}",
        "issuer_ref": "local-owner-1", "algorithm": "ECDSA_P256_SHA256",
        "public_key_x963": base64.b64encode(PUBLIC_KEY).decode("ascii"), "fingerprint_sha256": FINGERPRINT,
        "provenance_ref": "test-fixture", "classification": "TEST_ONLY", "permitted_purposes": [purpose],
        "helper_path": "/test/SourceAuthorityHelper", "helper_bundle_identifier": "org.example.SourceAuthorityHelper",
        "helper_team_identifier": "ABCDE12345", "effective_at": "2026-12-11T00:00:00Z",
        "expires_at": "2026-12-31T13:00:00Z",
    }
    status = {
        "schema_id": "vip_fvs.local_v2_trust_status.v1", "issuer_ref": "local-owner-1",
        "fingerprint_sha256": FINGERPRINT, "status": "ACTIVE", "checked_at": "2026-12-11T11:00:00Z",
        "valid_until": "2026-12-31T12:30:00Z", "sequence": 1, "revoked_grant_ids": [],
    }
    return canonical_bytes(config), canonical_bytes(status)


def _source_rights(monkeypatch, *, source_id="source-1", source_revision="rev-1", source_sha256="2" * 64,
                   trust=None):
    from vip_fvs.ordinary_v2_admission import verify_ordinary_v2_source_rights

    scope = OrdinaryV2SourceRightsScope(
        owner_manifest_sha256="1" * 64, source_id=source_id, source_revision=source_revision,
        source_sha256=source_sha256, authorization_ref="rights-1", permitted_operations=("READ_FOR_INDEX",),
    )
    payload = GrantPayload(
        schema_version="vip_fvs.source_authority.grant.v1", signature_domain="vip-source-authority/grant/v1",
        grant_id="rights-grant-1", issuer_ref="local-owner-1", issuer_fingerprint=FINGERPRINT,
        issued_at="2026-12-11T11:00:00Z", expires_at="2026-12-31T12:20:00Z",
        purpose="ORDINARY_V2_SOURCE_RIGHTS", operations=("ORDINARY_V2_SOURCE_RIGHTS",),
        artifact_types=("ordinary_v2_source_rights",), boundary="LOCAL_ONLY", retention_scope="LOCAL_INDEX_ONLY", scope=scope,
    )
    raw = GrantEnvelope(ALGORITHM, payload, b"test-signature").to_bytes()
    trust = trust or _trust("ORDINARY_V2_SOURCE_RIGHTS", monkeypatch)
    verified = verify_ordinary_v2_source_rights(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(), expected_trust_config_sha256=trust.config_sha256,
        expected_status_sha256=trust.status_sha256,
        expected_scope=ExpectedGrantScope("ORDINARY_V2_SOURCE_RIGHTS", ("ORDINARY_V2_SOURCE_RIGHTS",),
                                          ("ordinary_v2_source_rights",), "LOCAL_INDEX_ONLY", scope),
        trust=trust, now_utc=NOW,
    )
    return verified


def test_source_rights_status_expiry_is_rechecked_during_build(monkeypatch):
    from vip_fvs.local_v2_authority import load_local_v2_trust_snapshot
    from vip_fvs.ordinary_v2_build_authority import (
        OrdinaryV2BuildAuthorityDenied, _revalidate_ordinary_v2_source_rights,
    )

    import vip_fvs.local_v2_authority as authority
    monkeypatch.setattr(authority, "_build_signature_verifier", lambda _runtime: _TestVerifier())
    config_raw, status_raw = _trust_bytes("ORDINARY_V2_SOURCE_RIGHTS")
    status = json.loads(status_raw)
    status["valid_until"] = "2026-12-11T12:10:00Z"
    status_raw = canonical_bytes(status)
    trust = load_local_v2_trust_snapshot(
        config_raw, status_raw, expected_config_sha256=hashlib.sha256(config_raw).hexdigest(),
        expected_status_sha256=hashlib.sha256(status_raw).hexdigest(), expected_issuer_ref="local-owner-1",
        expected_fingerprint=FINGERPRINT, expected_purpose="ORDINARY_V2_SOURCE_RIGHTS", now_utc=NOW,
    )
    rights = _source_rights(monkeypatch, trust=trust)
    _revalidate_ordinary_v2_source_rights(rights, now_utc=NOW)
    with pytest.raises(OrdinaryV2BuildAuthorityDenied, match="expired or revoked"):
        _revalidate_ordinary_v2_source_rights(
            rights, now_utc=datetime(2026, 12, 11, 12, 11, tzinfo=timezone.utc),
        )


def _reserve_process(args, result_queue):
    config_raw, status_raw, rights_raw, build_raw, scope_values, root = args
    import vip_fvs.local_v2_authority as authority
    from vip_fvs.local_v2_authority import load_local_v2_trust_snapshot
    from vip_fvs.ordinary_v2_admission import verify_ordinary_v2_source_rights
    from vip_fvs.ordinary_v2_build_authority import (
        _reserve_ordinary_v2_build_for_test, verify_ordinary_v2_build_release,
    )
    from vip_fvs.source_authority.contracts import ExpectedGrantScope, OrdinaryV2BuildScope

    try:
        authority._build_signature_verifier = lambda _runtime: _TestVerifier()
        now = NOW
        trust = load_local_v2_trust_snapshot(
            config_raw, status_raw, expected_config_sha256=hashlib.sha256(config_raw).hexdigest(),
            expected_status_sha256=hashlib.sha256(status_raw).hexdigest(), expected_issuer_ref="local-owner-1",
            expected_fingerprint=FINGERPRINT, expected_purpose="ORDINARY_V2_BUILD", now_utc=now,
        )
        rights_trust = load_local_v2_trust_snapshot(
            *_trust_bytes("ORDINARY_V2_SOURCE_RIGHTS"),
            expected_config_sha256=hashlib.sha256(_trust_bytes("ORDINARY_V2_SOURCE_RIGHTS")[0]).hexdigest(),
            expected_status_sha256=hashlib.sha256(_trust_bytes("ORDINARY_V2_SOURCE_RIGHTS")[1]).hexdigest(),
            expected_issuer_ref="local-owner-1", expected_fingerprint=FINGERPRINT,
            expected_purpose="ORDINARY_V2_SOURCE_RIGHTS", now_utc=now,
        )
        from vip_fvs.source_authority.contracts import OrdinaryV2SourceRightsScope
        from vip_fvs.source_authority.contracts import parse_envelope
        rights_scope = parse_envelope(rights_raw).payload.scope
        rights = verify_ordinary_v2_source_rights(
            rights_raw, expected_sha256=hashlib.sha256(rights_raw).hexdigest(),
            expected_trust_config_sha256=rights_trust.config_sha256,
            expected_status_sha256=rights_trust.status_sha256,
            expected_scope=ExpectedGrantScope("ORDINARY_V2_SOURCE_RIGHTS", ("ORDINARY_V2_SOURCE_RIGHTS",),
                                               ("ordinary_v2_source_rights",), "LOCAL_INDEX_ONLY", rights_scope),
            trust=rights_trust, now_utc=now,
        )
        scope = OrdinaryV2BuildScope(**scope_values)
        expected = ExpectedGrantScope("ORDINARY_V2_BUILD", ("ORDINARY_V2_BUILD",),
                                      ("ordinary_v2_build_release",), "LOCAL_INDEX_ONLY", scope)
        release = verify_ordinary_v2_build_release(
            build_raw, expected_sha256=hashlib.sha256(build_raw).hexdigest(), expected_scope=expected,
            trust=trust, source_rights=rights, now_utc=now,
        )
        _reserve_ordinary_v2_build_for_test(release, reservation_root=Path(root), now_utc=now)
        result_queue.put("reserved")
    except Exception:
        result_queue.put("denied")


def _build_scope(rights_digest: str, status_digest: str) -> OrdinaryV2BuildScope:
    digest = "a" * 64
    from vip_fvs.ordinary_v2_build import _REQUIRED_BUILD_IMPLEMENTATIONS
    return OrdinaryV2BuildScope(
        schema_id="vip07.ordinary-v2-build.v1", source_id="source-1", source_revision="rev-1",
        source_sha256="2" * 64, source_rights_grant_sha256=rights_digest, workload_sha256="3" * 64,
        window_fingerprints=("4" * 64,), prepared_frame_ids=("frame-1",), pts_timebase_evidence_sha256="5" * 64,
        application_commit="1" * 40, application_tree="2" * 40,
        implementation_digests={path: (digest if path == "src/vip_fvs/eg2_model_loader.py" else "b" * 64)
                                 for path in _REQUIRED_BUILD_IMPLEMENTATIONS}, model_revision="eg2-revision-1",
        model_inventory_sha256="6" * 64, weights_sha256="7" * 64, processor_digest="8" * 64,
        runtime_lock_sha256="9" * 64, package_set_sha256="a" * 64, representation_version="direct-modality-v2",
        effective_modality_config_sha256="b" * 64, point_profile_fingerprint="c" * 64,
        video_profile_fingerprint="d" * 64, attempt_id="attempt-1", reservation_id="signed-reservation-1",
        output_root="/tmp/vip-ordinary-build", generation_id="generation-1", revision_id="revision-1",
        valid_from="2026-12-11T11:00:00Z", expires_at="2026-12-31T12:20:00Z",
        status_snapshot_sha256=status_digest, max_model_loads=1, max_encoded_inputs=1, max_wall_clock_seconds=60,
        max_rss_bytes=6 * 1024**3, max_mps_driver_bytes=8 * 1024**3, max_temp_bytes=64 * 1024**2,
    )


def _release(monkeypatch, *, rights=None, scope=None):
    from vip_fvs.ordinary_v2_build_authority import verify_ordinary_v2_build_release

    rights = rights or _source_rights(monkeypatch)
    trust = _trust("ORDINARY_V2_BUILD", monkeypatch)
    scope = scope or _build_scope(rights.envelope_sha256, trust.status_sha256)
    payload = GrantPayload(
        schema_version="vip_fvs.source_authority.grant.v1", signature_domain="vip-source-authority/grant/v1",
        grant_id="build-release-1", issuer_ref="local-owner-1", issuer_fingerprint=FINGERPRINT,
        issued_at="2026-12-11T11:00:00Z", expires_at="2026-12-31T12:20:00Z", purpose="ORDINARY_V2_BUILD",
        operations=("ORDINARY_V2_BUILD",), artifact_types=("ordinary_v2_build_release",), boundary="LOCAL_ONLY",
        retention_scope="LOCAL_INDEX_ONLY", scope=scope,
    )
    raw = GrantEnvelope(ALGORITHM, payload, b"test-signature").to_bytes()
    expected = ExpectedGrantScope("ORDINARY_V2_BUILD", ("ORDINARY_V2_BUILD",),
                                  ("ordinary_v2_build_release",), "LOCAL_INDEX_ONLY", scope)
    verified = verify_ordinary_v2_build_release(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(), expected_scope=expected,
        trust=trust, source_rights=rights, now_utc=NOW,
    )
    return verified, trust, rights, scope


def test_build_release_is_cryptographically_verified_but_test_only_cannot_be_production_authority(monkeypatch):
    from vip_fvs.ordinary_v2_build_authority import (
        OrdinaryV2BuildAuthorityDenied, require_production_ordinary_v2_build_release,
        reserve_ordinary_v2_build,
    )

    release, trust, rights, scope = _release(monkeypatch)
    assert release.test_only is True
    assert release.payload.scope == scope
    with pytest.raises(OrdinaryV2BuildAuthorityDenied, match="TEST_ONLY"):
        require_production_ordinary_v2_build_release(release)
    with pytest.raises(OrdinaryV2BuildAuthorityDenied, match="TEST_ONLY"):
        reserve_ordinary_v2_build(release)


def test_build_release_verification_rejects_source_rights_and_trust_substitution(monkeypatch):
    from vip_fvs.ordinary_v2_build_authority import OrdinaryV2BuildAuthorityDenied, verify_ordinary_v2_build_release

    release, trust, rights, scope = _release(monkeypatch)
    wrong_scope = _build_scope("f" * 64, trust.status_sha256)
    payload = GrantPayload(
        schema_version="vip_fvs.source_authority.grant.v1", signature_domain="vip-source-authority/grant/v1",
        grant_id="build-release-wrong-rights", issuer_ref="local-owner-1", issuer_fingerprint=FINGERPRINT,
        issued_at="2026-12-11T11:00:00Z", expires_at="2026-12-31T12:20:00Z", purpose="ORDINARY_V2_BUILD",
        operations=("ORDINARY_V2_BUILD",), artifact_types=("ordinary_v2_build_release",), boundary="LOCAL_ONLY",
        retention_scope="LOCAL_INDEX_ONLY", scope=wrong_scope,
    )
    raw = GrantEnvelope(ALGORITHM, payload, b"test-signature").to_bytes()
    expected = ExpectedGrantScope("ORDINARY_V2_BUILD", ("ORDINARY_V2_BUILD",),
                                  ("ordinary_v2_build_release",), "LOCAL_INDEX_ONLY", wrong_scope)
    with pytest.raises(OrdinaryV2BuildAuthorityDenied, match="source rights"):
        verify_ordinary_v2_build_release(raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
                                         expected_scope=expected, trust=trust, source_rights=rights, now_utc=NOW)
    serving_trust = _trust("LOCAL_V2_SERVING", monkeypatch)
    with pytest.raises(OrdinaryV2BuildAuthorityDenied, match="trust snapshot"):
        verify_ordinary_v2_build_release(release.envelope_bytes, expected_sha256=release.release_sha256,
                                         expected_scope=ExpectedGrantScope("ORDINARY_V2_BUILD", ("ORDINARY_V2_BUILD",),
                                             ("ordinary_v2_build_release",), "LOCAL_INDEX_ONLY", scope),
                                         trust=serving_trust, source_rights=rights, now_utc=NOW)


def test_private_test_reservation_is_fixed_identity_single_use_and_public_api_has_no_root_override(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_build_authority import (
        OrdinaryV2BuildAuthorityDenied, _reserve_ordinary_v2_build_for_test, reserve_ordinary_v2_build,
    )

    release, _, _, _ = _release(monkeypatch)
    assert "reservation_root" not in inspect.signature(reserve_ordinary_v2_build).parameters
    assert "now_utc" not in inspect.signature(reserve_ordinary_v2_build).parameters
    first = _reserve_ordinary_v2_build_for_test(release, reservation_root=tmp_path / "reservations", now_utc=NOW)
    assert first.release_sha256 == release.release_sha256
    assert first.test_only is True
    with pytest.raises(OrdinaryV2BuildAuthorityDenied, match="already consumed"):
        _reserve_ordinary_v2_build_for_test(release, reservation_root=tmp_path / "reservations", now_utc=NOW)


def test_verified_build_release_classification_cannot_be_downgraded_by_direct_construction(monkeypatch):
    release, _, _, _, = _release(monkeypatch)
    with pytest.raises(TypeError, match="verifier-issued"):
        type(release)(release.payload, release.release_sha256, release.trust_config_sha256,
                      release.status_sha256, False, release.envelope_bytes)


def test_build_reservation_is_single_winner_under_two_process_contention(monkeypatch, tmp_path):
    rights = _source_rights(monkeypatch)
    build_trust = _trust("ORDINARY_V2_BUILD", monkeypatch)
    scope = _build_scope(rights.envelope_sha256, build_trust.status_sha256)
    build_payload = GrantPayload(
        schema_version="vip_fvs.source_authority.grant.v1", signature_domain="vip-source-authority/grant/v1",
        grant_id="contended-build-release", issuer_ref="local-owner-1", issuer_fingerprint=FINGERPRINT,
        issued_at="2026-12-11T11:00:00Z", expires_at="2026-12-31T12:20:00Z", purpose="ORDINARY_V2_BUILD",
        operations=("ORDINARY_V2_BUILD",), artifact_types=("ordinary_v2_build_release",), boundary="LOCAL_ONLY",
        retention_scope="LOCAL_INDEX_ONLY", scope=scope,
    )
    build_raw = GrantEnvelope(ALGORITHM, build_payload, b"test-signature").to_bytes()
    rights_scope = rights.payload.scope
    rights_payload = GrantPayload(
        schema_version="vip_fvs.source_authority.grant.v1", signature_domain="vip-source-authority/grant/v1",
        grant_id="rights-grant-1", issuer_ref="local-owner-1", issuer_fingerprint=FINGERPRINT,
        issued_at="2026-12-11T11:00:00Z", expires_at="2026-12-31T12:20:00Z",
        purpose="ORDINARY_V2_SOURCE_RIGHTS", operations=("ORDINARY_V2_SOURCE_RIGHTS",),
        artifact_types=("ordinary_v2_source_rights",), boundary="LOCAL_ONLY", retention_scope="LOCAL_INDEX_ONLY",
        scope=rights_scope,
    )
    rights_raw = GrantEnvelope(ALGORITHM, rights_payload, b"test-signature").to_bytes()
    build_config, build_status = _trust_bytes("ORDINARY_V2_BUILD")
    rights_config, rights_status = _trust_bytes("ORDINARY_V2_SOURCE_RIGHTS")
    params = (build_config, build_status, rights_raw, build_raw, scope.to_dict(),
              str(tmp_path / "contended-reservations"))
    # The test helper reconstructs the source-rights trust from these deterministic fixture bytes.
    context = multiprocessing.get_context("spawn")
    result_queue = context.Queue()
    args = (build_config, build_status, rights_raw, build_raw, scope.to_dict(),
            str(tmp_path / "contended-reservations"), rights_config, rights_status)
    workers = [context.Process(target=_reserve_process, args=(args[:6], result_queue)) for _ in range(2)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(20)
    assert all(not worker.is_alive() and worker.exitcode == 0 for worker in workers)
    outcomes = sorted((result_queue.get(timeout=5), result_queue.get(timeout=5)))
    assert outcomes == ["denied", "reserved"]


def test_precall_binding_revalidates_release_reservation_and_refuses_test_only_production(monkeypatch, tmp_path):
    from vip_fvs.eg2_candidate_identity import (
        OrdinaryV2BuildPrecallBinding, _validate_ordinary_v2_build_binding_for_test,
        validate_ordinary_v2_build_binding,
    )
    from vip_fvs.ordinary_v2_build_authority import _reserve_ordinary_v2_build_for_test

    release, _, _, scope = _release(monkeypatch)
    reservation = _reserve_ordinary_v2_build_for_test(
        release, reservation_root=tmp_path / "binding-reservations", now_utc=NOW,
    )
    binding = OrdinaryV2BuildPrecallBinding.from_verified_authority(release, reservation)
    assert canonical_bytes(binding.canonical_record()) == canonical_bytes({
        "schema_id": "vip07.ordinary-v2-build-precall.v1", "build_scope": scope.to_dict(),
        "issuer_ref": release.payload.issuer_ref, "grant_id": release.payload.grant_id,
        "release_sha256": release.release_sha256, "trust_config_sha256": release.trust_config_sha256,
        "status_snapshot_sha256": release.status_sha256, "reservation_id": reservation.reservation_id,
        "reservation_record_sha256": reservation.record_sha256, "test_only": release.test_only,
    })
    assert OrdinaryV2BuildPrecallBinding.from_json(
        canonical_bytes(binding.canonical_record())
    ) == binding
    assert _validate_ordinary_v2_build_binding_for_test(
        binding, expected_digest=binding.sha256, expected_values=scope.to_dict(),
        release=release, reservation=reservation, now_utc=NOW,
    ) == binding
    with pytest.raises(ValueError, match="TEST_ONLY"):
        validate_ordinary_v2_build_binding(
            binding, expected_digest=binding.sha256, expected_values=scope.to_dict(),
            release=release, reservation=reservation, now_utc=NOW,
        )
    with pytest.raises(ValueError, match="EXPECTED_VALUES"):
        _validate_ordinary_v2_build_binding_for_test(
            binding, expected_digest=binding.sha256, expected_values={**scope.to_dict(), "attempt_id": "other"},
            release=release, reservation=reservation, now_utc=NOW,
        )
    with pytest.raises(ValueError, match="AUTHORITY_EXPIRED|TRUST_STATUS"):
        _validate_ordinary_v2_build_binding_for_test(
            binding, expected_digest=binding.sha256, expected_values=scope.to_dict(),
            release=release, reservation=reservation, now_utc=datetime(2026, 12, 31, 12, 30, tzinfo=timezone.utc),
        )


def test_precall_binding_refuses_reservation_record_mutation_and_digest_substitution(monkeypatch, tmp_path):
    from dataclasses import replace
    from vip_fvs.eg2_candidate_identity import OrdinaryV2BuildPrecallBinding, _validate_ordinary_v2_build_binding_for_test
    from vip_fvs.ordinary_v2_build_authority import _reserve_ordinary_v2_build_for_test

    release, _, _, scope = _release(monkeypatch)
    reservation = _reserve_ordinary_v2_build_for_test(
        release, reservation_root=tmp_path / "binding-tamper-reservations", now_utc=NOW,
    )
    binding = OrdinaryV2BuildPrecallBinding.from_verified_authority(release, reservation)
    Path(reservation.record_path).write_bytes(b"{}"); Path(reservation.record_path).chmod(0o600)
    with pytest.raises(ValueError, match="RECORD_CHANGED"):
        _validate_ordinary_v2_build_binding_for_test(
            binding, expected_digest=binding.sha256, expected_values=scope.to_dict(),
            release=release, reservation=reservation, now_utc=NOW,
        )
    other = replace(reservation, record_sha256="f" * 64)
    with pytest.raises(ValueError, match="MISMATCH"):
        _validate_ordinary_v2_build_binding_for_test(
            binding, expected_digest=binding.sha256, expected_values=scope.to_dict(),
            release=release, reservation=other, now_utc=NOW,
        )


def test_build_budgeted_helper_bounds_default_timeout_and_preserves_deadline_clipping(monkeypatch):
    import subprocess
    import sys
    import time
    import vip_fvs.local_v2_authority as authority
    from vip_fvs.source_authority.macos_protocol import NativeAuthorityError

    seen_timeouts: list[object] = []
    real_run = subprocess.run

    def spy_run(args, **kwargs):
        seen_timeouts.append(kwargs.get("timeout"))
        return real_run(args, **kwargs)

    monkeypatch.setattr(authority.subprocess, "run", spy_run)
    completed = authority._run_build_budgeted_helper(
        [sys.executable, "-c", "print('quick')"],
        capture_output=True, text=True, check=True,
    )
    assert completed.stdout.strip() == "quick"
    assert seen_timeouts[-1] == authority._DEFAULT_HELPER_TIMEOUT_SECONDS
    assert isinstance(seen_timeouts[-1], float) and seen_timeouts[-1] > 0

    slow_completed = authority._run_build_budgeted_helper(
        [sys.executable, "-c", "import time; time.sleep(0.03); print('slow-ok')"],
        capture_output=True, text=True, check=True, timeout=0.5,
    )
    assert slow_completed.stdout.strip() == "slow-ok"
    assert seen_timeouts[-1] == 0.5

    # Hung synthetic child with deadline=None and omitted timeout times out quickly
    monkeypatch.setattr(authority, "_DEFAULT_HELPER_TIMEOUT_SECONDS", 0.05)
    started = time.monotonic()
    with pytest.raises(subprocess.TimeoutExpired):
        authority._run_build_budgeted_helper(
            [sys.executable, "-c", "import time; time.sleep(2)"],
            capture_output=True, text=True, check=False,
        )
    assert time.monotonic() - started < 1.5

    # Deadline clipping still applies inside _ordinary_v2_build_helper_budget
    with authority._ordinary_v2_build_helper_budget(time.monotonic() + 0.25):
        authority._run_build_budgeted_helper(
            [sys.executable, "-c", "print('clipped')"],
            capture_output=True, text=True, check=True, timeout=10.0,
        )
    assert 0 < seen_timeouts[-1] <= 0.25

    with authority._ordinary_v2_build_helper_budget(time.monotonic() - 0.1):
        with pytest.raises(NativeAuthorityError, match="budget exhausted"):
            authority._run_build_budgeted_helper(
                [sys.executable, "-c", "print('never')"], timeout=1.0,
            )

    for bad_timeout in (0, -1, True, float("nan"), float("inf"), "5"):
        with pytest.raises(authority.LocalV2AuthorityDenied, match="timeout is invalid"):
            authority._run_build_budgeted_helper(
                [sys.executable, "-c", "print('never')"],
                timeout=bad_timeout,  # type: ignore[arg-type]
            )
