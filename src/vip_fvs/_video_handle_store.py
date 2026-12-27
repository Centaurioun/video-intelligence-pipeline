"""Bounded generation-keyed serving-session store for verified AdmittedVideoRevisionHandles."""
from __future__ import annotations

from collections import OrderedDict
from contextlib import contextmanager
from contextvars import ContextVar
import threading
from typing import Any, Callable, Iterator

HandleKey = tuple[str, str, str, str, str]

_ACTIVE_HANDLE_STORE: ContextVar["VideoRevisionHandleStore | None"] = ContextVar(
    "vip_active_video_handle_store", default=None,
)


def current_handle_store() -> "VideoRevisionHandleStore | None":
    """Return the active thread/task-bound handle store, if any."""
    return _ACTIVE_HANDLE_STORE.get()


@contextmanager
def bind_optional_handle_store(
    store: "VideoRevisionHandleStore | None",
) -> Iterator["VideoRevisionHandleStore | None"]:
    """Bind store as the active ContextVar handle store for the duration of the block."""
    if store is None:
        yield None
        return
    token = _ACTIVE_HANDLE_STORE.set(store)
    try:
        yield store
    finally:
        _ACTIVE_HANDLE_STORE.reset(token)


class VideoRevisionHandleStore:
    """Thread-safe bounded LRU store for already-verified AdmittedVideoRevisionHandles.

    Handles are keyed by (revision_root, generation_id, revision_id, mode, trust_digest).
    Every cache miss executes the caller-supplied opener, which performs full streaming
    SHA-256 verification across all five sealed artifacts. Evicted and stored handles
    are closed deterministically in finally blocks.
    """

    def __init__(self, max_entries: int = 4) -> None:
        if type(max_entries) is not int or max_entries < 1:
            raise ValueError("VIDEO_HANDLE_STORE_MAX_ENTRIES_INVALID")
        self._max_entries = max_entries
        self._lock = threading.Lock()
        self._entries: OrderedDict[HandleKey, Any] = OrderedDict()
        self._closed = False

    @property
    def max_entries(self) -> int:
        return self._max_entries

    @property
    def is_closed(self) -> bool:
        with self._lock:
            return self._closed

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)

    def __enter__(self) -> "VideoRevisionHandleStore":
        if self.is_closed:
            raise ValueError("VIDEO_HANDLE_STORE_CLOSED")
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    @contextmanager
    def bind(self) -> Iterator["VideoRevisionHandleStore"]:
        """Bind this store as active for nested serving/retrieval calls."""
        with bind_optional_handle_store(self):
            yield self

    def acquire(self, key: HandleKey, opener: Callable[[], Any]) -> Any:
        """Return an open cached handle for key, or open via full streaming verification."""
        cached = self._lookup_open(key)
        if cached is not None:
            return cached
        handle = opener()
        return self._store_or_close(key, handle)

    def _lookup_open(self, key: HandleKey) -> Any | None:
        with self._lock:
            if self._closed:
                raise ValueError("VIDEO_HANDLE_STORE_CLOSED")
            cached = self._entries.get(key)
            if cached is None:
                return None
            if not getattr(cached, "is_closed", False):
                self._entries.move_to_end(key)
                return cached
            self._entries.pop(key, None)
            return None

    def _store_or_close(self, key: HandleKey, handle: Any) -> Any:
        evicted: list[Any] = []
        try:
            return self._insert_under_lock(key, handle, evicted)
        finally:
            _close_handles(evicted)

    def _insert_under_lock(self, key: HandleKey, handle: Any, evicted: list[Any]) -> Any:
        with self._lock:
            if self._closed:
                evicted.append(handle)
                raise ValueError("VIDEO_HANDLE_STORE_CLOSED")
            existing = self._entries.get(key)
            if existing is not None and not getattr(existing, "is_closed", False):
                self._entries.move_to_end(key)
                evicted.append(handle)
                return existing
            self._entries[key] = handle
            self._entries.move_to_end(key)
            self._evict_overflow(evicted)
            return handle

    def _evict_overflow(self, evicted: list[Any]) -> None:
        while len(self._entries) > self._max_entries:
            _, oldest = self._entries.popitem(last=False)
            evicted.append(oldest)

    def evict(self, key: HandleKey) -> bool:
        """Remove and deterministically close one cached handle if present."""
        with self._lock:
            handle = self._entries.pop(key, None)
        if handle is None:
            return False
        _close_handles((handle,))
        return True

    def clear(self) -> None:
        """Deterministically close all cached handles while keeping the store open."""
        with self._lock:
            handles = list(self._entries.values())
            self._entries.clear()
        _close_handles(handles)

    def close(self) -> None:
        """Mark store closed and deterministically close all cached handles."""
        with self._lock:
            self._closed = True
            handles = list(self._entries.values())
            self._entries.clear()
        _close_handles(handles)


