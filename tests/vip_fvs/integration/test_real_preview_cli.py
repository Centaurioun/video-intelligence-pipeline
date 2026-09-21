"""Public REAL preview CLI boundary tests (synthetic/injected only)."""
from __future__ import annotations

import json
import inspect
from pathlib import Path
import hashlib
import os
import stat

from vip_fvs import cli


def test_preview_real_dispatches_to_sealed_preview_chain(monkeypatch, tmp_path: Path, capsys):
    seen = {}

    def fake_preview(args):
        seen.update(vars(args))
        return {"scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW", "status": "PASS",
                "receipt_path": str(tmp_path / "preview-receipt.json")}

    monkeypatch.setattr(cli, "_preview_real", fake_preview)
    assert cli.main([
        "preview-real", "--plan", "plan.json", "--authorization", "auth.json",
        "--source", "source.mp4", "--output-root", str(tmp_path),
        "--ffprobe-executable", "ffprobe", "--ffmpeg-executable", "ffmpeg",
        "--run-id", "run-1", "--attempt-id", "attempt-1",
    ]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["scope"] == "LOCAL_REAL_NON_PRODUCTION_PREVIEW"
    assert seen["plan"] == "plan.json" and seen["authorization"] == "auth.json"


def test_preview_real_is_not_synthetic_run(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(cli, "_preview_real", lambda args: {"status": "PASS"})
    monkeypatch.setattr("vip_fvs.coordinator.run_vertical_slice",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("synthetic path")))
    assert cli.main([
        "preview-real", "--plan", "p", "--authorization", "a", "--source", "s",
        "--output-root", str(tmp_path), "--ffprobe-executable", "probe",
        "--ffmpeg-executable", "ffmpeg", "--run-id", "r", "--attempt-id", "a1",
    ]) == 0


def test_preview_real_implementation_uses_distinct_receipt_and_no_synthetic_claims():
    source = inspect.getsource(cli._preview_real)
    assert "save_real_preview_receipt" in source
    assert "synthetic" not in source.lower()
    assert "gate3" not in source.lower()


def test_public_preview_real_executes_full_generated_fixture_chain(monkeypatch, tmp_path: Path, capsys):
    """Exercise the public command without replacing ``_preview_real``."""
    from tests.vip_fvs.unit.test_review_bundle import payload
    from vip_fvs.human_decision import create_human_decision, save_human_decision
    from vip_fvs.local_preview import PreviewAuthorization, tool_configuration_digest
    from vip_fvs.real_plan import build_real_edit_plan, save_real_plan
    from vip_fvs.review_bundle import ReviewBundle, save_review_bundle

    source = tmp_path / "source.mp4"
    source.write_bytes(b"0123456789")
    source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
    evidence = {"source_bytes_sha256": source_sha, "stream_index": 0,
                "media_timescale": 1000, "pts_ticks": [40, 80], "nb_frames": 2,
                "duration_ts": 40, "duration_consistency": "MATCH",
                "frames": [{"stream_index": 0, "best_effort_timestamp": 40},
                           {"stream_index": 0, "best_effort_timestamp": 80}]}
    evidence_path = tmp_path / "probe-evidence.json"
    evidence_path.write_text(json.dumps(evidence, sort_keys=True, separators=(",", ":")) + "\n")
    value = payload()
    value["source"]["source_sha256"] = source_sha
    value["source"]["source_byte_count"] = len(source.read_bytes())
    value["refinement"]["evidence_artifact_ref"] = str(evidence_path)
    value["refinement"]["evidence_digest"] = hashlib.sha256(evidence_path.read_bytes()).hexdigest()
    bundle = ReviewBundle.create(value, run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")
    bundle_path = tmp_path / "bundle.json"
    save_review_bundle(bundle, bundle_path)
    decision = create_human_decision(bundle=bundle, decision_id="decision-1", principal_kind="human",
                                     principal_ref="human:editor-1", decision_class="ACCEPT",
                                     rationale="Reviewed measured fixture interval.", target_plan_revision=1)
    decision_path = tmp_path / "decision.json"
    save_human_decision(decision, decision_path)
    monkeypatch.setattr("gate3.refinement.is_binding_eligible", lambda record: True)
    artifacts = build_real_edit_plan(bundle, decision, plan_id="plan-1", plan_revision=1)
    plan_path = tmp_path / "plan.json"
    save_real_plan(artifacts, plan_path)

    ffprobe = tmp_path / "ffprobe.py"
    ffprobe.write_text("#!/usr/bin/env python3\nimport json\nprint(json.dumps({'streams':[{'index':0,'codec_type':'video','time_base':'1/1000','duration_ts':40}], 'format':{}}))\n")
    ffmpeg = tmp_path / "ffmpeg.py"
    ffmpeg.write_text("#!/usr/bin/env python3\nfrom pathlib import Path\nimport sys\nPath(sys.argv[-1]).write_bytes(b'generated-preview')\n")
    ffprobe.chmod(ffprobe.stat().st_mode | stat.S_IXUSR)
    ffmpeg.chmod(ffmpeg.stat().st_mode | stat.S_IXUSR)
    probe_id = {"sha256": hashlib.sha256(ffprobe.read_bytes()).hexdigest()}
    ffmpeg_id = {"sha256": hashlib.sha256(ffmpeg.read_bytes()).hexdigest()}
    output_root = tmp_path / "preview-output"
    authorization = PreviewAuthorization(
        authorization_id="preview-auth-1", policy_identity="policy-preview-1",
        scope="NON_PRODUCTION_PREVIEW", plan_digest=artifacts.plan_digest,
        source_revision_id="rev-1", source_sha256=source_sha,
        placement_digest=artifacts.placement_digest, mapping_digest=artifacts.mapping_digest,
        output_root=output_root, ffprobe_tool_digest=probe_id["sha256"],
        ffmpeg_tool_digest=ffmpeg_id["sha256"], tool_config_digest=tool_configuration_digest(probe_id, ffmpeg_id),
        review_bundle_record_digest=bundle.record_digest,
        review_bundle_dependency_digest=bundle.dependency_digest,
        human_decision_digest=decision.record_digest,
        review_bundle_ref=str(bundle_path), decision_ref=str(decision_path),
    )
    auth_path = tmp_path / "authorization.json"
    auth_path.write_text(json.dumps({**authorization.__dict__, "output_root": str(output_root)}, default=str,
                                    sort_keys=True, separators=(",", ":")) + "\n")

    assert cli.main(["preview-real", "--plan", str(plan_path), "--preview-authorization", str(auth_path),
                     "--source", str(source), "--output-root", str(output_root),
                     "--ffprobe-executable", str(ffprobe), "--ffmpeg-executable", str(ffmpeg),
                     "--run-id", "run-1", "--attempt-id", "attempt-1"]) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["status"] == "PASS"
    receipt = json.loads((output_root / "preview-receipt.json").read_text())
    assert receipt["scope"] == "LOCAL_REAL_NON_PRODUCTION_PREVIEW"
    assert receipt["verifier"]["artifact_ref"].endswith("verifier.json")
    assert receipt["technical_qc"]["artifact_ref"].endswith("technical-qc.json")


def test_generated_prepare_to_preview_chain_has_no_authority_monkeypatch(monkeypatch, tmp_path: Path, capsys):
    """Exercise the approved prepare -> ACCEPT -> REAL plan -> preview chain."""
    import hashlib
    from types import SimpleNamespace
    import numpy as np
    from gate3.fixturegen import build_mp4
    from vip_fvs.local_semantic import checked_runtime
    from vip_fvs.retrieval_adapter import fake_semantic_space
    from vip_fvs.real_source_service import RealSourceRequest, prepare_real_source
    from vip_fvs.human_decision import create_human_decision, save_human_decision
    from vip_fvs.local_preview import PreviewAuthorization, tool_configuration_digest
    from vip_fvs.real_plan import build_real_edit_plan, save_real_plan
    from vip_fvs.review_bundle import save_review_bundle

    source = tmp_path / "generated-valid.mp4"
    source.write_bytes(build_mp4(media_timescale=25, sample_deltas=(13, 12, 13, 12)))
    source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
    run_dir, index_root, output_root = tmp_path / "run", tmp_path / "index", tmp_path / "out"
    runtime = checked_runtime(
        image_embedder=lambda paths: np.ones((len(paths), 768), dtype=np.float32),
        text_embedder=lambda texts: np.ones((len(texts), 768), dtype=np.float32),
        semantic_space=fake_semantic_space(), fake=False, runtime_identity="generated-chain-runtime",
    )
    probe_payload = {"streams": [{"index": 0, "codec_type": "video", "time_base": "1/25"}],
                     "frames": [{"stream_index": 0, "best_effort_timestamp": str(v)} for v in (0, 13, 25, 38)]}
    def probe_runner(argv, **kwargs):
        return SimpleNamespace(returncode=0, stdout=json.dumps(probe_payload).encode(), stderr=b"")
    monkeypatch.setattr(
        "vip_fvs.real_source_service.retrieve_local_semantic",
        lambda *a, **k: SimpleNamespace(hits=(SimpleNamespace(source_sha256=source_sha, source_path=str(source), rank=1, score=.9, pts=0),)),
    )
    auth = {
        "authorization_id": "prepare-auth-v3", "source_path": str(source.resolve()),
        "source_revision_id": "generated-rev", "source_sha256": source_sha,
        "query_digest": hashlib.sha256(b'"target"').hexdigest(),
        "model_identity": runtime.semantic_space.model_identity,
        "model_revision": runtime.semantic_space.frozen_revision,
        "weights_sha256": runtime.semantic_space.weights_sha256,
        "semantic_space_id": runtime.semantic_space.frozen_revision,
        "index_root": str(index_root.resolve()), "index_digest": hashlib.sha256((f'"{index_root}"').encode()).hexdigest(),
        "output_root": str(output_root.resolve()), "allowed_stages": ["probe", "retrieve", "refine"],
        "local_only": True, "discovery_policy_ref": "discover-v3", "refinement_policy_ref": "refine-v3",
        "policy_digest": "1" * 64, "scope_digest": "2" * 64,
    }
    result = prepare_real_source(RealSourceRequest(
        source_path=source, query="target", authorization=auth, runtime=runtime,
        index_root=index_root, output_root=output_root, run_dir=run_dir,
        source_revision_id="generated-rev", attempt_id="generated-attempt",
        selected_stream_index=0, probe_runner=probe_runner,
    ))
    bundle_path = output_root / "review-bundle.json"
    assert bundle_path == result.bundle_path
    decision = create_human_decision(bundle=result.bundle, decision_id="generated-decision",
                                     principal_kind="human", principal_ref="human:test",
                                     decision_class="ACCEPT", rationale="Measured generated fixture.", target_plan_revision=1)
    decision_path = tmp_path / "decision.json"
    save_human_decision(decision, decision_path)
    artifacts = build_real_edit_plan(result.bundle, decision, plan_id="generated-plan", plan_revision=1)
    plan_path = tmp_path / "plan.json"
    save_real_plan(artifacts, plan_path)

    ffprobe = tmp_path / "ffprobe.py"
    ffprobe.write_text("#!/usr/bin/env python3\nimport json\nprint(json.dumps({'streams':[{'index':0,'codec_type':'video','time_base':'1/25'}], 'format':{}}))\n")
    ffmpeg = tmp_path / "ffmpeg.py"
    ffmpeg.write_text("#!/usr/bin/env python3\nfrom pathlib import Path\nimport sys\nPath(sys.argv[-1]).write_bytes(b'generated-preview')\n")
    ffprobe.chmod(ffprobe.stat().st_mode | stat.S_IXUSR); ffmpeg.chmod(ffmpeg.stat().st_mode | stat.S_IXUSR)
    probe_id = {"sha256": hashlib.sha256(ffprobe.read_bytes()).hexdigest()}
    ffmpeg_id = {"sha256": hashlib.sha256(ffmpeg.read_bytes()).hexdigest()}
    preview_auth = PreviewAuthorization(
        authorization_id="preview-generated", policy_identity="preview-policy", scope="NON_PRODUCTION_PREVIEW",
        plan_digest=artifacts.plan_digest, source_revision_id="generated-rev", source_sha256=source_sha,
        placement_digest=artifacts.placement_digest, mapping_digest=artifacts.mapping_digest,
        output_root=output_root, ffprobe_tool_digest=probe_id["sha256"], ffmpeg_tool_digest=ffmpeg_id["sha256"],
        tool_config_digest=tool_configuration_digest(probe_id, ffmpeg_id), review_bundle_record_digest=result.bundle.record_digest,
        review_bundle_dependency_digest=result.bundle.dependency_digest, human_decision_digest=decision.record_digest,
        review_bundle_ref=str(bundle_path), decision_ref=str(decision_path),
    )
    auth_path = tmp_path / "preview-auth.json"
    auth_path.write_text(json.dumps({**preview_auth.__dict__, "output_root": str(output_root)}, default=str,
                                    sort_keys=True, separators=(",", ":")) + "\n")
    assert cli.main(["preview-real", "--plan", str(plan_path), "--preview-authorization", str(auth_path),
                     "--source", str(source), "--output-root", str(output_root),
                     "--ffprobe-executable", str(ffprobe), "--ffmpeg-executable", str(ffmpeg),
                     "--run-id", "generated-run", "--attempt-id", "generated-preview-attempt"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "PASS"
