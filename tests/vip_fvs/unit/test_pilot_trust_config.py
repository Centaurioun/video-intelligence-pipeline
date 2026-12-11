import base64
import hashlib
import json

import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs.source_authority.contracts import fingerprint_public_key


def _config():
    public_key = b"\x04" + bytes(range(1, 65))
    return {
        "schema_id": "vip_fvs.operational_trust_config.v1",
        "config_id": "vip07-r193-stage2-build",
        "issuer_ref": "vip07-independent-issuer",
        "algorithm": "ECDSA_P256_SHA256",
        "public_key_x963": base64.b64encode(public_key).decode("ascii"),
        "fingerprint_sha256": fingerprint_public_key(public_key),
        "provenance_ref": "external-approval-record-1",
        "effective_at": "2026-12-10T00:00:00Z",
        "expires_at": "2027-12-10T00:00:00Z",
        "scope_id": "VIP07-R193-STAGE2-BUILD",
        "helper": {
            "path": "/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper",
            "bundle_identifier": "org.centaurioun.vip.SourceAuthorityHelper",
            "team_identifier": "ABCDE12345",
        },
    }


def _parse(config=None):
    from vip_fvs.pilot_trust_config import parse_operational_trust_config

    encoded = canonical_bytes(config or _config())
    return parse_operational_trust_config(encoded, approved_sha256=hashlib.sha256(encoded).hexdigest())


def _v3_config():
    config = _config()
    config["schema_id"] = "vip_fvs.operational_trust_config.v3"
    config["scope_id"] = "VIP07-R193-STAGE2"
    config["permitted_roles"] = ["BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL"]
    config["helper"] = {
        **config["helper"],
        "signer_profile": "APPLE_DEVELOPMENT_LOCAL_V1",
        "leaf_certificate_sha256": "a" * 64,
        "executable_sha256": "b" * 64,
        "entitlements": {},
        "code_signing_options": ["CS_REQUIRE_LV", "CS_RUNTIME"],
    }
    return config


def test_v3_parser_carries_closed_owner_approved_helper_and_issuer_identity():
    from vip_fvs.pilot_trust_config import ParsedOperationalTrustConfig

    parsed = _parse(_v3_config())

    assert type(parsed) is ParsedOperationalTrustConfig
    assert parsed.test_only is True
    assert parsed.schema_id == "vip_fvs.operational_trust_config.v3"
    assert parsed.issuer_ref == "vip07-independent-issuer"
    assert parsed.public_key == b"\x04" + bytes(range(1, 65))
    assert parsed.fingerprint_sha256 == _config()["fingerprint_sha256"]
    assert parsed.helper_identity.signer_profile == "APPLE_DEVELOPMENT_LOCAL_V1"
    assert parsed.helper_identity.leaf_certificate_sha256 == "a" * 64
    assert parsed.helper_identity.executable_sha256 == "b" * 64
    assert parsed.helper_identity.entitlements == {}
    assert parsed.helper_identity.code_signing_options == ("CS_REQUIRE_LV", "CS_RUNTIME")
    assert parsed.helper_identity.path == "/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper"


@pytest.mark.parametrize("mutate", [
    lambda config: config["helper"].update(extra="value"),
    lambda config: config["helper"].update(signer_profile="DEVELOPER_ID_FALLBACK"),
    lambda config: config["helper"].update(leaf_certificate_sha256="A" * 64),
    lambda config: config["helper"].update(entitlements={"com.apple.security.network.client": True}),
    lambda config: config["helper"].update(code_signing_options=["CS_RUNTIME"]),
    lambda config: config.update(scope_id="VIP07-R193-STAGE2-BUILD"),
])
def test_v3_parser_rejects_helper_identity_substitution_or_weakened_profile(mutate):
    config = _v3_config()
    mutate(config)
    with pytest.raises(ValueError):
        _parse(config)


def test_closed_config_parser_returns_non_authorizing_immutable_configuration():
    from vip_fvs.pilot_trust_config import ParsedOperationalTrustConfig

    parsed = _parse()
    assert type(parsed) is ParsedOperationalTrustConfig
    assert parsed.issuer_ref == "vip07-independent-issuer"
    assert parsed.algorithm == "ECDSA_P256_SHA256"
    assert parsed.provenance_ref == "external-approval-record-1"
    assert parsed.permitted_roles == ("BUILD",)
    assert parsed.test_only is True
    with pytest.raises((AttributeError, TypeError)):
        parsed.issuer_ref = "attacker"


