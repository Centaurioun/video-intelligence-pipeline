from __future__ import annotations

from dataclasses import asdict, replace
import hashlib
import json
from pathlib import Path
import sqlite3

import pytest

from persistent_local_index.model_space import SemanticSpace, build_generation_spec
from persistent_local_index.storage import SCHEMA_SQL
from vip_fvs.core_generation_evidence import SourceGenerationExpectation, inspect_single_source_generation


def _make_valid_generation(tmp_path: Path) -> tuple[Path, Path, SourceGenerationExpectation]:
    root = tmp_path / "generation"
    root.mkdir()
    source = tmp_path / "fixture.mp4"
    source.write_bytes(b"synthetic video fixture")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    space = SemanticSpace("fake", "rev-1", "0" * 64, "1" * 64, "2" * 64, "padding=max_length", 2, "float32", "l2")
    spec = build_generation_spec(space)
    manifest = {
        "schema_version": spec.schema_version,
        "generation_id": spec.generation_id,
        "space_id": spec.space_id,
        "space": asdict(space),
        "sampling_policy_id": spec.sampling_policy_id,
        "sampling_policy_version": spec.sampling_policy_version,
        "sampling_interval_seconds": spec.sampling_interval_seconds,
        "selected_stream_policy": spec.selected_stream_policy,
        "committed_rows": 2,
    }
    manifest_path = root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    db_path = root / "index.sqlite"
    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.execute(
            "INSERT INTO generation_state (singleton, generation_id, schema_version, space_id, "
            "sampling_policy_id, sampling_policy_version, sampling_interval_seconds, "
            "committed_row_count, committed_vector_bytes, provenance_contract_version) "
            "VALUES (1, ?, ?, ?, ?, ?, ?, 2, 16, ?)",
            (
                spec.generation_id, spec.schema_version, spec.space_id, spec.sampling_policy_id,
                spec.sampling_policy_version, spec.sampling_interval_seconds, spec.provenance_contract_version,
            ),
        )
        conn.execute(
            "INSERT INTO source_objects VALUES (?, 'rev-1', ?, 2, 'codec', 10, 10, 1, 90000, NULL, 'COMPLETE', 0, 2, 'now', 1)",
            (digest, source.stat().st_size),
        )
        conn.execute(
            "INSERT INTO source_locations VALUES (?, ?, ?, ?, 'now')",
            (str(source), digest, source.stat().st_size, source.stat().st_mtime_ns),
        )
        conn.executemany(
            "INSERT INTO samples VALUES (?, ?, 2, ?, 1, 90000, 0.1, '0.1', 'thumbs/0.jpg', 1)",
            [(0, digest, 9000), (1, digest, 45000)],
        )
    (root / "vectors.f32").write_bytes(b"\0" * 16)
    expected = SourceGenerationExpectation(
        generation_id=spec.generation_id,
        semantic_space_id=spec.space_id,
        source_locator=str(source),
        source_revision_id="rev-1",
        source_sha256=digest,
        source_byte_count=source.stat().st_size,
        selected_stream_index=2,
        timebase_num=1,
        timebase_den=90000,
    )
    return db_path, manifest_path, expected


@pytest.mark.parametrize(
    "overrides",
    [
        {"source_revision_id": ""},
        {"source_byte_count": True},
        {"selected_stream_index": -1},
        {"timebase_num": 0},
        {"timebase_den": False},
        {"source_sha256": "A" * 64},
        {"source_sha256": "a" * 63},
    ],
)
def test_invalid_expectation_rejected_before_path_checks(tmp_path: Path, overrides: dict) -> None:
    _, _, expected = _make_valid_generation(tmp_path)
    bad_expected = replace(expected, **overrides)
    with pytest.raises(ValueError, match="^SOURCE_SCOPE_UNPROVABLE$"):
        inspect_single_source_generation(tmp_path / "missing.sqlite", tmp_path / "missing.json", expected=bad_expected)


