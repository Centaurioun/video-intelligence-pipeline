"""Generated-video CLI coverage for the local multi-source workflow."""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.storage import connect_db, open_or_create_generation, read_committed_counts
from tests.vip_fvs.fixtures.multi_source_indexing import (
    canonical_manifest,
    entry,
    synthetic_siglip2_base_profile,
)
from vip_fvs.source_adapter import save_multi_source_manifest


@dataclass(frozen=True)
class _GenerationEvidence:
    generation: object
    runtime: object
    generation_id: str
    committed_rows: int
    committed_bytes: int
    snapshot: dict[Path, tuple[int, str]]


def _synthetic_admission_args(manifest, *, tmp_path: Path, repo_root: Path) -> list[str]:
    unit_dir = repo_root / "tests" / "vip_fvs" / "unit"
    sys.path.insert(0, str(unit_dir))
    try:
        import test_corpus_separation as p1
    finally:
        sys.path.remove(str(unit_dir))
    from vip_fvs import corpus_separation as cs

    args: list[str] = []
    for item in manifest.entries:
        evidence = p1._fixture()
        evidence["candidate"]["revision_id"] = item.revision_id
        evidence["candidate"]["source_sha256"] = item.source_sha256
        evidence["candidate_relation"]["nodes"][-1] = item.revision_id
        reference = p1._ref()
        authorization = {
            "schema_version": "vip_fvs.pilot_authorization.v2",
            "source_revision_id": item.revision_id,
            "source_sha256": item.source_sha256,
            "corpus_separation_ref": reference,
        }
        relation = evidence["candidate_relation"]
        relation["authorization_scope_digest"] = cs.authorization_scope_digest(authorization)
        relation["inventory_digest"] = evidence["inventory"]["digest"]
        relation["split_digest"] = hashlib.sha256(cs.canonical_bytes(evidence["split"])).hexdigest()
        relation["gate0_relation_digest"] = evidence["relation_inventory"]["digest"]
        reference["canonical_content_sha256"] = hashlib.sha256(cs.canonical_bytes(evidence)).hexdigest()
        reference["issuer_policy_ref"] = evidence["issuer_policy_ref"]
        authorization["corpus_separation_ref"] = reference
        attestation = cs.verify_synthetic(
            evidence, reference, authorization=authorization,
            checked_at="2026-01-01T00:00:00Z", trust_policy=p1._synthetic_trust_policy,
        )
        attestation_path = tmp_path / f"{item.revision_id}-attestation.json"
        binding_path = tmp_path / f"{item.revision_id}-binding.json"
        attestation_path.write_text(json.dumps(attestation, sort_keys=True, separators=(",", ":")))
        binding_path.write_text(json.dumps({
            "revision_id": item.revision_id, "source_sha256": item.source_sha256,
            "authorization": authorization, "locator": str(item.source_path),
        }, sort_keys=True, separators=(",", ":")))
        args.extend(("--synthetic-attestation", str(attestation_path),
                     "--synthetic-binding", str(binding_path)))
    return args


def _generate_videos(ffmpeg: str, tmp_path: Path) -> list[Path]:
    sources = []
    for name, colour in (("amber", "red"), ("azure", "blue"), ("jade", "green")):
        source = tmp_path / "media" / f"{name}.mp4"
        source.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([
            ffmpeg, "-v", "error", "-y", "-f", "lavfi", "-i",
            f"color=c={colour}:s=64x48:d=1:r=4", "-c:v", "libx264",
            "-pix_fmt", "yuv420p", str(source),
        ], check=True, capture_output=True)
        sources.append(source)
    return sources


def _read_generation_geometry(
    index_root: Path, profile_path: Path, generation_id: str,
) -> _GenerationEvidence:
    from vip_fvs.cli import _fake_profile_runtime

    runtime = _fake_profile_runtime(str(profile_path))
    assert runtime.semantic_space.model_identity == "google/siglip2-base-patch16-224"
    generation = open_or_create_generation(index_root, build_generation_spec(runtime.semantic_space))
    conn = connect_db(generation)
    committed_rows, committed_bytes = read_committed_counts(conn)
    source_rows = conn.execute("SELECT COUNT(*) FROM source_objects WHERE state='COMPLETE'").fetchone()[0]
    conn.close()
    assert committed_rows == source_rows == 3
    assert committed_bytes == committed_rows * runtime.semantic_space.embedding_dim * 4
    snapshot = {
        path: (path.stat().st_mtime_ns, hashlib.sha256(path.read_bytes()).hexdigest())
        for path in (generation.manifest, generation.database, generation.vectors)
    }
    return _GenerationEvidence(
        generation, runtime, generation_id, committed_rows, committed_bytes, snapshot,
    )


