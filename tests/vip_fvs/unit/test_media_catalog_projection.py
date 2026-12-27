from __future__ import annotations

from types import SimpleNamespace

import pytest

from vip_fvs.media_catalog_projection import (
    project_media_catalog,
    summarize_media_catalog,
)


def make_context(count: int, *, duplicate_last: bool = False):
    entries = []
    for index in range(count):
        occurrence = "occ-000" if duplicate_last and index == count - 1 else f"occ-{index:03}"
        entries.append(SimpleNamespace(
            occurrence_id=occurrence,
            occurrence_identity_state="VERIFIED",
            revision_id=f"rev-{index:03}",
            source_sha256=f"{index + 1:064x}",
            selected_stream_index=0,
            source_path=None,
            display_name=f"video {index:03}.mp4",
        ))
    manifest = SimpleNamespace(entries=tuple(entries), manifest_digest="a" * 64)
    return SimpleNamespace(manifest=manifest)


def lookup_for(context, entry):
    index = context.manifest.entries.index(entry)
    return {
        "match_state": "MATCHED",
        "occurrence_id": entry.occurrence_id,
        "revision_id": entry.revision_id,
        "source_sha256": entry.source_sha256,
        "stream_index": entry.selected_stream_index,
        "index_state": "INDEXED" if index < 100 else "UNKNOWN",
        "duration_seconds": 12.5,
        "width": 1920,
        "height": 1080,
        "time_basis": "MATCHED_SOURCE_METADATA",
        "timebase_num": 1,
        "timebase_den": 90000,
    }


def empty_preview_summary(_context):
    return {}


def test_filter_before_page_on_101_sources():
    context = make_context(101)
    def last_only_is_indexed(_context, entry):
        result = lookup_for(context, entry)
        result["index_state"] = "INDEXED" if entry is context.manifest.entries[-1] else "UNINDEXED"
        return result

    result = project_media_catalog(
        context,
        metadata_lookup=last_only_is_indexed,
        preview_summary=empty_preview_summary,
        filter={"index_state": "INDEXED"},
        limit=1,
        offset=0,
    )

    assert result["declared_count"] == 101
    assert result["filtered_count"] == 1
    assert len(result["items"]) == 1
    assert result["items"][0]["label"] == "video 100.mp4"
    assert result["items"][0]["duration_seconds"] == 12.5
    assert result["items"][0]["geometry"] == {"width": 1920, "height": 1080}
    assert result["items"][0]["time_basis"] == "MATCHED_SOURCE_METADATA"
    assert result["scope"]["archive_coverage_state"] == "NOT_OBSERVED"
    assert result["coverage_state"] == "UNKNOWN"


def test_missing_original_with_independently_ready_cache_and_unknown_metadata(tmp_path):
    context = make_context(1)
    entry = context.manifest.entries[0]
    entry.source_path = tmp_path / "missing-original.mp4"
    preview_key = (entry.occurrence_id, entry.revision_id, entry.source_sha256, 0)

    result = project_media_catalog(
        context,
        metadata_lookup=lambda _context, _entry: None,
        preview_summary=lambda _context: {preview_key: "READY"},
        filter={}, limit=5, offset=0,
    )

    item = result["items"][0]
    assert item["presence_state"] == "MISSING"
    assert item["preview_state"] == "READY"
    assert item["duration_seconds"] is None
    assert item["time_basis"] is None
    assert item["geometry"] is None
    assert item["identity_state"] == "VERIFIED"


def test_projection_never_hashes_sources_or_reads_image_bytes(monkeypatch, tmp_path):
    context = make_context(1)
    entry = context.manifest.entries[0]
    entry.source_path = tmp_path / "synthetic-source.mp4"
    entry.source_path.write_bytes(b"synthetic source bytes")

    def forbidden(*_args, **_kwargs):
        raise AssertionError("catalog projection attempted a source/image byte read or hash")

    monkeypatch.setattr("vip_fvs.source_adapter._stream_source_sha256_nofollow", forbidden)
    monkeypatch.setattr("vip_fvs.preview_catalog.resolve_cached_preview", forbidden)
    monkeypatch.setattr("pathlib.Path.read_bytes", forbidden)

    result = project_media_catalog(
        context,
        metadata_lookup=lookup_for,
        preview_summary=empty_preview_summary,
        filter={}, limit=5, offset=0,
    )

    assert result["items"][0]["presence_state"] == "PRESENT"


def test_summary_counts_entire_declared_scope_and_keeps_unknown_separate():
    context = make_context(101)
    result = summarize_media_catalog(
        context, metadata_lookup=lookup_for, preview_summary=empty_preview_summary
    )

    assert result["declared_count"] == 101
    assert result["index_counts"] == {"INDEXED": 100, "UNKNOWN": 1}
    assert result["scope"]["archive_coverage_state"] == "NOT_OBSERVED"
    assert result["coverage_state"] == "UNKNOWN"


