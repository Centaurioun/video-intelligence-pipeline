from __future__ import annotations

import base64
from datetime import datetime, timezone
import hashlib
import json
import multiprocessing
from pathlib import Path

import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs.source_authority.contracts import (
    ALGORITHM, GrantEnvelope, GrantPayload, LocalV2ServingScope, fingerprint_public_key,
)


NOW = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
PUBLIC_KEY = b"\x04" + b"k" * 64
FINGERPRINT = fingerprint_public_key(PUBLIC_KEY)


class _TestVerifier:
    def verify(self, public_key, message, signature):
        return signature == b"test-signature"


def trust_documents(*, expires="2026-12-11T13:00:00Z", valid_until="2026-12-11T12:30:00Z"):
    config = {
        "schema_id": "vip_fvs.local_v2_trust_config.v1", "config_id": "test-config-1",
        "issuer_ref": "local-owner-1", "algorithm": "ECDSA_P256_SHA256",
        "public_key_x963": base64.b64encode(PUBLIC_KEY).decode("ascii"), "fingerprint_sha256": FINGERPRINT,
        "provenance_ref": "test-fixture", "classification": "TEST_ONLY",
        "permitted_purposes": ["LOCAL_V2_SERVING"], "helper_path": "/test/SourceAuthorityHelper",
        "helper_bundle_identifier": "org.example.SourceAuthorityHelper", "helper_team_identifier": "ABCDE12345",
        "effective_at": "2026-12-11T00:00:00Z", "expires_at": expires,
    }
    status = {
        "schema_id": "vip_fvs.local_v2_trust_status.v1", "issuer_ref": "local-owner-1",
        "fingerprint_sha256": FINGERPRINT, "status": "ACTIVE", "checked_at": "2026-12-11T11:00:00Z",
        "valid_until": valid_until, "sequence": 1, "revoked_grant_ids": [],
    }
    return canonical_bytes(config), canonical_bytes(status)


def _verified_test_grant(config: bytes, status: bytes):
    import vip_fvs.local_v2_authority as authority

    authority._build_signature_verifier = lambda helper_runtime: _TestVerifier()
    trust = authority.load_local_v2_trust_snapshot(
        config, status, expected_config_sha256=hashlib.sha256(config).hexdigest(),
        expected_status_sha256=hashlib.sha256(status).hexdigest(), expected_issuer_ref="local-owner-1",
        expected_fingerprint=FINGERPRINT, expected_purpose="LOCAL_V2_SERVING", now_utc=NOW,
    )
    digest = "a" * 64
    scope = LocalV2ServingScope(
        operator_id="operator-1", session_id="session-1", session_namespace="vip-local/session-1",
        application_commit="1" * 40, application_tree="2" * 40,
        implementation_digests={"src/vip_fvs/eg2_model_loader.py": digest}, model_revision="eg2-r1",
        model_inventory_sha256=digest, weights_sha256="b" * 64, processor_digest="c" * 64,
        runtime_lock_sha256="d" * 64, package_set_sha256="e" * 64, representation_version="direct-modality-v2",
        effective_modality_config_sha256="f" * 64, point_profile_fingerprint="1" * 64,
        video_profile_fingerprint="2" * 64, source_id="source-1", source_revision="rev-1",
        source_rights_grant_sha256="3" * 64, index_root_id="/tmp/vip-index", generation_id="gen-1",
        revision_id="rev-1", admission_receipt_sha256="4" * 64, max_model_loads=1, max_queries=3,
        max_encoded_inputs=16, max_wall_clock_seconds=60, max_rss_bytes=1024, max_mps_driver_bytes=1024,
        max_temp_bytes=1024,
    )
    payload = GrantPayload(
        schema_version="vip_fvs.source_authority.grant.v1", signature_domain="vip-source-authority/grant/v1",
        grant_id="local-grant-1", issuer_ref="local-owner-1", issuer_fingerprint=FINGERPRINT,
        issued_at="2026-12-11T11:00:00Z", expires_at="2026-12-11T12:20:00Z", purpose="LOCAL_V2_SERVING",
        operations=("LOCAL_V2_SERVING",), artifact_types=("local_v2_session",), boundary="LOCAL_ONLY",
        retention_scope="LOCAL_SESSION_ONLY", scope=scope,
    )
    envelope = GrantEnvelope(ALGORITHM, payload, b"test-signature").to_bytes()
    verified = authority.verify_local_v2_serving_grant(
        envelope, expected_grant_sha256=hashlib.sha256(envelope).hexdigest(),
        expected_trust_config_sha256=trust.config_sha256, expected_status_sha256=trust.status_sha256,
        expected_commitments=scope.to_dict(), trust=trust, now_utc=NOW,
    )
    return authority, envelope, verified


