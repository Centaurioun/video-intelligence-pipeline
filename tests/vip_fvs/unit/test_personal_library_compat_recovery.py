from __future__ import annotations

from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace
import uuid

import numpy as np
import pytest

from gate0.canonical_json import canonical_bytes
from persistent_local_index.storage import WriterLock
from vip_fvs import personal_library_inventory as inv
from vip_fvs import personal_library_publication as pub
from vip_fvs.personal_library_inventory import (
    InventoryRoot,
    InventorySnapshot,
    SOURCE_REVISION_DERIVATION_ID,
    derive_source_revision_id,
    scan_inventory,
)
from vip_fvs.personal_library_jobs import JobError, JobStore


def _clear_pub_cache() -> None:
    with pub._GENERATION_CACHE_LOCK:
        pub._GENERATION_CACHE.clear()


def _make_generation_fixture(
    tmp_path: Path,
    *,
    library_id: str | None = None,
    suffix: str = "one",
    qualification_mode: str = "SYNTHETIC",
    qualification_suffix: str = "",
):
    lib_id = library_id or ("lib_" + "a" * 32)
    source_root = tmp_path / f"library_{suffix}"
    source_root.mkdir(exist_ok=True)
    clip = source_root / f"clip_{suffix}.mp4"
    clip.write_bytes(f"synthetic video payload {suffix}".encode("utf-8"))
    root = InventoryRoot.create(source_root, lib_id)
    inventory = scan_inventory(root)
    entry = inventory.entries[0]

    index = tmp_path / "index"
    index.mkdir(exist_ok=True)

    generation = hashlib.sha256(f"gen-{suffix}{qualification_suffix}".encode("utf-8")).hexdigest()
    revision = str(uuid.uuid4())
    rev_root = index / "video_generations" / generation / revision
    rev_root.mkdir(parents=True, exist_ok=True)

    paths = SimpleNamespace(
        root=rev_root,
        manifest=rev_root / "manifest.json",
        database=rev_root / "index.sqlite",
        vectors=rev_root / "vectors.f32",
        staging=rev_root / "staging",
        lock=rev_root.parent / f".{revision}.writer.lock",
        committed_mirror=rev_root / "committed-mirror.json",
        finalization_intent=rev_root / "finalization-intent.json",
        seal_receipt=rev_root / "seal-receipt.json",
        admission_receipt=rev_root / "admission-receipt.json",
    )

    window_fp = hashlib.sha256(f"win-{entry.source_revision_id}".encode("utf-8")).hexdigest()
    vec = np.array([[0.6, 0.8]], dtype="<f4")
    paths.vectors.write_bytes(vec.tobytes())
    paths.database.write_bytes(b"SQLite-synthetic-fixture")

    immutable_manifest_sha256 = hashlib.sha256(
        f"manifest-{generation}-{revision}-{entry.source_revision_id}".encode("utf-8")
    ).hexdigest()
    manifest_payload = {
        "schema_id": "vip07.video-manifest.v1",
        "video_generation_id": generation,
        "video_revision_id": revision,
        "immutable_manifest_sha256": immutable_manifest_sha256,
    }
    paths.manifest.write_bytes(canonical_bytes(manifest_payload))
    paths.finalization_intent.write_bytes(
        canonical_bytes(
            {
                "schema_id": "vip07.video-finalization-intent.v1",
                "video_generation_id": generation,
                "video_revision_id": revision,
                "immutable_manifest_sha256": immutable_manifest_sha256,
            }
        )
    )
    paths.seal_receipt.write_bytes(
        canonical_bytes(
            {
                "schema_id": "vip07.video-seal-receipt.v1",
                "generation_id": generation,
                "revision_id": revision,
                "coverage_state": "COMPLETE",
                "qualification_mode": qualification_mode,
            }
        )
    )

    declared_inventory = (
        {
            "occurrence_id": entry.occurrence_id,
            "source_revision_id": entry.source_revision_id,
            "source_sha256": entry.sha256,
            "relative_path": entry.relative_path,
        },
    )
    expected_coverage = (
        {
            "window_fingerprint": window_fp,
            "expected_ordinal": 0,
            "stream_index": 0,
            "start_pts": 0,
            "end_pts_exclusive": 1000,
            "timebase_num": 1,
            "timebase_den": 30,
            "occurrence_bindings": (
                {
                    "occurrence_id": entry.occurrence_id,
                    "source_revision_id": entry.source_revision_id,
                },
            ),
        },
    )
    identity = SimpleNamespace(
        video_generation_id=generation,
        video_revision_id=revision,
        video_space_id="space-synthetic-v1",
        video_policy_id="policy-synthetic-v1",
        runtime_identity="runtime-synthetic-v1",
        immutable_manifest_sha256=immutable_manifest_sha256,
        declared_inventory=declared_inventory,
        expected_coverage=expected_coverage,
        generation={"qualification_mode": qualification_mode},
    )

    jobs_db = tmp_path / "jobs.sqlite3"
    jobs = JobStore(jobs_db)
    job = jobs.create_job(lib_id, unit_ids=(window_fp,))
    jobs.transition(job.job_id, "RUNNING", execution_id="exec-" + suffix)
    ref = f"{immutable_manifest_sha256}:0:{window_fp}"
    jobs.checkpoint(job.job_id, window_fp, artifact_ref=ref)
    jobs.transition(job.job_id, "COMPLETE")

    return {
        "library_id": lib_id,
        "index": index,
        "root": root,
        "inventory": inventory,
        "jobs": jobs,
        "jobs_db": jobs_db,
        "job_id": job.job_id,
        "identity": identity,
        "paths": paths,
        "window_fp": window_fp,
    }


def _install_publication_stubs(monkeypatch, paths_by_key: dict[tuple[str, str], SimpleNamespace], identities_by_key: dict[tuple[str, str], SimpleNamespace]):
    def fake_video_revision_paths(index_root, gen_id, rev_id):
        return paths_by_key[(gen_id, rev_id)]

    def fake_identity_from_persisted(paths, gen_id, rev_id):
        return identities_by_key[(gen_id, rev_id)]

    def fake_validate_seal_payload(paths, identity, seal):
        if (seal.get("schema_id") != "vip07.video-seal-receipt.v1"
                or seal.get("generation_id") != identity.video_generation_id
                or seal.get("revision_id") != identity.video_revision_id):
            raise ValueError("VIDEO_SEAL_RECEIPT_INVALID")

    def fake_references(identity):
        return {
            item["window_fingerprint"]: f"{identity.immutable_manifest_sha256}:{ordinal}:{item['window_fingerprint']}"
            for ordinal, item in enumerate(identity.expected_coverage)
        }

    monkeypatch.setattr(pub, "video_revision_paths", fake_video_revision_paths)
    monkeypatch.setattr(pub, "_identity_from_persisted", fake_identity_from_persisted)
    monkeypatch.setattr(pub, "_validate_seal_payload", fake_validate_seal_payload)
    monkeypatch.setattr(pub, "_references", fake_references)


