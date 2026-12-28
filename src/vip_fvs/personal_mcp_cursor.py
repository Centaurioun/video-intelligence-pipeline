"""Opaque cursor encoding and validation for paginated personal MCP tools."""
from __future__ import annotations

import base64
import hashlib
import json
import re
from dataclasses import dataclass

from gate0.canonical_json import canonical_bytes

MAX_CURSOR_BYTES = 512
DEFAULT_LIST_LIMIT = 50
CURSOR_ERROR_CODES = frozenset({
    "LIBRARY_CURSOR_INVALID",
    "LIBRARY_CURSOR_MISMATCH",
    "LIBRARY_CURSOR_STALE",
})
_CURSOR_VERSION = 1
_CURSOR_KEYS = frozenset({"v", "offset", "ctx", "gen"})
_FOLDER_LIST_KEYS = frozenset({"limit", "cursor"})
_DIGEST_RE = re.compile(r"[0-9a-f]{64}\Z")


@dataclass(frozen=True)
class CursorContext:
    """Binding attributes that must remain invariant across cursor pages."""

    operation: str
    client_id: str
    scope: tuple[str, ...]
    library_id: str = ""
    query: str = ""
    mode: str = ""

    def digest(self) -> str:
        payload = {
            "operation": self.operation,
            "client_id": self.client_id,
            "scope": list(self.scope),
            "library_id": self.library_id,
            "query": self.query,
            "mode": self.mode,
        }
        return hashlib.sha256(canonical_bytes(payload)).hexdigest()


@dataclass(frozen=True)
class DecodedCursor:
    """Validated structural fields extracted from an opaque pagination cursor."""

    offset: int
    context_digest: str
    generation_digest: str


def resolve_client_id(client: object, explicit_client_id: str | None = None) -> str:
    """Resolve a deterministic client identity for cursor binding."""
    if type(explicit_client_id) is str and explicit_client_id.strip():
        return explicit_client_id.strip()
    attr = getattr(client, "client_id", None)
    if type(attr) is str and attr.strip():
        return attr.strip()
    if client is not None:
        return f"instance:{id(client)}"
    return "anonymous"


def generation_digest(generation: str) -> str:
    """Hash a generation token so cursors remain opaque."""
    return hashlib.sha256(canonical_bytes({"generation": generation})).hexdigest()


def library_list_generation(libraries: list[dict[str, str]]) -> str:
    """Compute a deterministic snapshot generation for an authorized library list."""
    rows = [[item["library_id"], item["name"]] for item in libraries]
    return hashlib.sha256(canonical_bytes({"libraries": rows})).hexdigest()


def collection_list_generation(rows: list[tuple[str, str, str, int]]) -> str:
    """Compute a deterministic snapshot generation for authorized collection summaries."""
    payload = [[col_id, title, updated_at, count] for col_id, title, updated_at, count in rows]
    return hashlib.sha256(canonical_bytes({"collections": payload})).hexdigest()


def folder_list_generation(folders: list[str]) -> str:
    """Compute a deterministic snapshot generation for configured folder aliases."""
    return hashlib.sha256(canonical_bytes({"folders": folders})).hexdigest()


@dataclass(frozen=True)
class CursorPageRequest:
    """Validated pagination parameters for cursor-backed in-memory slicing."""

    limit: int
    cursor: object
    context: CursorContext
    generation: str


def _resolve_cursor_offset(request: CursorPageRequest, total: int) -> int:
    if request.cursor is None:
        return 0
    decoded = decode_and_validate_cursor(request.cursor, request.context)
    validate_cursor_generation(decoded, request.generation, total)
    return decoded.offset


def paginate_cursor_items(
    items: list[object],
    request: CursorPageRequest,
) -> tuple[list[object], str | None, bool, int]:
    """Slice a snapshot list using opaque cursor validation and generation checks."""
    if type(request.limit) is not int or not 1 <= request.limit <= 100:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    total = len(items)
    offset = _resolve_cursor_offset(request, total)
    page = items[offset:offset + request.limit]
    next_offset = offset + len(page)
    has_more = bool(page) and next_offset < total
    next_cursor = encode_cursor(request.context, request.generation, next_offset) if has_more else None
    return page, next_cursor, has_more, total


def _policy_cursor_scope(policy: object) -> tuple[str, ...]:
    if getattr(policy, "allow_all_registered", False):
        return ("__all__",)
    return tuple(sorted(getattr(policy, "allowed_library_ids", ())))


