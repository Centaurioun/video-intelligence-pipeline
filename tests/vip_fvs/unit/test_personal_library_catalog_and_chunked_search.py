"""Unit tests for SQLite publication catalog, streaming verification, and chunked search."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs import personal_library_publication as pub
from vip_fvs.personal_library_catalog import (
    CATALOG_FILENAME,
    build_inventory_dict,
    build_record_input,
    store_catalog_record,
)
from vip_fvs.personal_library_generation import validate_library_generation_manifest
from vip_fvs.personal_library_inventory import (
    InventoryEntry,
    InventoryIssue,
    InventoryRoot,
    InventorySnapshot,
    derive_source_revision_id,
    scan_inventory,
)
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_vectors import VectorReadSpec


def _clear_pub_cache() -> None:
    with pub._GENERATION_CACHE_LOCK:
        pub._GENERATION_CACHE.clear()


def _make_synthetic_entry(lib_id: str, idx: int) -> InventoryEntry:
    ns = uuid.uuid5(uuid.NAMESPACE_URL, lib_id)
    rel = f"dir_{idx // 500:03d}/clip_{idx:06d}.mp4"
    occ_id = f"occ_{uuid.uuid5(ns, 'path:' + rel).hex}"
    sha = hashlib.sha256(f"{lib_id}:{idx}".encode()).hexdigest()
    cnt_id = f"cnt_{uuid.uuid5(ns, 'sha256:' + sha).hex}"
    size_bytes = 1000 + idx
    modified_ns = 1_700_000_000_000_000_000 + idx
    rev_id = derive_source_revision_id(lib_id, occ_id, sha, size_bytes, modified_ns)
    return InventoryEntry(
        relative_path=rel,
        occurrence_id=occ_id,
        content_id=cnt_id,
        source_revision_id=rev_id,
        size_bytes=size_bytes,
        modified_ns=modified_ns,
        sha256=sha,
        relocation_candidate_for=None,
    )


def _write_revision_files(
    index: Path, generation: str, revision: str, vec_bytes: bytes
) -> SimpleNamespace:
    rev_root = index / "video_generations" / generation / revision
    rev_root.mkdir(parents=True, exist_ok=True)
    paths = SimpleNamespace(
        root=rev_root,
        manifest=rev_root / "manifest.json",
        database=rev_root / "index.sqlite",
        vectors=rev_root / "vectors.f32",
        finalization_intent=rev_root / "finalization-intent.json",
        seal_receipt=rev_root / "seal-receipt.json",
    )
    paths.vectors.write_bytes(vec_bytes)
    paths.database.write_bytes(b"SQLite-synthetic-fixture")
    imm = hashlib.sha256(f"imm-{generation}-{revision}".encode()).hexdigest()
    paths.manifest.write_bytes(canonical_bytes({
        "schema_id": "vip07.video-manifest.v1",
        "video_generation_id": generation,
        "video_revision_id": revision,
        "immutable_manifest_sha256": imm,
    }))
    paths.finalization_intent.write_bytes(canonical_bytes({
        "schema_id": "vip07.video-finalization-intent.v1",
        "video_generation_id": generation,
        "video_revision_id": revision,
        "immutable_manifest_sha256": imm,
    }))
    paths.seal_receipt.write_bytes(canonical_bytes({
        "schema_id": "vip07.video-seal-receipt.v1",
        "generation_id": generation,
        "revision_id": revision,
        "coverage_state": "COMPLETE",
        "qualification_mode": "SYNTHETIC",
    }))
    return paths


def _build_identity_for_snapshot(
    snapshot: InventorySnapshot, generation: str, revision: str
) -> SimpleNamespace:
    imm = hashlib.sha256(f"imm-{generation}-{revision}".encode()).hexdigest()
    declared = tuple(
        {
            "occurrence_id": e.occurrence_id,
            "source_revision_id": e.source_revision_id,
            "source_sha256": e.sha256,
            "relative_path": e.relative_path,
        }
        for e in snapshot.entries
    )
    bindings = tuple(
        {"occurrence_id": e.occurrence_id, "source_revision_id": e.source_revision_id}
        for e in snapshot.entries
    )
    win_fp = hashlib.sha256(f"win-{generation}-{revision}".encode()).hexdigest()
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
    return SimpleNamespace(
        video_generation_id=generation,
        video_revision_id=revision,
        video_space_id="space-synthetic-v1",
        video_policy_id="policy-synthetic-v1",
        runtime_identity="runtime-synthetic-v1",
        immutable_manifest_sha256=imm,
        declared_inventory=declared,
        expected_coverage=coverage,
        generation={"qualification_mode": "SYNTHETIC"},
    )


def _install_stubs(
    monkeypatch: pytest.MonkeyPatch,
    paths_by_key: dict[tuple[str, str], SimpleNamespace],
    identities_by_key: dict[tuple[str, str], SimpleNamespace],
) -> None:
    monkeypatch.setattr(pub, "video_revision_paths", lambda _i, g, r: paths_by_key[(g, r)])
    monkeypatch.setattr(pub, "_identity_from_persisted", lambda _p, g, r: identities_by_key[(g, r)])
    monkeypatch.setattr(pub, "_validate_seal_payload", lambda _p, _id, _s: None)
    monkeypatch.setattr(
        pub,
        "_references",
        lambda ident: {
            w["window_fingerprint"]: f"{ident.immutable_manifest_sha256}:{i}:{w['window_fingerprint']}"
            for i, w in enumerate(ident.expected_coverage)
        },
    )


def _complete_job(jobs: JobStore, lib_id: str, identity: SimpleNamespace) -> str:
    refs = {
        w["window_fingerprint"]: f"{identity.immutable_manifest_sha256}:{i}:{w['window_fingerprint']}"
        for i, w in enumerate(identity.expected_coverage)
    }
    job = jobs.create_job(lib_id, unit_ids=tuple(refs))
    jobs.transition(job.job_id, "RUNNING", execution_id=f"exec-{job.job_id}")
    for unit_id, ref in refs.items():
        jobs.checkpoint(job.job_id, unit_id, artifact_ref=ref)
    jobs.transition(job.job_id, "COMPLETE")
    return job.job_id


def _create_small_library(tmp_path: Path, suffix: str) -> dict[str, Any]:
    lib_id = "lib_" + hashlib.sha256(suffix.encode()).hexdigest()[:32]
    src_dir = tmp_path / f"src_{suffix}"
    src_dir.mkdir(exist_ok=True)
    (src_dir / f"clip_{suffix}.mp4").write_bytes(f"video-{suffix}".encode())
    root = InventoryRoot.create(src_dir, lib_id)
    snapshot = scan_inventory(root)
    index = tmp_path / f"index_{suffix}"
    index.mkdir(exist_ok=True)
    gen = hashlib.sha256(f"gen-{suffix}".encode()).hexdigest()
    rev = str(uuid.uuid4())
    vec = np.array([[0.6, 0.8]], dtype="<f4").tobytes()
    paths = _write_revision_files(index, gen, rev, vec)
    identity = _build_identity_for_snapshot(snapshot, gen, rev)
    jobs = JobStore(tmp_path / f"jobs_{suffix}.sqlite3")
    job_id = _complete_job(jobs, lib_id, identity)
    return {
        "library_id": lib_id,
        "root": root,
        "snapshot": snapshot,
        "index": index,
        "paths": paths,
        "identity": identity,
        "jobs": jobs,
        "job_id": job_id,
    }


def _reference_full_matrix_search(
    matrix: np.ndarray,
    query_vec: np.ndarray,
    identity: SimpleNamespace,
    top_k: int,
) -> list[dict[str, Any]]:
    lengths = np.linalg.norm(matrix.astype(np.float64), axis=1)
    scores = np.clip((matrix @ query_vec[0]) / (lengths * np.linalg.norm(query_vec)), -1.0, 1.0)
    inv_by_occ = {m["occurrence_id"]: m for m in identity.declared_inventory}
    hits: list[dict[str, Any]] = []
    for row, score in enumerate(scores):
        window = identity.expected_coverage[row]
        bindings = window["occurrence_bindings"]
        for binding in bindings:
            occ_id = binding["occurrence_id"]
            inv = inv_by_occ.get(occ_id, {})
            hits.append({
                "score": float(score),
                "generation_id": identity.video_generation_id,
                "revision_id": identity.video_revision_id,
                "video_space_id": identity.video_space_id,
                "window_fingerprint": window["window_fingerprint"],
                "expected_ordinal": window.get("expected_ordinal", row),
                "vector_row_id": row,
                "stream_index": window["stream_index"],
                "start_pts": window["start_pts"],
                "end_pts_exclusive": window["end_pts_exclusive"],
                "timebase_num": window["timebase_num"],
                "timebase_den": window["timebase_den"],
                "occurrence_id": occ_id,
                "source_revision_id": binding["source_revision_id"],
                "relative_path": inv.get("relative_path", ""),
                "source_sha256": inv.get("source_sha256", ""),
                "evidence_class": "MATCHED",
                "binding_eligible": len(bindings) == 1,
            })
    hits.sort(key=lambda h: (
        -h["score"],
        h["window_fingerprint"],
        h["occurrence_id"],
        h["source_revision_id"],
    ))
    return hits[:top_k]


def _build_tied_coverage(entry: InventoryEntry, num_rows: int) -> tuple[dict[str, Any], ...]:
    tied_rows = {2, 10, 19}
    items: list[dict[str, Any]] = []
    for i in range(num_rows):
        fp = f"wf-tie-{20 - i:02d}" if i in tied_rows else f"wf-{num_rows - i:03d}"
        items.append({
            "window_fingerprint": fp,
            "expected_ordinal": i,
            "stream_index": 0,
            "start_pts": i * 100,
            "end_pts_exclusive": (i + 1) * 100,
            "timebase_num": 1,
            "timebase_den": 30,
            "occurrence_bindings": (
                {"occurrence_id": entry.occurrence_id, "source_revision_id": entry.source_revision_id},
            ),
        })
    return tuple(items)


def _chunked_vector_spec(index: Path, manifest: Any, identity: Any) -> VectorReadSpec:
    art = next(a for a in manifest.artifacts if a.kind == "vectors")
    return VectorReadSpec(
        path=index.resolve() / art.relative_path,
        expected_sha256=art.sha256,
        num_rows=len(identity.expected_coverage),
        chunk_rows=5,
    )


def test_catalog_publish_and_reopen_large_inventory_and_over_4mb_manifest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_pub_cache()
    lib_id = "lib_" + "7" * 32
    src_dir = tmp_path / "large_src"
    src_dir.mkdir()
    root = InventoryRoot.create(src_dir, lib_id)
    entries = tuple(_make_synthetic_entry(lib_id, i) for i in range(25_200))
    reason = "UNSUPPORTED_CONTAINER_LARGE_SYNTHETIC_MANIFEST_EXCLUSION_CODE_V1"
    issues = tuple(
        InventoryIssue(path=f"excluded/dir_{i // 500:03d}/skip_{i:06d}.bin", code=reason)
        for i in range(28_000)
    )
    snapshot = InventorySnapshot(lib_id, entries, issues)
    index = tmp_path / "index"
    index.mkdir()
    gen = hashlib.sha256(b"gen-large").hexdigest()
    rev = str(uuid.uuid4())
    paths = _write_revision_files(index, gen, rev, np.array([[0.6, 0.8]], dtype="<f4").tobytes())
    identity = _build_identity_for_snapshot(snapshot, gen, rev)
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    try:
        job_id = _complete_job(jobs, lib_id, identity)
        _install_stubs(monkeypatch, {(gen, rev): paths}, {(gen, rev): identity})
        monkeypatch.setattr(pub, "scan_inventory", lambda _root, previous=None: snapshot)

        manifest = pub.publish(
            index, root, snapshot, jobs, job_id, identity, expected_current=None
        )
        assert len(manifest.canonical_bytes) > 4_000_000
        token = pub.current_record_token(index, lib_id)
        assert token is not None
        assert (index / lib_id / CATALOG_FILENAME).exists()
        assert not (index / lib_id / token).exists()

        _clear_pub_cache()
        assert pub.reopen(index, lib_id) == manifest
        assert pub.reopen(index, lib_id, token) == manifest
        assert pub.reopen_by_manifest(index, lib_id, manifest.sha256) == manifest

        with pytest.raises(ValueError, match="LIBRARY_GENERATION_MANIFEST_SIZE_INVALID"):
            validate_library_generation_manifest(
                manifest.canonical_bytes,
                expected_sha256=manifest.sha256,
                inventory=snapshot,
                max_bytes=4_000_000,
            )
    finally:
        jobs.close()
        _clear_pub_cache()


def test_chunked_search_parity_and_deterministic_tie_breaking(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_pub_cache()
    fx = _create_small_library(tmp_path, "tie_parity")
    try:
        num_rows = 24
        rng = np.random.default_rng(42)
        matrix = rng.standard_normal((num_rows, 8)).astype("<f4")
        tied_vec = np.array([1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], dtype="<f4")
        matrix[2] = tied_vec
        matrix[10] = tied_vec
        matrix[19] = tied_vec
        vec_bytes = matrix.tobytes()
        fx["paths"].vectors.write_bytes(vec_bytes)

        entry = fx["snapshot"].entries[0]
        identity = fx["identity"]
        identity.expected_coverage = _build_tied_coverage(entry, num_rows)
        jobs = JobStore(tmp_path / "jobs_tie.sqlite3")
        try:
            job_id = _complete_job(jobs, fx["library_id"], identity)
            key = (identity.video_generation_id, identity.video_revision_id)
            _install_stubs(monkeypatch, {key: fx["paths"]}, {key: identity})
            pub.publish(
                fx["index"], fx["root"], fx["snapshot"], jobs, job_id, identity, expected_current=None
            )
            query_vec = np.array([[1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]], dtype=np.float64)

            class _Client:
                def embed_texts(self, texts: list[str], timeout: int = 10) -> list[list[float]]:
                    return query_vec.tolist()

            monkeypatch.setattr("vip_fvs.personal_library_vectors.DEFAULT_VECTOR_CHUNK_ROWS", 5)
            monkeypatch.setattr(pub, "_vector_spec", _chunked_vector_spec)
            result = pub.search(fx["index"], fx["library_id"], jobs, _Client(), "tie query", top_k=7)
            expected = _reference_full_matrix_search(matrix, query_vec, identity, top_k=7)
            for rank, item in enumerate(expected, start=1):
                item["rank"] = rank
            assert result["hits"] == expected
        finally:
            jobs.close()
    finally:
        fx["jobs"].close()
        _clear_pub_cache()


def test_reopen_by_manifest_300_plus_catalog_generations_and_ambiguity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_pub_cache()
    fx = _create_small_library(tmp_path, "history300")
    try:
        key = (fx["identity"].video_generation_id, fx["identity"].video_revision_id)
        _install_stubs(monkeypatch, {key: fx["paths"]}, {key: fx["identity"]})
        base_manifest = pub.publish(
            fx["index"], fx["root"], fx["snapshot"], fx["jobs"], fx["job_id"], fx["identity"], expected_current=None
        )
        lib_dir = fx["index"] / fx["library_id"]
        base_dict = json.loads((lib_dir / pub.current_record_token(fx["index"], fx["library_id"])).read_bytes())

        manifest_shas: list[str] = []
        for idx in range(305):
            man_copy = json.loads(json.dumps(base_dict["manifest"]))
            man_copy["generation_id"] = f"{fx['identity'].video_generation_id}/{fx['identity'].video_revision_id}/h/{idx}"
            man_sha = hashlib.sha256(canonical_bytes(man_copy)).hexdigest()
            rec = dict(base_dict, manifest_sha256=man_sha, job_id=f"job-hist-{idx}", manifest=man_copy)
            store_catalog_record(lib_dir, build_record_input(rec))
            manifest_shas.append(man_sha)

        assert pub.reopen_by_manifest(fx["index"], fx["library_id"], base_manifest.sha256) == base_manifest

        dup_rec = dict(base_dict, job_id="job-duplicate-manifest")
        store_catalog_record(lib_dir, build_record_input(dup_rec))
        with pytest.raises(ValueError, match="GENERATION_AMBIGUOUS"):
            pub.reopen_by_manifest(fx["index"], fx["library_id"], base_manifest.sha256)
    finally:
        fx["jobs"].close()
        _clear_pub_cache()


def test_legacy_v2_fallback_and_tampered_sqlite_row_rejection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_pub_cache()
    fx = _create_small_library(tmp_path, "legacy_tamper")
    try:
        key = (fx["identity"].video_generation_id, fx["identity"].video_revision_id)
        _install_stubs(monkeypatch, {key: fx["paths"]}, {key: fx["identity"]})
        manifest = pub.publish(
            fx["index"], fx["root"], fx["snapshot"], fx["jobs"], fx["job_id"], fx["identity"], expected_current=None
        )
        token = pub.current_record_token(fx["index"], fx["library_id"])
        assert token is not None
        lib_dir = fx["index"] / fx["library_id"]
        db_path = lib_dir / CATALOG_FILENAME

        # Remove catalog files to simulate a legacy V2 flat-file-only library.
        for suffix in ("", "-wal", "-shm"):
            Path(str(db_path) + suffix).unlink(missing_ok=True)
        _clear_pub_cache()
        assert pub.reopen(fx["index"], fx["library_id"]) == manifest
        assert pub.reopen_by_manifest(fx["index"], fx["library_id"], manifest.sha256) == manifest

        # Re-publish into catalog, remove flat file so reads come exclusively from SQLite.
        pub.publish(
            fx["index"], fx["root"], fx["snapshot"], fx["jobs"], fx["job_id"], fx["identity"], expected_current=token
        )
        (lib_dir / token).unlink()
        _clear_pub_cache()
        assert pub.reopen(fx["index"], fx["library_id"]) == manifest

        # Tamper a SQLite row -> both warm-cached and cold reopen fail closed.
        conn = sqlite3.connect(db_path)
        try:
            conn.execute("UPDATE inventory_entries SET size_bytes = size_bytes + 1")
            conn.commit()
        finally:
            conn.close()
        with pytest.raises(ValueError, match="GENERATION_DIGEST_MISMATCH"):
            pub.reopen(fx["index"], fx["library_id"])
        _clear_pub_cache()
        with pytest.raises(ValueError, match="GENERATION_DIGEST_MISMATCH"):
            pub.reopen(fx["index"], fx["library_id"])
    finally:
        fx["jobs"].close()
        _clear_pub_cache()


def test_symlinked_catalog_and_v1_record_fail_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_pub_cache()
    fx = _create_small_library(tmp_path, "symlink_v1")
    try:
        key = (fx["identity"].video_generation_id, fx["identity"].video_revision_id)
        _install_stubs(monkeypatch, {key: fx["paths"]}, {key: fx["identity"]})
        manifest = pub.publish(
            fx["index"], fx["root"], fx["snapshot"], fx["jobs"], fx["job_id"], fx["identity"], expected_current=None
        )
        lib_dir = fx["index"] / fx["library_id"]
        db_path = lib_dir / CATALOG_FILENAME

        # Symlinked catalog path fails closed with PUBLICATION_LINK.
        backup_db = tmp_path / "backup_catalog.sqlite"
        backup_db.write_bytes(db_path.read_bytes())
        for suffix in ("", "-wal", "-shm"):
            Path(str(db_path) + suffix).unlink(missing_ok=True)
        db_path.symlink_to(backup_db)
        _clear_pub_cache()
        with pytest.raises(ValueError, match="PUBLICATION_LINK"):
            pub.reopen(fx["index"], fx["library_id"])
        db_path.unlink()

        # V1 record still rejected fail-closed.
        v1_raw = canonical_bytes({
            "inventory": build_inventory_dict(fx["snapshot"]),
            "generation": fx["identity"].video_generation_id,
            "revision": fx["identity"].video_revision_id,
            "job_id": fx["job_id"],
            "manifest": json.loads(manifest.canonical_bytes),
        })
        v1_token = hashlib.sha256(v1_raw).hexdigest()
        (lib_dir / v1_token).write_bytes(v1_raw)
        (lib_dir / "current").write_bytes(v1_token.encode("ascii"))
        _clear_pub_cache()
        with pytest.raises(ValueError, match="GENERATION_RECORD_INCOMPATIBLE_V1"):
            pub.reopen(fx["index"], fx["library_id"])
        with pytest.raises(ValueError, match="GENERATION_RECORD_INCOMPATIBLE_V1"):
            pub.reopen_by_manifest(fx["index"], fx["library_id"], manifest.sha256)
    finally:
        fx["jobs"].close()
        _clear_pub_cache()
