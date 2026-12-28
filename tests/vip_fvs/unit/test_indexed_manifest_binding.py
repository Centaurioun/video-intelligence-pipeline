"""Unit and adversarial tests for IndexedMultiSourceManifest and call-scoped verification."""
from __future__ import annotations

import dataclasses
import json
import os
from pathlib import Path
from types import MappingProxyType
from typing import Sequence

import numpy as np
import pytest

from gate0.policy import PolicyDecision
from persistent_local_index import model_space
from persistent_local_index.search import LocatedSearchHit
from vip_fvs import _manifest_binding, local_semantic, multi_source_retrieval, source_adapter
from vip_fvs.reels_contracts import (
    MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    MULTI_SOURCE_STREAM_SELECTION_CONFLICT,
    OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
)
from vip_fvs.semantic_index import SearchHit, SemanticSpace


def _space() -> SemanticSpace:
    return SemanticSpace(
        model_identity="fixture-model",
        frozen_revision="fixture-r1",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="padding=max_length",
        embedding_dim=2,
        dtype="float32",
        normalization="l2",
    )


def _runtime() -> local_semantic.CheckedLocalSemanticRuntime:
    def _embed(items: Sequence[object]) -> np.ndarray:
        return np.ones((len(items), 2), dtype=np.float32)

    return local_semantic.checked_runtime(
        image_embedder=_embed,
        text_embedder=_embed,
        semantic_space=_space(),
        fake=True,
        runtime_identity="fixture-runtime",
    )


