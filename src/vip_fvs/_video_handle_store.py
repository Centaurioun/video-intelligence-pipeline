"""Bounded generation-keyed serving-session store for verified AdmittedVideoRevisionHandles."""
from __future__ import annotations

from collections import OrderedDict
import threading
from typing import Any, Callable

HandleKey = tuple[str, str, str, str, str]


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

    def acquire(self, key: HandleKey, opener: Callable[[], Any]) -> Any:
        """Return an open cached handle for key, or open via full streaming verification."""
        with self._lock:
            if self._closed:
                raise ValueError("VIDEO_HANDLE_STORE_CLOSED")
            cached = self._entries.get(key)
            if cached is not None and not getattr(cached, "is_closed", False):
                self._entries.move_to_end(key)
                return cached
            if cached is not None:
                self._entries.pop(key, None)
        handle = opener()
        return self._store_or_close(key, handle)

    def _store_or_close(self, key: HandleKey, handle: Any) -> Any:
        evicted: list[Any] = []
        try:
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
                while len(self._entries) > self._max_entries:
                    _, oldest = self._entries.popitem(last=False)
                    evicted.append(oldest)
                return handle
        finally:
            _close_handles(evicted)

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


def _close_handles(handles: Any) -> None:
    first_error: BaseException | None = None
    for handle in handles:
        close_fn = getattr(handle, "close", None)
        if not callable(close_fn):
            continue
        try:
            close_fn()
        except BaseException as exc:
            if first_error is None:
                first_error = exc
    if first_error is not None:
        raise first_error
