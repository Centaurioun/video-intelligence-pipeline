"""Synthetic unit tests for streaming JSONL sidecars and tamper resistance."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import pytest
from _personal_library_sidecar_fixtures import (
    LIB_ID,
    FakeSearchClient,
    build_entries,
    clear_pub_cache,
    make_publication_fixture,
)

from gate0.canonical_json import canonical_bytes
from vip_fvs import personal_library_publication as pub
from vip_fvs._personal_library_manifest_validation import parse_manifest_envelope
from vip_fvs._personal_library_streaming import DEFAULT_MAX_RECORD_BYTES
from vip_fvs.personal_library_generation import inventory_snapshot_sha256
from vip_fvs.personal_library_inventory import InventoryIssue, InventorySnapshot


def test_sidecar_small_library_stays_inline_v2(tmp_path: Path, monkeypatch) -> None:
    fx = make_publication_fixture(tmp_path, monkeypatch, 500, tag="small_inline")
    try:
        manifest = pub.publish(
            fx.index,
            fx.root,
            fx.snapshot,
            fx.jobs,
            fx.job_id,
            fx.identity,
            expected_current=None,
            allow_sidecars=True,
        )
        lib_dir = fx.index / LIB_ID
        token = pub.current_record_token(fx.index, LIB_ID)
        assert token is not None
        assert not (lib_dir / "inventory").exists()
        assert not (lib_dir / "manifest").exists()
        raw = (lib_dir / token).read_bytes()
        assert len(raw) < DEFAULT_MAX_RECORD_BYTES
        record = json.loads(raw)
        assert "entries" in record["inventory"]
        assert "included_occurrence_ids" in record["manifest"]
        loaded_manifest, _ident, loaded_snap = pub.completed_generation_with_inventory(
            fx.index, LIB_ID, fx.jobs
        )
        assert loaded_manifest == manifest
        assert loaded_snap == fx.snapshot
    finally:
        fx.jobs.close()
        clear_pub_cache()


def test_sidecar_large_library_25000_spills_and_serves(tmp_path: Path, monkeypatch) -> None:
    fx = make_publication_fixture(tmp_path, monkeypatch, 25_000, tag="large_25k")
    try:
        manifest = pub.publish(
            fx.index,
            fx.root,
            fx.snapshot,
            fx.jobs,
            fx.job_id,
            fx.identity,
            expected_current=None,
            allow_sidecars=True,
        )
        lib_dir = fx.index / LIB_ID
        token = pub.current_record_token(fx.index, LIB_ID)
        assert token is not None
        header_bytes = (lib_dir / token).read_bytes()
        assert len(header_bytes) < DEFAULT_MAX_RECORD_BYTES
        header = json.loads(header_bytes)
        inv_ref = header["inventory"]["entries_sidecar"]
        man_ref = header["manifest"]["occurrences_sidecar"]
        assert inv_ref["line_count"] == 25_000
        assert man_ref["line_count"] == 25_000
        assert (lib_dir / inv_ref["relative_path"]).is_file()
        assert (lib_dir / man_ref["relative_path"]).is_file()

        clear_pub_cache()
        loaded_manifest, _ident, loaded_snap = pub.completed_generation_with_inventory(
            fx.index, LIB_ID, fx.jobs
        )
        assert loaded_manifest.sha256 == manifest.sha256
        assert len(loaded_snap.entries) == 25_000

        result = pub.search(
            fx.index, LIB_ID, fx.jobs, FakeSearchClient(), "synthetic moment", top_k=5
        )
        assert result["generation"] == manifest.sha256
        assert len(result["hits"]) == 5

        pending = fx.jobs.begin_preparation(LIB_ID)
        assert pub.reuse_current(fx.index, fx.root, fx.snapshot, fx.jobs, pending) is True
    finally:
        fx.jobs.close()
        clear_pub_cache()


def test_sidecar_canonical_digest_parity_for_inventory_and_manifest() -> None:
    entries = build_entries(LIB_ID, 25)
    issues = (InventoryIssue(path="bad/clip.mp4", code="UNSUPPORTED_MEDIA"),)
    snapshot = InventorySnapshot(LIB_ID, entries, issues)
    sorted_entries = sorted(
        [
            {
                "relative_path": e.relative_path,
                "occurrence_id": e.occurrence_id,
                "content_id": e.content_id,
                "source_revision_id": e.source_revision_id,
                "size_bytes": e.size_bytes,
                "modified_ns": e.modified_ns,
                "sha256": e.sha256,
                "relocation_candidate_for": e.relocation_candidate_for,
            }
            for e in entries
        ],
        key=lambda item: (item["relative_path"].casefold(), item["relative_path"]),
    )
    expected_inv_raw = canonical_bytes(
        {
            "schema_id": "vip.personal-local.inventory-snapshot.v1",
            "library_id": LIB_ID,
            "entries": sorted_entries,
            "issues": [{"path": "bad/clip.mp4", "code": "UNSUPPORTED_MEDIA"}],
        }
    )
    inv_sha = inventory_snapshot_sha256(snapshot)
    assert inv_sha == hashlib.sha256(expected_inv_raw).hexdigest()

    manifest_dict = {
        "schema_id": "vip.personal-local.library-generation-manifest.v1",
        "generation_id": "gen-parity",
        "library_id": LIB_ID,
        "inventory_id": LIB_ID,
        "inventory_revision_id": inv_sha,
        "inventory_sha256": inv_sha,
        "inventory_state": "VERIFIED",
        "coverage_state": "COMPLETE",
        "included_occurrence_ids": [e.occurrence_id for e in entries],
        "excluded_occurrences": [],
        "artifacts": [
            {
                "artifact_id": "vectors",
                "kind": "vectors",
                "relative_path": "vectors.f32",
                "sha256": "0" * 64,
                "byte_count": 16,
            }
        ],
    }
    manifest_raw = canonical_bytes(manifest_dict)
    manifest_sha = hashlib.sha256(manifest_raw).hexdigest()
    parsed_inline, actual_inline = parse_manifest_envelope(manifest_raw, manifest_sha, len(manifest_raw))
    parsed_stream, actual_stream = parse_manifest_envelope(manifest_dict, manifest_sha, len(manifest_raw))
    assert actual_inline == actual_stream == manifest_sha
    assert parsed_inline == parsed_stream


def _tamper_sidecar(sidecar_path: Path, tmp_path: Path, mode: str) -> str:
    if mode == "alter":
        raw = bytearray(sidecar_path.read_bytes())
        raw[-2] = ord("X") if raw[-2] != ord("X") else ord("Y")
        sidecar_path.write_bytes(bytes(raw))
        return "GENERATION_DIGEST_MISMATCH"
    if mode == "truncate":
        raw = sidecar_path.read_bytes()
        sidecar_path.write_bytes(raw[:-5])
        return "GENERATION_DIGEST_MISMATCH"
    if mode == "symlink":
        decoy = tmp_path / f"decoy_{sidecar_path.name}"
        decoy.write_bytes(sidecar_path.read_bytes())
        sidecar_path.unlink()
        sidecar_path.symlink_to(decoy)
        return "PUBLICATION_LINK"
    link_copy = tmp_path / f"hardlink_{sidecar_path.name}"
    os.link(sidecar_path, link_copy)
    return "PUBLICATION_METADATA"


@pytest.mark.parametrize("target_kind", ["inventory", "manifest"])
@pytest.mark.parametrize("tamper_mode", ["alter", "truncate", "symlink", "hardlink"])
def test_sidecar_tamper_fails_closed(
    tmp_path: Path,
    monkeypatch,
    target_kind: str,
    tamper_mode: str,
) -> None:
    fx = make_publication_fixture(tmp_path, monkeypatch, 10, tag=f"t_{target_kind}_{tamper_mode}")
    try:
        pub.publish(
            fx.index,
            fx.root,
            fx.snapshot,
            fx.jobs,
            fx.job_id,
            fx.identity,
            expected_current=None,
            max_record_bytes=4096,
            allow_sidecars=True,
        )
        lib_dir = fx.index / LIB_ID
        token = pub.current_record_token(fx.index, LIB_ID)
        assert token is not None
        header = json.loads((lib_dir / token).read_bytes())
        ref = (
            header["inventory"]["entries_sidecar"]
            if target_kind == "inventory"
            else header["manifest"]["occurrences_sidecar"]
        )
        sidecar_path = lib_dir / ref["relative_path"]
        assert sidecar_path.is_file()

        expected_code = _tamper_sidecar(sidecar_path, tmp_path, tamper_mode)
        with pytest.raises(ValueError, match=expected_code):
            pub.completed_generation_with_inventory(fx.index, LIB_ID, fx.jobs, max_record_bytes=4096)
        clear_pub_cache()
        with pytest.raises(ValueError, match=expected_code):
            pub.reopen(fx.index, LIB_ID, max_record_bytes=4096)
    finally:
        fx.jobs.close()
        clear_pub_cache()
