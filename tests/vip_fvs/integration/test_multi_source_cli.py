"""Generated-video CLI coverage for the local multi-source workflow."""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import replace
from dataclasses import dataclass
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from gate0.policy import PolicyDecision
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.storage import connect_db, open_or_create_generation, read_committed_counts
from tests.vip_fvs.fixtures.multi_source_indexing import (
    canonical_manifest,
    synthetic_siglip2_base_profile,
)
from tests.vip_fvs.fixtures.synthetic_corpus_separation import (
    evidence as synthetic_corpus_evidence,
    reference as synthetic_corpus_reference,
    trust_policy as synthetic_corpus_trust_policy,
)
from vip_fvs.source_adapter import (
    MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    build_multi_source_manifest,
    inventory_source,
    save_multi_source_manifest,
)
from vip_fvs.source_selection import build_selection_proposal, load_selection_proposal


@dataclass(frozen=True)
class _GenerationEvidence:
    generation: object
    runtime: object
    generation_id: str
    committed_rows: int
    committed_bytes: int
    snapshot: dict[Path, tuple[int, str]]


def _synthetic_admission_args(manifest, *, tmp_path: Path, repo_root: Path) -> list[str]:
    from vip_fvs import corpus_separation as cs

    args: list[str] = []
    for item in manifest.entries:
        evidence = synthetic_corpus_evidence()
        evidence["candidate"]["revision_id"] = item.revision_id
        evidence["candidate"]["source_sha256"] = item.source_sha256
        evidence["candidate_relation"]["nodes"][-1] = item.revision_id
        reference = synthetic_corpus_reference()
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
            checked_at="2026-01-01T00:00:00Z", trust_policy=synthetic_corpus_trust_policy,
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
    for folder, name, colour in (
        ("shared", "amber", "red"), ("shared", "azure", "blue"),
        ("other", "jade", "green"),
    ):
        source = tmp_path / "media" / folder / f"{name}.mp4"
        source.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([
            ffmpeg, "-v", "error", "-y", "-f", "lavfi", "-i",
            f"color=c={colour}:s={'32x24' if name == 'jade' else '64x48'}:d=1:r=4", "-c:v", "libx264",
            "-pix_fmt", "yuv420p", str(source),
        ], check=True, capture_output=True)
        sources.append(source)
    return sources


