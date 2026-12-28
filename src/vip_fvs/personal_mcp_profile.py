"""Startup client profile parsing, scope, and disclosure policy for Personal MCP."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from .personal_library_registry import LibraryId

PROFILE_CLOUD_OPAQUE = "cloud-opaque"
PROFILE_LOCAL_TRUSTED = "local-trusted"
VALID_CLIENT_PROFILES = frozenset({PROFILE_CLOUD_OPAQUE, PROFILE_LOCAL_TRUSTED})
DEFAULT_CLIENT_PROFILE = PROFILE_CLOUD_OPAQUE
_VALID_MODES = frozenset({"desktop", "mcp", "owner"})


@dataclass(frozen=True)
class PersonalMcpClientProfile:
    """Immutable startup policy binding a single-client Personal MCP stdio process."""

    name: str = DEFAULT_CLIENT_PROFILE
    allowed_libraries: frozenset[str] = frozenset()

    @property
    def is_local_trusted(self) -> bool:
        return self.name == PROFILE_LOCAL_TRUSTED

    @property
    def redact_paths(self) -> bool:
        return self.name == PROFILE_CLOUD_OPAQUE

    @property
    def has_authorization(self) -> bool:
        return self.is_local_trusted or bool(self.allowed_libraries)


def _validate_library_ids(library_ids: Iterable[str]) -> frozenset[str]:
    validated: list[str] = []
    for raw_id in library_ids:
        if type(raw_id) is not str:
            raise ValueError("IDENTITY_INVALID")
        validated.append(LibraryId(raw_id).value)
    return frozenset(validated)


def build_client_profile(
    name: str = DEFAULT_CLIENT_PROFILE,
    allowed_libraries: Iterable[str] = (),
) -> PersonalMcpClientProfile:
    """Validate and construct a startup Personal MCP client profile."""
    if type(name) is not str or name not in VALID_CLIENT_PROFILES:
        raise ValueError("MCP_CLIENT_PROFILE_INVALID")
    return PersonalMcpClientProfile(
        name=name,
        allowed_libraries=_validate_library_ids(allowed_libraries),
    )


def normalize_client_profile(
    profile: PersonalMcpClientProfile | None,
) -> PersonalMcpClientProfile:
    """Return a validated profile, defaulting to fail-closed cloud-opaque."""
    if profile is None:
        return PersonalMcpClientProfile()
    if type(profile) is not PersonalMcpClientProfile:
        raise ValueError("MCP_CLIENT_PROFILE_INVALID")
    return build_client_profile(profile.name, profile.allowed_libraries)


def require_startup_authorization(profile: PersonalMcpClientProfile) -> None:
    """Refuse startup without an explicit allowlist or local-trusted profile."""
    if not profile.has_authorization:
        raise ValueError("LIBRARY_UNAUTHORIZED")


def prepare_surface_client_profile(
    mode: str,
    client_profile: PersonalMcpClientProfile | None,
) -> PersonalMcpClientProfile | None:
    """Validate startup MCP profile before opening surface stores."""
    if mode != "mcp":
        return None
    profile = normalize_client_profile(client_profile)
    require_startup_authorization(profile)
    return profile


def _matches_option(token: str, prefix: str) -> bool:
    return token == prefix or token.startswith(f"{prefix}=")


def _consume_option_value(
    tokens: Sequence[str],
    index: int,
    prefix: str,
) -> tuple[str, int]:
    token = tokens[index]
    if token.startswith(f"{prefix}="):
        return token.split("=", 1)[1], index + 1
    if index + 1 >= len(tokens):
        raise ValueError("INVALID_PRODUCTION_SURFACE")
    return tokens[index + 1], index + 2


def _parse_single_mcp_flag(
    tokens: Sequence[str],
    index: int,
) -> tuple[str, str, int]:
    token = tokens[index]
    if _matches_option(token, "--client-profile"):
        value, next_idx = _consume_option_value(tokens, index, "--client-profile")
        return "profile", value, next_idx
    if _matches_option(token, "--allow-library"):
        value, next_idx = _consume_option_value(tokens, index, "--allow-library")
        return "library", value, next_idx
    raise ValueError("INVALID_PRODUCTION_SURFACE")


def _parse_mcp_flags(tokens: Sequence[str]) -> PersonalMcpClientProfile:
    profile_name = DEFAULT_CLIENT_PROFILE
    allow_libraries: list[str] = []
    idx = 0
    while idx < len(tokens):
        kind, value, idx = _parse_single_mcp_flag(tokens, idx)
        if kind == "profile":
            profile_name = value
        else:
            allow_libraries.append(value)
    profile = build_client_profile(profile_name, allow_libraries)
    require_startup_authorization(profile)
    return profile


def _validate_non_mcp_argv(argv: Sequence[str]) -> tuple[str, None]:
    if len(argv) != 1:
        raise ValueError("INVALID_PRODUCTION_SURFACE")
    return argv[0], None


def parse_personal_delivery_argv(
    argv: Sequence[str],
) -> tuple[str, PersonalMcpClientProfile | None]:
    """Parse personal_delivery CLI arguments into (mode, client_profile)."""
    if not argv:
        raise ValueError("INVALID_PRODUCTION_SURFACE")
    mode = argv[0]
    if mode not in _VALID_MODES:
        raise ValueError("INVALID_PRODUCTION_SURFACE")
    if mode == "mcp":
        return mode, _parse_mcp_flags(argv[1:])
    return _validate_non_mcp_argv(argv)


def _is_library_allowed(library_id: str, profile: PersonalMcpClientProfile) -> bool:
    if profile.allowed_libraries:
        return library_id in profile.allowed_libraries
    return profile.is_local_trusted


def _authorized_library_id(
    item: object,
    restore_fn: Callable[[object], bool],
    profile: PersonalMcpClientProfile,
) -> str | None:
    library_id = getattr(item, "library_id", None)
    if not isinstance(library_id, str):
        return None
    if not _is_library_allowed(library_id, profile):
        return None
    return library_id if restore_fn(item) else None


def resolve_authorized_library_ids(
    items: Iterable[object],
    restore_fn: Callable[[object], bool],
    profile: PersonalMcpClientProfile,
) -> list[str]:
    """Return authorized, restored library IDs under the startup client profile."""
    if not profile.has_authorization:
        return []
    authorized: list[str] = []
    for item in items:
        library_id = _authorized_library_id(item, restore_fn, profile)
        if library_id is not None:
            authorized.append(library_id)
    return authorized


def _redact_hit(hit: object) -> object:
    if not isinstance(hit, dict):
        return hit
    return {key: value for key, value in hit.items() if key != "relative_path"}


def _redact_hits(hits: list[object]) -> list[object]:
    return [_redact_hit(hit) for hit in hits]


def _extract_hits(payload: object) -> list[object] | None:
    if not isinstance(payload, dict):
        return None
    hits = payload.get("hits")
    return hits if isinstance(hits, list) else None


def apply_disclosure_policy(
    operation: str,
    payload: object,
    profile: PersonalMcpClientProfile,
) -> object:
    """Redact relative_path on search payloads for cloud-opaque clients."""
    if operation != "library_search":
        return payload
    if not profile.redact_paths:
        return payload
    hits = _extract_hits(payload)
    if hits is None:
        return payload
    return dict(payload, hits=_redact_hits(hits))