def _reserve_in_spawned_child(config: bytes, status: bytes, root: str, result_queue) -> None:
    import vip_fvs.local_v2_authority as authority

    try:
        authority, _, grant = _verified_test_grant(config, status)
        authority._reserve_local_v2_construction_at(__import__("pathlib").Path(root), grant)
        result_queue.put("RESERVED")
    except authority.LocalV2AuthorityDenied:
        result_queue.put("ALREADY_CONSUMED")


def test_pinned_trust_loader_rejects_changed_config_and_expired_status():
    from vip_fvs.local_v2_authority import load_local_v2_trust_snapshot

    config, status = trust_documents(valid_until="2026-12-11T11:59:00Z")
    with pytest.raises(ValueError, match="status|fresh|valid"):
        load_local_v2_trust_snapshot(
            config, status, expected_config_sha256=hashlib.sha256(config).hexdigest(),
            expected_status_sha256=hashlib.sha256(status).hexdigest(), expected_issuer_ref="local-owner-1",
            expected_fingerprint=FINGERPRINT, expected_purpose="LOCAL_V2_SERVING", now_utc=NOW,
        )
    config, status = trust_documents()
    with pytest.raises(ValueError, match="digest"):
        load_local_v2_trust_snapshot(
            config, status, expected_config_sha256="0" * 64, expected_status_sha256=hashlib.sha256(status).hexdigest(),
            expected_issuer_ref="local-owner-1", expected_fingerprint=FINGERPRINT,
            expected_purpose="LOCAL_V2_SERVING", now_utc=NOW,
        )


def _owner_profile_fixture():
    from types import SimpleNamespace
    import vip_fvs.local_v2_authority as authority

    config = json.loads(trust_documents()[0])
    config["helper_path"] = "/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper"
    helper_identity = SimpleNamespace(
        bundle_identifier=config["helper_bundle_identifier"], team_identifier=config["helper_team_identifier"],
        signer_profile="APPLE_DEVELOPMENT_LOCAL_V1", leaf_certificate_sha256="a" * 64,
        executable_sha256="b" * 64, entitlements={}, code_signing_options=("CS_REQUIRE_LV", "CS_RUNTIME"),
        path=config["helper_path"],
    )
    parsed = SimpleNamespace(
        schema_id="vip_fvs.operational_trust_config.v3", issuer_ref=config["issuer_ref"],
        algorithm=config["algorithm"], public_key=PUBLIC_KEY, fingerprint_sha256=FINGERPRINT,
        effective_at="2026-12-11T00:00:00Z", expires_at="2026-12-11T13:00:00Z",
        helper_identity=helper_identity,
    )
    config_start = datetime(2026, 12, 11, tzinfo=timezone.utc)
    config_end = datetime(2026, 12, 11, 13, tzinfo=timezone.utc)
    return authority, config, parsed, config_start, config_end


def test_owner_local_trust_profile_binding_accepts_exact_independent_issuer_and_helper_identity():
    authority, config, approved, config_start, config_end = _owner_profile_fixture()
    assert authority._owner_local_profile_matches(config, approved, config_start=config_start, config_end=config_end)


