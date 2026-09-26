"""RED integration contract for generated-fixture real-source preparation."""
from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

import gate3.authority as _gate3_authority

from vip_fvs.local_semantic import checked_runtime
from persistent_local_index.model_space import semantic_space_id
from vip_fvs.real_source_probe import RealSourceProbeBinding
from vip_fvs.real_source_service import RealSourcePreparationRefusal, RealSourceRequest, prepare_real_source
from vip_fvs.review_bundle import ReviewBundle
from vip_fvs.real_receipt import build_preparation_receipt


def _runtime():
    from vip_fvs.retrieval_adapter import fake_semantic_space

    return checked_runtime(
        image_embedder=lambda paths: np.ones((len(paths), 768), dtype=np.float32),
        text_embedder=lambda texts: np.ones((len(texts), 768), dtype=np.float32),
        semantic_space=fake_semantic_space(),
        fake=False,
        runtime_identity="test-injected-semantic-runtime/v1",
    )


def _auth(source: Path, index: Path, output: Path, runtime, query: str = "target phrase") -> dict:
    space = runtime.semantic_space
    return {"authorization_id": "auth-test", "source_path": str(source.resolve()), "source_revision_id": "rev-generated-1",
            "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "query_digest": hashlib.sha256(json.dumps(query, separators=(",", ":")).encode()).hexdigest(),
            "model_identity": space.model_identity, "model_revision": space.frozen_revision,
            "weights_sha256": space.weights_sha256, "semantic_space_id": semantic_space_id(space),
            "index_root": str(index.resolve()), "index_digest": hashlib.sha256(json.dumps(str(index), separators=(",", ":")).encode()).hexdigest(),
            "output_root": str(output.resolve()), "allowed_stages": ["decode", "embed", "index", "probe", "retrieve", "refine"], "local_only": True,
            "discovery_policy_ref": "discover", "refinement_policy_ref": "refine", "policy_digest": "1" * 64, "scope_digest": "2" * 64}


