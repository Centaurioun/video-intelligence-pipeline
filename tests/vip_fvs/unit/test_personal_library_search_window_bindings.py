from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

from test_personal_library_publication_rcs import (
    _BoundClient,
    _coverage_window,
    _make_binding_eligibility_generation,
    _occurrence,
    _synthetic_manifest,
    _synthetic_space,
)
from test_personal_library_search_relative_path import _snapshot_entry
from vip_fvs import personal_library_publication as pub
from vip_fvs.video_retrieval import derive_video_space_id


def _window_identity(
    tag: str,
    inventory: tuple[dict, ...],
    coverage: tuple[dict, ...],
) -> SimpleNamespace:
    space = _synthetic_space()
    return SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id=f"gen-{tag}",
        video_revision_id=f"rev-{tag}",
        video_space_id=derive_video_space_id(space),
        video_policy_id=f"policy-{tag}",
        runtime_identity=f"rt-{tag}",
        space=space,
        declared_inventory=inventory,
        expected_coverage=coverage,
    )


def _duplicate_crowding_generation():
    manifest = SimpleNamespace(
        sha256="d" * 64,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
    )
    identity = _window_identity(
        "crowd",
        (
            _occurrence("occ-c", "srev-dup", "a"),
            _occurrence("occ-a", "srev-dup", "a"),
            _occurrence("occ-b", "srev-dup", "a"),
            _occurrence("occ-other", "srev-other", "b"),
        ),
        (
            _coverage_window(
                "wf-dup",
                0,
                (
                    {"occurrence_id": "occ-c", "source_revision_id": "srev-dup"},
                    {"occurrence_id": "occ-a", "source_revision_id": "srev-dup"},
                    {"occurrence_id": "occ-b", "source_revision_id": "srev-dup"},
                ),
            ),
            _coverage_window(
                "wf-distinct",
                1,
                ({"occurrence_id": "occ-other", "source_revision_id": "srev-other"},),
            ),
        ),
    )
    snapshot = SimpleNamespace(
        entries=(
            _snapshot_entry("occ-c", "srev-dup", "copies/c.mp4", "a"),
            _snapshot_entry("occ-a", "srev-dup", "copies/a.mp4", "a"),
            _snapshot_entry("occ-b", "srev-dup", "copies/b.mp4", "a"),
            _snapshot_entry("occ-other", "srev-other", "distinct.mp4", "b"),
        ),
    )
    return manifest, identity, snapshot


def test_search_duplicate_occurrences_do_not_crowd_out_distinct_top_k_windows(tmp_path):
    matrix = np.array([[1.0, 0.0], [0.6, 0.8]], dtype="<f4")
    matrix.setflags(write=False)
    manifest, identity, snapshot = _duplicate_crowding_generation()
    client = _BoundClient([1.0, 0.0], runtime_identity="rt-crowd")

    with patch.object(pub, "completed_generation_with_inventory", return_value=(manifest, identity, snapshot)), \
         patch.object(pub, "_matrix", return_value=matrix):
        res_top2 = pub.search(tmp_path, "lib-crowd", None, client, "sunset", top_k=2)
        res_top1 = pub.search(tmp_path, "lib-crowd", None, client, "sunset", top_k=1)

    assert len(res_top2["hits"]) == 2
    assert [(h["rank"], h["window_fingerprint"], h["occurrence_id"]) for h in res_top2["hits"]] == [
        (1, "wf-dup", "occ-a"),
        (2, "wf-distinct", "occ-other"),
    ]
    dup_hit = res_top2["hits"][0]
    assert dup_hit["relative_path"] == "copies/a.mp4"
    assert dup_hit["source_sha256"] == "a" * 64
    assert dup_hit["occurrence_bindings"] == [
        {"occurrence_id": "occ-a", "source_revision_id": "srev-dup", "relative_path": "copies/a.mp4", "source_sha256": "a" * 64},
        {"occurrence_id": "occ-b", "source_revision_id": "srev-dup", "relative_path": "copies/b.mp4", "source_sha256": "a" * 64},
        {"occurrence_id": "occ-c", "source_revision_id": "srev-dup", "relative_path": "copies/c.mp4", "source_sha256": "a" * 64},
    ]
    assert len(res_top1["hits"]) == 1
    assert res_top1["hits"][0]["window_fingerprint"] == "wf-dup"
    assert len(res_top1["hits"][0]["occurrence_bindings"]) == 3