def _policy(revisions: tuple[str, ...]) -> PolicyDecision:
    return PolicyDecision(
        policy_decision_id="pol_indexed_manifest",
        revision_scope=revisions,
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


def _build_duplicate_sources(tmp_path: Path) -> tuple[
    source_adapter.SourceBinding,
    source_adapter.SourceBinding,
    Path,
    Path,
]:
    media = tmp_path / "media"
    media.mkdir()
    p1 = media / "copy_a.mp4"
    p2 = media / "copy_b.mp4"
    p1.write_bytes(b"identical-clip-payload")
    p2.write_bytes(b"identical-clip-payload")
    b1 = source_adapter.inventory_source(
        p1,
        tmp_path / "inv1",
        _policy(("rev_1",)),
        occurrence_id="occ_alpha",
        revision_id="rev_1",
        selected_stream_index=0,
        now="2026-01-01T00:00:00Z",
        expected_egress_manifest_digest="a" * 64,
    )
    b2 = source_adapter.inventory_source(
        p2,
        tmp_path / "inv2",
        _policy(("rev_2",)),
        occurrence_id="occ_beta",
        revision_id="rev_2",
        selected_stream_index=0,
        now="2026-01-01T00:00:00Z",
        expected_egress_manifest_digest="a" * 64,
    )
    return b1, b2, tmp_path / "inv1" / "source_manifest.json", tmp_path / "inv2" / "source_manifest.json"


class _StubEngine:
    def __init__(self, spec, *, hits=(), located_hits=()) -> None:
        self._spec = spec
        self._hits = tuple(hits)
        self._located_hits = tuple(located_hits)
        self.query_calls = 0

    def build_generation_spec(self, space: SemanticSpace):
        return self._spec

    def index_source(self, *args, **kwargs):
        raise AssertionError("index_source must not be called")

    def query(self, *args, top_k):
        return self._run_query(self._hits, args[2], top_k)

    def query_multi_locations(self, *args, top_k):
        return self._run_query(self._located_hits, args[2], top_k)

    def _run_query(self, hits, texts, top_k):
        self.query_calls += 1
        return {
            text: tuple(dataclasses.replace(hit, query=text) for hit in hits[:top_k])
            for text in texts
        }


def test_indexed_manifest_is_immutable_and_validates_maps(tmp_path: Path) -> None:
    b1, b2, _, _ = _build_duplicate_sources(tmp_path)
    manifest = source_adapter.build_multi_source_manifest(
        (b1, b2), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    )
    indexed = source_adapter.index_multi_source_manifest(manifest)

    assert indexed.manifest is manifest
    assert indexed.manifest_digest == manifest.manifest_digest
    assert isinstance(indexed.entries_by_locator_and_sha256, MappingProxyType)
    assert isinstance(indexed.entries_by_sha256, MappingProxyType)
    assert indexed.find_entry(b1.source_path, b1.source_sha256) == manifest.entries[0]
    assert indexed.find_entry(b1.source_path / ".." / b1.source_path.name, b1.source_sha256) is None
    assert indexed.entries_for_sha256(b1.source_sha256) == manifest.entries

    with pytest.raises(dataclasses.FrozenInstanceError):
        indexed.manifest_digest = "0" * 64  # type: ignore[misc]
    with pytest.raises(TypeError):
        indexed.entries_by_sha256["0" * 64] = ()  # type: ignore[index]

    raw_loc = dict(indexed.entries_by_locator_and_sha256)
    raw_sha = dict(indexed.entries_by_sha256)
    copied = source_adapter.IndexedMultiSourceManifest(
        manifest=manifest,
        manifest_digest=manifest.manifest_digest,
        entries_by_locator_and_sha256=raw_loc,
        entries_by_sha256=raw_sha,
    )
    raw_loc.clear()
    raw_sha.clear()
    assert copied.find_entry(b1.source_path, b1.source_sha256) == manifest.entries[0]
    assert len(copied.entries_for_sha256(b1.source_sha256)) == 2


def test_indexed_manifest_rejects_tampered_digest_and_forged_maps(tmp_path: Path) -> None:
    b1, b2, _, _ = _build_duplicate_sources(tmp_path)
    valid = source_adapter.build_multi_source_manifest((b1, b2))
    synthetic_bad_digest = source_adapter.MultiSourceManifest(valid.entries, "c" * 64)

    with pytest.raises(TypeError, match="MultiSourceManifest"):
        source_adapter.IndexedMultiSourceManifest.from_manifest("not-a-manifest")  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="manifest digest mismatch"):
        source_adapter.IndexedMultiSourceManifest.from_manifest(synthetic_bad_digest)

    indexed = source_adapter.index_multi_source_manifest(valid)
    with pytest.raises(ValueError, match="manifest digest mismatch"):
        source_adapter.IndexedMultiSourceManifest(
            manifest=valid,
            manifest_digest="0" * 64,
            entries_by_locator_and_sha256=indexed.entries_by_locator_and_sha256,
            entries_by_sha256=indexed.entries_by_sha256,
        )

    with pytest.raises(ValueError, match="indexed manifest lookup maps mismatch"):
        source_adapter.IndexedMultiSourceManifest(
            manifest=valid,
            manifest_digest=valid.manifest_digest,
            entries_by_locator_and_sha256={},
            entries_by_sha256=indexed.entries_by_sha256,
        )

    with pytest.raises(ValueError, match="indexed manifest lookup maps mismatch"):
        source_adapter.IndexedMultiSourceManifest(
            manifest=valid,
            manifest_digest=valid.manifest_digest,
            entries_by_locator_and_sha256=indexed.entries_by_locator_and_sha256,
            entries_by_sha256={},
        )