def test_v2_envelope_schema_current_token_and_reopen_domains(tmp_path, monkeypatch):
    _clear_pub_cache()
    fx = _make_generation_fixture(tmp_path)
    try:
        _install_publication_stubs(
            monkeypatch,
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["paths"]},
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["identity"]},
        )
        index = fx["index"]
        lib_id = fx["library_id"]
        assert pub.current_record_token(index, lib_id) is None

        manifest = pub.publish(
            index, fx["root"], fx["inventory"], fx["jobs"], fx["job_id"], fx["identity"], expected_current=None
        )
        token = pub.current_record_token(index, lib_id)
        assert token is not None and token != manifest.sha256

        current_bytes = (index / lib_id / "current").read_bytes()
        assert current_bytes == token.encode("ascii")
        assert len(current_bytes) == 64

        record_path = index / lib_id / token
        raw = record_path.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == token
        record = json.loads(raw)
        assert set(record) == {
            "schema_id",
            "source_revision_derivation_id",
            "manifest_sha256",
            "inventory_sha256",
            "generation",
            "revision",
            "job_id",
            "inventory_blob",
            "manifest_blob",
        }
        assert record["schema_id"] == "vip.personal-local.library-publication-record.v3"
        assert record["source_revision_derivation_id"] == SOURCE_REVISION_DERIVATION_ID
        assert record["manifest_sha256"] == manifest.sha256
        assert record["inventory_sha256"] == manifest.inventory_sha256
        assert record["manifest_blob"] == f"blobs/{manifest.sha256}"
        assert (index / lib_id / record["inventory_blob"]).is_file()
        assert (index / lib_id / record["manifest_blob"]).read_bytes() == manifest.canonical_bytes
        assert (index / lib_id / "by-manifest" / manifest.sha256).read_bytes() == token.encode("ascii")

        assert pub.reopen(index, lib_id) == manifest
        assert pub.reopen(index, lib_id, token) == manifest
        with pytest.raises(FileNotFoundError):
            pub.reopen(index, lib_id, manifest.sha256)
        assert pub.reopen_by_manifest(index, lib_id, manifest.sha256) == manifest
    finally:
        fx["jobs"].close()
        _clear_pub_cache()


def test_legacy_v1_record_refused_and_bytes_preserved(tmp_path, monkeypatch):
    _clear_pub_cache()
    fx = _make_generation_fixture(tmp_path)
    try:
        _install_publication_stubs(
            monkeypatch,
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["paths"]},
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["identity"]},
        )
        index = fx["index"]
        lib_id = fx["library_id"]
        manifest = pub.publish(
            index, fx["root"], fx["inventory"], fx["jobs"], fx["job_id"], fx["identity"], expected_current=None
        )
        v3_token = pub.current_record_token(index, lib_id)
        v3_record = json.loads((index / lib_id / v3_token).read_bytes())

        from dataclasses import asdict

        v1_raw = canonical_bytes(
            {
                "inventory": asdict(fx["inventory"]),
                "job_id": fx["job_id"],
                "generation": v3_record["generation"],
                "revision": v3_record["revision"],
                "manifest": json.loads(manifest.canonical_bytes),
            }
        )
        v1_token = hashlib.sha256(v1_raw).hexdigest()
        lib_dir = index / lib_id
        v1_path = lib_dir / v1_token
        v1_path.write_bytes(v1_raw)
        (lib_dir / "current").write_bytes(v1_token.encode("ascii"))
        # Remove V3 by-manifest index so legacy scan path is exercised for V1 refusal.
        (lib_dir / "by-manifest" / manifest.sha256).unlink()
        _clear_pub_cache()

        with pytest.raises(ValueError, match="GENERATION_RECORD_INCOMPATIBLE_V1"):
            pub.reopen(index, lib_id)
        with pytest.raises(ValueError, match="GENERATION_RECORD_INCOMPATIBLE_V1"):
            pub.reopen(index, lib_id, v1_token)
        assert v1_path.read_bytes() == v1_raw
        assert (lib_dir / "current").read_bytes() == v1_token.encode("ascii")

        # Non-matching v1 record sits at manifest.sha256? Construct v1 keyed at manifest.sha256.
        v1_at_manifest = lib_dir / manifest.sha256
        v1_at_manifest.write_bytes(v1_raw)
        with pytest.raises(ValueError, match="GENERATION_DIGEST_MISMATCH"):
            pub.reopen_by_manifest(index, lib_id, manifest.sha256)
        v1_at_manifest.unlink()

        # If v1 record is stored under its own sha256 and matches manifest, reopen_by_manifest refuses v1.
        with pytest.raises(ValueError, match="GENERATION_RECORD_INCOMPATIBLE_V1"):
            pub.reopen_by_manifest(index, lib_id, manifest.sha256)
        assert v1_path.read_bytes() == v1_raw
    finally:
        fx["jobs"].close()
        _clear_pub_cache()