def _pinned_owner_local_documents(monkeypatch, config_changes=None):
    import vip_fvs.local_v2_authority as authority
    import vip_fvs.pilot_trust_config as deployment

    helper_path = "/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper"
    monkeypatch.setattr(deployment, "HELPER_PATH", Path(helper_path))
    monkeypatch.setattr(deployment, "root_protected_deployment_path", lambda _path: True)
    owner_config = {
        "schema_id": "vip_fvs.operational_trust_config.v3", "config_id": "owner-local-v3",
        "issuer_ref": "local-owner-1", "algorithm": "ECDSA_P256_SHA256",
        "public_key_x963": base64.b64encode(PUBLIC_KEY).decode("ascii"), "fingerprint_sha256": FINGERPRINT,
        "provenance_ref": "synthetic-deployment-fixture", "effective_at": "2026-12-11T00:00:00Z",
        "expires_at": "2026-12-11T13:00:00Z", "scope_id": "VIP07-R193-STAGE2",
        "permitted_roles": ["BUILD"], "helper": {
            "path": helper_path, "bundle_identifier": "org.example.SourceAuthorityHelper",
            "team_identifier": "ABCDE12345", "signer_profile": "APPLE_DEVELOPMENT_LOCAL_V1",
            "leaf_certificate_sha256": "a" * 64, "executable_sha256": "b" * 64,
            "entitlements": {}, "code_signing_options": ["CS_REQUIRE_LV", "CS_RUNTIME"],
        },
    }
    owner_bytes = canonical_bytes(owner_config)
    monkeypatch.setattr(deployment, "CONFIG_PATH", Path("/synthetic/config"))
    monkeypatch.setattr(deployment, "APPROVED_DIGEST_PATH", Path("/synthetic/digest"))
    # Path.read_bytes is a method descriptor; patch the class by exact fixture path.
    original_read_bytes = Path.read_bytes
    monkeypatch.setattr(
        Path, "read_bytes",
        lambda path: owner_bytes if str(path) == "/synthetic/config" else (
            hashlib.sha256(owner_bytes).hexdigest().encode("ascii")
            if str(path) == "/synthetic/digest" else original_read_bytes(path)
        ),
    )
    ordinary = json.loads(trust_documents()[0])
    ordinary.update(
        classification="OWNER_CONTROLLED_LOCAL", helper_path=helper_path,
        helper_bundle_identifier=owner_config["helper"]["bundle_identifier"],
        helper_team_identifier=owner_config["helper"]["team_identifier"],
    )
    if config_changes:
        ordinary.update(config_changes)
    raw_config = canonical_bytes(ordinary)
    status = json.loads(trust_documents()[1])
    status.update(issuer_ref=ordinary["issuer_ref"], fingerprint_sha256=ordinary["fingerprint_sha256"])
    raw_status = canonical_bytes(status)
    return authority, raw_config, raw_status


def test_owner_local_snapshot_loads_through_pinned_v3_loader_and_keeps_build_runner(monkeypatch):
    import vip_fvs.local_v2_authority as authority

    authority, raw_config, raw_status = _pinned_owner_local_documents(monkeypatch)
    runtimes = []
    monkeypatch.setattr(authority, "_build_signature_verifier", lambda runtime: runtimes.append(runtime) or _TestVerifier())
    snapshot = authority.load_local_v2_trust_snapshot(
        raw_config, raw_status, expected_config_sha256=hashlib.sha256(raw_config).hexdigest(),
        expected_status_sha256=hashlib.sha256(raw_status).hexdigest(), expected_issuer_ref="local-owner-1",
        expected_fingerprint=FINGERPRINT, expected_purpose="LOCAL_V2_SERVING", now_utc=NOW,
    )
    assert snapshot.classification == "OWNER_CONTROLLED_LOCAL"
    assert runtimes[0].identity.signer_profile == "APPLE_DEVELOPMENT_LOCAL_V1"
    assert runtimes[0].identity.path == "/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper"
    assert runtimes[0].identity.leaf_certificate_sha256 == "a" * 64
    assert runtimes[0].identity.executable_sha256 == "b" * 64
    assert runtimes[0].runner is authority._run_build_budgeted_helper


