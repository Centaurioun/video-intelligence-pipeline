"""Read-only verification of a single-source persistent-index generation."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sqlite3
from typing import Any, Mapping

from persistent_local_index.model_space import generation_id_for, generation_spec_from_manifest, semantic_space_id
from .source_snapshot import SourceSnapshotError, verify_snapshot_evidence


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


def inspect_single_source_generation(db_path: Path, manifest_path: Path, *, expected: SourceGenerationExpectation) -> VerifiedGenerationEvidence:
    if (not expected.generation_id or not expected.semantic_space_id or not expected.source_locator
            or not expected.source_revision_id or type(expected.source_byte_count) is not int or expected.source_byte_count < 0
            or type(expected.selected_stream_index) is not int or expected.selected_stream_index < 0
            or type(expected.timebase_num) is not int or expected.timebase_num <= 0
            or type(expected.timebase_den) is not int or expected.timebase_den <= 0
            or not isinstance(expected.source_sha256, str) or len(expected.source_sha256) != 64
            or any(char not in "0123456789abcdef" for char in expected.source_sha256)):
        raise ValueError("SOURCE_SCOPE_UNPROVABLE")
    snapshot_evidence = getattr(expected, "snapshot_evidence", None)
    if snapshot_evidence is not None:
        try:
            verify_snapshot_evidence(dict(snapshot_evidence))
        except (SourceSnapshotError, TypeError, ValueError) as exc:
            raise ValueError("SOURCE_SCOPE_UNPROVABLE") from exc
        if (snapshot_evidence.get("snapshot_path") != expected.source_locator
                or snapshot_evidence.get("snapshot_sha256") != expected.source_sha256
                or snapshot_evidence.get("source_byte_count") != expected.source_byte_count
                or snapshot_evidence.get("source_revision_id") != expected.source_revision_id):
            raise ValueError("SOURCE_SCOPE_UNPROVABLE")
    db_file, manifest_file = Path(db_path), Path(manifest_path)
    try:
        db_real, manifest_real = db_file.resolve(strict=True), manifest_file.resolve(strict=True)
        if db_file.is_symlink() or manifest_file.is_symlink() or db_real.parent != manifest_real.parent:
            raise ValueError("GENERATION_EVIDENCE_PATH_INVALID")
        manifest_bytes = manifest_real.read_bytes()
        manifest = json.loads(manifest_bytes)
    except ValueError:
        raise
    except (OSError, json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError("GENERATION_EVIDENCE_INVALID") from exc
    if not isinstance(manifest, dict) or manifest.get("generation_id") != expected.generation_id or manifest.get("space_id") != expected.semantic_space_id:
        raise ValueError("GENERATION_EVIDENCE_IDENTITY_MISMATCH")
    required_manifest = {"schema_version", "space", "sampling_policy_id", "sampling_policy_version", "sampling_interval_seconds", "selected_stream_policy", "committed_rows"}
    if not required_manifest.issubset(manifest) or type(manifest.get("committed_rows")) is not int or manifest["committed_rows"] < 0:
        raise ValueError("GENERATION_EVIDENCE_INVALID")
    try:
        manifest_spec = generation_spec_from_manifest(manifest)
        if semantic_space_id(manifest_spec.space) != manifest_spec.space_id or generation_id_for(
            space_id=manifest_spec.space_id,
            schema_version=manifest_spec.schema_version,
            sampling_policy_id=manifest_spec.sampling_policy_id,
            sampling_policy_version=manifest_spec.sampling_policy_version,
            sampling_interval_seconds=manifest_spec.sampling_interval_seconds,
            selected_stream_policy=manifest_spec.selected_stream_policy,
        ) != manifest_spec.generation_id:
            raise ValueError("GENERATION_EVIDENCE_IDENTITY_MISMATCH")
    except (KeyError, TypeError, ValueError) as exc:
        if isinstance(exc, ValueError) and str(exc) == "GENERATION_EVIDENCE_IDENTITY_MISMATCH":
            raise
        raise ValueError("GENERATION_EVIDENCE_INVALID") from exc
    try:
        conn = sqlite3.connect(f"{db_real.as_uri()}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA query_only=ON")
            conn.execute("BEGIN")
            state_rows = conn.execute("SELECT * FROM generation_state WHERE singleton=1").fetchall()
            if len(state_rows) != 1:
                raise ValueError("GENERATION_EVIDENCE_INVALID")
            state = state_rows[0]
            if (state["generation_id"] != expected.generation_id or state["space_id"] != expected.semantic_space_id
                    or state["schema_version"] != manifest["schema_version"]
                    or state["sampling_policy_id"] != manifest["sampling_policy_id"]
                    or state["sampling_policy_version"] != manifest["sampling_policy_version"]
                    or state["sampling_interval_seconds"] != manifest["sampling_interval_seconds"]
                    or int(state["committed_row_count"]) != manifest["committed_rows"]):
                raise ValueError("GENERATION_EVIDENCE_IDENTITY_MISMATCH")
            committed = int(state["committed_row_count"])
            if committed < 0 or int(state["committed_vector_bytes"]) < 0:
                raise ValueError("GENERATION_EVIDENCE_INVALID")
            vectors = db_real.parent / "vectors.f32"
            if vectors.is_symlink() or not vectors.is_file() or vectors.stat().st_size != int(state["committed_vector_bytes"]):
                raise ValueError("GENERATION_EVIDENCE_VECTOR_LENGTH_MISMATCH")
            active_sources = conn.execute("SELECT * FROM source_objects WHERE active=1 AND state='COMPLETE'").fetchall()
            if len(active_sources) != 1:
                raise ValueError("MULTI_SOURCE_INDEX_UNSUPPORTED" if len(active_sources) > 1 else "SOURCE_SCOPE_UNPROVABLE")
            source = active_sources[0]
            if source["source_sha256"] != expected.source_sha256:
                raise ValueError("SOURCE_SCOPE_UNPROVABLE")
            revision_matches = (source["source_revision"] == expected.source_revision_id)
            if snapshot_evidence is not None:
                revision_matches = source["source_revision"] in (None, expected.source_revision_id)
            if (not revision_matches
                    or int(source["size_bytes"]) != expected.source_byte_count
                    or int(source["stream_index"]) != expected.selected_stream_index
                    or int(source["timebase_num"]) != expected.timebase_num
                    or int(source["timebase_den"]) != expected.timebase_den):
                raise ValueError("SOURCE_SCOPE_UNPROVABLE")
            locations = conn.execute("SELECT path FROM source_locations WHERE source_sha256=?", (expected.source_sha256,)).fetchall()
            if len(locations) != 1 or locations[0]["path"] != expected.source_locator:
                raise ValueError("SOURCE_SCOPE_UNPROVABLE")
            start, end = source["row_start"], source["row_end"]
            if type(start) is not int or type(end) is not int or start < 0 or end < start or end > committed:
                raise ValueError("SOURCE_SCOPE_UNPROVABLE")
            rows = conn.execute(
                "SELECT row_id, source_sha256, stream_index, pts, timebase_num, timebase_den, pts_time, timestamp_human, thumbnail_relpath, active "
                "FROM samples WHERE row_id>=? AND row_id<? ORDER BY row_id", (start, end)
            ).fetchall()
            if len(rows) != end - start or [row["row_id"] for row in rows] != list(range(start, end)):
                raise ValueError("SOURCE_SCOPE_UNPROVABLE")
            sample_rows: dict[int, dict] = {}
            for row in rows:
                if (row["source_sha256"] != expected.source_sha256 or row["stream_index"] != expected.selected_stream_index
                        or row["timebase_num"] != expected.timebase_num or row["timebase_den"] != expected.timebase_den
                        or row["active"] != 1 or type(row["pts"]) is not int):
                    raise ValueError("SOURCE_SCOPE_UNPROVABLE")
                sample_rows[int(row["row_id"])] = dict(row)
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
