"""TDD unit tests for W1/M1 provenance-verified multi-occurrence attribution."""
from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
import json
import os
from pathlib import Path
import sqlite3
from types import SimpleNamespace

import numpy as np
import pytest

from gate0.policy import PolicyDecision
from persistent_local_index import indexer, model_space, search, storage
from vip_fvs import multi_source_index, multi_source_lifecycle, multi_source_retrieval, source_adapter
from vip_fvs.local_semantic import CheckedLocalSemanticRuntime
from vip_fvs.reels_contracts import (
    CANDIDATE_STREAM_IDENTITY_UNESTABLISHED,
    MULTI_SOURCE_HIT_STREAM_MISMATCH,
    MULTI_SOURCE_LOCATION_SET_MISMATCH,
    MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    MULTI_SOURCE_MANIFEST_V1_SCHEMA,
    MULTI_SOURCE_STREAM_SELECTION_CONFLICT,
    OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
    SOURCE_OCCURRENCE_AMBIGUOUS,
    OccurrenceStreamBinding,
)
from vip_fvs.retrieval_adapter import fake_image_embedder, fake_semantic_space, fake_text_embedder
from vip_fvs.semantic_index import (
    LocatedSearchHit,
    PersistentLocalSemanticIndexEngine,
    SemanticIndexEngine,
)