def test_search_deterministic_window_and_binding_tie_breaking(tmp_path):
    manifest = _synthetic_manifest()
    identity = _window_identity(
        "tie",
        (
            _occurrence("occ-1", "srev-b", "1"),
            _occurrence("occ-2", "srev-a", "2"),
        ),
        (
            _coverage_window(
                "wf-same",
                5,
                (
                    {"occurrence_id": "occ-1", "source_revision_id": "srev-z"},
                    {"occurrence_id": "occ-1", "source_revision_id": "srev-a"},
                ),
            ),
            _coverage_window(
                "wf-same",
                2,
                ({"occurrence_id": "occ-2", "source_revision_id": "srev-a"},),
            ),
        ),
    )
    snapshot = SimpleNamespace(
        entries=(
            _snapshot_entry("occ-1", "srev-a", "one-a.mp4", "1"),
            _snapshot_entry("occ-1", "srev-z", "one-z.mp4", "1"),
            _snapshot_entry("occ-2", "srev-a", "two.mp4", "2"),
        ),
    )
    matrix = np.array([[1.0, 0.0], [1.0, 0.0]], dtype="<f4")
    matrix.setflags(write=False)
    client = _BoundClient([1.0, 0.0], runtime_identity="rt-tie")

    with patch.object(pub, "completed_generation_with_inventory", return_value=(manifest, identity, snapshot)), \
         patch.object(pub, "_matrix", return_value=matrix):
        res = pub.search(tmp_path, "lib-tie", None, client, "tie", top_k=2)

    assert [(h["rank"], h["expected_ordinal"], h["occurrence_id"], h["source_revision_id"]) for h in res["hits"]] == [
        (1, 2, "occ-2", "srev-a"),
        (2, 5, "occ-1", "srev-a"),
    ]
    assert [
        (b["occurrence_id"], b["source_revision_id"])
        for b in res["hits"][1]["occurrence_bindings"]
    ] == [("occ-1", "srev-a"), ("occ-1", "srev-z")]


def test_search_raises_sealed_source_mismatch_on_empty_occurrence_bindings(tmp_path):
    manifest = _synthetic_manifest()
    identity = _window_identity("empty-bind", (), (_coverage_window("wf-empty", 0, ()),))
    matrix = np.array([[1.0, 0.0]], dtype="<f4")
    matrix.setflags(write=False)
    client = _BoundClient([1.0, 0.0], runtime_identity="rt-empty-bind")

    with patch.object(pub, "completed_generation_with_inventory", return_value=(manifest, identity, SimpleNamespace(entries=()))), \
         patch.object(pub, "_matrix", return_value=matrix):
        with pytest.raises(ValueError, match="SEALED_SOURCE_MISMATCH"):
            pub.search(tmp_path, "lib-empty-bind", None, client, "hello", top_k=1)


def test_search_nested_bindings_stage_receipt_and_record_mcp_history_unambiguously(tmp_path):
    from vip_fvs._mcp_session_history import _record_video_hit
    from vip_fvs.personal_search_receipts import _SearchHitReceiptStore

    matrix = np.array([[1.0, 0.0], [0.0, 1.0]], dtype="<f4")
    matrix.setflags(write=False)
    manifest, identity, snapshot = _make_binding_eligibility_generation()
    inv = 1.0 / np.sqrt(2.0)
    client = _BoundClient([inv, inv], runtime_identity="rt-2")

    with patch.object(pub, "completed_generation_with_inventory", return_value=(manifest, identity, snapshot)), \
         patch.object(pub, "_matrix", return_value=matrix):
        res = pub.search(tmp_path, "lib-2", None, client, "beach", top_k=5)

    store = _SearchHitReceiptStore()
    store.stage_search_result("beach", res)
    receipt_id = res["hits"][0]["search_receipt"]
    assert isinstance(receipt_id, str)
    assert receipt_id.startswith("sr-")
    staged = store.resolve_receipt(receipt_id)
    assert staged is not None
    assert (staged.occurrence_id, staged.source_revision_id, staged.window_fingerprint, staged.rank) == (
        "occ-dup-a",
        "srev-dup",
        "wf-multi",
        1,
    )

    session_history: dict = {}
    for hit in res["hits"]:
        _record_video_hit(session_history, hit, "beach", hit["rank"])
    for occ_id in ("occ-dup-a", "occ-dup-b"):
        rec = session_history[("wf-multi", occ_id)]
        assert rec.get("retrieval_history_status") != "AMBIGUOUS"
        assert (rec["occurrence_id"], rec["source_revision_id"], rec["rank"]) == (occ_id, "srev-dup", 1)
    single_rec = session_history[("wf-single", "occ-single")]
    assert single_rec.get("retrieval_history_status") != "AMBIGUOUS"
    assert single_rec["rank"] == 2