def test_v1_config_remains_build_only_and_cannot_be_role_expanded_by_parsed_input():
    from vip_fvs.pilot_trust_config import (
        ParsedOperationalTrustConfig, _parsed_config_permits_role,
        require_pinned_operational_role,
    )
    from vip_fvs.pilot_authority import PilotAuthorityUnavailable

    parsed = _parse()
    assert type(parsed) is ParsedOperationalTrustConfig
    assert parsed.permitted_roles == ("BUILD",)
    assert _parsed_config_permits_role(parsed, "BUILD")
    assert not _parsed_config_permits_role(parsed, "RETRIEVAL")
    assert not _parsed_config_permits_role(parsed, "OUTPUT_ATTESTATION")
    with pytest.raises(PilotAuthorityUnavailable, match="pinned operational trust role"):
        require_pinned_operational_role(parsed, "RETRIEVAL")
    with pytest.raises(PilotAuthorityUnavailable, match="pinned operational trust role"):
        require_pinned_operational_role(object(), "OUTPUT_ATTESTATION")


def test_v2_role_policy_is_explicit_closed_and_non_authorizing():
    config = _config()
    config["schema_id"] = "vip_fvs.operational_trust_config.v2"
    config["scope_id"] = "VIP07-R193-STAGE2"
    config["permitted_roles"] = ["BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL"]
    parsed = _parse(config)
    assert parsed.permitted_roles == ("BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL")
    assert parsed.test_only is True


@pytest.mark.parametrize("roles", [[], ["BUILD", "BUILD"], ["STATUS"], [True], "RETRIEVAL"])
def test_v2_role_policy_rejects_empty_unknown_duplicate_or_malformed_roles(roles):
    config = _config()
    config["schema_id"] = "vip_fvs.operational_trust_config.v2"
    config["scope_id"] = "VIP07-R193-STAGE2"
    config["permitted_roles"] = roles
    with pytest.raises(ValueError, match="permitted_roles"):
        _parse(config)


def test_v1_schema_rejects_role_extension_and_v2_scope_cannot_be_substituted():
    config = _config()
    config["permitted_roles"] = ["BUILD", "RETRIEVAL"]
    with pytest.raises(ValueError, match="fields"):
        _parse(config)
    config = _config()
    config["schema_id"] = "vip_fvs.operational_trust_config.v2"
    config["scope_id"] = "VIP07-R193-STAGE2-BUILD"
    config["permitted_roles"] = ["BUILD", "RETRIEVAL"]
    with pytest.raises(ValueError, match="scope"):
        _parse(config)


@pytest.mark.parametrize("mutate", [
    lambda cfg: cfg.update(unexpected="field"),
    lambda cfg: cfg.update(algorithm="RSA_SHA256"),
    lambda cfg: cfg.update(fingerprint_sha256="0" * 64),
    lambda cfg: cfg.update(public_key_x963="not-base64"),
    lambda cfg: cfg["helper"].update(path="relative/helper"),
    lambda cfg: cfg["helper"].update(team_identifier="bad"),
    lambda cfg: cfg.update(scope_id="OTHER_PROJECT"),
])
def test_closed_config_parser_rejects_malformed_or_out_of_scope_claims(mutate):
    config = _config()
    mutate(config)
    with pytest.raises(ValueError):
        _parse(config)


def test_config_digest_must_match_independently_supplied_commitment():
    from vip_fvs.pilot_trust_config import parse_operational_trust_config

    encoded = canonical_bytes(_config())
    with pytest.raises(ValueError, match="digest"):
        parse_operational_trust_config(encoded, approved_sha256="0" * 64)


def test_noncanonical_config_bytes_are_rejected():
    from vip_fvs.pilot_trust_config import parse_operational_trust_config

    encoded = json.dumps(_config(), indent=2).encode()
    with pytest.raises(ValueError, match="canonical"):
        parse_operational_trust_config(encoded, approved_sha256=hashlib.sha256(encoded).hexdigest())


def test_runtime_config_loader_has_no_caller_selected_digest_or_path():
    import inspect
    from vip_fvs.pilot_trust_config import load_pinned_operational_trust_config

    assert tuple(inspect.signature(load_pinned_operational_trust_config).parameters) == ()


