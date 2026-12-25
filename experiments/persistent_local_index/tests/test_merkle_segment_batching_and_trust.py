"""Schema v3 multi-source batch commit and fail-closed trust gate tests."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Sequence

import pytest

import persistent_local_index.indexer as indexer
from persistent_local_index.model_space import GenerationSpec, SemanticSpace
from persistent_local_index.storage import generation_paths
from vip_fvs.multi_source_index import index_multi_source_manifest
from vip_fvs.multi_source_lifecycle import reconcile_multi_source_index
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry

from merkle_segment_test_helpers import (
    SyntheticTrustedSession,
    attest_latest,
    deterministic_embed,
    make_space,
    make_v3_spec,
    patch_synthetic_media_and_session,
)


class _V3BatchEngine(PersistentLocalSemanticIndexEngine):
    def __init__(self, v3_spec: GenerationSpec, batch_calls: list[list[Path]]):
        self._v3_spec = v3_spec
        self._batch_calls = batch_calls
        self.base_attestation: str | None = None

    def build_generation_spec(self, _space: SemanticSpace) -> GenerationSpec:
        return self._v3_spec

    def index_sources_batch(
        self,
        input_paths: Sequence[Path],
        index_root: Path,
        spec: GenerationSpec,
        image_embedder,
        **kwargs,
    ):
        self._batch_calls.append(list(input_paths))
        return indexer.index_sources_batch(
            input_paths,
            index_root,
            spec,
            image_embedder,
            base_attestation_sha256=kwargs.get("base_attestation_sha256") or self.base_attestation,
            execution_authorization_ref=kwargs.get("execution_authorization_ref") or "auth-batch",
        )


def _make_manifest_entry(path: Path, rev: str) -> SourceManifestEntry:
    return SourceManifestEntry(
        revision_id=rev,
        content_id=f"content:{rev}",
        source_path=path,
        source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        selected_stream_index=0,
        selection_source="synthetic",
        inventory_digest="1" * 64,
        policy_decision_ref="policy-1",
        custody_state="PRESERVED",
    )


def _write_video_entries(tmp_path: Path, specs: Sequence[tuple[str, bytes, str]]) -> tuple[SourceManifestEntry, ...]:
    entries = []
    for name, payload, rev in specs:
        path = tmp_path / name
        path.write_bytes(payload)
        entries.append(_make_manifest_entry(path, rev))
    return tuple(entries)


def test_multi_source_manifest_and_reconciliation_execute_single_merkle_commit(
    tmp_path: Path, monkeypatch
):
    patch_synthetic_media_and_session(monkeypatch, frames_per_video=2)
    space = make_space(dim=16)
    v3_spec = make_v3_spec(dim=16)
    session = SyntheticTrustedSession(space, lambda p: deterministic_embed(p, dim=16))
    batch_calls: list[list[Path]] = []
    engine = _V3BatchEngine(v3_spec, batch_calls)
    root = tmp_path / "index"

    m1_entries = _write_video_entries(
        tmp_path, [("a.mp4", b"file-a", "r1"), ("b.mp4", b"file-b", "r2"), ("c.mp4", b"file-c", "r3")]
    )
    m1 = MultiSourceManifest(m1_entries, hashlib.sha256(b"manifest-1").hexdigest())
    res1 = index_multi_source_manifest(
        m1, index_root=root, engine=engine, semantic_space=space,
        image_embedder=session, authorize_source=lambda _e: True,
    )
    assert [r.disposition for r in res1.results] == ["INDEXED", "INDEXED", "INDEXED"]
    assert len(batch_calls) == 1 and len(batch_calls[0]) == 3

    paths = generation_paths(root / "generations" / v3_spec.generation_id)
    assert len(list((paths.root / "provenance" / "receipts").glob("*.json"))) == 1
    _, att1 = attest_latest(paths)
    engine.base_attestation = att1

    extra = _write_video_entries(tmp_path, [("d.mp4", b"file-d", "r4"), ("e.mp4", b"file-e", "r5")])
    m2 = MultiSourceManifest(m1.entries + extra, hashlib.sha256(b"manifest-2").hexdigest())
    rec = reconcile_multi_source_index(
        m1, m2, index_root=root, engine=engine, semantic_space=space,
        image_embedder=session, authorize_source=lambda _e: True,
    )
    assert [d.disposition for d in rec.dispositions if d.kind == "ADDED"] == ["INDEXED", "INDEXED"]
    assert len(batch_calls) == 2 and len(batch_calls[1]) == 2
    assert len(list((paths.root / "provenance" / "receipts").glob("*.json"))) == 2


def test_schema_v3_rejects_unissued_session_and_missing_authorization_without_mutation(
    tmp_path: Path, monkeypatch
):
    spec = make_v3_spec(dim=16)
    root = tmp_path / "index"
    v1 = tmp_path / "clip1.mp4"
    v1.write_bytes(b"video-payload")

    with pytest.raises(ValueError, match="AUTHENTIC_SESSION_NOT_LOADER_ISSUED"):
        indexer.index_inputs(
            v1, root, spec, lambda paths: deterministic_embed(paths, dim=16),
            execution_authorization_ref="auth-1",
        )
    assert not root.exists()

    session = SyntheticTrustedSession(spec.space, lambda p: deterministic_embed(p, dim=16))
    with pytest.raises(ValueError, match="AUTHENTIC_SESSION_NOT_LOADER_ISSUED"):
        indexer.index_inputs(v1, root, spec, session, execution_authorization_ref="auth-1")
    assert not root.exists()

    patch_synthetic_media_and_session(monkeypatch, frames_per_video=2)
    with pytest.raises(ValueError, match="EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED"):
        indexer.index_inputs(v1, root, spec, session, execution_authorization_ref=None)
    assert not root.exists()

    other_space = make_space(dim=32)
    other_session = SyntheticTrustedSession(other_space, lambda p: deterministic_embed(p, dim=32))
    with pytest.raises(ValueError, match="AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH"):
        indexer.index_inputs(v1, root, spec, other_session, execution_authorization_ref="auth-1")
    assert not root.exists()