def test_retrieve_multi_source_identical_for_plain_and_indexed_manifest(tmp_path: Path) -> None:
    b1, b2, sm1, sm2 = _build_duplicate_sources(tmp_path)
    m_v1 = source_adapter.build_multi_source_manifest((b1, b2))
    idx_v1 = source_adapter.index_multi_source_manifest(m_v1)

    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    single_hits = (
        SearchHit(
            query="q", rank=1, score=0.9, row_id=0,
            source_path=str(b2.source_path), source_sha256=b2.source_sha256,
            pts=100, timebase_num=1, timebase_den=25,
            timestamp_human="00:00:04.000", thumbnail_path=None, thumbnail_status="MISSING",
        ),
        SearchHit(
            query="q", rank=2, score=0.7, row_id=1,
            source_path=str(b1.source_path), source_sha256=b1.source_sha256,
            pts=200, timebase_num=1, timebase_den=25,
            timestamp_human="00:00:08.000", thumbnail_path=None, thumbnail_status="MISSING",
        ),
    )
    located_hits = (
        LocatedSearchHit(
            query="q", rank=1, score=0.85, row_id=5,
            source_path=None,
            registered_locations=(str(b1.source_path), str(b2.source_path)),
            source_sha256=b1.source_sha256,
            pts=50, timebase_num=1, timebase_den=25,
            timestamp_human="00:00:02.000", thumbnail_path=None, thumbnail_status="MISSING",
            stream_index=0,
        ),
    )
    engine = _StubEngine(spec, hits=single_hits, located_hits=located_hits)

    plain_default = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "idx", m_v1, ("q1", "q2"),
        runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=5,
    )
    indexed_default = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "idx", idx_v1, ("q1", "q2"),
        runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=5,
    )
    assert indexed_default == plain_default

    plain_multi = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "idx", m_v1, ("q1", "q2"),
        runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=5,
        allow_verified_multi_occurrence_attribution=True,
        source_manifest_paths=(sm1, sm2),
    )
    indexed_multi = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "idx", idx_v1, ("q1", "q2"),
        runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=5,
        allow_verified_multi_occurrence_attribution=True,
        source_manifest_paths=(sm1, sm2),
    )
    assert indexed_multi == plain_multi
    assert len(indexed_multi.candidates) == 4
    assert {c.occurrence_id for c in indexed_multi.candidates} == {"occ_alpha", "occ_beta"}


def test_retrieve_multi_source_rejects_tampered_indexed_manifest_before_engine(tmp_path: Path) -> None:
    b1, b2, _, _ = _build_duplicate_sources(tmp_path)
    m_v1 = source_adapter.build_multi_source_manifest((b1, b2))
    idx_v1 = source_adapter.index_multi_source_manifest(m_v1)
    object.__setattr__(idx_v1, "manifest_digest", "0" * 64)

    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    engine = _StubEngine(spec)

    with pytest.raises(ValueError, match="MULTI_SOURCE_MANIFEST_DIGEST_MISMATCH"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "idx", idx_v1, "harbor",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=1,
        )
    assert engine.query_calls == 0

    with pytest.raises(TypeError, match="IndexedMultiSourceManifest"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "idx", "not-a-manifest", "harbor",  # type: ignore[arg-type]
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=1,
        )
    assert engine.query_calls == 0


def test_source_manifest_and_discovery_auth_read_once_per_call_and_reverified_across_calls(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    b1, b2, sm1, sm2 = _build_duplicate_sources(tmp_path)
    m_v1 = source_adapter.build_multi_source_manifest((b1, b2))
    idx_v1 = source_adapter.index_multi_source_manifest(m_v1)

    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    located_hits = tuple(
        LocatedSearchHit(
            query="q", rank=i + 1, score=0.9 - i * 0.05, row_id=i,
            source_path=None,
            registered_locations=(str(b1.source_path), str(b2.source_path)),
            source_sha256=b1.source_sha256,
            pts=10 * (i + 1), timebase_num=1, timebase_den=25,
            timestamp_human="00:00:00.400", thumbnail_path=None, thumbnail_status="MISSING",
            stream_index=0,
        )
        for i in range(5)
    )
    engine = _StubEngine(spec, located_hits=located_hits)

    read_paths: list[str] = []
    real_read = _manifest_binding._read_regular_file_bytes

    def _counting_read(path, *args, **kwargs):
        read_paths.append(os.fspath(path))
        return real_read(path, *args, **kwargs)

    monkeypatch.setattr(_manifest_binding, "_read_regular_file_bytes", _counting_read)

    # 4 queries * 5 hits * 2 entries = 40 occurrence resolutions, with duplicate path in tuple.
    res1 = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "idx", idx_v1, ("q1", "q2", "q3", "q4"),
        runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=5,
        allow_verified_multi_occurrence_attribution=True,
        source_manifest_paths=(sm1, str(sm1), sm2),
    )
    assert len(res1.candidates) == 40
    # Exactly 2 source_manifest.json reads + 2 discovery_authorizations.jsonl reads.
    assert len(read_paths) == 4
    assert len(set(read_paths)) == 4

    # Modify sm1 on disk between calls; reusing the same IndexedMultiSourceManifest MUST fail closed.
    doc = json.loads(sm1.read_text(encoding="utf-8"))
    doc["records"][0]["payload"]["occurrence_id"] = "occ_tampered"
    sm1.write_text(json.dumps(doc), encoding="utf-8")

    read_paths.clear()
    with pytest.raises(ValueError, match=OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "idx", idx_v1, "q1",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=5,
            allow_verified_multi_occurrence_attribution=True,
            source_manifest_paths=(sm1, sm2),
        )
    # Call 2 re-read from disk instead of reusing stale data from Call 1.
    assert str(sm1) in read_paths


