"""V3 authority-boundary regressions; all inputs are generated local fixtures."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import gate3.authority as _gate3_authority
from persistent_local_index.model_space import semantic_space_id

from vip_fvs.real_source_probe import RealSourceProbeBinding
from vip_fvs.real_source_service import RealSourcePreparationRefusal, RealSourceRequest, prepare_real_source
from vip_fvs import pilot_authorization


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
    request = RealSourceRequest(source_path=source, query="target", authorization_path=tmp_path / "opaque-path",
        authorization_record_digest="a" * 64, device="cpu", model_root=tmp_path / "model", runtime=_runtime(), index_root=tmp_path / "index",
        output_root=tmp_path / "out", run_dir=tmp_path / "run", source_revision_id="rev", attempt_id="attempt",
        selected_stream_index=0)
    with pytest.raises(RealSourcePreparationRefusal, match="AUTHORIZATION"):
        prepare_real_source(request)


def test_stage_a_rejects_bad_artifact_without_touching_source(tmp_path: Path, monkeypatch):
    """Artifact-only rejection must not inspect the declared source path."""
    source = tmp_path / "source-sentinel.mp4"
    artifact = tmp_path / "prepare-authorization.json"
    payload = {
        "source_path": str(source), "source_sha256": "a" * 64,
        "purpose": "REAL_SOURCE_FVS_PREPARE_ACCEPTANCE", "model_root": str(tmp_path / "model"),
        "model_revision": "synthetic-revision", "weights_sha256": "b" * 64,
        "runtime_root": str(tmp_path / "runtime"), "index_root": str(tmp_path / "index"),
        "output_root": str(tmp_path / "output"),
        "allowed_stages": ["decode", "embed", "index", "probe", "retrieve", "refine"],
        "authorization_id": "synthetic-auth", "source_revision_id": "synthetic-revision",
        "query_digest": "c" * 64, "semantic_space_id": "synthetic-space",
        "model_identity": "synthetic-model", "index_digest": "d" * 64,
        "local_only": True, "expires_at": "2099-01-01T00:00:00+00:00", "revoked": False,
        "selected_stream_index": 0, "policy_digest": "e" * 64, "scope_digest": "f" * 64,
        "record_digest": "0" * 64,
    }
    artifact.write_text(json.dumps(payload), encoding="utf-8")
    touches: list[str] = []
    for operation in ("is_file", "exists", "stat", "resolve", "open"):
        original = getattr(Path, operation)

        def guarded(path, *args, _op=operation, _original=original, **kwargs):
            if path == source:
                touches.append(_op)
                raise AssertionError(f"source sentinel {_op} accessed during Stage A")
            return _original(path, *args, **kwargs)

        monkeypatch.setattr(Path, operation, guarded)

    assert hasattr(pilot_authorization, "load_prepare_authorization_artifact"), (
        "Stage-A API load_prepare_authorization_artifact is not implemented"
    )
    with pytest.raises(ValueError, match="PREPARE_AUTHORIZATION_RECORD_DIGEST_MISMATCH"):
        pilot_authorization.load_prepare_authorization_artifact(artifact)
    assert touches == []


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
    from tests.vip_fvs.unit.test_real_source_service import _typed_request
    request = _typed_request(source, tmp_path)
    request = RealSourceRequest(**{**request.__dict__, "runtime": runtime, "refinement_adapter": adapter})
    result = prepare_real_source(request)
    assert calls and calls[0]["requested_pts"] == (40, 80)
    assert result.bundle.payload["refinement"]["evidence_artifact_ref"].endswith("ref-v3.json")
    assert Path(result.bundle.payload["refinement"]["evidence_artifact_ref"]).is_file()
    assert set(result.bundle.payload["authorization"]) == {
        "discovery_policy_ref", "refinement_policy_ref", "policy_digest", "scope_digest",
    }
    authorization = json.loads(request.authorization_path.read_text(encoding="utf-8"))
    assert result.bundle.payload["authorization"] == {
        "discovery_policy_ref": authorization["authorization_id"],
        "refinement_policy_ref": authorization["authorization_id"],
        "policy_digest": authorization["policy_digest"],
        "scope_digest": authorization["scope_digest"],
    }


def test_prepare_never_calls_legacy_prepare_validator(tmp_path: Path, monkeypatch):
    """A stale weak validator must not become a false-green compatibility path."""
    calls: list[str] = []
    canonical_calls: list[str] = []

    def legacy(*args, **kwargs):
        calls.append("legacy")
        raise AssertionError("legacy _validate_prepare_authorization was called")

    import vip_fvs.real_source_service as service
    monkeypatch.setattr(service, "_validate_prepare_authorization", legacy, raising=False)
    original_canonical = service.validate_prepare_authorization

    def canonical(*args, **kwargs):
        canonical_calls.append("canonical")
        return original_canonical(*args, **kwargs)

    monkeypatch.setattr(service, "validate_prepare_authorization", canonical)
    source = tmp_path / "generated.mp4"
    source.write_bytes(b"fixture")
    from tests.vip_fvs.unit.test_real_source_service import _typed_request
    request = _typed_request(source, tmp_path)
    service._authorize_prepare(request)
    assert calls == []
    assert len(canonical_calls) == 2


def test_prepare_reloads_authorization_after_refinement_before_first_publication_write(tmp_path: Path, monkeypatch):
    source = tmp_path / "generated.mp4"; source.write_bytes(b"fixture")
    runtime = _runtime(); index = tmp_path / "index"; run = tmp_path / "run"
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    probe = RealSourceProbeBinding(source, "rev", digest, source.stat().st_size, 0, 1, 1000,
        {"streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}], "stream_index": 0,
         "frames": [{"stream_index": 0, "best_effort_timestamp": "40"},
                    {"stream_index": 0, "best_effort_timestamp": "80"}]},
        "a" * 64, str(run / "probe.json"), str(run / "raw.json"), str(run / "probe.json"), "policy")
    monkeypatch.setattr("vip_fvs.real_source_service.probe_real_source", lambda *a, **k: probe)
    monkeypatch.setattr("vip_fvs.real_source_service.retrieve_local_semantic", lambda *a, **k: SimpleNamespace(
        space_id=semantic_space_id(runtime.semantic_space), generation_id="generation-v3",
        hits=(SimpleNamespace(source_sha256=digest, source_path=str(source), rank=1, score=.9, pts=40,
                              timebase_num=1, timebase_den=1000),)))
    measured = {"refinement_id": "ref-v3", "source_revision_id": "rev", "stream_index": 0,
                "source_content_digest": digest, "start_ticks": 40, "end_ticks": 80,
                "time_base": {"num": 1, "den": 1000}, "produced_by_gate3_refinement_attempt": True,
                "byte_authority": {"container_path": str(source)}, "evidence_class": "MEASURED"}
    measured["evidence_digest"] = _gate3_authority.evidence_digest(
        _gate3_authority.RECORD_KIND_REFINEMENT, measured)
    from tests.vip_fvs.unit.test_real_source_service import _typed_request
    request = _typed_request(source, tmp_path)
    request = RealSourceRequest(**{**request.__dict__, "runtime": runtime})
    publication_effects: list[str] = []
    reloads = 0
    original_authorize = __import__("vip_fvs.real_source_service", fromlist=["_authorize_prepare"])._authorize_prepare

    def counted_authorize(current_request):
        nonlocal reloads
        reloads += 1
        return original_authorize(current_request)

    monkeypatch.setattr("vip_fvs.real_source_service._authorize_prepare", counted_authorize)

    def adapter(*args, **kwargs):
        request.authorization_path.write_text("{}", encoding="utf-8")
        return SimpleNamespace(measured_refinement=measured, binding_eligible=True)

    request = RealSourceRequest(**{**request.__dict__, "refinement_adapter": adapter})
    monkeypatch.setattr("vip_fvs.real_source_service.save_review_bundle",
                        lambda *a, **k: publication_effects.append("bundle-save"))
    original_mkdir = Path.mkdir

    def mkdir(path, *args, **kwargs):
        if path == request.output_root / "refinement":
            publication_effects.append("refinement-mkdir")
        return original_mkdir(path, *args, **kwargs)

    monkeypatch.setattr(Path, "mkdir", mkdir)
    original_write = Path.write_bytes

    def write_bytes(path, data):
        if path == request.output_root / "refinement" / "ref-v3.json":
            publication_effects.append("refinement-write")
        return original_write(path, data)

    monkeypatch.setattr(Path, "write_bytes", write_bytes)
    with pytest.raises(RealSourcePreparationRefusal, match="AUTHORIZATION"):
        prepare_real_source(request)
    assert publication_effects == []
    assert reloads >= 2