def test_duplicate_identity_is_ambiguous_and_not_actionable():
    context = make_context(2, duplicate_last=True)
    result = project_media_catalog(
        context,
        metadata_lookup=lookup_for,
        preview_summary=empty_preview_summary,
        filter={}, limit=10, offset=0,
    )

    assert [item["identity_state"] for item in result["items"]] == ["AMBIGUOUS", "AMBIGUOUS"]
    assert all(item["source_key"] is None for item in result["items"])


def test_missing_identity_cannot_become_an_actionable_source_key():
    context = make_context(1)
    context.manifest.entries[0].occurrence_id = None
    result = project_media_catalog(
        context, metadata_lookup=lookup_for, preview_summary=empty_preview_summary,
        filter={}, limit=10, offset=0,
    )

    assert result["items"][0]["identity_state"] == "UNKNOWN"
    assert result["items"][0]["source_key"] is None


@pytest.mark.parametrize("limit,offset", [(0, 0), (51, 0), (1, -1), (True, 0)])
def test_page_bounds_are_closed(limit, offset):
    with pytest.raises(ValueError, match="MEDIA_CATALOG_PAGE_INVALID"):
        project_media_catalog(
            make_context(1), metadata_lookup=lookup_for,
            preview_summary=empty_preview_summary, filter={}, limit=limit, offset=offset,
        )


def test_unknown_filter_fields_and_values_are_rejected():
    context = make_context(1)
    with pytest.raises(ValueError, match="MEDIA_CATALOG_FILTER_INVALID"):
        project_media_catalog(
            context, metadata_lookup=lookup_for, preview_summary=empty_preview_summary,
            filter={"filename": "video"}, limit=10, offset=0,
        )
    with pytest.raises(ValueError, match="MEDIA_CATALOG_FILTER_INVALID"):
        project_media_catalog(
            context, metadata_lookup=lookup_for, preview_summary=empty_preview_summary,
            filter={"presence": "PROBABLY"}, limit=10, offset=0,
        )


def test_desktop_workspace_resolves_v1_manifest_occurrence_ids_consistently(tmp_path):
    import hashlib
    from types import SimpleNamespace
    from gate0.identity import opaque_id
    from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory
    from gate0.policy import PolicyDecision
    from vip_fvs.desktop_workspace import DesktopWorkspace
    from vip_fvs.media_presentation_contracts import SourceKey
    from vip_fvs.source_adapter import (
        MultiSourceManifest,
        SourceManifestEntry,
        _canonical_manifest_bytes,
        _manifest_body,
    )

    media_path = tmp_path / "ballet_v1.mp4"
    media_path.write_bytes(b"synthetic-v1-media-bytes")
    media_sha = hashlib.sha256(media_path.read_bytes()).hexdigest()
    rev_id = "rev-v1-1"
    occ_id = "occ-v1-verified"

    decision = PolicyDecision(
        "policy-v1-1", (rev_id,), "DISCOVER", "SYNTHETIC",
        ("source_manifest", "discovery_authorization"), "LOCAL_ONLY", "LOCAL",
        "2030-01-01T00:00:00Z", None, "e" * 64, "ALLOW", True,
    )
    inventory = build_inventory(
        (SourceOccurrence(occ_id, rev_id, "content-v1-1", media_path),),
        {rev_id: ProbeEvidence({"streams": [{"index": 0, "codec_type": "video"}]}, (1, 1000))},
        decision,
        now="2026-12-01T00:00:00Z",
    )
    sm_doc = {"records": list(inventory.source_records), "revision_ids": [rev_id]}
    sm_path = tmp_path / "source_manifest.json"
    sm_bytes = _canonical_manifest_bytes(sm_doc)
    sm_path.write_bytes(sm_bytes)
    sm_digest = hashlib.sha256(sm_bytes).hexdigest()

    v1_entry = SourceManifestEntry(
        revision_id=rev_id,
        content_id="content-v1-1",
        source_path=media_path,
        source_sha256=media_sha,
        selected_stream_index=0,
        selection_source="unique_probe",
        inventory_digest=inventory.inventory_digest,
        policy_decision_ref=decision.policy_decision_id,
        custody_state="PRESERVED",
        inventory_artifact_id=opaque_id("artifact", {"type": "source_manifest.json", "digest": sm_digest}),
        inventory_payload_digest=sm_digest,
        occurrence_id=None,
        occurrence_identity_state="NOT_RECORDED_IN_V1_MANIFEST",
    )
    manifest_body = _manifest_body((v1_entry,))
    manifest_digest = hashlib.sha256(_canonical_manifest_bytes(manifest_body)).hexdigest()
    manifest = MultiSourceManifest((v1_entry,), manifest_digest)

    index_root = tmp_path / "index"
    index_root.mkdir()
    context = SimpleNamespace(
        index_root=index_root,
        manifest=manifest,
        inventory_payloads=(inventory,),
        source_manifest_paths=(sm_path,),
        allowed_inventory_root=tmp_path,
        preview_cache_root=None,
        engine=SimpleNamespace(build_generation_spec=lambda _s: SimpleNamespace(generation_id="gen-1", space_id="space-1")),
        semantic_space=object(),
    )
    workspace = DesktopWorkspace(context, tmp_path / "collections.sqlite3")
    workspace._index_binding = lambda: {
        "manifest_digest": manifest_digest,
        "generation_id": "gen-1",
        "space_id": "space-1",
    }
    try:
        lib = workspace.library(limit=50, offset=0)
        assert lib["sources"][0]["occurrence_id"] == occ_id
        assert lib["sources"][0]["occurrence_identity_state"] == "VERIFIED"

        cat = workspace.media_catalog(filter={}, limit=50, offset=0)
        assert cat["items"][0]["identity_state"] == "VERIFIED"
        assert cat["items"][0]["index_state"] == "INDEXED"
        assert cat["items"][0]["source_key"] is not None
        assert cat["items"][0]["source_key"]["occurrence_id"] == occ_id

        summary = workspace.media_catalog_summary()
        assert summary["index_counts"] == {"INDEXED": 1}

        sk = SourceKey.from_dict(cat["items"][0]["source_key"])
        meta = workspace.media_source_metadata(sk)
        assert meta["occurrence_identity_state"] == "VERIFIED"
        assert meta["index_evidence_state"] == "INDEXED"
        assert meta["source_bytes_read"] is False
    finally:
        workspace.close()