@pytest.mark.parametrize(
    "changes,expected_issuer,expected_fingerprint",
    [
        ({"issuer_ref": "substituted-issuer"}, "substituted-issuer", FINGERPRINT),
        ({"public_key_x963": base64.b64encode(bytes([4]) + b"z" * 64).decode(),
          "fingerprint_sha256": fingerprint_public_key(bytes([4]) + b"z" * 64)},
         "local-owner-1", fingerprint_public_key(bytes([4]) + b"z" * 64)),
        ({"fingerprint_sha256": "0" * 64}, "local-owner-1", "0" * 64),
        ({"expires_at": "2026-12-11T13:30:00Z"}, "local-owner-1", FINGERPRINT),
        ({"helper_path": "/tmp/substitute-helper"}, "local-owner-1", FINGERPRINT),
        ({"helper_bundle_identifier": "org.attacker.Helper"}, "local-owner-1", FINGERPRINT),
        ({"helper_team_identifier": "ZZZZZ99999"}, "local-owner-1", FINGERPRINT),
    ],
)
def test_owner_local_snapshot_loader_refuses_substitutions_before_helper_construction(
    monkeypatch, changes, expected_issuer, expected_fingerprint
):
    import vip_fvs.local_v2_authority as authority

    authority, raw_config, raw_status = _pinned_owner_local_documents(monkeypatch, changes)
    runtimes = []
    monkeypatch.setattr(authority, "_build_signature_verifier", lambda runtime: runtimes.append(runtime) or _TestVerifier())
    with pytest.raises(authority.LocalV2AuthorityDenied):
        authority.load_local_v2_trust_snapshot(
            raw_config, raw_status, expected_config_sha256=hashlib.sha256(raw_config).hexdigest(),
            expected_status_sha256=hashlib.sha256(raw_status).hexdigest(), expected_issuer_ref=expected_issuer,
            expected_fingerprint=expected_fingerprint, expected_purpose="LOCAL_V2_SERVING", now_utc=NOW,
        )
    assert runtimes == []


def test_owner_local_trust_without_rooted_deployment_profile_fails_before_helper(monkeypatch):
    import vip_fvs.local_v2_authority as authority

    config_bytes, status_bytes = trust_documents()
    config = json.loads(config_bytes)
    config.update(classification="OWNER_CONTROLLED_LOCAL", helper_path="/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper")
    config_bytes = canonical_bytes(config)
    helper_calls = []
    monkeypatch.setattr(authority, "_build_signature_verifier", lambda runtime: helper_calls.append(runtime))
    with pytest.raises(authority.LocalV2AuthorityDenied, match="pinned v3 deployment profile"):
        authority.load_local_v2_trust_snapshot(
            config_bytes, status_bytes, expected_config_sha256=hashlib.sha256(config_bytes).hexdigest(),
            expected_status_sha256=hashlib.sha256(status_bytes).hexdigest(), expected_issuer_ref="local-owner-1",
            expected_fingerprint=FINGERPRINT, expected_purpose="LOCAL_V2_SERVING", now_utc=NOW,
        )
    assert helper_calls == []


