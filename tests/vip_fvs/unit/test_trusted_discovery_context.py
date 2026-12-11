import json
import os

import pytest

from vip_fvs.attestation_trust import AttestationTrustEvidence, load_trusted_local_config
from vip_fvs.trusted_discovery_context import build_trusted_discovery_context


def _config(path):
    document = {
        "schema_version": 1,
        "scope": "SYNTHETIC_ONLY",
        "workspace_id": "workspace-1",
        "approved_attestations": [{
            "attestation_sha256": "a" * 64,
            "reviewer_identity": "reviewer-1",
            "generation_id": "generation-1",
            "space_id": "space-1",
        }],
    }
    path.write_text(json.dumps(document), encoding="utf-8")
    path.chmod(0o600)


def test_startup_context_binds_pinned_trust_only_for_selected_slot(tmp_path, monkeypatch):
    config_path = tmp_path / "trust.json"
    _config(config_path)
    trusted = load_trusted_local_config(config_path)
    monkeypatch.setenv("VIP_FVS_TRUST_CONFIG", str(config_path))
    monkeypatch.setenv("VIP_FVS_ACTIVATION_SLOT", "editorial")
    from vip_fvs.activation_catalog import ActivationCatalog
    ActivationCatalog(
        tmp_path / ".vip-fvs-activation-catalog.sqlite3", workspace_root=tmp_path,
        workspace_id=trusted.workspace_id, trusted_reviewer_identities=frozenset({"reviewer-1"}),
        attestation_trust_verifier=trusted.trusts)

    context = build_trusted_discovery_context(
        index_root=tmp_path / "index", manifest=object(), runtime=object(),
        semantic_space=object(), engine=object(),
    )

    assert context.activation_slot_id == "editorial"
    assert context.activation_catalog.workspace_id == "workspace-1"
    assert context.activation_catalog.trusted_reviewers == frozenset({"reviewer-1"})
    assert context.activation_catalog.attestation_trust_verifier(
        AttestationTrustEvidence("a" * 64, "reviewer-1", "generation-1", "space-1")
    )
    for evidence in (
        AttestationTrustEvidence("b" * 64, "reviewer-1", "generation-1", "space-1"),
        AttestationTrustEvidence("a" * 64, "wrong-reviewer", "generation-1", "space-1"),
        AttestationTrustEvidence("a" * 64, "reviewer-1", "generation-2", "space-1"),
        AttestationTrustEvidence("a" * 64, "reviewer-1", "generation-1", "wrong-space"),
    ):
        assert not context.activation_catalog.attestation_trust_verifier(evidence)
    assert trusted.workspace_id == "workspace-1"


@pytest.mark.parametrize("trust_path,slot", [(None, "editorial"), ("/missing/trust.json", "editorial")])
def test_selected_catalog_fails_closed_without_valid_local_trust(tmp_path, monkeypatch, trust_path, slot):
    if trust_path is None:
        monkeypatch.delenv("VIP_FVS_TRUST_CONFIG", raising=False)
    else:
        monkeypatch.setenv("VIP_FVS_TRUST_CONFIG", trust_path)
    monkeypatch.setenv("VIP_FVS_ACTIVATION_SLOT", slot)

    with pytest.raises(ValueError):
        build_trusted_discovery_context(
            index_root=tmp_path / "index", manifest=object(), runtime=object(),
            semantic_space=object(), engine=object(),
        )


def test_request_fields_cannot_select_or_override_trust(tmp_path, monkeypatch):
    monkeypatch.delenv("VIP_FVS_ACTIVATION_SLOT", raising=False)
    monkeypatch.delenv("VIP_FVS_TRUST_CONFIG", raising=False)
    context = build_trusted_discovery_context(
        index_root=tmp_path / "index", manifest=object(), runtime=object(),
        semantic_space=object(), engine=object(),
    )
    assert context.activation_catalog is None
    assert context.activation_slot_id is None
    with pytest.raises(TypeError):
        build_trusted_discovery_context(
            index_root=tmp_path / "index", manifest=object(), runtime=object(),
            semantic_space=object(), engine=object(), trust_config_path="caller-input.json",
        )


def test_malformed_local_trust_configuration_fails_closed(tmp_path, monkeypatch):
    trust_path = tmp_path / "trust.json"
    trust_path.write_text("{malformed", encoding="utf-8")
    trust_path.chmod(0o600)
    monkeypatch.setenv("VIP_FVS_TRUST_CONFIG", str(trust_path))
    monkeypatch.setenv("VIP_FVS_ACTIVATION_SLOT", "editorial")

    with pytest.raises(ValueError, match="TRUST_CONFIG_UNAVAILABLE_OR_INVALID"):
        build_trusted_discovery_context(
            index_root=tmp_path / "index", manifest=object(), runtime=object(),
            semantic_space=object(), engine=object(),
        )


def test_product_startup_does_not_create_administrative_catalog(tmp_path, monkeypatch):
    config_path = tmp_path / "trust.json"
    _config(config_path)
    monkeypatch.setenv("VIP_FVS_TRUST_CONFIG", str(config_path))
    monkeypatch.setenv("VIP_FVS_ACTIVATION_SLOT", "editorial")

    with pytest.raises(ValueError, match="CATALOG_NOT_INITIALIZED"):
        build_trusted_discovery_context(
            index_root=tmp_path / "index", manifest=object(), runtime=object(),
            semantic_space=object(), engine=object(),
        )
    assert not (tmp_path / ".vip-fvs-activation-catalog.sqlite3").exists()
