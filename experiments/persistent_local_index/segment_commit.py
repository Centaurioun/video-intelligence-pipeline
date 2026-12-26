"""Schema v3 lock-held commit, deduplication, and provenance sealing helpers."""
from __future__ import annotations

from collections import Counter
import sqlite3
from pathlib import Path
from typing import Sequence

from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.segment_storage import (
    cleanup_orphan_staging,
    commit_staged_segment_batch,
)
from persistent_local_index.storage import (
    GenerationPaths,
    _V2_WRITE_PERMIT,
    connect_db,
)


def checkpoint_sqlite(conn: sqlite3.Connection) -> None:
    busy, frames, checkpointed = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
    if busy:
        raise ValueError("PROVENANCE_SQLITE_CHECKPOINT_INCOMPLETE")
    if frames >= 0 and checkpointed != frames:
        raise ValueError("PROVENANCE_SQLITE_CHECKPOINT_INCOMPLETE")


def build_index_summary(generation_id: str, results: Sequence):
    from persistent_local_index.indexer import IndexSummary

    tuple_results = tuple(results)
    counts = Counter(r.disposition for r in tuple_results)
    return IndexSummary(
        generation_id=generation_id,
        indexed=counts["INDEXED"],
        skipped=counts["SKIPPED_UNCHANGED"],
        reused=counts["REUSED_DUPLICATE"],
        failed=counts["FAILED"],
        results=tuple_results,
    )


def _classify_staged_item(
    idx: int,
    item: dict[str, object],
    conn: sqlite3.Connection,
    batch_state: dict[str, object],
) -> None:
    from persistent_local_index import indexer

    slots = batch_state["slots"]
    display_path = str(item["display_path"])
    source_sha = str(item["source_sha256"])
    if item["status"] == "FAILED":
        slots[idx] = indexer.SourceIndexResult(
            display_path, source_sha, "FAILED", None, None, str(item["error"])
        )
        return
    try:
        indexer._check_locator_for_change_detection(
            item["observation"], item["initial_fingerprint"]
        )
    except Exception as exc:  # noqa: BLE001
        slots[idx] = indexer.SourceIndexResult(
            display_path, source_sha, "FAILED", None, None,
            f"{type(exc).__name__}:{exc}"[:500],
        )
        return
    _route_verified_item(idx, item, conn, batch_state)


def _route_verified_item(
    idx: int,
    item: dict[str, object],
    conn: sqlite3.Connection,
    batch_state: dict[str, object],
) -> None:
    from persistent_local_index import indexer

    slots = batch_state["slots"]
    display_path = str(item["display_path"])
    source_sha = str(item["source_sha256"])
    observation = item["observation"]
    existing = conn.execute(
        "SELECT state, row_start, row_end FROM source_objects WHERE source_sha256=?",
        (source_sha,),
    ).fetchone()
    if existing is not None and existing["state"] == "COMPLETE":
        disposition = (
            "REUSED_DUPLICATE"
            if indexer._is_new_location(conn, item["video"], source_sha)
            else "SKIPPED_UNCHANGED"
        )
        with conn:
            indexer._upsert_location(conn, observation)
        slots[idx] = indexer.SourceIndexResult(
            display_path, source_sha, disposition,
            int(existing["row_start"]), int(existing["row_end"]), None,
        )
        return
    _queue_new_staged_item(idx, item, batch_state)


def _queue_new_staged_item(
    idx: int,
    item: dict[str, object],
    batch_state: dict[str, object],
) -> None:
    from persistent_local_index import indexer

    seen_new_shas = batch_state["seen_new_shas"]
    to_commit = batch_state["to_commit"]
    source_sha = str(item["source_sha256"])
    display_path = str(item["display_path"])
    if source_sha in seen_new_shas:
        to_commit[seen_new_shas[source_sha]]["extra_observations"].append(
            (idx, display_path, item["observation"])
        )
        return
    if item["status"] == "ALREADY_COMPLETE":
        batch_state["slots"][idx] = indexer.SourceIndexResult(
            display_path, source_sha, "FAILED", None, None,
            "ValueError:SOURCE_STATE_CHANGED_DURING_STAGING",
        )
        return
    seen_new_shas[source_sha] = len(to_commit)
    to_commit.append(
        {
            "source_sha256": source_sha,
            "source_metadata": item["source_metadata"],
            "samples": item["samples"],
            "staged_segments": item["staged_segments"],
            "stream_index": item["stream_index"],
            "location_observation": item["observation"],
            "thumbnail_paths": item["thumbnail_paths"],
            "display_path": display_path,
            "extra_observations": [],
        }
    )
    batch_state["to_commit_indices"].append(idx)


def _upsert_extra_observations(conn: sqlite3.Connection, observations: Sequence) -> None:
    from persistent_local_index import indexer

    if not observations:
        return
    with conn:
        for obs in observations:
            indexer._upsert_location(conn, obs)