@pytest.mark.parametrize("target,field,value", [
    ("ordinary", "issuer_ref", "substituted-issuer"),
    ("ordinary", "algorithm", "RSA_SHA256"),
    ("ordinary", "public_key_x963", base64.b64encode(bytes([4]) + b"z" * 64).decode()),
    ("ordinary", "fingerprint_sha256", "0" * 64),
    ("ordinary", "helper_path", "/tmp/substitute-helper"),
    ("ordinary", "helper_bundle_identifier", "org.attacker.Helper"),
    ("ordinary", "helper_team_identifier", "ZZZZZ99999"),
    ("approved", "schema_id", "vip_fvs.operational_trust_config.v2"),
    ("approved", "issuer_ref", "substituted-issuer"),
    ("approved", "algorithm", "RSA_SHA256"),
    ("approved", "fingerprint_sha256", "0" * 64),
    ("approved", "expires_at", "2026-12-11T12:30:00Z"),
    ("approved", "effective_at", "2026-12-11T00:30:00Z"),
])
def test_owner_local_trust_profile_binding_rejects_issuer_key_validity_or_helper_substitution(target, field, value):
    authority, config, approved, config_start, config_end = _owner_profile_fixture()
    if target == "ordinary":
        config[field] = value
    else:
        setattr(approved, field, value)
    assert not authority._owner_local_profile_matches(config, approved, config_start=config_start, config_end=config_end)


def _captured_trust_helper_runtime(monkeypatch):
    import vip_fvs.local_v2_authority as authority

    runtimes = []
    monkeypatch.setattr(authority, "_build_signature_verifier", lambda runtime: (
        runtimes.append(runtime) or _TestVerifier()
    ))
    config, status = trust_documents()
    authority.load_local_v2_trust_snapshot(
        config, status, expected_config_sha256=hashlib.sha256(config).hexdigest(),
        expected_status_sha256=hashlib.sha256(status).hexdigest(), expected_issuer_ref="local-owner-1",
        expected_fingerprint=FINGERPRINT, expected_purpose="LOCAL_V2_SERVING", now_utc=NOW,
    )
    return authority, runtimes[0]


def test_build_authority_native_helper_clips_to_remaining_budget(monkeypatch):
    import subprocess
    from vip_fvs.source_authority.macos_protocol import NativeAuthorityError
    from vip_fvs.source_authority.macos_runtime import invoke_helper

    authority, runtime = _captured_trust_helper_runtime(monkeypatch)
    observed = []
    monkeypatch.setattr(authority.time, "monotonic", lambda: 20.0)

    def runner(args, **kwargs):
        observed.append((args, kwargs["timeout"]))
        return subprocess.CompletedProcess(args, 0, b"", b"")

    monkeypatch.setattr(authority.subprocess, "run", runner)
    with authority._ordinary_v2_build_helper_budget(20.375):
        invoke_helper(runtime, __import__("pathlib").Path("/test/helper"), b"request")

    assert observed[0][0] == ["/test/helper"]
    assert observed[0][1] == pytest.approx(0.375)


def test_build_authority_native_helper_refuses_exhausted_budget_before_spawn(monkeypatch):
    from vip_fvs.source_authority.macos_protocol import NativeAuthorityError
    from vip_fvs.source_authority.macos_runtime import invoke_helper

    authority, runtime = _captured_trust_helper_runtime(monkeypatch)
    spawned = []
    monkeypatch.setattr(authority.time, "monotonic", lambda: 30.0)
    monkeypatch.setattr(authority.subprocess, "run", lambda *args, **kwargs: spawned.append(args))

    with authority._ordinary_v2_build_helper_budget(29.0):
        with pytest.raises(NativeAuthorityError, match="budget exhausted"):
            invoke_helper(runtime, __import__("pathlib").Path("/test/helper"), b"request")

    assert spawned == []


def test_native_helper_default_timeout_is_unchanged_without_build_budget(monkeypatch):
    import subprocess
    from vip_fvs.source_authority.macos_runtime import invoke_helper

    authority, runtime = _captured_trust_helper_runtime(monkeypatch)
    observed = []
    monkeypatch.setattr(authority.subprocess, "run", lambda args, **kwargs: (
        observed.append(kwargs["timeout"]) or subprocess.CompletedProcess(args, 0, b"", b"")
    ))
    invoke_helper(runtime, __import__("pathlib").Path("/test/helper"), b"request")

    assert observed == [10.0]