def test_symlink_and_mismatched_parent_paths_rejected(tmp_path: Path) -> None:
    db_path, manifest_path, expected = _make_valid_generation(tmp_path)
    db_link = db_path.parent / "index-link.sqlite"
    db_link.symlink_to(db_path)
    with pytest.raises(ValueError, match="^GENERATION_EVIDENCE_PATH_INVALID$"):
        inspect_single_source_generation(db_link, manifest_path, expected=expected)
    other_dir = tmp_path / "other"
    other_dir.mkdir()
    other_manifest = other_dir / "manifest.json"
    other_manifest.write_bytes(manifest_path.read_bytes())
    with pytest.raises(ValueError, match="^GENERATION_EVIDENCE_PATH_INVALID$"):
        inspect_single_source_generation(db_path, other_manifest, expected=expected)


def test_manifest_recomputed_identity_mismatch_rejected(tmp_path: Path) -> None:
    db_path, manifest_path, expected = _make_valid_generation(tmp_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["space"]["model_identity"] = "tampered-model"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="^GENERATION_EVIDENCE_IDENTITY_MISMATCH$"):
        inspect_single_source_generation(db_path, manifest_path, expected=expected)


def test_manifest_boolean_row_count_rejected(tmp_path: Path) -> None:
    db_path, manifest_path, expected = _make_valid_generation(tmp_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["committed_rows"] = True
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="^GENERATION_EVIDENCE_INVALID$"):
        inspect_single_source_generation(db_path, manifest_path, expected=expected)


def test_vector_length_mismatch_rejected(tmp_path: Path) -> None:
    db_path, manifest_path, expected = _make_valid_generation(tmp_path)
    (db_path.parent / "vectors.f32").write_bytes(b"\0" * 8)
    with pytest.raises(ValueError, match="^GENERATION_EVIDENCE_VECTOR_LENGTH_MISMATCH$"):
        inspect_single_source_generation(db_path, manifest_path, expected=expected)


def test_zero_active_sources_rejected_as_unprovable(tmp_path: Path) -> None:
    db_path, manifest_path, expected = _make_valid_generation(tmp_path)
    with sqlite3.connect(db_path) as conn:
        conn.execute("DELETE FROM source_objects")
    with pytest.raises(ValueError, match="^SOURCE_SCOPE_UNPROVABLE$"):
        inspect_single_source_generation(db_path, manifest_path, expected=expected)


def test_non_int_pts_rejected(tmp_path: Path) -> None:
    db_path, manifest_path, expected = _make_valid_generation(tmp_path)
    with sqlite3.connect(db_path) as conn:
        conn.execute("UPDATE samples SET pts='not-an-int' WHERE row_id=0")
    with pytest.raises(ValueError, match="^SOURCE_SCOPE_UNPROVABLE$"):
        inspect_single_source_generation(db_path, manifest_path, expected=expected)


def test_sqlite_error_wrapped_as_invalid(tmp_path: Path) -> None:
    db_path, manifest_path, expected = _make_valid_generation(tmp_path)
    with sqlite3.connect(db_path) as conn:
        conn.execute("DROP TABLE samples")
    with pytest.raises(ValueError, match="^GENERATION_EVIDENCE_INVALID$"):
        inspect_single_source_generation(db_path, manifest_path, expected=expected)


@pytest.mark.parametrize(
    ("column", "later_column"),
    [
        ("source_revision", "size_bytes"),
        ("size_bytes", "stream_index"),
        ("stream_index", "timebase_num"),
        ("timebase_num", "timebase_den"),
    ],
)
def test_source_scope_mismatch_precedes_later_numeric_conversion(
    tmp_path: Path, column: str, later_column: str,
) -> None:
    db_path, manifest_path, expected = _make_valid_generation(tmp_path)
    # The non-STRICT fixture permits text in an integer column.
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            f"UPDATE source_objects SET {column} = ?, {later_column} = ?",
            ("other" if column == "source_revision" else 999, "bad"),
        )
    with pytest.raises(ValueError, match="^SOURCE_SCOPE_UNPROVABLE$"):
        inspect_single_source_generation(db_path, manifest_path, expected=expected)
