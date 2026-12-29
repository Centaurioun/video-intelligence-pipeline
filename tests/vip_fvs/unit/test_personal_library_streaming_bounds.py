"""Synthetic unit tests for streaming artifact verification and bounded metadata limits."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace
import uuid

import numpy as np
import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs import _personal_library_manifest_validation as manifest_val
from vip_fvs import _personal_library_streaming as streaming
from vip_fvs import _personal_publication_records as pub_records
from vip_fvs import personal_library_publication as pub
from vip_fvs._personal_library_streaming import (
    DEFAULT_MAX_HISTORY_RECORDS,
    DEFAULT_MAX_MANIFEST_BYTES,
    DEFAULT_MAX_RECORD_BYTES,
    ordered_manifest_candidates,
)
from vip_fvs.personal_library_generation import (
    inventory_snapshot_sha256,
    validate_library_generation_manifest,
    verify_generation_artifacts,
)
from vip_fvs.personal_library_inventory import (
    InventoryEntry,
    InventoryRoot,
    InventorySnapshot,
    derive_source_revision_id,
)
from vip_fvs.personal_library_jobs import JobStore


_LIB_ID = "lib_" + "7" * 32


def _clear_pub_cache() -> None:
    with pub._GENERATION_CACHE_LOCK:
        pub._GENERATION_CACHE.clear()


def _synthetic_entries(library_id: str, count: int) -> tuple[InventoryEntry, ...]:
    ns = uuid.uuid5(uuid.NAMESPACE_URL, library_id)
    entries: list[InventoryEntry] = []
    for idx in range(count):
        rel = f"clips/batch_{idx // 1000:02d}/clip_{idx:05d}.mp4"
        occ_id = f"occ_{uuid.uuid5(ns, 'path:' + rel).hex}"
        sha = hashlib.sha256(f"src-{idx}".encode("ascii")).hexdigest()
        cnt_id = f"cnt_{uuid.uuid5(ns, 'sha256:' + sha).hex}"
        rev_id = derive_source_revision_id(library_id, occ_id, sha, 1024, 1_700_000_000)
        entries.append(
            InventoryEntry(
                relative_path=rel,
                occurrence_id=occ_id,
                content_id=cnt_id,
                source_revision_id=rev_id,
                size_bytes=1024,
                modified_ns=1_700_000_000,
                sha256=sha,
                relocation_candidate_for=None,
            )
        )
    return tuple(entries)


def _write_revision_files(rev_root: Path, gen_id: str, rev_id: str, vec_bytes: bytes) -> SimpleNamespace:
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
    paths.vectors.write_bytes(vec_bytes)
    paths.database.write_bytes(b"SQLite-synthetic")
    paths.manifest.write_bytes(
        canonical_bytes({"schema_id": "vip07.video-manifest.v1", "immutable_manifest_sha256": imm_sha})
    )
    paths.finalization_intent.write_bytes(
        canonical_bytes({"schema_id": "vip07.video-finalization-intent.v1", "immutable_manifest_sha256": imm_sha})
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


def _build_identity(entries: tuple[InventoryEntry, ...], gen_id: str, rev_id: str) -> SimpleNamespace:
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
        {"occurrence_id": entry.occurrence_id, "source_revision_id": entry.source_revision_id}
        for entry in entries
    )
    window_fp = hashlib.sha256(f"win-{gen_id}-{rev_id}".encode("ascii")).hexdigest()
    coverage = (
        {
            "window_fingerprint": window_fp,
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


def _install_stubs(monkeypatch, paths: SimpleNamespace, identity: SimpleNamespace, snapshot: InventorySnapshot) -> None:
    def fake_refs(ident):
        return {
            item["window_fingerprint"]: f"{ident.immutable_manifest_sha256}:{idx}:{item['window_fingerprint']}"
            for idx, item in enumerate(ident.expected_coverage)
        }

    monkeypatch.setattr(pub, "video_revision_paths", lambda *_a: paths)
    monkeypatch.setattr(pub, "_identity_from_persisted", lambda *_a: identity)
    monkeypatch.setattr(pub, "_validate_seal_payload", lambda *_a: None)
    monkeypatch.setattr(pub, "_references", fake_refs)
    monkeypatch.setattr(pub, "scan_inventory", lambda *_a, **_k: snapshot)


def _complete_job(jobs: JobStore, library_id: str, identity: SimpleNamespace) -> str:
    win_fp = identity.expected_coverage[0]["window_fingerprint"]
    job = jobs.create_job(library_id, unit_ids=(win_fp,))
    jobs.transition(job.job_id, "RUNNING", execution_id="exec-large")
    jobs.checkpoint(job.job_id, win_fp, artifact_ref=f"{identity.immutable_manifest_sha256}:0:{win_fp}")
    jobs.transition(job.job_id, "COMPLETE")
    return job.job_id


def _assert_invalid_record_bounds(index: Path, record_path: Path, manifest_sha: str) -> None:
    for bad_bound in (None, 0, True):
        with pytest.raises(ValueError, match="PUBLICATION_METADATA"):
            pub._read(record_path, bad_bound)  # type: ignore[arg-type]
        with pytest.raises(ValueError, match="GENERATION_RECORD_BOUND_INVALID"):
            pub.reopen(index, _LIB_ID, max_record_bytes=bad_bound)  # type: ignore[arg-type]
        with pytest.raises(ValueError, match="GENERATION_RECORD_BOUND_INVALID"):
            pub.reopen_by_manifest(index, _LIB_ID, manifest_sha, max_record_bytes=bad_bound)  # type: ignore[arg-type]


def test_v2_record_default_limit_and_explicit_bounded_override_for_25000_entries(
    tmp_path: Path, monkeypatch
) -> None:
    _clear_pub_cache()
    assert DEFAULT_MAX_RECORD_BYTES == 8_000_000
    source_root = tmp_path / "src_large"
    source_root.mkdir()
    root = InventoryRoot.create(source_root, _LIB_ID)
    snapshot = InventorySnapshot(_LIB_ID, _synthetic_entries(_LIB_ID, 25_000), ())
    index = tmp_path / "index"
    index.mkdir()
    gen_id = hashlib.sha256(b"gen-25k").hexdigest()
    rev_id = str(uuid.uuid4())
    vec_bytes = np.array([[0.6, 0.8]], dtype="<f4").tobytes()
    paths = _write_revision_files(index / "video_generations" / gen_id / rev_id, gen_id, rev_id, vec_bytes)
    identity = _build_identity(snapshot.entries, gen_id, rev_id)
    _install_stubs(monkeypatch, paths, identity, snapshot)
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    try:
        job_id = _complete_job(jobs, _LIB_ID, identity)
        with pytest.raises(ValueError, match="GENERATION_RECORD_BOUND_INVALID"):
            pub.publish(index, root, snapshot, jobs, job_id, identity, expected_current=None, max_record_bytes=None)  # type: ignore[arg-type]

        # v3 publish succeeds with default max_record_bytes for 25,000 entries and keeps record compact.
        manifest = pub.publish(index, root, snapshot, jobs, job_id, identity, expected_current=None)
        v3_token = pub.current_record_token(index, _LIB_ID)
        assert v3_token is not None
        assert (index / _LIB_ID / v3_token).stat().st_size < 4096

        # Legacy v2 record for 25,000 entries still enforces default 8 MB limit and explicit override.
        v2_raw, v2_token = pub_records.serialize_v2_record(snapshot, manifest, identity, job_id)
        lib_dir = index / _LIB_ID
        record_path = lib_dir / v2_token
        record_path.write_bytes(v2_raw)
        (lib_dir / "current").write_bytes(v2_token.encode("ascii"))
        for suffix in ("", "-wal", "-shm"):
            (lib_dir / f"history.sqlite3{suffix}").unlink(missing_ok=True)
        (lib_dir / v3_token).unlink(missing_ok=True)
        _clear_pub_cache()
        assert record_path.stat().st_size > 10_000_000

        override = 16_000_000
        with pytest.raises(ValueError, match="PUBLICATION_METADATA"):
            pub._read(record_path)
        with pytest.raises(ValueError, match="PUBLICATION_METADATA"):
            pub.reopen(index, _LIB_ID)
        _clear_pub_cache()
        with pytest.raises(ValueError, match="PUBLICATION_METADATA"):
            pub.reopen(index, _LIB_ID)
        with pytest.raises(ValueError, match="PUBLICATION_METADATA"):
            pub.reopen_by_manifest(index, _LIB_ID, manifest.sha256)

        assert pub.reopen(index, _LIB_ID, max_record_bytes=override) == manifest
        assert pub.reopen(index, _LIB_ID, v2_token, max_record_bytes=override) == manifest
        assert pub.reopen_by_manifest(index, _LIB_ID, manifest.sha256, max_record_bytes=override) == manifest
        _assert_invalid_record_bounds(index, record_path, manifest.sha256)
    finally:
        jobs.close()
        _clear_pub_cache()


def test_validate_manifest_default_limit_explicit_override_and_pre_parse_digest(monkeypatch) -> None:
    assert DEFAULT_MAX_MANIFEST_BYTES == 4_000_000
    entries = _synthetic_entries(_LIB_ID, 110_000)
    snapshot = InventorySnapshot(_LIB_ID, entries, ())
    inv_sha = inventory_snapshot_sha256(snapshot)
    raw = canonical_bytes(
        {
            "schema_id": "vip.personal-local.library-generation-manifest.v1",
            "generation_id": "gen-over-4mb",
            "library_id": _LIB_ID,
            "inventory_id": _LIB_ID,
            "inventory_revision_id": inv_sha,
            "inventory_sha256": inv_sha,
            "inventory_state": "VERIFIED",
            "coverage_state": "COMPLETE",
            "included_occurrence_ids": [entry.occurrence_id for entry in entries],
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
    )
    assert len(raw) > DEFAULT_MAX_MANIFEST_BYTES
    digest = hashlib.sha256(raw).hexdigest()

    with pytest.raises(ValueError, match="LIBRARY_GENERATION_MANIFEST_SIZE_INVALID"):
        validate_library_generation_manifest(raw, expected_sha256=digest, inventory=snapshot)
    for bad_bound in (0, -1, True):
        with pytest.raises(ValueError, match="LIBRARY_GENERATION_MANIFEST_SIZE_INVALID"):
            validate_library_generation_manifest(
                raw, expected_sha256=digest, inventory=snapshot, max_bytes=bad_bound  # type: ignore[arg-type]
            )

    validated_unbounded = validate_library_generation_manifest(
        raw, expected_sha256=digest, inventory=snapshot, max_bytes=None
    )
    assert validated_unbounded.sha256 == digest
    validated = validate_library_generation_manifest(
        raw, expected_sha256=digest, inventory=snapshot, max_bytes=len(raw)
    )
    assert validated.sha256 == digest

    decode_calls = 0
    original_decode = manifest_val._decode_manifest_json

    def spy_decode(payload: bytes) -> object:
        nonlocal decode_calls
        decode_calls += 1
        return original_decode(payload)

    monkeypatch.setattr(manifest_val, "_decode_manifest_json", spy_decode)
    with pytest.raises(ValueError, match="LIBRARY_GENERATION_MANIFEST_DIGEST_MISMATCH"):
        validate_library_generation_manifest(
            b"not-json-at-all", expected_sha256="a" * 64, inventory=snapshot
        )
    assert decode_calls == 0


def _create_sparse_vector_file(path: Path, size_bytes: int) -> str:
    with open(path, "wb") as handle:
        handle.truncate(size_bytes)
    hasher = hashlib.sha256()
    zero_chunk = b"\x00" * (1024 * 1024)
    remaining = size_bytes
    while remaining > 0:
        step = min(remaining, len(zero_chunk))
        hasher.update(zero_chunk if step == len(zero_chunk) else b"\x00" * step)
        remaining -= step
    return hasher.hexdigest()


def test_streaming_over_1gb_vectors_memmap_and_tamper_detection(tmp_path: Path, monkeypatch) -> None:
    _clear_pub_cache()
    rows, cols = 245_000, 1024
    vec_size = rows * cols * 4
    assert vec_size > 1_000_000_000

    index = tmp_path / "index"
    index.mkdir()
    gen_id = hashlib.sha256(b"gen-1gb").hexdigest()
    rev_id = str(uuid.uuid4())
    paths = _write_revision_files(index / "video_generations" / gen_id / rev_id, gen_id, rev_id, b"")
    expected_vec_sha = _create_sparse_vector_file(paths.vectors, vec_size)

    snapshot = InventorySnapshot(_LIB_ID, _synthetic_entries(_LIB_ID, 1), ())
    identity = _build_identity(snapshot.entries, gen_id, rev_id)
    _install_stubs(monkeypatch, paths, identity, snapshot)

    manifest, _sealed = pub._generation(index, snapshot, gen_id, rev_id, "job-1gb")
    vec_artifact = next(a for a in manifest.artifacts if a.kind == "vectors")
    assert vec_artifact.byte_count == vec_size
    assert vec_artifact.sha256 == expected_vec_sha

    verify_generation_artifacts(index, manifest)
    with pytest.raises(ValueError, match="LIBRARY_GENERATION_ARTIFACT_SIZE_LIMIT"):
        verify_generation_artifacts(index, manifest, max_artifact_bytes=1_000_000_000)
    with pytest.raises(ValueError, match="LIBRARY_GENERATION_ARTIFACT_BOUND_INVALID"):
        verify_generation_artifacts(index, manifest, max_artifact_bytes=0)
    with pytest.raises(ValueError, match="LIBRARY_GENERATION_ARTIFACT_BOUND_INVALID"):
        verify_generation_artifacts(index, manifest, max_artifact_bytes=True)

    matrix_identity = SimpleNamespace(expected_coverage=[None] * rows)
    matrix = pub._matrix(index, manifest, matrix_identity)
    assert isinstance(matrix, np.memmap)
    assert not matrix.flags.writeable
    assert matrix.shape == (rows, cols)

    with open(paths.vectors, "r+b") as handle:
        handle.seek(0)
        handle.write(b"\x01")
    with pytest.raises(ValueError, match="VECTOR_CHANGED"):
        pub._matrix(index, manifest, matrix_identity)
    with pytest.raises(ValueError, match="LIBRARY_GENERATION_ARTIFACT_DIGEST_MISMATCH"):
        verify_generation_artifacts(index, manifest)


def _write_historical_v2_records(lib_dir: Path, base_record: dict, count: int) -> list[str]:
    tokens: list[str] = []
    for idx in range(count):
        fake_manifest_sha = hashlib.sha256(f"hist-manifest-{idx}".encode("ascii")).hexdigest()
        rec = dict(base_record, manifest_sha256=fake_manifest_sha, job_id=f"job-hist-{idx}")
        raw = canonical_bytes(rec)
        tok = hashlib.sha256(raw).hexdigest()
        (lib_dir / tok).write_bytes(raw)
        tokens.append(tok)
    return tokens


class _CountingScandir:
    def __init__(self, inner, counter: list[int]) -> None:
        self._inner = inner
        self._counter = counter

    def __enter__(self) -> _CountingScandir:
        self._inner.__enter__()
        return self

    def __exit__(self, *exc_info: object) -> None:
        self._inner.__exit__(*exc_info)

    def __iter__(self) -> _CountingScandir:
        return self

    def __next__(self):
        entry = next(self._inner)
        self._counter[0] += 1
        return entry


def _assert_early_stop_scan(lib_dir: Path, monkeypatch) -> None:
    yielded = [0]
    real_scandir = os.scandir

    def spy_scandir(target):
        return _CountingScandir(real_scandir(target), yielded)

    monkeypatch.setattr(streaming.os, "scandir", spy_scandir)
    with pytest.raises(ValueError, match="GENERATION_DIRECTORY_TOO_LARGE"):
        ordered_manifest_candidates(lib_dir, 3, pub._DIGEST_RE)
    # 3 allowed records + 1 exceeding record + metadata entries (current, .publisher.lock, inventory, manifest).
    assert yielded[0] <= 8


def _assert_pre_parse_digest_check(
    index: Path,
    lib_dir: Path,
    manifest_sha: str,
    monkeypatch,
) -> None:
    parsed_payloads: list[bytes] = []
    original_parse = pub._parse_canonical_record_json

    def spy_parse(raw: bytes) -> dict:
        parsed_payloads.append(raw)
        return original_parse(raw)

    corrupt_bytes = b"{not-valid-json"
    corrupt_token = "e" * 64
    corrupt_path = lib_dir / corrupt_token
    corrupt_path.write_bytes(corrupt_bytes)
    monkeypatch.setattr(pub, "_parse_canonical_record_json", spy_parse)
    try:
        with pytest.raises(pub.PublicationDigestMismatch, match="GENERATION_DIGEST_MISMATCH"):
            pub.reopen(index, _LIB_ID, corrupt_token)
        assert parsed_payloads == []
        with pytest.raises(ValueError, match="GENERATION_DIGEST_MISMATCH"):
            pub.reopen_by_manifest(index, _LIB_ID, manifest_sha, max_records=400)
        assert corrupt_bytes not in parsed_payloads
    finally:
        corrupt_path.unlink(missing_ok=True)


def _write_legacy_manifest_addressed_record(lib_dir: Path, library_id: str) -> tuple[str, bytes]:
    lib_dir.mkdir(parents=True, exist_ok=True)
    manifest_bytes = canonical_bytes({"library_id": library_id, "legacy": True})
    legacy_token = hashlib.sha256(manifest_bytes).hexdigest()
    old_bytes = canonical_bytes({"manifest": {"library_id": library_id}, "inventory": {}})
    assert hashlib.sha256(old_bytes).hexdigest() != legacy_token
    (lib_dir / legacy_token).write_bytes(old_bytes)
    (lib_dir / "current").write_bytes(legacy_token.encode("ascii"))
    return legacy_token, old_bytes


def _assert_legacy_strict_read_and_plan(
    index: Path,
    root: InventoryRoot,
    snapshot: InventorySnapshot,
    jobs: JobStore,
) -> tuple[pub.IndexRefresh, str]:
    pending = jobs.begin_preparation(root.library_id)
    with pytest.raises(pub.PublicationDigestMismatch, match="GENERATION_DIGEST_MISMATCH"):
        pub.reopen(index, root.library_id)
    plan = pub.plan_index_refresh(index, root, snapshot, jobs, pending)
    assert not plan.reused
    assert plan.prior_generation is None
    assert jobs.get(pending.job_id).state == "PREPARING"
    return plan, pending.job_id


def _assert_cas_conflict_preserves_records(
    index: Path,
    root: InventoryRoot,
    snapshot: InventorySnapshot,
    args: tuple[JobStore, str, SimpleNamespace, str],
) -> None:
    jobs, job_id, identity, expected_token = args
    lib_dir = index / root.library_id
    saved_current = (lib_dir / "current").read_bytes()
    other_token = "9" * 64
    (lib_dir / "current").write_bytes(other_token.encode("ascii"))
    try:
        with pytest.raises(ValueError, match="PUBLICATION_STALE"):
            pub.publish(
                index, root, snapshot, jobs, job_id, identity,
                expected_current=expected_token, max_record_bytes=16_000_000,
            )
        assert pub.current_record_token(index, root.library_id) == other_token
    finally:
        (lib_dir / "current").write_bytes(saved_current)


def test_legacy_rebuild_without_reuse_cas_immutable_old_record_and_bounded_reads(
    tmp_path: Path, monkeypatch
) -> None:
    _clear_pub_cache()
    source_root = tmp_path / "src_legacy_compat"
    source_root.mkdir()
    root = InventoryRoot.create(source_root, _LIB_ID)
    snapshot = InventorySnapshot(_LIB_ID, _synthetic_entries(_LIB_ID, 2), ())
    index = tmp_path / "index"
    index.mkdir()
    lib_dir = index / _LIB_ID
    legacy_token, old_bytes = _write_legacy_manifest_addressed_record(lib_dir, _LIB_ID)

    gen_id = hashlib.sha256(b"gen-legacy-compat").hexdigest()
    rev_id = str(uuid.uuid4())
    vec_bytes = np.array([[0.6, 0.8]], dtype="<f4").tobytes()
    paths = _write_revision_files(index / "video_generations" / gen_id / rev_id, gen_id, rev_id, vec_bytes)
    identity = _build_identity(snapshot.entries, gen_id, rev_id)
    _install_stubs(monkeypatch, paths, identity, snapshot)
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    try:
        with pytest.raises(ValueError, match="PUBLICATION_METADATA"):
            pub.reopen(index, _LIB_ID, max_record_bytes=len(old_bytes) - 1)
        with monkeypatch.context() as m:
            m.setattr(pub, "_parse_canonical_record_json", lambda *_: pytest.fail("must not parse unverified JSON"))
            plan, pending_id = _assert_legacy_strict_read_and_plan(index, root, snapshot, jobs)
        assert plan.expected_current == legacy_token
        assert (lib_dir / legacy_token).read_bytes() == old_bytes

        jobs.transition(pending_id, "FAILED", error_code="SUPERSEDED_BY_TEST")
        job_id = _complete_job(jobs, _LIB_ID, identity)
        _assert_cas_conflict_preserves_records(index, root, snapshot, (jobs, job_id, identity, legacy_token))
        assert (lib_dir / legacy_token).read_bytes() == old_bytes

        with pytest.raises(ValueError, match="GENERATION_RECORD_TOO_LARGE"):
            pub.publish(
                index, root, snapshot, jobs, job_id, identity,
                expected_current=legacy_token, max_record_bytes=128,
            )
        manifest = pub.publish(
            index, root, snapshot, jobs, job_id, identity,
            expected_current=legacy_token, max_record_bytes=16_000_000,
        )
        new_token = pub.current_record_token(index, _LIB_ID)
        assert new_token is not None and new_token != legacy_token
        assert (lib_dir / legacy_token).read_bytes() == old_bytes

        new_size = (lib_dir / new_token).stat().st_size
        with pytest.raises(ValueError, match="PUBLICATION_METADATA"):
            pub.reopen(index, _LIB_ID, max_record_bytes=new_size - 1)
        assert pub.reopen(index, _LIB_ID, max_record_bytes=new_size) == manifest
        with pytest.raises(ValueError, match="PUBLICATION_STALE"):
            pub.publish(index, root, snapshot, jobs, job_id, identity, expected_current=legacy_token)
        assert pub.current_record_token(index, _LIB_ID) == new_token
        assert (lib_dir / legacy_token).read_bytes() == old_bytes

        assert pub.reopen_by_manifest(index, _LIB_ID, manifest.sha256) == manifest
        for suffix in ("", "-wal", "-shm"):
            (lib_dir / f"history.sqlite3{suffix}").unlink(missing_ok=True)
        with pytest.raises(ValueError, match="GENERATION_DIGEST_MISMATCH"):
            pub.reopen_by_manifest(index, _LIB_ID, manifest.sha256)
    finally:
        jobs.close()
        _clear_pub_cache()


def test_reopen_by_manifest_default_history_bound_early_stop_and_override(
    tmp_path: Path, monkeypatch
) -> None:
    _clear_pub_cache()
    assert DEFAULT_MAX_HISTORY_RECORDS == 256
    source_root = tmp_path / "src_hist"
    source_root.mkdir()
    root = InventoryRoot.create(source_root, _LIB_ID)
    snapshot = InventorySnapshot(_LIB_ID, _synthetic_entries(_LIB_ID, 1), ())
    index = tmp_path / "index"
    index.mkdir()
    gen_id = hashlib.sha256(b"gen-hist").hexdigest()
    rev_id = str(uuid.uuid4())
    paths = _write_revision_files(
        index / "video_generations" / gen_id / rev_id,
        gen_id,
        rev_id,
        np.array([[1.0, 0.0]], dtype="<f4").tobytes(),
    )
    identity = _build_identity(snapshot.entries, gen_id, rev_id)
    _install_stubs(monkeypatch, paths, identity, snapshot)
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    try:
        job_id = _complete_job(jobs, _LIB_ID, identity)
        manifest = pub.publish(index, root, snapshot, jobs, job_id, identity, expected_current=None)
        current_tok = pub.current_record_token(index, _LIB_ID)
        assert current_tok is not None
        lib_dir = index / _LIB_ID
        v2_base_raw, _ = pub_records.serialize_v2_record(snapshot, manifest, identity, job_id)
        base_record = json.loads(v2_base_raw)
        hist_tokens = _write_historical_v2_records(lib_dir, base_record, 300)

        # With history.sqlite3 present, reopen_by_manifest resolves in O(1) without directory scan.
        assert pub.reopen_by_manifest(index, _LIB_ID, manifest.sha256) == manifest

        # Removing history.sqlite3 exercises the legacy bounded directory-scan fallback.
        for suffix in ("", "-wal", "-shm"):
            (lib_dir / f"history.sqlite3{suffix}").unlink(missing_ok=True)
        with pytest.raises(ValueError, match="GENERATION_DIRECTORY_TOO_LARGE"):
            pub.reopen_by_manifest(index, _LIB_ID, manifest.sha256)
        for bad_bound in (None, 0, True):
            with pytest.raises(ValueError, match="GENERATION_DIRECTORY_BOUND_INVALID"):
                pub.reopen_by_manifest(index, _LIB_ID, manifest.sha256, max_records=bad_bound)  # type: ignore[arg-type]

        _assert_early_stop_scan(lib_dir, monkeypatch)

        ordered = ordered_manifest_candidates(lib_dir, 305, pub._DIGEST_RE)
        assert len(ordered) == 301
        assert ordered[0] == current_tok
        assert pub.reopen_by_manifest(index, _LIB_ID, manifest.sha256, max_records=305) == manifest

        (lib_dir / "current").write_bytes(hist_tokens[0].encode("ascii"))
        assert ordered_manifest_candidates(lib_dir, 305, pub._DIGEST_RE)[0] == hist_tokens[0]
        assert pub.reopen_by_manifest(index, _LIB_ID, manifest.sha256, max_records=305) == manifest
        (lib_dir / "current").write_bytes(current_tok.encode("ascii"))

        _assert_pre_parse_digest_check(index, lib_dir, manifest.sha256, monkeypatch)
    finally:
        jobs.close()
        _clear_pub_cache()
