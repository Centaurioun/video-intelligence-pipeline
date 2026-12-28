"""Unit tests for >1 GB streaming artifact verification and chunked vector operations."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs.personal_library_generation import (
    inventory_snapshot_sha256,
    validate_library_generation_manifest,
    verify_generation_artifacts,
)
from vip_fvs.personal_library_inventory import (
    InventoryEntry,
    InventoryRoot,
    scan_inventory,
)
from vip_fvs.personal_library_vectors import (
    SearchScoreContext,
    VectorReadSpec,
    extract_verified_rows,
    score_verified_vectors,
    stream_file_sha256,
)


def _write_large_vector_file(
    path: Path, num_rows: int, dim: int, targets: dict[int, np.ndarray]
) -> str:
    base_row = np.zeros(dim, dtype="<f4")
    base_row[1] = 1.0
    block_rows = 4096
    base_block = np.broadcast_to(base_row, (block_rows, dim)).copy()
    digest = hashlib.sha256()
    with path.open("wb") as handle:
        for start in range(0, num_rows, block_rows):
            count = min(block_rows, num_rows - start)
            chunk = base_block[:count].copy()
            for row_idx, vec in targets.items():
                if start <= row_idx < start + count:
                    chunk[row_idx - start] = vec
            raw = chunk.tobytes()
            handle.write(raw)
            digest.update(raw)
    return digest.hexdigest()


@dataclass(frozen=True, slots=True)
class _VirtualCoverage:
    num_rows: int
    entry: InventoryEntry

    def __len__(self) -> int:
        return self.num_rows

    def __getitem__(self, row: int) -> dict[str, Any]:
        if row < 0 or row >= self.num_rows:
            raise IndexError(row)
        fp = f"wf-a-{row:06d}" if row == 262_140 else f"wf-b-{row:06d}"
        return {
            "window_fingerprint": fp,
            "expected_ordinal": row,
            "stream_index": 0,
            "start_pts": row * 10,
            "end_pts_exclusive": (row + 1) * 10,
            "timebase_num": 1,
            "timebase_den": 30,
            "occurrence_bindings": (
                {
                    "occurrence_id": self.entry.occurrence_id,
                    "source_revision_id": self.entry.source_revision_id,
                },
            ),
        }


def _make_1gb_manifest_and_entry(
    tmp_path: Path, expected_sha: str, stream_size: int
) -> tuple[InventoryEntry, Any]:
    lib_id = "lib_" + "9" * 32
    src_dir = tmp_path / "src_1gb"
    src_dir.mkdir()
    (src_dir / "clip.mp4").write_bytes(b"clip")
    snapshot = scan_inventory(InventoryRoot.create(src_dir, lib_id))
    entry = snapshot.entries[0]
    inv_sha = inventory_snapshot_sha256(snapshot)
    raw_manifest = canonical_bytes({
        "schema_id": "vip.personal-local.library-generation-manifest.v1",
        "generation_id": "gen-1gb",
        "library_id": lib_id,
        "inventory_id": lib_id,
        "inventory_revision_id": inv_sha,
        "inventory_sha256": inv_sha,
        "inventory_state": "VERIFIED",
        "coverage_state": "COMPLETE",
        "included_occurrence_ids": [entry.occurrence_id],
        "excluded_occurrences": [],
        "artifacts": [{
            "artifact_id": "vectors",
            "kind": "vectors",
            "relative_path": "vectors.f32",
            "sha256": expected_sha,
            "byte_count": stream_size,
        }],
    })
    manifest = validate_library_generation_manifest(
        raw_manifest,
        expected_sha256=hashlib.sha256(raw_manifest).hexdigest(),
        inventory=snapshot,
    )
    return entry, manifest


def _make_1gb_virtual_identity(entry: InventoryEntry, num_rows: int) -> SimpleNamespace:
    return SimpleNamespace(
        video_generation_id="g" * 64,
        video_revision_id="rev-1gb",
        video_space_id="space-1gb",
        declared_inventory=({
            "occurrence_id": entry.occurrence_id,
            "relative_path": entry.relative_path,
            "source_sha256": entry.sha256,
        },),
        expected_coverage=_VirtualCoverage(num_rows, entry),
    )


def test_over_1gb_vectors_streaming_verify_chunked_search_and_reusable_windows(
    tmp_path: Path,
) -> None:
    num_rows, dim = 262_144, 1024
    vec_path = tmp_path / "vectors.f32"
    target_high = np.zeros(dim, dtype="<f4")
    target_high[0] = 1.0
    target_mid = np.zeros(dim, dtype="<f4")
    target_mid[0], target_mid[1] = 0.8, 0.6
    targets = {7: target_mid, 131_072: target_high, 262_140: target_high}
    try:
        expected_sha = _write_large_vector_file(vec_path, num_rows, dim, targets)
        assert vec_path.stat().st_size == num_rows * dim * 4 > 1_000_000_000
        stream_sha, stream_size = stream_file_sha256(vec_path)
        assert (stream_sha, stream_size) == (expected_sha, num_rows * dim * 4)

        entry, manifest = _make_1gb_manifest_and_entry(tmp_path, expected_sha, stream_size)
        verify_generation_artifacts(tmp_path, manifest)
        with pytest.raises(ValueError, match="LIBRARY_GENERATION_ARTIFACT_SIZE_LIMIT"):
            verify_generation_artifacts(tmp_path, manifest, max_artifact_bytes=1_000_000_000)

        identity = _make_1gb_virtual_identity(entry, num_rows)
        query_vec = np.zeros((1, dim), dtype=np.float64)
        query_vec[0, 0] = 1.0
        spec = VectorReadSpec(path=vec_path, expected_sha256=expected_sha, num_rows=num_rows)
        context = SearchScoreContext(
            identity=identity,
            inventory_by_occ={entry.occurrence_id: identity.declared_inventory[0]},
            top_k=3,
        )
        hits, small_cache = score_verified_vectors(spec, query_vec, context)
        assert small_cache is None
        assert [h["vector_row_id"] for h in hits] == [262_140, 131_072, 7]
        assert [h["score"] for h in hits] == [pytest.approx(1.0), pytest.approx(1.0), pytest.approx(0.8)]

        reused = extract_verified_rows(spec, {7: "k7", 262_140: "k_last"})
        assert set(reused) == {"k7", "k_last"}
        assert np.array_equal(reused["k7"], target_mid)
        assert np.array_equal(reused["k_last"], target_high)
    finally:
        vec_path.unlink(missing_ok=True)
