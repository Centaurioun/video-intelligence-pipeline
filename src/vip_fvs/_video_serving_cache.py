"""Bounded LRU serving-session cache and ordinary-V2 per-query proof revalidation helpers."""
from __future__ import annotations

import atexit
from collections import OrderedDict
import contextlib
import contextvars
from dataclasses import dataclass
from pathlib import Path
import threading
from typing import Callable, Iterator, TypeVar

_CacheKey = tuple[str, str, str, str, str]
_T = TypeVar("_T")


def _close_snapshot(snapshot: object) -> None:
    close_fn = getattr(snapshot, "close", None)
    if not callable(close_fn):
        return
    try:
        close_fn()
    except Exception:
        pass


class VideoServingSessionCache:
    """Bounded LRU cache for authenticated video revision snapshots with deterministic cleanup."""

    def __init__(self, max_entries: int = 4) -> None:
        if type(max_entries) is not int or max_entries <= 0:
            raise ValueError("VIDEO_SERVING_SESSION_CACHE_SIZE_INVALID")
        self._max_entries = max_entries
        self._entries: OrderedDict[_CacheKey, object] = OrderedDict()
        self._lock = threading.RLock()

    @property
    def max_entries(self) -> int:
        return self._max_entries

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)

    def get(self, key: _CacheKey) -> object | None:
        with self._lock:
            snapshot = self._entries.get(key)
            if snapshot is None:
                return None
            if getattr(getattr(snapshot, "vectors", None), "closed", False):
                self._entries.pop(key, None)
                return None
            self._entries.move_to_end(key)
            return snapshot

    def _evict_overflow_locked(self, inserted: object) -> list[object]:
        evicted: list[object] = []
        while len(self._entries) > self._max_entries:
            _, oldest = self._entries.popitem(last=False)
            if oldest is not inserted:
                evicted.append(oldest)
        return evicted

    def put(self, key: _CacheKey, snapshot: object) -> None:
        evicted: list[object] = []
        with self._lock:
            existing = self._entries.pop(key, None)
            if existing is not None and existing is not snapshot:
                evicted.append(existing)
            self._entries[key] = snapshot
            evicted.extend(self._evict_overflow_locked(snapshot))
        for item in evicted:
            _close_snapshot(item)

    def get_or_load(self, key: _CacheKey, loader: Callable[[], _T]) -> _T:
        cached = self.get(key)
        if cached is not None:
            return cached  # type: ignore[return-value]
        loaded = loader()
        self.put(key, loaded)
        return loaded

    def evict(self, key: _CacheKey) -> bool:
        with self._lock:
            removed = self._entries.pop(key, None)
        if removed is not None:
            _close_snapshot(removed)
            return True
        return False

    def clear(self) -> None:
        with self._lock:
            items = list(self._entries.values())
            self._entries.clear()
        for item in items:
            _close_snapshot(item)

    def close(self) -> None:
        self.clear()


_DEFAULT_SESSION_CACHE = VideoServingSessionCache(max_entries=4)
_ACTIVE_SESSION_CACHE: contextvars.ContextVar[VideoServingSessionCache | None] = contextvars.ContextVar(
    "vip_fvs_active_video_serving_session_cache",
    default=None,
)
atexit.register(_DEFAULT_SESSION_CACHE.close)


def get_video_serving_session_cache() -> VideoServingSessionCache:
    """Return the active or process-scoped bounded serving-session cache."""
    active = _ACTIVE_SESSION_CACHE.get()
    return active if active is not None else _DEFAULT_SESSION_CACHE


def clear_video_serving_session_cache() -> None:
    """Release all cached authenticated snapshots and pinned mmap views."""
    get_video_serving_session_cache().clear()


@contextlib.contextmanager
def use_video_serving_session_cache(cache: VideoServingSessionCache) -> Iterator[VideoServingSessionCache]:
    """Bind an explicit bounded serving-session cache for the current execution context."""
    if not isinstance(cache, VideoServingSessionCache):
        raise ValueError("VIDEO_SERVING_SESSION_CACHE_INVALID")
    token = _ACTIVE_SESSION_CACHE.set(cache)
    try:
        yield cache
    finally:
        _ACTIVE_SESSION_CACHE.reset(token)


def _canonical_root_key(index_root: Path) -> str:
    try:
        return str(index_root.resolve(strict=True))
    except OSError:
        return str(index_root.resolve(strict=False))


def _resolve_session_cache(session_cache: VideoServingSessionCache | None = None) -> VideoServingSessionCache:
    if session_cache is None:
        return get_video_serving_session_cache()
    if not isinstance(session_cache, VideoServingSessionCache):
        raise ValueError("VIDEO_SERVING_SESSION_CACHE_INVALID")
    return session_cache