def test_indexed_manifest_preserves_stream_conflict_and_security_error_propagation(tmp_path: Path) -> None:
    b1, b2, sm1, _ = _build_duplicate_sources(tmp_path)
    conflict_entries = (
        source_adapter.build_multi_source_manifest((b1,)).entries[0],
        dataclasses.replace(
            source_adapter.build_multi_source_manifest((b2,)).entries[0],
            selected_stream_index=2,
        ),
    )
    conflict_digest = source_adapter._expected_manifest_digest(
        source_adapter.MultiSourceManifest(conflict_entries, "0" * 64)
    )
    m_conflict = source_adapter.MultiSourceManifest(conflict_entries, conflict_digest)
    idx_conflict = source_adapter.index_multi_source_manifest(m_conflict)

    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    located = LocatedSearchHit(
        query="q", rank=1, score=0.9, row_id=0,
        source_path=None,
        registered_locations=(str(b1.source_path), str(b2.source_path)),
        source_sha256=b1.source_sha256,
        pts=10, timebase_num=1, timebase_den=25,
        timestamp_human="00:00:00.400", thumbnail_path=None, thumbnail_status="MISSING",
        stream_index=0,
    )
    engine = _StubEngine(spec, located_hits=(located,))
    with pytest.raises(ValueError, match=MULTI_SOURCE_STREAM_SELECTION_CONFLICT):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "idx", idx_conflict, "q",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=1,
            allow_verified_multi_occurrence_attribution=True,
        )

    m_single = source_adapter.build_multi_source_manifest((b1,))
    idx_single = source_adapter.index_multi_source_manifest(m_single)
    single_located = LocatedSearchHit(
        query="q", rank=1, score=0.9, row_id=0,
        source_path=str(b1.source_path), registered_locations=(str(b1.source_path),),
        source_sha256=b1.source_sha256,
        pts=10, timebase_num=1, timebase_den=25,
        timestamp_human="00:00:00.400", thumbnail_path=None, thumbnail_status="MISSING",
        stream_index=0,
    )
    single_engine = _StubEngine(spec, located_hits=(single_located,))

    sym_sm = tmp_path / "sym_sm.json"
    sym_sm.symlink_to(sm1)
    with pytest.raises(ValueError, match="SOURCE_MANIFEST_SYMLINK_REFUSED"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "idx", idx_single, "q",
            runtime=rt, semantic_space=rt.semantic_space, engine=single_engine, top_k=1,
            allow_verified_multi_occurrence_attribution=True,
            source_manifest_paths=(sym_sm,),
        )

    allowed_inv = tmp_path / "allowed_only"
    allowed_inv.mkdir()
    with pytest.raises(ValueError, match="SOURCE_MANIFEST_PATH_ESCAPE"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "idx", idx_single, "q",
            runtime=rt, semantic_space=rt.semantic_space, engine=single_engine, top_k=1,
            allow_verified_multi_occurrence_attribution=True,
            source_manifest_paths=(sm1,),
            allowed_inventory_root=allowed_inv,
        )


