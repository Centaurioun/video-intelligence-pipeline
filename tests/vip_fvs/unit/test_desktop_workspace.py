from __future__ import annotations

import hashlib
from pathlib import Path
from types import SimpleNamespace

from vip_fvs.desktop_workspace import DesktopWorkspace
from vip_fvs.semantic_index import SemanticSpace
from vip_fvs.source_adapter import (
    MultiSourceManifest, SourceManifestEntry, _canonical_manifest_bytes, _manifest_body,
)
from vip_fvs.multi_source_index import _bind_completed_manifest


def make_context(tmp_path: Path):
    source = tmp_path / "synthetic.bin"
    source.write_bytes(b"synthetic source bytes")
    entry = SourceManifestEntry(
        revision_id="revision-1", content_id="content-1", source_path=source,
        source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(), selected_stream_index=0,
        selection_source="synthetic-test", inventory_digest="1" * 64,
        policy_decision_ref="synthetic-policy", custody_state="PRESERVED",
        occurrence_id="occurrence-1",
    )
    body = _manifest_body((entry,))
    manifest = MultiSourceManifest(
        (entry,), hashlib.sha256(_canonical_manifest_bytes(body)).hexdigest()
    )
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
    engine = PersistentLocalSemanticIndexEngine()
    space = SemanticSpace(model_identity="test", frozen_revision="r1", weights_sha256="2" * 64,
                          processor_digest="3" * 64, image_preprocessing_digest="4" * 64,
                          text_preprocessing_contract="test", embedding_dim=2, dtype="float32",
                          normalization="l2")
    context = SimpleNamespace(manifest=manifest, index_root=tmp_path / "index",
                              semantic_space=space, engine=engine, preview_cache_root=None)
    return context, entry


def test_library_browses_manifest_without_semantic_search_or_fake_candidates(tmp_path):
    context, entry = make_context(tmp_path)
    workspace = DesktopWorkspace(context, tmp_path / "collections.sqlite3")

    result = workspace.library()

    assert len(result["sources"]) == 1
    assert result["scope"] == {
        "basis": "CURRENT_MANIFEST",
        "known_entry_count": 1,
        "archive_coverage_state": "NOT_OBSERVED",
    }
    assert (result["total"], result["limit"], result["offset"]) == (1, 50, 0)
    assert result["sources"][0]["occurrence_id"] == entry.occurrence_id
    assert result["sources"][0]["index_evidence_state"] == "UNVERIFIED"
    assert result["sources"][0]["source_availability"] == "AVAILABLE"
    assert "candidates" not in result
    workspace.close()


def test_malformed_preview_catalog_does_not_hide_manifest_sources(tmp_path):
    context, _ = make_context(tmp_path)
    cache = tmp_path / "preview-cache"
    cache.mkdir()
    (cache / "catalog.json").write_text('{"entries":[{"bad":NaN}]}', encoding="utf-8")
    context.preview_cache_root = cache
    workspace = DesktopWorkspace(context, tmp_path / "collections.sqlite3")

    result = workspace.library()

    assert result["status"] == "OK"
    assert len(result["sources"]) == 1
    assert result["sources"][0]["preview_availability"] == "UNAVAILABLE"
    workspace.close()


def test_library_scope_counts_manifest_entries_independent_of_page_and_source_states(tmp_path):
    context, entry = make_context(tmp_path)
    second_source = tmp_path / "synthetic-2.bin"
    second_source.write_bytes(b"second synthetic source bytes")
    second_entry = SourceManifestEntry(
        revision_id="revision-2", content_id="content-2", source_path=second_source,
        source_sha256=hashlib.sha256(second_source.read_bytes()).hexdigest(), selected_stream_index=0,
        selection_source="synthetic-test", inventory_digest="5" * 64,
        policy_decision_ref="synthetic-policy", custody_state="PRESERVED",
        occurrence_id="occurrence-2",
    )
    entries = (entry, second_entry)
    body = _manifest_body(entries)
    context.manifest = MultiSourceManifest(
        entries, hashlib.sha256(_canonical_manifest_bytes(body)).hexdigest()
    )
    entry.source_path.write_bytes(b"changed after manifest creation")
    context.preview_cache_root = tmp_path / "missing-preview-cache"
    workspace = DesktopWorkspace(context, tmp_path / "collections.sqlite3")

    result = workspace.library(limit=1, offset=1)

    assert result["scope"] == {
        "basis": "CURRENT_MANIFEST",
        "known_entry_count": 2,
        "archive_coverage_state": "NOT_OBSERVED",
    }
    assert (result["total"], result["limit"], result["offset"]) == (2, 1, 1)
    assert [source["occurrence_id"] for source in result["sources"]] == ["occurrence-2"]
    assert result["sources"][0]["source_availability"] == "AVAILABLE"
    assert result["sources"][0]["preview_availability"] == "UNAVAILABLE"
    workspace.close()


def test_library_scope_reports_empty_manifest_without_claiming_archive_coverage(tmp_path):
    context, _ = make_context(tmp_path)
    context.manifest = SimpleNamespace(entries=())
    workspace = DesktopWorkspace(context, tmp_path / "collections.sqlite3")

    result = workspace.library(limit=10, offset=0)

    assert result["scope"] == {
        "basis": "CURRENT_MANIFEST",
        "known_entry_count": 0,
        "archive_coverage_state": "NOT_OBSERVED",
    }
    assert result["sources"] == []
    assert (result["total"], result["limit"], result["offset"]) == (0, 10, 0)
    workspace.close()


def test_index_state_requires_manifest_generation_binding(tmp_path):
    context, _ = make_context(tmp_path)
    spec = context.engine.build_generation_spec(context.semantic_space)
    _bind_completed_manifest(context.manifest, context.index_root, spec.generation_id, spec.space_id)
    workspace = DesktopWorkspace(context, tmp_path / "collections.sqlite3")

    result = workspace.index_manager()

    assert result["index_evidence_state"] == "BOUND"
    assert result["generation_id"] == spec.generation_id
    assert result["reconciliation_preview"] == [{"kind": "UNCHANGED"}]
    assert result["mutation_capability"] == "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"
    assert result["activation_state"] == "STATUS_ONLY"
    workspace.close()


def test_index_manager_reconcile_stays_unavailable_without_trusted_startup_authorization(tmp_path):
    context, _ = make_context(tmp_path)
    workspace = DesktopWorkspace(context, tmp_path / "collections.sqlite3")

    result = workspace.reconcile_index()

    assert result["status"] == "UNAVAILABLE"
    assert result["error_code"] == "SYNTHETIC_RECOVERY_UNAVAILABLE"
    assert not (context.index_root / "multi-source-recovery.json").exists()
    workspace.close()


def test_saved_identity_is_retained_when_current_source_revision_changes(tmp_path):
    context, entry = make_context(tmp_path)
    workspace = DesktopWorkspace(context, tmp_path / "collections.sqlite3")
    collection = workspace.collections.create("Saved")
    saved = workspace.collections.add_selection(collection.collection_id, {
        "occurrence_id": entry.occurrence_id, "revision_id": entry.revision_id,
        "source_sha256": entry.source_sha256, "stream_index": 0,
        "pts": 9001, "timebase_num": 1001, "timebase_den": 30000,
    })
    original = context.manifest
    context.manifest = SimpleNamespace(entries=(), manifest_digest="f" * 64)

    reopened = workspace.collection_detail(collection.collection_id)

    assert reopened["selections"][0]["current_identity_state"] == "CHANGED_OR_MISSING"
    assert reopened["selections"][0]["revision_id"] == saved.revision_id
    context.manifest = original
    workspace.close()
