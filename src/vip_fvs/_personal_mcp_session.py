"""Per-session authorization and disclosure policy for Personal MCP stdio."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

_TRUSTED_LOCAL_CLIENT_TIER = "TRUSTED_LOCAL"
_PERSONAL_MANAGEMENT_OPS = frozenset({
    "library_folders",
    "library_register",
    "library_index",
    "library_cancel",
    "library_retry",
})
_PERSONAL_COLLECTION_OPS = frozenset({
    "collection_list",
    "collection_detail",
    "collection_save",
})
_PERSONAL_LIBRARY_TARGET_OPS = frozenset({
    "library_status",
    "library_search",
    "library_inspect_frame",
    "library_open_moment",
    "library_index",
    "library_cancel",
    "library_retry",
})
_PERSONAL_MULTI_LIBRARY_TARGET_OPS = frozenset({
    "library_shortlist",
    "collection_save",
})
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


def _validate_policy_flags(
    allow_relative_path: object,
    allow_frame_bytes: object,
    allow_all_registered: object,
) -> None:
    flags = (allow_relative_path, allow_frame_bytes, allow_all_registered)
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

    def __post_init__(self) -> None:
        session_id = _validate_token(self.session_id, _MAX_SESSION_ID_LEN)
        client_tier = _validate_token(self.client_tier, _MAX_CLIENT_TIER_LEN)
        library_ids = _normalize_library_ids(self.allowed_library_ids)
        _validate_policy_flags(
            self.allow_relative_path,
            self.allow_frame_bytes,
            self.allow_all_registered,
        )
        if self.allow_all_registered and library_ids:
            raise ValueError("PERSONAL_MCP_SESSION_POLICY_INVALID")
        object.__setattr__(self, "session_id", session_id)
        object.__setattr__(self, "client_tier", client_tier)
        object.__setattr__(self, "allowed_library_ids", library_ids)

    def allows_library(self, library_id: object) -> bool:
        if type(library_id) is not str or not library_id:
            return False
        if self.allow_all_registered:
            return True
        return library_id in self.allowed_library_ids

    def filter_library_ids(self, candidate_ids: Iterable[str]) -> tuple[str, ...]:
        if self.allow_all_registered:
            return tuple(candidate_ids)
        return tuple(lib_id for lib_id in candidate_ids if lib_id in self.allowed_library_ids)

    def has_any_library_access(self) -> bool:
        return self.allow_all_registered or bool(self.allowed_library_ids)


def policy_error_payload(operation: str, code: str) -> dict[str, object]:
    payload: dict[str, object] = {"status": "ERROR", "error_code": code}
    if operation == "library_search":
        payload["hits"] = []
    return payload


def allows_trusted_management(policy: object) -> bool:
    if not isinstance(policy, PersonalMcpSessionPolicy):
        return False
    return (
        policy.client_tier == _TRUSTED_LOCAL_CLIENT_TIER
        and policy.allow_all_registered is True
    )


def _check_single_library_id(
    policy: PersonalMcpSessionPolicy,
    operation: str,
    library_id: object,
) -> dict[str, object] | None:
    if type(library_id) is not str or not library_id:
        return policy_error_payload(operation, "BRIDGE_ARGUMENTS_INVALID")
    if not policy.allows_library(library_id):
        return policy_error_payload(operation, "LIBRARY_UNAUTHORIZED")
    return None


def _validate_target_library(
    policy: PersonalMcpSessionPolicy,
    operation: str,
    args: Mapping[str, object],
) -> dict[str, object] | None:
    return _check_single_library_id(policy, operation, args.get("library_id"))


def _validate_target_library_ids(
    policy: PersonalMcpSessionPolicy,
    operation: str,
    args: Mapping[str, object],
) -> dict[str, object] | None:
    library_ids = args.get("library_ids")
    if not isinstance(library_ids, (list, tuple)) or not library_ids:
        return policy_error_payload(operation, "BRIDGE_ARGUMENTS_INVALID")
    for library_id in library_ids:
        err = _check_single_library_id(policy, operation, library_id)
        if err is not None:
            return err
    return None


def _validate_target_scope(
    policy: PersonalMcpSessionPolicy,
    operation: str,
    args: Mapping[str, object],
) -> dict[str, object] | None:
    if operation in _PERSONAL_LIBRARY_TARGET_OPS:
        return _validate_target_library(policy, operation, args)
    if operation in _PERSONAL_MULTI_LIBRARY_TARGET_OPS:
        return _validate_target_library_ids(policy, operation, args)
    return None


def _validate_trusted_tier(
    policy: PersonalMcpSessionPolicy,
    operation: str,
) -> dict[str, object] | None:
    if allows_trusted_management(policy):
        return None
    if operation in _PERSONAL_MANAGEMENT_OPS:
        return policy_error_payload(operation, "LIBRARY_SCOPE_DENIED")
    if operation in _PERSONAL_COLLECTION_OPS:
        return policy_error_payload(operation, "COLLECTION_ACCESS_DENIED")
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
    target_err = _validate_target_scope(policy, operation, args)
    if target_err is not None:
        return target_err
    return _validate_trusted_tier(policy, operation)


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