def test_reopen_pre_parse_digest_check_and_schema_compat_failures(tmp_path, monkeypatch):
    _clear_pub_cache()
    fx = _make_generation_fixture(tmp_path)
    try:
        _install_publication_stubs(
            monkeypatch,
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["paths"]},
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["identity"]},
        )
        index = fx["index"]
        lib_id = fx["library_id"]
        pub.publish(
            index, fx["root"], fx["inventory"], fx["jobs"], fx["job_id"], fx["identity"], expected_current=None
        )
        token = pub.current_record_token(index, lib_id)
        lib_dir = index / lib_id
        record_path = lib_dir / token
        orig_raw = record_path.read_bytes()
        orig_record = json.loads(orig_raw)

        # 1. Tamper bytes -> sha256 mismatch BEFORE json.loads or cache insertion
        _clear_pub_cache()
        record_path.write_bytes(orig_raw + b" ")
        with monkeypatch.context() as m:
            m.setattr(pub.json, "loads", lambda *a, **k: pytest.fail("json.loads must not run on digest mismatch"))
            with pytest.raises(ValueError, match="GENERATION_DIGEST_MISMATCH"):
                pub.reopen(index, lib_id)
        assert (str(index.resolve()), lib_id, token) not in pub._GENERATION_CACHE

        # 2. Non-canonical JSON with matching hash
        non_canon = b"{\n  \"schema_id\": \"vip.personal-local.library-publication-record.v2\"}"
        non_canon_tok = hashlib.sha256(non_canon).hexdigest()
        (lib_dir / non_canon_tok).write_bytes(non_canon)
        with pytest.raises(ValueError, match="GENERATION_RECORD_INVALID"):
            pub.reopen(index, lib_id, non_canon_tok)

        # 3. Duplicate key JSON with matching hash
        dup_raw = b'{"schema_id":"a","schema_id":"b"}'
        dup_tok = hashlib.sha256(dup_raw).hexdigest()
        (lib_dir / dup_tok).write_bytes(dup_raw)
        with pytest.raises(ValueError, match="GENERATION_RECORD_INVALID"):
            pub.reopen(index, lib_id, dup_tok)

        # 4. Unsupported schema_id
        bad_schema = dict(orig_record, schema_id="vip.personal-local.library-publication-record.v99")
        bad_schema_raw = canonical_bytes(bad_schema)
        bad_schema_tok = hashlib.sha256(bad_schema_raw).hexdigest()
        (lib_dir / bad_schema_tok).write_bytes(bad_schema_raw)
        with pytest.raises(ValueError, match="GENERATION_SCHEMA_UNSUPPORTED"):
            pub.reopen(index, lib_id, bad_schema_tok)

        # 5. Unsupported source_revision_derivation_id
        bad_deriv = dict(orig_record, source_revision_derivation_id="vip.legacy.digest-only.v0")
        bad_deriv_raw = canonical_bytes(bad_deriv)
        bad_deriv_tok = hashlib.sha256(bad_deriv_raw).hexdigest()
        (lib_dir / bad_deriv_tok).write_bytes(bad_deriv_raw)
        with pytest.raises(ValueError, match="SOURCE_REVISION_DERIVATION_UNSUPPORTED"):
            pub.reopen(index, lib_id, bad_deriv_tok)

        # 6. Legacy digest-only source_revision_id inside V3 inventory sidecar blob
        orig_inv_obj = json.loads((lib_dir / orig_record["inventory_blob"]).read_bytes())
        bad_inv = json.loads(json.dumps(orig_inv_obj))
        ns = uuid.uuid5(uuid.NAMESPACE_URL, lib_id)
        e0 = bad_inv["entries"][0]
        e0["source_revision_id"] = "rev_" + uuid.uuid5(ns, f"{e0['sha256']}:{e0['size_bytes']}:{e0['modified_ns']}").hex
        bad_inv_raw = canonical_bytes(bad_inv)
        bad_inv_sha = hashlib.sha256(bad_inv_raw).hexdigest()
        (lib_dir / "blobs" / bad_inv_sha).write_bytes(bad_inv_raw)
        bad_rev_rec = dict(orig_record, inventory_blob=f"blobs/{bad_inv_sha}")
        bad_rev_raw = canonical_bytes(bad_rev_rec)
        bad_rev_tok = hashlib.sha256(bad_rev_raw).hexdigest()
        (lib_dir / bad_rev_tok).write_bytes(bad_rev_raw)
        with pytest.raises(ValueError, match="SOURCE_REVISION_DERIVATION_MISMATCH"):
            pub.reopen(index, lib_id, bad_rev_tok)

        # 7. Malformed entry (bool size_bytes) inside V3 inventory sidecar blob
        bad_entry_inv = json.loads(json.dumps(orig_inv_obj))
        bad_entry_inv["entries"][0]["size_bytes"] = True
        bad_entry_inv_raw = canonical_bytes(bad_entry_inv)
        bad_entry_inv_sha = hashlib.sha256(bad_entry_inv_raw).hexdigest()
        (lib_dir / "blobs" / bad_entry_inv_sha).write_bytes(bad_entry_inv_raw)
        bad_entry_rec = dict(orig_record, inventory_blob=f"blobs/{bad_entry_inv_sha}")
        bad_entry_raw = canonical_bytes(bad_entry_rec)
        bad_entry_tok = hashlib.sha256(bad_entry_raw).hexdigest()
        (lib_dir / bad_entry_tok).write_bytes(bad_entry_raw)
        with pytest.raises(ValueError, match="GENERATION_RECORD_INVALID"):
            pub.reopen(index, lib_id, bad_entry_tok)
    finally:
        fx["jobs"].close()
        _clear_pub_cache()


def test_reopen_by_manifest_bounds_siblings_and_ambiguity(tmp_path, monkeypatch):
    _clear_pub_cache()
    fx1 = _make_generation_fixture(tmp_path, suffix="a")
    fx2 = _make_generation_fixture(tmp_path, library_id=fx1["library_id"], suffix="b")
    try:
        _install_publication_stubs(
            monkeypatch,
            {
                (fx1["identity"].video_generation_id, fx1["identity"].video_revision_id): fx1["paths"],
                (fx2["identity"].video_generation_id, fx2["identity"].video_revision_id): fx2["paths"],
            },
            {
                (fx1["identity"].video_generation_id, fx1["identity"].video_revision_id): fx1["identity"],
                (fx2["identity"].video_generation_id, fx2["identity"].video_revision_id): fx2["identity"],
            },
        )
        index = fx1["index"]
        lib_id = fx1["library_id"]
        m1 = pub.publish(
            index, fx1["root"], fx1["inventory"], fx1["jobs"], fx1["job_id"], fx1["identity"], expected_current=None
        )
        tok1 = pub.current_record_token(index, lib_id)
        m2 = pub.publish(
            index, fx2["root"], fx2["inventory"], fx2["jobs"], fx2["job_id"], fx2["identity"], expected_current=tok1
        )
        assert pub.reopen_by_manifest(index, lib_id, m1.sha256) == m1
        assert pub.reopen_by_manifest(index, lib_id, m2.sha256) == m2

        with pytest.raises(ValueError, match="GENERATION_DIRECTORY_BOUND_INVALID"):
            pub.reopen_by_manifest(index, lib_id, m1.sha256, max_records=0)
        with pytest.raises(ValueError, match="GENERATION_DIRECTORY_BOUND_INVALID"):
            pub.reopen_by_manifest(index, lib_id, m1.sha256, max_records=True)
        with pytest.raises(ValueError, match="GENERATION_DIRECTORY_TOO_LARGE"):
            pub.reopen_by_manifest(index, lib_id, m1.sha256, max_records=1)
        with pytest.raises(FileNotFoundError):
            pub.reopen_by_manifest(index, lib_id, "f" * 64)

        lib_dir = index / lib_id
        # Valid non-matching v1 sibling does NOT block valid v2 lookup for m2
        v1_other = canonical_bytes(
            {
                "inventory": {"library_id": lib_id, "entries": [], "issues": []},
                "generation": "0" * 64,
                "revision": str(uuid.uuid4()),
                "job_id": "job-old",
                "manifest": {"other": 1},
            }
        )
        v1_other_path = lib_dir / hashlib.sha256(v1_other).hexdigest()
        v1_other_path.write_bytes(v1_other)
        assert pub.reopen_by_manifest(index, lib_id, m2.sha256) == m2
        v1_other_path.unlink()

        # Remove by-manifest index entries to verify bounded legacy scan fail-closed rules
        (lib_dir / "by-manifest" / m1.sha256).unlink()
        (lib_dir / "by-manifest" / m2.sha256).unlink()

        # Ambiguous envelopes sharing manifest_sha256
        rec1 = json.loads((lib_dir / tok1).read_bytes())
        rec_dup = dict(rec1, job_id="job_other")
        rec_dup_raw = canonical_bytes(rec_dup)
        rec_dup_path = lib_dir / hashlib.sha256(rec_dup_raw).hexdigest()
        rec_dup_path.write_bytes(rec_dup_raw)
        with pytest.raises(ValueError, match="GENERATION_AMBIGUOUS"):
            pub.reopen_by_manifest(index, lib_id, m1.sha256)
        rec_dup_path.unlink()

        # Corrupt sibling 64-hex entry fails closed (never silently skipped)
        corrupt_sibling = lib_dir / ("c" * 64)
        corrupt_sibling.write_bytes(b"corrupt")
        with pytest.raises(ValueError, match="GENERATION_DIGEST_MISMATCH"):
            pub.reopen_by_manifest(index, lib_id, m1.sha256)
        corrupt_sibling.unlink()

        # Symlink sibling 64-hex entry fails closed
        sym_sibling = lib_dir / ("d" * 64)
        sym_sibling.symlink_to(lib_dir / tok1)
        with pytest.raises(ValueError, match="PUBLICATION_LINK"):
            pub.reopen_by_manifest(index, lib_id, m1.sha256)
        sym_sibling.unlink()
    finally:
        fx1["jobs"].close()
        fx2["jobs"].close()
        _clear_pub_cache()