def _policy(revision_ids: tuple[str, ...], *, decision_id: str = "pol_m1") -> PolicyDecision:
    return PolicyDecision(
        policy_decision_id=decision_id,
        revision_scope=revision_ids,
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


def _runtime() -> CheckedLocalSemanticRuntime:
    return CheckedLocalSemanticRuntime(
        image_embedder=fake_image_embedder,
        text_embedder=fake_text_embedder,
        semantic_space=fake_semantic_space(),
        fake=True,
        runtime_identity="test-fake-m1",
    )


def _make_fake_index_db(
    tmp_path: Path,
    *,
    locations: tuple[str, ...],
    pts: int = 100,
    tb_num: int = 1,
    tb_den: int = 25,
    stream_index: int = 0,
) -> tuple[Path, model_space.GenerationSpec, storage.GenerationPaths, str]:
    index_root = tmp_path / "index"
    space = fake_semantic_space()
    spec = model_space.build_generation_spec(space)
    paths = storage.open_or_create_generation(index_root, spec)
    source_sha = "1" * 64
    vec = fake_text_embedder(["red"])[0]
    with storage.WriterLock(paths.lock):
        conn = storage.connect_db(paths)
        try:
            with conn:
                conn.execute(
                    "INSERT INTO source_objects "
                    "(source_sha256, size_bytes, stream_index, codec, width, height, timebase_num, timebase_den, state, row_start, row_end, active) "
                    "VALUES (?, 10, ?, 'h264', 64, 48, ?, ?, 'COMPLETE', 0, 1, 1)",
                    (source_sha, stream_index, tb_num, tb_den),
                )
                for loc in locations:
                    conn.execute(
                        "INSERT INTO source_locations (path, source_sha256, last_observed_size, last_observed_mtime_ns, last_observed_at) "
                        "VALUES (?, ?, 10, 1, '2026-01-01T00:00:00Z')",
                        (loc, source_sha),
                    )
                conn.execute(
                    "INSERT INTO samples "
                    "(row_id, source_sha256, stream_index, pts, timebase_num, timebase_den, pts_time, timestamp_human, thumbnail_relpath, active) "
                    "VALUES (0, ?, ?, ?, ?, ?, ?, '00:00:04.000', '', 1)",
                    (source_sha, stream_index, pts, tb_num, tb_den, float(pts * tb_num / tb_den)),
                )
                conn.execute(
                    "UPDATE generation_state SET committed_row_count=1, committed_vector_bytes=? WHERE generation_id=?",
                    (space.embedding_dim * 4, spec.generation_id),
                )
        finally:
            conn.close()
        paths.vectors.write_bytes(vec.astype("<f4").tobytes())
        manifest_doc = model_space.load_manifest(paths.manifest)
        manifest_doc["committed_rows"] = 1
        paths.manifest.write_bytes(
            json.dumps(manifest_doc, sort_keys=True, separators=(",", ":")).encode("utf-8")
        )
    return index_root, spec, paths, source_sha


def test_search_legacy_vs_located_seam_and_fail_closed_sqlite(tmp_path: Path) -> None:
    loc_b = str(tmp_path / "b_copy.mp4")
    loc_a = str(tmp_path / "a_orig.mp4")
    index_root, spec, paths, sha = _make_fake_index_db(tmp_path, locations=(loc_b, loc_a))

    # Legacy query_generation MUST remain untouched and raise SOURCE_OCCURRENCE_AMBIGUOUS.
    with pytest.raises(ValueError, match=SOURCE_OCCURRENCE_AMBIGUOUS):
        search.query_generation(index_root, spec, ["red"], fake_text_embedder, top_k=5)

    # Located query returns sorted registered_locations (UTF-8 byte order) and source_path=None.
    located = search.query_generation_with_locations(
        index_root, spec, ["red"], fake_text_embedder, top_k=5
    )
    hits = located["red"]
    assert len(hits) == 1
    hit = hits[0]
    assert isinstance(hit, search.LocatedSearchHit)
    assert hit.registered_locations == (loc_a, loc_b)
    assert hit.source_path is None
    assert hit.stream_index == 0
    assert hit.source_sha256 == sha

    # Single-location hit sets source_path = registered_locations[0].
    single_root, single_spec, _, _ = _make_fake_index_db(
        tmp_path / "single", locations=(loc_a,)
    )
    single_hit = search.query_generation_with_locations(
        single_root, single_spec, ["red"], fake_text_embedder, top_k=5
    )["red"][0]
    assert single_hit.registered_locations == (loc_a,)
    assert single_hit.source_path == loc_a


@pytest.mark.parametrize(
    ("sql_stmt", "expected_code"),
    [
        ("UPDATE samples SET active=0 WHERE row_id=0", "SAMPLE_NOT_ACTIVE"),
        ("UPDATE source_objects SET state='IN_PROGRESS'", "SOURCE_OBJECT_NOT_COMPLETE"),
        ("UPDATE source_objects SET active=0", "SOURCE_OBJECT_NOT_ACTIVE"),
        ("UPDATE source_objects SET row_start=1, row_end=2", "SAMPLE_ROW_OUTSIDE_SOURCE_OBJECT_RANGE"),
        ("UPDATE samples SET stream_index=1 WHERE row_id=0", "SAMPLE_SOURCE_STREAM_MISMATCH"),
        ("UPDATE samples SET timebase_den=30 WHERE row_id=0", "SAMPLE_SOURCE_TIMEBASE_MISMATCH"),
        ("UPDATE samples SET timebase_den=0 WHERE row_id=0", "ZERO_TIMEBASE_DENOMINATOR"),
        ("DELETE FROM source_locations", "SOURCE_LOCATION_MISSING"),
    ],
)
def test_fetch_located_sample_metadata_fail_closed_checks(
    tmp_path: Path, sql_stmt: str, expected_code: str
) -> None:
    _, _, paths, _ = _make_fake_index_db(tmp_path, locations=(str(tmp_path / "a.mp4"),))
    conn = sqlite3.connect(str(paths.database))
    try:
        with conn:
            conn.execute(sql_stmt)
    finally:
        conn.close()

    with pytest.raises(ValueError, match=expected_code):
        search.fetch_located_sample_metadata(paths, 1, [0])


def test_query_generation_with_locations_refuses_symlinks_and_hardlinks(tmp_path: Path) -> None:
    loc_a = str(tmp_path / "a.mp4")
    index_root, spec, paths, _ = _make_fake_index_db(tmp_path, locations=(loc_a,))

    # Hardlink vectors.f32 -> refused.
    hardlink_target = tmp_path / "vectors_hardlink.f32"
    os.link(paths.vectors, hardlink_target)
    with pytest.raises(ValueError, match="HARDLINK|LINK"):
        search.query_generation_with_locations(
            index_root, spec, ["red"], fake_text_embedder, top_k=5
        )
    hardlink_target.unlink()

    # Symlink manifest.json -> refused.
    real_manifest = tmp_path / "real_manifest.json"
    real_manifest.write_bytes(paths.manifest.read_bytes())
    paths.manifest.unlink()
    paths.manifest.symlink_to(real_manifest)
    with pytest.raises(ValueError, match="SYMLINK|LINK"):
        search.query_generation_with_locations(
            index_root, spec, ["red"], fake_text_embedder, top_k=5
        )


def test_semantic_index_protocol_compatibility_and_query_multi_locations(tmp_path: Path) -> None:
    class FakeThreeMethodEngine:
        def build_generation_spec(self, space):
            return model_space.build_generation_spec(space)

        def index_source(self, input_path, index_root, spec, image_embedder):
            raise AssertionError("not used")

        def query(self, index_root, spec, texts, text_embedder, *, top_k):
            return {}

    fake = FakeThreeMethodEngine()
    assert isinstance(fake, SemanticIndexEngine)
    engine = PersistentLocalSemanticIndexEngine()
    assert isinstance(engine, SemanticIndexEngine)
    assert hasattr(engine, "query_multi_locations")
    assert LocatedSearchHit is search.LocatedSearchHit


def test_manifest_v1_exactness_and_v1_1_additive_and_inventory_recovery(tmp_path: Path) -> None:
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    p1 = media_dir / "amber.mp4"
    p2 = media_dir / "amber_copy.mp4"
    payload_bytes = b"identical-synthetic-mp4-bytes"
    p1.write_bytes(payload_bytes)
    p2.write_bytes(payload_bytes)

    b1 = source_adapter.inventory_source(
        p1,
        tmp_path / "inv1",
        _policy(("rev_1",), decision_id="pol_1"),
        occurrence_id="occ_1",
        revision_id="rev_1",
        content_id="cnt_1",
        selected_stream_index=0,
        now="2026-01-01T00:00:00Z",
    )
    b2 = source_adapter.inventory_source(
        p2,
        tmp_path / "inv2",
        _policy(("rev_2",), decision_id="pol_2"),
        occurrence_id="occ_2",
        revision_id="rev_2",
        content_id="cnt_1",
        selected_stream_index=0,
        now="2026-01-01T00:00:00Z",
    )

    # Default build_multi_source_manifest emits exact 11-field v1 manifest.
    m_v1 = source_adapter.build_multi_source_manifest((b1, b2))
    assert m_v1.schema_version == MULTI_SOURCE_MANIFEST_V1_SCHEMA
    v1_path = tmp_path / "manifest_v1.json"
    source_adapter.save_multi_source_manifest(m_v1, v1_path, authorized_output_root=tmp_path)
    raw_v1 = json.loads(v1_path.read_text(encoding="utf-8"))
    assert raw_v1["schema_version"] == MULTI_SOURCE_MANIFEST_V1_SCHEMA
    assert all("occurrence_id" not in row for row in raw_v1["entries"])
    loaded_v1 = source_adapter.load_multi_source_manifest(v1_path, allowed_root=tmp_path)
    assert all(e.occurrence_id is None for e in loaded_v1.entries)
    assert all(e.occurrence_identity_state == "NOT_RECORDED_IN_V1_MANIFEST" for e in loaded_v1.entries)

    # Additive v1.1 manifest emits 12-field entries with inventory-backed occurrence_id.
    m_v1_1 = source_adapter.build_multi_source_manifest(
        (b1, b2), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    )
    assert m_v1_1.schema_version == MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    v1_1_path = tmp_path / "manifest_v1_1.json"
    source_adapter.save_multi_source_manifest(m_v1_1, v1_1_path, authorized_output_root=tmp_path)
    raw_v1_1 = json.loads(v1_1_path.read_text(encoding="utf-8"))
    assert raw_v1_1["schema_version"] == MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    assert [row["occurrence_id"] for row in raw_v1_1["entries"]] == ["occ_1", "occ_2"]
    loaded_v1_1 = source_adapter.load_multi_source_manifest(v1_1_path, allowed_root=tmp_path)
    assert [e.occurrence_id for e in loaded_v1_1.entries] == ["occ_1", "occ_2"]
    assert all(e.occurrence_identity_state == "VERIFIED" for e in loaded_v1_1.entries)

    # Reject synthesized occurrence_id == revision_id or source_sha256.
    with pytest.raises(ValueError, match="revision_id"):
        source_adapter.SourceManifestEntry(
            revision_id="rev_1",
            content_id="cnt_1",
            source_path=p1,
            source_sha256=b1.source_sha256,
            selected_stream_index=0,
            selection_source="config",
            inventory_digest=b1.inventory.inventory_digest,
            policy_decision_ref="pol_1",
            custody_state="PRESERVED",
            occurrence_id="rev_1",
        )

    # 2-arg MultiSourceManifest positional compatibility.
    compat_single = source_adapter.MultiSourceManifest((loaded_v1_1.entries[0],), "f" * 64)
    assert compat_single.schema_version == MULTI_SOURCE_MANIFEST_V1_SCHEMA

    # Verified Gate-0 recovery from InventoryPayload & source_manifest.json.
    recovered_1 = source_adapter.recover_occurrence_id_from_inventory_payload(
        loaded_v1.entries[0], b1.inventory
    )
    assert recovered_1 == "occ_1"
    recovered_2 = source_adapter.recover_occurrence_id_from_source_manifest(
        loaded_v1.entries[1], tmp_path / "inv2" / "source_manifest.json", allowed_root=tmp_path
    )
    assert recovered_2 == "occ_2"

    resolved = source_adapter.resolve_manifest_occurrence_ids(
        loaded_v1,
        inventory_payloads=(b1.inventory,),
        source_manifest_paths=(tmp_path / "inv2" / "source_manifest.json",),
        allowed_root=tmp_path,
    )
    assert resolved == {
        ("rev_1", str(p1)): "occ_1",
        ("rev_2", str(p2)): "occ_2",
    }

    # Tampered source_manifest.json fails closed with OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST.
    tampered_sm = tmp_path / "inv2" / "source_manifest.json"
    sm_doc = json.loads(tampered_sm.read_text(encoding="utf-8"))
    sm_doc["records"][0]["payload"]["occurrence_id"] = "occ_forged"
    tampered_sm.write_text(json.dumps(sm_doc), encoding="utf-8")
    with pytest.raises(ValueError, match=OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST):
        source_adapter.recover_occurrence_id_from_source_manifest(
            loaded_v1.entries[1], tampered_sm, allowed_root=tmp_path
        )


def test_source_adapter_and_index_link_hardlink_and_containment_guards(tmp_path: Path) -> None:
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    src = media_dir / "clip.mp4"
    src.write_bytes(b"clip-bytes")

    # Hardlinked source refused by inventory_source.
    hl = media_dir / "clip_hl.mp4"
    os.link(src, hl)
    with pytest.raises(ValueError, match="HARDLINK|LINK"):
        source_adapter.inventory_source(
            src, tmp_path / "inv_hl", _policy(("rev_hl",)), occurrence_id="occ_hl", revision_id="rev_hl"
        )
    hl.unlink()

    # Symlinked source refused by inventory_source.
    sym = media_dir / "clip_sym.mp4"
    sym.symlink_to(src)
    with pytest.raises(ValueError, match="SYMLINK|LINK"):
        source_adapter.inventory_source(
            sym, tmp_path / "inv_sym", _policy(("rev_sym",)), occurrence_id="occ_sym", revision_id="rev_sym"
        )

    binding = source_adapter.inventory_source(
        src, tmp_path / "inv", _policy(("rev_1",)), occurrence_id="occ_1", revision_id="rev_1"
    )
    manifest = source_adapter.build_multi_source_manifest((binding,), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA)

    # Path escape outside authorized_output_root refused.
    out_root = tmp_path / "outputs"
    out_root.mkdir()
    with pytest.raises(ValueError, match="ESCAPE|CONTAINMENT|OUTPUT"):
        source_adapter.save_multi_source_manifest(
            manifest, tmp_path / "outside.json", authorized_output_root=out_root
        )

    # Symlinked manifest file refused on load.
    real_m = out_root / "real_manifest.json"
    source_adapter.save_multi_source_manifest(manifest, real_m, authorized_output_root=out_root)
    sym_m = out_root / "sym_manifest.json"
    sym_m.symlink_to(real_m)
    with pytest.raises(ValueError, match="SYMLINK|LINK"):
        source_adapter.load_multi_source_manifest(sym_m, allowed_root=out_root)

    # _preflight_batch validates v1.1 manifest digests cleanly.
    multi_source_index._preflight_batch(
        manifest.entries,
        attestations=None,
        authorizations=None,
        operation="multi-source-index",
        output_root=tmp_path / "idx",
        manifest_digest=manifest.manifest_digest,
        schema_version=manifest.schema_version,
    )


def test_retrieve_multi_source_6way_attribution_and_fake_engine_seams(tmp_path: Path) -> None:
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    p_a = media_dir / "amber.mp4"
    p_b = media_dir / "amber_copy.mp4"
    p_c = media_dir / "azure.mp4"
    p_a.write_bytes(b"same-bytes")
    p_b.write_bytes(b"same-bytes")
    p_c.write_bytes(b"different-bytes")

    b_a = source_adapter.inventory_source(
        p_a, tmp_path / "inv_a", _policy(("rev_a",), decision_id="pol_a"),
        occurrence_id="occ_a", revision_id="rev_a", content_id="cnt_ab",
        selected_stream_index=0, now="2026-01-01T00:00:00Z",
    )
    b_b = source_adapter.inventory_source(
        p_b, tmp_path / "inv_b", _policy(("rev_b",), decision_id="pol_b"),
        occurrence_id="occ_b", revision_id="rev_b", content_id="cnt_ab",
        selected_stream_index=0, now="2026-01-01T00:00:00Z",
    )
    b_c = source_adapter.inventory_source(
        p_c, tmp_path / "inv_c", _policy(("rev_c",), decision_id="pol_c"),
        occurrence_id="occ_c", revision_id="rev_c", content_id="cnt_c",
        selected_stream_index=0, now="2026-01-01T00:00:00Z",
    )

    m_v1 = source_adapter.build_multi_source_manifest((b_a, b_b, b_c))
    m_v1_1 = source_adapter.build_multi_source_manifest(
        (b_a, b_b, b_c), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    )
    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)

    class _LocatedFakeEngine:
        def __init__(self, hits):
            self._hits = hits

        def build_generation_spec(self, space):
            return spec

        def index_source(self, *args, **kwargs):
            raise AssertionError

        def query(self, *args, **kwargs):
            raise ValueError(SOURCE_OCCURRENCE_AMBIGUOUS)

        def query_multi_locations(self, index_root, live_spec, texts, text_embedder, *, top_k):
            return {t: tuple(self._hits) for t in texts}

    ab_hit = LocatedSearchHit(
        query="red", rank=1, score=0.95, row_id=10,
        source_path=None, registered_locations=(str(p_a), str(p_b)),
        source_sha256=b_a.source_sha256, pts=50, timebase_num=1, timebase_den=25,
        timestamp_human="00:00:02.000", thumbnail_path=None, thumbnail_status="MISSING",
        stream_index=0,
    )
    c_hit = LocatedSearchHit(
        query="red", rank=2, score=0.95, row_id=20,
        source_path=str(p_c), registered_locations=(str(p_c),),
        source_sha256=b_c.source_sha256, pts=2, timebase_num=1, timebase_den=1,
        timestamp_human="00:00:02.000", thumbnail_path=None, thumbnail_status="MISSING",
        stream_index=0,
    )
    engine = _LocatedFakeEngine((c_hit, ab_hit))

    # Default allow_verified_multi_occurrence_attribution=False preserves legacy failure.
    with pytest.raises(ValueError, match=SOURCE_OCCURRENCE_AMBIGUOUS):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", m_v1_1, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=2,
        )

    # Opt-in on v1 without inventory recovery fails closed on identical-byte multi-occurrence.
    with pytest.raises(ValueError, match=OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", m_v1, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=2,
            allow_verified_multi_occurrence_attribution=True,
        )

    # Opt-in on v1 WITH verified Gate-0 source_manifest.json recovery succeeds!
    res_v1_recovered = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "no_idx", m_v1, "red",
        runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=2,
        allow_verified_multi_occurrence_attribution=True,
        source_manifest_paths=(
            tmp_path / "inv_a" / "source_manifest.json",
            tmp_path / "inv_b" / "source_manifest.json",
            tmp_path / "inv_c" / "source_manifest.json",
        ),
    )
    assert len(res_v1_recovered.candidates) == 3

    # Opt-in on v1.1 expands Case B (no collapsing) with deterministic total sort and sequential rank.
    res_v1_1 = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "no_idx", m_v1_1, "red",
        runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=2,
        allow_verified_multi_occurrence_attribution=True,
    )
    assert [c.rank for c in res_v1_1.candidates] == [1, 2, 3]
    assert {c.occurrence_id for c in res_v1_1.candidates} == {"occ_a", "occ_b", "occ_c"}
    for cand in res_v1_1.candidates:
        assert cand.candidate_type == "POINT"
        assert cand.evidence_class == "MATCHED"
        assert cand.binding_eligible is False
        binding = OccurrenceStreamBinding.from_candidate(
            cand,
            manifest_digest=res_v1_1.manifest_digest,
            inventory_digest=cand.inventory_digest,
        )
        assert binding.require_verified_attribution() == (cand.occurrence_id, 0)

    # Location set mismatch fails closed.
    bad_loc_hit = replace(ab_hit, registered_locations=(str(p_a),))
    with pytest.raises(ValueError, match=MULTI_SOURCE_LOCATION_SET_MISMATCH):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", m_v1_1, "red",
            runtime=rt, semantic_space=rt.semantic_space,
            engine=_LocatedFakeEngine((bad_loc_hit,)),
            top_k=2, allow_verified_multi_occurrence_attribution=True,
        )

    # Hit stream mismatch fails closed.
    bad_stream_hit = replace(c_hit, stream_index=1)
    with pytest.raises(ValueError, match=MULTI_SOURCE_HIT_STREAM_MISMATCH):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", m_v1_1, "red",
            runtime=rt, semantic_space=rt.semantic_space,
            engine=_LocatedFakeEngine((bad_stream_hit,)),
            top_k=2, allow_verified_multi_occurrence_attribution=True,
        )

    # Stream selection conflict across identical-byte manifest entries fails closed.
    b_b_stream1 = source_adapter.inventory_source(
        p_b, tmp_path / "inv_b_s1", _policy(("rev_b",), decision_id="pol_bs1"),
        occurrence_id="occ_b", revision_id="rev_b", content_id="cnt_ab",
        selected_stream_index=0, now="2026-01-01T00:00:00Z",
    )
    entry_a = m_v1_1.entries[0]
    entry_b_conflict = replace(m_v1_1.entries[1], selected_stream_index=1)
    ordered_conflict = tuple(sorted((entry_a, entry_b_conflict), key=lambda e: (e.revision_id.encode(), str(e.source_path).encode())))
    digest_conflict = source_adapter._canonical_manifest_bytes(
        source_adapter._manifest_body(ordered_conflict, schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA)
    )
    import hashlib
    m_conflict = source_adapter.MultiSourceManifest(
        ordered_conflict, hashlib.sha256(digest_conflict).hexdigest(),
        schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    )
    with pytest.raises(ValueError, match=MULTI_SOURCE_STREAM_SELECTION_CONFLICT):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", m_conflict, "red",
            runtime=rt, semantic_space=rt.semantic_space,
            engine=_LocatedFakeEngine((ab_hit,)),
            top_k=2, allow_verified_multi_occurrence_attribution=True,
        )

    # Fake 3-method engine with stream_index=None MUST stay UNESTABLISHED (never default to 0).
    class _ThreeMethodNoStreamEngine:
        def build_generation_spec(self, space):
            return spec

        def index_source(self, *args, **kwargs):
            raise AssertionError

        def query(self, index_root, live_spec, texts, text_embedder, *, top_k):
            hit = SimpleNamespace(
                query="red", rank=1, score=0.88, row_id=5,
                source_path=str(p_c), source_sha256=b_c.source_sha256,
                pts=10, timebase_num=1, timebase_den=25,
                timestamp_human="00:00:00.400", thumbnail_path=None,
                thumbnail_status="MISSING", stream_index=None,
            )
            return {t: (hit,) for t in texts}

    fallback_res = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "no_idx", m_v1_1, "red",
        runtime=rt, semantic_space=rt.semantic_space,
        engine=_ThreeMethodNoStreamEngine(), top_k=2,
        allow_verified_multi_occurrence_attribution=True,
    )
    assert len(fallback_res.candidates) == 1
    unest = fallback_res.candidates[0]
    assert unest.selected_stream_index is None
    assert unest.stream_attribution_state == "UNESTABLISHED"
    unest_binding = OccurrenceStreamBinding.from_candidate(
        unest, manifest_digest=fallback_res.manifest_digest, inventory_digest=unest.inventory_digest
    )
    with pytest.raises(ValueError, match=CANDIDATE_STREAM_IDENTITY_UNESTABLISHED):
        unest_binding.require_verified_stream()


