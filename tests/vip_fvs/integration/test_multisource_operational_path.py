"""Synthetic acceptance coverage for deterministic multi-source indexing."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from dataclasses import replace

import pytest

from gate0.policy import PolicyDecision
from persistent_local_index import indexer
from persistent_local_index.media import SampledFrame, StreamInfo
from vip_fvs.coordinator import MultiSourceRequest, run_multi_source
from vip_fvs.local_semantic import fake_runtime
from vip_fvs.source_adapter import inventory_source


def _policy(revision: str, suffix: str) -> PolicyDecision:
    return PolicyDecision(
        policy_decision_id=f"policy_multisource_{suffix}",
        revision_scope=(revision,),
        purpose="DISCOVER",
        sensitivity_consent="SYNTHETIC",
        allowed_artifact_types=("source_manifest", "discovery_authorization"),
        provider_model_boundary="local_only",
        retention_class="SOURCE_REFERENCE",
        expires_at="2099-01-01T00:00:00Z",
        revocation_ref=None,
        egress_manifest_digest="a" * 64,
        decision="ALLOW",
        effective_at_use=True,
    )


def _bindings(tmp_path: Path):
    bindings = []
    for suffix, revision in (("b", "rev-b"), ("a", "rev-a")):
        path = tmp_path / f"{suffix}.mp4"
        path.write_bytes(f"synthetic source {suffix}".encode())
        bindings.append(inventory_source(
            path, tmp_path / "inventory" / suffix, _policy(revision, suffix),
            revision_id=revision,
        ))
    return tuple(bindings)


@pytest.fixture()
def synthetic_media(monkeypatch: pytest.MonkeyPatch):
    calls: list[Path] = []

    def probe(path: Path) -> StreamInfo:
        return StreamInfo(0, "synthetic", 16, 16, 1, 90_000, 1.0)

    def sample(path: Path, _stream: StreamInfo, staging: Path):
        calls.append(Path(path))
        staging.mkdir(parents=True, exist_ok=True)
        image = staging / "frame.jpg"
        image.write_bytes(b"synthetic frame")
        pts = 45_000 if Path(path).name == "a.mp4" else 91_000
        return [SampledFrame(pts, pts / 90_000, 1, 90_000, "candidate-only", image)]

    def thumbnail(_frame: Path, target: Path):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"synthetic thumbnail")

    monkeypatch.setattr(indexer, "probe_stream", probe)
    monkeypatch.setattr(indexer, "sample_one_pass", sample)
    monkeypatch.setattr(indexer, "make_thumbnail", thumbnail)
    return calls


def _request(bindings, index_root: Path, invocation_ref: str) -> MultiSourceRequest:
    return MultiSourceRequest(
        sources=tuple(bindings), query="a synthetic query", index_root=index_root,
        invocation_ref=invocation_ref, runtime=fake_runtime(), top_k=10,
    )


def test_two_sources_share_one_generation_with_sorted_provenance_and_immutable_bytes(
    tmp_path: Path, synthetic_media,
):
    bindings = _bindings(tmp_path)
    before = {binding.revision_id: binding.source_path.read_bytes() for binding in bindings}

    result = run_multi_source(_request(bindings, tmp_path / "index", "run-1/attempt-1"))

    assert result.complete is True
    assert [source.revision_id for source in result.sources] == ["rev-a", "rev-b"]
    assert {source.generation_id for source in result.sources} == {result.generation_id}
    assert {hit.source_revision_id for hit in result.hits} == {"rev-a", "rev-b"}
    for source in result.sources:
        assert source.source_sha256 == hashlib.sha256(before[source.revision_id]).hexdigest()
        assert source.policy_decision_ref == f"policy_multisource_{source.revision_id[-1]}"
        assert source.invocation_ref == "run-1/attempt-1"
    for hit in result.hits:
        assert hit.source_sha256 == hashlib.sha256(before[hit.source_revision_id]).hexdigest()
        assert (hit.timebase_num, hit.timebase_den) == (1, 90_000)
        assert hit.pts in {45_000, 91_000}
        assert hit.semantic_timestamp_status == "CANDIDATE_ONLY"
        assert hit.generation_id == result.generation_id
        assert hit.invocation_ref == "run-1/attempt-1"
    assert {binding.revision_id: binding.source_path.read_bytes() for binding in bindings} == before


def test_repeat_run_skips_unchanged_sources_without_reembedding(tmp_path: Path, synthetic_media):
    bindings = _bindings(tmp_path)
    index_root = tmp_path / "index"

    first = run_multi_source(_request(bindings, index_root, "run-2/attempt-1"))
    second = run_multi_source(_request(bindings, index_root, "run-2/attempt-2"))

    assert first.complete and second.complete
    assert [source.disposition for source in second.sources] == ["SKIPPED_UNCHANGED"] * 2
    assert len(synthetic_media) == 2
    assert {hit.source_revision_id for hit in second.hits} == {"rev-a", "rev-b"}


def test_partial_source_failure_keeps_completed_source_and_retry_finishes_remaining(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, synthetic_media,
):
    bindings = _bindings(tmp_path)
    index_root = tmp_path / "index"
    original_probe = indexer.probe_stream

    def fail_b(path: Path):
        if Path(path).name == "b.mp4":
            raise RuntimeError("synthetic probe failure")
        return original_probe(path)

    monkeypatch.setattr(indexer, "probe_stream", fail_b)
    first = run_multi_source(_request(bindings, index_root, "run-3/attempt-1"))
    assert first.complete is False
    assert {source.revision_id: source.disposition for source in first.sources} == {
        "rev-a": "INDEXED", "rev-b": "FAILED",
    }
    assert {hit.source_revision_id for hit in first.hits} == {"rev-a"}

    monkeypatch.setattr(indexer, "probe_stream", original_probe)
    second = run_multi_source(_request(bindings, index_root, "run-3/attempt-2"))
    assert second.complete is True
    assert {source.revision_id: source.disposition for source in second.sources} == {
        "rev-a": "SKIPPED_UNCHANGED", "rev-b": "INDEXED",
    }
    assert len(synthetic_media) == 2
    assert {hit.source_revision_id for hit in second.hits} == {"rev-a", "rev-b"}


def test_conflicting_revision_or_duplicate_content_fails_before_indexing(tmp_path: Path):
    bindings = _bindings(tmp_path)
    same_revision = inventory_source(
        bindings[0].source_path, tmp_path / "same-revision",
        _policy("rev-b", "duplicate"), revision_id="rev-b",
    )
    with pytest.raises(ValueError, match="DUPLICATE_SOURCE_REVISION"):
        run_multi_source(_request((bindings[0], same_revision), tmp_path / "index", "run-4/a"))

    alias_path = tmp_path / "same-bytes-different-location.mp4"
    alias_path.write_bytes(bindings[0].source_path.read_bytes())
    duplicate_content = inventory_source(
        alias_path, tmp_path / "duplicate-content",
        _policy("rev-c", "third"), revision_id="rev-c",
    )
    with pytest.raises(ValueError, match="AMBIGUOUS_DUPLICATE_CONTENT"):
        run_multi_source(_request((bindings[0], duplicate_content), tmp_path / "index-2", "run-4/b"))


def test_existing_index_location_cannot_be_rebound_to_another_revision(
    tmp_path: Path, synthetic_media,
):
    binding = _bindings(tmp_path)[0]
    index_root = tmp_path / "index"
    assert run_multi_source(_request((binding,), index_root, "run-4/attempt-1")).complete
    rebound = inventory_source(
        binding.source_path, tmp_path / "rebound",
        _policy("rev-rebound", "rebound"), revision_id="rev-rebound",
    )
    with pytest.raises(ValueError, match="AMBIGUOUS_PERSISTED_SOURCE_BINDING"):
        run_multi_source(_request((rebound,), index_root, "run-4/attempt-2"))


def test_stale_or_policy_mismatched_binding_fails_closed(tmp_path: Path):
    bindings = _bindings(tmp_path)
    source = bindings[0].source_path
    source.write_bytes(source.read_bytes() + b"changed")
    with pytest.raises(ValueError, match="SOURCE_DIGEST_MISMATCH"):
        run_multi_source(_request(bindings, tmp_path / "index", "run-5/a"))

    source = bindings[0].source_path
    source.write_bytes(b"synthetic source b")
    mismatched_policy = _policy("rev-other", "other")
    mismatched_inventory = replace(bindings[0].inventory, policy_decision=mismatched_policy)
    mismatched_binding = replace(bindings[0], inventory=mismatched_inventory)
    with pytest.raises(ValueError, match="SOURCE_POLICY_REVISION_MISMATCH"):
        run_multi_source(_request((mismatched_binding,), tmp_path / "index-2", "run-5/b"))

    expired_policy = replace(bindings[0].inventory.policy_decision, expires_at="2000-01-01T00:00:00Z")
    expired_inventory = replace(bindings[0].inventory, policy_decision=expired_policy)
    expired_binding = replace(bindings[0], inventory=expired_inventory)
    with pytest.raises(ValueError, match="SOURCE_POLICY_NOT_EFFECTIVE_ALLOW"):
        run_multi_source(_request((expired_binding,), tmp_path / "index-3", "run-5/c"))


def test_index_sources_cli_emits_machine_readable_provenance(
    tmp_path: Path, synthetic_media, capsys: pytest.CaptureFixture[str],
):
    from vip_fvs.cli import main

    sources = []
    for binding in _bindings(tmp_path):
        sources.append({
            "source_path": str(binding.source_path),
            "revision_id": binding.revision_id,
            "policy_decision": binding.inventory.policy_decision.to_dict(),
        })
    manifest = tmp_path / "sources.json"
    manifest.write_text(json.dumps({"sources": sources}), encoding="utf-8")

    status = main([
        "index-sources", "--sources", str(manifest), "--index-root", str(tmp_path / "cli-index"),
        "--run-dir", str(tmp_path / "cli-run"), "--query", "synthetic query",
        "--invocation-ref", "cli-run/attempt-1", "--fake-embedder",
    ])

    output = json.loads(capsys.readouterr().out)
    assert status == 0
    assert output["complete"] is True
    assert {item["source_revision_id"] for item in output["hits"]} == {"rev-a", "rev-b"}
    assert (tmp_path / "cli-run" / "multisource-result.json").is_file()
