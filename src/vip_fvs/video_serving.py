"""Shared read-only product boundary for admitted ordered-video retrieval."""
from __future__ import annotations

import re
import sqlite3
import stat
from pathlib import Path
from typing import Mapping

from persistent_local_index.video_persistence import (
    AdmissionTrustExpectation,
    video_revision_paths,
)
from .local_semantic import CheckedSyntheticEG2Runtime


def search_admitted_video(
    *,
    index_root: Path,
    generation_id: str,
    revision_id: str,
    admission_receipt_sha256: str,
    runtime: CheckedSyntheticEG2Runtime,
    query: str,
    top_k: int = 10,
) -> Mapping[str, object]:
    """Validate trust inputs and return the path-free admitted-window contract."""
    if type(runtime) is not CheckedSyntheticEG2Runtime:
        raise ValueError("VIDEO_QUERY_CHECKED_SYNTHETIC_RUNTIME_REQUIRED")
    if (type(generation_id) is not str or not re.fullmatch(r"[0-9a-f]{64}", generation_id)
            or type(revision_id) is not str
            or not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", revision_id)
            or type(admission_receipt_sha256) is not str
            or not re.fullmatch(r"[0-9a-f]{64}", admission_receipt_sha256)):
        raise ValueError("VIDEO_QUERY_ADMISSION_IDENTITY_INVALID")
    _validate_index_root(Path(index_root))
    paths = video_revision_paths(Path(index_root), generation_id, revision_id)
    trust = AdmissionTrustExpectation(generation_id, revision_id, admission_receipt_sha256)
    from .video_retrieval import rank_admitted_video_windows

    try:
        result = rank_admitted_video_windows(
            paths, generation_id, revision_id, trust, runtime, query, top_k=top_k,
        )
    except sqlite3.DatabaseError as exc:
        raise ValueError("VIDEO_QUERY_STORAGE_UNAVAILABLE") from exc

    from .public_projection import json_safe_value

    return {
        "operation": "query-video",
        "status": "OK" if result.hits else "NO_MATCH",
        "query": result.query,
        "generation_id": result.generation_id,
        "revision_id": result.revision_id,
        "representation_kind": "VIDEO_WINDOW",
        "video_space_id": result.video_space_id,
        "profile_fingerprint": result.profile_fingerprint,
        "hits": [
            {
                "rank": hit.rank,
                "score": hit.score,
                "representation_kind": "VIDEO_WINDOW",
                "generation_id": hit.generation_id,
                "revision_id": hit.revision_id,
                "video_space_id": hit.video_space_id,
                "profile_fingerprint": hit.profile_fingerprint,
                "vector_row_id": hit.vector_row_id,
                "expected_ordinal": hit.expected_ordinal,
                "window_fingerprint": hit.window_fingerprint,
                "source_sha256": hit.source_sha256,
                "stream_index": hit.stream_index,
                "start_pts": hit.start_pts,
                "end_pts_exclusive": hit.end_pts_exclusive,
                "timebase_num": hit.timebase_num,
                "timebase_den": hit.timebase_den,
                "occurrence_bindings": json_safe_value(hit.occurrence_bindings),
                "frames": json_safe_value(hit.frames),
                "policy": json_safe_value(hit.policy),
                "processor_receipt": json_safe_value(hit.processor_receipt),
                "evidence_class": hit.evidence_class,
                "binding_eligible": hit.binding_eligible,
            }
            for hit in result.hits
        ],
    }


def _validate_index_root(path: Path) -> None:
    """Enforce the shared boundary's existing no-follow root checks."""
    text = str(path)
    if "\x00" in text:
        raise ValueError("INDEX_ROOT_PATH_NUL_REFUSED")
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    except OSError as exc:
        raise ValueError("INDEX_ROOT_UNREADABLE") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError("INDEX_ROOT_SYMLINK_REFUSED")
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError("INDEX_ROOT_NOT_DIRECTORY")


__all__ = ["search_admitted_video"]
