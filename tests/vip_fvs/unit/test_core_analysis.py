from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace

import numpy as np
import pytest

from persistent_local_index.model_space import SemanticSpace, build_generation_spec
from persistent_local_index.storage import SCHEMA_SQL
from vip_fvs.core_analysis import CoreAnalysisRefusal, CoreAnalysisRequest, analyze_local_video
from vip_fvs.local_semantic import checked_runtime
from vip_fvs.query_analysis_authorization import SyntheticFixtureGrant
from vip_fvs.source_snapshot import SourceSnapshotStore


def _setup(tmp_path: Path, *, hit_count=2, sample_count=2, fail=0):
    tmp_path.mkdir(parents=True, exist_ok=True)
    source = tmp_path / "synthetic-video.bin"
    source.write_bytes(b"generated synthetic fixture bytes")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    out = tmp_path / "output"; out.mkdir()
    revision = "rev-synth-1"
    store = SourceSnapshotStore(tmp_path / "snapshot-store", max_source_bytes=1024,
                                max_store_bytes=16 * 1024 * 1024)
    snapshot = store.capture(source, expected_sha256=digest, authorization_id="fixture-grant-1",
                             source_revision_id=revision)
    index_root = tmp_path / "index"
    space = SemanticSpace("fixture-model", "fixture-rev", "a" * 64, "b" * 64, "c" * 64, "padding=max_length", 2, "float32", "l2")
    runtime = checked_runtime(image_embedder=lambda imgs: np.ones((len(imgs), 2), dtype=np.float32),
                              text_embedder=lambda texts: np.ones((len(texts), 2), dtype=np.float32),
                              semantic_space=space, fake=True, runtime_identity="synthetic-runtime")
    spec = build_generation_spec(space)
    gen = index_root / "generations" / spec.generation_id
    gen.mkdir(parents=True)
    manifest = {"schema_version": spec.schema_version, "generation_id": spec.generation_id, "space_id": spec.space_id,
                "space": asdict(space), "sampling_policy_id": spec.sampling_policy_id,
                "sampling_policy_version": spec.sampling_policy_version,
                "sampling_interval_seconds": spec.sampling_interval_seconds,
                "selected_stream_policy": spec.selected_stream_policy, "embedding_dim": 2,
                "dtype": "float32", "normalization": "l2", "committed_rows": sample_count}
    manifest_path = gen / "manifest.json"; manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    conn = sqlite3.connect(gen / "index.sqlite"); conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_SQL)
    conn.execute("INSERT INTO generation_state VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?)",
                  (spec.generation_id, spec.schema_version, spec.space_id, spec.sampling_policy_id,
                   spec.sampling_policy_version, spec.sampling_interval_seconds, sample_count, sample_count * 8))
    conn.execute("INSERT INTO source_objects VALUES (?, NULL, ?, 2, 'fixture', 2, 2, 1, 90000, NULL, 'COMPLETE', 0, ?, 'fixture', 1)",
                  (digest, source.stat().st_size, sample_count))
    conn.execute("INSERT INTO source_locations VALUES (?, ?, ?, 1, 'fixture')", (str(snapshot.snapshot_path), digest, source.stat().st_size))
    for row_id in range(sample_count):
        pts = (row_id + 1) * 9000
        conn.execute("INSERT INTO samples VALUES (?, ?, 2, ?, 1, 90000, ?, ?, ?, 1)",
                     (row_id, digest, pts, pts / 90000, str(pts / 90000), f"thumbs/{row_id}.jpg"))
    conn.commit(); conn.close(); (gen / "vectors.f32").write_bytes(b"\0" * (sample_count * 8))
    hits = [SimpleNamespace(row_id=i, rank=i + 1, score=0.9 - i * 0.1, source_sha256=digest,
                            source_revision_id="rev-synth-1", stream_index=2, pts=(i + 1) * 9000,
                            timebase_num=1, timebase_den=90000) for i in range(hit_count)]

    class Engine:
        def build_generation_spec(self, _space): return spec
        def index_source(self, *_args): return SimpleNamespace(indexed=1, skipped=0, reused=0, failed=fail)
        def query(self, _root, _spec, texts, _embedder, *, top_k): return {texts[0]: tuple(hits[:top_k])}

    probe = SimpleNamespace(source_path=snapshot.snapshot_path, source_locator=str(source), source_revision_id=revision, source_sha256=digest,
                            source_byte_count=source.stat().st_size, selected_stream_index=2,
                            timebase_num=1, timebase_den=90000, probe_digest="d" * 64)
    from persistent_local_index.model_space import semantic_space_id
    query_digest = hashlib.sha256(json.dumps("red kite", ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()
    grant = SyntheticFixtureGrant(
        occurrence_id="fixture-occurrence-1", authorization_id="fixture-grant-1", generator="core-analysis-test-fixture",
        source_locator=str(source), source_revision_id=revision, source_sha256=digest,
        source_byte_count=source.stat().st_size, selected_stream_index=2,
        timebase_num=1, timebase_den=90000, query_digest=query_digest,
        model_identity=space.model_identity, model_revision=space.frozen_revision,
        weights_sha256=space.weights_sha256, semantic_space_id=semantic_space_id(space),
        output_root=str(out.resolve()), expires_at="2099-01-01T00:00:00+00:00", record_digest="e" * 64,
    )
    request = CoreAnalysisRequest(source, "red kite", index_root, out, Path("report.json"), "attempt-synth-1",
                                  revision, runtime, space, Engine(), 2, 5, False, probe,
                                  fixture_grant=grant, source_snapshot=snapshot)
    return request, hits, out


def test_two_ranked_hits_have_distinct_pts_and_same_revision(tmp_path):
    request, _, _ = _setup(tmp_path)
    outcome = analyze_local_video(request)
    assert outcome is not None
    assert outcome.report["result_kind"] == "MATCHES_FOUND"
    assert [hit["source_pts"] for hit in outcome.report["matches"]] == [9000, 18000]
    assert {hit["source_revision_id"] for hit in outcome.report["matches"]} == {"rev-synth-1"}


def test_zero_source_scoped_matches_is_success(tmp_path):
    request, _, _ = _setup(tmp_path, hit_count=0, sample_count=0)
    outcome = analyze_local_video(request)
    assert outcome.report["stage_status"] == "SUCCEEDED"
    assert outcome.report["result_kind"] == "ZERO_MATCH"
    assert outcome.report["matches"] == []


def test_topk_saturated_total_is_not_observed(tmp_path):
    request, _, _ = _setup(tmp_path, hit_count=2)
    request = CoreAnalysisRequest(**{**request.__dict__, "top_k": 1})
    outcome = analyze_local_video(request)
    assert outcome.report["match_count"] == {"returned": 1, "total_eligible": "NOT_OBSERVED", "total_eligible_state": "NOT_OBSERVED"}


def test_invalid_score_refuses_and_does_not_publish(tmp_path):
    request, hits, out = _setup(tmp_path)
    hits[0].score = float("nan")
    with pytest.raises(CoreAnalysisRefusal, match="SEARCH_HIT_RANK_OR_SCORE_INVALID"):
        analyze_local_video(request)
    assert not (out / "report.json").exists()


def test_wrong_revision_or_stream_refuses(tmp_path):
    request, hits, out = _setup(tmp_path)
    hits[0].stream_index = 1
    with pytest.raises(CoreAnalysisRefusal, match="SEARCH_HIT_SAMPLE_ROW_MISMATCH"):
        analyze_local_video(request)
    assert not (out / "report.json").exists()


def test_real_mode_stops_before_source_or_probe_access(tmp_path):
    request, _, _ = _setup(tmp_path)
    request = CoreAnalysisRequest(**{**request.__dict__, "source_path": tmp_path / "missing-protected.mp4", "real_mode": True, "probe_binding": None})
    with pytest.raises(CoreAnalysisRefusal, match="QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED"):
        analyze_local_video(request)


def test_real_product_path_refuses_before_query_authorization_adapter(monkeypatch, tmp_path):
    import vip_fvs.query_analysis_authorization as query_authorization

    request, _, _ = _setup(tmp_path)
    request = CoreAnalysisRequest(**{**request.__dict__, "real_mode": True})
    monkeypatch.setattr(query_authorization, "require_query_analysis_authorization",
                        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("REAL authorization adapter called")))
    with pytest.raises(CoreAnalysisRefusal, match="QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED"):
        analyze_local_video(request)


def test_no_fake_default_and_no_report_after_index_failure(tmp_path):
    request, _, out = _setup(tmp_path, fail=1)
    request = CoreAnalysisRequest(**{**request.__dict__, "runtime": SimpleNamespace(fake=False)})
    with pytest.raises(CoreAnalysisRefusal, match="QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED"):
        analyze_local_video(request)
    request, _, out = _setup(tmp_path / "second", fail=1)
    with pytest.raises(CoreAnalysisRefusal, match="INDEXING_FAILED"):
        analyze_local_video(request)
    assert not (out / "report.json").exists()


def test_output_report_has_no_caption_or_editorial_action(tmp_path):
    request, _, _ = _setup(tmp_path)
    outcome = analyze_local_video(request)
    assert "caption" not in json.dumps(outcome.report).lower()
    assert "editorial_plan" not in outcome.report
    assert "render" not in outcome.report