def _bind_generated_fixtures(proposal, sources: list[Path]) -> tuple[Path, ...]:
    fixture_by_pair = {(str(path.parent), path.name): path for path in sources}
    selected_pairs = tuple((item.root, item.relative_locator) for item in proposal.entries)
    if (len(selected_pairs) != len(sources) or len(set(selected_pairs)) != len(selected_pairs)
            or set(selected_pairs) != set(fixture_by_pair)):
        raise ValueError("selection does not bind exactly to the generated synthetic fixture set")
    return tuple(fixture_by_pair[pair] for pair in selected_pairs)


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
    source_digests = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in sources}
    source_pairs = tuple((str(path.parent), path.name) for path in sources)
    repo_root = Path(__file__).resolve().parents[3]
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join((str(repo_root / "src"), str(repo_root / "experiments")))
    proposal_path = tmp_path / "selection" / "proposal.json"
    selection_result = subprocess.run([
        sys.executable, "-m", "vip_fvs.cli", "source-select",
        *[arg for pair in source_pairs for arg in ("--source", *pair)],
        "--output", str(proposal_path),
    ], cwd=repo_root, env=env, capture_output=True, text=True, check=False)
    assert selection_result.returncode == 0, selection_result.stderr or selection_result.stdout
    proposal = load_selection_proposal(proposal_path)
    assert tuple((item.root, item.relative_locator) for item in proposal.entries) == source_pairs
    assert len({item.root for item in proposal.entries}) == 2
    assert len({item.proposal_occurrence_id for item in proposal.entries}) == 3

    # Resolve every selected occurrence against the generated-fixture table before
    # any inventory reads a source. Proposal IDs remain non-authoritative locators.
    bound_sources = _bind_generated_fixtures(proposal, sources)
    bindings = []
    for index, path in enumerate(bound_sources, 1):
        revision_id = f"synthetic_revision_{index:03d}"
        # Test-only synthetic policy fixture; this is not authenticated Owner authority.
        policy = PolicyDecision(
            policy_decision_id=f"test_discovery_policy_{index:03d}",
            revision_scope=(revision_id,), purpose="DISCOVER", sensitivity_consent="SYNTHETIC",
            allowed_artifact_types=("source_manifest", "discovery_authorization"),
            provider_model_boundary="local_only", retention_class="SOURCE_REFERENCE",
            expires_at="2099-01-01T00:00:00Z", revocation_ref=None,
            egress_manifest_digest="a" * 64, decision="ALLOW", effective_at_use=True,
        )
        bindings.append(inventory_source(
            path, tmp_path / "inventory" / revision_id, policy,
            occurrence_id=f"synthetic_occurrence_{index:03d}", revision_id=revision_id,
            content_id=f"synthetic_content_{index:03d}", now="2026-11-16T00:00:00Z",
        ))
    manifest = build_multi_source_manifest(
        tuple(bindings), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    )
    manifest_path = tmp_path / "sources.json"
    save_multi_source_manifest(manifest, manifest_path)
    assert tuple(item.revision_id for item in manifest.entries) == tuple(
        f"synthetic_revision_{index:03d}" for index in range(1, 4)
    )
    assert {str(item.source_path) for item in manifest.entries} == {str(path) for path in sources}
    assert {item.source_sha256 for item in manifest.entries} == set(source_digests.values())
    profile_path = tmp_path / "siglip2-base-synthetic-profile.json"
    profile_path.write_text(json.dumps(synthetic_siglip2_base_profile()), encoding="utf-8")
    index_root = tmp_path / "index"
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

    filtered_query = subprocess.run([
        sys.executable, "-m", "vip_fvs.cli", "query-multi",
        "--manifest", str(manifest_path), "--index-root", str(index_root),
        "--query", "controlled synthetic query", "--top-k", "100", "--min-width", "64",
        "--response-version", "discovery-v1", "--fake-embedder",
        "--model-profile-json", str(profile_path),
    ], cwd=repo_root, env=env, capture_output=True, text=True, check=False)
    assert filtered_query.returncode == 0, filtered_query.stderr
    filtered_payload = json.loads(filtered_query.stdout)
    assert filtered_payload["metadata_filter_state"] == "COMPLETE"
    assert len(filtered_payload["candidates"]) == 2
    assert "synthetic_revision_003" not in filtered_query.stdout

    similar_query = subprocess.run([
        sys.executable, "-m", "vip_fvs.cli", "similar-multi",
        "--manifest", str(manifest_path), "--index-root", str(index_root),
        "--query", "controlled synthetic query", "--seed-rank", "1", "--mode", "moment",
        "--top-k", "2", "--fake-embedder", "--model-profile-json", str(profile_path),
    ], cwd=repo_root, env=env, capture_output=True, text=True, check=False)
    assert similar_query.returncode == 0, similar_query.stderr
    similar_payload = json.loads(similar_query.stdout)
    assert similar_payload["operation"] == "similar-multi"
    assert similar_payload["similarity_mode"] == "MOMENT"
    assert similar_payload["seed_candidate_ref"]
    assert similar_payload["similarity_candidates"]
    assert all(candidate["candidate_ref"] for candidate in similar_payload["similarity_candidates"])

    seed_query = subprocess.run([
        sys.executable, "-m", "vip_fvs.cli", "query-multi",
        "--manifest", str(manifest_path), "--index-root", str(index_root),
        "--query", "controlled synthetic query", "--top-k", "1",
        "--response-version", "discovery-v1", "--fake-embedder",
        "--model-profile-json", str(profile_path),
    ], cwd=repo_root, env=env, capture_output=True, text=True, check=False)
    assert seed_query.returncode == 0, seed_query.stderr
    seed_candidate = json.loads(seed_query.stdout)["candidates"][0]
    assert seed_candidate["rank"] == 1

    video_query = subprocess.run([
        sys.executable, "-m", "vip_fvs.cli", "similar-multi",
        "--manifest", str(manifest_path), "--index-root", str(index_root),
        "--query", "controlled synthetic query", "--seed-rank", "1", "--mode", "video",
        "--top-k", "2", "--attribute-verified-occurrences", "--fake-embedder",
        "--model-profile-json", str(profile_path),
    ], cwd=repo_root, env=env, capture_output=True, text=True, check=False)
    assert video_query.returncode == 0, video_query.stderr
    video_payload = json.loads(video_query.stdout)
    assert video_payload["operation"] == "similar-multi"
    assert video_payload["similarity_mode"] == "VIDEO"
    assert video_payload["seed_candidate_ref"]
    assert video_payload["status"] == "OK", video_payload
    assert len(video_payload["similarity_candidates"]) == 2
    assert all(candidate["candidate_ref"] for candidate in video_payload["similarity_candidates"])
    assert all(candidate["source_occurrence_ref"] != seed_candidate["source_occurrence_ref"]
               for candidate in video_payload["similarity_candidates"])
    assert all(candidate["source_timebase_num"] > 0 and candidate["source_timebase_den"] > 0
               for candidate in video_payload["similarity_candidates"])

    stale_manifest = canonical_manifest(tuple(
        replace(entry, revision_id=f"stale_{entry.revision_id}") for entry in manifest.entries
    ))
    save_multi_source_manifest(stale_manifest, manifest_path)
    stale_query = subprocess.run([
        sys.executable, "-m", "vip_fvs.cli", "query-multi",
        "--manifest", str(manifest_path), "--index-root", str(index_root),
        "--query", "controlled synthetic query", "--top-k", "100", "--fake-embedder",
        "--model-profile-json", str(profile_path),
    ], cwd=repo_root, env=env, capture_output=True, text=True, check=False)
    assert stale_query.returncode != 0
    assert json.loads(stale_query.stdout)["error"] == "MULTI_SOURCE_MANIFEST_IDENTITY_MISMATCH"
    _assert_sources_and_generation_unchanged(evidence, source_digests)


def test_selection_binder_rejects_a_mismatched_fixture_batch_before_inventory(tmp_path: Path) -> None:
    proposal = build_selection_proposal((
        (str(tmp_path / "root-a"), "one.mp4"),
        (str(tmp_path / "root-a"), "two.mp4"),
        (str(tmp_path / "root-b"), "three.mp4"),
    ))
    fixtures = [tmp_path / "root-a" / "one.mp4", tmp_path / "root-a" / "two.mp4",
                tmp_path / "other-root" / "three.mp4"]

    with pytest.raises(ValueError, match="does not bind exactly"):
        _bind_generated_fixtures(proposal, fixtures)
