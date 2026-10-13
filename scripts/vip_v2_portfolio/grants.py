"""Fail-closed validation of externally trusted VIP V2 owner grants.

This module does not authenticate or mint owner grants. A deployment must inject
an agreed verifier for the owner-controlled trust source; without one, grants
are rejected. The returned binding is useful only after that verifier accepts
the supplied record.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime

from .contracts import AdmissionIntent, ControlContractError


@dataclass(frozen=True, slots=True)
class TrustedGrantBinding:
    """The exact grant fields an external trusted verifier authenticated."""

    grant_id: str
    source_sha: str
    node_id: str
    operation: str
    paths: tuple[str, ...]
    command: str
    resource: str
    expires_at: str
    revoked: bool


def _parse_expiry(value: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise ControlContractError("owner grant expires_at must be an ISO timestamp")
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        expiry = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ControlContractError("owner grant expires_at must be an ISO timestamp") from exc
    if expiry.tzinfo is None or expiry.utcoffset() is None:
        raise ControlContractError("owner grant expires_at must include a timezone")
    return expiry


def verify_owner_grant(
    intent: AdmissionIntent,
    grant: Mapping[str, object],
    *,
    operation: str,
    paths: tuple[str, ...],
    command: str,
    resource: str,
    now: datetime,
    trusted_binding_verifier: Callable[[Mapping[str, object]], TrustedGrantBinding]
    | None = None,
) -> TrustedGrantBinding:
    """Authenticate and scope-check a grant for one AdmissionIntent.

    ``trusted_binding_verifier`` is the trust boundary. It must authenticate the
    owner-controlled record and return only the fields it verified. There is no
    built-in signature format, credential mechanism, or permissive fallback.
    """
    if trusted_binding_verifier is None:
        raise ControlContractError("trusted owner verifier is required")
    if not isinstance(grant, Mapping):
        raise ControlContractError("owner grant must be a mapping")
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ControlContractError("current time must be timezone-aware")
    try:
        binding = trusted_binding_verifier(grant)
    except ControlContractError:
        raise
    except Exception as exc:
        raise ControlContractError("owner grant trust verification failed") from exc
    if not isinstance(binding, TrustedGrantBinding):
        raise ControlContractError("trusted owner verifier returned an invalid binding")

    if binding.revoked:
        raise ControlContractError("owner grant is revoked")
    if _parse_expiry(binding.expires_at) <= now:
        raise ControlContractError("owner grant is expired")

    expected = {
        "grant_id": intent.grant_id,
        "source_sha": intent.source_sha,
        "node_id": intent.node_id,
        "operation": operation,
        "paths": tuple(paths),
        "command": command,
        "resource": resource,
    }
    actual = {
        "grant_id": binding.grant_id,
        "source_sha": binding.source_sha,
        "node_id": binding.node_id,
        "operation": binding.operation,
        "paths": binding.paths,
        "command": binding.command,
        "resource": binding.resource,
    }
    if actual != expected:
        raise ControlContractError("owner grant binding does not match AdmissionIntent")
    if tuple(intent.requested_paths) != tuple(paths):
        raise ControlContractError("requested paths do not match AdmissionIntent")
    if tuple(intent.resource_keys) != (resource,):
        raise ControlContractError("requested resource does not match AdmissionIntent")
    return binding