def test_index_multi_source_manifest_refuses_symlinked_index_root_before_any_writes(
    tmp_path: Path,
) -> None:
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    src = media_dir / "clip.mp4"
    src.write_bytes(b"clip-bytes")
    binding = source_adapter.inventory_source(
        src,
        tmp_path / "inv",
        _policy(("rev_1",)),
        occurrence_id="occ_1",
        revision_id="rev_1",
        now="2026-01-01T00:00:00Z",
    )
    manifest = source_adapter.build_multi_source_manifest(
        (binding,), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    )
    rt = _runtime()

    class _SpyEngine:
        def __init__(self) -> None:
            self.index_source_calls = 0

        def build_generation_spec(self, space):
            return model_space.build_generation_spec(space)

        def index_source(self, input_path, index_root, spec, image_embedder):
            self.index_source_calls += 1
            gen_dir = Path(index_root) / "generations" / spec.generation_id
            gen_dir.mkdir(parents=True, exist_ok=True)
            (gen_dir / "index.sqlite").write_bytes(b"side-effect")
            return SimpleNamespace(
                disposition="INDEXED",
                source_sha256=binding.source_sha256,
                row_start=0,
                row_end=1,
                path=str(input_path),
                error=None,
            )

        def query(self, *args, **kwargs):
            return {}

    # Direct symlink index_root -> idx_target: must refuse BEFORE engine.index_source writes.
    idx_target = tmp_path / "idx_target"
    idx_target.mkdir()
    idx_sym = tmp_path / "idx_sym"
    idx_sym.symlink_to(idx_target)
    spy1 = _SpyEngine()
    with pytest.raises(ValueError, match="MULTI_SOURCE_INDEX_BINDING_INVALID"):
        multi_source_index.index_multi_source_manifest(
            manifest,
            index_root=idx_sym,
            engine=spy1,
            semantic_space=rt.semantic_space,
            image_embedder=rt.image_embedder,
            authorize_source=lambda _e: True,
        )
    assert spy1.index_source_calls == 0
    assert list(idx_target.rglob("*")) == []

    # Symlinked intermediate ancestor above index_root -> must also refuse before any writes.
    outside_parent = tmp_path / "outside_parent"
    outside_parent.mkdir()
    sym_parent = tmp_path / "sym_parent"
    sym_parent.symlink_to(outside_parent)
    spy2 = _SpyEngine()
    with pytest.raises(ValueError, match="MULTI_SOURCE_INDEX_BINDING_INVALID"):
        multi_source_index.index_multi_source_manifest(
            manifest,
            index_root=sym_parent / "nested_idx",
            engine=spy2,
            semantic_space=rt.semantic_space,
            image_embedder=rt.image_embedder,
            authorize_source=lambda _e: True,
        )
    assert spy2.index_source_calls == 0
    assert list(outside_parent.rglob("*")) == []

    # Symlinked generations subdir -> must also refuse before any writes.
    real_root = tmp_path / "real_root"
    real_root.mkdir()
    outside_gens = tmp_path / "outside_gens"
    outside_gens.mkdir()
    (real_root / "generations").symlink_to(outside_gens)
    spy3 = _SpyEngine()
    with pytest.raises(ValueError, match="MULTI_SOURCE_INDEX_BINDING_INVALID"):
        multi_source_index.index_multi_source_manifest(
            manifest,
            index_root=real_root,
            engine=spy3,
            semantic_space=rt.semantic_space,
            image_embedder=rt.image_embedder,
            authorize_source=lambda _e: True,
        )
    assert spy3.index_source_calls == 0
    assert list(outside_gens.rglob("*")) == []