def _query_in_fresh_processes(
    repo_root: Path, manifest_path: Path, index_root: Path, profile_path: Path,
) -> list[str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join((str(repo_root / "src"), str(repo_root / "experiments")))
    env["PATH"] = "/usr/bin:/bin"
    outputs = []
    for _ in range(2):
        result = subprocess.run([
            sys.executable, "-m", "vip_fvs.cli", "query-multi",
            "--manifest", str(manifest_path), "--index-root", str(index_root),
            "--query", "controlled synthetic query", "--top-k", "100", "--fake-embedder",
            "--model-profile-json", str(profile_path),
        ], cwd=repo_root, env=env, capture_output=True, text=True, check=False)
        assert result.returncode == 0, result.stderr
        outputs.append(result.stdout)
    return outputs


def _assert_candidate_results(candidates: list[dict], manifest, evidence: _GenerationEvidence) -> None:
    assert len(candidates) == evidence.committed_rows
    assert {candidate["revision_id"] for candidate in candidates} == {
        item.revision_id for item in manifest.entries
    }
    assert all(candidate["source_sample_pts"] is not None for candidate in candidates)
    assert all(candidate["source_timebase_den"] > 0 for candidate in candidates)
    assert all(candidate["candidate_type"] == "POINT" for candidate in candidates)
    assert all((evidence.generation.root / candidate["thumbnail_path"]).is_file()
               for candidate in candidates)


def _assert_sources_and_generation_unchanged(
    evidence: _GenerationEvidence, source_digests: dict[Path, str],
) -> None:
    assert evidence.committed_bytes == evidence.generation.vectors.stat().st_size
    assert evidence.committed_bytes == (
        evidence.committed_rows * evidence.runtime.semantic_space.embedding_dim * 4
    )
    assert evidence.snapshot == {
        path: (path.stat().st_mtime_ns, hashlib.sha256(path.read_bytes()).hexdigest())
        for path in evidence.snapshot
    }
    assert all(hashlib.sha256(path.read_bytes()).hexdigest() == digest
               for path, digest in source_digests.items())


def _assert_query_evidence(outputs: list[str], manifest, evidence: _GenerationEvidence,
                           source_digests: dict[Path, str]) -> None:
    assert outputs[0] == outputs[1]
    payload = json.loads(outputs[0])
    assert payload["generation_id"] == evidence.generation_id
    _assert_candidate_results(payload["candidates"], manifest, evidence)
    _assert_sources_and_generation_unchanged(evidence, source_digests)


def test_three_generated_videos_index_and_query_in_fresh_processes(tmp_path: Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        pytest.skip("ffmpeg/ffprobe not available")

    sources = _generate_videos(ffmpeg, tmp_path)

    entries = tuple(entry(path, f"revision-{index}", path.read_bytes())
                    for index, path in enumerate(sources, 1))
    manifest = canonical_manifest(entries)
    manifest_path = tmp_path / "sources.json"
    save_multi_source_manifest(manifest, manifest_path)
    profile_path = tmp_path / "siglip2-base-synthetic-profile.json"
    profile_path.write_text(json.dumps(synthetic_siglip2_base_profile()), encoding="utf-8")
    index_root = tmp_path / "index"
    source_digests = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in sources}
    repo_root = Path(__file__).resolve().parents[3]
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join((str(repo_root / "src"), str(repo_root / "experiments")))

    indexed_result = subprocess.run([
        sys.executable, "-m", "vip_fvs.cli", "index-multi",
        "--manifest", str(manifest_path), "--index-root", str(index_root),
        "--fake-embedder", "--model-profile-json", str(profile_path),
        *_synthetic_admission_args(manifest, tmp_path=tmp_path, repo_root=repo_root),
    ], cwd=repo_root, env=env, capture_output=True, text=True, check=False)
    assert indexed_result.returncode == 0, indexed_result.stderr or indexed_result.stdout
    indexed = json.loads(indexed_result.stdout)
    assert indexed["indexed"] == 3 and indexed["failed"] == 0
    evidence = _read_generation_geometry(index_root, profile_path, indexed["generation_id"])
    outputs = _query_in_fresh_processes(repo_root, manifest_path, index_root, profile_path)
    _assert_query_evidence(outputs, manifest, evidence, source_digests)
