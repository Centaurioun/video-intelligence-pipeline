"""Contract tests for manifest-bound, read-only multi-source retrieval."""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Sequence

import numpy as np
import pytest

from vip_fvs.semantic_index import GenerationSpec, IndexSummary, SearchHit, SemanticSpace
from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry


def _space() -> SemanticSpace:
    return SemanticSpace(
        model_identity="fixture-model", frozen_revision="fixture-r1",
        weights_sha256="1" * 64, processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="padding=max_length", embedding_dim=2,
        dtype="float32", normalization="l2",
    )


class QueryEngine:
    """Deterministic index seam fixture; query can return controlled hits."""

    def __init__(self, hits: Sequence[SearchHit] | None = None, *, spec=None) -> None:
        from persistent_local_index.model_space import build_generation_spec

        self.spec = spec or build_generation_spec(_space())
        self.hits = tuple(hits or ())
        self.index_calls: list[tuple] = []
        self.query_calls: list[tuple] = []

    def build_generation_spec(self, space: SemanticSpace) -> GenerationSpec:
        assert space == _space()
        return self.spec

    def index_source(self, input_path: Path, index_root: Path, spec: GenerationSpec, image_embedder):
        self.index_calls.append((input_path, index_root, spec, image_embedder))
        return IndexSummary(self.spec.generation_id, 1, 0, 0, 0, ())

    def query(self, index_root: Path, spec: GenerationSpec, texts, text_embedder, *, top_k: int):
        self.query_calls.append((Path(index_root), spec, tuple(texts), text_embedder, top_k))
        return {text: tuple(dataclasses.replace(hit, query=text) for hit in self.hits[:top_k])
                for text in texts}


class LocatedQueryEngine(QueryEngine):
    def __init__(self, hits: Sequence[SearchHit] | None = None, *, spec=None) -> None:
        super().__init__(hits, spec=spec)
        self.located_query_calls: list[tuple] = []

    def query_multi_locations(
        self, index_root, spec, texts, text_embedder, *, top_k: int,
        expected_attestation_sha256: str | None = None,
    ):
        self.located_query_calls.append(
            (Path(index_root), spec, tuple(texts), text_embedder, top_k,
             expected_attestation_sha256)
        )
        return {
            text: tuple(dataclasses.replace(hit, query=text) for hit in self.hits[:top_k])
            for text in texts
        }


class LocatedOnlyQueryEngine(LocatedQueryEngine):
    """Attested query fixture with no legacy query capability."""

    query = None


def _runtime():
    from vip_fvs.local_semantic import checked_runtime

    image_calls: list[tuple[Path, ...]] = []

    def image_embedder(paths: Sequence[Path]) -> np.ndarray:
        image_calls.append(tuple(paths))
        return np.ones((len(paths), 2), dtype=np.float32)

    def text_embedder(texts: Sequence[str]) -> np.ndarray:
        return np.ones((len(texts), 2), dtype=np.float32)

    runtime = checked_runtime(image_embedder=image_embedder, text_embedder=text_embedder,
                              semantic_space=_space(), fake=True,
                              runtime_identity="fixture-runtime")
    return runtime, image_calls


def _entry(path: Path, *, revision: str = "revision-a", content: str = "content-a",
           digest: str = "a" * 64) -> SourceManifestEntry:
    return SourceManifestEntry(
        revision_id=revision, content_id=content, source_path=path,
        source_sha256=digest, selected_stream_index=0,
        selection_source="explicit", inventory_digest="b" * 64,
        policy_decision_ref="policy-fixture", custody_state="synthetic",
    )


def _manifest(*entries: SourceManifestEntry) -> MultiSourceManifest:
    return MultiSourceManifest(tuple(sorted(entries, key=lambda e: (e.revision_id.encode(), str(e.source_path).encode()))), "c" * 64)


def _hit(path: Path, digest: str = "a" * 64, *, rank: int = 1, score: float = .875) -> SearchHit:
    return SearchHit(
        query="harbor", rank=rank, score=score, row_id=rank,
        source_path=str(path), source_sha256=digest, pts=9000 + rank,
        timebase_num=1, timebase_den=90000,
        timestamp_human="00:00:00.100", thumbnail_path=None,
        thumbnail_status="MISSING",
    )