def test_boundary_4_orphan_record_preserved_on_switch_or_scan_interrupt(tmp_path, monkeypatch):
    _clear_pub_cache()
    fx1 = _make_generation_fixture(tmp_path, suffix="first")
    fx2 = _make_generation_fixture(tmp_path, library_id=fx1["library_id"], suffix="second")
    try:
        _install_publication_stubs(
            monkeypatch,
            {
                (fx1["identity"].video_generation_id, fx1["identity"].video_revision_id): fx1["paths"],
                (fx2["identity"].video_generation_id, fx2["identity"].video_revision_id): fx2["paths"],
            },
            {
                (fx1["identity"].video_generation_id, fx1["identity"].video_revision_id): fx1["identity"],
                (fx2["identity"].video_generation_id, fx2["identity"].video_revision_id): fx2["identity"],
            },
        )
        index = fx1["index"]
        lib_id = fx1["library_id"]
        lib_dir = index / lib_id

        # Interrupt before first switch -> orphan stays on disk, reopen raises FileNotFoundError
        with monkeypatch.context() as m:
            m.setattr(pub, "_switch", lambda *_a: (_ for _ in ()).throw(InterruptedError("switch crash")))
            with pytest.raises(InterruptedError):
                pub.publish(index, fx1["root"], fx1["inventory"], fx1["jobs"], fx1["job_id"], fx1["identity"], expected_current=None)
        orphans = [p for p in lib_dir.iterdir() if len(p.name) == 64]
        assert len(orphans) == 1
        orphan_bytes = orphans[0].read_bytes()
        with pytest.raises(FileNotFoundError):
            pub.reopen(index, lib_id)

        # Complete publish 1
        m1 = pub.publish(index, fx1["root"], fx1["inventory"], fx1["jobs"], fx1["job_id"], fx1["identity"], expected_current=None)
        tok1 = pub.current_record_token(index, lib_id)
        assert orphans[0].read_bytes() == orphan_bytes

        # Interrupt inside scan_inventory during publish 2 -> orphan 2 preserved, current stays m1
        with monkeypatch.context() as m:
            m.setattr(pub, "scan_inventory", lambda *_a, **_k: (_ for _ in ()).throw(InterruptedError("scan crash")))
            with pytest.raises(InterruptedError):
                pub.publish(index, fx2["root"], fx2["inventory"], fx2["jobs"], fx2["job_id"], fx2["identity"], expected_current=tok1)
        assert pub.current_record_token(index, lib_id) == tok1
        assert pub.reopen(index, lib_id) == m1
        all_records = [p for p in lib_dir.iterdir() if len(p.name) == 64]
        assert len(all_records) == 2
    finally:
        fx1["jobs"].close()
        fx2["jobs"].close()
        _clear_pub_cache()


