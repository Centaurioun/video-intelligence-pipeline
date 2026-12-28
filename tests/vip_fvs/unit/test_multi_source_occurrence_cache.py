"""Unit and adversarial tests for query-scoped manifest maps and occurrence cache."""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
from types import MappingProxyType, SimpleNamespace

import pytest

from gate0.policy import PolicyDecision
from persistent_local_index import model_space
from vip_fvs import _manifest_binding, multi_source_retrieval, source_adapter
from vip_fvs.local_semantic import CheckedLocalSemanticRuntime
from vip_fvs.reels_contracts import (
    MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    MULTI_SOURCE_MANIFEST_V1_SCHEMA,
    OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
)
from vip_fvs.retrieval_adapter import fake_image_embedder, fake_semantic_space, fake_text_embedder
from vip_fvs.semantic_index import LocatedSearchHit


_EXPECTED_EGRESS_DIGEST = "a" * 64


def _policy(revision_id: str, decision_id: str) -> PolicyDecision:
    return PolicyDecision(
        policy_decision_id=decision_id,
        revision_scope=(revision_id,),
        purpose="DISCOVER",
        sensitivity_consent="SYNTHETIC",
        allowed_artifact_types=("source_manifest", "discovery_authorization"),
        provider_model_boundary="local_only",
        retention_class="SOURCE_REFERENCE",
        expires_at="2099-01-01T00:00:00Z",
        revocation_ref=None,
        egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
        decision="ALLOW",
        effective_at_use=True,
    )


def _runtime() -> CheckedLocalSemanticRuntime:
    return CheckedLocalSemanticRuntime(
        image_embedder=fake_image_embedder,
        text_embedder=fake_text_embedder,
        semantic_space=fake_semantic_space(),
        fake=True,
        runtime_identity="test-occurrence-cache",
    )


class _FakeEngine:
    def __init__(self, spec, hits) -> None:
        self._spec = spec
        self._hits = tuple(hits)

    def build_generation_spec(self, space):
        return self._spec

    def index_source(self, *args, **kwargs):
        raise AssertionError("not used")

    def _return_hits(self, args, kwargs):
        texts = kwargs["texts"] if "texts" in kwargs else args[2]
        return {t: self._hits for t in texts}

    def query(self, *args, **kwargs):
        return self._return_hits(args, kwargs)

    def query_multi_locations(self, *args, **kwargs):
        return self._return_hits(args, kwargs)


def _build_v1_fixture(tmp_path: Path):
    media_dir = tmp_path / "media"
    media_dir.mkdir(exist_ok=True)
    p_a = media_dir / "amber.mp4"
    p_b = media_dir / "amber_copy.mp4"
    p_c = media_dir / "azure.mp4"
    p_a.write_bytes(b"identical-bytes")
    p_b.write_bytes(b"identical-bytes")
    p_c.write_bytes(b"unique-bytes")

    b_a = source_adapter.inventory_source(
        p_a, tmp_path / "inv_a", _policy("rev_a", "pol_a"),
        occurrence_id="occ_a", revision_id="rev_a", content_id="cnt_ab",
        selected_stream_index=0, now="2026-01-01T00:00:00Z",
        expected_egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
    )
    b_b = source_adapter.inventory_source(
        p_b, tmp_path / "inv_b", _policy("rev_b", "pol_b"),
        occurrence_id="occ_b", revision_id="rev_b", content_id="cnt_ab",
        selected_stream_index=0, now="2026-01-01T00:00:00Z",
        expected_egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
    )
    b_c = source_adapter.inventory_source(
        p_c, tmp_path / "inv_c", _policy("rev_c", "pol_c"),
        occurrence_id="occ_c", revision_id="rev_c", content_id="cnt_c",
        selected_stream_index=0, now="2026-01-01T00:00:00Z",
        expected_egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
    )
    manifest = source_adapter.build_multi_source_manifest((b_a, b_b, b_c))
    sm_paths = (
        tmp_path / "inv_a" / "source_manifest.json",
        tmp_path / "inv_b" / "source_manifest.json",
        tmp_path / "inv_c" / "source_manifest.json",
    )
    return (p_a, p_b, p_c), (b_a, b_b, b_c), manifest, sm_paths


