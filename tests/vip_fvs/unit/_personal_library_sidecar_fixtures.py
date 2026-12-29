"""Shared synthetic fixtures for sidecar streaming, plumbed limits, and history tests."""
from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from gate0.canonical_json import canonical_bytes
from vip_fvs import personal_library_publication as pub
from vip_fvs.personal_library_inventory import (
    InventoryEntry,
    InventoryRoot,
    InventorySnapshot,
    derive_source_revision_id,
)
from vip_fvs.personal_library_jobs import JobStore

LIB_ID = "lib_" + "8" * 32


@dataclass(frozen=True)
class SyntheticPublicationFixture:
    index: Path
    root: InventoryRoot
    snapshot: InventorySnapshot
    jobs: JobStore
    job_id: str
    identity: SimpleNamespace
    paths: SimpleNamespace


class FakeSearchClient:
    """Minimal synthetic query-embedding client returning unit-norm vectors."""

    def embed_texts(self, texts: list[str], *, timeout: int = 10) -> list[list[float]]:
        _ = timeout
        return [[0.6, 0.8] for _ in texts]


def clear_pub_cache() -> None:
    with pub._GENERATION_CACHE_LOCK:
        pub._GENERATION_CACHE.clear()


def build_entries(library_id: str, count: int) -> tuple[InventoryEntry, ...]:
    ns = uuid.uuid5(uuid.NAMESPACE_URL, library_id)
    entries: list[InventoryEntry] = []
    for idx in range(count):
        rel = f"clips/b_{idx // 1000:02d}/clip_{idx:05d}.mp4"
        occ_id = f"occ_{uuid.uuid5(ns, 'path:' + rel).hex}"
        sha = hashlib.sha256(f"sidecar-src-{idx}".encode("ascii")).hexdigest()
        cnt_id = f"cnt_{uuid.uuid5(ns, 'sha256:' + sha).hex}"
        rev_id = derive_source_revision_id(library_id, occ_id, sha, 2048, 1_700_000_000)
        entries.append(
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
    return tuple(entries)


def write_revision_files(rev_root: Path, gen_id: str, rev_id: str) -> SimpleNamespace:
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
    paths.database.write_bytes(b"SQLite-synthetic")
    paths.manifest.write_bytes(
        canonical_bytes({"schema_id": "vip07.video-manifest.v1", "immutable_manifest_sha256": imm_sha})
    )
    paths.finalization_intent.write_bytes(
        canonical_bytes(
            {"schema_id": "vip07.video-finalization-intent.v1", "immutable_manifest_sha256": imm_sha}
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


def build_identity(entries: tuple[InventoryEntry, ...], gen_id: str, rev_id: str) -> SimpleNamespace:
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


def install_pub_stubs(monkeypatch, paths: SimpleNamespace, identity: SimpleNamespace, snapshot: InventorySnapshot) -> None:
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


def complete_job(jobs: JobStore, library_id: str, identity: SimpleNamespace) -> str:
    win_fp = identity.expected_coverage[0]["window_fingerprint"]
    job = jobs.create_job(library_id, unit_ids=(win_fp,))
    jobs.transition(job.job_id, "RUNNING", execution_id=f"exec-{uuid.uuid4().hex[:8]}")
    jobs.checkpoint(job.job_id, win_fp, artifact_ref=f"{identity.immutable_manifest_sha256}:0:{win_fp}")
    jobs.transition(job.job_id, "COMPLETE")
    return job.job_id


def make_publication_fixture(
    tmp_path: Path,
    monkeypatch,
    entry_count: int,
    *,
    tag: str = "default",
) -> SyntheticPublicationFixture:
    clear_pub_cache()
    source_root = tmp_path / f"src_{tag}"
    source_root.mkdir(exist_ok=True)
    root = InventoryRoot.create(source_root, LIB_ID)
    snapshot = InventorySnapshot(LIB_ID, build_entries(LIB_ID, entry_count), ())
    index = tmp_path / f"index_{tag}"
    index.mkdir(exist_ok=True)
    gen_id = hashlib.sha256(f"gen-{tag}-{entry_count}".encode("ascii")).hexdigest()
    rev_id = str(uuid.uuid4())
    paths = write_revision_files(index / "video_generations" / gen_id / rev_id, gen_id, rev_id)
    identity = build_identity(snapshot.entries, gen_id, rev_id)
    install_pub_stubs(monkeypatch, paths, identity, snapshot)
    jobs = JobStore(tmp_path / f"jobs_{tag}.sqlite3")
    job_id = complete_job(jobs, LIB_ID, identity)
    return SyntheticPublicationFixture(index, root, snapshot, jobs, job_id, identity, paths)