def test_retrieve_multi_source_rejects_forged_indexed_subclass_and_preserves_controls(
    tmp_path: Path,
) -> None:
    b1, b2, sm1, sm2 = _build_duplicate_sources(tmp_path)
    manifest = source_adapter.build_multi_source_manifest((b1, b2))
    indexed = source_adapter.index_multi_source_manifest(manifest)
    e1, e2 = manifest.entries[0], manifest.entries[1]

    class _ForgedIndexed(source_adapter.IndexedMultiSourceManifest):
        def __post_init__(self) -> None:
            pass

    forged = _ForgedIndexed(
        manifest=manifest,
        manifest_digest=manifest.manifest_digest,
        entries_by_locator_and_sha256=MappingProxyType(
            {(str(e1.source_path), e1.source_sha256): (e2,)}
        ),
        entries_by_sha256=MappingProxyType({e1.source_sha256: (e2,)}),
    )

    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    hit_e1 = SearchHit(
        query="q", rank=1, score=0.9, row_id=0,
        source_path=str(e1.source_path), source_sha256=e1.source_sha256,
        pts=10, timebase_num=1, timebase_den=25,
        timestamp_human="00:00:00.400", thumbnail_path=None, thumbnail_status="MISSING",
    )
    located_e1 = LocatedSearchHit(
        query="q", rank=1, score=0.9, row_id=0,
        source_path=None, registered_locations=(str(e1.source_path), str(e2.source_path)),
        source_sha256=e1.source_sha256,
        pts=10, timebase_num=1, timebase_den=25,
        timestamp_human="00:00:00.400", thumbnail_path=None, thumbnail_status="MISSING",
        stream_index=0,
    )
    engine = _StubEngine(spec, hits=(hit_e1,), located_hits=(located_e1,))

    with pytest.raises(TypeError, match="IndexedMultiSourceManifest"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "idx", forged, "q",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=1,
        )
    with pytest.raises(TypeError, match="IndexedMultiSourceManifest"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "idx", forged, "q",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=1,
            allow_verified_multi_occurrence_attribution=True,
            source_manifest_paths=(sm1, sm2),
        )
    assert engine.query_calls == 0

    plain_res = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "idx", manifest, "q",
        runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=1,
    )
    idx_res = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "idx", indexed, "q",
        runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=1,
    )
    assert idx_res == plain_res
    assert idx_res.candidates[0].revision_id == e1.revision_id
    assert idx_res.candidates[0].source_path == str(e1.source_path)


def test_retrieve_multi_source_rejects_manifest_entry_subclass_and_mutable_map_injection(
    tmp_path: Path,
) -> None:
    b1, b2, _, _ = _build_duplicate_sources(tmp_path)
    manifest = source_adapter.build_multi_source_manifest((b1, b2))
    indexed = source_adapter.index_multi_source_manifest(manifest)
    e1, e2 = manifest.entries[0], manifest.entries[1]

    class _ForgedManifest(source_adapter.MultiSourceManifest):
        def __post_init__(self) -> None:
            pass

    forged_manifest = _ForgedManifest(entries=(e2, e1), manifest_digest="not-a-sha256")
    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    engine = _StubEngine(spec)

    with pytest.raises(TypeError, match="IndexedMultiSourceManifest"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "idx", forged_manifest, "q",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=1,
        )
    assert engine.query_calls == 0

    with pytest.raises(TypeError, match="MultiSourceManifest"):
        source_adapter.IndexedMultiSourceManifest.from_manifest(forged_manifest)

    class _ForgedEntry(source_adapter.SourceManifestEntry):
        def __post_init__(self) -> None:
            pass

    forged_entry = _ForgedEntry(
        revision_id=e1.revision_id, content_id=e1.content_id,
        source_path=e1.source_path, source_sha256="not-a-sha256",
        selected_stream_index=-1, selection_source="explicit",
        inventory_digest=e1.inventory_digest, policy_decision_ref=e1.policy_decision_ref,
        custody_state=e1.custody_state,
    )
    with pytest.raises(ValueError, match="SourceManifestEntry"):
        source_adapter.MultiSourceManifest((forged_entry,), "a" * 64)

    object.__setattr__(indexed, "entries_by_locator_and_sha256", dict(indexed.entries_by_locator_and_sha256))
    with pytest.raises(TypeError, match="MappingProxyType"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "idx", indexed, "q",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=1,
        )
    assert engine.query_calls == 0