def load_cached_video_reference_snapshot(
    index_root: Path,
    identity_tuple: tuple[str, str, str],
    read_call: tuple[Callable[[object, object], _T], object, object],
    session_cache: VideoServingSessionCache | None = None,
) -> _T:
    """Fetch or load a verified snapshot for video-reference serving."""
    cache = _resolve_session_cache(session_cache)
    gen_id, rev_id, receipt_sha = identity_tuple
    read_fn, paths, trust = read_call
    cache_key = (_canonical_root_key(index_root), gen_id, rev_id, receipt_sha, "VIDEO_REFERENCE")
    return cache.get_or_load(cache_key, lambda: read_fn(paths, trust))


def _project_video_reference_hit(hit: object, json_safe: Callable[[object], object]) -> dict[str, object]:
    return {
        "rank": hit.rank, "score": hit.score, "dense_score": hit.score, "rrf_score": None,
        "representation_kind": "VIDEO_WINDOW", "generation_id": hit.generation_id,
        "revision_id": hit.revision_id, "video_space_id": hit.video_space_id,
        "profile_fingerprint": hit.profile_fingerprint, "vector_row_id": hit.vector_row_id,
        "expected_ordinal": hit.expected_ordinal, "window_fingerprint": hit.window_fingerprint,
        "source_sha256": hit.source_sha256, "stream_index": hit.stream_index,
        "start_pts": hit.start_pts, "end_pts_exclusive": hit.end_pts_exclusive,
        "timebase_num": hit.timebase_num, "timebase_den": hit.timebase_den,
        "occurrence_bindings": json_safe(hit.occurrence_bindings),
        "frames": json_safe(hit.frames), "policy": json_safe(hit.policy),
        "processor_receipt": json_safe(hit.processor_receipt),
        "evidence_class": hit.evidence_class, "binding_eligible": hit.binding_eligible,
    }


def _build_video_reference_provenance(
    prepared: object, entry: object, ordered_media_sha256: str, json_safe: Callable[[object], object],
) -> dict[str, object]:
    return {
        "query_modality": "VIDEO_REFERENCE", "reference_id": prepared.reference_id,
        "query_media_sha256": entry.expected_sha256,
        "ordered_reference_media_sha256": ordered_media_sha256,
        "query_stream_index": entry.stream_index,
        "query_timebase_num": entry.timebase.num, "query_timebase_den": entry.timebase.den,
        "query_start_pts": entry.start_pts, "query_end_pts_exclusive": entry.end_pts_exclusive,
        "source_revision_id": prepared.source_revision_id, "source_sha256": prepared.source_sha256,
        "video_manifest_sha256": prepared.video_manifest_sha256,
        "ordered_frame_digests": prepared.ordered_frame_digests,
        "ordered_frame_pts": prepared.ordered_frame_pts,
        "generation_id": prepared.generation_id, "revision_id": prepared.video_revision_id,
        "video_space_id": prepared.space_id, "profile_fingerprint": prepared.profile_fingerprint,
        "runtime_identity": prepared.runtime_implementation_id,
        "processor_receipt": json_safe(prepared.processor_receipt),
        "original_query": None, "rrf_score": None,
    }


def project_video_reference_search_response(
    scored: object,
    prepared: object,
    entry: object,
    identity_and_profile: tuple[object, object, str],
) -> dict[str, object]:
    """Project scored video-reference hits and query provenance into the public response dict."""
    from .public_projection import json_safe_value

    identity, profile, ordered_media_sha256 = identity_and_profile
    projected_hits = [_project_video_reference_hit(hit, json_safe_value) for hit in scored]
    provenance = _build_video_reference_provenance(prepared, entry, ordered_media_sha256, json_safe_value)
    return {
        "operation": "search_by_video",
        "status": "OK" if projected_hits else "NO_MATCH",
        "query": None, "original_query": None, "query_modality": "VIDEO_REFERENCE",
        "query_media_sha256": entry.expected_sha256, "rrf_score": None,
        "generation_id": identity.video_generation_id, "revision_id": identity.video_revision_id,
        "video_space_id": identity.video_space_id, "profile_fingerprint": profile.profile_fingerprint,
        "representation_kind": "VIDEO_WINDOW", "query_provenance": provenance, "hits": projected_hits,
    }


def make_cached_admitted_snapshot_loader(
    index_root: Path,
    identity_tuple: tuple[str, str, str, str],
    read_fn: Callable[[object, object], object],
    session_cache: VideoServingSessionCache | None = None,
) -> Callable[[object, object], object]:
    """Return a snapshot loader backed by the bounded serving-session cache."""
    cache = _resolve_session_cache(session_cache)
    gen_id, rev_id, receipt_sha, mode_tag = identity_tuple
    cache_key = (_canonical_root_key(index_root), gen_id, rev_id, receipt_sha, mode_tag)

    def _load(target_paths: object, target_trust: object) -> object:
        return cache.get_or_load(cache_key, lambda: read_fn(target_paths, target_trust))

    return _load


