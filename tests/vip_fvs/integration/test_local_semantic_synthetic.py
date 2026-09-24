"""Synthetic local-semantic acceptance seams with a persistent lifecycle."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from gate0.policy import PolicyDecision, PolicyDenied
from vip_fvs import retrieval_adapter as adapter
from vip_fvs.local_semantic import (
    fake_runtime,
    index_local_semantic,
    search_local_semantic,
)
from vip_fvs.source_adapter import inventory_source


def _discovery_policy(revision: str = "rev-synthetic") -> PolicyDecision:
    return PolicyDecision(
        policy_decision_id="policy_synthetic_local_semantic",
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


def test_injected_embedder_synthetic_query_is_explicitly_non_fake(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Injected deterministic vectors prove the seam without model/media I/O."""
    source = tmp_path / "synthetic.source.json"
    source.write_bytes(b'{"synthetic": true, "frames": [0, 1]}')
    binding = inventory_source(
        source, tmp_path / "inventory", _discovery_policy(), revision_id="rev-synthetic"
    )
    calls: dict[str, object] = {}
    expected = adapter.SearchHit(
        query="needle", rank=0, score=1.0, row_id=0,
        source_path=str(source), source_sha256=b"synthetic".hex().ljust(64, "0"),
        pts=0, timebase_num=1, timebase_den=1, timestamp_human="00:00:00",
        thumbnail_path=None, thumbnail_status="NOT_REQUESTED",
    )

    def injected_image(paths):
        calls["image_paths"] = tuple(paths)
        return np.ones((len(paths), 768), dtype=np.float32)

    def injected_text(texts):
        calls["texts"] = tuple(texts)
        return np.ones((len(texts), 768), dtype=np.float32)

    def no_media_index(path, root, spec, image_embedder, *, source_revision_id=None):
        calls["index"] = (Path(path), Path(root), spec)
        # The injected function is exercised, but no decoder or media bytes
        # are touched by this acceptance seam.
        image_embedder((Path("synthetic-frame-placeholder"),))

    def in_memory_query(root, spec, texts, text_embedder, *, top_k):
        text_embedder(texts)
        calls["query"] = (Path(root), spec, tuple(texts), top_k)
        return {texts[0]: (expected,)}

    monkeypatch.setattr(adapter, "index_inputs", no_media_index)
    monkeypatch.setattr(adapter, "query_generation", in_memory_query)

    result = adapter.retrieve(
        binding,
        "needle",
        tmp_path / "index",
        fake_embedder=False,
        image_embedder=injected_image,
        text_embedder=injected_text,
        semantic_space=adapter.fake_semantic_space(),
        invocation_ref="synthetic-local/attempt-1",
    )

    assert result.fake_embedder_used is False
    assert result.invocation_ref == "synthetic-local/attempt-1"
    assert result.hits == (expected,)
    assert calls["image_paths"] == (Path("synthetic-frame-placeholder"),)
    assert calls["texts"] == ("needle",)
    assert calls["index"][0] == source  # type: ignore[index]
    assert calls["query"][3] == 5  # type: ignore[index]


def test_processing_authorization_cannot_be_used_for_synthetic_discovery(
    tmp_path: Path,
) -> None:
    """A missing/incorrect discovery authorization fails before retrieval."""
    source = tmp_path / "synthetic.source.json"
    source.write_bytes(b'{"synthetic": true}')
    processing_policy = PolicyDecision(
        policy_decision_id="policy_processing_only",
        revision_scope=("rev-synthetic",),
        purpose="PROCESS",
        sensitivity_consent="SYNTHETIC",
        allowed_artifact_types=("source_manifest",),
        provider_model_boundary="local_only",
        retention_class="SOURCE_REFERENCE",
        expires_at="2099-01-01T00:00:00Z",
        revocation_ref=None,
        egress_manifest_digest="a" * 64,
        decision="ALLOW",
        effective_at_use=True,
    )
    with pytest.raises(PolicyDenied, match="discovery policy purpose mismatch"):
        inventory_source(
            source,
            tmp_path / "inventory-denied",
            processing_policy,
            revision_id="rev-synthetic",
        )


def test_product_api_persists_reopens_and_skips_unchanged_source(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Exercise product APIs through real storage/search with synthetic frames."""
    from persistent_local_index import indexer
    from persistent_local_index.media import SampledFrame, StreamInfo

    source = tmp_path / "synthetic.media"
    source.write_bytes(b"synthetic immutable source bytes")
    source_digest = __import__("hashlib").sha256(source.read_bytes()).hexdigest()
    index_root = tmp_path / "index"
    runtime = fake_runtime()
    sampled: list[Path] = []

    def probe(_path: Path) -> StreamInfo:
        return StreamInfo(
            stream_index=0, codec="synthetic", width=16, height=16,
            timebase_num=1, timebase_den=90_000, duration_seconds=1.0,
        )

    def sample(_path: Path, _stream: StreamInfo, staging: Path):
        staging.mkdir(parents=True, exist_ok=True)
        frame = staging / "frame.jpg"
        frame.write_bytes(b"synthetic frame")
        sampled.append(frame)
        return [SampledFrame(
            pts=45_000, pts_time=0.5, timebase_num=1, timebase_den=90_000,
            timestamp_human="00:00:00.500", image_path=frame,
        )]

    def thumbnail(_frame: Path, target: Path) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"synthetic thumbnail")

    monkeypatch.setattr(indexer, "probe_stream", probe)
    monkeypatch.setattr(indexer, "sample_one_pass", sample)
    monkeypatch.setattr(indexer, "make_thumbnail", thumbnail)
    binding = {"source_path": source, "revision_id": "revision-lifecycle-1"}

    indexed = index_local_semantic(
        binding, index_root, runtime=runtime, invocation_ref="run-index/attempt-1"
    )
    assert indexed.invocation_ref == "run-index/attempt-1"
    assert indexed.source_revision_id == "revision-lifecycle-1"
    assert indexed.fake is True
    assert indexed.summary.indexed == 1
    assert len(sampled) == 1

    # Search goes through query_generation and opens the persisted generation.
    found = search_local_semantic(
        index_root, "synthetic query", runtime=runtime,
        invocation_ref="run-query/attempt-1",
    )
    assert found.invocation_ref == "run-query/attempt-1"
    assert found.generation_id == indexed.generation_id
    assert found.space_id == indexed.space_id
    assert found.source_revision_ids == ("revision-lifecycle-1",)
    assert len(found.hits) == 1
    hit = found.hits[0]
    assert hit.source_path == str(source)
    assert hit.source_sha256 == source_digest
    assert hit.source_revision_id == "revision-lifecycle-1"
    assert (hit.pts, hit.timebase_num, hit.timebase_den) == (45_000, 1, 90_000)
    assert hit.timestamp_human == "00:00:00.500"

    repeated = index_local_semantic(
        binding, index_root, runtime=runtime, invocation_ref="run-index/attempt-2"
    )
    assert repeated.summary.skipped == 1
    assert repeated.summary.indexed == 0
    assert len(sampled) == 1
    assert source.read_bytes() == b"synthetic immutable source bytes"