def test_source_adapter_refuses_symlinked_ancestors_and_supports_relative_allowed_root(
    tmp_path: Path,
) -> None:
    import tempfile

    media_dir = tmp_path / "media"
    media_dir.mkdir()
    src = media_dir / "clip.mp4"
    src.write_bytes(b"clip-bytes")
    binding = source_adapter.inventory_source(
        src,
        tmp_path / "inv",
        _policy(("rev_1",)),
        occurrence_id="occ_1",
        revision_id="rev_1",
        now="2026-01-01T00:00:00Z",
    )
    manifest = source_adapter.build_multi_source_manifest(
        (binding,), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    )

    # 1. Symlinked intermediate ancestor inside allowed_root (pointing inside allowed_root).
    allowed = tmp_path / "allowed"
    sub = allowed / "sub"
    nested = sub / "nested"
    nested.mkdir(parents=True)
    sym_dir = allowed / "sym_dir"
    sym_dir.symlink_to(sub)
    source_adapter.save_multi_source_manifest(manifest, nested / "m.json", allowed_root=allowed)
    with pytest.raises(ValueError, match="SYMLINK_REFUSED"):
        source_adapter.load_multi_source_manifest(sym_dir / "nested" / "m.json", allowed_root=allowed)
    with pytest.raises(ValueError, match="SYMLINK_REFUSED"):
        source_adapter.save_multi_source_manifest(
            manifest, sym_dir / "nested" / "m2.json", allowed_root=allowed
        )
    assert not (nested / "m2.json").exists()

    # 2. Symlinked grandparent when allowed_root is None.
    outside = tmp_path / "outside"
    nested_out = outside / "nested_out"
    nested_out.mkdir(parents=True)
    sym_out = tmp_path / "sym_dir_out"
    sym_out.symlink_to(outside)
    with pytest.raises(ValueError, match="SYMLINK_REFUSED"):
        source_adapter.save_multi_source_manifest(
            manifest, sym_out / "nested_out" / "written_via_symlink.json"
        )
    assert not (nested_out / "written_via_symlink.json").exists()
    source_adapter.save_multi_source_manifest(manifest, nested_out / "real.json")
    with pytest.raises(ValueError, match="SYMLINK_REFUSED"):
        source_adapter.load_multi_source_manifest(sym_out / "nested_out" / "real.json")

    # 3. Relative path bound to allowed_root BEFORE lstat() (even when cwd != allowed_root).
    loaded_rel = source_adapter.load_multi_source_manifest(
        Path("sub/nested/m.json"), allowed_root=allowed
    )
    assert loaded_rel.manifest_digest == manifest.manifest_digest
    with pytest.raises(ValueError, match="PATH_ESCAPE"):
        source_adapter.load_multi_source_manifest(
            Path("../outside/nested_out/real.json"), allowed_root=allowed
        )

    # 4. macOS /var/... (tempfile.TemporaryDirectory) compatibility with allowed_root=None and set.
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        sub_td = td_path / "safe"
        sub_td.mkdir()
        source_adapter.save_multi_source_manifest(manifest, sub_td / "ok.json")
        loaded_td = source_adapter.load_multi_source_manifest(sub_td / "ok.json")
        assert loaded_td.manifest_digest == manifest.manifest_digest
        source_adapter.save_multi_source_manifest(
            manifest, sub_td / "ok_rooted.json", allowed_root=td_path
        )
        loaded_td_rooted = source_adapter.load_multi_source_manifest(
            sub_td / "ok_rooted.json", allowed_root=td_path
        )
        assert loaded_td_rooted.manifest_digest == manifest.manifest_digest


