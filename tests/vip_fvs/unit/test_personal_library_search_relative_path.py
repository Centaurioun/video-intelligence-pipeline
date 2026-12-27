from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from vip_fvs import personal_library_publication as pub
from vip_fvs.video_retrieval import derive_video_space_id


def _space() -> dict:
    return {
        "schema_id": "vip07.video-space.v1",
        "representation_kind": "VIDEO_WINDOW",
        "model_identity": "synthetic-model-v1",
        "processor_identity": "synthetic-processor-v1",
        "encoder_contract_id": "synthetic-encoder-v1",
        "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
        "dimension": 2,
        "dtype": "<f4",
        "normalization_tolerance": 1e-6,
    }


def _client(vector: list[float]):
    space = _space()
    return SimpleNamespace(
        runtime_identity="rt-1",
        space=space,
        video_space_id=derive_video_space_id(space),
        embed_texts=lambda texts, timeout=10: [vector],
    )


def _generation_for_partial_snapshot():
    space = _space()
    manifest = SimpleNamespace(
        sha256="b" * 64,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
    )
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="gen-1",
        video_revision_id="rev-1",
        video_space_id=derive_video_space_id(space),
        video_policy_id="policy-1",
        runtime_identity="rt-1",
        space=space,
        declared_inventory=(
            {
                "occurrence_id": "occ-1",
                "source_revision_id": "srev-1",
                "source_sha256": "1" * 64,
            },
        ),
        expected_coverage=(
            {
                "window_fingerprint": "wf-2",
                "expected_ordinal": 0,
                "stream_index": 0,
                "start_pts": 0,
                "end_pts_exclusive": 100,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": (
                    {"occurrence_id": "occ-1", "source_revision_id": "srev-1"},
                ),
            },
            {
                "window_fingerprint": "wf-1",
                "expected_ordinal": 1,
                "stream_index": 0,
                "start_pts": 100,
                "end_pts_exclusive": 200,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": (
                    {"occurrence_id": "occ-2", "source_revision_id": "srev-2"},
                ),
            },
        ),
    )
    # occ-1 has a mismatched source_revision_id in snapshot (must not attribute stale path);
    # occ-2 is present in snapshot but omitted from declared_inventory (must fall back to entry.sha256).
    partial_snapshot = SimpleNamespace(
        entries=(
            SimpleNamespace(
                occurrence_id="occ-1",
                source_revision_id="srev-stale",
                relative_path="stale.mp4",
                sha256="9" * 64,
            ),
            SimpleNamespace(
                occurrence_id="occ-2",
                source_revision_id="srev-2",
                relative_path="verified/b.mp4",
                sha256="2" * 64,
            ),
        ),
    )
    return manifest, identity, partial_snapshot


def test_search_missing_snapshot_entry_returns_empty_relative_path_and_preserves_sha256(tmp_path):
    matrix = np.array([[1.0, 0.0], [0.0, 1.0]], dtype="<f4")
    matrix.setflags(write=False)
    manifest, identity, partial_snapshot = _generation_for_partial_snapshot()
    inv = 1.0 / np.sqrt(2.0)

    with patch.object(pub, "completed_generation_with_inventory", return_value=(manifest, identity, partial_snapshot)), \
         patch.object(pub, "_matrix", return_value=matrix):
        res = pub.search(tmp_path, "lib-1", None, _client([inv, inv]), "hello", top_k=2)

    by_occ = {h["occurrence_id"]: h for h in res["hits"]}
    assert by_occ["occ-1"]["relative_path"] == ""
    assert by_occ["occ-1"]["source_sha256"] == "1" * 64
    assert by_occ["occ-2"]["relative_path"] == "verified/b.mp4"
    assert by_occ["occ-2"]["source_sha256"] == "2" * 64
