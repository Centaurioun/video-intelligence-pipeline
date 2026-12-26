"""Fail-closed AF_UNIX client for one shared personal model Controller."""
from __future__ import annotations

import base64
import math
import secrets
from pathlib import Path
import socket
import threading
import time
import uuid
from typing import Any, Sequence

from .personal_model_ipc import (
    FrameError,
    LifecycleState,
    MAX_FRAME_PAYLOAD_BYTES,
    MAX_FRAMES_PER_VIDEO,
    MAX_TEXT_BYTES,
    MAX_VIDEO_PAYLOAD_BYTES,
    MAX_VIDEOS_PER_REQUEST,
    Operation,
    ReleaseIdentity,
    Request,
    Response,
    ResponseStatus,
    encode_frame,
    read_frame,
)


class PersonalModelExecutionError(RuntimeError):
    """Typed shared-owner refusal or transport failure."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class PersonalModelReleaseMismatch(PersonalModelExecutionError):
    pass


def _encode_single_frame(frame: bytes, frame_limit: int) -> tuple[str, int]:
    if type(frame) is not bytes or not frame:
        raise ValueError("PERSONAL_MODEL_VIDEO_FRAME_INVALID")
    if len(frame) > frame_limit:
        raise ValueError("PERSONAL_MODEL_VIDEO_FRAME_INVALID")
    return base64.b64encode(frame).decode("ascii"), len(frame)


def _max_frames_for_mode(production: bool) -> int:
    return 4 if production else MAX_FRAMES_PER_VIDEO


def _encode_video_window(video: Sequence[bytes], production: bool,
                         frame_limit: int, window_limit: int) -> tuple[tuple[str, ...], int]:
    if type(video) not in (tuple, list) or not 1 <= len(video) <= _max_frames_for_mode(production):
        raise ValueError("PERSONAL_MODEL_VIDEO_FRAME_BATCH_INVALID")
    encoded_frames: list[str] = []
    window_bytes = 0
    for frame in video:
        encoded, size = _encode_single_frame(frame, frame_limit)
        window_bytes += size
        if production and window_bytes > window_limit:
            raise ValueError("PERSONAL_MODEL_VIDEO_BATCH_TOO_LARGE")
        encoded_frames.append(encoded)
    return tuple(encoded_frames), window_bytes


class PersonalModelExecutionClient:
    """One client identity; each operation uses a fresh cancellable socket.

    Closing this object closes only its in-flight client sockets. It never owns
    or shuts down the shared Controller, Guardian, worker, or model lease.
    """

    def __init__(self, socket_path: str | Path, release: ReleaseIdentity, *, client_id: str):
        path = Path(socket_path)
        if not path.is_absolute() or not isinstance(release, ReleaseIdentity):
            raise ValueError("PERSONAL_MODEL_CLIENT_CONFIGURATION_INVALID")
        if type(client_id) is not str or not client_id or len(client_id.encode("utf-8")) > 128:
            raise ValueError("PERSONAL_MODEL_CLIENT_ID_INVALID")
        self._path = path
        self._release = release
        self._client_id = client_id
        self._closed = False
        self._lock = threading.Lock()
        self._active: dict[str, tuple[socket.socket, str]] = {}

    @property
    def active_request_id(self) -> str | None:
        with self._lock:
            return next(reversed(self._active), None)

    def _exchange(self, operation: Operation, texts: tuple[str, ...], *, timeout: float,
                  target_request_id: str | None = None, cancellation_capability: str | None = None,
                  track: bool = False, video_payloads: tuple[tuple[str, ...], ...] = (),
                  verified_staged: bool = False) -> Response:
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("PERSONAL_MODEL_REQUEST_TIMEOUT_INVALID")
        request_id = str(uuid.uuid4())
        capability = cancellation_capability or secrets.token_hex(32)
        try:
            request = Request(
                request_id=request_id,
                client_id=self._client_id,
                release=self._release,
                operation=operation,
                deadline_monotonic_ns=time.monotonic_ns() + int(float(timeout) * 1_000_000_000),
                texts=texts,
                target_request_id=target_request_id,
                cancellation_capability=capability,
                video_payloads=video_payloads,
                verified_staged_frames=verified_staged,
            )
        except ValueError as exc:
            if str(exc) == "PERSONAL_MODEL_TEXT_TOO_LONG":
                raise PersonalModelExecutionError("PERSONAL_MODEL_TEXT_TOO_LONG") from exc
            raise
        connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        connection.settimeout(float(timeout))
        with self._lock:
            if self._closed:
                connection.close()
                raise PersonalModelExecutionError("CLIENT_CLOSED")
            if track:
                self._active[request_id] = (connection, capability)
        try:
            connection.connect(str(self._path))
            connection.sendall(encode_frame(request.to_wire(), production=self._release.production_images))
            response_value = read_frame(connection, timeout=float(timeout))
            response = Response.from_wire(response_value)
            if response.request_id != request_id:
                raise PersonalModelExecutionError("RESPONSE_REQUEST_ID_MISMATCH")
            if response.error_code == "RELEASE_MISMATCH":
                raise PersonalModelReleaseMismatch("RELEASE_MISMATCH")
            if response.release != self._release:
                raise PersonalModelReleaseMismatch("RELEASE_MISMATCH")
            if response.lifecycle not in {LifecycleState.READY, LifecycleState.FAILED, LifecycleState.DRAINING}:
                raise PersonalModelExecutionError("RESPONSE_LIFECYCLE_INVALID")
            if response.status is not ResponseStatus.OK:
                raise PersonalModelExecutionError(response.error_code or "SHARED_OWNER_REFUSED")
            return response
        except PersonalModelExecutionError:
            raise
        except FrameError as exc:
            raise PersonalModelExecutionError(str(exc)) from exc
        except (OSError, TimeoutError, ValueError) as exc:
            raise PersonalModelExecutionError("SHARED_OWNER_UNAVAILABLE") from exc
        finally:
            connection.close()
            if track:
                with self._lock:
                    self._active.pop(request_id, None)

    def embed_texts(self, texts: Sequence[str], *, timeout: float) -> list[list[float]]:
        if type(texts) not in (tuple, list) or not texts:
            raise ValueError("PERSONAL_MODEL_TEXTS_INVALID")
        response = self._exchange(Operation.EMBED_TEXTS, tuple(texts), timeout=timeout, track=True)
        result = response.result
        vectors = result.get("vectors") if result is not None else None
        if type(vectors) is not list or len(vectors) != len(texts):
            raise PersonalModelExecutionError("WORKER_VECTOR_RESULT_INVALID")
        parsed: list[list[float]] = []
        for vector in vectors:
            if type(vector) is not list or not vector:
                raise PersonalModelExecutionError("WORKER_VECTOR_RESULT_INVALID")
            if any(type(item) not in (int, float) or not math.isfinite(item) for item in vector):
                raise PersonalModelExecutionError("WORKER_VECTOR_RESULT_INVALID")
            parsed.append([float(item) for item in vector])
        return parsed

    def embed_videos(self, videos: Sequence[Sequence[bytes]], *, timeout: float,
                     verified_staged: bool = False) -> list[list[float]]:
        """Submit a bounded batch of source windows to the shared model owner."""
        if type(videos) not in (tuple, list) or not 1 <= len(videos) <= MAX_VIDEOS_PER_REQUEST:
            raise ValueError("PERSONAL_MODEL_VIDEO_BATCH_INVALID")
        production = self._release.production_images
        frame_limit = (1 << 20) if production else MAX_FRAME_PAYLOAD_BYTES
        window_limit = 4 << 20
        batch_limit = (MAX_VIDEOS_PER_REQUEST * window_limit) if production else MAX_VIDEO_PAYLOAD_BYTES
        encoded_videos: list[tuple[str, ...]] = []
        total_bytes = 0
        for video in videos:
            encoded_frames, window_bytes = _encode_video_window(video, production, frame_limit, window_limit)
            total_bytes += window_bytes
            if total_bytes > batch_limit:
                raise ValueError("PERSONAL_MODEL_VIDEO_BATCH_TOO_LARGE")
            encoded_videos.append(encoded_frames)
        response = self._exchange(Operation.EMBED_VIDEOS, (), timeout=timeout, track=True,
                                  video_payloads=tuple(encoded_videos), verified_staged=verified_staged)
        result = response.result
        vectors = result.get("vectors") if result is not None else None
        if type(vectors) is not list or len(vectors) != len(videos):
            raise PersonalModelExecutionError("WORKER_VECTOR_RESULT_INVALID")
        parsed: list[list[float]] = []
        for vector in vectors:
            if type(vector) is not list or not vector:
                raise PersonalModelExecutionError("WORKER_VECTOR_RESULT_INVALID")
            if any(type(item) not in (int, float) or not math.isfinite(item) for item in vector):
                raise PersonalModelExecutionError("WORKER_VECTOR_RESULT_INVALID")
            parsed.append([float(item) for item in vector])
        return parsed

    def cancel(self, request_id: str, *, timeout: float) -> bool:
        with self._lock:
            if self._closed:
                raise PersonalModelExecutionError("CLIENT_CLOSED")
            active = self._active.get(request_id)
            if active is None:
                return False
        try:
            self._exchange(Operation.CANCEL, (), timeout=timeout, target_request_id=request_id,
                           cancellation_capability=active[1])
            return True
        except PersonalModelExecutionError:
            return False

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
            active = [connection for connection, _capability in self._active.values()]
        for connection in active:
            try:
                connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                connection.close()
            except OSError:
                pass


def controller_backed_library_runtime_loader(client: PersonalModelExecutionClient):
    """Return the injected runtime-loader seam backed only by the shared owner.

    It validates the existing video-window identity before the owner request and
    deliberately has no local model-construction fallback.
    """
    if type(client) is not PersonalModelExecutionClient:
        raise TypeError("PERSONAL_MODEL_EXECUTION_CLIENT_REQUIRED")

    def load(**request: Any) -> tuple[None, object]:
        from .eg2_model_loader import _build_direct_modality_eg2_profiles
        from .local_semantic import DirectModalityEG2Identity
        from .personal_local_library_session import PersonalLocalLibrarySearchConstructionGate

        gate = request.get("personal_local_library_search_gate")
        identity = request.get("direct_modality_identity")
        if type(gate) is not PersonalLocalLibrarySearchConstructionGate:
            raise PersonalModelExecutionError("LIBRARY_CONSTRUCTION_GATE_INVALID")
        if type(identity) is not DirectModalityEG2Identity:
            raise PersonalModelExecutionError("DIRECT_MODALITY_IDENTITY_INVALID")
        profiles = _build_direct_modality_eg2_profiles(identity)
        expected = tuple(request.get("expected_profile_fingerprints", ()))
        if expected != tuple(profile.profile_fingerprint for profile in profiles):
            raise PersonalModelReleaseMismatch("RUNTIME_PROFILE_COMMITMENT_MISMATCH")
        profile = profiles[1]
        if (client._release.release_id != profile.profile_id
                or client._release.revision != identity.model_revision
                or client._release.profile_fingerprint != profile.profile_fingerprint):
            raise PersonalModelReleaseMismatch("RELEASE_MISMATCH")
        if gate.runtime_identity != identity.runtime_identity:
            raise PersonalModelReleaseMismatch("LIBRARY_SEARCH_RUNTIME_BINDING_MISMATCH")
        if (request.get("representation_version") != "direct-modality-v2"
                or request.get("artifact_inventory_sha256") != identity.model_inventory_sha256):
            raise PersonalModelExecutionError("LIBRARY_RUNTIME_COMMITMENT_MISMATCH")
        gate.claim_constructor()
        gate.record_constructor_completion()

        class Runtime:
            def __init__(self, bound_profile: object):
                self.profile = bound_profile

            def embed_texts(self, texts: Sequence[str]):
                import numpy as np
                remaining = gate.monotonic_deadline - time.monotonic()
                if remaining <= 0:
                    raise PersonalModelExecutionError("LIBRARY_QUERY_DEADLINE_EXCEEDED")
                vectors = np.asarray(client.embed_texts(tuple(texts), timeout=remaining), dtype=np.float32)
                if (vectors.ndim != 2 or vectors.shape != (len(texts), profile.dimension)
                        or not np.isfinite(vectors).all()):
                    raise PersonalModelExecutionError("WORKER_VECTOR_RESULT_INVALID")
                norms = np.linalg.norm(vectors.astype(np.float64), axis=1, keepdims=True)
                if np.any(norms <= 0):
                    raise PersonalModelExecutionError("WORKER_VECTOR_NORM_INVALID")
                return np.ascontiguousarray(vectors / norms.astype(np.float32), dtype=np.float32)

        return None, Runtime(profile)

    return load