def test_source_manifest_recovery_propagates_link_hardlink_and_escape_errors(
    tmp_path: Path,
) -> None:
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    p1 = media_dir / "one.mp4"
    p1.write_bytes(b"one-bytes")
    b1 = source_adapter.inventory_source(
        p1,
        tmp_path / "inv1",
        _policy(("rev_1",)),
        occurrence_id="occ_1",
        revision_id="rev_1",
        selected_stream_index=0,
        now="2026-01-01T00:00:00Z",
    )
    m_v1 = source_adapter.build_multi_source_manifest((b1,))
    real_sm = tmp_path / "inv1" / "source_manifest.json"

    # Symlinked source_manifest.json must propagate SOURCE_MANIFEST_SYMLINK_REFUSED (even on 1-entry v1).
    sym_sm = tmp_path / "sym_source_manifest.json"
    sym_sm.symlink_to(real_sm)
    with pytest.raises(ValueError, match="SOURCE_MANIFEST_SYMLINK_REFUSED"):
        source_adapter.resolve_manifest_occurrence_ids(
            m_v1, source_manifest_paths=(sym_sm,)
        )

    # Hardlinked source_manifest.json must propagate SOURCE_MANIFEST_HARDLINK_REFUSED.
    hl_sm = tmp_path / "hl_source_manifest.json"
    os.link(real_sm, hl_sm)
    try:
        with pytest.raises(ValueError, match="SOURCE_MANIFEST_HARDLINK_REFUSED"):
            source_adapter.resolve_manifest_occurrence_ids(
                m_v1, source_manifest_paths=(hl_sm,)
            )
    finally:
        hl_sm.unlink()

    # Escaped source_manifest.json must propagate SOURCE_MANIFEST_PATH_ESCAPE.
    allowed_inv = tmp_path / "allowed_inv"
    allowed_inv.mkdir()
    with pytest.raises(ValueError, match="SOURCE_MANIFEST_PATH_ESCAPE"):
        source_adapter.resolve_manifest_occurrence_ids(
            m_v1, source_manifest_paths=(real_sm,), allowed_root=allowed_inv
        )

    # Also propagate through retrieve_multi_source on a single-occurrence v1 manifest.
    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)

    class _SingleEngine:
        def build_generation_spec(self, space):
            return spec

        def index_source(self, *args, **kwargs):
            raise AssertionError

        def query(self, *args, **kwargs):
            raise AssertionError

        def query_multi_locations(self, index_root, live_spec, texts, text_embedder, *, top_k):
            hit = LocatedSearchHit(
                query="red", rank=1, score=0.9, row_id=0,
                source_path=str(p1), registered_locations=(str(p1),),
                source_sha256=b1.source_sha256, pts=10, timebase_num=1, timebase_den=25,
                timestamp_human="00:00:00.400", thumbnail_path=None, thumbnail_status="MISSING",
                stream_index=0,
            )
            return {t: (hit,) for t in texts}

    with pytest.raises(ValueError, match="SOURCE_MANIFEST_SYMLINK_REFUSED"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx",
            m_v1,
            "red",
            runtime=rt,
            semantic_space=rt.semantic_space,
            engine=_SingleEngine(),
            top_k=1,
            allow_verified_multi_occurrence_attribution=True,
            source_manifest_paths=(sym_sm,),
        )


