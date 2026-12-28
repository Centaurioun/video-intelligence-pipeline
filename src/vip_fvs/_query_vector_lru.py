"""Session-isolated, entry- and payload-byte-bounded in-memory LRU for query vectors."""
from __future__ import annotations

import hashlib
import json
import math
import threading
from array import array
from collections import OrderedDict
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

DEFAULT_QUERY_VECTOR_MAX_ENTRIES = 32
DEFAULT_QUERY_VECTOR_MAX_BYTES = 256 * 1024
_FLOAT64_BYTES = 8
_NORM_ABS_TOL = 1e-6


@dataclass(frozen=True)
class _CacheEntry:
    vector_bytes: bytes
    payload_bytes: int


def _validate_positive_int(value: int, code: str) -> int:
    if type(value) is not int or value < 1:
        raise ValueError(code)
    return value


def _validate_session_id(session_id: object) -> str:
    if type(session_id) is not str or not session_id.strip():
        raise ValueError("QUERY_CACHE_SESSION_ID_INVALID")
    return session_id.strip()


def _parse_finite_float(item: object) -> float | None:
    if type(item) not in (int, float) or not math.isfinite(item):
        return None
    return float(item)


def _parse_vector_floats(vector: Sequence[object]) -> tuple[float, ...] | None:
    parsed: list[float] = []
    for item in vector:
        val = _parse_finite_float(item)
        if val is None:
            return None
        parsed.append(val)
    return tuple(parsed)


def _is_unit_norm(values: tuple[float, ...]) -> bool:
    norm = math.sqrt(sum(v * v for v in values))
    return math.isclose(norm, 1.0, rel_tol=0.0, abs_tol=_NORM_ABS_TOL)


def _pack_float64(values: Sequence[float]) -> bytes:
    return array("d", values).tobytes()


def _unpack_float64(payload: bytes) -> list[float]:
    values = array("d")
    values.frombytes(payload)
    return values.tolist()


def _matches_expected_dim(vector_len: int, expected_dim: int | None) -> bool:
    if expected_dim is None:
        return True
    validated_dim = _validate_positive_int(
        expected_dim, "QUERY_CACHE_EXPECTED_DIM_INVALID",
    )
    return vector_len == validated_dim


def _is_valid_vector_sequence(vector: object, expected_dim: int | None) -> bool:
    if type(vector) not in (list, tuple) or not vector:
        return False
    return _matches_expected_dim(len(vector), expected_dim)


def _validated_unit_vector(
    vector: object,
    expected_dim: int | None = None,
) -> bytes | None:
    if not _is_valid_vector_sequence(vector, expected_dim):
        return None
    parsed = _parse_vector_floats(vector)
    if parsed is None or not _is_unit_norm(parsed):
        return None
    return _pack_float64(parsed)


def _entry_payload_bytes(key: tuple[str, str, str], vector_bytes: bytes) -> int:
    """Return exact stored payload bytes (UTF-8 key + packed float64 payload).

    This measures stored entry payload bytes only, distinct from total CPython
    process memory or container object overhead.
    """
    key_bytes = sum(len(part.encode("utf-8")) for part in key)
    return key_bytes + len(vector_bytes)


def _query_sha256(query: str) -> str:
    return hashlib.sha256(query.encode("utf-8")).hexdigest()


def _serialize_identity_value(value: object) -> object:
    if value is None or type(value) in (bool, int, float, str):
        return value
    to_wire = getattr(value, "to_wire", None)
    if callable(to_wire):
        return to_wire()
    return repr(value)


def _client_attr_value(client: Any, name: str) -> object:
    return _serialize_identity_value(getattr(client, name, None))


def _collect_client_config(client: Any) -> dict[str, object]:
    release = getattr(client, "_release", getattr(client, "release", None))
    config: dict[str, object] = {
        "client_type": f"{type(client).__module__}.{type(client).__qualname__}",
        "release": _serialize_identity_value(release),
        "profile_release_id": _client_attr_value(client, "profile_release_id"),
        "socket_path": _client_attr_value(client, "_path"),
        "config_digest": _client_attr_value(client, "config_digest"),
        "model_config": _client_attr_value(client, "model_config"),
        "runtime_identity": _client_attr_value(client, "runtime_identity"),
    }
    fingerprint_fn = getattr(client, "config_fingerprint", None)
    if callable(fingerprint_fn):
        config["config_fingerprint"] = _serialize_identity_value(fingerprint_fn())
    return config