def test_boundary_5_writer_lock_publication_guard_and_cas_conflict(tmp_path, monkeypatch):
    _clear_pub_cache()
    fx1 = _make_generation_fixture(tmp_path, suffix="c1")
    fx2 = _make_generation_fixture(tmp_path, library_id=fx1["library_id"], suffix="c2")
    jobs_other_conn = JobStore(fx1["jobs_db"])
    try:
        _install_publication_stubs(
            monkeypatch,
            {
                (fx1["identity"].video_generation_id, fx1["identity"].video_revision_id): fx1["paths"],
                (fx2["identity"].video_generation_id, fx2["identity"].video_revision_id): fx2["paths"],
            },
            {
                (fx1["identity"].video_generation_id, fx1["identity"].video_revision_id): fx1["identity"],
                (fx2["identity"].video_generation_id, fx2["identity"].video_revision_id): fx2["identity"],
            },
        )
        index = fx1["index"]
        lib_id = fx1["library_id"]
        m1 = pub.publish(index, fx1["root"], fx1["inventory"], fx1["jobs"], fx1["job_id"], fx1["identity"], expected_current=None)
        tok1 = pub.current_record_token(index, lib_id)

        # (a) Held WriterLock blocks concurrent publish without changing current
        with WriterLock(index / lib_id / ".publisher.lock"):
            with pytest.raises((OSError, RuntimeError)):
                pub.publish(index, fx2["root"], fx2["inventory"], fx2["jobs"], fx2["job_id"], fx2["identity"], expected_current=tok1)
        assert pub.current_record_token(index, lib_id) == tok1

        # (c) Competing publish advances current; stale expected_current fails with PUBLICATION_STALE
        m2 = pub.publish(index, fx2["root"], fx2["inventory"], fx2["jobs"], fx2["job_id"], fx2["identity"], expected_current=tok1)
        tok2 = pub.current_record_token(index, lib_id)
        assert tok2 != tok1
        with pytest.raises(ValueError, match="PUBLICATION_STALE"):
            pub.publish(index, fx1["root"], fx1["inventory"], fx1["jobs"], fx1["job_id"], fx1["identity"], expected_current=tok1)
        assert pub.current_record_token(index, lib_id) == tok2
        assert pub.reopen(index, lib_id) == m2
        assert (index / lib_id / tok1).exists()

        # (b) Unresolved job inserted on second JobStore connection observed inside publication_guard
        real_scan = pub.scan_inventory
        injected = {"done": False}

        def inject_unresolved_during_publish(root, previous=None):
            res = real_scan(root, previous=previous)
            if not injected["done"]:
                injected["done"] = True
                other = jobs_other_conn.create_job(lib_id, unit_ids=("u1",))
                jobs_other_conn.transition(other.job_id, "RUNNING", execution_id="exec-live")
                jobs_other_conn.transition(other.job_id, "INTERRUPTED_UNCERTAIN")
            return res

        with monkeypatch.context() as m:
            m.setattr(pub, "scan_inventory", inject_unresolved_during_publish)
            with pytest.raises(JobError, match="JOB_EXECUTION_UNRESOLVED"):
                pub.publish(index, fx1["root"], fx1["inventory"], fx1["jobs"], fx1["job_id"], fx1["identity"], expected_current=tok2)
        assert pub.current_record_token(index, lib_id) == tok2
    finally:
        jobs_other_conn.close()
        fx1["jobs"].close()
        fx2["jobs"].close()
        _clear_pub_cache()


def test_boundary_6_symlinks_hardlinks_and_corrupt_pointer_refusal(tmp_path, monkeypatch):
    _clear_pub_cache()
    fx = _make_generation_fixture(tmp_path)
    try:
        _install_publication_stubs(
            monkeypatch,
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["paths"]},
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["identity"]},
        )
        index = fx["index"]
        lib_id = fx["library_id"]
        pub.publish(index, fx["root"], fx["inventory"], fx["jobs"], fx["job_id"], fx["identity"], expected_current=None)
        token = pub.current_record_token(index, lib_id)
        lib_dir = index / lib_id
        current_path = lib_dir / "current"
        record_path = lib_dir / token

        # Corrupt / truncated / trailing-newline current -> GENERATION_DIGEST_INVALID (no directory synthesis)
        current_path.write_bytes(token[:10].encode("ascii"))
        _clear_pub_cache()
        with pytest.raises(ValueError, match="GENERATION_DIGEST_INVALID"):
            pub.reopen(index, lib_id)

        current_path.write_bytes((token + "\n").encode("ascii"))
        with pytest.raises(ValueError, match="GENERATION_DIGEST_INVALID"):
            pub.reopen(index, lib_id)

        current_path.write_bytes(b"\xff" * 64)
        with pytest.raises(ValueError, match="GENERATION_DIGEST_INVALID"):
            pub.reopen(index, lib_id)
        current_path.write_bytes(token.encode("ascii"))

        # Hardlinked record -> PUBLICATION_METADATA
        extra_link = tmp_path / "hardlink_record"
        os.link(record_path, extra_link)
        _clear_pub_cache()
        with pytest.raises(ValueError, match="PUBLICATION_METADATA"):
            pub.reopen(index, lib_id)
        extra_link.unlink()

        # Symlinked current (valid target & dangling) -> PUBLICATION_LINK
        saved_current = current_path.read_bytes()
        current_path.unlink()
        current_path.symlink_to(tmp_path / "missing_target")
        with pytest.raises(ValueError, match="PUBLICATION_LINK"):
            pub.current_record_token(index, lib_id)
        with pytest.raises(ValueError, match="PUBLICATION_LINK"):
            pub.reopen(index, lib_id)
        current_path.unlink()
        current_path.write_bytes(saved_current)

        # Symlinked record -> PUBLICATION_LINK
        saved_record = record_path.read_bytes()
        backup_record = tmp_path / "backup_record"
        backup_record.write_bytes(saved_record)
        record_path.unlink()
        record_path.symlink_to(backup_record)
        _clear_pub_cache()
        with pytest.raises(ValueError, match="PUBLICATION_LINK"):
            pub.reopen(index, lib_id)
        record_path.unlink()
        record_path.write_bytes(saved_record)

        # Symlinked artifact -> PUBLICATION_LINK
        vec_path = fx["paths"].vectors
        saved_vec = vec_path.read_bytes()
        backup_vec = tmp_path / "backup_vec"
        backup_vec.write_bytes(saved_vec)
        vec_path.unlink()
        vec_path.symlink_to(backup_vec)
        _clear_pub_cache()
        with pytest.raises(ValueError, match="PUBLICATION_LINK"):
            pub.reopen(index, lib_id)
        vec_path.unlink()
        vec_path.write_bytes(saved_vec)

        # Symlinked library dir & index dir -> PUBLICATION_LINK
        sym_index = tmp_path / "sym_index"
        sym_index.symlink_to(index)
        with pytest.raises(ValueError, match="PUBLICATION_LINK"):
            pub.current_record_token(sym_index, lib_id)
        with pytest.raises(ValueError, match="PUBLICATION_LINK"):
            pub.reopen(sym_index, lib_id)

        other_lib = "lib_" + "b" * 32
        (index / other_lib).symlink_to(lib_dir)
        with pytest.raises(ValueError, match="PUBLICATION_LINK"):
            pub.current_record_token(index, other_lib)
        with pytest.raises(ValueError, match="PUBLICATION_LINK"):
            pub.reopen(index, other_lib)
    finally:
        fx["jobs"].close()
        _clear_pub_cache()