@dataclasses.dataclass(frozen=True)
class TemporalSearchHit(SearchHit):
    temporal_interval_evidence: object | None = None


def _schema_v2_spec():
    from persistent_local_index.model_space import build_generation_spec

    return dataclasses.replace(
        build_generation_spec(_space()), schema_version=2,
        provenance_contract_version=1,
    )


def _retrieve(manifest, engine, runtime=None, top_k=5, **kwargs):
    from vip_fvs.multi_source_retrieval import retrieve_multi_source

    runtime = runtime or _runtime()[0]
    index_root = kwargs.pop("index_root", Path("synthetic-index"))
    return retrieve_multi_source(
        index_root, manifest, "harbor", runtime=runtime,
        semantic_space=runtime.semantic_space, engine=engine, top_k=top_k, **kwargs,
    )


def test_query_refuses_manifest_revision_mismatch_to_persisted_index_binding(tmp_path: Path):
    from tests.vip_fvs.fixtures.multi_source_indexing import canonical_manifest

    path = Path("/fixture/a.mp4")
    indexed_manifest = canonical_manifest((_entry(path, revision="revision-before"),))
    changed_manifest = canonical_manifest((_entry(path, revision="revision-after"),))
    engine = QueryEngine((_hit(path),))
    runtime = _runtime()[0]
    index_root = tmp_path / "index"
    index_root.mkdir()
    (index_root / ".vip_fvs_multi_source_binding.json").write_text(json.dumps({
        "schema_version": "vip_fvs.multi_source_index_binding.v1",
        "manifest_digest": indexed_manifest.manifest_digest,
        "generation_id": engine.spec.generation_id,
        "space_id": engine.spec.space_id,
    }), encoding="utf-8")

    with pytest.raises(ValueError, match="MULTI_SOURCE_MANIFEST_IDENTITY_MISMATCH"):
        _retrieve(changed_manifest, engine, runtime, index_root=index_root)

    assert engine.query_calls == []


def test_query_refuses_persistent_generation_without_manifest_binding(tmp_path: Path):
    path = Path("/fixture/a.mp4")
    manifest = _manifest(_entry(path))
    engine = QueryEngine((_hit(path),))
    index_root = tmp_path / "index"
    generation = index_root / "generations" / engine.spec.generation_id
    generation.mkdir(parents=True)
    (generation / "manifest.json").write_text("{}", encoding="utf-8")

    with pytest.raises(ValueError, match="MULTI_SOURCE_INDEX_BINDING_MISSING"):
        _retrieve(manifest, engine, index_root=index_root)

    assert engine.query_calls == []


def test_multi_source_query_returns_ranked_candidates_bound_to_exact_manifest_revision_and_digest():
    path_a, path_b = Path("/fixture/a.mp4"), Path("/fixture/b.mp4")
    entries = (_entry(path_a), _entry(path_b, revision="revision-b", content="content-b", digest="d" * 64))
    engine = QueryEngine((_hit(path_a, rank=1, score=.9), _hit(path_b, "d" * 64, rank=2, score=.7)))

    result = _retrieve(_manifest(*entries), engine)

    candidates = result.candidates
    assert [candidate.rank for candidate in candidates] == [1, 2]
    assert [(candidate.revision_id, candidate.content_id, candidate.source_sha256) for candidate in candidates] == [
        ("revision-a", "content-a", "a" * 64), ("revision-b", "content-b", "d" * 64),
    ]
    assert [candidate.source_path for candidate in candidates] == [str(path_a), str(path_b)]
    assert [candidate.score for candidate in candidates] == [.9, .7]
    assert [candidate.candidate_type for candidate in candidates] == ["POINT", "POINT"]


