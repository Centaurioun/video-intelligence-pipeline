"""Narrow playback authorization checks outside frozen Gate-0 policy."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from gate0.identity import validate_digest, validate_opaque_id


@dataclass(frozen=True)
class SourcePlaybackAuthorization:
    policy_decision_id: str
    revision_scope: tuple[str, ...]
    purpose: str
    sensitivity_consent: str
    allowed_artifact_types: tuple[str, ...]
    provider_model_boundary: str
    retention_class: str
    expires_at: str
    revocation_ref: str | None
    egress_manifest_digest: str
    decision: str
    effective_at_use: bool

    def __post_init__(self) -> None:
        validate_opaque_id(self.policy_decision_id)
        if (not self.revision_scope or any(type(item) is not str for item in self.revision_scope)
                or len(set(self.revision_scope)) != len(self.revision_scope)):
            raise ValueError("invalid source playback revision scope")
        if self.purpose != "SOURCE_PLAYBACK":
            raise ValueError("invalid source playback purpose")
        if type(self.allowed_artifact_types) is not tuple or any(
            type(item) is not str for item in self.allowed_artifact_types
        ):
            raise ValueError("invalid source playback artifact types")
        if self.decision not in {"ALLOW", "DENY", "EXPIRED", "REVOKED"}:
            raise ValueError("invalid source playback decision")
        if type(self.effective_at_use) is not bool:
            raise ValueError("invalid source playback effectiveness")
        validate_digest(self.egress_manifest_digest)
        _aware_time(self.expires_at)

    def to_dict(self) -> dict[str, object]:
        return {
            "policy_decision_id": self.policy_decision_id,
            "revision_scope": list(self.revision_scope),
            "purpose": self.purpose,
            "sensitivity_consent": self.sensitivity_consent,
            "allowed_artifact_types": list(self.allowed_artifact_types),
            "provider_model_boundary": self.provider_model_boundary,
            "retention_class": self.retention_class,
            "expires_at": self.expires_at,
            "revocation_ref": self.revocation_ref,
            "egress_manifest_digest": self.egress_manifest_digest,
            "decision": self.decision,
            "effective_at_use": self.effective_at_use,
        }


def _aware_time(value: str) -> datetime:
    if type(value) is not str:
        raise ValueError("invalid source playback timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid source playback timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("invalid source playback timestamp")
    return parsed


def require_source_playback_allow(
    authorization: object,
    *,
    revision_id: str,
    artifact_type: str,
    provider_model_boundary: str,
    retention_class: str,
    now: str,
    expected_egress_manifest_digest: str,
) -> None:
    """Require an explicit, live, correctly scoped local playback authorization."""
    if not isinstance(authorization, SourcePlaybackAuthorization):
        raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
    expiry = _aware_time(authorization.expires_at)
    use_time = _aware_time(now)
    if (
        authorization.purpose != "SOURCE_PLAYBACK"
        or authorization.decision != "ALLOW"
        or authorization.effective_at_use is not True
        or authorization.revocation_ref is not None
        or revision_id not in authorization.revision_scope
        or artifact_type not in authorization.allowed_artifact_types
        or authorization.provider_model_boundary != provider_model_boundary
        or authorization.retention_class != retention_class
        or authorization.egress_manifest_digest != expected_egress_manifest_digest
        or expiry <= use_time
    ):
        raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
