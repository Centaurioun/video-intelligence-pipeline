from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from vip_fvs import personal_library_publication as pub
from vip_fvs.personal_mcp_search import project_search_result


def _manifest():
    return SimpleNamespace(
        sha256="d" * 64,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
    )


def _window(wf, ordinal, start_pts, bindings):
    return {
        "window_fingerprint": wf,
        "expected_ordinal": ordinal,
        "stream_index": 0,
        "start_pts": start_pts,
        "end_pts_exclusive": start_pts + 90,
        "timebase_num": 1,
        "timebase_den": 30,
        "occurrence_bindings": bindings,
    }


def _duplicate_library_identity():
    dup_sha = "1" * 64
    other_sha = "2" * 64
    return SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="gen-dup",
        video_revision_id="rev-dup",
        video_space_id="space-dup",
        video_policy_id="policy-dup",
        runtime_identity="rt-dup",
        declared_inventory=(
            {
                "occurrence_id": "occ-dup-c",
                "source_revision_id": "srev-c",
                "relative_path": "dup/copy-c.mp4",
                "source_sha256": dup_sha,
            },
            {
                "occurrence_id": "occ-dup-a",
                "source_revision_id": "srev-a",
                "relative_path": "dup/copy-a.mp4",
                "source_sha256": dup_sha,
            },
            {
                "occurrence_id": "occ-dup-b",
                "source_revision_id": "srev-b",
                "relative_path": "dup/copy-b.mp4",
                "source_sha256": dup_sha,
            },
            {
                "occurrence_id": "occ-distinct",
                "source_revision_id": "srev-d",
                "relative_path": "other/clip.mp4",
                "source_sha256": other_sha,
            },
        ),
        expected_coverage=(
            _window(
                "wf-dup-shared",
                0,
                0,
                (
                    {"occurrence_id": "occ-dup-c", "source_revision_id": "srev-c"},
                    {"occurrence_id": "occ-dup-a", "source_revision_id": "srev-a"},
                    {"occurrence_id": "occ-dup-b", "source_revision_id": "srev-b"},
                ),
            ),
            _window(
                "wf-distinct",
                1,
                90,
                ({"occurrence_id": "occ-distinct", "source_revision_id": "srev-d"},),
            ),
        ),
    )


def test_duplicate_copies_do_not_crowd_top_k_in_moment_or_video_mode():
    manifest = _manifest()
    identity = _duplicate_library_identity()
    scores = np.array([0.95, 0.80], dtype=np.float64)

    for mode in ("MOMENT", "VIDEO"):
        res = pub.rank_publication(
            "lib-dup", "sunset", manifest, identity, scores, 2, mode, 0, False
        )
        assert res["total"] == 2
        assert len(res["hits"]) == 2
        first, second = res["hits"]

        assert first["rank"] == 1
        assert first["window_fingerprint"] == "wf-dup-shared"
        assert first["occurrence_id"] == "occ-dup-a"
        assert first["source_revision_id"] == "srev-a"
        assert first["source_sha256"] == "1" * 64
        assert first["binding_eligible"] is False
        assert first["duplicate_occurrence_ids"] == ["occ-dup-b", "occ-dup-c"]

        assert second["rank"] == 2
        assert second["window_fingerprint"] == "wf-distinct"
        assert second["occurrence_id"] == "occ-distinct"
        assert second["source_sha256"] == "2" * 64
        assert second["binding_eligible"] is True
        assert "duplicate_occurrence_ids" not in second


def test_deduplicated_pagination_consistent_across_offsets_and_modes():
    manifest = _manifest()
    identity = _duplicate_library_identity()
    scores = np.array([0.95, 0.80], dtype=np.float64)

    for mode in ("MOMENT", "VIDEO"):
        page1 = pub.rank_publication(
            "lib-dup", "sunset", manifest, identity, scores, 1, mode, 0, False
        )
        page2 = pub.rank_publication(
            "lib-dup", "sunset", manifest, identity, scores, 1, mode, 1, False
        )
        page3 = pub.rank_publication(
            "lib-dup", "sunset", manifest, identity, scores, 1, mode, 2, False
        )

        assert page1["total"] == page2["total"] == page3["total"] == 2
        assert [(h["rank"], h["occurrence_id"]) for h in page1["hits"]] == [(1, "occ-dup-a")]
        assert [(h["rank"], h["occurrence_id"]) for h in page2["hits"]] == [(2, "occ-distinct")]
        assert page3["hits"] == []


def test_video_mode_deduplicates_separate_windows_sharing_source_sha256():
    manifest = _manifest()
    identity = _duplicate_library_identity()
    identity.expected_coverage = (
        _window("wf-dup-1", 0, 0, ({"occurrence_id": "occ-dup-c", "source_revision_id": "srev-c"},)),
        _window("wf-dup-2", 1, 90, ({"occurrence_id": "occ-dup-a", "source_revision_id": "srev-a"},)),
        _window("wf-dup-3", 2, 180, ({"occurrence_id": "occ-dup-b", "source_revision_id": "srev-b"},)),
        _window("wf-distinct", 3, 270, ({"occurrence_id": "occ-distinct", "source_revision_id": "srev-d"},)),
    )
    scores = np.array([0.95, 0.90, 0.85, 0.70], dtype=np.float64)

    video = pub.rank_publication(
        "lib-dup", "sunset", manifest, identity, scores, 2, "VIDEO", 0, False
    )
    assert video["total"] == 2
    assert [(h["rank"], h["occurrence_id"], h["source_sha256"]) for h in video["hits"]] == [
        (1, "occ-dup-c", "1" * 64),
        (2, "occ-distinct", "2" * 64),
    ]

    page2 = pub.rank_publication(
        "lib-dup", "sunset", manifest, identity, scores, 1, "VIDEO", 1, False
    )
    assert page2["total"] == 2
    assert [(h["rank"], h["occurrence_id"]) for h in page2["hits"]] == [(2, "occ-distinct")]


def test_best_per_video_falls_back_to_occurrence_when_source_sha256_empty():
    ranked = [
        {"occurrence_id": "occ-1", "source_revision_id": "rev-1", "source_sha256": "", "score": 0.9},
        {"occurrence_id": "occ-1", "source_revision_id": "rev-1", "source_sha256": "", "score": 0.8},
        {"occurrence_id": "occ-2", "source_revision_id": "rev-2", "source_sha256": "", "score": 0.7},
    ]
    deduped = pub._best_per_video(ranked)
    assert [(h["occurrence_id"], h["score"]) for h in deduped] == [
        ("occ-1", 0.9),
        ("occ-2", 0.7),
    ]


def test_mcp_projection_preserves_duplicate_occurrence_ids_only_when_present():
    manifest = _manifest()
    identity = _duplicate_library_identity()
    scores = np.array([0.95, 0.80], dtype=np.float64)
    raw = pub.rank_publication(
        "lib-dup", "sunset", manifest, identity, scores, 2, "MOMENT", 0, False
    )

    verbose = project_search_result(raw, compact=False)
    assert verbose["hits"][0]["duplicate_occurrence_ids"] == ["occ-dup-b", "occ-dup-c"]
    assert "duplicate_occurrence_ids" not in verbose["hits"][1]

    compact = project_search_result(raw, compact=True)
    assert all("duplicate_occurrence_ids" not in h for h in compact["hits"])