def test_qualified_native_interval_survives_retrieval_without_pts_conversion():
    from vip_fvs.multi_source_retrieval import NativeTemporalEvidence

    path = Path("/fixture/a.mp4")
    entry = dataclasses.replace(_entry(path), occurrence_id="occurrence-a",
                                occurrence_identity_state="VERIFIED")
    evidence = NativeTemporalEvidence(
        start_pts=9001, end_pts_exclusive=27001, timebase_num=1001,
        timebase_den=30000, source_revision_id=entry.revision_id,
        source_sha256=entry.source_sha256, occurrence_id=entry.occurrence_id,
        stream_index=0, generation_id=QueryEngine().spec.generation_id,
        space_id=QueryEngine().spec.space_id, provenance="RETRIEVAL_WINDOW",
    )
    hit = dataclasses.replace(_hit(path), stream_index=0)
    hit = TemporalSearchHit(**dataclasses.asdict(hit), temporal_interval_evidence=evidence)

    result = _retrieve(_manifest(entry), QueryEngine((hit,)))

    candidate = result.candidates[0]
    assert candidate.candidate_type == "INTERVAL"
    assert candidate.interval_availability == "AVAILABLE"
    assert (candidate.interval_start_pts, candidate.interval_end_pts_exclusive) == (9001, 27001)
    assert (candidate.interval_timebase_num, candidate.interval_timebase_den) == (1001, 30000)
    assert candidate.interval_provenance == "RETRIEVAL_WINDOW"


@pytest.mark.parametrize("evidence_changes", [
    {"start_pts": 27001, "end_pts_exclusive": 9001},
    {"timebase_num": 0},
    {"source_revision_id": "stale-revision"},
    {"source_sha256": "d" * 64},
    {"occurrence_id": "other-occurrence"},
    {"stream_index": 1},
    {"generation_id": "stale-generation"},
    {"space_id": "incompatible-space"},
    {"provenance": ["RETRIEVAL_WINDOW"]},
])
def test_unqualified_temporal_evidence_leaves_candidate_as_point(evidence_changes):
    from vip_fvs.multi_source_retrieval import NativeTemporalEvidence

    path = Path("/fixture/a.mp4")
    entry = dataclasses.replace(_entry(path), occurrence_id="occurrence-a",
                                occurrence_identity_state="VERIFIED")
    spec = QueryEngine().spec
    evidence = NativeTemporalEvidence(
        start_pts=9001, end_pts_exclusive=27001, timebase_num=1001,
        timebase_den=30000, source_revision_id=entry.revision_id,
        source_sha256=entry.source_sha256, occurrence_id=entry.occurrence_id,
        stream_index=0, generation_id=spec.generation_id,
        space_id=spec.space_id, provenance="EDITORIAL_BOUNDARY",
    )
    evidence = dataclasses.replace(evidence, **evidence_changes)
    hit = dataclasses.replace(_hit(path), stream_index=0)
    hit = TemporalSearchHit(**dataclasses.asdict(hit), temporal_interval_evidence=evidence)

    candidate = _retrieve(_manifest(entry), QueryEngine((hit,))).candidates[0]

    assert candidate.candidate_type == "POINT"
    assert candidate.interval_availability == "UNAVAILABLE"
    assert candidate.interval_start_pts is None


def test_missing_or_unverified_occurrence_keeps_interval_unavailable():
    from vip_fvs.multi_source_retrieval import NativeTemporalEvidence

    path = Path("/fixture/a.mp4")
    entry = _entry(path)
    spec = QueryEngine().spec
    evidence = NativeTemporalEvidence(
        start_pts=1, end_pts_exclusive=2, timebase_num=1, timebase_den=25,
        source_revision_id=entry.revision_id, source_sha256=entry.source_sha256,
        occurrence_id="unbound-occurrence", stream_index=0,
        generation_id=spec.generation_id, space_id=spec.space_id,
        provenance="RETRIEVAL_WINDOW",
    )
    hit = TemporalSearchHit(**dataclasses.asdict(_hit(path)), temporal_interval_evidence=evidence)

    candidate = _retrieve(_manifest(entry), QueryEngine((hit,))).candidates[0]

    assert candidate.candidate_type == "POINT"
    assert candidate.interval_availability == "UNAVAILABLE"


@pytest.mark.parametrize("hit", [
    _hit(Path("/outside/not-in-manifest.mp4")),
    _hit(Path("/fixture/a.mp4"), "e" * 64),
])
def test_hit_outside_manifest_or_path_digest_mismatch_refuses(hit: SearchHit):
    manifest = _manifest(_entry(Path("/fixture/a.mp4")))

    with pytest.raises((ValueError, RuntimeError), match="(?i)(manifest|provenance|locator|digest|binding)"):
        _retrieve(manifest, QueryEngine((hit,)))