def test_boundary_7_cold_warm_cache_parity_and_revalidation(tmp_path, monkeypatch):
    _clear_pub_cache()
    fx = _make_generation_fixture(tmp_path)
    try:
        _install_publication_stubs(
            monkeypatch,
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["paths"]},
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["identity"]},
        )
        index = fx["index"]
        lib_id = fx["library_id"]
        pub.publish(index, fx["root"], fx["inventory"], fx["jobs"], fx["job_id"], fx["identity"], expected_current=None)
        token = pub.current_record_token(index, lib_id)

        calls = 0
        real_derive = derive_source_revision_id

        def counted_derive(*args):
            nonlocal calls
            calls += 1
            return real_derive(*args)

        monkeypatch.setattr(pub, "derive_source_revision_id", counted_derive)
        _clear_pub_cache()

        cold = pub.reopen(index, lib_id)
        assert calls == 1
        warm = pub.reopen(index, lib_id)
        assert warm == cold
        assert calls == 2

        # Matrix caching under record_token + read-only flag + tamper detection
        class DummyClient:
            def embed_texts(self, texts, timeout=10):
                return [[0.6, 0.8]]

        res = pub.search(index, lib_id, fx["jobs"], DummyClient(), "ballet", top_k=1)
        assert res["generation"] == cold.sha256
        cache_entry = pub._GENERATION_CACHE[(str(index.resolve()), lib_id, token)]
        assert cache_entry["matrix"] is not None
        assert not cache_entry["matrix"].flags.writeable

        # Mutate vectors.f32 after warm cache admission -> identical fail-closed error as cold open
        saved_vec = fx["paths"].vectors.read_bytes()
        fx["paths"].vectors.write_bytes(b"\x00" * len(saved_vec))
        with pytest.raises(ValueError, match="VECTOR_CHANGED"):
            pub._matrix(index, cold, fx["identity"], record_token=token)
        with pytest.raises(ValueError) as warm_vec_exc:
            pub.reopen(index, lib_id)
        _clear_pub_cache()
        with pytest.raises(ValueError) as cold_vec_exc:
            pub.reopen(index, lib_id)
        assert str(warm_vec_exc.value) == str(cold_vec_exc.value)
        fx["paths"].vectors.write_bytes(saved_vec)

        # Warm admission followed by manifest.json mutation -> identical fail-closed error as cold open
        assert pub.reopen(index, lib_id) == cold
        saved_manifest = fx["paths"].manifest.read_bytes()
        fx["paths"].manifest.write_bytes(saved_manifest + b" ")
        with pytest.raises(ValueError) as warm_man_exc:
            pub.reopen(index, lib_id)
        _clear_pub_cache()
        with pytest.raises(ValueError) as cold_man_exc:
            pub.reopen(index, lib_id)
        assert str(warm_man_exc.value) == str(cold_man_exc.value)
        fx["paths"].manifest.write_bytes(saved_manifest)

        # Warm admission followed by record tamper -> identical fail-closed error as cold open
        assert pub.reopen(index, lib_id) == cold
        saved_record = (index / lib_id / token).read_bytes()
        (index / lib_id / token).write_bytes(saved_record + b" ")
        with pytest.raises(ValueError, match="GENERATION_DIGEST_MISMATCH") as warm_rec_exc:
            pub.reopen(index, lib_id)
        _clear_pub_cache()
        with pytest.raises(ValueError, match="GENERATION_DIGEST_MISMATCH") as cold_rec_exc:
            pub.reopen(index, lib_id)
        assert str(warm_rec_exc.value) == str(cold_rec_exc.value)
        (index / lib_id / token).write_bytes(saved_record)

        # Warm admission followed by current corruption -> identical fail-closed error as cold open
        assert pub.reopen(index, lib_id) == cold
        saved_cur = (index / lib_id / "current").read_bytes()
        (index / lib_id / "current").write_bytes(b"corrupt")
        with pytest.raises(ValueError, match="GENERATION_DIGEST_INVALID") as warm_cur_exc:
            pub.reopen(index, lib_id)
        _clear_pub_cache()
        with pytest.raises(ValueError, match="GENERATION_DIGEST_INVALID") as cold_cur_exc:
            pub.reopen(index, lib_id)
        assert str(warm_cur_exc.value) == str(cold_cur_exc.value)
        (index / lib_id / "current").write_bytes(saved_cur)
    finally:
        fx["jobs"].close()
        _clear_pub_cache()


def test_boundary_8_structural_reopen_no_source_scan_vs_publish_rescan_and_reuse_current(tmp_path, monkeypatch):
    _clear_pub_cache()
    fx = _make_generation_fixture(tmp_path)
    try:
        _install_publication_stubs(
            monkeypatch,
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["paths"]},
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["identity"]},
        )
        index = fx["index"]
        lib_id = fx["library_id"]
        manifest = pub.publish(
            index, fx["root"], fx["inventory"], fx["jobs"], fx["job_id"], fx["identity"], expected_current=None
        )
        token = pub.current_record_token(index, lib_id)

        # reuse_current works for SYNTHETIC without calling validate_identity
        pending = fx["jobs"].begin_preparation(lib_id)
        assert pub.reuse_current(index, fx["root"], fx["inventory"], fx["jobs"], pending) is True
        assert fx["jobs"].get(pending.job_id).state == "COMPLETE"

        # (a) Delete source media after publish -> structural reopen succeeds without touching source media
        (fx["root"].path / fx["inventory"].entries[0].relative_path).unlink()
        _clear_pub_cache()
        with monkeypatch.context() as m:
            m.setattr(pub, "scan_inventory", lambda *_a, **_k: pytest.fail("reopen must not scan source media"))
            assert pub.reopen(index, lib_id) == manifest

        # (b) Modified/missing source before publish -> publish refuses PUBLICATION_INVENTORY_CHANGED
        with pytest.raises(ValueError, match="PUBLICATION_INVENTORY_CHANGED"):
            pub.publish(
                index, fx["root"], fx["inventory"], fx["jobs"], fx["job_id"], fx["identity"], expected_current=token
            )
        assert pub.current_record_token(index, lib_id) == token
    finally:
        fx["jobs"].close()
        _clear_pub_cache()


def test_reuse_current_enforces_validate_identity_for_non_synthetic(tmp_path, monkeypatch):
    _clear_pub_cache()
    fx = _make_generation_fixture(tmp_path, qualification_mode="PERSONAL_LOCAL")
    try:
        _install_publication_stubs(
            monkeypatch,
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["paths"]},
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["identity"]},
        )
        import sys
        from types import ModuleType

        calls = {"validate": 0}
        fake_prod = ModuleType("vip_fvs.personal_production")

        def fake_validate_identity(identity):
            calls["validate"] += 1

        fake_prod.validate_identity = fake_validate_identity
        monkeypatch.setitem(sys.modules, "vip_fvs.personal_production", fake_prod)

        index = fx["index"]
        lib_id = fx["library_id"]
        pub.publish(
            index, fx["root"], fx["inventory"], fx["jobs"], fx["job_id"], fx["identity"], expected_current=None
        )
        assert calls["validate"] >= 1
        before = calls["validate"]
        pending = fx["jobs"].begin_preparation(lib_id)
        assert pub.reuse_current(index, fx["root"], fx["inventory"], fx["jobs"], pending) is True
        assert calls["validate"] > before
    finally:
        fx["jobs"].close()
        _clear_pub_cache()


