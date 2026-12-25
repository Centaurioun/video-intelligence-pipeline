from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace

import numpy as np
import pytest

from persistent_local_index.model_space import SemanticSpace, build_generation_spec, semantic_space_id
from persistent_local_index.storage import SCHEMA_SQL
from vip_fvs.core_analysis import CoreAnalysisRefusal, CoreAnalysisRequest, analyze_local_video
from vip_fvs.local_semantic import checked_runtime
from vip_fvs.retrieval_adapter import EmbedderProvenance, tag_embedder
from vip_fvs.pilot_authorization import PilotAuthorization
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
    runtime = checked_runtime(
        image_embedder=tag_embedder(lambda imgs: np.ones((len(imgs), 2), dtype=np.float32), EmbedderProvenance.SYNTHETIC_FAKE),
        text_embedder=tag_embedder(lambda texts: np.ones((len(texts), 2), dtype=np.float32), EmbedderProvenance.SYNTHETIC_FAKE),
        semantic_space=space, provenance=EmbedderProvenance.SYNTHETIC_FAKE, runtime_identity="synthetic-runtime",
    )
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
    conn.execute("INSERT INTO generation_state (singleton, generation_id, schema_version, space_id, sampling_policy_id, sampling_policy_version, sampling_interval_seconds, committed_row_count, committed_vector_bytes, provenance_contract_version) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                  (spec.generation_id, spec.schema_version, spec.space_id, spec.sampling_policy_id,
                   spec.sampling_policy_version, spec.sampling_interval_seconds, sample_count, sample_count * 8,
                   spec.provenance_contract_version))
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