def test_unavailable_deployment_root_fails_closed_without_issuer_activation():
    from vip_fvs.pilot_authority import PilotAuthorityUnavailable
    from vip_fvs.pilot_trust_config import load_pinned_operational_trust_config

    with pytest.raises(PilotAuthorityUnavailable, match="deployment root"):
        load_pinned_operational_trust_config()


def test_legacy_rooted_profile_is_rejected_before_helper_runtime_construction(tmp_path, monkeypatch):
    import vip_fvs.pilot_trust_config as module
    from vip_fvs.pilot_authority import PilotAuthorityUnavailable

    config_path = tmp_path / "operational-trust.json"
    digest_path = tmp_path / "operational-trust.sha256"
    helper_path = tmp_path / "SourceAuthorityHelper"
    helper_path.write_bytes(b"synthetic helper")
    helper_path.chmod(0o755)
    legacy = _config()
    legacy["helper"]["path"] = str(helper_path)
    encoded = canonical_bytes(legacy)
    config_path.write_bytes(encoded)
    digest_path.write_text(hashlib.sha256(encoded).hexdigest(), encoding="ascii")
    monkeypatch.setattr(module, "CONFIG_PATH", config_path)
    monkeypatch.setattr(module, "APPROVED_DIGEST_PATH", digest_path)
    monkeypatch.setattr(module, "HELPER_PATH", helper_path)
    monkeypatch.setattr(module, "root_protected_deployment_path", lambda _path: True)
    helper_constructions = []
    monkeypatch.setattr(module, "MacOSSignatureVerifier", lambda runtime: helper_constructions.append(runtime))

    with pytest.raises(PilotAuthorityUnavailable, match="unavailable or invalid"):
        module.load_pinned_operational_trust_config()
    assert helper_constructions == []


def test_rooted_v3_loader_issues_full_pinned_helper_identity(tmp_path, monkeypatch):
    import vip_fvs.pilot_trust_config as module

    config_path = tmp_path / "operational-trust.json"
    digest_path = tmp_path / "operational-trust.sha256"
    helper_path = tmp_path / "SourceAuthorityHelper"
    helper_path.write_bytes(b"synthetic helper")
    helper_path.chmod(0o755)
    config = _v3_config()
    config["helper"]["path"] = str(helper_path)
    encoded = canonical_bytes(config)
    digest = hashlib.sha256(encoded).hexdigest()
    config_path.write_bytes(encoded)
    digest_path.write_text(digest, encoding="ascii")
    monkeypatch.setattr(module, "CONFIG_PATH", config_path)
    monkeypatch.setattr(module, "APPROVED_DIGEST_PATH", digest_path)
    monkeypatch.setattr(module, "HELPER_PATH", helper_path)
    monkeypatch.setattr(module, "root_protected_deployment_path", lambda _path: True)
    verifier = object()
    runtimes = []
    monkeypatch.setattr(module, "MacOSSignatureVerifier", lambda runtime: runtimes.append(runtime) or verifier)

    result = module.load_pinned_operational_trust_config()

    assert result.parsed.schema_id == "vip_fvs.operational_trust_config.v3"
    assert result.parsed.test_only is True
    assert result.parsed.helper_identity.path == str(helper_path)
    assert result.parsed.helper_identity.executable_sha256 == "b" * 64
    assert runtimes[0].executable == helper_path
    assert runtimes[0].identity is result.parsed.helper_identity


def test_pinned_release_verifier_has_no_caller_trust_or_status_seam():
    import inspect
    from vip_fvs.pilot_authority import verify_pinned_pilot_operational_release

    assert tuple(inspect.signature(verify_pinned_pilot_operational_release).parameters) == (
        "envelope_bytes", "expected_digest", "now", "expected_payload",
    )


def test_pinned_release_verifier_fails_closed_without_deployment_root():
    from vip_fvs.pilot_authority import PilotAuthorityUnavailable, verify_pinned_pilot_operational_release

    with pytest.raises(PilotAuthorityUnavailable, match="deployment root"):
        verify_pinned_pilot_operational_release(b"{}", expected_digest="0" * 64,
                                                now="2026-12-10T12:00:00Z", expected_payload={})


def test_caller_owned_pilot_trust_remains_test_only():
    from vip_fvs.pilot_authority import _trust_is_test_only
    from vip_fvs.pilot_authority import PilotTrustSnapshot
    from vip_fvs.source_authority.signature_check import TrustStore

    trust = PilotTrustSnapshot(TrustStore({}), {})
    assert _trust_is_test_only(trust) is True