def test_v2_backward_compatibility_reopen_and_upgrade_to_v3(tmp_path, monkeypatch):
    from dataclasses import asdict

    _clear_pub_cache()
    fx = _make_generation_fixture(tmp_path, suffix="v2compat")
    try:
        _install_publication_stubs(
            monkeypatch,
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["paths"]},
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["identity"]},
        )
        index = fx["index"]
        lib_id = fx["library_id"]
        identity = fx["identity"]
        manifest, _sealed = pub._generation(
            index, fx["inventory"], identity.video_generation_id, identity.video_revision_id, fx["job_id"]
        )
        lib_dir = index / lib_id
        lib_dir.mkdir(mode=0o700, exist_ok=True)
        v2_raw = canonical_bytes(
            {
                "schema_id": "vip.personal-local.library-publication-record.v2",
                "source_revision_derivation_id": SOURCE_REVISION_DERIVATION_ID,
                "manifest_sha256": manifest.sha256,
                "inventory": asdict(fx["inventory"]),
                "generation": identity.video_generation_id,
                "revision": identity.video_revision_id,
                "job_id": fx["job_id"],
                "manifest": json.loads(manifest.canonical_bytes),
            }
        )
        v2_token = hashlib.sha256(v2_raw).hexdigest()
        (lib_dir / v2_token).write_bytes(v2_raw)
        (lib_dir / "current").write_bytes(v2_token.encode("ascii"))

        assert pub.reopen(index, lib_id) == manifest
        assert pub.reopen(index, lib_id, v2_token) == manifest
        assert pub.reopen_by_manifest(index, lib_id, manifest.sha256) == manifest

        # Next publish upgrades seamlessly to V3
        manifest_v3 = pub.publish(
            index, fx["root"], fx["inventory"], fx["jobs"], fx["job_id"], identity, expected_current=v2_token
        )
        v3_token = pub.current_record_token(index, lib_id)
        assert v3_token is not None and v3_token != v2_token
        v3_record = json.loads((lib_dir / v3_token).read_bytes())
        assert v3_record["schema_id"] == "vip.personal-local.library-publication-record.v3"
        assert pub.reopen(index, lib_id) == manifest_v3
        assert pub.reopen_by_manifest(index, lib_id, manifest_v3.sha256) == manifest_v3
    finally:
        fx["jobs"].close()
        _clear_pub_cache()


def test_v3_sidecar_blob_and_manifest_index_tamper_and_symlink_rejection(tmp_path, monkeypatch):
    _clear_pub_cache()
    fx = _make_generation_fixture(tmp_path, suffix="v3tamper")
    try:
        _install_publication_stubs(
            monkeypatch,
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["paths"]},
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["identity"]},
        )
        index = fx["index"]
        lib_id = fx["library_id"]
        manifest = pub.publish(
            index, fx["root"], fx["inventory"], fx["jobs"], fx["job_id"], fx["identity"], expected_current=None
        )
        token = pub.current_record_token(index, lib_id)
        lib_dir = index / lib_id
        record = json.loads((lib_dir / token).read_bytes())
        inv_blob_path = lib_dir / record["inventory_blob"]
        saved_inv_blob = inv_blob_path.read_bytes()

        # Warm-cache admission followed by sidecar blob tamper fails closed BEFORE json.loads
        assert pub.reopen(index, lib_id) == manifest
        inv_blob_path.write_bytes(saved_inv_blob + b" ")
        with pytest.raises(ValueError, match="GENERATION_DIGEST_MISMATCH"):
            pub.reopen(index, lib_id)
        _clear_pub_cache()
        with pytest.raises(ValueError, match="GENERATION_DIGEST_MISMATCH"):
            pub.reopen(index, lib_id)
        inv_blob_path.write_bytes(saved_inv_blob)

        # Symlinked sidecar blob -> PUBLICATION_LINK
        backup_blob = tmp_path / "backup_inv_blob"
        backup_blob.write_bytes(saved_inv_blob)
        inv_blob_path.unlink()
        inv_blob_path.symlink_to(backup_blob)
        _clear_pub_cache()
        with pytest.raises(ValueError, match="PUBLICATION_LINK"):
            pub.reopen(index, lib_id)
        inv_blob_path.unlink()
        inv_blob_path.write_bytes(saved_inv_blob)

        # Symlinked by-manifest entry -> PUBLICATION_LINK
        idx_entry = lib_dir / "by-manifest" / manifest.sha256
        saved_idx = idx_entry.read_bytes()
        backup_idx = tmp_path / "backup_idx"
        backup_idx.write_bytes(saved_idx)
        idx_entry.unlink()
        idx_entry.symlink_to(backup_idx)
        with pytest.raises(ValueError, match="PUBLICATION_LINK"):
            pub.reopen_by_manifest(index, lib_id, manifest.sha256)
        idx_entry.unlink()
        idx_entry.write_bytes(saved_idx)

        # Corrupt by-manifest entry token -> GENERATION_DIGEST_INVALID
        idx_entry.write_bytes(b"not-a-digest")
        with pytest.raises(ValueError, match="GENERATION_DIGEST_INVALID"):
            pub.reopen_by_manifest(index, lib_id, manifest.sha256)
        idx_entry.write_bytes(saved_idx)
    finally:
        fx["jobs"].close()
        _clear_pub_cache()


