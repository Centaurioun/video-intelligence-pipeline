"""Fail-closed validation of externally trusted VIP V2 owner grants.

This module does not authenticate or mint owner grants. A deployment must inject
an agreed verifier for the owner-controlled trust source; without one, grants
are rejected. The returned binding is useful only after that verifier accepts
the supplied record.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
import re

from .contracts import AdmissionIntent, ControlContractError


_UNSET = object()
_HEX_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_SUPPORTED_CONTINUITY = frozenset({"INITIAL_BASELINE", "SAME_BOOT", "BOOT_BOUNDARY_ASSUMED"})


@dataclass(frozen=True, slots=True)
class TrustedGrantBinding:
    """The exact grant fields an external trusted verifier authenticated."""

    grant_id: str
    source_sha: str
    node_id: str
    operation: str
    paths: tuple[str, ...]
    command: str | None
    resource: str
    expires_at: str
    revoked: bool
    portfolio_id: str | None = None
    h0_id: str | None = None
    attempt_id: str | None = None
    source_tree: str | None = None
    consumed_contracts: tuple[tuple[str, str], ...] | None = None
    intent_contract_name: str | None = None
    issuer_id: str | None = None
    signature_namespace: str | None = None
    command_argv: tuple[str, ...] | None = None
    resolved_at: datetime | None = None
    time_assurance: str | None = None
    time_continuity: str | None = None
    trust_capability: str | None = None
    rollback_status: str | None = None
    revocation_sequence: int | None = None
    revocation_snapshot_digest: str | None = None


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
    command: str | None,
    resource: str,
    now: datetime | None,
    trusted_binding_verifier: Callable[[Mapping[str, object]], TrustedGrantBinding]
    | None = None,
    expected_source_tree: object = _UNSET,
    expected_consumed_contracts: object = _UNSET,
    intent_contract_name: object = _UNSET,
    command_argv: object = _UNSET,
) -> TrustedGrantBinding:
    """Authenticate and scope-check a grant for one AdmissionIntent.

    ``trusted_binding_verifier`` is the trust boundary. It must authenticate the
    owner-controlled record and return only the fields it verified. There is no
    built-in signature format, credential mechanism, or permissive fallback.
    The legacy mode accepts A4's caller-supplied time and command string. The
    strict Profile A mode is selected by supplying all four strict context
    keywords; it refuses caller time/command and checks expiry using only the
    local UTC observation returned inside the verified binding.
    """
    if trusted_binding_verifier is None:
        raise ControlContractError("trusted owner verifier is required")
    if not isinstance(grant, Mapping):
        raise ControlContractError("owner grant must be a mapping")
    strict_values = (expected_source_tree, expected_consumed_contracts, intent_contract_name, command_argv)
    strict_mode = any(value is not _UNSET for value in strict_values)
    if strict_mode:
        if (
            any(value is _UNSET for value in strict_values)
            or now is not None
            or command is not None
        ):
            raise ControlContractError("Profile A strict binding requires complete context and no caller time or command string")
    elif (
        not isinstance(now, datetime)
        or now.tzinfo is None
        or now.utcoffset() is None
        or not isinstance(command, str)
        or not command
    ):
        raise ControlContractError("legacy owner binding requires a command and timezone-aware caller time")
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
    if strict_mode:
        _validate_profile_a_binding(
            intent,
            binding,
            operation=operation,
            paths=paths,
            resource=resource,
            expected_source_tree=expected_source_tree,
            expected_consumed_contracts=expected_consumed_contracts,
            intent_contract_name=intent_contract_name,
            command_argv=command_argv,
        )
        expiry_time = binding.resolved_at
    else:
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
        expiry_time = now
    if _parse_expiry(binding.expires_at) <= expiry_time:
        raise ControlContractError("owner grant is expired")
    return binding


def _validate_profile_a_binding(
    intent: AdmissionIntent,
    binding: TrustedGrantBinding,
    *,
    operation: str,
    paths: tuple[str, ...],
    resource: str,
    expected_source_tree: object,
    expected_consumed_contracts: object,
    intent_contract_name: object,
    command_argv: object,
) -> None:
    """Require the complete Profile A context before returning an A2 binding."""
    if (
        not isinstance(expected_source_tree, str)
        or len(expected_source_tree) not in (40, 64)
        or any(character not in "0123456789abcdef" for character in expected_source_tree)
    ):
        raise ControlContractError("Profile A expected source tree is invalid")
    if not isinstance(expected_consumed_contracts, Mapping) or not expected_consumed_contracts:
        raise ControlContractError("Profile A consumed contract map is required")
    expected_contracts = dict(expected_consumed_contracts)
    if any(
        not isinstance(name, str) or not name
        or not isinstance(digest, str) or _HEX_DIGEST.fullmatch(digest) is None
        for name, digest in expected_contracts.items()
    ):
        raise ControlContractError("Profile A consumed contract map is invalid")
    if not isinstance(intent_contract_name, str) or not intent_contract_name:
        raise ControlContractError("Profile A intent contract name is required")
    if expected_contracts.get(intent_contract_name) != intent.contract_sha:
        raise ControlContractError("named consumed contract does not match AdmissionIntent")
    if (
        not isinstance(command_argv, tuple)
        or not command_argv
        or any(not isinstance(part, str) or not part for part in command_argv)
    ):
        raise ControlContractError("Profile A command argv must be a non-empty exact tuple")
    expected_tuple = tuple(sorted(expected_contracts.items()))
    if (
        not isinstance(binding.consumed_contracts, tuple)
        or binding.consumed_contracts != expected_tuple
    ):
        raise ControlContractError("Profile A consumed contract bindings do not match expected map")
    if (
        binding.portfolio_id != intent.portfolio_id
        or binding.h0_id != intent.h0_id
        or binding.node_id != intent.node_id
        or binding.grant_id != intent.grant_id
        or binding.attempt_id != intent.attempt_id
        or binding.source_sha != intent.source_sha
        or binding.source_tree != expected_source_tree
        or binding.intent_contract_name != intent_contract_name
        or binding.issuer_id is None
        or not binding.issuer_id
        or binding.signature_namespace != "vip-v2-owner-grant-v1"
        or binding.operation != operation
        or binding.paths != tuple(paths)
        or binding.command is not None
        or binding.command_argv != command_argv
        or binding.resource != resource
        or binding.revoked is not False
        or tuple(intent.requested_paths) != tuple(paths)
        or tuple(intent.resource_keys) != (resource,)
    ):
        raise ControlContractError("Profile A grant binding does not match complete AdmissionIntent context")
    if (
        not isinstance(binding.resolved_at, datetime)
        or binding.resolved_at.tzinfo is None
        or binding.resolved_at.utcoffset() != timedelta(0)
    ):
        raise ControlContractError("Profile A resolved time must be timezone-aware UTC")
    if (
        binding.time_assurance != "LOCAL_OS_CLOCK_ASSUMED"
        or binding.time_continuity not in _SUPPORTED_CONTINUITY
        or binding.trust_capability != "LOCAL_CONSISTENCY_ONLY"
        or binding.rollback_status != "WHOLE_STATE_ROLLBACK_NOT_CERTIFIED"
    ):
        raise ControlContractError("Profile A assurance or trust capability is unsupported")
    if (
        type(binding.revocation_sequence) is not int
        or binding.revocation_sequence <= 0
        or not isinstance(binding.revocation_snapshot_digest, str)
        or _HEX_DIGEST.fullmatch(binding.revocation_snapshot_digest) is None
    ):
        raise ControlContractError("Profile A revocation high-water evidence is invalid")
