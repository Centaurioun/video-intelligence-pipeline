"""Read-only verification of a single-source persistent-index generation."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from typing import Any, Mapping

from persistent_local_index.model_space import generation_id_for, generation_spec_from_manifest, semantic_space_id
from .source_snapshot import SourceSnapshotError, verify_snapshot_evidence

_SHA256_RE = re.compile(r"[0-9a-f]{64}", re.ASCII)
_REQUIRED_MANIFEST_KEYS = frozenset({
    "schema_version",
    "space",
    "sampling_policy_id",
    "sampling_policy_version",
    "sampling_interval_seconds",
    "selected_stream_policy",
    "committed_rows",
})


@dataclass(frozen=True)
class SourceGenerationExpectation:
    generation_id: str
    semantic_space_id: str
    source_locator: str
    source_revision_id: str
    source_sha256: str
    source_byte_count: int
    selected_stream_index: int
    timebase_num: int
    timebase_den: int
    snapshot_evidence: Mapping[str, Any] | None = None


@dataclass(frozen=True)
class VerifiedGenerationEvidence:
    sample_rows: dict[int, dict]
    manifest_digest: str
    source_sample_count: int
    committed_row_count: int
    eligibility_state: str


def _validate_source_expectation(expected: SourceGenerationExpectation) -> Mapping[str, Any] | None:
    required_strings = (
        expected.generation_id,
        expected.semantic_space_id,
        expected.source_locator,
        expected.source_revision_id,
    )
    if not all(required_strings):
        raise ValueError("SOURCE_SCOPE_UNPROVABLE")
    int_bounds = (
        (expected.source_byte_count, 0),
        (expected.selected_stream_index, 0),
        (expected.timebase_num, 1),
        (expected.timebase_den, 1),
    )
    for value, minimum in int_bounds:
        if type(value) is not int or value < minimum:
            raise ValueError("SOURCE_SCOPE_UNPROVABLE")
    sha = expected.source_sha256
    if not isinstance(sha, str) or _SHA256_RE.fullmatch(sha) is None:
        raise ValueError("SOURCE_SCOPE_UNPROVABLE")
    snapshot_evidence = getattr(expected, "snapshot_evidence", None)
    if snapshot_evidence is None:
        return None
    try:
        verify_snapshot_evidence(dict(snapshot_evidence))
    except (SourceSnapshotError, TypeError, ValueError) as exc:
        raise ValueError("SOURCE_SCOPE_UNPROVABLE") from exc
    actual_binding = (
        snapshot_evidence.get("snapshot_path"),
        snapshot_evidence.get("snapshot_sha256"),
        snapshot_evidence.get("source_byte_count"),
        snapshot_evidence.get("source_revision_id"),
    )
    expected_binding = (
        expected.source_locator,
        expected.source_sha256,
        expected.source_byte_count,
        expected.source_revision_id,
    )
    if actual_binding != expected_binding:
        raise ValueError("SOURCE_SCOPE_UNPROVABLE")
    return snapshot_evidence


def _load_and_verify_manifest(
    db_path: Path,
    manifest_path: Path,
    expected: SourceGenerationExpectation,
) -> tuple[Path, dict[str, Any], bytes]:
    db_file, manifest_file = Path(db_path), Path(manifest_path)
    try:
        db_real, manifest_real = db_file.resolve(strict=True), manifest_file.resolve(strict=True)
        if any((db_file.is_symlink(), manifest_file.is_symlink(), db_real.parent != manifest_real.parent)):
            raise ValueError("GENERATION_EVIDENCE_PATH_INVALID")
        manifest_bytes = manifest_real.read_bytes()
        manifest = json.loads(manifest_bytes)
    except ValueError:
        raise
    except (OSError, json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError("GENERATION_EVIDENCE_INVALID") from exc
    if not isinstance(manifest, dict) or (manifest.get("generation_id"), manifest.get("space_id")) != (
        expected.generation_id,
        expected.semantic_space_id,
    ):
        raise ValueError("GENERATION_EVIDENCE_IDENTITY_MISMATCH")
    committed_rows = manifest.get("committed_rows")
    if not _REQUIRED_MANIFEST_KEYS.issubset(manifest) or type(committed_rows) is not int or committed_rows < 0:
        raise ValueError("GENERATION_EVIDENCE_INVALID")
    try:
        manifest_spec = generation_spec_from_manifest(manifest)
        space_matches = semantic_space_id(manifest_spec.space) == manifest_spec.space_id
        generation_matches = space_matches and (
            generation_id_for(
                space_id=manifest_spec.space_id,
                schema_version=manifest_spec.schema_version,
                sampling_policy_id=manifest_spec.sampling_policy_id,
                sampling_policy_version=manifest_spec.sampling_policy_version,
                sampling_interval_seconds=manifest_spec.sampling_interval_seconds,
                selected_stream_policy=manifest_spec.selected_stream_policy,
            )
            == manifest_spec.generation_id
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("GENERATION_EVIDENCE_INVALID") from exc
    if not generation_matches:
        raise ValueError("GENERATION_EVIDENCE_IDENTITY_MISMATCH")
    return db_real, manifest, manifest_bytes


def _verify_generation_state_and_vectors(
    conn: sqlite3.Connection,
    db_real: Path,
    manifest: Mapping[str, Any],
    expected: SourceGenerationExpectation,
) -> int:
    state_rows = conn.execute("SELECT * FROM generation_state WHERE singleton=1").fetchall()
    if len(state_rows) != 1:
        raise ValueError("GENERATION_EVIDENCE_INVALID")
    state = state_rows[0]
    actual_identity = (
        state["generation_id"],
        state["space_id"],
        state["schema_version"],
        state["sampling_policy_id"],
        state["sampling_policy_version"],
        state["sampling_interval_seconds"],
    )
    expected_identity = (
        expected.generation_id,
        expected.semantic_space_id,
        manifest["schema_version"],
        manifest["sampling_policy_id"],
        manifest["sampling_policy_version"],
        manifest["sampling_interval_seconds"],
    )
    if actual_identity != expected_identity or int(state["committed_row_count"]) != manifest["committed_rows"]:
        raise ValueError("GENERATION_EVIDENCE_IDENTITY_MISMATCH")
    committed = int(state["committed_row_count"])
    vector_bytes = int(state["committed_vector_bytes"])
    if committed < 0 or vector_bytes < 0:
        raise ValueError("GENERATION_EVIDENCE_INVALID")
    vectors = db_real.parent / "vectors.f32"
    if vectors.is_symlink() or not vectors.is_file() or vectors.stat().st_size != vector_bytes:
        raise ValueError("GENERATION_EVIDENCE_VECTOR_LENGTH_MISMATCH")
    return committed


def _verify_single_active_source(
    conn: sqlite3.Connection,
    expected: SourceGenerationExpectation,
    committed: int,
    *,
    allow_null_revision: bool,
) -> tuple[int, int]:
    active_sources = conn.execute("SELECT * FROM source_objects WHERE active=1 AND state='COMPLETE'").fetchall()
    if len(active_sources) > 1:
        raise ValueError("MULTI_SOURCE_INDEX_UNSUPPORTED")
    if not active_sources:
        raise ValueError("SOURCE_SCOPE_UNPROVABLE")
    source = active_sources[0]
    allowed_revisions = (None, expected.source_revision_id) if allow_null_revision else (expected.source_revision_id,)
    source_actual = (
        source["source_sha256"],
        int(source["size_bytes"]),
        int(source["stream_index"]),
        int(source["timebase_num"]),
        int(source["timebase_den"]),
    )
    source_expected = (
        expected.source_sha256,
        expected.source_byte_count,
        expected.selected_stream_index,
        expected.timebase_num,
        expected.timebase_den,
    )
    if source["source_revision"] not in allowed_revisions or source_actual != source_expected:
        raise ValueError("SOURCE_SCOPE_UNPROVABLE")
    locations = conn.execute("SELECT path FROM source_locations WHERE source_sha256=?", (expected.source_sha256,)).fetchall()
    if len(locations) != 1 or locations[0]["path"] != expected.source_locator:
        raise ValueError("SOURCE_SCOPE_UNPROVABLE")
    start, end = source["row_start"], source["row_end"]
    if (type(start), type(end)) != (int, int) or not (0 <= start <= end <= committed):
        raise ValueError("SOURCE_SCOPE_UNPROVABLE")
    return start, end


def _load_verified_source_samples(
    conn: sqlite3.Connection,
    expected: SourceGenerationExpectation,
    committed: int,
    *,
    allow_null_revision: bool,
) -> dict[int, dict]:
    start, end = _verify_single_active_source(
        conn,
        expected,
        committed,
        allow_null_revision=allow_null_revision,
    )
    rows = conn.execute(
        "SELECT row_id, source_sha256, stream_index, pts, timebase_num, timebase_den, pts_time, timestamp_human, thumbnail_relpath, active "
        "FROM samples WHERE row_id>=? AND row_id<? ORDER BY row_id",
        (start, end),
    ).fetchall()
    if len(rows) != end - start:
        raise ValueError("SOURCE_SCOPE_UNPROVABLE")
    expected_row_fields = (
        expected.source_sha256,
        expected.selected_stream_index,
        expected.timebase_num,
        expected.timebase_den,
        1,
    )
    sample_rows: dict[int, dict] = {}
    for expected_row_id, row in enumerate(rows, start=start):
        actual_row = (
            row["row_id"],
            row["source_sha256"],
            row["stream_index"],
            row["timebase_num"],
            row["timebase_den"],
            row["active"],
        )
        if actual_row != (expected_row_id, *expected_row_fields) or type(row["pts"]) is not int:
            raise ValueError("SOURCE_SCOPE_UNPROVABLE")
        sample_rows[int(row["row_id"])] = dict(row)
    return sample_rows


def inspect_single_source_generation(
    db_path: Path,
    manifest_path: Path,
    *,
    expected: SourceGenerationExpectation,
) -> VerifiedGenerationEvidence:
    snapshot_evidence = _validate_source_expectation(expected)
    db_real, manifest, manifest_bytes = _load_and_verify_manifest(db_path, manifest_path, expected)
    try:
        conn = sqlite3.connect(f"{db_real.as_uri()}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA query_only=ON")
            conn.execute("BEGIN")
            committed = _verify_generation_state_and_vectors(conn, db_real, manifest, expected)
            sample_rows = _load_verified_source_samples(
                conn,
                expected,
                committed,
                allow_null_revision=snapshot_evidence is not None,
            )
        finally:
            conn.close()
    except ValueError:
        raise
    except sqlite3.Error as exc:
        raise ValueError("GENERATION_EVIDENCE_INVALID") from exc
    return VerifiedGenerationEvidence(
        sample_rows=sample_rows,
        manifest_digest=hashlib.sha256(manifest_bytes).hexdigest(),
        source_sample_count=len(sample_rows),
        committed_row_count=committed,
        eligibility_state="SINGLE_SOURCE_VERIFIED",
    )


__all__ = ["SourceGenerationExpectation", "VerifiedGenerationEvidence", "inspect_single_source_generation"]