def test_v3_publish_and_reopen_25000_entries_and_over_4mb_manifest(tmp_path, monkeypatch):
    _clear_pub_cache()
    fx = _make_generation_fixture(tmp_path, suffix="large25k")
    try:
        lib_id = fx["library_id"]
        ns = uuid.uuid5(uuid.NAMESPACE_URL, lib_id)
        entries = []
        declared_inventory = []
        occurrence_bindings = []
        base_sha = "a" * 64
        content_id = f"cnt_{uuid.uuid5(ns, 'sha256:' + base_sha).hex}"
        for i in range(25_000):
            rel = f"archive/year_{i // 5000:02d}/dir_{i // 100:04d}/clip_{i:06d}.mp4"
            occ_id = f"occ_{uuid.uuid5(ns, 'path:' + rel).hex}"
            rev_id = derive_source_revision_id(lib_id, occ_id, base_sha, 1024 + i, 1_700_000_000 + i)
            entries.append(
                inv.InventoryEntry(
                    relative_path=rel,
                    occurrence_id=occ_id,
                    content_id=content_id,
                    source_revision_id=rev_id,
                    size_bytes=1024 + i,
                    modified_ns=1_700_000_000 + i,
                    sha256=base_sha,
                    relocation_candidate_for=None,
                )
            )
            declared_inventory.append(
                {
                    "occurrence_id": occ_id,
                    "source_revision_id": rev_id,
                    "source_sha256": base_sha,
                    "relative_path": rel,
                }
            )
            occurrence_bindings.append({"occurrence_id": occ_id, "source_revision_id": rev_id})

        issues = tuple(
            inv.InventoryIssue(path=f"ignored/file_{i:06d}.txt", code="UNSUPPORTED_FORMAT_LONG_REASON_CODE")
            for i in range(35_000)
        )
        big_inventory = InventorySnapshot(lib_id, tuple(entries), issues)
        big_identity = SimpleNamespace(
            video_generation_id=fx["identity"].video_generation_id,
            video_revision_id=fx["identity"].video_revision_id,
            video_space_id=fx["identity"].video_space_id,
            video_policy_id=fx["identity"].video_policy_id,
            runtime_identity=fx["identity"].runtime_identity,
            immutable_manifest_sha256=fx["identity"].immutable_manifest_sha256,
            declared_inventory=tuple(declared_inventory),
            expected_coverage=(
                dict(fx["identity"].expected_coverage[0], occurrence_bindings=tuple(occurrence_bindings)),
            ),
            generation=fx["identity"].generation,
        )
        _install_publication_stubs(
            monkeypatch,
            {(big_identity.video_generation_id, big_identity.video_revision_id): fx["paths"]},
            {(big_identity.video_generation_id, big_identity.video_revision_id): big_identity},
        )
        monkeypatch.setattr(pub, "scan_inventory", lambda *_a, **_k: big_inventory)

        index = fx["index"]
        manifest = pub.publish(
            index, fx["root"], big_inventory, fx["jobs"], fx["job_id"], big_identity, expected_current=None
        )
        token = pub.current_record_token(index, lib_id)
        assert token is not None
        lib_dir = index / lib_id
        record_raw = (lib_dir / token).read_bytes()
        assert len(record_raw) < 2048
        record = json.loads(record_raw)
        assert record["schema_id"] == "vip.personal-local.library-publication-record.v3"
        assert (lib_dir / record["inventory_blob"]).stat().st_size > 10_000_000
        assert (lib_dir / record["manifest_blob"]).stat().st_size > 4_000_000
        assert len(manifest.canonical_bytes) > 4_000_000

        _clear_pub_cache()
        assert pub.reopen(index, lib_id) == manifest
        assert pub.reopen_by_manifest(index, lib_id, manifest.sha256) == manifest
    finally:
        fx["jobs"].close()
        _clear_pub_cache()


def test_streaming_sha256_and_readonly_mmap_over_1gb_vectors(tmp_path, monkeypatch):
    _clear_pub_cache()
    fx = _make_generation_fixture(tmp_path, suffix="over1gb")
    try:
        rows = 256
        cols = 976_564
        vec_size = rows * cols * 4
        assert vec_size > 1_000_000_000
        with open(fx["paths"].vectors, "wb") as f:
            f.truncate(vec_size)

        coverage = tuple(
            dict(
                fx["identity"].expected_coverage[0],
                window_fingerprint=hashlib.sha256(f"win-{i}".encode("utf-8")).hexdigest(),
                expected_ordinal=i,
            )
            for i in range(rows)
        )
        big_vec_identity = SimpleNamespace(
            video_generation_id=fx["identity"].video_generation_id,
            video_revision_id=fx["identity"].video_revision_id,
            video_space_id=fx["identity"].video_space_id,
            video_policy_id=fx["identity"].video_policy_id,
            runtime_identity=fx["identity"].runtime_identity,
            immutable_manifest_sha256=fx["identity"].immutable_manifest_sha256,
            declared_inventory=fx["identity"].declared_inventory,
            expected_coverage=coverage,
            generation=fx["identity"].generation,
        )
        _install_publication_stubs(
            monkeypatch,
            {(big_vec_identity.video_generation_id, big_vec_identity.video_revision_id): fx["paths"]},
            {(big_vec_identity.video_generation_id, big_vec_identity.video_revision_id): big_vec_identity},
        )
        manifest, _identity = pub._generation(
            fx["index"],
            fx["inventory"],
            big_vec_identity.video_generation_id,
            big_vec_identity.video_revision_id,
            fx["job_id"],
        )
        vec_artifact = next(a for a in manifest.artifacts if a.kind == "vectors")
        assert vec_artifact.byte_count == vec_size

        matrix = pub._matrix(fx["index"], manifest, big_vec_identity)
        assert isinstance(matrix, np.memmap)
        assert not matrix.flags.writeable
        assert matrix.shape == (rows, cols)
        assert matrix.dtype == np.dtype("<f4")
        assert float(matrix[0, 0]) == 0.0
    finally:
        fx["jobs"].close()
        _clear_pub_cache()


def test_reopen_by_manifest_o1_with_over_300_historical_records(tmp_path, monkeypatch):
    _clear_pub_cache()
    fx = _make_generation_fixture(tmp_path, suffix="many300")
    try:
        _install_publication_stubs(
            monkeypatch,
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["paths"]},
            {(fx["identity"].video_generation_id, fx["identity"].video_revision_id): fx["identity"]},
        )
        index = fx["index"]
        lib_id = fx["library_id"]
        manifest = pub.publish(
            index, fx["root"], fx["inventory"], fx["jobs"], fx["job_id"], fx["identity"], expected_current=None
        )
        lib_dir = index / lib_id
        for i in range(305):
            dummy_raw = canonical_bytes({"historical_stub": i})
            dummy_tok = hashlib.sha256(dummy_raw).hexdigest()
            (lib_dir / dummy_tok).write_bytes(dummy_raw)

        # O(1) index lookup succeeds without calling os.scandir when max_records is None
        with monkeypatch.context() as m:
            m.setattr(pub.os, "scandir", lambda *_a, **_k: pytest.fail("O(1) by-manifest lookup must not scan dir"))
            assert pub.reopen_by_manifest(index, lib_id, manifest.sha256) == manifest

        # Explicit max_records bound is still enforced
        with pytest.raises(ValueError, match="GENERATION_DIRECTORY_TOO_LARGE"):
            pub.reopen_by_manifest(index, lib_id, manifest.sha256, max_records=100)

        # Legacy V2 directory (>256 records, no by-manifest entry) still fails closed
        (lib_dir / "by-manifest" / manifest.sha256).unlink()
        with pytest.raises(ValueError, match="GENERATION_DIRECTORY_TOO_LARGE"):
            pub.reopen_by_manifest(index, lib_id, manifest.sha256)
    finally:
        fx["jobs"].close()
        _clear_pub_cache()