def _make_located_hits(paths, bindings) -> tuple[LocatedSearchHit, ...]:
    p_a, p_b, p_c = paths
    b_a, _, b_c = bindings
    return (
        LocatedSearchHit(
            query="q", rank=1, score=0.95, row_id=10,
            source_path=None, registered_locations=(str(p_a), str(p_b)),
            source_sha256=b_a.source_sha256, pts=50, timebase_num=1, timebase_den=25,
            timestamp_human="00:00:02.000", thumbnail_path=None, thumbnail_status="MISSING",
            stream_index=0,
        ),
        LocatedSearchHit(
            query="q", rank=2, score=0.91, row_id=11,
            source_path=None, registered_locations=(str(p_a), str(p_b)),
            source_sha256=b_a.source_sha256, pts=75, timebase_num=1, timebase_den=25,
            timestamp_human="00:00:03.000", thumbnail_path=None, thumbnail_status="MISSING",
            stream_index=0,
        ),
        LocatedSearchHit(
            query="q", rank=3, score=0.88, row_id=20,
            source_path=str(p_c), registered_locations=(str(p_c),),
            source_sha256=b_c.source_sha256, pts=2, timebase_num=1, timebase_den=1,
            timestamp_human="00:00:02.000", thumbnail_path=None, thumbnail_status="MISSING",
            stream_index=0,
        ),
        LocatedSearchHit(
            query="q", rank=4, score=0.85, row_id=21,
            source_path=str(p_c), registered_locations=(str(p_c),),
            source_sha256=b_c.source_sha256, pts=4, timebase_num=1, timebase_den=1,
            timestamp_human="00:00:04.000", thumbnail_path=None, thumbnail_status="MISSING",
            stream_index=0,
        ),
    )


def test_default_bind_hit_preserves_exact_locator_and_immutability(tmp_path: Path) -> None:
    (p_a, _, p_c), (b_a, _, b_c), manifest, _ = _build_v1_fixture(tmp_path)
    lookup = _manifest_binding.resolve_manifest_lookup(
        source_adapter.index_multi_source_manifest(manifest)
    )
    locator_map = lookup.entries_by_locator_and_sha256
    sha_map = lookup.entries_by_sha256
    assert isinstance(locator_map, MappingProxyType)
    assert isinstance(sha_map, MappingProxyType)

    exact_hit = SimpleNamespace(source_path=str(p_a), source_sha256=b_a.source_sha256)
    bound = multi_source_retrieval._bind_hit(exact_hit, locator_map)
    assert str(bound.source_path) == str(p_a)

    # Unnormalized equivalent path MUST NOT resolve/match exact locator.
    non_canonical = f"{p_a.parent}/../media/{p_a.name}"
    non_canonical_hit = SimpleNamespace(source_path=non_canonical, source_sha256=b_a.source_sha256)
    with pytest.raises(ValueError, match="MULTI_SOURCE_HIT_MANIFEST_BINDING_FAILED"):
        multi_source_retrieval._bind_hit(non_canonical_hit, locator_map)

    # Duplicate map entry (>1 match) MUST fail closed.
    dup_map = MappingProxyType({(str(p_c), b_c.source_sha256): (manifest.entries[2], manifest.entries[2])})
    dup_hit = SimpleNamespace(source_path=str(p_c), source_sha256=b_c.source_sha256)
    with pytest.raises(ValueError, match="MULTI_SOURCE_HIT_MANIFEST_BINDING_FAILED"):
        multi_source_retrieval._bind_hit(dup_hit, dup_map)


def test_multi_query_multi_hit_reads_each_source_manifest_and_auth_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths, bindings, manifest, sm_paths = _build_v1_fixture(tmp_path)
    hits = _make_located_hits(paths, bindings)
    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    engine = _FakeEngine(spec, hits)

    read_counts: Counter[str] = Counter()
    orig_read = _manifest_binding._read_regular_file_bytes

    def _spy_read(path, *args, **kwargs):
        read_counts[os.fspath(path)] += 1
        return orig_read(path, *args, **kwargs)

    monkeypatch.setattr(_manifest_binding, "_read_regular_file_bytes", _spy_read)

    # Include duplicate source_manifest_paths entries across 3 queries x 4 hits.
    result = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "no_idx",
        manifest,
        ("red", "amber", "azure"),
        runtime=rt,
        semantic_space=rt.semantic_space,
        engine=engine,
        top_k=4,
        allow_verified_multi_occurrence_attribution=True,
        source_manifest_paths=(*sm_paths, sm_paths[0]),
        allowed_inventory_root=tmp_path,
    )

    assert len(result.candidates) == 18  # 3 queries * (2*2 + 2*1) expanded candidates
    assert {c.occurrence_id for c in result.candidates} == {"occ_a", "occ_b", "occ_c"}
    for sm in sm_paths:
        assert read_counts[os.fspath(sm)] == 1
        assert read_counts[os.fspath(sm.parent / "discovery_authorizations.jsonl")] == 1


