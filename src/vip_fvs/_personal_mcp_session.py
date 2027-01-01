"""Per-session authorization and disclosure policy for Personal MCP stdio."""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Iterable, Mapping

_PERSONAL_LIBRARY_TARGET_OPS = frozenset({
    "library_status",
    "library_search",
    "library_inspect_frame", "library_contact_sheet", "library_filmstrip",
    "library_open_moment",
    "library_index",
    "library_cancel",
    "library_retry",
})
_PERSONAL_MULTI_LIBRARY_TARGET_OPS = frozenset({"library_shortlist", "collection_save"})
_LIBRARY_MANAGEMENT_OPS = frozenset({
    "library_folders",
    "library_register",
    "library_index",
    "library_cancel",
    "library_retry",
})
_COLLECTION_READ_OPS = frozenset({"collection_list", "collection_detail"})
_COLLECTION_WRITE_OPS = frozenset({"collection_save"})
_FRAME_BYTE_FIELDS = frozenset({"frame_bytes", "data_base64", "images"})
_MAX_SESSION_ID_LEN = 256
_MAX_CLIENT_TIER_LEN = 64


def _has_invalid_token_content(value: str, stripped: str, max_len: int) -> bool:
    if not stripped or len(stripped) > max_len:
        return True
    return any(ch in value for ch in ("\x00", "\r", "\n"))


def _validate_token(value: object, max_len: int) -> str:
    if type(value) is not str:
        raise ValueError("PERSONAL_MCP_SESSION_POLICY_INVALID")
    stripped = value.strip()
    if _has_invalid_token_content(value, stripped, max_len):
        raise ValueError("PERSONAL_MCP_SESSION_POLICY_INVALID")
    return stripped


def _normalize_library_ids(raw: object) -> frozenset[str]:
    if not isinstance(raw, (frozenset, set, tuple, list)):
        raise ValueError("PERSONAL_MCP_SESSION_POLICY_INVALID")
    normalized: set[str] = set()
    for item in raw:
        normalized.add(_validate_token(item, _MAX_SESSION_ID_LEN))
    return frozenset(normalized)


def _validate_policy_flags(flags: tuple[object, ...]) -> None:
    if any(type(flag) is not bool for flag in flags):
        raise ValueError("PERSONAL_MCP_SESSION_POLICY_INVALID")


@dataclass(frozen=True)
class PersonalMcpSessionPolicy:
    """Immutable per-session authorization and disclosure policy (fail-closed)."""

    session_id: str
    allowed_library_ids: frozenset[str] = frozenset()
    client_tier: str = "RESTRICTED"
    allow_relative_path: bool = False
    allow_frame_bytes: bool = False
    allow_all_registered: bool = False
    allow_library_management: bool = False
    allow_collection_read: bool = False
    allow_collection_write: bool = False
    allowed_portable_library_ids: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        session_id = _validate_token(self.session_id, _MAX_SESSION_ID_LEN)
        client_tier = _validate_token(self.client_tier, _MAX_CLIENT_TIER_LEN)
        library_ids = _normalize_library_ids(self.allowed_library_ids)
        portable_ids = _normalize_library_ids(self.allowed_portable_library_ids)
        _validate_policy_flags((
            self.allow_relative_path,
            self.allow_frame_bytes,
            self.allow_all_registered,
            self.allow_library_management,
            self.allow_collection_read,
            self.allow_collection_write,
        ))
        if self.allow_all_registered and library_ids:
            raise ValueError("PERSONAL_MCP_SESSION_POLICY_INVALID")
        object.__setattr__(self, "session_id", session_id)
        object.__setattr__(self, "client_tier", client_tier)
        object.__setattr__(self, "allowed_library_ids", library_ids)
        object.__setattr__(self, "allowed_portable_library_ids", portable_ids)

    def allows_library(self, library_id: object) -> bool:
        if type(library_id) is not str or not library_id:
            return False
        if self.allow_all_registered:
            return True
        return library_id in self.allowed_library_ids

    def allows_portable_library(self, library_id: object) -> bool:
        if type(library_id) is not str or not library_id:
            return False
        if library_id in self.allowed_portable_library_ids:
            return True
        return not self.allow_all_registered and library_id in self.allowed_library_ids

    def filter_library_ids(self, candidate_ids: Iterable[str]) -> tuple[str, ...]:
        if self.allow_all_registered:
            return tuple(candidate_ids)
        return tuple(lib_id for lib_id in candidate_ids if lib_id in self.allowed_library_ids)

    def has_any_library_access(self) -> bool:
        return (
            self.allow_all_registered
            or bool(self.allowed_library_ids)
            or bool(self.allowed_portable_library_ids)
        )

    def has_any_management_capability(self) -> bool:
        return (
            self.allow_library_management
            or self.allow_collection_read
            or self.allow_collection_write
        )


def policy_error_payload(operation: str, code: str) -> dict[str, object]:
    payload: dict[str, object] = {"status": "ERROR", "error_code": code}
    if operation == "library_search":
        payload["hits"] = []
    return payload


def _allows_target_library(policy: PersonalMcpSessionPolicy, library_id: str) -> bool:
    return policy.allows_library(library_id) or policy.allows_portable_library(library_id)


def _validate_target_library(
    policy: PersonalMcpSessionPolicy,
    operation: str,
    args: Mapping[str, object],
) -> dict[str, object] | None:
    library_id = args.get("library_id")
    if type(library_id) is not str or not library_id:
        return policy_error_payload(operation, "BRIDGE_ARGUMENTS_INVALID")
    if not _allows_target_library(policy, library_id):
        return policy_error_payload(operation, "LIBRARY_UNAUTHORIZED")
    return None