@contextmanager
def acquire_serving_snapshot(
    paths: Any,
    expected_trust: Any,
    *,
    handle_store: VideoRevisionHandleStore | None = None,
    reader_pair: tuple[Callable[..., Any], Callable[..., Any]] | None = None,
) -> Iterator[Any]:
    """Acquire a cached handle, owned handle, or monkeypatched reader snapshot."""
    from persistent_local_index.video_persistence import open_admitted_video_revision_handle

    store = handle_store if handle_store is not None else current_handle_store()
    if store is not None:
        mode = getattr(expected_trust, "expected_qualification_mode", "SYNTHETIC")
        key = (
            str(paths.root),
            expected_trust.video_generation_id,
            expected_trust.video_revision_id,
            mode,
            expected_trust.admission_receipt_sha256,
        )
        yield store.acquire(key, lambda: open_admitted_video_revision_handle(paths, expected_trust))
        return
    if reader_pair is not None and reader_pair[0] is not reader_pair[1]:
        yield reader_pair[0](paths, expected_trust)
        return
    with open_admitted_video_revision_handle(paths, expected_trust) as handle:
        yield handle


@contextmanager
def acquire_ordinary_v2_handle(opener: Callable[..., Any], kwargs: dict[str, Any]) -> Iterator[tuple[Any, Any]]:
    """Open an ordinary-V2 handle via active store or deterministically close on exit."""
    store = current_handle_store()
    handle, capability = opener(**kwargs, handle_store=store)
    if store is not None:
        yield handle, capability
        return
    try:
        yield handle, capability
    finally:
        handle.close()


def read_or_acquire_ordinary_v2(
    opener: Callable[..., Any], reader: Callable[..., Any], kwargs: dict[str, Any],
) -> tuple[Any, Any]:
    """Use active handle store when bound, otherwise delegate to snapshot reader."""
    store = current_handle_store()
    if store is not None:
        return opener(**kwargs, handle_store=store)
    return reader(**kwargs)


def close_session_resources(context: Any, connection: Any) -> None:
    """Deterministically close a session context's handle store and IPC connection."""
    handle_store = getattr(context, "handle_store", None)
    try:
        if handle_store is not None:
            handle_store.close()
    finally:
        connection.close()


def _format_session_error_code(exc: BaseException) -> str:
    code = str(exc).partition(":")[0]
    if not code:
        return "LOCAL_V2_SESSION_FAILED"
    if len(code) > 120:
        return "LOCAL_V2_SESSION_FAILED"
    if not code.replace("_", "").replace("-", "").isalnum():
        return "LOCAL_V2_SESSION_FAILED"
    return code


def send_session_error(connection: Any, exc: BaseException) -> None:
    """Best-effort send a sanitized session error code over the child IPC connection."""
    try:
        connection.send({"kind": "error", "code": _format_session_error_code(exc)})
    except (BrokenPipeError, OSError):
        pass


def _safe_close_one(handle: Any) -> BaseException | None:
    close_fn = getattr(handle, "close", None)
    if not callable(close_fn):
        return None
    try:
        close_fn()
    except BaseException as exc:
        return exc
    return None


def _close_handles(handles: Any) -> None:
    first_error: BaseException | None = None
    for handle in handles:
        err = _safe_close_one(handle)
        if err is not None and first_error is None:
            first_error = err
    if first_error is not None:
        raise first_error
