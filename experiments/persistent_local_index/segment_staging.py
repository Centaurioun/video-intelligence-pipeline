"""Out-of-lock source staging for schema v3 content-addressed vector segments."""
from __future__ import annotations

import shutil
import uuid
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.segment_io import stage_vector_segments
from persistent_local_index.segments import DEFAULT_MAX_SEGMENT_BYTES
from persistent_local_index.storage import (
    GenerationPaths,
    PersistedSample,
    WriterLock,
    _V2_WRITE_PERMIT,
    _reject_sibling_generation_with_other_space,
    connect_db,
    generation_paths,
    open_or_create_generation,
)


def _has_no_wal_sidecars(db_path: Path) -> bool:
    wal = Path(f"{db_path}-wal")
    shm = Path(f"{db_path}-shm")
    return db_path.is_file() and not wal.exists() and not shm.exists()


def _is_already_complete_ro(generation: GenerationPaths, source_sha256: str) -> bool:
    if not _has_no_wal_sidecars(generation.database):
        return False
    ro_conn = connect_db(generation, readonly=True, immutable=True)
    try:
        existing = ro_conn.execute(
            "SELECT state FROM source_objects WHERE source_sha256=?",
            (source_sha256,),
        ).fetchone()
    finally:
        ro_conn.close()
    return existing is not None and existing["state"] == "COMPLETE"


def _stage_thumbnails_and_samples(
    frames,
    staging: Path,
    make_thumbnail_fn: Callable[[Path, Path], None],
) -> tuple[list[Path], list[PersistedSample]]:
    thumbnail_paths: list[Path] = []
    samples: list[PersistedSample] = []
    for index, frame in enumerate(frames):
        thumbnail = staging / "thumbs" / f"{index:06d}.jpg"
        make_thumbnail_fn(frame.image_path, thumbnail)
        thumbnail_paths.append(thumbnail)
        samples.append(
            PersistedSample(
                pts=frame.pts,
                timebase_num=frame.timebase_num,
                timebase_den=frame.timebase_den,
                pts_time=frame.pts_time,
                timestamp_human=frame.timestamp_human,
                thumbnail_stage_path=thumbnail,
            )
        )
    return thumbnail_paths, samples


def _format_stage_error(exc: Exception) -> str:
    error = f"{type(exc).__name__}:{exc}"
    return error[:497] + "..." if len(error) > 500 else error


def _decode_and_stage_segments(
    snapshot: Path,
    staging: Path,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray],
    max_segment_bytes: int,
) -> dict[str, object]:
    from persistent_local_index import indexer

    stream = indexer.probe_stream(snapshot)
    frames = indexer.sample_one_pass(snapshot, spec.sampling_interval_seconds, staging / "frames")
    if not frames:
        raise ValueError("NO_SAMPLES")
    thumbnail_paths, samples = _stage_thumbnails_and_samples(
        frames, staging, indexer.make_thumbnail
    )
    vectors = np.asarray(image_embedder([f.image_path for f in frames]))
    staged_segments = stage_vector_segments(
        vectors,
        staging / "segments",
        expected_dim=spec.space.embedding_dim,
        max_segment_bytes=max_segment_bytes,
    )
    return {
        "source_metadata": indexer._source_metadata(snapshot, stream),
        "stream_index": stream.stream_index,
        "samples": samples,
        "thumbnail_paths": thumbnail_paths,
        "staged_segments": staged_segments,
    }


def _stage_source_body(
    video: Path,
    generation: GenerationPaths,
    spec: GenerationSpec,
    staging: Path,
    embed_cfg: tuple[Callable[[Sequence[Path]], np.ndarray], int],
) -> dict[str, object]:
    from persistent_local_index import indexer

    image_embedder, max_segment_bytes = embed_cfg
    indexer._row_width_bytes(spec)
    staging.mkdir(parents=True, exist_ok=True)
    snapshot = staging / "source.snapshot"
    observation, initial_fingerprint = indexer._copy_source_snapshot(video, snapshot)
    source_sha256 = observation.source_sha256
    base = {
        "display_path": str(video),
        "video": video,
        "source_sha256": source_sha256,
        "observation": observation,
        "initial_fingerprint": initial_fingerprint,
        "staging_dir": staging,
    }
    if _is_already_complete_ro(generation, source_sha256):
        return {"status": "ALREADY_COMPLETE", **base}
    payload = _decode_and_stage_segments(
        snapshot, staging, spec, image_embedder, max_segment_bytes
    )
    return {"status": "STAGED", **base, **payload}


def stage_one_source_v3(
    video: Path,
    generation: GenerationPaths,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray],
    *,
    max_segment_bytes: int = DEFAULT_MAX_SEGMENT_BYTES,
) -> dict[str, object]:
    """Decode, thumbnail, embed, and stream-hash staged segments outside exclusive locks."""
    video = Path(video)
    staging = generation.staging / f"source-{uuid.uuid4().hex[:12]}"
    try:
        return _stage_source_body(
            video, generation, spec, staging, (image_embedder, max_segment_bytes)
        )
    except Exception as exc:  # noqa: BLE001 - isolate per-source failure
        shutil.rmtree(staging, ignore_errors=True)
        return {
            "status": "FAILED",
            "display_path": str(video),
            "video": video,
            "source_sha256": "",
            "error": _format_stage_error(exc),
            "staging_dir": None,
        }


def _validate_existing_v3_target(
    target: Path,
    base_attestation_sha256: str | None,
) -> tuple[GenerationPaths, bool]:
    if not (target / "manifest.json").is_file():
        raise ValueError("UNVERIFIED_GENERATION_FOR_RESUME")
    if not base_attestation_sha256:
        raise ValueError("BASE_ATTESTATION_REQUIRED")
    paths = generation_paths(target)
    paths.staging.mkdir(parents=True, exist_ok=True)
    return paths, True


def ensure_v3_generation_dir_for_staging(
    index_root: Path,
    spec: GenerationSpec,
    *,
    base_attestation_sha256: str | None,
) -> tuple[GenerationPaths, bool]:
    """Ensure a schema v3 generation directory exists before out-of-lock staging."""
    index_root = Path(index_root)
    generations = index_root / "generations"
    target = generations / spec.generation_id
    if target.exists():
        _reject_sibling_generation_with_other_space(generations, spec)
        return _validate_existing_v3_target(target, base_attestation_sha256)

    _reject_sibling_generation_with_other_space(generations, spec)
    generations.mkdir(parents=True, exist_ok=True)
    with WriterLock.blocking_exclusive(generations / ".creation.lock"):
        if target.exists():
            return _validate_existing_v3_target(target, base_attestation_sha256)
        paths = open_or_create_generation(
            index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT
        )
        return paths, False
