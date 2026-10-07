"""Read-only query projection from multi-source hits to exact manifest entries."""
from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Sequence

import numpy as np
import pytest

from vip_fvs.semantic_index import GenerationSpec, SearchHit, SemanticSpace
from vip_fvs.source_adapter import (
    MultiSourceManifest, SourceManifestEntry, _manifest_body,
    _canonical_manifest_bytes, save_multi_source_manifest,
)


def _space() -> SemanticSpace:
    return SemanticSpace(
        model_identity="fixture-model", frozen_revision="fixture-r1",
        weights_sha256="1" * 64, processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="padding=max_length", embedding_dim=2,
        dtype="float32", normalization="l2",
    )


def _entry(path: Path, revision: str, digest: str, content: str) -> SourceManifestEntry:
    return SourceManifestEntry(
        revision_id=revision, content_id=content, source_path=path,
        source_sha256=digest, selected_stream_index=0, selection_source="fixture",
        inventory_digest="4" * 64, policy_decision_ref="policy:fixture",
        custody_state="LOCAL_FIXTURE",
    )


def _manifest(*entries: SourceManifestEntry) -> MultiSourceManifest:
    ordered = tuple(sorted(entries, key=lambda entry: (entry.revision_id.encode(), str(entry.source_path).encode())))
    digest = hashlib.sha256(_canonical_manifest_bytes(_manifest_body(ordered))).hexdigest()
    return MultiSourceManifest(ordered, digest)


class CountingEngine:
    def __init__(self, hits: Sequence[SearchHit]):
        from persistent_local_index.model_space import build_generation_spec
        self.spec = build_generation_spec(_space())
        self.hits = tuple(hits)
        self.index_calls = []
        self.query_calls = []

    def build_generation_spec(self, space):
        assert space == _space()
        return self.spec

    def index_source(self, *args):
        self.index_calls.append(args)
        raise AssertionError("query-multi must never index")

    def query(self, index_root, spec, texts, text_embedder, *, top_k):
        self.query_calls.append((Path(index_root), spec, tuple(texts), text_embedder, top_k))
        return {text: tuple(dataclasses.replace(hit, query=text) for hit in self.hits) for text in texts}


def _runtime(image_calls=None):
    from vip_fvs.local_semantic import checked_runtime
    return checked_runtime(
        image_embedder=lambda paths: (image_calls.append(tuple(paths)) if image_calls is not None else None)
        or np.ones((len(paths), 2), dtype=np.float32),
        text_embedder=lambda texts: np.ones((len(texts), 2), dtype=np.float32),
        semantic_space=_space(), fake=True, runtime_identity="fixture-runtime",
    )


def _hit(path: Path, digest: str, *, query="harbor", rank=1, pts=9000):
    return SearchHit(
        query=query, rank=rank, score=0.875, row_id=7,
        source_path=str(path), source_sha256=digest, pts=pts,
        timebase_num=1, timebase_den=90000,
        timestamp_human="00:00:00.100", thumbnail_path=None,
        thumbnail_status="MISSING",
    )


def _retrieve(manifest, engine, index_root, runtime=None, query="harbor"):
    from vip_fvs.multi_source_retrieval import retrieve_multi_source
    runtime = runtime or _runtime()
    return retrieve_multi_source(
        manifest, index_root=index_root, query=query, runtime=runtime,
        semantic_space=runtime.semantic_space, engine=engine, top_k=5,
    )


def test_multi_source_query_returns_ranked_candidates_bound_to_exact_manifest_revision_and_digest(tmp_path):
    path = tmp_path / "source-a.mp4"
    manifest = _manifest(_entry(path, "rev-a", "a" * 64, "content-a"))
    engine = CountingEngine((_hit(path, "a" * 64),))
    result = _retrieve(manifest, engine, tmp_path / "index")
    candidate = result.candidates[0]
    assert (candidate.rank, candidate.revision_id, candidate.content_id) == (1, "rev-a", "content-a")
    assert candidate.source_locator == str(path)
    assert candidate.source_sha256 == "a" * 64
    assert result.manifest_digest == manifest.manifest_digest
    assert candidate.generation_id == engine.spec.generation_id
    assert candidate.space_id == engine.spec.space_id


@pytest.mark.parametrize("hit_path,hit_digest", [
    ("outside", "a" * 64), ("entry", "b" * 64),
])
def test_hit_outside_manifest_or_path_digest_mismatch_refuses(tmp_path, hit_path, hit_digest):
    path = tmp_path / "source-a.mp4"
    manifest = _manifest(_entry(path, "rev-a", "a" * 64, "content-a"))
    actual_path = tmp_path / "outside.mp4" if hit_path == "outside" else path
    engine = CountingEngine((_hit(actual_path, hit_digest),))
    with pytest.raises(ValueError, match="MANIFEST_HIT_UNBOUND"):
        _retrieve(manifest, engine, tmp_path / "index")


