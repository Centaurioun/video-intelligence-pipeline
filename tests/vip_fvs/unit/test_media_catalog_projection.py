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
