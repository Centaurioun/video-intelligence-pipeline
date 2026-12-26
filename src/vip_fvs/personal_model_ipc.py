"""Versioned, bounded AF_UNIX wire contracts for a personal model owner.

This module defines framing and values only. Socket ownership, admission,
supervision, scheduling, and model execution belong to later CP04 work.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import base64
from enum import Enum
import json
import math
import re
import select
import socket
import struct
import time
from typing import Any, Mapping
import uuid


CURRENT_PROTOCOL_VERSION = 2
MAX_FRAME_BYTES = 1_048_576
PRODUCTION_BODY_LIMIT = 24 * 1024 * 1024 - 4
MAX_TEXTS_PER_REQUEST = 128
MAX_TEXT_BYTES = 1_024
MAX_VIDEOS_PER_REQUEST = 4
MAX_FRAMES_PER_VIDEO = 16
MAX_FRAME_PAYLOAD_BYTES = 8_192
MAX_VIDEO_PAYLOAD_BYTES = 512 * 1024
MAX_DEADLINE_MONOTONIC_NS = (1 << 63) - 1
_HEADER = struct.Struct("!I")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class FrameError(ValueError):
    """A frame is malformed, incomplete, too large, or missed its deadline."""


def _json_bytes(value: Mapping[str, Any]) -> bytes:
    try:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True,
                          allow_nan=False).encode("utf-8", "strict")
    except (TypeError, ValueError, UnicodeError) as exc:
        raise FrameError("PERSONAL_MODEL_IPC_JSON_INVALID") from exc


def encode_frame(value: Mapping[str, Any], *, production: bool = False) -> bytes:
    """Encode one JSON object with a four-byte network-order length prefix."""
    if not isinstance(value, Mapping):
        raise FrameError("PERSONAL_MODEL_IPC_OBJECT_REQUIRED")
    version = value.get("protocol_version")
    if type(version) is not int or version != CURRENT_PROTOCOL_VERSION:
        raise FrameError("PERSONAL_MODEL_IPC_VERSION_UNSUPPORTED")
    body = _json_bytes(value)
    if not body or len(body) > (PRODUCTION_BODY_LIMIT if production else MAX_FRAME_BYTES):
        raise FrameError("PERSONAL_MODEL_IPC_FRAME_OVERSIZED")
    return _HEADER.pack(len(body)) + body


def _parse_json(body: bytes) -> dict[str, Any]:
    try:
        value = json.loads(body.decode("utf-8", "strict"), parse_constant=lambda _x: (_ for _ in ()).throw(ValueError()))
    except (UnicodeError, ValueError, json.JSONDecodeError) as exc:
        raise FrameError("PERSONAL_MODEL_IPC_JSON_INVALID") from exc
    if type(value) is not dict:
        raise FrameError("PERSONAL_MODEL_IPC_OBJECT_REQUIRED")
    version = value.get("protocol_version")
    if type(version) is not int or version != CURRENT_PROTOCOL_VERSION:
        raise FrameError("PERSONAL_MODEL_IPC_VERSION_UNSUPPORTED")
    return value


def decode_frame(frame: bytes) -> dict[str, Any]:
    """Decode exactly one complete frame, rejecting trailing or truncated bytes."""
    if type(frame) is not bytes or len(frame) < _HEADER.size:
        raise FrameError("PERSONAL_MODEL_IPC_FRAME_INCOMPLETE")
    (size,) = _HEADER.unpack(frame[:_HEADER.size])
    if size < 1 or size > MAX_FRAME_BYTES:
        raise FrameError("PERSONAL_MODEL_IPC_FRAME_OVERSIZED")
    if len(frame) != _HEADER.size + size:
        raise FrameError("PERSONAL_MODEL_IPC_FRAME_INCOMPLETE")
    return _parse_json(frame[_HEADER.size:])


def _read_exact(sock: socket.socket, size: int, deadline: float) -> bytes:
    chunks = bytearray()
    while len(chunks) < size:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise FrameError("PERSONAL_MODEL_IPC_DEADLINE_EXCEEDED")
        try:
            readable, _, _ = select.select([sock], [], [], remaining)
        except (OSError, ValueError) as exc:
            raise FrameError("PERSONAL_MODEL_IPC_SOCKET_FAILED") from exc
        if not readable:
            raise FrameError("PERSONAL_MODEL_IPC_DEADLINE_EXCEEDED")
        try:
            chunk = sock.recv(size - len(chunks))
        except OSError as exc:
            raise FrameError("PERSONAL_MODEL_IPC_SOCKET_FAILED") from exc
        if not chunk:
            raise FrameError("PERSONAL_MODEL_IPC_EOF")
        chunks.extend(chunk)
    return bytes(chunks)


def read_frame(sock: socket.socket, *, timeout: float, production: bool = False) -> dict[str, Any]:
    """Read one frame under a single monotonic deadline, including partial reads."""
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be a positive finite number")
    deadline = time.monotonic() + float(timeout)
    header = _read_exact(sock, _HEADER.size, deadline)
    (size,) = _HEADER.unpack(header)
    if size < 1 or size > (PRODUCTION_BODY_LIMIT if production else MAX_FRAME_BYTES):
        raise FrameError("PERSONAL_MODEL_IPC_FRAME_OVERSIZED")
    return _parse_json(_read_exact(sock, size, deadline))


def _text(value: Any, field: str, *, limit: int = 256) -> str:
    if type(value) is not str or not value or len(value.encode("utf-8", "strict")) > limit:
        raise ValueError(f"{field} is invalid")
    return value


@dataclass(frozen=True)
class ReleaseIdentity:
    """Immutable model/runtime release pinned by an owner and its clients."""

    release_id: str
    revision: str
    profile_fingerprint: str

    def __post_init__(self) -> None:
        _text(self.release_id, "release_id", limit=128)
        _text(self.revision, "revision", limit=128)
        if type(self.profile_fingerprint) is not str or not _SHA256_RE.fullmatch(self.profile_fingerprint):
            raise ValueError("profile_fingerprint must be lowercase SHA-256")

    @property
    def production_images(self) -> bool:
        return self.release_id.startswith("personal-rgb-v1-")

    def to_wire(self) -> dict[str, str]:
        return {"release_id": self.release_id, "revision": self.revision,
                "profile_fingerprint": self.profile_fingerprint}

    @classmethod
    def from_wire(cls, value: Any) -> ReleaseIdentity:
        if type(value) is not dict or set(value) != {"release_id", "revision", "profile_fingerprint"}:
            raise ValueError("release identity shape is invalid")
        return cls(**value)


class Operation(str, Enum):
    EMBED_TEXTS = "EMBED_TEXTS"
    EMBED_VIDEOS = "EMBED_VIDEOS"
    CANCEL = "CANCEL"
    HEALTH = "HEALTH"
    SHUTDOWN = "SHUTDOWN"
    EMERGENCY_STOP = "EMERGENCY_STOP"


class ResponseStatus(str, Enum):
    OK = "OK"
    REFUSED = "REFUSED"
    ERROR = "ERROR"


class LifecycleState(str, Enum):
    STARTING = "STARTING"
    READY = "READY"
    DRAINING = "DRAINING"
    STOPPED = "STOPPED"
    FAILED = "FAILED"


def _decode_b64_frame(encoded: object, frame_limit: int) -> bytes:
    if type(encoded) is not str or len(encoded) > ((frame_limit + 2) // 3) * 4:
        raise ValueError("video frame payload is invalid")
    try:
        decoded = base64.b64decode(encoded, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise ValueError("video frame payload is invalid") from exc
    if not decoded or len(decoded) > frame_limit:
        raise ValueError("video frame payload is invalid")
    return decoded


def _decode_validated_frame(encoded: object, frame_limit: int, production: bool,
                            verified_staged: bool) -> int:
    decoded = _decode_b64_frame(encoded, frame_limit)
    if base64.b64encode(decoded).decode("ascii") != encoded:
        raise ValueError("video frame payload is invalid")
    if production and not verified_staged:
        from .personal_production import _validate_png_chunks
        _validate_png_chunks(decoded)
    return len(decoded)


def _video_payload_limits(production: bool) -> tuple[int, int, int, int]:
    if production:
        window_limit = 4 << 20
        return 1 << 20, 4, window_limit, MAX_VIDEOS_PER_REQUEST * window_limit
    return MAX_FRAME_PAYLOAD_BYTES, MAX_FRAMES_PER_VIDEO, 4 << 20, MAX_VIDEO_PAYLOAD_BYTES


def _validate_video_window(video: object, limits: tuple[int, int, int],
                           production: bool, verified_staged: bool) -> int:
    frame_limit, max_frames, window_limit = limits
    if type(video) is not tuple or not 1 <= len(video) <= max_frames:
        raise ValueError("video frame batch is invalid")
    window_bytes = 0
    for encoded in video:
        window_bytes += _decode_validated_frame(encoded, frame_limit, production, verified_staged)
        if production and window_bytes > window_limit:
            raise ValueError("video payload batch is too large")
    return window_bytes


def _validate_video_payloads(video_payloads: object, production: bool, verified_staged: bool) -> None:
    if type(video_payloads) is not tuple or len(video_payloads) > MAX_VIDEOS_PER_REQUEST:
        raise ValueError("video batch is invalid")
    frame_limit, max_frames, window_limit, batch_limit = _video_payload_limits(production)
    limits = (frame_limit, max_frames, window_limit)
    decoded_total = 0
    for video in video_payloads:
        decoded_total += _validate_video_window(video, limits, production, verified_staged)
        if decoded_total > batch_limit:
            raise ValueError("video payload batch is too large")


@dataclass(frozen=True)
class Request:
    request_id: str
    client_id: str
    release: ReleaseIdentity
    operation: Operation
    deadline_monotonic_ns: int
    texts: tuple[str, ...] = ()
    target_request_id: str | None = None
    cancellation_capability: str | None = field(default=None, repr=False)
    video_payloads: tuple[tuple[str, ...], ...] = field(default=(), repr=False)
    verified_staged_frames: bool = field(default=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        try:
            uuid.UUID(self.request_id)
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("request_id must be a UUID") from exc
        _text(self.client_id, "client_id", limit=128)
        if not isinstance(self.release, ReleaseIdentity) or not isinstance(self.operation, Operation):
            raise ValueError("release and operation must be typed values")
        if (type(self.deadline_monotonic_ns) is not int or not 0 < self.deadline_monotonic_ns
                <= MAX_DEADLINE_MONOTONIC_NS):
            raise ValueError("deadline_monotonic_ns must be a positive signed 64-bit integer")
        if type(self.texts) is not tuple or len(self.texts) > MAX_TEXTS_PER_REQUEST:
            raise ValueError("texts must be a bounded tuple")
        if (type(self.cancellation_capability) is not str
                or not re.fullmatch(r"[0-9a-f]{64}", self.cancellation_capability)):
            raise ValueError("cancellation_capability must be 256-bit lowercase hex")
        for item in self.texts:
            if type(item) is not str or not item:
                raise ValueError("text is invalid")
            try:
                encoded_len = len(item.encode("utf-8", "strict"))
            except UnicodeError as exc:
                raise ValueError("text is invalid") from exc
            if encoded_len > MAX_TEXT_BYTES:
                raise ValueError("PERSONAL_MODEL_TEXT_TOO_LONG")
        _validate_video_payloads(
            self.video_payloads, self.release.production_images, self.verified_staged_frames
        )
        if self.operation is Operation.EMBED_TEXTS and not self.texts:
            raise ValueError("EMBED_TEXTS requires text")
        if self.operation is Operation.EMBED_VIDEOS and not self.video_payloads:
            raise ValueError("EMBED_VIDEOS requires video payloads")
        if self.operation is not Operation.EMBED_TEXTS and self.texts:
            raise ValueError("texts are only valid for EMBED_TEXTS")
        if self.operation is not Operation.EMBED_VIDEOS and self.video_payloads:
            raise ValueError("video payloads are only valid for EMBED_VIDEOS")
        if self.operation is Operation.CANCEL:
            if self.target_request_id is None:
                raise ValueError("CANCEL requires target_request_id")
            try:
                uuid.UUID(self.target_request_id)
            except (ValueError, TypeError, AttributeError) as exc:
                raise ValueError("target_request_id must be a UUID") from exc
        elif self.target_request_id is not None:
            raise ValueError("target_request_id is only valid for CANCEL")

    def to_wire(self) -> dict[str, Any]:
        value = {"protocol_version": CURRENT_PROTOCOL_VERSION, "kind": "request",
                "request_id": self.request_id, "client_id": self.client_id,
                "release": self.release.to_wire(), "operation": self.operation.value,
                "deadline_monotonic_ns": self.deadline_monotonic_ns,
                "texts": list(self.texts), "target_request_id": self.target_request_id,
                "cancellation_capability": self.cancellation_capability}
        if self.video_payloads:
            value["video_payloads"] = [list(video) for video in self.video_payloads]
        return value

    @classmethod
    def from_wire(cls, value: Any) -> Request:
        expected = {"protocol_version", "kind", "request_id", "client_id", "release", "operation",
                    "deadline_monotonic_ns", "texts", "target_request_id", "cancellation_capability"}
        if type(value) is not dict or set(value) not in (expected, expected | {"video_payloads"}):
            raise ValueError("request shape is invalid")
        if type(value["protocol_version"]) is not int or value["protocol_version"] != CURRENT_PROTOCOL_VERSION:
            raise ValueError("request protocol version is unsupported")
        if value["kind"] != "request" or type(value["texts"]) is not list:
            raise ValueError("request kind or texts shape is invalid")
        raw_videos = value.get("video_payloads", [])
        if type(raw_videos) is not list or any(type(video) is not list for video in raw_videos):
            raise ValueError("request video payload shape is invalid")
        try:
            operation = Operation(value["operation"])
        except (TypeError, ValueError) as exc:
            raise ValueError("request operation is unsupported") from exc
        return cls(
            request_id=value["request_id"], client_id=value["client_id"],
            release=ReleaseIdentity.from_wire(value["release"]), operation=operation,
            deadline_monotonic_ns=value["deadline_monotonic_ns"], texts=tuple(value["texts"]),
            target_request_id=value["target_request_id"],
            cancellation_capability=value["cancellation_capability"],
            video_payloads=tuple(tuple(video) for video in raw_videos),
        )


@dataclass(frozen=True)
class Response:
    request_id: str
    release: ReleaseIdentity
    status: ResponseStatus
    lifecycle: LifecycleState
    result: Mapping[str, Any] | None = None
    error_code: str | None = None

    def __post_init__(self) -> None:
        try:
            uuid.UUID(self.request_id)
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("request_id must be a UUID") from exc
        if not isinstance(self.release, ReleaseIdentity) or not isinstance(self.status, ResponseStatus):
            raise ValueError("release and status must be typed values")
        if not isinstance(self.lifecycle, LifecycleState):
            raise ValueError("lifecycle must be a typed value")
        if self.result is not None:
            if not isinstance(self.result, Mapping):
                raise ValueError("result must be a mapping")
            _json_bytes(self.result)
        if self.error_code is not None:
            _text(self.error_code, "error_code", limit=128)
        if self.status is ResponseStatus.ERROR and self.error_code is None:
            raise ValueError("ERROR response requires error_code")

    def to_wire(self) -> dict[str, Any]:
        return {"protocol_version": CURRENT_PROTOCOL_VERSION, "kind": "response",
                "request_id": self.request_id, "release": self.release.to_wire(),
                "status": self.status.value, "lifecycle": self.lifecycle.value,
                "result": dict(self.result) if self.result is not None else None,
                "error_code": self.error_code}

    @classmethod
    def from_wire(cls, value: Any) -> Response:
        expected = {"protocol_version", "kind", "request_id", "release", "status", "lifecycle",
                    "result", "error_code"}
        if type(value) is not dict or set(value) != expected:
            raise ValueError("response shape is invalid")
        if type(value["protocol_version"]) is not int or value["protocol_version"] != CURRENT_PROTOCOL_VERSION:
            raise ValueError("response protocol version is unsupported")
        if value["kind"] != "response":
            raise ValueError("response kind is invalid")
        try:
            status = ResponseStatus(value["status"])
            lifecycle = LifecycleState(value["lifecycle"])
        except (TypeError, ValueError) as exc:
            raise ValueError("response status or lifecycle is unsupported") from exc
        return cls(value["request_id"], ReleaseIdentity.from_wire(value["release"]), status,
                   lifecycle, value["result"], value["error_code"])
