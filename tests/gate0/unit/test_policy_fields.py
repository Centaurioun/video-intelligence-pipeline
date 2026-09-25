"""Field-level fail-closed validation for ``gate0.policy.PolicyDecision`` (GAP-I-006).

Every test names one malformed (or malformed-but-currently-accepted) field value.
The valid shapes copied here are the exact shapes already exercised by
``tests/gate0/integration/test_inventory_policy.py`` and
``tests/gate0/integration/test_preflight_egress.py``.
"""
from __future__ import annotations

import pytest

from gate0.policy import PolicyDecision

EGRESS = "a" * 64


def valid_decision(**overrides):
    """Build the exact valid decision shape used by the existing integration tests."""
    fields = {
        "policy_decision_id": "policy_fields",
        "revision_scope": ("rev_1",),
        "purpose": "DISCOVER",
        "sensitivity_consent": "PUBLIC",
        "allowed_artifact_types": ("source_manifest", "discovery_authorization"),
        "provider_model_boundary": "local_only",
        "retention_class": "SOURCE_REFERENCE",
        "expires_at": "2099-01-01T00:00:00Z",
        "revocation_ref": None,
        "egress_manifest_digest": EGRESS,
        "decision": "ALLOW",
        "effective_at_use": True,
    }
    fields.update(overrides)
    return PolicyDecision(**fields)


def test_valid_decision_is_accepted():
    assert valid_decision().allowed_artifact_types == ("source_manifest", "discovery_authorization")


def test_list_sequence_allowed_artifact_types_is_accepted():
    """The preflight mapping shape uses a list, not a tuple."""
    assert valid_decision(allowed_artifact_types=["window_sample_manifest"]).allowed_artifact_types == ["window_sample_manifest"]


def test_coordinator_positional_shape_with_observed_vocabulary_is_accepted():
    """Root K (src/vip_fvs/coordinator.py:93) builds every field positionally."""
    decision = PolicyDecision("policy_fvs", ("rev_1",), "DISCOVER",
                              "SYNTHETIC", ("source_manifest", "discovery_authorization"),
                              "LOCAL_ONLY", "SOURCE_REFERENCE",
                              "2099-01-01T00:00:00Z", None, EGRESS, "ALLOW", True)
    assert decision.provider_model_boundary == "LOCAL_ONLY"


def test_bare_string_allowed_artifact_types_is_rejected():
    with pytest.raises(ValueError, match="allowed_artifact_types"):
        valid_decision(allowed_artifact_types="source_manifest")


def test_allowed_artifact_types_with_non_str_member_is_rejected():
    with pytest.raises(ValueError, match="allowed_artifact_types"):
        valid_decision(allowed_artifact_types=("source_manifest", 7))


def test_empty_allowed_artifact_types_is_rejected():
    with pytest.raises(ValueError, match="allowed_artifact_types"):
        valid_decision(allowed_artifact_types=())


def test_unknown_allowed_artifact_type_is_rejected():
    with pytest.raises(ValueError, match="allowed_artifact_types"):
        valid_decision(allowed_artifact_types=("not_a_gate0_artifact_type",))


@pytest.mark.parametrize("bad", ["", "NOT_A_RETENTION_CLASS", None, 3])
def test_malformed_retention_class_is_rejected(bad):
    with pytest.raises(ValueError, match="retention_class"):
        valid_decision(retention_class=bad)


@pytest.mark.parametrize("bad", ["", "cloud_allowed", None, 3])
def test_malformed_provider_model_boundary_is_rejected(bad):
    with pytest.raises(ValueError, match="provider_model_boundary"):
        valid_decision(provider_model_boundary=bad)


@pytest.mark.parametrize("bad", ["", "TOTALLY_UNKNOWN_CONSENT", None, 3])
def test_malformed_sensitivity_consent_is_rejected(bad):
    with pytest.raises(ValueError, match="sensitivity_consent"):
        valid_decision(sensitivity_consent=bad)