_CAPABILITY_REQUIREMENTS: tuple[tuple[frozenset[str], str, str], ...] = (
    (_LIBRARY_MANAGEMENT_OPS, "allow_library_management", "LIBRARY_SCOPE_DENIED"),
    (_COLLECTION_READ_OPS, "allow_collection_read", "COLLECTION_ACCESS_DENIED"),
    (_COLLECTION_WRITE_OPS, "allow_collection_write", "COLLECTION_ACCESS_DENIED"),
)


def _validate_target_library_item(
    policy: PersonalMcpSessionPolicy,
    operation: str,
    library_id: object,
) -> dict[str, object] | None:
    if type(library_id) is not str or not library_id:
        return policy_error_payload(operation, "BRIDGE_ARGUMENTS_INVALID")
    if not _allows_target_library(policy, library_id):
        return policy_error_payload(operation, "LIBRARY_UNAUTHORIZED")
    return None


def _validate_target_libraries(
    policy: PersonalMcpSessionPolicy,
    operation: str,
    args: Mapping[str, object],
) -> dict[str, object] | None:
    library_ids = args.get("library_ids")
    if not isinstance(library_ids, (list, tuple)) or not library_ids:
        return policy_error_payload(operation, "BRIDGE_ARGUMENTS_INVALID")
    errors = (_validate_target_library_item(policy, operation, item) for item in library_ids)
    return next((err for err in errors if err is not None), None)


def _validate_operation_capability(
    policy: PersonalMcpSessionPolicy,
    operation: str,
) -> dict[str, object] | None:
    for ops, attr, error_code in _CAPABILITY_REQUIREMENTS:
        if operation in ops and getattr(policy, attr) is not True:
            return policy_error_payload(operation, error_code)
    return None


def _validate_operation_targets(
    policy: PersonalMcpSessionPolicy,
    operation: str,
    args: Mapping[str, object],
) -> dict[str, object] | None:
    if operation == "library_search" and "library_id" not in args:
        if policy.has_any_library_access():
            return None
        return policy_error_payload(operation, "LIBRARY_UNAUTHORIZED")
    if operation in _PERSONAL_LIBRARY_TARGET_OPS:
        return _validate_target_library(policy, operation, args)
    if operation in _PERSONAL_MULTI_LIBRARY_TARGET_OPS:
        return _validate_target_libraries(policy, operation, args)
    return None


def _policy_type_error(policy: object, operation: str) -> dict[str, object] | None:
    if policy is None:
        return policy_error_payload(operation, "LIBRARY_SCOPE_DENIED")
    if not isinstance(policy, PersonalMcpSessionPolicy):
        return policy_error_payload(operation, "LIBRARY_UNAUTHORIZED")
    return None


def validate_personal_mcp_policy(
    policy: object,
    operation: str,
    args: Mapping[str, object],
) -> dict[str, object] | None:
    """Validate session policy before touching LibraryManagement (fail-closed)."""
    type_err = _policy_type_error(policy, operation)
    if type_err is not None:
        return type_err
    cap_err = _validate_operation_capability(policy, operation)
    if cap_err is not None:
        return cap_err
    return _validate_operation_targets(policy, operation, args)


def _hidden_hit_fields(policy: PersonalMcpSessionPolicy) -> frozenset[str]:
    hidden = set()
    if not policy.allow_relative_path:
        hidden.add("relative_path")
    if not policy.allow_frame_bytes:
        hidden.update(_FRAME_BYTE_FIELDS)
    return frozenset(hidden)


def _sanitize_hit(hit: object, hidden_fields: frozenset[str]) -> object:
    if not isinstance(hit, Mapping):
        return hit
    return {key: val for key, val in hit.items() if key not in hidden_fields}


def _sanitize_hits(hits: object, hidden: frozenset[str]) -> object:
    if not isinstance(hits, (list, tuple)):
        return hits
    return [_sanitize_hit(hit, hidden) for hit in hits]


def _apply_search_disclosure(
    policy: PersonalMcpSessionPolicy,
    payload: dict[str, object],
) -> dict[str, object]:
    result = dict(payload)
    if not policy.allow_frame_bytes:
        result.pop("images", None)
    if "hits" in result:
        result["hits"] = _sanitize_hits(result["hits"], _hidden_hit_fields(policy))
    return result


def apply_personal_mcp_disclosure(
    policy: PersonalMcpSessionPolicy,
    operation: str,
    payload: dict[str, object],
) -> dict[str, object]:
    """Enforce session disclosure flags on personal MCP responses."""
    if operation != "library_search" or payload.get("status") != "OK":
        return payload
    return _apply_search_disclosure(policy, payload)


_TRUSTED_LOCAL_COMPAT_TIERS = frozenset({
    "RESTRICTED",
    "LOCAL",
    "LOCAL_CODEX",
    "TRUSTED_LOCAL",
})


def _can_apply_trusted_local_config(policy: object) -> bool:
    if not isinstance(policy, PersonalMcpSessionPolicy):
        return False
    checks = (
        policy.has_any_library_access(),
        not policy.has_any_management_capability(),
        policy.client_tier in _TRUSTED_LOCAL_COMPAT_TIERS,
    )
    return all(checks)


def apply_trusted_local_capabilities(
    policy: PersonalMcpSessionPolicy,
    capabilities: tuple[bool, bool, bool],
) -> PersonalMcpSessionPolicy:
    """Apply explicit trusted local capability flags without widening explicit or non-local policies."""
    if not _can_apply_trusted_local_config(policy):
        return policy
    allow_mgmt, allow_read, allow_write = (flag is True for flag in capabilities)
    if not any((allow_mgmt, allow_read, allow_write)):
        return policy
    return replace(
        policy,
        allow_library_management=allow_mgmt,
        allow_collection_read=allow_read,
        allow_collection_write=allow_write,
    )