def _make_single_source_attestation_fixture(tmp_path: Path):
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    p1 = media_dir / "one.mp4"
    p1.write_bytes(b"one-bytes")
    b1 = source_adapter.inventory_source(
        p1,
        tmp_path / "inv1",
        _policy(("rev_1",)),
        occurrence_id="occ_1",
        revision_id="rev_1",
        selected_stream_index=0,
        now="2026-01-01T00:00:00Z",
    )
    m_v1_1 = source_adapter.build_multi_source_manifest(
        (b1,), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    )
    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    return p1, b1, m_v1_1, rt, spec


def test_saved_reference_playback_uses_actual_v1_occurrence_evidence(tmp_path: Path) -> None:
    from vip_fvs.discovery_service import (
        DiscoveryExecutionContext,
        resolve_source_identity_cached_preview,
        resolve_source_identity_playback,
    )
    from vip_fvs.bridge import _identity_playback_response, _identity_preview_response
    from vip_fvs.source_playback_policy import SourcePlaybackAuthorization

    source_path, binding, _manifest_v1_1, runtime, _spec = _make_single_source_attestation_fixture(tmp_path)
    manifest_v1 = source_adapter.build_multi_source_manifest((binding,))
    manifest_path = tmp_path / "saved-reference-manifest-v1.json"
    source_adapter.save_multi_source_manifest(
        manifest_v1, manifest_path, authorized_output_root=tmp_path,
    )
    loaded_manifest = source_adapter.load_multi_source_manifest(
        manifest_path, allowed_root=tmp_path,
    )
    assert loaded_manifest.entries[0].occurrence_id is None

    egress = "e" * 64
    playback_policy = SourcePlaybackAuthorization(
        policy_decision_id="synthetic-playback-policy",
        revision_scope=(binding.revision_id,), purpose="SOURCE_PLAYBACK",
        sensitivity_consent="SYNTHETIC", allowed_artifact_types=("source_media",),
        provider_model_boundary="LOCAL_ONLY", retention_class="SOURCE_REFERENCE",
        expires_at="2099-01-01T00:00:00Z", revocation_ref=None,
        egress_manifest_digest=egress, decision="ALLOW", effective_at_use=True,
    )
    preview_root = tmp_path / "preview-cache"
    fake_ffmpeg = tmp_path / "fake-ffmpeg"
    fake_ffmpeg.write_text(
        "#!/usr/bin/env python3\nfrom pathlib import Path\nimport sys\nPath(sys.argv[-1]).write_bytes(b'generated preview')\n",
        encoding="utf-8",
    )
    fake_ffmpeg.chmod(0o700)
    from vip_fvs.preview_catalog import render_synthetic_preview
    render_synthetic_preview(
        source_path, preview_root, source_revision_id=binding.revision_id,
        stream_index=0, synthetic_opt_in=True, ffmpeg=str(fake_ffmpeg),
    )
    context = DiscoveryExecutionContext(
        index_root=tmp_path / "index", manifest=loaded_manifest, runtime=runtime,
        semantic_space=runtime.semantic_space, engine=object(),
        source_manifest_paths=(tmp_path / "inv1" / "source_manifest.json" ,),
        allowed_inventory_root=tmp_path,
        preview_cache_root=preview_root,
        source_playback_policy_resolver=lambda _revision: playback_policy,
        source_playback_egress_manifest_digest=egress,
    )

    assert resolve_source_identity_playback(context, "occ_1") == source_path.resolve()
    bridge_response = _identity_playback_response(
        context, "occ_1", expected_source_revision_id=binding.revision_id,
    )
    assert bridge_response["status"] == "OK"
    assert bridge_response["source_revision_id"] == binding.revision_id
    mismatch_response = _identity_playback_response(
        context, "occ_1", expected_source_revision_id="different-revision",
    )
    assert mismatch_response["status"] == "UNAVAILABLE"
    metadata, artifact = resolve_source_identity_cached_preview(context, "occ_1", "CONTACT_SHEET")
    assert metadata["preview_kind"] == "CONTACT_SHEET"
    assert artifact == b"generated preview"
    preview_response = _identity_preview_response(context, "occ_1", "CONTACT_SHEET")
    assert preview_response["status"] == "OK"
    assert preview_response["preview_bytes_base64"]