def _record_committed_batch(
    conn: sqlite3.Connection,
    batch_state: dict[str, object],
    row_ranges: list[tuple[int, int]],
    thumbnails_to_publish: list[tuple[int, Sequence[Path]]],
) -> None:
    from persistent_local_index import indexer

    slots = batch_state["slots"]
    extra_obs_rows = []
    for commit_item, result_idx, (r_start, r_end) in zip(
        batch_state["to_commit"], batch_state["to_commit_indices"], row_ranges
    ):
        source_sha = str(commit_item["source_sha256"])
        slots[result_idx] = indexer.SourceIndexResult(
            str(commit_item["display_path"]), source_sha, "INDEXED", r_start, r_end, None
        )
        thumbnails_to_publish.append((r_start, commit_item["thumbnail_paths"]))
        for dup_idx, dup_display, dup_obs in commit_item["extra_observations"]:
            extra_obs_rows.append(dup_obs)
            slots[dup_idx] = indexer.SourceIndexResult(
                dup_display, source_sha, "REUSED_DUPLICATE", r_start, r_end, None
            )
    _upsert_extra_observations(conn, extra_obs_rows)


def _load_prior_v3_attestation(generation: GenerationPaths, ctx: dict[str, object]):
    from persistent_local_index.generation_provenance import verify_generation_attestation

    base_att = ctx["base_attestation_sha256"]
    if not ctx["existed_before"] and base_att is None:
        return None
    if not base_att:
        raise ValueError("BASE_ATTESTATION_REQUIRED")
    return verify_generation_attestation(generation, base_att, verify_segment_bytes=False)


def _next_receipt_revision(prior_attestation) -> tuple[int, str | None]:
    if not prior_attestation:
        return 1, None
    return int(prior_attestation.receipt.get("artifact_revision", 0)) + 1, prior_attestation.receipt_sha256


def _seal_v3_if_changed(
    generation: GenerationPaths,
    spec: GenerationSpec,
    prior_attestation,
    ctx: dict[str, object],
) -> None:
    from persistent_local_index.generation_provenance import (
        artifact_set,
        finalize_generation_receipt,
    )

    current_artifacts, _, _ = artifact_set(generation, spec, verify_segment_bytes=False)
    if prior_attestation and prior_attestation.receipt.get("artifacts") == current_artifacts:
        return
    revision, base_receipt = _next_receipt_revision(prior_attestation)
    finalize_generation_receipt(
        generation,
        spec,
        session=ctx["session"],
        revision=revision,
        base_receipt_sha256=base_receipt,
        base_attestation_sha256=ctx["base_attestation_sha256"],
        execution_authorization_ref=ctx["execution_authorization_ref"],
    )


def _new_batch_state(count: int) -> dict[str, object]:
    return {
        "slots": [None] * count,
        "to_commit": [],
        "to_commit_indices": [],
        "seen_new_shas": {},
    }


def _non_null_slots(batch_state: dict[str, object]) -> list:
    return [slot for slot in batch_state["slots"] if slot is not None]


def _execute_v3_commit_conn(
    target: tuple[GenerationPaths, sqlite3.Connection, GenerationSpec],
    staged_items: list[dict[str, object]],
    commit_ctx: tuple[set[Path], str | None],
) -> tuple[list, list[tuple[int, Sequence[Path]]]]:
    generation, conn, spec = target
    active_dirs, base_receipt = commit_ctx
    thumbnails_to_publish: list[tuple[int, Sequence[Path]]] = []
    cleanup_orphan_staging(generation, keep_dirs=active_dirs)
    batch_state = _new_batch_state(len(staged_items))
    for idx, item in enumerate(staged_items):
        _classify_staged_item(idx, item, conn, batch_state)
    if batch_state["to_commit"]:
        row_ranges, _ = commit_staged_segment_batch(
            (generation, conn, spec),
            batch_state["to_commit"],
            base_receipt_sha256=base_receipt,
            _v2_write_permit=_V2_WRITE_PERMIT,
        )
        _record_committed_batch(conn, batch_state, row_ranges, thumbnails_to_publish)
    checkpoint_sqlite(conn)
    return _non_null_slots(batch_state), thumbnails_to_publish


def commit_v3_under_locks(
    generation: GenerationPaths,
    spec: GenerationSpec,
    staged_items: list[dict[str, object]],
    ctx: dict[str, object],
) -> tuple[list, list[tuple[int, Sequence[Path]]]]:
    prior_att = _load_prior_v3_attestation(generation, ctx)
    base_receipt = prior_att.receipt_sha256 if prior_att else None
    conn = connect_db(generation, _v2_write_permit=_V2_WRITE_PERMIT)
    try:
        results, thumbnails = _execute_v3_commit_conn(
            (generation, conn, spec), staged_items, (ctx["active_staging_dirs"], base_receipt)
        )
    finally:
        conn.close()
    if not any(r.disposition == "FAILED" for r in results):
        _seal_v3_if_changed(generation, spec, prior_att, ctx)
    return results, thumbnails
