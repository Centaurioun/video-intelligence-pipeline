from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from vip_fvs import personal_library_publication as pub
from vip_fvs.video_retrieval import derive_video_space_id


def _occurrence(occ_id: str, rev_id: str, sha_char: str) -> dict[str, str]:
    return {
        "occurrence_id": occ_id,
        "source_revision_id": rev_id,
        "source_sha256": sha_char * 64,
    }


def _snapshot_entry(occ_id: str, rev_id: str, relative_path: str, sha_char: str) -> SimpleNamespace:
    return SimpleNamespace(
        occurrence_id=occ_id,
        source_revision_id=rev_id,
        relative_path=relative_path,
        sha256=sha_char * 64,
    )


def _expected_binding(occ_id: str, rev_id: str, relative_path: str, sha_char: str) -> dict[str, str]:
    return {
        **_occurrence(occ_id, rev_id, sha_char),
        "relative_path": relative_path,
    }


def _window_entry(
    window_fingerprint: str,
    expected_ordinal: int,
    start_pts: int,
    occurrence_bindings: tuple[dict[str, str], ...],
) -> dict[str, object]:
    return {
        "window_fingerprint": window_fingerprint,
        "expected_ordinal": expected_ordinal,
        "stream_index": 0,
        "start_pts": start_pts,
        "end_pts_exclusive": start_pts + 100,
        "timebase_num": 1,
        "timebase_den": 30,
        "occurrence_bindings": occurrence_bindings,
    }


def _synthetic_space() -> dict[str, object]:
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


class _BoundClient:
    def __init__(self, vector: list[float]) -> None:
        self._vector = vector
        self.runtime_identity = "rt-1"
        self.space = _synthetic_space()
        self.video_space_id = derive_video_space_id(self.space)

    def embed_texts(self, texts: list[str], timeout: int = 10) -> list[list[float]]:
        return [self._vector]


def _duplicate_window_generation() -> tuple[SimpleNamespace, SimpleNamespace, SimpleNamespace]:
    space = _synthetic_space()
    tie_bindings = (
        {"occurrence_id": "occ-c2", "source_revision_id": "srev-c2"},
        {"occurrence_id": "occ-c1", "source_revision_id": "srev-c1"},
    )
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
            _occurrence("occ-b", "srev-b", "a"),
            _occurrence("occ-a", "srev-a", "a"),
            _occurrence("occ-c1", "srev-c1", "b"),
            _occurrence("occ-c2", "srev-c2", "b"),
            _occurrence("occ-solo", "srev-solo", "d"),
        ),
        expected_coverage=(
            # Intentionally unsorted to verify deterministic sorting.
            _window_entry(
                "wf-dup",
                0,
                0,
                (
                    {"occurrence_id": "occ-b", "source_revision_id": "srev-b"},
                    {"occurrence_id": "occ-a", "source_revision_id": "srev-a"},
                ),
            ),
            _window_entry("wf-tie", 5, 100, tie_bindings),
            _window_entry("wf-tie", 2, 200, tie_bindings),
            _window_entry("wf-solo", 3, 300, ({"occurrence_id": "occ-solo", "source_revision_id": "srev-solo"},)),
        ),
    )
    snapshot = SimpleNamespace(
        entries=(
            _snapshot_entry("occ-b", "srev-b", "copy_b.mp4", "a"),
            _snapshot_entry("occ-a", "srev-a", "copy_a.mp4", "a"),
            _snapshot_entry("occ-c1", "srev-c1", "tie_1.mp4", "b"),
            _snapshot_entry("occ-c2", "srev-c2", "tie_2.mp4", "b"),
            _snapshot_entry("occ-solo", "srev-solo", "solo.mp4", "d"),
        ),
    )
    return manifest, identity, snapshot


def test_search_ranks_unique_windows_without_duplicate_crowding_and_nests_sorted_bindings(tmp_path):
    # Row 0 (high score, 2 duplicate copies), Row 1 (tied lower score, ordinal 5),
    # Row 2 (tied lower score, ordinal 2, same fingerprint prefix tie-break test),
    # Row 3 (single occurrence, highest score).
    matrix = np.array([[0.8, 0.6], [0.6, 0.8], [0.6, 0.8], [1.0, 0.0]], dtype="<f4")
    matrix.setflags(write=False)
    manifest, identity, snapshot = _duplicate_window_generation()

    with patch.object(pub, "completed_generation_with_inventory", return_value=(manifest, identity, snapshot)), \
         patch.object(pub, "_matrix", return_value=matrix):
        res = pub.search(tmp_path, "lib-dup", None, _BoundClient([1.0, 0.0]), "query", top_k=3)

    assert len(res["hits"]) == 3
    assert [h["rank"] for h in res["hits"]] == [1, 2, 3]
    assert [h["window_fingerprint"] for h in res["hits"]] == ["wf-solo", "wf-dup", "wf-tie"]
    # Tie on score + window_fingerprint breaks by ascending expected_ordinal (2 before 5).
    assert res["hits"][2]["expected_ordinal"] == 2

    solo_hit = res["hits"][0]
    assert solo_hit["binding_eligible"] is False
    assert solo_hit["occurrence_id"] == "occ-solo"
    assert solo_hit["source_revision_id"] == "srev-solo"
    assert solo_hit["relative_path"] == "solo.mp4"
    assert solo_hit["source_sha256"] == "d" * 64
    assert solo_hit["occurrence_bindings"] == [_expected_binding("occ-solo", "srev-solo", "solo.mp4", "d")]

    dup_hit = res["hits"][1]
    assert dup_hit["binding_eligible"] is False
    assert dup_hit["occurrence_id"] is None
    assert dup_hit["source_revision_id"] is None
    assert dup_hit["relative_path"] == ""
    assert dup_hit["source_sha256"] == "a" * 64
    assert dup_hit["occurrence_bindings"] == [
        _expected_binding("occ-a", "srev-a", "copy_a.mp4", "a"),
        _expected_binding("occ-b", "srev-b", "copy_b.mp4", "a"),
    ]
