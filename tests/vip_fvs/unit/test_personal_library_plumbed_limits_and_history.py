"""Synthetic unit tests for plumbed serving limits and SQLite publication history."""
from __future__ import annotations

import hashlib
import json
import os
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest
from _personal_library_sidecar_fixtures import (
    LIB_ID,
    FakeSearchClient,
    clear_pub_cache,
    make_publication_fixture,
)

from gate0.canonical_json import canonical_bytes
from vip_fvs import personal_library_publication as pub
from vip_fvs._personal_delivery_collections import _generation_matches_hit
from vip_fvs._personal_library_history import HISTORY_DB_FILENAME, record_publication_history
from vip_fvs._personal_library_streaming import PublicationBounds
from vip_fvs.personal_frame_evidence import _load_verified_generation
from vip_fvs.personal_library_management import LibraryManagement


@pytest.mark.parametrize("bad_bound", [0, -1, True])
def test_plumbed_limit_rejects_invalid_bounds(
    tmp_path: Path,
    monkeypatch,
    bad_bound: object,
) -> None:
    fx = make_publication_fixture(tmp_path, monkeypatch, 3, tag=f"bad_{bad_bound}")
    try:
        pub.publish(
            fx.index, fx.root, fx.snapshot, fx.jobs, fx.job_id, fx.identity, expected_current=None
        )
        pending = fx.jobs.begin_preparation(LIB_ID)
        for kwargs in ({"max_record_bytes": bad_bound}, {"max_manifest_bytes": bad_bound}):
            with pytest.raises(ValueError, match="GENERATION_RECORD_BOUND_INVALID"):
                pub.completed_generation_with_inventory(fx.index, LIB_ID, fx.jobs, **kwargs)
            with pytest.raises(ValueError, match="GENERATION_RECORD_BOUND_INVALID"):
                pub.completed_generation(fx.index, LIB_ID, fx.jobs, **kwargs)
            with pytest.raises(ValueError, match="GENERATION_RECORD_BOUND_INVALID"):
                pub.search(fx.index, LIB_ID, fx.jobs, FakeSearchClient(), "q", top_k=1, **kwargs)
            with pytest.raises(ValueError, match="GENERATION_RECORD_BOUND_INVALID"):
                pub.reuse_current(fx.index, fx.root, fx.snapshot, fx.jobs, pending, **kwargs)
            with pytest.raises(ValueError, match="GENERATION_RECORD_BOUND_INVALID"):
                pub.plan_index_refresh(fx.index, fx.root, fx.snapshot, fx.jobs, pending, **kwargs)
    finally:
        fx.jobs.close()
        clear_pub_cache()


def test_plumbed_limit_enforces_record_and_manifest_caps(tmp_path: Path, monkeypatch) -> None:
    fx = make_publication_fixture(tmp_path, monkeypatch, 12, tag="enforce_caps")
    try:
        manifest = pub.publish(
            fx.index, fx.root, fx.snapshot, fx.jobs, fx.job_id, fx.identity, expected_current=None
        )
        token = pub.current_record_token(fx.index, LIB_ID)
        assert token is not None
        rec_size = (fx.index / LIB_ID / token).stat().st_size
        man_size = len(manifest.canonical_bytes)

        with pytest.raises(ValueError, match="PUBLICATION_METADATA"):
            pub.completed_generation_with_inventory(
                fx.index, LIB_ID, fx.jobs, max_record_bytes=rec_size - 1
            )
        with pytest.raises(ValueError, match="LIBRARY_GENERATION_MANIFEST_SIZE_INVALID"):
            pub.completed_generation(
                fx.index, LIB_ID, fx.jobs, max_record_bytes=rec_size, max_manifest_bytes=man_size - 1
            )
        with pytest.raises(ValueError, match="LIBRARY_GENERATION_MANIFEST_SIZE_INVALID"):
            pub.search(
                fx.index,
                LIB_ID,
                fx.jobs,
                FakeSearchClient(),
                "clip",
                top_k=1,
                max_record_bytes=rec_size,
                max_manifest_bytes=man_size - 1,
            )

        loaded, _ident, _snap = pub.completed_generation_with_inventory(
            fx.index, LIB_ID, fx.jobs, max_record_bytes=rec_size, max_manifest_bytes=man_size
        )
        assert loaded == manifest
        res = pub.search(
            fx.index,
            LIB_ID,
            fx.jobs,
            FakeSearchClient(),
            "clip",
            top_k=1,
            max_record_bytes=rec_size,
            max_manifest_bytes=man_size,
        )
        assert res["generation"] == manifest.sha256
    finally:
        fx.jobs.close()
        clear_pub_cache()