def _folder_cursor_scope(service: object, policy: object) -> tuple[str, ...]:
    if policy is not None:
        return _policy_cursor_scope(policy)
    allowed = getattr(service, "allowed", None)
    return (str(allowed),) if allowed is not None else ()


def list_folders_page(
    service: object,
    policy: object,
    folders: dict[str, object],
    args: dict[str, object],
) -> dict[str, object]:
    """Return a cursor-paginated response envelope for configured folder aliases."""
    if set(args) - _FOLDER_LIST_KEYS:
        return {"status": "ERROR", "error_code": "BRIDGE_ARGUMENTS_INVALID"}
    names = sorted(folders)
    context = CursorContext(
        operation="library_folders",
        client_id=resolve_client_id(
            getattr(service, "client", None),
            getattr(policy, "session_id", None),
        ),
        scope=_folder_cursor_scope(service, policy),
    )
    request = CursorPageRequest(
        limit=args.get("limit", DEFAULT_LIST_LIMIT),
        cursor=args.get("cursor"),
        context=context,
        generation=folder_list_generation(names),
    )
    try:
        page, next_cursor, has_more, total = paginate_cursor_items(names, request)
    except ValueError as exc:
        return {"status": "ERROR", "error_code": str(exc)}
    return {
        "status": "OK",
        "folders": page,
        "next_cursor": next_cursor,
        "has_more": has_more,
        "total": total,
    }


def encode_cursor(context: CursorContext, generation: str, offset: int) -> str:
    """Encode an opaque URL-safe base64 cursor bound to context and generation."""
    if type(offset) is not int or offset < 0:
        raise ValueError("LIBRARY_CURSOR_INVALID")
    payload = {
        "v": _CURSOR_VERSION,
        "offset": offset,
        "ctx": context.digest(),
        "gen": generation_digest(generation),
    }
    raw = canonical_bytes(payload)
    return base64.urlsafe_b64encode(raw).decode("ascii")


def _is_valid_version(value: object) -> bool:
    return type(value) is int and value == _CURSOR_VERSION


def _is_valid_offset(value: object) -> bool:
    return type(value) is int and value >= 0


def _is_valid_digest(value: object) -> bool:
    return type(value) is str and _DIGEST_RE.fullmatch(value) is not None


def _encode_cursor_bytes(cursor: object) -> bytes:
    if type(cursor) is not str or not cursor:
        raise ValueError("LIBRARY_CURSOR_INVALID")
    raw_bytes = cursor.encode("utf-8")
    if len(raw_bytes) > MAX_CURSOR_BYTES:
        raise ValueError("LIBRARY_CURSOR_INVALID")
    return raw_bytes


def _decode_cursor_json(cursor: object) -> dict[str, object]:
    raw_bytes = _encode_cursor_bytes(cursor)
    try:
        decoded_bytes = base64.urlsafe_b64decode(raw_bytes)
        data = json.loads(decoded_bytes.decode("utf-8"))
    except ValueError as exc:
        raise ValueError("LIBRARY_CURSOR_INVALID") from exc
    if type(data) is not dict or frozenset(data) != _CURSOR_KEYS:
        raise ValueError("LIBRARY_CURSOR_INVALID")
    return data


def _parse_cursor_payload(cursor: object) -> DecodedCursor:
    data = _decode_cursor_json(cursor)
    version, offset, ctx, gen = data["v"], data["offset"], data["ctx"], data["gen"]
    if not _is_valid_version(version):
        raise ValueError("LIBRARY_CURSOR_INVALID")
    if not _is_valid_offset(offset):
        raise ValueError("LIBRARY_CURSOR_INVALID")
    if not _is_valid_digest(ctx) or not _is_valid_digest(gen):
        raise ValueError("LIBRARY_CURSOR_INVALID")
    return DecodedCursor(offset=offset, context_digest=ctx, generation_digest=gen)


def decode_and_validate_cursor(cursor: object, context: CursorContext) -> DecodedCursor:
    """Decode an opaque cursor and verify its client/scope/query/mode binding."""
    decoded = _parse_cursor_payload(cursor)
    if decoded.context_digest != context.digest():
        raise ValueError("LIBRARY_CURSOR_MISMATCH")
    return decoded


def validate_cursor_generation(decoded: DecodedCursor, generation: str, total: int) -> None:
    """Verify that the cursor generation and offset still match current state."""
    if decoded.generation_digest != generation_digest(generation):
        raise ValueError("LIBRARY_CURSOR_STALE")
    if decoded.offset > 0 and decoded.offset >= total:
        raise ValueError("LIBRARY_CURSOR_STALE")
