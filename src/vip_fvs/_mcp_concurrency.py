"""Bounded writer-preferring reader-writer coordination for MCP tool dispatch."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import Any

DEFAULT_MAX_CONCURRENT_READERS = 4

CONCURRENT_READ_ONLY_TOOLS = frozenset({
    "library_list",
    "library_status",
    "library_search",
    "library_inspect_frame",
    "library_shortlist",
    "library_folders",
    "collection_list",
    "collection_detail",
})


def can_run_concurrently(tool_name: str, handler: Any) -> bool:
    """Return True iff tool_name is a stateless personal read-only handler."""
    if tool_name not in CONCURRENT_READ_ONLY_TOOLS:
        return False
    if callable(getattr(handler, "commit_session_history", None)):
        return False
    return not callable(getattr(handler, "discard_session_history", None))


class AsyncRWCoordinator:
    """Writer-preferring asyncio RW lock with bounded concurrent readers."""

    def __init__(self, max_readers: int = DEFAULT_MAX_CONCURRENT_READERS) -> None:
        if type(max_readers) is not int or max_readers < 1:
            raise ValueError("INVALID_MAX_CONCURRENT_READERS")
        self._max_readers = max_readers
        self._cond = asyncio.Condition()
        self._active_readers = 0
        self._writer_active = False
        self._waiting_writers = 0

    def _reader_blocked(self) -> bool:
        return (
            self._writer_active
            or self._waiting_writers > 0
            or self._active_readers >= self._max_readers
        )

    def _writer_blocked(self) -> bool:
        return self._writer_active or self._active_readers > 0

    @asynccontextmanager
    async def read_lock(self):
        async with self._cond:
            while self._reader_blocked():
                await self._cond.wait()
            self._active_readers += 1
        try:
            yield
        finally:
            async with self._cond:
                self._active_readers -= 1
                self._cond.notify_all()

    @asynccontextmanager
    async def write_lock(self):
        async with self._cond:
            self._waiting_writers += 1
            try:
                while self._writer_blocked():
                    await self._cond.wait()
                self._writer_active = True
            finally:
                self._waiting_writers -= 1
        try:
            yield
        finally:
            async with self._cond:
                self._writer_active = False
                self._cond.notify_all()