class _ThreeMethodAttestationSpyEngine:
    def __init__(self, spec, source_path: Path, source_sha256: str) -> None:
        self._spec = spec
        self._source_path = str(source_path)
        self._source_sha256 = source_sha256
        self.query_calls = 0

    def build_generation_spec(self, space):
        return self._spec

    def index_source(self, *args, **kwargs):
        raise AssertionError

    def query(self, index_root, live_spec, texts, text_embedder, *, top_k):
        self.query_calls += 1
        hit = SimpleNamespace(
            query="red", rank=1, score=0.9, row_id=0,
            source_path=self._source_path, source_sha256=self._source_sha256,
            pts=10, timebase_num=1, timebase_den=25,
            timestamp_human="00:00:00.400", thumbnail_path=None,
            thumbnail_status="MISSING", stream_index=0,
        )
        return {t: (hit,) for t in texts}


class _NonCallableMultiAttestationSpyEngine(_ThreeMethodAttestationSpyEngine):
    query_multi_locations = None


class _FourMethodAttestationSpyEngine(_ThreeMethodAttestationSpyEngine):
    def __init__(self, spec, source_path: Path, source_sha256: str) -> None:
        super().__init__(spec, source_path, source_sha256)
        self.received_attestations: list[str | None] = []

    def query(self, index_root, live_spec, texts, text_embedder, *, top_k):
        self.query_calls += 1
        raise AssertionError("engine.query must not be called")

    def query_multi_locations(
        self,
        index_root,
        live_spec,
        texts,
        text_embedder,
        *,
        top_k,
        expected_attestation_sha256=None,
    ):
        self.received_attestations.append(expected_attestation_sha256)
        hit = LocatedSearchHit(
            query="red", rank=1, score=0.9, row_id=0,
            source_path=self._source_path, registered_locations=(self._source_path,),
            source_sha256=self._source_sha256, pts=10, timebase_num=1, timebase_den=25,
            timestamp_human="00:00:00.400", thumbnail_path=None,
            thumbnail_status="MISSING", stream_index=0,
        )
        return {t: (hit,) for t in texts}


def test_retrieve_multi_source_attestation_fails_closed_without_multi_location_query(
    tmp_path: Path,
) -> None:
    p1, b1, m_v1_1, rt, spec = _make_single_source_attestation_fixture(tmp_path)
    expected_digest = "a" * 64

    default_spy_3 = _ThreeMethodAttestationSpyEngine(spec, p1, b1.source_sha256)
    with pytest.raises(ValueError, match="ENGINE_ATTESTATION_UNSUPPORTED"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", m_v1_1, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=default_spy_3, top_k=1,
            allow_verified_multi_occurrence_attribution=False,
            expected_attestation_sha256=expected_digest,
        )
    assert default_spy_3.query_calls == 0

    default_spy_4 = _FourMethodAttestationSpyEngine(spec, p1, b1.source_sha256)
    with pytest.raises(ValueError, match="ENGINE_ATTESTATION_UNSUPPORTED"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", m_v1_1, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=default_spy_4, top_k=1,
            allow_verified_multi_occurrence_attribution=False,
            expected_attestation_sha256=expected_digest,
        )
    assert default_spy_4.query_calls == 0
    assert default_spy_4.received_attestations == []


def test_retrieve_multi_source_opt_in_attestation_fails_closed_without_callable_multi_query(
    tmp_path: Path,
) -> None:
    p1, b1, m_v1_1, rt, spec = _make_single_source_attestation_fixture(tmp_path)
    expected_digest = "a" * 64

    for spy_cls in (_ThreeMethodAttestationSpyEngine, _NonCallableMultiAttestationSpyEngine):
        spy = spy_cls(spec, p1, b1.source_sha256)
        with pytest.raises(ValueError, match="ENGINE_ATTESTATION_UNSUPPORTED"):
            multi_source_retrieval.retrieve_multi_source(
                tmp_path / "no_idx", m_v1_1, "red",
                runtime=rt, semantic_space=rt.semantic_space, engine=spy, top_k=1,
                allow_verified_multi_occurrence_attribution=True,
                expected_attestation_sha256=expected_digest,
            )
        assert spy.query_calls == 0


