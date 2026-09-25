"""V3 authority-boundary regressions; all inputs are generated local fixtures."""
from __future__ import annotations

import hashlib
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import gate3.authority as _gate3_authority
from persistent_local_index.model_space import semantic_space_id

from vip_fvs.real_source_probe import RealSourceProbeBinding
from vip_fvs.real_source_service import RealSourcePreparationRefusal, RealSourceRequest, prepare_real_source


def _runtime():
    from vip_fvs.local_semantic import checked_runtime
    from vip_fvs.retrieval_adapter import fake_semantic_space
    return checked_runtime(
        image_embedder=lambda paths: np.ones((len(paths), 768), dtype=np.float32),
        text_embedder=lambda texts: np.ones((len(texts), 768), dtype=np.float32),
        semantic_space=fake_semantic_space(), fake=False, runtime_identity="generated-v3-runtime",
    )


def _auth(source: Path, index: Path, query: str, revision: str, runtime) -> dict:
    space = runtime.semantic_space
    return {
        "authorization_id": "auth-v3", "source_path": str(source.resolve()), "source_revision_id": revision,
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "query_digest": hashlib.sha256((f'"{query}"').encode()).hexdigest(),
        "model_identity": space.model_identity, "model_revision": space.frozen_revision,
        "weights_sha256": space.weights_sha256, "semantic_space_id": semantic_space_id(space),
        "index_root": str(index.resolve()), "index_digest": hashlib.sha256((f'"{str(index)}"').encode()).hexdigest(), "output_root": str((index.parent / "out").resolve()), "allowed_stages": ["decode", "embed", "index", "probe", "retrieve", "refine"],
        "local_only": True, "discovery_policy_ref": "discover-v3", "refinement_policy_ref": "refine-v3",
        "policy_digest": "1" * 64, "scope_digest": "2" * 64,
    }


def test_prepare_rejects_opaque_authorization_before_probe(tmp_path: Path, monkeypatch):
    source = tmp_path / "generated.mp4"; source.write_bytes(b"fixture")
    monkeypatch.setattr("vip_fvs.real_source_service.probe_real_source", lambda *a, **k: pytest.fail("probe must not run"))
    request = RealSourceRequest(source, "target", "opaque-path", _runtime(), tmp_path / "index", tmp_path / "out", tmp_path / "run", "rev", "attempt")
    with pytest.raises(RealSourcePreparationRefusal, match="AUTHORIZATION_REQUIRED"):
        prepare_real_source(request)


def test_prepare_calls_refinement_adapter_and_persists_full_record(tmp_path: Path, monkeypatch):
    source = tmp_path / "generated.mp4"; source.write_bytes(b"fixture")
    runtime = _runtime(); index = tmp_path / "index"; run = tmp_path / "run"
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    probe = RealSourceProbeBinding(source, "rev", digest, source.stat().st_size, 0, 1, 1000,
        {"streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}], "stream_index": 0,
         "frames": [{"stream_index": 0, "best_effort_timestamp": "40"},
                    {"stream_index": 0, "best_effort_timestamp": "80"}]},
        "a" * 64, str(run / "probe.json"), str(run / "raw.json"), str(run / "probe.json"), "policy")
    monkeypatch.setattr("vip_fvs.real_source_service.probe_real_source", lambda *a, **k: probe)
    monkeypatch.setattr("vip_fvs.real_source_service.retrieve_local_semantic", lambda *a, **k: SimpleNamespace(space_id=semantic_space_id(runtime.semantic_space), generation_id="generation-v3", hits=(SimpleNamespace(source_sha256=digest, source_path=str(source), rank=1, score=.9, pts=40, timebase_num=1, timebase_den=1000),)))
    calls = []
    measured = {"refinement_id": "ref-v3", "source_revision_id": "rev", "stream_index": 0,
                "source_content_digest": digest, "start_ticks": 40, "end_ticks": 80, "time_base": {"num": 1, "den": 1000},
                "produced_by_gate3_refinement_attempt": True, "byte_authority": {"container_path": str(source)},
                "evidence_class": "MEASURED"}
    # Bind the digest to this record's own Gate-3 evidence projection.
    measured["evidence_digest"] = _gate3_authority.evidence_digest(
        _gate3_authority.RECORD_KIND_REFINEMENT, measured,
    )
    def adapter(*args, **kwargs):
        calls.append(kwargs); return SimpleNamespace(measured_refinement=measured, binding_eligible=True)
    request = RealSourceRequest(source, "target", _auth(source, index, "target", "rev", runtime), runtime, index, tmp_path / "out", run, "rev", "attempt", refinement_adapter=adapter)
    result = prepare_real_source(request)
    assert calls and calls[0]["requested_pts"] == (40, 80)
    assert result.bundle.payload["refinement"]["evidence_artifact_ref"].endswith("ref-v3.json")
    assert Path(result.bundle.payload["refinement"]["evidence_artifact_ref"]).is_file()
