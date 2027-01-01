"""Opaque cursor encoding and validation for paginated personal MCP tools."""
from __future__ import annotations

import base64
import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any

from gate0.canonical_json import canonical_bytes

MAX_CURSOR_BYTES = 512
DEFAULT_LIST_LIMIT = 50
CURSOR_ERROR_CODES = frozenset({
    "LIBRARY_CURSOR_INVALID",
    "LIBRARY_CURSOR_MISMATCH",
    "LIBRARY_CURSOR_STALE",
    "BRIDGE_ARGUMENTS_INVALID",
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
    expand_terms: bool = False

    def digest(self) -> str:
        payload = {
            "operation": self.operation,
            "client_id": self.client_id,
            "scope": list(self.scope),
            "library_id": self.library_id,
            "query": self.query,
            "mode": self.mode,
        }
        if self.expand_terms:
            from .terminology_catalog import CATALOG_VERSION

            payload["terminology_catalog_version"] = CATALOG_VERSION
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


def _hit_signature(hit: dict[str, Any]) -> list[Any]:
    return [
        hit["library_id"],
        hit["generation"],
        hit["occurrence_id"],
        hit["window_fingerprint"],
    ]


def collection_list_generation(collections: list[dict[str, Any]]) -> str:
    """Compute a deterministic snapshot generation for authorized visible collections."""
    rows = [
        [
            item["collection_id"],
            item["title"],
            [_hit_signature(hit) for hit in item.get("hits", ())],
        ]
        for item in collections
    ]
    return hashlib.sha256(canonical_bytes({"collections": rows})).hexdigest()


def folder_list_generation(folders: list[str]) -> str:
    """Compute a deterministic snapshot generation for a sorted folder alias list."""
    return hashlib.sha256(canonical_bytes({"folders": folders})).hexdigest()


def _all_registered_scope(db: object) -> tuple[str, ...]:
    if not hasattr(db, "libraries"):
        return ("*",)
    return ("*", *sorted(item.library_id for item in db.libraries()))


def _is_single_root_item(policy: object, service: object, item: object) -> bool:
    if not policy.allows_library(item.library_id):
        return False
    if str(item.root_path) != str(getattr(service, "allowed", "")):
        return False
    is_authorized = getattr(service, "is_authorized", None)
    return not callable(is_authorized) or bool(is_authorized(item))


def _single_root_scope(policy: object, db: object, service: object) -> tuple[str, ...]:
    if not hasattr(db, "libraries"):
        return ()
    return tuple(sorted(
        item.library_id
        for item in db.libraries()
        if _is_single_root_item(policy, service, item)
    ))


def _folder_scope(policy: object, db: object, service: object = None) -> tuple[str, ...]:
    if policy is None:
        return ()
    if getattr(service, "allowed", None) is not None:
        return _single_root_scope(policy, db, service)
    if getattr(policy, "allow_all_registered", False):
        return _all_registered_scope(db)
    return tuple(sorted(getattr(policy, "allowed_library_ids", ())))


def folder_list_page(
    manager: Any,
    db: object,
    folders: dict[str, Any],
    args: dict[str, Any],
) -> dict[str, Any]:
    """Paginate configured folder aliases with an opaque generation-bound cursor."""
    if set(args) - _FOLDER_LIST_KEYS:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    request = parse_page_request(args.get("limit", DEFAULT_LIST_LIMIT), args.get("cursor"))
    names = sorted(folders)
    context = CursorContext(
        operation="library_folders",
        client_id=resolve_client_id(
            getattr(manager.service, "client", None),
            getattr(manager.policy, "session_id", None),
        ),
        scope=_folder_scope(manager.policy, db, manager.service),
    )
    page = paginate_items(names, context, folder_list_generation(names), request)
    return {
        "status": "OK",
        "folders": page["items"],
        "next_cursor": page["next_cursor"],
        "has_more": page["has_more"],
        "total": page["total"],
    }


@dataclass(frozen=True)
class PageRequest:
    """Validated pagination parameters for cursor-based list operations."""

    limit: int = DEFAULT_LIST_LIMIT
    cursor: object = None


def parse_page_request(
    limit: object = DEFAULT_LIST_LIMIT,
    cursor: object = None,
) -> PageRequest:
    """Validate optional limit (1..100) and cursor parameters."""
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return PageRequest(limit=limit, cursor=cursor)


def cursor_error_code(exc: BaseException) -> str | None:
    """Extract an exact governed cursor/pagination error code from a ValueError."""
    if type(exc) is not ValueError or len(exc.args) != 1:
        return None
    code = exc.args[0]
    return code if type(code) is str and code in CURSOR_ERROR_CODES else None


def paginate_items(
    items: list[Any],
    context: CursorContext,
    generation: str,
    request: PageRequest,
) -> dict[str, Any]:
    """Slice items using a validated generation-bound opaque cursor."""
    total = len(items)
    offset = 0
    if request.cursor is not None:
        decoded = decode_and_validate_cursor(request.cursor, context)
        validate_cursor_generation(decoded, generation, total)
        offset = decoded.offset
    page = items[offset:offset + request.limit]
    next_offset = offset + len(page)
    has_more = bool(page) and next_offset < total
    next_cursor = encode_cursor(context, generation, next_offset) if has_more else None
    return {
        "items": page,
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