def test_indexed_manifest_rejects_same_digest_forged_maps_and_detaches_mutable_inputs(
    tmp_path: Path,
) -> None:
    b1, b2, _, _ = _build_duplicate_sources(tmp_path)
    manifest = source_adapter.build_multi_source_manifest((b1, b2))
    indexed = source_adapter.index_multi_source_manifest(manifest)
    e1, e2 = manifest.entries[0], manifest.entries[1]
    k1 = (str(e1.source_path), e1.source_sha256)
    k2 = (str(e2.source_path), e2.source_sha256)

    forged_cases = (
        ({k1: (e1,)}, indexed.entries_by_sha256),  # omitted entry
        ({k1: (e1,), k2: (e2,), ("/extra.mp4", e1.source_sha256): (e1,)}, indexed.entries_by_sha256),  # extra
        ({k1: (e2,), k2: (e2,)}, indexed.entries_by_sha256),  # substituted
        (indexed.entries_by_locator_and_sha256, {e1.source_sha256: (e1,)}),  # inconsistent sha map
    )
    for loc_map, sha_map in forged_cases:
        with pytest.raises(ValueError, match="indexed manifest lookup maps mismatch"):
            source_adapter.IndexedMultiSourceManifest(
                manifest=manifest,
                manifest_digest=manifest.manifest_digest,
                entries_by_locator_and_sha256=loc_map,
                entries_by_sha256=sha_map,
            )

    raw_loc = dict(indexed.entries_by_locator_and_sha256)
    raw_sha = dict(indexed.entries_by_sha256)
    detached = source_adapter.IndexedMultiSourceManifest(
        manifest=manifest,
        manifest_digest=manifest.manifest_digest,
        entries_by_locator_and_sha256=raw_loc,
        entries_by_sha256=raw_sha,
    )
    raw_loc[k1] = (e2,)
    raw_loc[("/mutated.mp4", e1.source_sha256)] = (e2,)
    raw_sha[e1.source_sha256] = (e2,)
    assert detached.find_entry(e1.source_path, e1.source_sha256) == e1
    assert detached.find_entry("/mutated.mp4", e1.source_sha256) is None
    assert detached.entries_for_sha256(e1.source_sha256) == (e1, e2)


def test_policy_decision_ref_variation_fails_closed_in_retrieval_and_cache(tmp_path: Path) -> None:
    b1, b2, sm1, sm2 = _build_duplicate_sources(tmp_path)
    valid = source_adapter.build_multi_source_manifest((b1, b2))
    e1, e2 = valid.entries[0], valid.entries[1]
    e2_wrong_policy = dataclasses.replace(e2, policy_decision_ref="pol_forged")
    bad_entries = (e1, e2_wrong_policy)
    bad_digest = source_adapter._expected_manifest_digest(
        source_adapter.MultiSourceManifest(bad_entries, "0" * 64)
    )
    bad_manifest = source_adapter.MultiSourceManifest(bad_entries, bad_digest)
    bad_indexed = source_adapter.index_multi_source_manifest(bad_manifest)

    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    located = LocatedSearchHit(
        query="q", rank=1, score=0.9, row_id=0,
        source_path=None, registered_locations=(str(e1.source_path), str(e2.source_path)),
        source_sha256=e1.source_sha256,
        pts=10, timebase_num=1, timebase_den=25,
        timestamp_human="00:00:00.400", thumbnail_path=None, thumbnail_status="MISSING",
        stream_index=0,
    )
    engine = _StubEngine(spec, located_hits=(located,))

    for candidate_manifest in (bad_manifest, bad_indexed):
        with pytest.raises(ValueError, match=OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST):
            multi_source_retrieval.retrieve_multi_source(
                tmp_path / "idx", candidate_manifest, "q",
                runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=1,
                allow_verified_multi_occurrence_attribution=True,
                source_manifest_paths=(sm1, sm2),
            )

    cache = _manifest_binding.CallScopedOccurrenceCache(source_manifest_paths=(sm1,))
    assert cache.resolve_entry(e1) == ("occ_alpha", "VERIFIED")
    with pytest.raises(ValueError, match=OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST):
        cache.resolve_entry(dataclasses.replace(e1, policy_decision_ref="pol_forged"))