@pytest.mark.parametrize("score", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_hit_score_is_rejected(score: float):
    path = Path("/fixture/a.mp4")
    with pytest.raises(ValueError, match="MULTI_SOURCE_HIT_SCORE_INVALID"):
        _retrieve(_manifest(_entry(path)), QueryEngine((_hit(path, score=score),)))


def test_duplicate_digest_at_two_paths_resolves_by_exact_locator_without_collapsing_occurrence_identity():
    path_a, path_b = Path("/fixture/occurrence-a.mp4"), Path("/fixture/occurrence-b.mp4")
    digest = "f" * 64
    manifest = _manifest(
        _entry(path_a, revision="revision-a", content="same-content", digest=digest),
        _entry(path_b, revision="revision-b", content="same-content", digest=digest),
    )
    engine = QueryEngine((_hit(path_b, digest, rank=1), _hit(path_a, digest, rank=2)))

    result = _retrieve(manifest, engine)

    assert [(c.revision_id, c.source_path) for c in result.candidates] == [
        ("revision-b", str(path_b)), ("revision-a", str(path_a)),
    ]
    assert result.candidates[0].content_id == result.candidates[1].content_id


def test_candidates_are_matched_nonbinding_and_preserve_pts_timebase_as_locator_only():
    path = Path("/fixture/a.mp4")
    candidate = _retrieve(_manifest(_entry(path)), QueryEngine((_hit(path),))).candidates[0]

    assert candidate.evidence_class == "MATCHED"
    assert candidate.binding_eligible is False
    assert candidate.source_sample_pts == 9001
    assert candidate.source_timebase_num == 1 and candidate.source_timebase_den == 90000
    assert not hasattr(candidate, "source_pts_interval")
    assert not hasattr(candidate, "frame_accurate_boundary")
    assert not hasattr(candidate, "editorial_decision")


def test_query_multi_is_read_only_and_never_indexes_decodes_probes_image_embeds_refines_or_renders(monkeypatch):
    path = Path("/fixture/a.mp4")
    engine = QueryEngine((_hit(path),))
    runtime, image_calls = _runtime()
    forbidden = ("index_local_source", "decode", "probe", "refine", "render")

    _retrieve(_manifest(_entry(path)), engine, runtime)

    assert engine.index_calls == []
    assert len(engine.query_calls) == 1
    assert image_calls == []
    assert engine.query_calls[0][3] is runtime.text_embedder
    assert all(not hasattr(engine, name) for name in forbidden)


def test_query_multi_cli_requires_manifest_not_source_path_and_emits_deterministic_json(monkeypatch, capsys, tmp_path: Path):
    import vip_fvs.cli as cli
    import vip_fvs.multi_source_retrieval as multi_source_retrieval
    import vip_fvs.semantic_index as semantic_index
    import vip_fvs.source_adapter as source_adapter
    from types import SimpleNamespace

    parser = cli._parser()
    args = parser.parse_args(["query-multi", "--manifest", "manifest.json", "--query", "harbor",
                              "--index-root", "index", "--fake-embedder"])
    assert args.command == "query-multi"
    assert args.manifest == "manifest.json"
    assert not hasattr(args, "source")

    candidate = {
        "query": "harbor", "rank": 1, "score": .875, "revision_id": "revision-a",
        "content_id": "content-a", "source_path": "/fixture/a.mp4", "source_sha256": "a" * 64,
        "generation_id": "generation-fixture", "space_id": "space-fixture",
        "source_sample_pts": 9001, "source_timebase_num": 1, "source_timebase_den": 90000,
        "timestamp_human": "00:00:00.100", "thumbnail_path": None,
        "thumbnail_status": "MISSING", "candidate_type": "POINT",
        "evidence_class": "MATCHED", "binding_eligible": False,
    }
    runtime = _runtime()[0]
    class FakeEngine:
        schema_version = 1

        def build_generation_spec(self, space):
            assert space == runtime.semantic_space
            return SimpleNamespace(schema_version=self.schema_version,
                                   generation_id="generation-fixture", space_id="space-fixture")

    monkeypatch.setattr(semantic_index, "PersistentLocalSemanticIndexEngine", FakeEngine)
    candidate_type = dataclasses.make_dataclass("FixtureCandidate", [(key, object) for key in candidate])
    result_type = dataclasses.make_dataclass(
        "FixtureResult", [("manifest_digest", str), ("generation_id", str),
                          ("space_id", str), ("candidates", tuple)], frozen=True,
    )
    monkeypatch.setattr(cli, "_product_runtime", lambda args, *, index_operation: (runtime, None))
    monkeypatch.setattr(source_adapter, "load_multi_source_manifest",
                        lambda path: _manifest(_entry(Path("/fixture/a.mp4"))))
    monkeypatch.setattr(multi_source_retrieval, "retrieve_multi_source", lambda *a, **k: result_type(
        "c" * 64, "generation-fixture", "space-fixture", (candidate_type(**candidate),),
    ))

    assert cli.main(["query-multi", "--manifest", str(tmp_path / "manifest.json"), "--query", "harbor",
                     "--index-root", "index", "--fake-embedder"]) == 0
    first = capsys.readouterr().out
    assert cli.main(["query-multi", "--manifest", str(tmp_path / "manifest.json"), "--query", "harbor",
                     "--index-root", "index", "--fake-embedder"]) == 0
    second = capsys.readouterr().out
    assert json.loads(first)["candidates"] == [candidate]
    assert first == second
    service_values = {
        **candidate, "selected_stream_index": 0,
        "stream_attribution_state": "NOT_OBSERVED",
        "occurrence_identity_state": "NOT_OBSERVED", "occurrence_id": None,
    }
    service_candidate_type = dataclasses.make_dataclass(
        "FixtureDiscoveryCandidate", [(key, object) for key in service_values]
    )
    service_calls = []
    monkeypatch.setattr(multi_source_retrieval, "retrieve_multi_source",
                        lambda *a, **k: (service_calls.append((a, k)) or result_type(
                            "c" * 64, "generation-fixture", "space-fixture",
                            (service_candidate_type(**service_values),),
                        )))
    assert cli.main(["query-multi", "--manifest", str(tmp_path / "manifest.json"), "--query", "harbor",
                     "--index-root", "index", "--fake-embedder", "--response-version", "discovery-v1"]) == 0
    public = json.loads(capsys.readouterr().out)
    assert public["response_version"] == "discovery-v1"
    assert public["candidates"][0]["candidate_ref"]
    assert "source_path" not in public["candidates"][0]
    assert "source_sha256" not in public["candidates"][0]
    assert len(service_calls) == 1
    FakeEngine.schema_version = 2
    assert cli.main(["query-multi", "--manifest", str(tmp_path / "manifest.json"), "--query", "harbor",
                     "--index-root", "index", "--fake-embedder", "--response-version", "discovery-v1"]) == 0
    refused = json.loads(capsys.readouterr().out)
    assert refused["status"] == "ERROR"
    assert refused["error_code"] == "GENERATION_ATTESTATION_REQUIRED"
    assert refused["candidates"] == []
    assert len(service_calls) == 1
    with pytest.raises(SystemExit):
        parser.parse_args(["query-multi", "--source", "source.mp4", "--query", "harbor", "--index-root", "index"])


def test_repeated_queries_preserve_generation_space_identity_and_do_not_mutate_index():
    path = Path("/fixture/a.mp4")
    engine = QueryEngine((_hit(path),))
    root = Path("synthetic-index")
    before = sorted(str(p) for p in root.rglob("*")) if root.exists() else []

    first = _retrieve(_manifest(_entry(path)), engine)
    second = _retrieve(_manifest(_entry(path)), engine)

    assert first == second
    assert first.generation_id == second.generation_id == engine.spec.generation_id
    assert first.space_id == second.space_id == engine.spec.space_id
    assert engine.index_calls == []
    assert len(engine.query_calls) == 2
    after = sorted(str(p) for p in root.rglob("*")) if root.exists() else []
    assert after == before


def test_verified_multi_occurrence_expansion_preserves_all_occurrences_in_stable_order():
    digest = "f" * 64
    entries = tuple(
        dataclasses.replace(
            _entry(Path(f"/fixture/occurrence-{i}.mp4"), revision=f"revision-{i}",
                   content="same-content", digest=digest),
            occurrence_id=f"occurrence-{i}",
            occurrence_identity_state="VERIFIED",
        )
        for i in range(7)
    )
    manifest = _manifest(*entries)
    registered_locations = tuple(str(entry.source_path) for entry in manifest.entries)
    hit_values = dataclasses.asdict(_hit(Path(registered_locations[0]), digest))
    hit_values.update(source_path=None, registered_locations=registered_locations, stream_index=0)
    hit_type = dataclasses.make_dataclass(
        "MultiLocationSearchHit", [(name, object) for name in hit_values]
    )
    engine = QueryEngine((hit_type(**hit_values),))

    first = _retrieve(
        manifest, engine, top_k=3, allow_verified_multi_occurrence_attribution=True
    )
    second = _retrieve(
        manifest, engine, top_k=3, allow_verified_multi_occurrence_attribution=True
    )

    assert len(first.candidates) == 7
    assert [candidate.occurrence_id for candidate in first.candidates] == [
        f"occurrence-{i}" for i in range(7)
    ]
    assert [candidate.rank for candidate in first.candidates] == list(range(1, 8))
    assert [candidate.query for candidate in first.candidates] == ["harbor"] * 7
    assert [candidate.score for candidate in first.candidates] == [.875] * 7
    assert first.candidates == second.candidates


def test_schema_v2_without_expected_attestation_refuses_before_legacy_query():
    path = Path("/fixture/a.mp4")
    engine = QueryEngine((_hit(path),), spec=_schema_v2_spec())

    with pytest.raises(ValueError, match="GENERATION_ATTESTATION_REQUIRED"):
        _retrieve(_manifest(_entry(path)), engine)

    assert engine.query_calls == []


def test_expected_attestation_uses_located_query_without_occurrence_expansion():
    path = Path("/fixture/a.mp4")
    engine = LocatedQueryEngine((_hit(path),), spec=_schema_v2_spec())
    attestation = "d" * 64

    result = _retrieve(
        _manifest(_entry(path)), engine, expected_attestation_sha256=attestation
    )

    assert [candidate.source_path for candidate in result.candidates] == [str(path)]
    assert len(engine.located_query_calls) == 1
    assert engine.located_query_calls[0][-1] == attestation
    assert engine.query_calls == []


def test_attested_query_accepts_engine_without_legacy_query():
    path = Path("/fixture/a.mp4")
    engine = LocatedOnlyQueryEngine((_hit(path),), spec=_schema_v2_spec())

    result = _retrieve(
        _manifest(_entry(path)), engine, expected_attestation_sha256="d" * 64
    )

    assert [candidate.source_path for candidate in result.candidates] == [str(path)]
    assert len(engine.located_query_calls) == 1


def test_schema_v2_without_located_query_engine_fails_before_legacy_query():
    path = Path("/fixture/a.mp4")
    engine = QueryEngine((_hit(path),), spec=_schema_v2_spec())

    with pytest.raises(ValueError, match="ATTESTED_QUERY_PATH_REQUIRED"):
        _retrieve(
            _manifest(_entry(path)), engine,
            expected_attestation_sha256="d" * 64,
        )

    assert engine.query_calls == []


def test_attested_located_query_refuses_multiple_locations_without_expansion():
    path_a, path_b = Path("/fixture/a.mp4"), Path("/fixture/b.mp4")
    digest = "f" * 64
    manifest = _manifest(
        _entry(path_a, revision="revision-a", digest=digest),
        _entry(path_b, revision="revision-b", digest=digest),
    )
    hit_values = dataclasses.asdict(_hit(path_a, digest))
    hit_values.update(source_path=None, registered_locations=(str(path_a), str(path_b)))
    hit_type = dataclasses.make_dataclass(
        "AmbiguousLocatedSearchHit", [(name, object) for name in hit_values]
    )
    engine = LocatedQueryEngine((hit_type(**hit_values),), spec=_schema_v2_spec())

    with pytest.raises(ValueError, match="SOURCE_OCCURRENCE_AMBIGUOUS"):
        _retrieve(
            manifest, engine, expected_attestation_sha256="d" * 64
        )

    assert engine.query_calls == []

