"""RED integration contract for generated-fixture real-source preparation."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

import gate3.authority as _gate3_authority
from gate3.fixturegen import build_mp4
from gate3.container import parse_iso_bmff_timing

from vip_fvs.local_semantic import checked_runtime
from persistent_local_index.model_space import semantic_space_id
from vip_fvs.real_source_probe import RealSourceProbeBinding
from vip_fvs.real_source_service import RealSourcePreparationRefusal, RealSourceRequest, prepare_real_source
from vip_fvs.review_bundle import ReviewBundle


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


def _install_generated_prepare(monkeypatch, tmp_path: Path, *, probe_timebase=(1, 25), hit_timebase=(1, 25)):
    source = tmp_path / "generated-timescale-25.mp4"
    source.write_bytes(build_mp4(media_timescale=25, sample_deltas=(13, 12, 13, 12)))
    source_digest = hashlib.sha256(source.read_bytes()).hexdigest()
    timing = parse_iso_bmff_timing(source, selected_stream_index=0)
    run_dir, index_root, output_root = tmp_path / "run", tmp_path / "index", tmp_path / "out"
    runtime = _runtime()
    probe = RealSourceProbeBinding(
        source_path=source, source_revision_id="rev-generated-1", source_sha256=source_digest,
        source_byte_count=source.stat().st_size, selected_stream_index=0,
        timebase_num=probe_timebase[0], timebase_den=probe_timebase[1],
        ffprobe_json={"streams": [{"index": 0, "codec_type": "video",
                                   "time_base": f"{probe_timebase[0]}/{probe_timebase[1]}"}],
                      "stream_index": 0,
                      "frames": [{"stream_index": 0, "best_effort_timestamp": str(v)}
                                 for v in timing["pts_ticks"]]},
        probe_digest="c" * 64, probe_artifact_ref=str(run_dir / "probe-canonical.json"),
        raw_probe_artifact_ref=str(run_dir / "probe-raw.json"),
        canonical_probe_artifact_ref=str(run_dir / "probe-canonical.json"),
        policy_identity="policy-real-source-test",
    )
    monkeypatch.setattr("vip_fvs.real_source_service.probe_real_source", lambda *a, **k: probe)
    monkeypatch.setattr(
        "vip_fvs.real_source_service.retrieve_local_semantic",
        lambda *a, **k: SimpleNamespace(
            space_id=semantic_space_id(runtime.semantic_space), generation_id="generated-generation-v5",
            hits=(SimpleNamespace(source_sha256=source_digest, source_path=str(source), rank=1,
                                  score=0.9, pts=0, timebase_num=hit_timebase[0],
                                  timebase_den=hit_timebase[1], timestamp_human="00:00:00.000"),),
        ),
    )
    request = RealSourceRequest(
        source_path=source, query="target phrase",
        authorization=_auth(source, index_root, output_root, runtime), runtime=runtime,
        index_root=index_root, output_root=output_root, run_dir=run_dir,
        source_revision_id="rev-generated-1", attempt_id="attempt-adversarial-binding",
        selected_stream_index=0,
    )
    return source, timing, output_root, request


def test_prepare_real_source_seals_awaiting_editorial_bundle_without_synthetic_probe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "generated-real-source.mp4"
    source.write_bytes(build_mp4(media_timescale=25, sample_deltas=(13, 12, 13, 12)))
    source_digest = hashlib.sha256(source.read_bytes()).hexdigest()
    timing = parse_iso_bmff_timing(source, selected_stream_index=0)
    run_dir = tmp_path / "run"
    probe = RealSourceProbeBinding(
        source_path=source,
        source_revision_id="rev-generated-1",
        source_sha256=source_digest,
        source_byte_count=source.stat().st_size,
        selected_stream_index=0,
        timebase_num=1,
        timebase_den=25,
        ffprobe_json={"streams": [{"index": 0, "codec_type": "video", "time_base": "1/25"}], "stream_index": 0,
                      "frames": [{"stream_index": 0, "best_effort_timestamp": str(v)}
                                 for v in timing["pts_ticks"]]},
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
    request_runtime = _runtime()
    monkeypatch.setattr(
        "vip_fvs.real_source_service.retrieve_local_semantic",
        lambda *a, **k: SimpleNamespace(space_id=semantic_space_id(request_runtime.semantic_space), generation_id="generated-generation-v5", hits=(SimpleNamespace(
            source_sha256=source_digest, source_path=str(source), rank=1, score=0.9, pts=0,
            timebase_num=1, timebase_den=25,
            timestamp_human="00:00:00.000",
        ),)),
    )

    request = RealSourceRequest(
        source_path=source,
        query="target phrase",
        authorization=_auth(source, tmp_path / "index", tmp_path / "out", request_runtime),
        runtime=request_runtime,
        index_root=tmp_path / "index",
        output_root=tmp_path / "out",
        run_dir=run_dir,
        source_revision_id="rev-generated-1",
        attempt_id="attempt-generated-1",
        selected_stream_index=0,
    )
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
    assert result.bundle.to_record()["record_schema_version"] == "vip_fvs.review_bundle.v2"
    assert payload["source"]["timebase"] == {"num": 1, "den": 25}
    assert payload["refinement"]["timebase"] == {"num": 1, "den": 25}
    assert payload["refinement"]["source_pts_interval"]["start"] == 0
    assert payload["refinement"]["source_pts_interval"]["end"] == 13
    authoritative = json.loads(Path(payload["refinement"]["evidence_artifact_ref"]).read_bytes())
    assert authoritative["time_base"] == {"num": 1, "den": 25}
    assert (payload["source"]["timebase"] == payload["refinement"]["timebase"]
            == authoritative["time_base"])
    assert payload["presentation"]["display_only"] is True
    assert payload["generation"]["semantic_space_id"] == semantic_space_id(request_runtime.semantic_space)
    assert payload["generation"]["generation_id"] == "generated-generation-v5"


def test_binding_eligibility_rejects_self_consistent_1_over_50_against_measured_timescale_25(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "generated-timescale-25.mp4"
    source.write_bytes(build_mp4(media_timescale=25, sample_deltas=(13, 12, 13, 12)))
    source_digest = hashlib.sha256(source.read_bytes()).hexdigest()
    timing = parse_iso_bmff_timing(source, selected_stream_index=0)
    run_dir, index_root, output_root = tmp_path / "run", tmp_path / "index", tmp_path / "out"
    request_runtime = _runtime()
    probe = RealSourceProbeBinding(
        source_path=source, source_revision_id="rev-generated-1", source_sha256=source_digest,
        source_byte_count=source.stat().st_size, selected_stream_index=0, timebase_num=1,
        timebase_den=50,
        ffprobe_json={"streams": [{"index": 0, "codec_type": "video", "time_base": "1/50"}],
                      "stream_index": 0,
                      "frames": [{"stream_index": 0, "best_effort_timestamp": str(v)}
                                 for v in timing["pts_ticks"]]},
        probe_digest="c" * 64, probe_artifact_ref=str(run_dir / "probe-canonical.json"),
        raw_probe_artifact_ref=str(run_dir / "probe-raw.json"),
        canonical_probe_artifact_ref=str(run_dir / "probe-canonical.json"),
        policy_identity="policy-real-source-test",
    )
    monkeypatch.setattr("vip_fvs.real_source_service.probe_real_source", lambda *a, **k: probe)
    monkeypatch.setattr(
        "vip_fvs.real_source_service.retrieve_local_semantic",
        lambda *a, **k: SimpleNamespace(
            space_id=semantic_space_id(request_runtime.semantic_space),
            generation_id="generated-generation-v5",
            hits=(SimpleNamespace(source_sha256=source_digest, source_path=str(source), rank=1,
                                  score=0.9, pts=0, timebase_num=1, timebase_den=50,
                                  timestamp_human="00:00:00.000"),),
        ),
    )

    from vip_fvs.refinement_adapter import refine_retrieval_candidate

    def self_consistent_false_positive(*args, **kwargs):
        refined = refine_retrieval_candidate(*args, **kwargs)
        record = dict(refined.measured_refinement)
        record["time_base"] = {"num": 1, "den": 50}
        record["evidence_digest"] = _gate3_authority.evidence_digest(
            _gate3_authority.RECORD_KIND_REFINEMENT, record,
        )
        return SimpleNamespace(measured_refinement=record, binding_eligible=True)

    monkeypatch.setattr("vip_fvs.real_source_service.refine_retrieval_candidate", self_consistent_false_positive)
    request = RealSourceRequest(
        source_path=source, query="target phrase",
        authorization=_auth(source, index_root, output_root, request_runtime),
        runtime=request_runtime, index_root=index_root, output_root=output_root, run_dir=run_dir,
        source_revision_id="rev-generated-1", attempt_id="attempt-timescale-mismatch", selected_stream_index=0,
    )
    with pytest.raises(RealSourcePreparationRefusal, match="AUTHORITATIVE_REFINEMENT_NOT_BINDING_ELIGIBLE"):
        prepare_real_source(request)
    assert timing["media_timescale"] == 25
    assert not (output_root / "review-bundle.json").exists()
    assert not list((output_root / "refinement").glob("*.json"))


@pytest.mark.parametrize("attack,reason", [
    ("wrong_source_digest", "AUTHORITATIVE_REFINEMENT_NOT_BINDING_ELIGIBLE"),
    ("wrong_evidence_digest", "AUTHORITATIVE_REFINEMENT_EVIDENCE_DIGEST_MISMATCH"),
    ("wrong_source_revision", "AUTHORITATIVE_REFINEMENT_SOURCE_SCOPE_MISMATCH"),
    ("missing_named_byte_authority", "AUTHORITATIVE_REFINEMENT_NOT_BINDING_ELIGIBLE"),
    ("probe_only_agreement", "AUTHORITATIVE_REFINEMENT_NOT_BINDING_ELIGIBLE"),
    ("two_over_fifty", "AUTHORITATIVE_REFINEMENT_NOT_BINDING_ELIGIBLE"),
    ("two_over_twenty_five", "AUTHORITATIVE_REFINEMENT_TIMEBASE_NOT_MEASURED"),
    ("measurement_artifact_mismatch", "AUTHORITATIVE_REFINEMENT_NOT_BINDING_ELIGIBLE"),
])
def test_binding_authority_attacks_refuse_before_publication(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, attack: str, reason: str
) -> None:
    timebase = (2, 25) if attack == "two_over_twenty_five" else (1, 25)
    source, _timing, output_root, request = _install_generated_prepare(
        monkeypatch, tmp_path, probe_timebase=timebase, hit_timebase=timebase,
    )
    from vip_fvs.refinement_adapter import refine_retrieval_candidate

    def attacked_adapter(*args, **kwargs):
        refined = refine_retrieval_candidate(*args, **kwargs)
        record = dict(refined.measured_refinement)
        if attack == "probe_only_agreement":
            record = {
                "refinement_id": "probe-only", "evidence_digest": "d" * 64,
                "source_revision_id": request.source_revision_id,
                "source_content_digest": hashlib.sha256(source.read_bytes()).hexdigest(),
                "stream_index": 0, "start_ticks": 0, "end_ticks": 13,
                "time_base": {"num": 1, "den": 25}, "evidence_class": "MEASURED",
                "produced_by_gate3_refinement_attempt": True,
            }
        elif attack == "wrong_source_digest":
            record["source_content_digest"] = "f" * 64
        elif attack == "wrong_evidence_digest":
            record["evidence_digest"] = "e" * 64
        elif attack == "wrong_source_revision":
            record["source_revision_id"] = "other-revision"
        elif attack == "missing_named_byte_authority":
            entry = next(item for item in record["validation_results"]
                         if item.get("check") == "C2_named_byte_binding")
            entry.pop("byte_authority")
        elif attack == "two_over_fifty":
            record["time_base"] = {"num": 2, "den": 50}
        elif attack == "two_over_twenty_five":
            record["time_base"] = {"num": 2, "den": 25}
        elif attack == "measurement_artifact_mismatch":
            from gate3.container import parse_iso_bmff_timing
            facts = parse_iso_bmff_timing(source, selected_stream_index=0)
            artifact_path = tmp_path / "measurement.json"
            artifact_path.write_text(json.dumps({
                "source_path": str(source),
                "source_bytes_sha256": facts["source_bytes_sha256"],
                "media_timescale": 50,
                "nb_frames": facts["nb_frames"],
                "duration_ts": facts["duration_ts"],
                "duration_consistency": facts["duration_consistency"],
                "pts_ticks": facts["pts_ticks"],
                "stream_index": facts["stream_index"],
                "stream_count": facts["stream_count"],
            }))
            entry = next(item for item in record["validation_results"]
                         if item.get("check") == "C2_named_byte_binding")
            entry["derivation"] = "persisted_measurement_artifact"
            entry["byte_authority"] = {"measurement_artifact_path": str(artifact_path)}
            entry["origin"] = {"kind": "persisted_measurement_artifact", "ref": str(artifact_path)}
        if attack not in {"wrong_evidence_digest", "probe_only_agreement"}:
            record["evidence_digest"] = _gate3_authority.evidence_digest(
                _gate3_authority.RECORD_KIND_REFINEMENT, record,
            )
        return SimpleNamespace(measured_refinement=record, binding_eligible=True)

    monkeypatch.setattr("vip_fvs.real_source_service.refine_retrieval_candidate", attacked_adapter)
    with pytest.raises(RealSourcePreparationRefusal, match=reason):
        prepare_real_source(request)
    assert not (output_root / "review-bundle.json").exists()
    assert not list((output_root / "refinement").glob("*.json"))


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
    request = RealSourceRequest(
        source_path=source, query="target phrase", authorization=_auth(source, tmp_path / "index", tmp_path / "out", _runtime()), runtime=_runtime(),
        index_root=tmp_path / "index", output_root=tmp_path / "out", run_dir=run_dir,
        source_revision_id="rev-generated-1", attempt_id="attempt-generated-1", selected_stream_index=0,
    )
    with pytest.raises(RealSourcePreparationRefusal, match="SEMANTIC_RETRIEVAL_FAILED"):
        prepare_real_source(request)