def test_d11_over_50_row_paging_filter_clear_and_missing_index_vs_zero_state(tmp_path):
    from vip_fvs.desktop_workspace import DesktopWorkspace

    # 1. >50-row (105-entry) paging and filter -> clear round-trip
    context_105 = make_context(105)
    page1 = project_media_catalog(
        context_105, metadata_lookup=lookup_for, preview_summary=empty_preview_summary,
        filter={}, limit=50, offset=0,
    )
    page2 = project_media_catalog(
        context_105, metadata_lookup=lookup_for, preview_summary=empty_preview_summary,
        filter={}, limit=50, offset=page1["next_offset"],
    )
    page3 = project_media_catalog(
        context_105, metadata_lookup=lookup_for, preview_summary=empty_preview_summary,
        filter={}, limit=50, offset=page2["next_offset"],
    )
    assert page1["declared_count"] == 105 and page1["next_offset"] == 50 and len(page1["items"]) == 50
    assert page2["next_offset"] == 100 and len(page2["items"]) == 50
    assert page3["next_offset"] is None and len(page3["items"]) == 5
    all_labels = [item["label"] for p in (page1, page2, page3) for item in p["items"]]
    assert len(all_labels) == 105 and len(set(all_labels)) == 105

    filtered = project_media_catalog(
        context_105, metadata_lookup=lookup_for, preview_summary=empty_preview_summary,
        filter={"index_state": "UNKNOWN"}, limit=50, offset=0,
    )
    assert filtered["filtered_count"] == 5 and filtered["next_offset"] is None
    cleared = project_media_catalog(
        context_105, metadata_lookup=lookup_for, preview_summary=empty_preview_summary,
        filter={}, limit=50, offset=0,
    )
    assert cleared["filtered_count"] == 105 and cleared["next_offset"] == 50

    # 2. Missing index vs zero-source manifest in DesktopWorkspace
    zero_ctx = make_context(0)
    zero_ctx.index_root = tmp_path / "idx-zero"
    zero_ctx.index_root.mkdir()
    zero_ws = DesktopWorkspace(zero_ctx, tmp_path / "col-zero.sqlite3")
    try:
        zero_cat = zero_ws.media_catalog(filter={}, limit=50, offset=0)
        assert zero_cat["declared_count"] == 0
        assert zero_cat["index_counts"] == {}
        assert zero_ws.index_manager()["index_evidence_state"] == "NOT_VERIFIED"
        assert zero_ws.index_manager()["source_count"] == 0
    finally:
        zero_ws.close()

    missing_idx_ctx = make_context(3)
    for idx, entry in enumerate(missing_idx_ctx.manifest.entries):
        entry.source_path = tmp_path / f"source_{idx}.mp4"
    missing_idx_ctx.index_root = tmp_path / "idx-missing"
    missing_idx_ctx.index_root.mkdir()
    missing_ws = DesktopWorkspace(missing_idx_ctx, tmp_path / "col-missing.sqlite3")
    try:
        missing_cat = missing_ws.media_catalog(filter={}, limit=50, offset=0)
        assert missing_cat["declared_count"] == 3
        assert missing_cat["index_counts"] == {"UNVERIFIED": 3}
        mgr = missing_ws.index_manager()
        assert mgr["source_count"] == 3
        assert mgr["index_evidence_state"] == "NOT_VERIFIED"
    finally:
        missing_ws.close()