def model_config_key(client: Any) -> str:
    """Compute a canonical SHA-256 identity key for the client's model/config."""
    payload = _collect_client_config(client)
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    )
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


class QueryVectorLRU:
    """Thread-safe in-memory LRU bounded by entry count and payload byte cap.

    ``max_bytes`` / ``max_payload_bytes`` and ``current_bytes`` /
    ``current_payload_bytes`` bound the exact stored UTF-8 key bytes plus
    immutable packed float64 payload bytes (``len(vector_bytes)``). This is
    a payload byte cap and is distinct from total CPython process memory or
    container object overhead.
    """

    def __init__(
        self,
        *,
        max_entries: int = DEFAULT_QUERY_VECTOR_MAX_ENTRIES,
        max_bytes: int = DEFAULT_QUERY_VECTOR_MAX_BYTES,
    ) -> None:
        self._max_entries = _validate_positive_int(
            max_entries, "QUERY_CACHE_MAX_ENTRIES_INVALID",
        )
        self._max_bytes = _validate_positive_int(
            max_bytes, "QUERY_CACHE_MAX_BYTES_INVALID",
        )
        self._lock = threading.RLock()
        self._entries: OrderedDict[tuple[str, str, str], _CacheEntry] = OrderedDict()
        self._current_bytes = 0
        self.hits = 0
        self.misses = 0
        self.evictions = 0
        self.oversized_rejections = 0

    @property
    def max_entries(self) -> int:
        return self._max_entries

    @property
    def max_bytes(self) -> int:
        return self._max_bytes

    @property
    def max_payload_bytes(self) -> int:
        return self._max_bytes

    @property
    def current_bytes(self) -> int:
        with self._lock:
            return self._current_bytes

    @property
    def current_payload_bytes(self) -> int:
        with self._lock:
            return self._current_bytes

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()
            self._current_bytes = 0

    def _remove_locked(self, key: tuple[str, str, str]) -> bool:
        existing = self._entries.pop(key, None)
        if existing is None:
            return False
        self._current_bytes -= existing.payload_bytes
        return True

    def evict(self, key: tuple[str, str, str]) -> bool:
        with self._lock:
            return self._remove_locked(key)

    def _entry_matches_dim(
        self,
        entry: _CacheEntry,
        expected_dim: int | None,
    ) -> bool:
        entry_dim = len(entry.vector_bytes) // _FLOAT64_BYTES
        return _matches_expected_dim(entry_dim, expected_dim)

    def get(
        self,
        key: tuple[str, str, str],
        *,
        expected_dim: int | None = None,
    ) -> list[float] | None:
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                self.misses += 1
                return None
            if not self._entry_matches_dim(entry, expected_dim):
                self._remove_locked(key)
                self.misses += 1
                return None
            self._entries.move_to_end(key)
            self.hits += 1
            return _unpack_float64(entry.vector_bytes)

    def _needs_eviction(self, incoming_bytes: int) -> bool:
        if not self._entries:
            return False
        if len(self._entries) >= self._max_entries:
            return True
        return self._current_bytes + incoming_bytes > self._max_bytes

    def _evict_for_insert(self, incoming_bytes: int) -> None:
        while self._needs_eviction(incoming_bytes):
            _, evicted = self._entries.popitem(last=False)
            self._current_bytes -= evicted.payload_bytes
            self.evictions += 1

    def _insert_locked(
        self,
        key: tuple[str, str, str],
        entry: _CacheEntry,
    ) -> bool:
        if entry.payload_bytes > self._max_bytes:
            self.oversized_rejections += 1
            return False
        self._remove_locked(key)
        self._evict_for_insert(entry.payload_bytes)
        self._entries[key] = entry
        self._current_bytes += entry.payload_bytes
        return True

    def put(
        self,
        key: tuple[str, str, str],
        vector: Sequence[float],
        *,
        expected_dim: int | None = None,
    ) -> bool:
        packed = _validated_unit_vector(vector, expected_dim)
        if packed is None:
            return False
        entry = _CacheEntry(
            vector_bytes=packed,
            payload_bytes=_entry_payload_bytes(key, packed),
        )
        with self._lock:
            return self._insert_locked(key, entry)