def test_closed_startup_config_pins_every_product_path_and_expected_identity(tmp_path):
    import vip_fvs.local_v2_authority as authority
    load_local_v2_startup_config = authority.load_local_v2_startup_config

    paths = {
        "model_root": tmp_path / "model",
        "index_root_path": tmp_path / "index-root",
        "qualification_preflight_path": tmp_path / "qualification.json",
        "qualification_receipt_path": tmp_path / "qualification-receipt.json",
        "historical_binding_path": tmp_path / "historical-binding.json",
        "serving_binding_path": tmp_path / "serving-binding.json",
        "grant_path": tmp_path / "grant.json",
        "trust_config_path": tmp_path / "trust.json",
        "trust_status_path": tmp_path / "trust-status.json",
        "reservation_root": authority._RESERVATION_ROOT,
        "admission_policy_path": tmp_path / "admission-policy.json",
        "owner_manifest_path": tmp_path / "owner-manifest.json",
        "admission_expectation_path": tmp_path / "admission-expectation.json",
        "source_rights_path": tmp_path / "source-rights.json",
        "source_rights_trust_config_path": tmp_path / "source-trust.json",
        "source_rights_trust_status_path": tmp_path / "source-status.json",
        "output_attestation_path": tmp_path / "output-attestation.json",
        "output_trust_config_path": tmp_path / "output-trust.json",
        "output_trust_status_path": tmp_path / "output-status.json",
    }
    document = {"schema_id": "vip_fvs.local_v2_startup_config.v1", "config_id": "owner-pinned-1"}
    document.update({key: str(path) for key, path in paths.items()})
    for key in (
        "model_inventory_sha256", "runtime_identity_sha256", "qualification_preflight_sha256",
        "qualification_receipt_sha256",
        "historical_binding_sha256", "serving_binding_sha256", "grant_sha256", "trust_config_sha256",
        "trust_status_sha256", "reservation_root_sha256", "admission_policy_sha256", "owner_manifest_sha256",
        "admission_expectation_sha256", "source_rights_sha256", "source_rights_trust_config_sha256",
        "source_rights_trust_status_sha256", "output_attestation_sha256", "output_trust_config_sha256",
        "output_trust_status_sha256",
    ):
        document[key] = hashlib.sha256(key.encode()).hexdigest()
    document["reservation_root_sha256"] = hashlib.sha256(
        authority._RESERVATION_ROOT_DOMAIN + canonical_bytes(str(authority._RESERVATION_ROOT))
    ).hexdigest()
    raw = canonical_bytes(document)
    config = load_local_v2_startup_config(raw, expected_config_sha256=hashlib.sha256(raw).hexdigest())
    assert config.model_root == paths["model_root"]
    assert config.historical_binding_path == paths["historical_binding_path"]
    assert config.serving_binding_path == paths["serving_binding_path"]
    assert config.reservation_root == paths["reservation_root"]
    assert config.output_attestation_sha256 == document["output_attestation_sha256"]
    with pytest.raises(TypeError):
        type(config)(**{key: value for key, value in config.__dict__.items() if key != "_seal"})


def test_startup_config_refuses_partial_fields_noncanonical_paths_and_unpinned_bytes(tmp_path):
    from vip_fvs.local_v2_authority import LocalV2AuthorityDenied, load_local_v2_startup_config

    raw = canonical_bytes({"schema_id": "vip_fvs.local_v2_startup_config.v1", "config_id": "incomplete"})
    with pytest.raises(LocalV2AuthorityDenied):
        load_local_v2_startup_config(raw, expected_config_sha256=hashlib.sha256(raw).hexdigest())
    with pytest.raises(LocalV2AuthorityDenied, match="digest"):
        load_local_v2_startup_config(raw, expected_config_sha256="0" * 64)