def test_inventory_payload_occurrence_recovery_memoized_per_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths, bindings, manifest, _ = _build_v1_fixture(tmp_path)
    hits = _make_located_hits(paths, bindings)
    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    engine = _FakeEngine(spec, hits)

    calls: Counter[str] = Counter()
    orig_recover = _manifest_binding.recover_occurrence_id_from_inventory_payload

    def _spy_recover(entry, payload):
        calls[entry.revision_id] += 1
        return orig_recover(entry, payload)

    monkeypatch.setattr(_manifest_binding, "recover_occurrence_id_from_inventory_payload", _spy_recover)

    result = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "no_idx",
        manifest,
        ("q1", "q2", "q3"),
        runtime=rt,
        semantic_space=rt.semantic_space,
        engine=engine,
        top_k=4,
        allow_verified_multi_occurrence_attribution=True,
        inventory_payloads=tuple(b.inventory for b in bindings),
    )

    assert len(result.candidates) == 18
    assert dict(calls) == {"rev_a": 1, "rev_b": 1, "rev_c": 1}


def test_cache_is_not_shared_across_separate_retrieve_calls(tmp_path: Path) -> None:
    paths, bindings, manifest, sm_paths = _build_v1_fixture(tmp_path)
    hits = _make_located_hits(paths, bindings)
    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    engine = _FakeEngine(spec, hits)

    first = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "no_idx", manifest, "red",
        runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=4,
        allow_verified_multi_occurrence_attribution=True,
        source_manifest_paths=sm_paths, allowed_inventory_root=tmp_path,
    )
    assert {c.occurrence_id for c in first.candidates} == {"occ_a", "occ_b", "occ_c"}

    # Tamper source_manifest.json on disk between separate calls: second call MUST observe it.
    doc = json.loads(sm_paths[0].read_text(encoding="utf-8"))
    doc["records"][0]["payload"]["occurrence_id"] = "occ_tampered"
    sm_paths[0].write_text(json.dumps(doc), encoding="utf-8")

    with pytest.raises(ValueError, match=OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", manifest, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=4,
            allow_verified_multi_occurrence_attribution=True,
            source_manifest_paths=sm_paths, allowed_inventory_root=tmp_path,
        )


def test_adversarial_duplicate_keys_non_finite_and_digest_mismatches_fail_closed(
    tmp_path: Path,
) -> None:
    paths, bindings, manifest, sm_paths = _build_v1_fixture(tmp_path)
    hits = (_make_located_hits(paths, bindings)[0],)
    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    engine = _FakeEngine(spec, hits)
    orig_sm_bytes = sm_paths[0].read_bytes()
    auth_path = sm_paths[0].parent / "discovery_authorizations.jsonl"
    orig_auth_bytes = auth_path.read_bytes()

    # 1. Duplicate JSON keys in source_manifest.json.
    sm_paths[0].write_text('{"records": [], "records": []}', encoding="utf-8")
    with pytest.raises(ValueError, match=OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", manifest, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=2,
            allow_verified_multi_occurrence_attribution=True,
            source_manifest_paths=sm_paths, allowed_inventory_root=tmp_path,
        )

    # 2. Non-finite JSON constant (NaN) in source_manifest.json.
    sm_paths[0].write_text('{"records": [NaN], "revision_ids": []}', encoding="utf-8")
    with pytest.raises(ValueError, match=OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", manifest, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=2,
            allow_verified_multi_occurrence_attribution=True,
            source_manifest_paths=sm_paths, allowed_inventory_root=tmp_path,
        )
    sm_paths[0].write_bytes(orig_sm_bytes)

    # 3. Duplicate JSON keys in discovery_authorizations.jsonl.
    auth_path.write_text('{"record_digest": "a", "record_digest": "b"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match=OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", manifest, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=2,
            allow_verified_multi_occurrence_attribution=True,
            source_manifest_paths=sm_paths, allowed_inventory_root=tmp_path,
        )
    auth_path.write_bytes(orig_auth_bytes)

    # 4. Mismatched inventory_payload_digest in manifest entry.
    bad_entry = replace(manifest.entries[0], inventory_payload_digest="f" * 64)
    bad_entries = (bad_entry, *manifest.entries[1:])
    bad_manifest = source_adapter.MultiSourceManifest(
        bad_entries, manifest.manifest_digest, schema_version=MULTI_SOURCE_MANIFEST_V1_SCHEMA
    )
    with pytest.raises(ValueError, match=OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", bad_manifest, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=2,
            allow_verified_multi_occurrence_attribution=True,
            source_manifest_paths=sm_paths, allowed_inventory_root=tmp_path,
        )