def test_plumbed_limit_threaded_through_callers(tmp_path: Path, monkeypatch) -> None:
    fx = make_publication_fixture(tmp_path, monkeypatch, 8, tag="caller_thread")
    try:
        manifest = pub.publish(
            fx.index, fx.root, fx.snapshot, fx.jobs, fx.job_id, fx.identity, expected_current=None
        )
        token = pub.current_record_token(fx.index, LIB_ID)
        assert token is not None
        rec_size = (fx.index / LIB_ID / token).stat().st_size

        registry = SimpleNamespace(libraries=lambda: ())
        tight_bounds = PublicationBounds(max_record_bytes=rec_size - 1)
        ok_bounds = PublicationBounds(max_record_bytes=rec_size)
        mgmt_tight = LibraryManagement(
            registry, fx.jobs, fx.index, (), client=FakeSearchClient(), publication_bounds=tight_bounds
        )
        mgmt_ok = LibraryManagement(
            registry, fx.jobs, fx.index, (), client=FakeSearchClient(), publication_bounds=ok_bounds
        )

        status_tight: dict[str, object] = {}
        mgmt_tight._describe_publication(LIB_ID, status_tight)
        assert status_tight["coverage"] == "INVALID"

        status_ok: dict[str, object] = {}
        mgmt_ok._describe_publication(LIB_ID, status_ok)
        assert status_ok["generation"] == manifest.sha256

        hit_key = SimpleNamespace(generation_id=manifest.sha256, snapshot_sha256=manifest.sha256)
        assert _generation_matches_hit(mgmt_tight, LIB_ID, hit_key) is False
        assert _generation_matches_hit(mgmt_ok, LIB_ID, hit_key) is True

        err_resp = _load_verified_generation(mgmt_tight, LIB_ID)
        assert isinstance(err_resp, dict) and err_resp["status"] == "ERROR"
        ok_resp = _load_verified_generation(mgmt_ok, LIB_ID)
        assert isinstance(ok_resp, tuple) and ok_resp[0] == manifest
    finally:
        fx.jobs.close()
        clear_pub_cache()


def _seed_indexed_history(lib_dir: Path, base_record: dict, count: int) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for idx in range(count):
        fake_manifest_sha = hashlib.sha256(f"indexed-hist-{idx}".encode("ascii")).hexdigest()
        rec = dict(base_record, manifest_sha256=fake_manifest_sha, job_id=f"job-idx-{idx}")
        raw = canonical_bytes(rec)
        tok = hashlib.sha256(raw).hexdigest()
        (lib_dir / tok).write_bytes(raw)
        record_publication_history(lib_dir, fake_manifest_sha, tok)
        pairs.append((fake_manifest_sha, tok))
    return pairs


def test_history_index_resolves_300_plus_records_and_fallback(tmp_path: Path, monkeypatch) -> None:
    fx = make_publication_fixture(tmp_path, monkeypatch, 2, tag="hist_300")
    try:
        manifest = pub.publish(
            fx.index, fx.root, fx.snapshot, fx.jobs, fx.job_id, fx.identity, expected_current=None
        )
        lib_dir = fx.index / LIB_ID
        token = pub.current_record_token(fx.index, LIB_ID)
        assert token is not None
        assert (lib_dir / HISTORY_DB_FILENAME).is_file()

        base_record = json.loads((lib_dir / token).read_bytes())
        _seed_indexed_history(lib_dir, base_record, 310)

        assert pub.reopen_by_manifest(fx.index, LIB_ID, manifest.sha256) == manifest

        (lib_dir / HISTORY_DB_FILENAME).unlink()
        with pytest.raises(ValueError, match="GENERATION_DIRECTORY_TOO_LARGE"):
            pub.reopen_by_manifest(fx.index, LIB_ID, manifest.sha256)
        assert pub.reopen_by_manifest(fx.index, LIB_ID, manifest.sha256, max_records=320) == manifest
    finally:
        fx.jobs.close()
        clear_pub_cache()