def _setup_real(tmp_path: Path, *, hit_count=2, sample_count=2, fail=0,
                wrong_query=False, wrong_model=False, wrong_weights=False,
                missing_op=False, snapshot_mismatch=False, alter_source=False):
    tmp_path.mkdir(parents=True, exist_ok=True)
    source = (tmp_path / "real-video.bin").resolve()
    source.write_bytes(b"authorized real video fixture bytes")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    out = (tmp_path / "output").resolve()
    out.mkdir(exist_ok=True)
    model_root = (tmp_path / "model").resolve()
    model_root.mkdir(exist_ok=True)
    revision = "rev-real-1"
    auth_id = "pilot-auth-real-01"

    store = SourceSnapshotStore(tmp_path / "snapshot-store", max_source_bytes=1024,
                                max_store_bytes=16 * 1024 * 1024)
    snapshot = store.capture(source, expected_sha256=digest, authorization_id=auth_id,
                             source_revision_id=revision)
    if snapshot_mismatch:
        snapshot = SourceSnapshotStore(tmp_path / "other-store", max_source_bytes=1024,
                                       max_store_bytes=16 * 1024 * 1024).capture(
            source, expected_sha256=digest, authorization_id="different-auth-id",
            source_revision_id=revision,
        )

    index_root = (tmp_path / "index").resolve()
    space = SemanticSpace("fixture-model", "fixture-rev", "a" * 64, "b" * 64, "c" * 64, "padding=max_length", 2, "float32", "l2")
    runtime = checked_runtime(
        image_embedder=tag_embedder(lambda imgs: np.ones((len(imgs), 2), dtype=np.float32), EmbedderProvenance.REAL_LOCAL_MODEL),
        text_embedder=tag_embedder(lambda texts: np.ones((len(texts), 2), dtype=np.float32), EmbedderProvenance.REAL_LOCAL_MODEL),
        semantic_space=space, provenance=EmbedderProvenance.REAL_LOCAL_MODEL, runtime_identity="real-runtime",
    )
    spec = build_generation_spec(space)
    gen = index_root / "generations" / spec.generation_id
    gen.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema_version": spec.schema_version, "generation_id": spec.generation_id,
        "space_id": spec.space_id, "space": asdict(space),
        "sampling_policy_id": spec.sampling_policy_id,
        "sampling_policy_version": spec.sampling_policy_version,
        "sampling_interval_seconds": spec.sampling_interval_seconds,
        "selected_stream_policy": spec.selected_stream_policy, "embedding_dim": 2,
        "dtype": "float32", "normalization": "l2", "committed_rows": sample_count,
    }
    manifest_path = gen / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    conn = sqlite3.connect(gen / "index.sqlite")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_SQL)
    conn.execute(
        "INSERT INTO generation_state (singleton, generation_id, schema_version, space_id, sampling_policy_id, sampling_policy_version, sampling_interval_seconds, committed_row_count, committed_vector_bytes, provenance_contract_version) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (spec.generation_id, spec.schema_version, spec.space_id, spec.sampling_policy_id,
         spec.sampling_policy_version, spec.sampling_interval_seconds, sample_count, sample_count * 8,
         spec.provenance_contract_version),
    )
    conn.execute(
        "INSERT INTO source_objects VALUES (?, NULL, ?, 2, 'real-fixture', 2, 2, 1, 90000, NULL, 'COMPLETE', 0, ?, 'real-fixture', 1)",
        (digest, source.stat().st_size, sample_count),
    )
    conn.execute(
        "INSERT INTO source_locations VALUES (?, ?, ?, 1, 'real-fixture')",
        (str(snapshot.snapshot_path), digest, source.stat().st_size),
    )
    for row_id in range(sample_count):
        pts = (row_id + 1) * 9000
        conn.execute(
            "INSERT INTO samples VALUES (?, ?, 2, ?, 1, 90000, ?, ?, ?, 1)",
            (row_id, digest, pts, pts / 90000, str(pts / 90000), f"thumbs/{row_id}.jpg"),
        )
    conn.commit()
    conn.close()
    (gen / "vectors.f32").write_bytes(b"\0" * (sample_count * 8))

    hits = [
        SimpleNamespace(row_id=i, rank=i + 1, score=0.9 - i * 0.1, source_sha256=digest,
                        source_revision_id=revision, stream_index=2, pts=(i + 1) * 9000,
                        timebase_num=1, timebase_den=90000)
        for i in range(hit_count)
    ]

    class RealEngine:
        def build_generation_spec(self, _space):
            return spec

        def index_source(self, *_args):
            if alter_source:
                source.write_bytes(b"tampered bytes after index")
            return SimpleNamespace(indexed=1, skipped=0, reused=0, failed=fail)

        def query(self, _root, _spec, texts, _embedder, *, top_k):
            return {texts[0]: tuple(hits[:top_k])}

    probe = SimpleNamespace(
        source_path=snapshot.snapshot_path, source_locator=str(source),
        source_revision_id=revision, source_sha256=digest,
        source_byte_count=source.stat().st_size, selected_stream_index=2,
        timebase_num=1, timebase_den=90000, probe_digest="d" * 64,
    )
    query_str = "red kite"
    query_digest = hashlib.sha256(json.dumps(query_str, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()
    if wrong_query:
        query_digest = "f" * 64

    allowed_stages = ["decode", "embed", "index", "probe", "retrieve"]
    if missing_op:
        allowed_stages = ["decode", "embed", "index", "probe"]

    auth_model_root = (tmp_path / "wrong-model").resolve() if wrong_model else model_root
    auth_weights = "9" * 64 if wrong_weights else space.weights_sha256

    body = {
        "source_path": str(source),
        "source_sha256": digest,
        "purpose": "developer-local real semantic query analysis",
        "model_root": str(auth_model_root),
        "model_revision": space.frozen_revision,
        "weights_sha256": auth_weights,
        "runtime_root": str(model_root),
        "index_root": str(index_root),
        "output_root": str(out),
        "allowed_stages": allowed_stages,
        "authorization_id": auth_id,
        "source_revision_id": revision,
        "query_digest": query_digest,
        "semantic_space_id": semantic_space_id(space),
        "model_identity": space.model_identity,
        "index_digest": hashlib.sha256(json.dumps(str(index_root.resolve()), sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        "local_only": True,
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        "revoked": False,
        "selected_stream_index": 2,
        "policy_digest": "1" * 64,
        "scope_digest": "2" * 64,
    }
    record_digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    auth = PilotAuthorization(
        source_path=source,
        source_sha256=digest,
        purpose=body["purpose"],
        model_root=auth_model_root,
        model_revision=body["model_revision"],
        weights_sha256=auth_weights,
        runtime_root=model_root,
        index_root=index_root,
        output_root=out,
        allowed_stages=tuple(allowed_stages),
        authorization_id=auth_id,
        source_revision_id=revision,
        query_digest=query_digest,
        semantic_space_id=body["semantic_space_id"],
        model_identity=body["model_identity"],
        index_digest=body["index_digest"],
        local_only=True,
        expires_at=body["expires_at"],
        revoked=False,
        selected_stream_index=2,
        policy_digest="1" * 64,
        scope_digest="2" * 64,
        record_digest=record_digest,
    )

    request = CoreAnalysisRequest(
        source_path=source,
        query=query_str,
        index_root=index_root,
        output_root=out,
        report_path=Path("report.json"),
        attempt_id="attempt-real-1",
        source_revision_id=revision,
        runtime=runtime,
        semantic_space=space,
        engine=RealEngine(),
        selected_stream_index=2,
        top_k=5,
        real_mode=True,
        probe_binding=probe,
        fixture_grant=None,
        source_snapshot=snapshot,
        authorization=auth,
        model_root=model_root,
    )
    return request, auth, out


def test_authorized_real_mode_execution(tmp_path):
    request, auth, out = _setup_real(tmp_path)
    outcome = analyze_local_video(request)
    assert outcome is not None
    assert outcome.report["stage_status"] == "SUCCEEDED"
    assert outcome.report["runtime_mode"] == "REAL"
    assert outcome.report["source"]["pilot_authorization_digest"] == auth.record_digest
    assert outcome.report["source"]["authorization_id"] == str(auth.authorization_id)
    assert outcome.report["source"]["snapshot_identity"]["evidence_state"] == "REAL_SNAPSHOT_VERIFIED"
    assert "structural PilotAuthorization validation does not by itself prove external Owner origin" in outcome.report["limitations"]
    assert "cryptographic external owner signature" in outcome.report["NOT_OBSERVED"]
    assert (out / "report.json").exists()


def test_real_mode_refuses_when_missing_authorization(tmp_path):
    request, _, out = _setup_real(tmp_path)
    request = CoreAnalysisRequest(**{**request.__dict__, "authorization": None, "authorization_path": None})
    with pytest.raises(CoreAnalysisRefusal, match="QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED") as exc_info:
        analyze_local_video(request)
    assert exc_info.value.exit_code == 2
    assert not (out / "report.json").exists()


def test_real_mode_refuses_when_fixture_grant_present(tmp_path):
    request, _, out = _setup_real(tmp_path)
    grant = SimpleNamespace(record_digest="1" * 64)
    request = CoreAnalysisRequest(**{**request.__dict__, "fixture_grant": grant})
    with pytest.raises(CoreAnalysisRefusal, match="QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED") as exc_info:
        analyze_local_video(request)
    assert exc_info.value.exit_code == 2
    assert not (out / "report.json").exists()


def test_synthetic_mode_refuses_when_real_authorization_present(tmp_path):
    request, _, out = _setup(tmp_path)
    auth = SimpleNamespace(record_digest="2" * 64)
    request = CoreAnalysisRequest(**{**request.__dict__, "authorization": auth})
    with pytest.raises(CoreAnalysisRefusal, match="FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS") as exc_info:
        analyze_local_video(request)
    assert exc_info.value.exit_code == 2
    assert not (out / "report.json").exists()


def test_real_mode_refuses_wrong_query_digest(tmp_path):
    request, _, out = _setup_real(tmp_path, wrong_query=True)
    with pytest.raises(CoreAnalysisRefusal, match="QUERY_ANALYSIS_QUERY_DIGEST_SCOPE_MISMATCH") as exc_info:
        analyze_local_video(request)
    assert exc_info.value.exit_code == 2
    assert not (out / "report.json").exists()


def test_real_mode_refuses_wrong_model_root(tmp_path):
    request, _, out = _setup_real(tmp_path, wrong_model=True)
    with pytest.raises(CoreAnalysisRefusal, match="QUERY_ANALYSIS_MODEL_ROOT_SCOPE_MISMATCH") as exc_info:
        analyze_local_video(request)
    assert exc_info.value.exit_code == 2
    assert not (out / "report.json").exists()


def test_real_mode_refuses_wrong_weights_digest(tmp_path):
    request, _, out = _setup_real(tmp_path, wrong_weights=True)
    with pytest.raises(CoreAnalysisRefusal, match="QUERY_ANALYSIS_WEIGHTS_DIGEST_SCOPE_MISMATCH") as exc_info:
        analyze_local_video(request)
    assert exc_info.value.exit_code == 2
    assert not (out / "report.json").exists()


def test_real_mode_refuses_missing_query_analysis_op(tmp_path):
    request, _, out = _setup_real(tmp_path, missing_op=True)
    with pytest.raises(CoreAnalysisRefusal, match="QUERY_ANALYSIS_OPERATION_SCOPE_MISMATCH") as exc_info:
        analyze_local_video(request)
    assert exc_info.value.exit_code == 2
    assert not (out / "report.json").exists()


def test_real_mode_refuses_snapshot_binding_mismatch(tmp_path):
    request, _, out = _setup_real(tmp_path, snapshot_mismatch=True)
    with pytest.raises(CoreAnalysisRefusal, match="QUERY_ANALYSIS_SNAPSHOT_BINDING_MISMATCH") as exc_info:
        analyze_local_video(request)
    assert exc_info.value.exit_code == 2
    assert not (out / "report.json").exists()


def test_real_mode_refuses_when_source_mutated_before_publication(tmp_path):
    request, _, out = _setup_real(tmp_path, alter_source=True)
    with pytest.raises(CoreAnalysisRefusal, match="SOURCE_CHANGED_BEFORE_PUBLICATION") as exc_info:
        analyze_local_video(request)
    assert exc_info.value.exit_code == 2
    assert not (out / "report.json").exists()


def _write_auth_file(path: Path, auth: PilotAuthorization) -> Path:
    payload = {
        "source_path": str(auth.source_path),
        "source_sha256": auth.source_sha256,
        "purpose": auth.purpose,
        "model_root": str(auth.model_root),
        "model_revision": auth.model_revision,
        "weights_sha256": auth.weights_sha256,
        "runtime_root": str(auth.runtime_root),
        "index_root": str(auth.index_root),
        "output_root": str(auth.output_root),
        "allowed_stages": list(auth.allowed_stages),
        "authorization_id": auth.authorization_id,
        "source_revision_id": auth.source_revision_id,
        "query_digest": auth.query_digest,
        "semantic_space_id": auth.semantic_space_id,
        "model_identity": auth.model_identity,
        "index_digest": auth.index_digest,
        "local_only": auth.local_only,
        "expires_at": auth.expires_at,
        "revoked": auth.revoked,
        "selected_stream_index": auth.selected_stream_index,
        "policy_digest": auth.policy_digest,
        "scope_digest": auth.scope_digest,
        "record_digest": auth.record_digest,
    }
    path.write_text(json.dumps(payload, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    return path


def test_real_mode_refuses_conflicting_dual_authorization_envelopes_before_source_or_snapshot(tmp_path, monkeypatch):
    request, auth, out = _setup_real(tmp_path)
    other_body = {
        "source_path": str(auth.source_path),
        "source_sha256": auth.source_sha256,
        "purpose": auth.purpose,
        "model_root": str(auth.model_root),
        "model_revision": auth.model_revision,
        "weights_sha256": auth.weights_sha256,
        "runtime_root": str(auth.runtime_root),
        "index_root": str(auth.index_root),
        "output_root": str(auth.output_root),
        "allowed_stages": list(auth.allowed_stages),
        "authorization_id": "conflicting-auth-id",
        "source_revision_id": auth.source_revision_id,
        "query_digest": auth.query_digest,
        "semantic_space_id": auth.semantic_space_id,
        "model_identity": auth.model_identity,
        "index_digest": auth.index_digest,
        "local_only": True,
        "expires_at": auth.expires_at,
        "revoked": False,
        "selected_stream_index": auth.selected_stream_index,
        "policy_digest": auth.policy_digest,
        "scope_digest": auth.scope_digest,
    }
    other_digest = hashlib.sha256(json.dumps(other_body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    other_body["record_digest"] = other_digest
    other_path = tmp_path / "other-auth.json"
    other_path.write_text(json.dumps(other_body, sort_keys=True, separators=(",", ":")), encoding="utf-8")

    # Also spy on source reads, snapshot.as_evidence, and engine methods AFTER fixture setup.
    source_reads = []
    snapshot_checks = []
    engine_calls = []
    orig_open = Path.open
    source_resolved = Path(request.source_path).resolve()

    def guarded_open(self, *args, **kwargs):
        if self.resolve(strict=False) == source_resolved:
            source_reads.append(self)
        return orig_open(self, *args, **kwargs)

    from vip_fvs.source_snapshot import VerifiedSourceSnapshot

    monkeypatch.setattr(Path, "open", guarded_open)
    monkeypatch.setattr(VerifiedSourceSnapshot, "as_evidence", lambda self: snapshot_checks.append("as_evidence") or {})
    monkeypatch.setattr(request.engine, "index_source", lambda *_a, **_k: engine_calls.append("index_source"))
    monkeypatch.setattr(request.engine, "query", lambda *_a, **_k: engine_calls.append("query"))

    conflicting_request = CoreAnalysisRequest(**{**request.__dict__, "authorization": auth, "authorization_path": other_path})
    with pytest.raises(CoreAnalysisRefusal, match="QUERY_ANALYSIS_AUTHORIZATION_CONFLICT") as exc_info:
        analyze_local_video(conflicting_request)
    assert exc_info.value.exit_code == 2
    assert source_reads == []
    assert snapshot_checks == []
    assert engine_calls == []
    assert not (out / "report.json").exists()


def test_real_mode_matching_dual_authorization_envelopes_succeeds(tmp_path):
    request, auth, out = _setup_real(tmp_path)
    matching_path = _write_auth_file(tmp_path / "matching-auth.json", auth)
    matching_request = CoreAnalysisRequest(**{**request.__dict__, "authorization": auth, "authorization_path": matching_path})
    outcome = analyze_local_video(matching_request)
    assert outcome.report["stage_status"] == "SUCCEEDED"
    assert (out / "report.json").exists()


def test_real_mode_authorization_runs_before_source_file_or_snapshot_access(tmp_path, monkeypatch):
    from vip_fvs.source_snapshot import VerifiedSourceSnapshot

    request, _, out = _setup_real(tmp_path, wrong_query=True)
    # Remove source file AFTER fixture setup to prove authorization runs before source file IO/existence check.
    Path(request.source_path).unlink()
    snapshot_checks = []
    engine_calls = []
    monkeypatch.setattr(VerifiedSourceSnapshot, "as_evidence", lambda self: snapshot_checks.append("as_evidence") or {})
    monkeypatch.setattr(request.engine, "index_source", lambda *_a, **_k: engine_calls.append("index_source"))
    monkeypatch.setattr(request.engine, "query", lambda *_a, **_k: engine_calls.append("query"))

    with pytest.raises(CoreAnalysisRefusal, match="QUERY_ANALYSIS_QUERY_DIGEST_SCOPE_MISMATCH") as exc_info:
        analyze_local_video(request)
    assert exc_info.value.exit_code == 2
    assert snapshot_checks == []
    assert engine_calls == []
    assert not (out / "report.json").exists()