def _is_single_query(texts: object) -> bool:
    return type(texts) in (list, tuple) and len(texts) == 1 and type(texts[0]) is str


class SessionQueryVectorClient:
    """Session-isolated model client wrapper with bounded query-vector LRU."""

    def __init__(
        self,
        client: Any,
        session_id: str,
        *,
        cache: QueryVectorLRU | None = None,
    ) -> None:
        self._client = unwrap_query_vector_client(client)
        self._session_id = _validate_session_id(session_id)
        self._cache = cache if cache is not None else QueryVectorLRU()
        self._config_lock = threading.RLock()
        self._last_config_key: str | None = None

    @property
    def session_id(self) -> str:
        return self._session_id

    @property
    def query_cache(self) -> QueryVectorLRU:
        return self._cache

    def unwrap_client(self) -> Any:
        return self._client

    def clear_cache(self) -> None:
        with self._config_lock:
            self._cache.clear()
            self._last_config_key = None

    def close(self) -> None:
        self.clear_cache()
        close_fn = getattr(self._client, "close", None)
        if callable(close_fn):
            close_fn()

    def _current_config_key(self) -> str:
        current = model_config_key(self._client)
        with self._config_lock:
            if self._last_config_key is not None and current != self._last_config_key:
                self._cache.clear()
            self._last_config_key = current
        return current

    def _cache_single_result(
        self,
        key: tuple[str, str, str],
        vectors: object,
        expected_dim: int | None = None,
    ) -> None:
        if type(vectors) is list and len(vectors) == 1:
            self._cache.put(key, vectors[0], expected_dim=expected_dim)

    def evict_query(self, query: str) -> bool:
        if type(query) is not str:
            return False
        key = (self._session_id, self._current_config_key(), _query_sha256(query))
        return self._cache.evict(key)

    def embed_single_query(
        self,
        query: str,
        *,
        timeout: float = 10,
        expected_dim: int | None = None,
    ) -> list[list[float]]:
        key = (self._session_id, self._current_config_key(), _query_sha256(query))
        cached = self._cache.get(key, expected_dim=expected_dim)
        if cached is not None:
            return [cached]
        vectors = self._client.embed_texts([query], timeout=timeout)
        self._cache_single_result(key, vectors, expected_dim)
        return vectors

    def embed_texts(
        self,
        texts: Sequence[str],
        *,
        timeout: float = 10,
    ) -> list[list[float]]:
        if not _is_single_query(texts):
            return self._client.embed_texts(texts, timeout=timeout)
        return self.embed_single_query(texts[0], timeout=timeout)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._client, name)


def embed_query_vector(
    client: Any,
    query: str,
    *,
    timeout: float = 10,
    expected_dim: int | None = None,
) -> list[list[float]]:
    """Embed a single query, validating expected_dim before caching."""
    if type(client) is SessionQueryVectorClient:
        return client.embed_single_query(
            query, timeout=timeout, expected_dim=expected_dim,
        )
    return client.embed_texts([query], timeout=timeout)


def evict_query_vector(client: Any, query: str) -> bool:
    """Evict a cached query entry if client is a SessionQueryVectorClient."""
    if type(client) is SessionQueryVectorClient:
        return client.evict_query(query)
    return False


def unwrap_query_vector_client(client: Any) -> Any:
    """Unwrap SessionQueryVectorClient by exact type only (fail-closed)."""
    if type(client) is SessionQueryVectorClient:
        return client.unwrap_client()
    return client


def wrap_session_query_client(
    client: Any,
    session_id: str,
    *,
    cache: QueryVectorLRU | None = None,
) -> Any:
    """Wrap a non-None model client in a dedicated session-isolated LRU wrapper."""
    if client is None:
        return None
    return SessionQueryVectorClient(client, session_id, cache=cache)


def resolve_session_query_client(client: Any, session_policy: object) -> Any:
    """Enforce session ownership on SessionQueryVectorClient before use."""
    if type(client) is not SessionQueryVectorClient:
        return client
    policy_session_id = getattr(session_policy, "session_id", None)
    if type(policy_session_id) is str and policy_session_id == client.session_id:
        return client
    return client.unwrap_client()