def test_duplicate_digest_at_two_paths_resolves_by_exact_locator_without_collapsing_occurrence_identity(tmp_path):
    one, two = tmp_path / "one.mp4", tmp_path / "two.mp4"
    manifest = _manifest(_entry(one, "rev-one", "a" * 64, "content-one"),
                         _entry(two, "rev-two", "a" * 64, "content-two"))
    result = _retrieve(manifest, CountingEngine((_hit(two, "a" * 64),)), tmp_path / "index")
    assert len(result.candidates) == 1
    assert result.candidates[0].revision_id == "rev-two"
    assert result.candidates[0].content_id == "content-two"


def test_candidates_are_matched_nonbinding_and_preserve_pts_timebase_as_locator_only(tmp_path):
    path = tmp_path / "source.mp4"
    manifest = _manifest(_entry(path, "rev-a", "a" * 64, "content-a"))
    candidate = _retrieve(manifest, CountingEngine((_hit(path, "a" * 64, pts=12345),)), tmp_path / "i").candidates[0]
    assert candidate.evidence_class == "MATCHED"
    assert candidate.binding_eligible is False
    assert candidate.source_sample_pts == 12345
    assert (candidate.timebase_num, candidate.timebase_den) == (1, 90000)
    assert not hasattr(candidate, "source_pts_interval")
    assert "MEASURED" not in candidate.evidence_class


def test_query_multi_is_read_only_and_never_indexes_decodes_probes_image_embeds_refines_or_renders(tmp_path):
    path = tmp_path / "source.mp4"
    path.write_bytes(b"do not read or mutate during query")
    before = path.read_bytes()
    engine = CountingEngine((_hit(path, "a" * 64),))
    image_calls = []
    result = _retrieve(_manifest(_entry(path, "rev-a", "a" * 64, "content-a")), engine,
                       tmp_path / "index", runtime=_runtime(image_calls))
    assert result.candidates
    assert engine.index_calls == []
    assert len(engine.query_calls) == 1
    assert callable(engine.query_calls[0][3])
    assert image_calls == []
    assert path.read_bytes() == before


def test_query_multi_cli_requires_manifest_not_source_path_and_emits_deterministic_json(tmp_path, monkeypatch, capsys):
    from vip_fvs import cli
    parser = cli._parser()
    args = parser.parse_args(["query-multi", "--manifest", str(tmp_path / "manifest.json"),
                              "--query", "harbor", "--index-root", str(tmp_path / "index"),
                              "--fake-embedder"])
    assert args.command == "query-multi"
    assert args.manifest.endswith("manifest.json")
    assert not hasattr(args, "source")
    with pytest.raises(SystemExit):
        parser.parse_args(["query-multi", "--query", "harbor", "--index-root", "index", "--fake-embedder"])

    path = tmp_path / "source.mp4"
    manifest_path = tmp_path / "manifest.json"
    manifest = _manifest(_entry(path, "rev-a", "a" * 64, "content-a"))
    save_multi_source_manifest(manifest, manifest_path)
    engine = CountingEngine((_hit(path, "a" * 64),))
    runtime = _runtime()
    monkeypatch.setattr(cli, "_product_runtime", lambda _args, index_operation: (runtime, None))
    from vip_fvs import semantic_index
    monkeypatch.setattr(semantic_index, "PersistentLocalSemanticIndexEngine", lambda: engine)
    argv = ["query-multi", "--manifest", str(manifest_path), "--query", "harbor",
            "--index-root", str(tmp_path / "index"), "--fake-embedder"]
    assert cli.main(argv) == 0
    first = capsys.readouterr().out
    assert cli.main(argv) == 0
    second = capsys.readouterr().out
    assert first == second
    assert json.loads(first)["candidates"][0]["evidence_class"] == "MATCHED"
    assert engine.index_calls == []


def test_repeated_queries_preserve_generation_space_identity_and_do_not_mutate_index(tmp_path):
    path = tmp_path / "source.mp4"
    manifest = _manifest(_entry(path, "rev-a", "a" * 64, "content-a"))
    engine = CountingEngine((_hit(path, "a" * 64),))
    root = tmp_path / "index"
    before = sorted(str(p.relative_to(tmp_path)) for p in tmp_path.rglob("*"))
    first, second = _retrieve(manifest, engine, root), _retrieve(manifest, engine, root)
    after = sorted(str(p.relative_to(tmp_path)) for p in tmp_path.rglob("*"))
    assert (first.generation_id, first.space_id) == (second.generation_id, second.space_id)
    assert first == second
    assert len(engine.query_calls) == 2
    assert engine.index_calls == []
    assert before == after


def test_duplicate_query_text_is_deduplicated_and_engine_hit_order_is_preserved(tmp_path):
    path = tmp_path / "source.mp4"
    manifest = _manifest(_entry(path, "rev-a", "a" * 64, "content-a"))
    hits = (_hit(path, "a" * 64, rank=1), _hit(path, "a" * 64, rank=2, pts=18000))
    engine = CountingEngine(hits)
    result = _retrieve(manifest, engine, tmp_path / "index", query=["harbor", "harbor"])
    assert engine.query_calls[0][2] == ("harbor",)
    assert [candidate.rank for candidate in result.candidates] == [1, 2]
    assert [candidate.source_sample_pts for candidate in result.candidates] == [9000, 18000]
