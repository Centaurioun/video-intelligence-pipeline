"""Synthetic unit tests for v3 externalized records and SQLite history index."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sqlite3
from types import SimpleNamespace
import uuid

import numpy as np
import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs import _personal_publication_history as hist
from vip_fvs import _personal_publication_records as rec
from vip_fvs import personal_library_publication as pub
from vip_fvs._personal_library_streaming import (
    DEFAULT_MAX_MANIFEST_BYTES,
    DEFAULT_MAX_RECORD_BYTES,
)
from vip_fvs.personal_library_inventory import (
    InventoryEntry,
    InventoryIssue,
    InventoryRoot,
    InventorySnapshot,
    derive_source_revision_id,
)
from vip_fvs.personal_library_jobs import JobStore


_LIB_ID = "lib_" + "3" * 32


def _clear_cache() -> None:
    with pub._GENERATION_CACHE_LOCK:
        pub._GENERATION_CACHE.clear()


def _make_entries(library_id: str, count: int) -> tuple[InventoryEntry, ...]:
    ns = uuid.uuid5(uuid.NAMESPACE_URL, library_id)
    items: list[InventoryEntry] = []
    for idx in range(count):
        rel = f"clips/b_{idx // 1000:02d}/clip_{idx:05d}.mp4"
        occ_id = f"occ_{uuid.uuid5(ns, 'path:' + rel).hex}"
        sha = hashlib.sha256(f"v3-src-{idx}".encode("ascii")).hexdigest()
        cnt_id = f"cnt_{uuid.uuid5(ns, 'sha256:' + sha).hex}"
        rev_id = derive_source_revision_id(
            library_id, occ_id, sha, 2048, 1_700_000_000
        )
        items.append(
            InventoryEntry(
                relative_path=rel,
                occurrence_id=occ_id,
                content_id=cnt_id,
                source_revision_id=rev_id,
                size_bytes=2048,
                modified_ns=1_700_000_000,
                sha256=sha,
                relocation_candidate_for=None,
            )
        )
    return tuple(items)


def _make_issues(count: int) -> tuple[InventoryIssue, ...]:
    return tuple(
        InventoryIssue(
            path=f"notes/batch_{idx // 1000:02d}/note_{idx:05d}.txt",
            code="UNSUPPORTED_FORMAT",
        )
        for idx in range(count)
    )


def _write_rev_files(rev_root: Path, gen_id: str, rev_id: str) -> SimpleNamespace:
    rev_root.mkdir(parents=True, exist_ok=True)
    paths = SimpleNamespace(
        root=rev_root,
        manifest=rev_root / "manifest.json",
        database=rev_root / "index.sqlite",
        vectors=rev_root / "vectors.f32",
        finalization_intent=rev_root / "finalization-intent.json",
        seal_receipt=rev_root / "seal-receipt.json",
    )
    imm_sha = hashlib.sha256(f"{gen_id}:{rev_id}".encode("ascii")).hexdigest()
    paths.vectors.write_bytes(np.array([[0.6, 0.8]], dtype="<f4").tobytes())
    paths.database.write_bytes(b"SQLite-v3-synthetic")
    paths.manifest.write_bytes(
        canonical_bytes(
            {
                "schema_id": "vip07.video-manifest.v1",
                "immutable_manifest_sha256": imm_sha,
            }
        )
    )
    paths.finalization_intent.write_bytes(
        canonical_bytes(
            {
                "schema_id": "vip07.video-finalization-intent.v1",
                "immutable_manifest_sha256": imm_sha,
            }
        )
    )
    paths.seal_receipt.write_bytes(
        canonical_bytes(
            {
                "schema_id": "vip07.video-seal-receipt.v1",
                "generation_id": gen_id,
                "revision_id": rev_id,
                "qualification_mode": "SYNTHETIC",
            }
        )
    )
    return paths


def _build_identity(
    entries: tuple[InventoryEntry, ...],
    gen_id: str,
    rev_id: str,
) -> SimpleNamespace:
    declared = tuple(
        {
            "occurrence_id": entry.occurrence_id,
            "source_revision_id": entry.source_revision_id,
            "source_sha256": entry.sha256,
            "relative_path": entry.relative_path,
        }
        for entry in entries
    )
    bindings = tuple(
        {
            "occurrence_id": entry.occurrence_id,
            "source_revision_id": entry.source_revision_id,
        }
        for entry in entries
    )
    win_fp = hashlib.sha256(f"win-{gen_id}-{rev_id}".encode("ascii")).hexdigest()
    coverage = (
        {
            "window_fingerprint": win_fp,
            "expected_ordinal": 0,
            "stream_index": 0,
            "start_pts": 0,
            "end_pts_exclusive": 1000,
            "timebase_num": 1,
            "timebase_den": 30,
            "occurrence_bindings": bindings,
        },
    )
    imm_sha = hashlib.sha256(f"{gen_id}:{rev_id}".encode("ascii")).hexdigest()
    return SimpleNamespace(
        video_generation_id=gen_id,
        video_revision_id=rev_id,
        video_space_id="space-synthetic-v1",
        video_policy_id="policy-synthetic-v1",
        runtime_identity="runtime-synthetic-v1",
        immutable_manifest_sha256=imm_sha,
        declared_inventory=declared,
        expected_coverage=coverage,
        generation={"qualification_mode": "SYNTHETIC"},
    )


def _fake_refs(ident: SimpleNamespace) -> dict[str, str]:
    return {
        item["window_fingerprint"]: (
            f"{ident.immutable_manifest_sha256}:{idx}:{item['window_fingerprint']}"
        )
        for idx, item in enumerate(ident.expected_coverage)
    }


def _setup_fixture(
    tmp_path: Path,
    monkeypatch,
    entry_count: int,
    issue_count: int = 0,
) -> dict:
    src = tmp_path / "src"
    src.mkdir(exist_ok=True)
    root = InventoryRoot.create(src, _LIB_ID)
    snapshot = InventorySnapshot(
        _LIB_ID,
        _make_entries(_LIB_ID, entry_count),
        _make_issues(issue_count),
    )
    index = tmp_path / "index"
    index.mkdir(exist_ok=True)
    gen_id = hashlib.sha256(
        f"gen-{entry_count}-{issue_count}".encode("ascii")
    ).hexdigest()
    rev_id = str(uuid.uuid4())
    rev_dir = index / "video_generations" / gen_id / rev_id
    paths = _write_rev_files(rev_dir, gen_id, rev_id)
    identity = _build_identity(snapshot.entries, gen_id, rev_id)

    monkeypatch.setattr(pub, "video_revision_paths", lambda *_a: paths)
    monkeypatch.setattr(pub, "_identity_from_persisted", lambda *_a: identity)
    monkeypatch.setattr(pub, "_validate_seal_payload", lambda *_a: None)
    monkeypatch.setattr(pub, "_references", _fake_refs)
    monkeypatch.setattr(pub, "scan_inventory", lambda *_a, **_k: snapshot)

    jobs = JobStore(tmp_path / "jobs.sqlite3")
    win_fp = identity.expected_coverage[0]["window_fingerprint"]
    job = jobs.create_job(_LIB_ID, unit_ids=(win_fp,))
    jobs.transition(job.job_id, "RUNNING", execution_id="exec-v3")
    artifact_ref = f"{identity.immutable_manifest_sha256}:0:{win_fp}"
    jobs.checkpoint(job.job_id, win_fp, artifact_ref=artifact_ref)
    jobs.transition(job.job_id, "COMPLETE")
    return {
        "index": index,
        "root": root,
        "snapshot": snapshot,
        "jobs": jobs,
        "job_id": job.job_id,
        "identity": identity,
        "paths": paths,
    }


def _publish_fx(fx: dict):
    return pub.publish(
        fx["index"],
        fx["root"],
        fx["snapshot"],
        fx["jobs"],
        fx["job_id"],
        fx["identity"],
        expected_current=None,
    )


def _unlink_history(lib_dir: Path) -> None:
    for suffix in ("", "-wal", "-shm"):
        (lib_dir / f"history.sqlite3{suffix}").unlink(missing_ok=True)


def test_v3_large_archive_25000_videos_and_manifest_over_4mb(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _clear_cache()
    fx = _setup_fixture(tmp_path, monkeypatch, entry_count=25_000, issue_count=45_000)
    try:
        manifest = _publish_fx(fx)
        assert len(manifest.canonical_bytes) > DEFAULT_MAX_MANIFEST_BYTES
        v2_raw, _ = rec.serialize_v2_record(
            fx["snapshot"], manifest, fx["identity"], fx["job_id"]
        )
        assert len(v2_raw) > DEFAULT_MAX_RECORD_BYTES

        token = pub.current_record_token(fx["index"], _LIB_ID)
        assert token is not None
        lib_dir = fx["index"] / _LIB_ID
        record_path = lib_dir / token
        assert record_path.stat().st_size < 4096

        record = json.loads(record_path.read_bytes())
        assert record["schema_id"] == rec._PUBLICATION_RECORD_V3_SCHEMA
        assert (lib_dir / record["inventory_ref"]["relative_path"]).is_file()
        assert (lib_dir / record["manifest_ref"]["relative_path"]).is_file()

        _clear_cache()
        assert pub.reopen(fx["index"], _LIB_ID) == manifest
        loaded_manifest, loaded_ident, loaded_snap = (
            pub.completed_generation_with_inventory(fx["index"], _LIB_ID, fx["jobs"])
        )
        assert loaded_manifest == manifest
        assert loaded_ident.video_generation_id == fx["identity"].video_generation_id
        assert len(loaded_snap.entries) == 25_000
        assert pub.completed_generation(fx["index"], _LIB_ID, fx["jobs"])[0] == manifest
    finally:
        fx["jobs"].close()
        _clear_cache()


def _assert_tamper_fails_closed(
    index: Path,
    target: Path,
    expected_match: str,
) -> None:
    saved = target.read_bytes()
    try:
        target.write_bytes(saved + b" ")
        with pytest.raises(ValueError, match=expected_match):
            pub.reopen(index, _LIB_ID)
        _clear_cache()
        with pytest.raises(ValueError, match=expected_match):
            pub.reopen(index, _LIB_ID)
    finally:
        target.write_bytes(saved)


def test_v3_sidecar_and_record_tamper_fails_closed(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _clear_cache()
    fx = _setup_fixture(tmp_path, monkeypatch, entry_count=4)
    try:
        manifest = _publish_fx(fx)
        token = pub.current_record_token(fx["index"], _LIB_ID)
        assert token is not None
        lib_dir = fx["index"] / _LIB_ID
        record = json.loads((lib_dir / token).read_bytes())
        inv_path = lib_dir / record["inventory_ref"]["relative_path"]
        man_path = lib_dir / record["manifest_ref"]["relative_path"]

        assert pub.reopen(fx["index"], _LIB_ID) == manifest
        _assert_tamper_fails_closed(fx["index"], inv_path, "GENERATION_DIGEST_MISMATCH")
        assert pub.reopen(fx["index"], _LIB_ID) == manifest
        _assert_tamper_fails_closed(fx["index"], man_path, "GENERATION_DIGEST_MISMATCH")
        assert pub.reopen(fx["index"], _LIB_ID) == manifest
        _assert_tamper_fails_closed(
            fx["index"], lib_dir / token, "GENERATION_DIGEST_MISMATCH"
        )

        bad_ref = dict(record["manifest_ref"], sha256="a" * 64)
        bad_raw = canonical_bytes(dict(record, manifest_ref=bad_ref))
        bad_tok = hashlib.sha256(bad_raw).hexdigest()
        (lib_dir / bad_tok).write_bytes(bad_raw)
        with pytest.raises(ValueError, match="GENERATION_MISMATCH"):
            pub.reopen(fx["index"], _LIB_ID, bad_tok)
    finally:
        fx["jobs"].close()
        _clear_cache()


def _assert_symlink_refused(target: Path, backup: Path, check_fn) -> None:
    saved = target.read_bytes()
    backup.write_bytes(saved)
    target.unlink()
    target.symlink_to(backup)
    try:
        _clear_cache()
        with pytest.raises(ValueError, match="PUBLICATION_LINK"):
            check_fn()
    finally:
        target.unlink()
        target.write_bytes(saved)


def _assert_hardlink_refused(target: Path, link_path: Path, check_fn) -> None:
    os.link(target, link_path)
    try:
        _clear_cache()
        with pytest.raises(ValueError, match="PUBLICATION_METADATA"):
            check_fn()
    finally:
        link_path.unlink()


def test_v3_sidecar_and_history_index_symlink_and_hardlink_refusal(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _clear_cache()
    fx = _setup_fixture(tmp_path, monkeypatch, entry_count=2)
    try:
        manifest = _publish_fx(fx)
        token = pub.current_record_token(fx["index"], _LIB_ID)
        assert token is not None
        lib_dir = fx["index"] / _LIB_ID
        record = json.loads((lib_dir / token).read_bytes())
        inv_path = lib_dir / record["inventory_ref"]["relative_path"]
        man_path = lib_dir / record["manifest_ref"]["relative_path"]
        hist_path = lib_dir / hist.HISTORY_DB_FILENAME

        def reopen_fn():
            return pub.reopen(fx["index"], _LIB_ID)

        def lookup_fn():
            return pub.reopen_by_manifest(fx["index"], _LIB_ID, manifest.sha256)

        _assert_symlink_refused(inv_path, tmp_path / "inv_bak", reopen_fn)
        _assert_symlink_refused(man_path, tmp_path / "man_bak", reopen_fn)
        _assert_hardlink_refused(inv_path, tmp_path / "inv_hl", reopen_fn)
        _assert_hardlink_refused(man_path, tmp_path / "man_hl", reopen_fn)
        _assert_symlink_refused(hist_path, tmp_path / "hist_bak", lookup_fn)
        _assert_hardlink_refused(hist_path, tmp_path / "hist_hl", lookup_fn)
    finally:
        fx["jobs"].close()
        _clear_cache()


def _seed_300_history_records(lib_dir: Path, base_record: dict) -> list[str]:
    tokens: list[str] = []
    for idx in range(300):
        fake_man = hashlib.sha256(f"v3-hist-{idx}".encode("ascii")).hexdigest()
        man_ref = {
            "relative_path": f"manifest/{fake_man}.json",
            "sha256": fake_man,
            "byte_count": 64,
        }
        entry = dict(
            base_record,
            manifest_sha256=fake_man,
            manifest_ref=man_ref,
            job_id=f"job-h-{idx}",
        )
        raw = canonical_bytes(entry)
        tok = hashlib.sha256(raw).hexdigest()
        (lib_dir / tok).write_bytes(raw)
        hist.record_published_history(
            lib_dir, tok, fake_man, rec._PUBLICATION_RECORD_V3_SCHEMA
        )
        tokens.append(tok)
    return tokens


def test_history_index_300_records_o1_lookup_ambiguity_and_fallback(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _clear_cache()
    fx = _setup_fixture(tmp_path, monkeypatch, entry_count=2)
    try:
        manifest = _publish_fx(fx)
        token = pub.current_record_token(fx["index"], _LIB_ID)
        assert token is not None
        lib_dir = fx["index"] / _LIB_ID
        base_record = json.loads((lib_dir / token).read_bytes())

        conn = sqlite3.connect(str(lib_dir / hist.HISTORY_DB_FILENAME))
        try:
            mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
            assert mode.lower() == "wal"
        finally:
            conn.close()

        _seed_300_history_records(lib_dir, base_record)

        def fail_scan(*_a, **_k):
            pytest.fail("must not scan when history.sqlite3 exists")

        with monkeypatch.context() as m:
            m.setattr(pub, "ordered_manifest_candidates", fail_scan)
            found = pub.reopen_by_manifest(fx["index"], _LIB_ID, manifest.sha256)
            assert found == manifest

        dup_raw = canonical_bytes(dict(base_record, job_id="job-duplicate-v3"))
        dup_tok = hashlib.sha256(dup_raw).hexdigest()
        (lib_dir / dup_tok).write_bytes(dup_raw)
        hist.record_published_history(
            lib_dir, dup_tok, manifest.sha256, rec._PUBLICATION_RECORD_V3_SCHEMA
        )
        with pytest.raises(ValueError, match="GENERATION_AMBIGUOUS"):
            pub.reopen_by_manifest(fx["index"], _LIB_ID, manifest.sha256)

        (lib_dir / dup_tok).unlink()
        _unlink_history(lib_dir)
        with pytest.raises(ValueError, match="GENERATION_DIRECTORY_TOO_LARGE"):
            pub.reopen_by_manifest(fx["index"], _LIB_ID, manifest.sha256)
        reopened = pub.reopen_by_manifest(
            fx["index"], _LIB_ID, manifest.sha256, max_records=350
        )
        assert reopened == manifest
    finally:
        fx["jobs"].close()
        _clear_cache()


def test_v2_backward_compat_without_migration_and_v1_rejection(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _clear_cache()
    fx = _setup_fixture(tmp_path, monkeypatch, entry_count=3)
    try:
        manifest, _ = pub._generation(
            fx["index"],
            fx["snapshot"],
            fx["identity"].video_generation_id,
            fx["identity"].video_revision_id,
            fx["job_id"],
        )
        v2_raw, v2_token = rec.serialize_v2_record(
            fx["snapshot"], manifest, fx["identity"], fx["job_id"]
        )
        lib_dir = fx["index"] / _LIB_ID
        lib_dir.mkdir(mode=0o700, exist_ok=True)
        (lib_dir / v2_token).write_bytes(v2_raw)
        (lib_dir / "current").write_bytes(v2_token.encode("ascii"))

        assert pub.reopen(fx["index"], _LIB_ID) == manifest
        assert pub.reopen_by_manifest(fx["index"], _LIB_ID, manifest.sha256) == manifest
        loaded = pub.completed_generation_with_inventory(
            fx["index"], _LIB_ID, fx["jobs"]
        )
        assert loaded[0] == manifest

        v1_raw = canonical_bytes(
            {
                "inventory": {"library_id": _LIB_ID, "entries": [], "issues": []},
                "generation": fx["identity"].video_generation_id,
                "revision": fx["identity"].video_revision_id,
                "job_id": fx["job_id"],
                "manifest": json.loads(manifest.canonical_bytes),
            }
        )
        v1_tok = hashlib.sha256(v1_raw).hexdigest()
        (lib_dir / v1_tok).write_bytes(v1_raw)
        with pytest.raises(ValueError, match="GENERATION_RECORD_INCOMPATIBLE_V1"):
            pub.reopen(fx["index"], _LIB_ID, v1_tok)
        with pytest.raises(ValueError, match="GENERATION_RECORD_INCOMPATIBLE_V1"):
            pub.reopen_by_manifest(fx["index"], _LIB_ID, manifest.sha256)
    finally:
        fx["jobs"].close()
        _clear_cache()