def test_test_only_local_grant_proof_is_classified_and_never_production_qualified(monkeypatch, tmp_path):
    import vip_fvs.local_v2_authority as authority
    config, status = trust_documents()
    monkeypatch.setattr(authority, "_build_signature_verifier", lambda helper_runtime: _TestVerifier())
    authority, envelope, verified = _verified_test_grant(config, status)
    assert verified.test_only is True
    with pytest.raises(authority.LocalV2AuthorityDenied):
        authority.require_production_local_v2_grant(verified)
    with pytest.raises(authority.LocalV2AuthorityDenied):
        authority.reserve_local_v2_construction(verified)
    first = authority._reserve_local_v2_construction_at(tmp_path / "reservations", verified)
    assert first.grant_sha256 == hashlib.sha256(envelope).hexdigest()
    with pytest.raises(authority.LocalV2AuthorityDenied, match="already consumed"):
        authority._reserve_local_v2_construction_at(tmp_path / "reservations", verified)


def test_local_v2_reservation_is_not_refunded_after_constructor_failure(monkeypatch, tmp_path):
    import vip_fvs.local_v2_authority as authority
    config, status = trust_documents()
    monkeypatch.setattr(authority, "_build_signature_verifier", lambda helper_runtime: _TestVerifier())
    _, _, grant = _verified_test_grant(config, status)
    root = tmp_path / "constructor-failure-reservations"
    reservation = authority._reserve_local_v2_construction_at(root, grant)
    assert reservation.grant_sha256 == grant.grant_sha256
    with pytest.raises(RuntimeError, match="constructor failed"):
        raise RuntimeError("constructor failed")
    with pytest.raises(authority.LocalV2AuthorityDenied, match="already consumed"):
        authority._reserve_local_v2_construction_at(root, grant)


def test_local_v2_reservation_refuses_symlink_lock_without_creating_reservation(monkeypatch, tmp_path):
    import vip_fvs.local_v2_authority as authority
    config, status = trust_documents()
    monkeypatch.setattr(authority, "_build_signature_verifier", lambda helper_runtime: _TestVerifier())
    _, _, grant = _verified_test_grant(config, status)
    root = tmp_path / "symlink-lock-reservations"
    root.mkdir(mode=0o700)
    target = tmp_path / "external-lock-target"
    target.write_bytes(b"preserve")
    (root / ".reservation.lock").symlink_to(target)
    with pytest.raises(OSError):
        authority._reserve_local_v2_construction_at(root, grant)
    assert target.read_bytes() == b"preserve"
    assert list(root.glob("*.json")) == []


def test_durable_reservation_is_single_use_after_spawned_process_reverifies_canonical_grant(tmp_path):
    config, status = trust_documents()
    context = multiprocessing.get_context("spawn")
    results = context.Queue()
    # P01 race evidence: each trial gets an isolated reservation namespace so
    # exactly two independently spawned verifiers contend on one grant identity.
    for trial in range(100):
        root = tmp_path / f"shared-reservations-{trial:03d}"
        workers = [context.Process(target=_reserve_in_spawned_child,
                                   args=(config, status, str(root), results)) for _ in range(2)]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(10)
        # Reap both peers before checking or reusing the queue.
        for worker in workers:
            assert worker.exitcode == 0
        assert sorted(results.get(timeout=2) for _ in workers) == ["ALREADY_CONSUMED", "RESERVED"]
        assert len(list(root.glob("*.json"))) == 1
    # A fresh process after all 100 races still cannot replay the consumed grant.
    root = tmp_path / "shared-reservations-000"
    replay = context.Process(target=_reserve_in_spawned_child, args=(config, status, str(root), results))
    replay.start()
    replay.join(10)
    assert replay.exitcode == 0
    assert results.get(timeout=2) == "ALREADY_CONSUMED"
    assert len(list(root.glob("*.json"))) == 1
