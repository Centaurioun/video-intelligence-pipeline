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
_CURSOR_VERSION = 1
_CURSOR_KEYS = frozenset({"v", "offset", "ctx", "gen"})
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