def test_adversarial_symlink_hardlink_and_escape_preserve_security_errors(tmp_path: Path) -> None:
    paths, bindings, manifest, sm_paths = _build_v1_fixture(tmp_path)
    hits = (_make_located_hits(paths, bindings)[2],)  # single-occurrence entry p_c
    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    engine = _FakeEngine(spec, hits)

    sym_sm = tmp_path / "sym_sm.json"
    sym_sm.symlink_to(sm_paths[2])
    with pytest.raises(ValueError, match="SOURCE_MANIFEST_SYMLINK_REFUSED"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", manifest, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=1,
            allow_verified_multi_occurrence_attribution=True,
            source_manifest_paths=(sym_sm,),
        )

    hl_sm = tmp_path / "hl_sm.json"
    os.link(sm_paths[2], hl_sm)
    try:
        with pytest.raises(ValueError, match="SOURCE_MANIFEST_HARDLINK_REFUSED"):
            multi_source_retrieval.retrieve_multi_source(
                tmp_path / "no_idx", manifest, "red",
                runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=1,
                allow_verified_multi_occurrence_attribution=True,
                source_manifest_paths=(hl_sm,),
            )
    finally:
        hl_sm.unlink()

    allowed = tmp_path / "isolated_allowed"
    allowed.mkdir()
    with pytest.raises(ValueError, match="SOURCE_MANIFEST_PATH_ESCAPE"):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", manifest, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=1,
            allow_verified_multi_occurrence_attribution=True,
            source_manifest_paths=(sm_paths[2],),
            allowed_inventory_root=allowed,
        )

    # Symlinked discovery_authorizations.jsonl fails closed with OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST.
    auth_c = sm_paths[2].parent / "discovery_authorizations.jsonl"
    real_auth = tmp_path / "real_auth_c.jsonl"
    real_auth.write_bytes(auth_c.read_bytes())
    auth_c.unlink()
    auth_c.symlink_to(real_auth)
    with pytest.raises(ValueError, match=OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST):
        multi_source_retrieval.retrieve_multi_source(
            tmp_path / "no_idx", manifest, "red",
            runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=1,
            allow_verified_multi_occurrence_attribution=True,
            source_manifest_paths=(sm_paths[2],),
        )


def _build_large_manifest(tmp_path: Path, count: int) -> source_adapter.MultiSourceManifest:
    entries = []
    for idx in range(count):
        sha = hashlib.sha256(f"clip-{idx}".encode("utf-8")).hexdigest()
        entries.append(
            source_adapter.SourceManifestEntry(
                revision_id=f"rev_{idx:04d}",
                content_id=f"cnt_{idx:04d}",
                source_path=tmp_path / f"clip_{idx:04d}.mp4",
                source_sha256=sha,
                selected_stream_index=0,
                selection_source="config",
                inventory_digest=hashlib.sha256(f"inv-{idx}".encode("utf-8")).hexdigest(),
                policy_decision_ref="pol_large",
                custody_state="PRESERVED",
                occurrence_id=f"occ_{idx:04d}",
                occurrence_identity_state="VERIFIED",
            )
        )
    ordered = tuple(entries)
    body = source_adapter._manifest_body(ordered, schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA)
    digest = hashlib.sha256(source_adapter._canonical_manifest_bytes(body)).hexdigest()
    return source_adapter.MultiSourceManifest(
        ordered, digest, schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    )


def test_large_manifest_default_and_opt_in_binding_exactness(tmp_path: Path) -> None:
    manifest = _build_large_manifest(tmp_path, 250)
    rt = _runtime()
    spec = model_space.build_generation_spec(rt.semantic_space)
    sampled = (manifest.entries[0], manifest.entries[42], manifest.entries[123], manifest.entries[249])
    hits = tuple(
        LocatedSearchHit(
            query="q", rank=rank, score=1.0 - 0.05 * rank, row_id=rank,
            source_path=str(e.source_path), registered_locations=(str(e.source_path),),
            source_sha256=e.source_sha256, pts=rank * 25, timebase_num=1, timebase_den=25,
            timestamp_human="00:00:01.000", thumbnail_path=None, thumbnail_status="MISSING",
            stream_index=0,
        )
        for rank, e in enumerate(sampled, start=1)
    )
    engine = _FakeEngine(spec, hits)

    default_res = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "no_idx", manifest, ("q1", "q2", "q3"),
        runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=4,
    )
    opt_in_res = multi_source_retrieval.retrieve_multi_source(
        tmp_path / "no_idx", manifest, ("q1", "q2", "q3"),
        runtime=rt, semantic_space=rt.semantic_space, engine=engine, top_k=4,
        allow_verified_multi_occurrence_attribution=True,
    )
    assert len(default_res.candidates) == 12
    assert len(opt_in_res.candidates) == 12
    assert tuple(c.occurrence_id for c in default_res.candidates) == tuple(
        c.occurrence_id for c in opt_in_res.candidates
    )
    assert tuple(c.source_path for c in default_res.candidates) == tuple(
        c.source_path for c in opt_in_res.candidates
    )
