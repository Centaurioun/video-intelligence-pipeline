from __future__ import annotations

import pytest

from vip_fvs.source_playback_policy import (
    SourcePlaybackAuthorization,
    require_source_playback_allow,
)


def _authorization(**changes) -> SourcePlaybackAuthorization:
    values = {
        "policy_decision_id": "synthetic_playback_policy",
        "revision_scope": ("revision-1",),
        "purpose": "SOURCE_PLAYBACK",
        "sensitivity_consent": "SYNTHETIC",
        "allowed_artifact_types": ("source_media",),
        "provider_model_boundary": "LOCAL_ONLY",
        "retention_class": "SOURCE_REFERENCE",
        "expires_at": "2099-01-01T00:00:00Z",
        "revocation_ref": None,
        "egress_manifest_digest": "2" * 64,
        "decision": "ALLOW",
        "effective_at_use": True,
    }
    return SourcePlaybackAuthorization(**(values | changes))


def _require(authorization: SourcePlaybackAuthorization) -> None:
    require_source_playback_allow(
        authorization,
        revision_id="revision-1",
        artifact_type="source_media",
        provider_model_boundary="LOCAL_ONLY",
        retention_class="SOURCE_REFERENCE",
        now="2026-12-01T00:00:00Z",
        expected_egress_manifest_digest="2" * 64,
    )


def test_explicit_source_playback_authorization_allows_matching_local_use() -> None:
    _require(_authorization())


@pytest.mark.parametrize(
    "changes",
    [
        {"decision": "DENY"},
        {"effective_at_use": False},
        {"revocation_ref": "revoked"},
        {"expires_at": "2020-01-01T00:00:00Z"},
        {"revision_scope": ("other-revision",)},
        {"allowed_artifact_types": ("derived_preview",)},
        {"provider_model_boundary": "REMOTE"},
        {"retention_class": "INDEFINITE"},
        {"egress_manifest_digest": "3" * 64},
    ],
)
def test_source_playback_authorization_fails_closed_on_mismatch(changes) -> None:
    with pytest.raises(ValueError, match="SOURCE_PLAYBACK_UNAVAILABLE"):
        _require(_authorization(**changes))


def test_source_playback_authorization_requires_timezone_aware_expiry() -> None:
    with pytest.raises(ValueError):
        _authorization(expires_at="2099-01-01T00:00:00")


def test_source_playback_authorization_rejects_other_purpose() -> None:
    with pytest.raises(ValueError, match="purpose"):
        _authorization(purpose="PROCESS")