def test_retrieve_multi_source_opt_in_attestation_forwards_digest_to_multi_location_query(
    tmp_path: Path,
) -> None:
    p1, b1, m_v1_1, rt, spec = _make_single_source_attestation_fixture(tmp_path)
    expected_digest = "a" * 64
    verified_spy = _FourMethodAttestationSpyEngine(spec, p1, b1.source_sha256)

    res = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "no_idx", m_v1_1, "red",
        runtime=rt, semantic_space=rt.semantic_space, engine=verified_spy, top_k=1,
        allow_verified_multi_occurrence_attribution=True,
        expected_attestation_sha256=expected_digest,
    )
    assert verified_spy.query_calls == 0
    assert verified_spy.received_attestations == [expected_digest]
    assert len(res.candidates) == 1
    assert res.candidates[0].occurrence_id == "occ_1"


def test_retrieve_multi_source_native_temporal_evidence_qualification(tmp_path: Path) -> None:
    p1, b1, m_v1_1, rt, spec = _make_single_source_attestation_fixture(tmp_path)
    entry = m_v1_1.entries[0]
    assert entry.occurrence_id is not None
    valid_evidence = multi_source_retrieval.NativeTemporalEvidence(
        start_pts=10,
        end_pts_exclusive=40,
        timebase_num=1,
        timebase_den=25,
        source_revision_id=b1.revision_id,
        source_sha256=b1.source_sha256,
        occurrence_id=entry.occurrence_id,
        stream_index=0,
        generation_id=spec.generation_id,
        space_id=spec.space_id,
        provenance="RETRIEVAL_WINDOW",
    )
    bad_evidence = multi_source_retrieval.NativeTemporalEvidence(
        start_pts=40,
        end_pts_exclusive=40,
        timebase_num=1,
        timebase_den=25,
        source_revision_id=b1.revision_id,
        source_sha256=b1.source_sha256,
        occurrence_id=entry.occurrence_id,
        stream_index=0,
        generation_id=spec.generation_id,
        space_id=spec.space_id,
        provenance="RETRIEVAL_WINDOW",
    )

    class _IntervalEngine:
        def __init__(self, evidence: object) -> None:
            self._evidence = evidence

        def build_generation_spec(self, _space):
            return spec

        def query(self, *args, **kwargs):
            hit = SimpleNamespace(
                query="red", rank=1, score=0.9, row_id=0,
                source_path=str(p1), source_sha256=b1.source_sha256,
                pts=10, timebase_num=1, timebase_den=25,
                timestamp_human="00:00:00.400", thumbnail_path=None,
                thumbnail_status="MISSING", stream_index=0,
                temporal_interval_evidence=self._evidence,
            )
            return {"red": (hit,)}

    ok = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "no_idx", m_v1_1, "red",
        runtime=rt, semantic_space=rt.semantic_space,
        engine=_IntervalEngine(valid_evidence), top_k=1,
    )
    cand = ok.candidates[0]
    assert cand.candidate_type == "INTERVAL"
    assert cand.interval_availability == "AVAILABLE"
    assert cand.interval_start_pts == 10
    assert cand.interval_end_pts_exclusive == 40
    assert cand.interval_timebase_num == 1
    assert cand.interval_timebase_den == 25
    assert cand.interval_provenance == "RETRIEVAL_WINDOW"

    rejected = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "no_idx", m_v1_1, "red",
        runtime=rt, semantic_space=rt.semantic_space,
        engine=_IntervalEngine(bad_evidence), top_k=1,
    )
    bad_cand = rejected.candidates[0]
    assert bad_cand.candidate_type == "POINT"
    assert bad_cand.interval_availability == "UNAVAILABLE"
    assert bad_cand.interval_start_pts is None


def test_retrieve_multi_source_metadata_filter_and_coverage(tmp_path: Path) -> None:
    p1, b1, m_v1_1, rt, spec = _make_single_source_attestation_fixture(tmp_path)

    class _NoFilterEngine:
        def build_generation_spec(self, _space):
            return spec

        def query(self, *args, **kwargs):
            return {"red": ()}

    with pytest.raises(ValueError, match="FILTERED_QUERY_PATH_REQUIRED"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", m_v1_1, "red",
            runtime=rt, semantic_space=rt.semantic_space,
            engine=_NoFilterEngine(), top_k=1, metadata_filter=object(),
        )

    class _FilteredEngine:
        def __init__(self) -> None:
            self.seen_filters: list[object] = []

        def build_generation_spec(self, _space):
            return spec

        def query_multi_locations(
            self, _root, _spec, texts, _embedder, *, top_k,
            metadata_filter=None, coverage_out=None, expected_attestation_sha256=None,
        ):
            self.seen_filters.append((metadata_filter, expected_attestation_sha256))
            if coverage_out is not None:
                coverage_out.append(SimpleNamespace(state="PARTIAL", unknown_rows=3))
            hit = SimpleNamespace(
                query="red", rank=1, score=0.9, row_id=0,
                registered_locations=(str(p1),), source_sha256=b1.source_sha256,
                pts=10, timebase_num=1, timebase_den=25,
                timestamp_human="00:00:00.400", thumbnail_path=None,
                thumbnail_status="MISSING", stream_index=0,
            )
            return {t: (hit,) for t in texts}

    filt = {"codec": "h264"}
    eng = _FilteredEngine()
    res = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "no_idx", m_v1_1, "red",
        runtime=rt, semantic_space=rt.semantic_space, engine=eng,
        top_k=1, metadata_filter=filt, expected_attestation_sha256="a" * 64,
    )
    assert eng.seen_filters == [(filt, "a" * 64)]
    assert res.metadata_filter_state == "PARTIAL"
    assert res.metadata_unknown_rows == 3
    assert len(res.candidates) == 1


def test_observe_source_availability_nofollow(tmp_path: Path) -> None:
    regular = tmp_path / "clip.mp4"
    regular.write_bytes(b"ok")
    missing = tmp_path / "missing.mp4"
    link = tmp_path / "link.mp4"
    link.symlink_to(regular)

    assert source_adapter._observe_source_availability_nofollow(regular) == "AVAILABLE"
    assert source_adapter._observe_source_availability_nofollow(missing) == "UNAVAILABLE"
    assert source_adapter._observe_source_availability_nofollow(link) == "NOT_OBSERVED"