def test_prepare_real_source_seals_awaiting_editorial_bundle_without_synthetic_probe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "generated-real-source.mp4"
    source.write_bytes(b"generated fixture bytes for integration")
    source_digest = hashlib.sha256(source.read_bytes()).hexdigest()
    run_dir = tmp_path / "run"
    probe = RealSourceProbeBinding(
        source_path=source,
        source_revision_id="rev-generated-1",
        source_sha256=source_digest,
        source_byte_count=source.stat().st_size,
        selected_stream_index=0,
        timebase_num=1,
        timebase_den=1000,
            ffprobe_json={"streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}], "stream_index": 0,
                          "frames": [{"stream_index": 0, "best_effort_timestamp": "40"},
                                     {"stream_index": 0, "best_effort_timestamp": "80"}]},
        probe_digest="b" * 64,
        probe_artifact_ref=str(run_dir / "probe-canonical.json"),
        raw_probe_artifact_ref=str(run_dir / "probe-raw.json"),
        canonical_probe_artifact_ref=str(run_dir / "probe-canonical.json"),
        policy_identity="policy-real-source-test",
    )
    monkeypatch.setattr("vip_fvs.real_source_service.probe_real_source", lambda *a, **k: probe)
    monkeypatch.setattr(
        "vip_fvs.source_adapter._synthetic_probe",
        lambda *a, **k: pytest.fail("real preparation used synthetic probe"),
    )
    measured = {"refinement_id": "ref-v3-test", "source_revision_id": "rev-generated-1",
                "stream_index": 0, "source_content_digest": source_digest, "start_ticks": 40, "end_ticks": 80,
                "time_base": {"num": 1, "den": 1000}, "produced_by_gate3_refinement_attempt": True,
                "evidence_class": "MEASURED", "byte_authority": {"container_path": str(source)}}
    # Bind the digest to this record's own Gate-3 evidence projection so the
    # fixture models a genuinely authoritative refinement rather than a
    # placeholder that the service must refuse.
    measured["evidence_digest"] = _gate3_authority.evidence_digest(
        _gate3_authority.RECORD_KIND_REFINEMENT, measured,
    )
    request_runtime = _runtime()
    monkeypatch.setattr("vip_fvs.real_source_service.refine_retrieval_candidate",
                        lambda *a, **k: SimpleNamespace(measured_refinement=measured, binding_eligible=True))
    monkeypatch.setattr(
        "vip_fvs.real_source_service.retrieve_local_semantic",
        lambda *a, **k: SimpleNamespace(space_id=semantic_space_id(request_runtime.semantic_space), generation_id="generated-generation-v5", hits=(SimpleNamespace(
            source_sha256=source_digest, source_path=str(source), rank=1, score=0.9, pts=40,
            timebase_num=1, timebase_den=1000,
            timestamp_human="00:00:00.040",
        ),)),
    )

    from tests.vip_fvs.unit.test_real_source_service import _typed_request
    request = _typed_request(source, tmp_path, runtime=request_runtime, run_dir=run_dir)
    request = replace(request, attempt_id="attempt-generated-1", refinement_adapter=None)
    result = prepare_real_source(request)
    bundle = result.bundle if hasattr(result, "bundle") else result
    assert isinstance(bundle, ReviewBundle)
    payload = bundle.payload
    assert payload["review_status"] == "AWAITING_EDITORIAL_DECISION"
    assert payload["decision"] is None
    assert payload["source"]["source_sha256"] == source_digest
    assert payload["source"]["selected_stream_index"] == 0
    assert payload["candidate"]["evidence_class"] == "MATCHED"
    assert payload["candidate"]["binding_eligible"] is False
    assert payload["refinement"]["status"] == "MEASURED"
    assert payload["refinement"]["evidence_class"] == "MEASURED"
    assert payload["refinement"]["source_pts_interval"]["time_domain"] == "source_pts"
    assert payload["refinement"]["timebase"] == {"num": 1, "den": 1000}
    assert payload["refinement"]["source_pts_interval"]["start"] == 40
    assert payload["refinement"]["source_pts_interval"]["end"] == 80
    assert payload["presentation"]["display_only"] is True
    assert payload["generation"]["semantic_space_id"] == semantic_space_id(request_runtime.semantic_space)
    assert payload["generation"]["generation_id"] == "generated-generation-v5"
    assert set(payload) == {
        "bundle_id", "run_id", "created_at", "review_status", "source", "authorization",
        "query", "generation", "candidate", "refinement", "presentation", "dependency_digest", "decision",
    }
    assert set(payload["authorization"]) == {
        "discovery_policy_ref", "refinement_policy_ref", "policy_digest", "scope_digest",
    }
    receipt = build_preparation_receipt(result, run_id=request.attempt_id, attempt_id=request.attempt_id)
    record = receipt.record
    assert set(record) == {"schema", "receipt_id", "run_id", "attempt_id", "status", "scope", "source", "authorization", "artifacts", "decision", "plan", "export_eligible", "network_allowed", "model_download_allowed", "NOT_OBSERVED", "refusal"}
    assert set(record["source"]) == {"source_revision_id", "source_sha256", "source_byte_count", "selected_stream_index", "timebase", "probe_artifact_ref", "probe_digest"}
    assert set(record["authorization"]) == {"discovery_policy_ref", "refinement_policy_ref", "policy_digest", "scope_digest"}
    assert set(record["artifacts"]) == {"review_bundle_ref", "review_bundle_digest", "review_bundle_dependency_digest", "probe_ref", "probe_digest"}
    assert record["artifacts"]["review_bundle_digest"] == bundle.record_digest
    assert record["artifacts"]["review_bundle_dependency_digest"] == bundle.dependency_digest
    assert record["authorization"]["discovery_policy_ref"] == payload["authorization"]["discovery_policy_ref"]
    assert record["authorization"]["refinement_policy_ref"] == payload["authorization"]["refinement_policy_ref"]


def test_prepare_real_source_fails_closed_on_retrieval_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "generated-real-source.mp4"
    source.write_bytes(b"generated fixture bytes for retrieval failure")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    run_dir = tmp_path / "run"
    probe = RealSourceProbeBinding(
        source_path=source, source_revision_id="rev-generated-1", source_sha256=digest,
        source_byte_count=source.stat().st_size, selected_stream_index=0, timebase_num=1,
        timebase_den=1000, ffprobe_json={"streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}], "stream_index": 0, "pts_ticks": [40, 80]},
        probe_digest="c" * 64, probe_artifact_ref=str(run_dir / "probe-canonical.json"),
        raw_probe_artifact_ref=str(run_dir / "probe-raw.json"), canonical_probe_artifact_ref=str(run_dir / "probe-canonical.json"),
        policy_identity="policy-real-source-test",
    )
    monkeypatch.setattr("vip_fvs.real_source_service.probe_real_source", lambda *a, **k: probe)
    monkeypatch.setattr("vip_fvs.real_source_service.retrieve_local_semantic", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("index failed")))
    from tests.vip_fvs.unit.test_real_source_service import _typed_request
    request = _typed_request(source, tmp_path, runtime=_runtime(), run_dir=run_dir)
    request = replace(request, attempt_id="attempt-generated-1")
    with pytest.raises(RealSourcePreparationRefusal, match="SEMANTIC_RETRIEVAL_FAILED"):
        prepare_real_source(request)