def test_history_index_preserves_ambiguity_and_v1_guards(
    tmp_path: Path,
    monkeypatch,
) -> None:
    fx = make_publication_fixture(tmp_path, monkeypatch, 2, tag="hist_ambig_v1")
    try:
        manifest = pub.publish(
            fx.index, fx.root, fx.snapshot, fx.jobs, fx.job_id, fx.identity, expected_current=None
        )
        lib_dir = fx.index / LIB_ID
        token = pub.current_record_token(fx.index, LIB_ID)
        assert token is not None
        base_record = json.loads((lib_dir / token).read_bytes())

        dup_raw = canonical_bytes(dict(base_record, job_id="job-dup"))
        dup_path = lib_dir / hashlib.sha256(dup_raw).hexdigest()
        dup_path.write_bytes(dup_raw)
        with pytest.raises(ValueError, match="GENERATION_AMBIGUOUS"):
            pub.reopen_by_manifest(fx.index, LIB_ID, manifest.sha256)
        dup_path.unlink()

        v1_raw = canonical_bytes(
            {
                "inventory": base_record["inventory"],
                "generation": base_record["generation"],
                "revision": str(uuid.uuid4()),
                "job_id": "job-v1",
                "manifest": base_record["manifest"],
            }
        )
        v1_path = lib_dir / hashlib.sha256(v1_raw).hexdigest()
        v1_path.write_bytes(v1_raw)
        with pytest.raises(ValueError, match="GENERATION_RECORD_INCOMPATIBLE_V1"):
            pub.reopen_by_manifest(fx.index, LIB_ID, manifest.sha256)
        v1_path.unlink()
    finally:
        fx.jobs.close()
        clear_pub_cache()


def test_history_index_rejects_tamper_symlink_and_hardlink(
    tmp_path: Path,
    monkeypatch,
) -> None:
    import sqlite3

    fx = make_publication_fixture(tmp_path, monkeypatch, 2, tag="hist_tamper")
    try:
        manifest = pub.publish(
            fx.index, fx.root, fx.snapshot, fx.jobs, fx.job_id, fx.identity, expected_current=None
        )
        lib_dir = fx.index / LIB_ID
        token = pub.current_record_token(fx.index, LIB_ID)
        assert token is not None
        db_path = lib_dir / HISTORY_DB_FILENAME

        bogus_manifest_sha = "b" * 64
        conn = sqlite3.connect(db_path)
        try:
            conn.execute(
                "UPDATE publication_history SET manifest_sha256 = ? WHERE record_sha256 = ?",
                (bogus_manifest_sha, token),
            )
            conn.commit()
        finally:
            conn.close()
        with pytest.raises(ValueError, match="GENERATION_DIGEST_MISMATCH"):
            pub.reopen_by_manifest(fx.index, LIB_ID, bogus_manifest_sha)

        decoy_db = tmp_path / "decoy_history.sqlite3"
        decoy_db.write_bytes(db_path.read_bytes())
        db_path.unlink()
        db_path.symlink_to(decoy_db)
        with pytest.raises(ValueError, match="PUBLICATION_LINK"):
            pub.reopen_by_manifest(fx.index, LIB_ID, manifest.sha256)

        db_path.unlink()
        db_path.write_bytes(decoy_db.read_bytes())
        os.link(db_path, tmp_path / "hardlink_history.sqlite3")
        with pytest.raises(ValueError, match="PUBLICATION_METADATA"):
            pub.reopen_by_manifest(fx.index, LIB_ID, manifest.sha256)
    finally:
        fx.jobs.close()
        clear_pub_cache()
