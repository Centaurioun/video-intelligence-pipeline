"""Synthetic-only pilot retrieval over an already-authenticated snapshot."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re

from persistent_local_index.video_persistence import AdmittedVideoRevisionSnapshot

from .local_semantic import CheckedSyntheticEG2Runtime
from .video_retrieval import (
    VideoWindowSearchHit,
    _require_compatible_snapshot,
    _score_video_window_snapshot,
)


_SHA256 = re.compile(r"[0-9a-f]{64}\Z")


@dataclass(frozen=True)
class PilotRetrievalAuthority:
    """Immutable run scope binding query, admitted index, and exact corpus rows."""

    run_id: str
    query_sha256: str
    generation_id: str
    revision_id: str
    video_space_id: str
    profile_fingerprint: str
    source_sha256s: tuple[str, ...]
    window_fingerprints: tuple[str, ...]

    def __post_init__(self) -> None:
        if type(self.run_id) is not str or not self.run_id.strip():
            raise ValueError("PILOT_RETRIEVAL_RUN_ID_INVALID")
        for name in ("query_sha256", "generation_id", "video_space_id", "profile_fingerprint"):
            value = getattr(self, name)
            if type(value) is not str or _SHA256.fullmatch(value) is None:
                raise ValueError(f"PILOT_RETRIEVAL_{name.upper()}_INVALID")
        if type(self.revision_id) is not str or not self.revision_id:
            raise ValueError("PILOT_RETRIEVAL_REVISION_ID_INVALID")
        for name in ("source_sha256s", "window_fingerprints"):
            values = getattr(self, name)
            if (type(values) is not tuple or not values
                    or any(type(item) is not str or _SHA256.fullmatch(item) is None for item in values)
                    or len(values) != len(set(values))):
                raise ValueError(f"PILOT_RETRIEVAL_{name.upper()}_INVALID")


@dataclass(frozen=True)
class PilotRetrievalResult:
    run_id: str
    query_sha256: str
    generation_id: str
    revision_id: str
    video_space_id: str
    profile_fingerprint: str
    hits: tuple[VideoWindowSearchHit, ...]


def retrieve_pilot_video_windows(
    snapshot: AdmittedVideoRevisionSnapshot,
    runtime: CheckedSyntheticEG2Runtime,
    query: str,
    authority: PilotRetrievalAuthority,
    *,
    top_k: int = 10,
) -> PilotRetrievalResult:
    """Embed one exact authorized query and score only the scoped snapshot.

    The snapshot must already have been authenticated by its caller. This
    function performs no persistence reads or writes and accepts only the
    explicit checked synthetic runtime.
    """
    if type(snapshot) is not AdmittedVideoRevisionSnapshot:
        raise ValueError("PILOT_RETRIEVAL_AUTHENTICATED_SNAPSHOT_REQUIRED")
    if type(runtime) is not CheckedSyntheticEG2Runtime:
        raise ValueError("PILOT_RETRIEVAL_SYNTHETIC_RUNTIME_REQUIRED")
    if not isinstance(authority, PilotRetrievalAuthority):
        raise ValueError("PILOT_RETRIEVAL_AUTHORITY_REQUIRED")
    if type(query) is not str or not query:
        raise ValueError("PILOT_RETRIEVAL_QUERY_INVALID")
    query_digest = hashlib.sha256(query.encode("utf-8")).hexdigest()
    if query_digest != authority.query_sha256:
        raise ValueError("PILOT_RETRIEVAL_QUERY_SCOPE_MISMATCH")
    if (snapshot.generation_id != authority.generation_id
            or snapshot.revision_id != authority.revision_id
            or snapshot.video_space_id != authority.video_space_id):
        raise ValueError("PILOT_RETRIEVAL_INDEX_SCOPE_MISMATCH")
    if runtime.profile.profile_fingerprint != authority.profile_fingerprint:
        raise ValueError("PILOT_RETRIEVAL_RUNTIME_SCOPE_MISMATCH")
    _require_compatible_snapshot(
        snapshot, authority.generation_id, authority.revision_id, runtime,
    )
    if not snapshot.records:
        raise ValueError("PILOT_RETRIEVAL_CORPUS_SCOPE_MISMATCH")
    row_sources = tuple(record.metadata.get("source_sha256") for record in snapshot.records)
    row_windows = tuple(record.metadata.get("window_fingerprint") for record in snapshot.records)
    if (set(row_sources) != set(authority.source_sha256s)
            or row_windows != authority.window_fingerprints
            or len(row_windows) != len(set(row_windows))):
        raise ValueError("PILOT_RETRIEVAL_CORPUS_SCOPE_MISMATCH")
    if type(top_k) is not int or top_k <= 0:
        raise ValueError("VIDEO_RETRIEVAL_TOP_K_INVALID")

    query_batch = runtime.embed_texts((query,))
    hits = _score_video_window_snapshot(snapshot, query_batch[0], runtime.profile, top_k)
    return PilotRetrievalResult(
        run_id=authority.run_id,
        query_sha256=query_digest,
        generation_id=snapshot.generation_id,
        revision_id=snapshot.revision_id,
        video_space_id=snapshot.video_space_id,
        profile_fingerprint=runtime.profile.profile_fingerprint,
        hits=hits,
    )


__all__ = ["PilotRetrievalAuthority", "PilotRetrievalResult", "retrieve_pilot_video_windows"]