@dataclass(frozen=True)
class OrdinaryV2ProofBundle:
    commitment: object
    source_rights: object
    output_evidence: object
    source_rights_trust: object
    output_trust: object
    source_rights_expected_scope: object
    output_expected_scope: object
    now_utc: object


def _revalidate_ordinary_v2_proofs(bundle: OrdinaryV2ProofBundle) -> tuple[object, object]:
    from .ordinary_v2_admission import (
        OrdinaryV2AdmissionCommitmentV1,
        OrdinaryV2AdmissionDenied,
        VerifiedOrdinaryV2OutputEvidence,
        VerifiedSourceRights,
        require_ordinary_v2_commitment_matches_proofs,
        verify_ordinary_v2_output_attestation,
        verify_ordinary_v2_source_rights,
    )

    valid_types = (
        type(bundle.commitment) is OrdinaryV2AdmissionCommitmentV1
        and type(bundle.source_rights) is VerifiedSourceRights
        and type(bundle.output_evidence) is VerifiedOrdinaryV2OutputEvidence
    )
    if not valid_types:
        raise OrdinaryV2AdmissionDenied("ordinary V2 reader requires verifier-issued proof inputs")
    commitment = bundle.commitment
    rights = verify_ordinary_v2_source_rights(
        bundle.source_rights.envelope_bytes,
        expected_sha256=commitment.source_rights_grant_sha256,
        expected_trust_config_sha256=commitment.source_rights_trust_config_sha256,
        expected_status_sha256=commitment.source_rights_trust_status_sha256,
        expected_scope=bundle.source_rights_expected_scope,
        trust=bundle.source_rights_trust,
        now_utc=bundle.now_utc,
    )
    output = verify_ordinary_v2_output_attestation(
        bundle.output_evidence.envelope_bytes,
        expected_sha256=commitment.output_attestation_sha256,
        expected_trust_config_sha256=commitment.output_trust_config_sha256,
        expected_status_sha256=commitment.output_trust_status_sha256,
        expected_scope=bundle.output_expected_scope,
        trust=bundle.output_trust,
        now_utc=bundle.now_utc,
    )
    if rights.test_only or output.test_only:
        raise OrdinaryV2AdmissionDenied("test-only proofs cannot authorize ordinary V2 snapshot reading")
    require_ordinary_v2_commitment_matches_proofs(commitment, rights, output)
    return rights, output


def _resolve_ordinary_v2_cache_key(paths: object, commitment: object) -> _CacheKey:
    from .ordinary_v2_admission import OrdinaryV2AdmissionDenied

    index_root = paths.root.parents[2]
    try:
        canonical_index_root = index_root.resolve(strict=True)
    except OSError as exc:
        raise OrdinaryV2AdmissionDenied("ordinary V2 index root is unavailable") from exc
    if str(index_root) != str(canonical_index_root) or str(canonical_index_root) != commitment.index_root_id:
        raise OrdinaryV2AdmissionDenied("ordinary V2 commitment does not bind the canonical index root")
    return (
        str(canonical_index_root),
        commitment.generation_id,
        commitment.revision_id,
        commitment.admission_receipt_sha256,
        "ORDINARY_V2",
    )


def load_cached_ordinary_v2_snapshot(
    paths: object,
    bundle: OrdinaryV2ProofBundle,
    disk_reader: Callable[..., tuple[object, object]],
    session_cache: VideoServingSessionCache | None = None,
) -> tuple[object, object]:
    """Revalidate ordinary-V2 proofs on every query and reuse only the verified snapshot."""
    from .ordinary_v2_admission import issue_ordinary_v2_admission_capability

    cache = _resolve_session_cache(session_cache)
    rights, output = _revalidate_ordinary_v2_proofs(bundle)
    cache_key = _resolve_ordinary_v2_cache_key(paths, bundle.commitment)
    cached_snapshot = cache.get(cache_key)
    if cached_snapshot is not None:
        capability = issue_ordinary_v2_admission_capability(
            cached_snapshot, commitment=bundle.commitment, source_rights=rights, output_evidence=output,
        )
        return cached_snapshot, capability
    snapshot, capability = disk_reader(
        paths,
        commitment=bundle.commitment,
        source_rights=bundle.source_rights,
        output_evidence=bundle.output_evidence,
        source_rights_trust=bundle.source_rights_trust,
        output_trust=bundle.output_trust,
        source_rights_expected_scope=bundle.source_rights_expected_scope,
        output_expected_scope=bundle.output_expected_scope,
        now_utc=bundle.now_utc,
    )
    cache.put(cache_key, snapshot)
    return snapshot, capability
