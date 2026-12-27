"""Public REAL preview CLI boundary tests (synthetic/injected only)."""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
import hashlib
import os
import stat
import pytest

from vip_fvs import cli
from vip_fvs.corpus_admission import (
    AdmissionBinding,
    CorpusAdmissionError,
    check_synthetic_preflight,
)
from vip_fvs.corpus_separation import authorization_scope_digest
from vip_fvs.local_preview import LocalPreviewAdapter, PreviewRefusal
from persistent_local_index.model_space import semantic_space_id


def _synthetic_preview_preflight(monkeypatch, tmp_path: Path, *, authorization=None):
    """Build sealed plumbing context without asserting a P1 trust decision."""
    import vip_fvs.corpus_admission as admission

    monkeypatch.setattr(admission.cs, "validate_attestation", lambda _value: None)
    p1_authorization = authorization or {"authorization_id": "synthetic-test-authorization"}
    binding = AdmissionBinding("synthetic-revision", "a" * 64, p1_authorization, "candidate.json")
    attestation = {
        "attestation_digest": "b" * 64,
        "authenticity_status": "SYNTHETIC_TRUST_DOUBLE_ONLY",
        "candidate_revision_id": binding.revision_id,
        "candidate_source_sha256": binding.source_sha256,
        "candidate_authorization_digest": authorization_scope_digest(p1_authorization),
        "byte_disjoint_status": "VERIFIED_DISJOINT_SYNTHETIC",
        "declared_relations_status": "VERIFIED_DISJOINT_SYNTHETIC",
    }
    plan_digest = "c" * 64
    preview_authorization_digest = "e" * 64
    output_root = tmp_path / "preview-output"
    context = check_synthetic_preflight(
        [attestation], bindings=[binding], operation="local_preview.render_preview",
        output_root=output_root, plan_digest=plan_digest,
        preview_authorization_digest=preview_authorization_digest,
    )
    return context, binding, plan_digest, output_root, preview_authorization_digest


def _synthetic_preview_request(adapter, *, context, binding, plan_digest, output_root,
                               preview_authorization_digest="e" * 64,
                               authorization=None):
    from types import SimpleNamespace

    artifacts = SimpleNamespace(plan=SimpleNamespace(digest=plan_digest))
    source_revision_id = "synthetic-revision" if binding is None else binding.revision_id
    source_sha256 = "a" * 64 if binding is None else binding.source_sha256
    preview_authorization = authorization or SimpleNamespace(
        source_revision_id=source_revision_id,
        source_sha256=source_sha256,
        record_digest=preview_authorization_digest,
        compute_digest=lambda: preview_authorization_digest,
    )
    return adapter.render_preview(
        artifacts, authorization=preview_authorization,
        source_path=output_root.parent / "must-not-read.mp4", output_root=output_root,
        ffprobe_executable=output_root.parent / "must-not-probe",
        ffmpeg_executable=output_root.parent / "must-not-render",
        synthetic_opt_in=True, synthetic_preflight=context, synthetic_binding=binding,
    )


def test_synthetic_preview_preflight_validates_then_refuses_before_any_effect(monkeypatch, tmp_path: Path):
    context, binding, plan_digest, output_root, preview_authorization_digest = _synthetic_preview_preflight(monkeypatch, tmp_path)
    calls = []
    adapter = LocalPreviewAdapter(runner=lambda *a, **k: calls.append((a, k)))

    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION_SYNTHETIC_PREFLIGHT_ONLY"):
        _synthetic_preview_request(adapter, context=context, binding=binding,
                                   plan_digest=plan_digest, output_root=output_root)

    assert calls == []
    assert not output_root.exists()


@pytest.mark.parametrize("missing", ["context", "binding"])
def test_synthetic_preview_opt_in_requires_both_ephemeral_inputs(monkeypatch, tmp_path: Path, missing):
    context, binding, plan_digest, output_root, preview_authorization_digest = _synthetic_preview_preflight(monkeypatch, tmp_path)
    if missing == "context":
        context = None
    else:
        binding = None
    adapter = LocalPreviewAdapter(runner=lambda *a, **k: pytest.fail("tool must not run"))

    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION"):
        _synthetic_preview_request(adapter, context=context, binding=binding,
                                   plan_digest=plan_digest, output_root=output_root)

    assert not output_root.exists()


def test_synthetic_preview_preflight_rejects_mismatched_preview_authorization_before_effect(monkeypatch, tmp_path: Path):
    context, binding, plan_digest, output_root, preview_authorization_digest = _synthetic_preview_preflight(monkeypatch, tmp_path)
    from types import SimpleNamespace

    wrong_authorization = SimpleNamespace(source_revision_id="other-revision", source_sha256="d" * 64,
                                          record_digest=preview_authorization_digest,
                                          compute_digest=lambda: preview_authorization_digest)
    adapter = LocalPreviewAdapter(runner=lambda *a, **k: pytest.fail("tool must not run"))

    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION"):
        _synthetic_preview_request(adapter, context=context, binding=binding,
                                   plan_digest=plan_digest, output_root=output_root,
                                   authorization=wrong_authorization)

    assert not output_root.exists()


def test_synthetic_preview_preflight_rejects_changed_preview_authorization_digest(monkeypatch, tmp_path: Path):
    context, binding, plan_digest, output_root, _ = _synthetic_preview_preflight(monkeypatch, tmp_path)
    from types import SimpleNamespace

    changed_authorization = SimpleNamespace(
        source_revision_id=binding.revision_id,
        source_sha256=binding.source_sha256,
        record_digest="f" * 64,
        compute_digest=lambda: "f" * 64,
    )
    adapter = LocalPreviewAdapter(runner=lambda *a, **k: pytest.fail("tool must not run"))

    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION"):
        _synthetic_preview_request(adapter, context=context, binding=binding,
                                   plan_digest=plan_digest, output_root=output_root,
                                   authorization=changed_authorization)

    assert not output_root.exists()


@pytest.mark.parametrize("mismatch", ["plan", "output", "binding", "forged-context"])
def test_synthetic_preview_preflight_rejects_stale_or_forged_binding_before_effect(
        monkeypatch, tmp_path: Path, mismatch):
    context, binding, plan_digest, output_root, preview_authorization_digest = _synthetic_preview_preflight(monkeypatch, tmp_path)
    if mismatch == "plan":
        plan_digest = "e" * 64
    elif mismatch == "output":
        output_root = tmp_path / "different-output"
    elif mismatch == "binding":
        binding = AdmissionBinding("other-revision", "f" * 64, binding.authorization, "candidate.json")
    else:
        context = replace(context, _seal=None)
    adapter = LocalPreviewAdapter(runner=lambda *a, **k: pytest.fail("tool must not run"))

    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION"):
        _synthetic_preview_request(adapter, context=context, binding=binding,
                                   plan_digest=plan_digest, output_root=output_root)

    assert not (tmp_path / "preview-output").exists()
    assert not (tmp_path / "different-output").exists()


def test_preflight_data_cannot_be_silently_ignored_without_opt_in(monkeypatch, tmp_path: Path):
    context, binding, plan_digest, output_root, preview_authorization_digest = _synthetic_preview_preflight(monkeypatch, tmp_path)
    adapter = LocalPreviewAdapter(runner=lambda *a, **k: pytest.fail("tool must not run"))

    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION"):
        adapter.render_preview(
            None, authorization=None, source_path=tmp_path / "source.mp4", output_root=output_root,
            ffprobe_executable=tmp_path / "ffprobe", ffmpeg_executable=tmp_path / "ffmpeg",
            synthetic_preflight=context, synthetic_binding=binding,
        )

    assert not output_root.exists()


def test_legacy_preview_adapter_opt_out_keeps_missing_authorization_refusal(tmp_path: Path):
    output_root = tmp_path / "legacy-output"
    adapter = LocalPreviewAdapter(runner=lambda *a, **k: pytest.fail("tool must not run"))

    with pytest.raises(PreviewRefusal, match="MISSING_AUTHORIZATION"):
        adapter.render_preview(
            None, authorization=None, source_path=tmp_path / "source.mp4", output_root=output_root,
            ffprobe_executable=tmp_path / "ffprobe", ffmpeg_executable=tmp_path / "ffmpeg",
        )

    assert not output_root.exists()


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


def test_preview_real_implementation_uses_distinct_receipt_without_synthetic_opt_in(
        monkeypatch, tmp_path: Path):
    from types import SimpleNamespace
    import vip_fvs.local_preview as local_preview
    import vip_fvs.real_plan as real_plan
    import vip_fvs.real_preview_qc as real_preview_qc
    import vip_fvs.real_preview_receipt as real_preview_receipt
    import vip_fvs.real_preview_verifier as real_preview_verifier

    output_root = tmp_path / "real-output"
    output_root.mkdir()
    artifacts = SimpleNamespace(plan=SimpleNamespace(plan_scope="REAL", digest="plan-digest"))
    authorization = SimpleNamespace(output_root=output_root)
    preview_artifact = SimpleNamespace(output_path=tmp_path / "preview.mp4")
    verification = SimpleNamespace(status="PASS", to_record=lambda: {"status": "PASS"})
    qc_report = SimpleNamespace(status="PASS", to_record=lambda: {"status": "PASS"})
    receipt = SimpleNamespace(
        record={"scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW", "status": "SUCCEEDED"},
        record_digest="d" * 64,
    )
    calls = {"render": [], "receipt": [], "saved": []}

    class PreviewAdapterDouble:
        def render_preview(self, rendered_artifacts, **kwargs):
            calls["render"].append((rendered_artifacts, kwargs))
            return preview_artifact

    class TechnicalQCDouble:
        @staticmethod
        def evaluate(result):
            assert result is verification
            return qc_report

    monkeypatch.setattr(real_plan, "load_real_plan", lambda _path: artifacts)
    monkeypatch.setattr(cli, "_load_preview_authorization", lambda _path, *, output_root: authorization)
    monkeypatch.setattr(local_preview, "LocalPreviewAdapter", PreviewAdapterDouble)
    monkeypatch.setattr(real_preview_verifier, "verify_preview", lambda *_a, **_k: verification)
    monkeypatch.setattr(real_preview_qc, "TechnicalQC", TechnicalQCDouble)
    monkeypatch.setattr(real_preview_receipt, "build_real_preview_receipt",
                        lambda **_kwargs: calls["receipt"].append(_kwargs) or receipt)
    monkeypatch.setattr(real_preview_receipt, "save_real_preview_receipt",
                        lambda saved, path, *, authorized_output_root:
                        calls["saved"].append((saved, path, authorized_output_root)) or path)

    args = SimpleNamespace(
        plan=str(tmp_path / "plan.json"), source=str(tmp_path / "source.mp4"),
        output_root=str(output_root), authorization=str(tmp_path / "authorization.json"),
        ffprobe_executable="ffprobe", ffmpeg_executable="ffmpeg", attempt_id="attempt-1",
        run_id="run-1", receipt_path=None,
    )
    result = cli._preview_real(args)

    assert result["scope"] == "LOCAL_REAL_NON_PRODUCTION_PREVIEW"
    assert result["status"] == "PASS"
    assert result["receipt_path"] == str(output_root / "preview-receipt.json")
    assert len(calls["receipt"]) == 1 and calls["saved"][0][0] is receipt
    assert calls["saved"][0][2] == output_root
    assert len(calls["render"]) == 1
    render_kwargs = calls["render"][0][1]
    assert not {"synthetic_opt_in", "synthetic_preflight", "synthetic_binding"} & render_kwargs.keys()


def test_preview_real_rejects_missing_or_mismatched_synthetic_bindings_before_render(
        monkeypatch, tmp_path: Path):
    from types import SimpleNamespace
    import vip_fvs.corpus_admission as admission
    import vip_fvs.local_preview as local_preview
    import vip_fvs.real_plan as real_plan

    output_root = tmp_path / "preview-output"
    output_root.mkdir()
    source = tmp_path / "source.mp4"
    artifacts = SimpleNamespace(plan=SimpleNamespace(plan_scope="REAL", digest="c" * 64))
    authorization_record = {
        "authorization_id": "synthetic-test-authorization",
        "source_revision_id": "revision-1",
        "source_sha256": "a" * 64,
        "output_root": str(output_root),
    }
    authorization_digest = "e" * 64
    authorization = SimpleNamespace(
        output_root=output_root, source_revision_id="revision-1", source_sha256="a" * 64,
        record_digest=authorization_digest, compute_digest=lambda: authorization_digest,
    )
    binding = AdmissionBinding("revision-1", "a" * 64, authorization_record, str(source.resolve()))
    monkeypatch.setattr(admission.cs, "validate_attestation", lambda _attestation: None)
    attestation = {
        "attestation_digest": "b" * 64,
        "authenticity_status": "SYNTHETIC_TRUST_DOUBLE_ONLY",
        "candidate_revision_id": binding.revision_id,
        "candidate_source_sha256": binding.source_sha256,
        "candidate_authorization_digest": authorization_scope_digest(authorization_record),
        "byte_disjoint_status": "VERIFIED_DISJOINT_SYNTHETIC",
        "declared_relations_status": "VERIFIED_DISJOINT_SYNTHETIC",
    }
    context = check_synthetic_preflight(
        [attestation], bindings=[binding], operation="local_preview.render_preview",
        output_root=output_root, plan_digest=artifacts.plan.digest,
        preview_authorization_digest=authorization_digest,
    )
    calls = []

    class PreviewAdapterDouble(local_preview.LocalPreviewAdapter):
        def __init__(self):
            super().__init__(runner=lambda *_args, **_kwargs:
                             pytest.fail("preview tools must not run for synthetic preflight"))

    monkeypatch.setattr(real_plan, "load_real_plan", lambda _path: artifacts)
    monkeypatch.setattr(cli, "_load_preview_authorization", lambda _path, *, output_root: authorization)
    monkeypatch.setattr(local_preview, "LocalPreviewAdapter", PreviewAdapterDouble)
    args = SimpleNamespace(
        plan=str(tmp_path / "plan.json"), source=str(source), output_root=str(output_root),
        authorization=str(tmp_path / "authorization.json"), ffprobe_executable="ffprobe",
        ffmpeg_executable="ffmpeg", attempt_id="attempt-1", run_id="run-1", receipt_path=None,
    )

    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION_DECLARATION_INVALID"):
        cli._preview_real(args, synthetic_preflight=context, admission_bindings=None)
    mismatched = AdmissionBinding("other-revision", "f" * 64, authorization_record, str(source.resolve()))
    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION_DECLARATION_INVALID"):
        cli._preview_real(args, synthetic_preflight=context, admission_bindings=[mismatched])
    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION_SYNTHETIC_PREFLIGHT_ONLY"):
        cli._preview_real(args, synthetic_preflight=context, admission_bindings=[binding])
    assert calls == []
    assert list(output_root.iterdir()) == []


def test_public_preview_real_executes_full_generated_fixture_chain(monkeypatch, tmp_path: Path, capsys):
    return test_generated_prepare_to_preview_chain_has_no_authority_monkeypatch(monkeypatch, tmp_path, capsys)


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
        lambda measured, *a, **k: SimpleNamespace(space_id=semantic_space_id(runtime.semantic_space), generation_id="generated-generation", hits=(SimpleNamespace(source_sha256=source_sha, source_path=str(measured.source_path), rank=1, score=.9, pts=0, stream_index=0, timebase_num=1, timebase_den=25),)),
    )
    model_root = tmp_path / "model"
    auth_body = {
        "source_path": str(source.resolve()), "source_sha256": source_sha,
        "purpose": "generated-preview-chain-test-only", "model_root": str(model_root.resolve()),
        "model_revision": runtime.semantic_space.frozen_revision,
        "weights_sha256": runtime.semantic_space.weights_sha256,
        "runtime_root": str((tmp_path / "runtime").resolve()),
        "index_root": str(index_root.resolve()), "output_root": str(output_root.resolve()),
        "allowed_stages": ["decode", "embed", "index", "probe", "retrieve", "refine"],
        "authorization_id": "prepare-auth-v3", "source_revision_id": "generated-rev",
        "query_digest": hashlib.sha256(json.dumps("target", sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        "model_identity": runtime.semantic_space.model_identity,
        "semantic_space_id": semantic_space_id(runtime.semantic_space),
        "index_digest": hashlib.sha256(json.dumps(str(index_root.resolve()), sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        "local_only": True, "expires_at": "2099-01-01T00:00:00+00:00", "revoked": False,
        "selected_stream_index": 0, "policy_digest": "1" * 64, "scope_digest": "2" * 64,
    }
    auth_body["record_digest"] = hashlib.sha256(
        json.dumps(auth_body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    from vip_fvs.pilot_authorization import PilotAuthorization
    auth = PilotAuthorization(
        source_path=Path(auth_body["source_path"]),
        source_sha256=auth_body["source_sha256"],
        purpose=auth_body["purpose"],
        model_root=Path(auth_body["model_root"]),
        model_revision=auth_body["model_revision"],
        weights_sha256=auth_body["weights_sha256"],
        runtime_root=Path(auth_body["runtime_root"]),
        index_root=Path(auth_body["index_root"]),
        output_root=Path(auth_body["output_root"]),
        allowed_stages=tuple(auth_body["allowed_stages"]),
        authorization_id=auth_body["authorization_id"],
        source_revision_id=auth_body["source_revision_id"],
        query_digest=auth_body["query_digest"],
        semantic_space_id=auth_body["semantic_space_id"],
        model_identity=auth_body["model_identity"],
        index_digest=auth_body["index_digest"],
        local_only=auth_body["local_only"],
        expires_at=auth_body["expires_at"],
        revoked=auth_body["revoked"],
        selected_stream_index=auth_body["selected_stream_index"],
        policy_digest=auth_body["policy_digest"],
        scope_digest=auth_body["scope_digest"],
        record_digest=auth_body["record_digest"],
    )
    result = prepare_real_source(RealSourceRequest(
        source_path=source, query="target", authorization=auth, runtime=runtime,
        index_root=index_root, output_root=output_root, run_dir=run_dir,
        source_revision_id="generated-rev", attempt_id="generated-attempt",
        selected_stream_index=0, probe_runner=probe_runner, model_root=model_root,
        source_snapshot_root=tmp_path / "snapshot-store",
        max_source_bytes=1_000_000, max_store_bytes=2_000_000,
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
    ffprobe.write_text("#!/usr/bin/env python3\nimport json\nprint(json.dumps({'streams':[{'index':0,'codec_type':'video','time_base':'1/25','duration_ts':13}], 'format':{}}))\n")
    ffmpeg = tmp_path / "ffmpeg.py"
    ffmpeg.write_text("#!/usr/bin/env python3\nfrom pathlib import Path\nimport sys\nPath(sys.argv[-1]).write_bytes(b'generated-preview')\n")
    ffprobe.chmod(ffprobe.stat().st_mode | stat.S_IXUSR); ffmpeg.chmod(ffmpeg.stat().st_mode | stat.S_IXUSR)
    probe_id = {"sha256": hashlib.sha256(ffprobe.read_bytes()).hexdigest()}
    ffmpeg_id = {"sha256": hashlib.sha256(ffmpeg.read_bytes()).hexdigest()}
    preview_auth = PreviewAuthorization.create(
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


def test_seal_preview_evidence_file_atomic_canonical_and_fail_closed(monkeypatch, tmp_path: Path):
    from vip_fvs.real_preview_receipt import seal_preview_evidence_file

    output_root = tmp_path / "out"
    output_root.mkdir()
    target = output_root / "verifier.json"
    record = {"b": 2, "a": 1, "status": "PASS"}

    sealed = seal_preview_evidence_file(record, target, authorized_output_root=output_root)
    assert sealed == target
    expected_bytes = (json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")
    assert target.read_bytes() == expected_bytes
    # No stray temp files remain.
    assert [p.name for p in output_root.iterdir()] == ["verifier.json"]

    # Idempotent when identical sealed content already exists.
    assert seal_preview_evidence_file(record, target, authorized_output_root=output_root) == target

    # Differing existing sealed evidence is rejected without overwriting.
    with pytest.raises(ValueError, match="sealed preview evidence differs"):
        seal_preview_evidence_file({"a": 1, "b": 999}, target, authorized_output_root=output_root)
    assert target.read_bytes() == expected_bytes
    assert [p.name for p in output_root.iterdir()] == ["verifier.json"]

    # Symlink target is rejected without overwriting the symlink destination.
    victim = tmp_path / "victim.json"
    victim.write_text("do-not-overwrite\n", encoding="utf-8")
    sym_target = output_root / "technical-qc.json"
    sym_target.symlink_to(victim)
    with pytest.raises(ValueError, match="symlink"):
        seal_preview_evidence_file(record, sym_target, authorized_output_root=output_root)
    assert victim.read_text(encoding="utf-8") == "do-not-overwrite\n"

    # Symlink parent directory is rejected.
    sym_dir = tmp_path / "link-out"
    sym_dir.symlink_to(output_root)
    with pytest.raises(ValueError, match="symlink"):
        seal_preview_evidence_file(record, sym_dir / "nested.json")

    # Non-regular target (directory) is rejected.
    dir_target = output_root / "not-a-file.json"
    dir_target.mkdir()
    with pytest.raises(ValueError, match="regular file"):
        seal_preview_evidence_file(record, dir_target, authorized_output_root=output_root)

    # Target outside authorized_output_root is rejected.
    with pytest.raises(ValueError, match="outside authorized output root"):
        seal_preview_evidence_file(record, tmp_path / "escape.json", authorized_output_root=output_root)

    # Temp file is cleaned up if os.link fails unexpectedly.
    fail_target = output_root / "link-fail.json"
    monkeypatch.setattr(os, "link", lambda _src, _dst: (_ for _ in ()).throw(OSError("simulated link error")))
    with pytest.raises(OSError, match="simulated link error"):
        seal_preview_evidence_file(record, fail_target, authorized_output_root=output_root)
    assert not any(p.name.startswith(".link-fail.json.") for p in output_root.iterdir())


def test_preview_real_rejects_stripped_symlink_auth_and_existing_differing_evidence(monkeypatch, tmp_path: Path):
    from types import SimpleNamespace
    import vip_fvs.local_preview as local_preview
    import vip_fvs.real_plan as real_plan
    import vip_fvs.real_preview_qc as real_preview_qc
    import vip_fvs.real_preview_receipt as real_preview_receipt
    import vip_fvs.real_preview_verifier as real_preview_verifier

    output_root = (tmp_path / "out").resolve()
    output_root.mkdir()
    artifacts = SimpleNamespace(plan=SimpleNamespace(plan_scope="REAL", digest="a" * 64))
    monkeypatch.setattr(real_plan, "load_real_plan", lambda _path: artifacts)

    auth = local_preview.PreviewAuthorization.create(
        authorization_id="cli-auth",
        policy_identity="policy",
        scope="NON_PRODUCTION_PREVIEW",
        plan_digest="a" * 64,
        source_revision_id="rev-1",
        source_sha256="b" * 64,
        placement_digest="c" * 64,
        mapping_digest="d" * 64,
        output_root=output_root,
        ffprobe_tool_digest="e" * 64,
        ffmpeg_tool_digest="f" * 64,
        tool_config_digest="0" * 64,
    )
    record = {**auth.__dict__, "output_root": str(output_root)}
    valid_auth_path = tmp_path / "valid-auth.json"
    valid_auth_path.write_text(json.dumps(record, sort_keys=True) + "\n", encoding="utf-8")

    # Stripped authorization JSON (no record_digest) is rejected before render.
    stripped_auth_path = tmp_path / "stripped-auth.json"
    stripped_auth_path.write_text(
        json.dumps({k: v for k, v in record.items() if k != "record_digest"}) + "\n", encoding="utf-8"
    )
    args_stripped = SimpleNamespace(
        plan=str(tmp_path / "plan.json"), source=str(tmp_path / "source.mp4"),
        output_root=str(output_root), authorization=str(stripped_auth_path),
        ffprobe_executable="ffprobe", ffmpeg_executable="ffmpeg",
        attempt_id="attempt-1", run_id="run-1", receipt_path=None,
    )
    with pytest.raises(ValueError, match="record_digest"):
        cli._preview_real(args_stripped)

    # Symlinked authorization JSON is rejected because _preview_real does not resolve it early.
    symlink_auth_path = tmp_path / "symlink-auth.json"
    symlink_auth_path.symlink_to(valid_auth_path)
    args_symlink = SimpleNamespace(**{**vars(args_stripped), "authorization": str(symlink_auth_path)})
    with pytest.raises(ValueError, match="symlink"):
        cli._preview_real(args_symlink)

    # Differing existing verifier.json is rejected before save_real_preview_receipt runs.
    existing_verifier = output_root / "verifier.json"
    existing_verifier.write_text('{"status":"PRIOR"}\n', encoding="utf-8")
    receipt_saved = []

    class PreviewAdapterDouble:
        def render_preview(self, _rendered, **_kwargs):
            return SimpleNamespace(output_path=output_root / "preview.mp4")

    monkeypatch.setattr(local_preview, "LocalPreviewAdapter", PreviewAdapterDouble)
    monkeypatch.setattr(real_preview_verifier, "verify_preview",
                        lambda *_a, **_k: SimpleNamespace(status="PASS", to_record=lambda: {"status": "PASS"}))
    monkeypatch.setattr(real_preview_qc, "TechnicalQC",
                        SimpleNamespace(evaluate=staticmethod(lambda _v: SimpleNamespace(status="PASS", to_record=lambda: {"status": "PASS"}))))
    monkeypatch.setattr(real_preview_receipt, "save_real_preview_receipt",
                        lambda *a, **k: receipt_saved.append((a, k)))

    args_valid = SimpleNamespace(**{**vars(args_stripped), "authorization": str(valid_auth_path)})
    with pytest.raises(ValueError, match="sealed preview evidence differs"):
        cli._preview_real(args_valid)
    assert existing_verifier.read_text(encoding="utf-8") == '{"status":"PRIOR"}\n'
    assert receipt_saved == []


def _make_valid_succeeded_real_bundle(
    output_root: Path,
    *,
    attempt_id: str = "attempt-matrix-1",
    run_id: str = "run-matrix-1",
    source_revision_id: str = "rev-matrix-1",
    source_sha256: str | None = None,
) -> tuple[dict, dict, dict, Path]:
    """Create a valid preview.mp4 plus matching verifier, technical_qc, and receipt records."""
    output_root.mkdir(parents=True, exist_ok=True)
    preview_path = output_root / "plan-matrix.preview.mp4"
    preview_bytes = b"synthetic-preview-payload"
    preview_path.write_bytes(preview_bytes)
    output_sha = hashlib.sha256(preview_bytes).hexdigest()
    src_sha = source_sha256 or ("a" * 64)
    verifier = {
        "status": "PASS",
        "attempt_id": attempt_id,
        "source_revision_id": source_revision_id,
        "source_sha256": src_sha,
        "output_sha256": output_sha,
        "artifact_id": f"verify:{attempt_id}",
        "independent_of_producer": True,
    }
    technical_qc = {
        "status": "PASS",
        "attempt_id": attempt_id,
        "verification_artifact_id": f"verify:{attempt_id}",
    }
    verifier_bytes = (json.dumps(verifier, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")
    qc_bytes = (json.dumps(technical_qc, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")
    d = "b" * 64
    receipt_record = {
        "schema": "vip_fvs.real_preview_receipt.v1",
        "receipt_id": f"preview-receipt:{attempt_id}",
        "run_id": run_id,
        "attempt_id": attempt_id,
        "status": "SUCCEEDED",
        "scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW",
        "source": {
            "source_revision_id": source_revision_id,
            "source_sha256": src_sha,
            "source_byte_count": 100,
            "selected_stream_index": 0,
            "timebase": {"num": 1, "den": 25},
        },
        "lifecycle": {
            "review_bundle_ref": str(output_root / "review-bundle.json"),
            "review_bundle_digest": d,
            "review_bundle_dependency_digest": d,
            "decision_ref": str(output_root / "decision.json"),
            "decision_digest": d,
            "plan_ref": str(output_root / "plan.json"),
            "plan_digest": d,
            "placement_digest": d,
            "mapping_digest": d,
        },
        "authorization": {
            "authorization_id": "auth-matrix-1",
            "authorization_digest": d,
            "policy_identity": "policy:preview",
            "scope": "NON_PRODUCTION_PREVIEW",
        },
        "preview": {
            "output_ref": str(preview_path),
            "output_sha256": output_sha,
            "output_byte_count": len(preview_bytes),
            "source_sha256_before": src_sha,
            "source_sha256_after": src_sha,
            "source_byte_count_before": 100,
            "source_byte_count_after": 100,
            "source_start_pts": 0,
            "source_end_pts": 25,
            "preview_digest": d,
        },
        "verifier": {
            "status": "PASS",
            "attempt_id": attempt_id,
            "digest": hashlib.sha256(verifier_bytes).hexdigest(),
            "artifact_ref": str(output_root / "verifier.json"),
            "evidence_class": "MEASURED",
        },
        "technical_qc": {
            "status": "PASS",
            "attempt_id": attempt_id,
            "digest": hashlib.sha256(qc_bytes).hexdigest(),
            "artifact_ref": str(output_root / "technical-qc.json"),
            "evidence_class": "MEASURED",
        },
        "tooling": {"ffprobe_digest": d, "ffmpeg_digest": d, "configuration_digest": d},
        "production_eligible": False,
        "export_eligible": False,
        "NOT_OBSERVED": ["VISUALLY_OBSERVED", "AUDIO_OBSERVED"],
    }
    return verifier, technical_qc, receipt_record, preview_path


def test_receipt_last_interruption_and_retry_boundaries(monkeypatch, tmp_path: Path):
    """Verify orphan rejection and idempotent retry across every interruption boundary."""
    from vip_fvs._preview_auth_io import (
        seal_preview_evidence_file,
        seal_preview_evidence_pair,
    )
    from vip_fvs.real_preview_receipt import (
        RealPreviewReceipt,
        ReceiptDurabilityError,
        load_real_preview_receipt,
        save_real_preview_receipt,
    )

    output_root = (tmp_path / "out").resolve()
    verifier, technical_qc, receipt_record, _ = _make_valid_succeeded_real_bundle(output_root)
    receipt_path = output_root / "preview-receipt.json"

    # Boundary 1: interrupted after verifier.json only -> orphan pair rejected by consumer.
    seal_preview_evidence_file(verifier, output_root / "verifier.json", authorized_output_root=output_root)
    with pytest.raises(ValueError):
        load_real_preview_receipt(receipt_path, authorized_output_root=output_root)

    # Boundary 2: interrupted after both evidence files, before receipt -> still rejected.
    seal_preview_evidence_pair(verifier, technical_qc, output_root=output_root)
    with pytest.raises(ValueError):
        load_real_preview_receipt(receipt_path, authorized_output_root=output_root)

    # Boundary 3: failure AFTER receipt visibility (parent-dir fsync fails).
    # Receipt MUST remain visible on disk and durability error MUST report both states.
    real_fsync = os.fsync
    fsync_calls = {"count": 0}

    def fail_on_dir_fsync(fd: int) -> None:
        fsync_calls["count"] += 1
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            raise OSError("simulated dir fsync failure")
        real_fsync(fd)

    receipt = RealPreviewReceipt.create(receipt_record, authorized_output_root=output_root)
    monkeypatch.setattr(os, "fsync", fail_on_dir_fsync)
    with pytest.raises(ReceiptDurabilityError, match="RECEIPT_VISIBLE_DURABILITY_UNCONFIRMED") as exc_info:
        save_real_preview_receipt(receipt, receipt_path, authorized_output_root=output_root)
    assert exc_info.value.receipt_visible is True
    assert exc_info.value.durability_confirmed is False
    assert exc_info.value.receipt_path == receipt_path
    # Visible receipt was NOT destructively rolled back.
    assert receipt_path.is_file()
    assert load_real_preview_receipt(receipt_path, authorized_output_root=output_root).record_digest == receipt.record_digest

    # Boundary 4: retry after receipt visibility once fsync recovers -> idempotent success + dir fsync.
    dir_fsyncs: list[int] = []

    def record_fsync(fd: int) -> None:
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            dir_fsyncs.append(fd)
        real_fsync(fd)

    monkeypatch.setattr(os, "fsync", record_fsync)
    assert seal_preview_evidence_pair(verifier, technical_qc, output_root=output_root) == (
        output_root / "verifier.json",
        output_root / "technical-qc.json",
    )
    assert save_real_preview_receipt(receipt, receipt_path, authorized_output_root=output_root) == receipt_path
    assert len(dir_fsyncs) >= 3
    loaded = load_real_preview_receipt(receipt_path, authorized_output_root=output_root)
    assert loaded.record_digest == receipt.record_digest


def test_evidence_dir_fsync_failure_is_not_swallowed_and_blocks_receipt(monkeypatch, tmp_path: Path):
    """Evidence parent-directory fsync failures must propagate rather than being swallowed."""
    from vip_fvs._preview_auth_io import seal_preview_evidence_pair

    output_root = (tmp_path / "out").resolve()
    verifier, technical_qc, _, _ = _make_valid_succeeded_real_bundle(output_root)
    real_open = os.open

    def fail_dir_open(path, flags, *args, **kwargs):
        if Path(path) == output_root:
            raise OSError("simulated dir open failure")
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", fail_dir_open)
    with pytest.raises(OSError, match="simulated dir open failure"):
        seal_preview_evidence_pair(verifier, technical_qc, output_root=output_root)
    assert not (output_root / "preview-receipt.json").exists()


def test_concurrent_identical_and_conflicting_writers(tmp_path: Path):
    """Concurrent identical writers succeed cleanly; conflicting writers fail closed."""
    from concurrent.futures import ThreadPoolExecutor

    from vip_fvs._preview_auth_io import seal_preview_evidence_pair
    from vip_fvs.real_preview_receipt import (
        RealPreviewReceipt,
        load_real_preview_receipt,
        save_real_preview_receipt,
    )

    output_root = (tmp_path / "concurrent-identical").resolve()
    verifier, technical_qc, receipt_record, _ = _make_valid_succeeded_real_bundle(output_root)
    receipt_path = output_root / "preview-receipt.json"

    def publish_identical(_idx: int) -> str:
        seal_preview_evidence_pair(verifier, technical_qc, output_root=output_root)
        receipt = RealPreviewReceipt.create(receipt_record, authorized_output_root=output_root)
        save_real_preview_receipt(receipt, receipt_path, authorized_output_root=output_root)
        return receipt.record_digest

    with ThreadPoolExecutor(max_workers=6) as pool:
        digests = list(pool.map(publish_identical, range(6)))
    assert len(set(digests)) == 1
    assert load_real_preview_receipt(receipt_path, authorized_output_root=output_root).record_digest == digests[0]

    # Conflicting concurrent writers: exactly one winner, all conflicting writers fail closed.
    conflict_root = (tmp_path / "concurrent-conflict").resolve()
    v1, q1, r1, _ = _make_valid_succeeded_real_bundle(conflict_root, attempt_id="attempt-a", run_id="run-a")
    v2, q2, _r2, _ = _make_valid_succeeded_real_bundle(conflict_root, attempt_id="attempt-b", run_id="run-b")
    seal_preview_evidence_pair(v1, q1, output_root=conflict_root)
    conflict_receipt_path = conflict_root / "preview-receipt.json"
    rec1 = RealPreviewReceipt.create(r1, authorized_output_root=conflict_root)
    rec1_alt = RealPreviewReceipt.create({**r1, "run_id": "run-conflict"}, authorized_output_root=conflict_root)

    def race_receipt(rec: RealPreviewReceipt) -> str:
        try:
            save_real_preview_receipt(rec, conflict_receipt_path, authorized_output_root=conflict_root)
            return f"ok:{rec.record['run_id']}"
        except ValueError as exc:
            return f"err:{exc}"

    with ThreadPoolExecutor(max_workers=4) as pool:
        outcomes = list(pool.map(race_receipt, [rec1, rec1_alt, rec1, rec1_alt]))
    ok_runs = {item.split(":", 1)[1] for item in outcomes if item.startswith("ok:")}
    assert len(ok_runs) == 1
    assert any(item.startswith("err:") for item in outcomes)
    # Conflicting evidence writer also fails closed without corrupting sealed verifier.json.
    with pytest.raises(ValueError, match="sealed preview evidence differs"):
        seal_preview_evidence_pair(v2, q2, output_root=conflict_root)
    assert load_real_preview_receipt(conflict_receipt_path, authorized_output_root=conflict_root).record["run_id"] in ok_runs


def test_preexisting_minimal_valid_receipt_remains_compatible(tmp_path: Path):
    """Pre-existing valid receipts with minimal PASS/attempt_id evidence files remain accepted."""
    from vip_fvs.real_preview_receipt import (
        RealPreviewReceipt,
        load_real_preview_receipt,
        save_real_preview_receipt,
    )

    output_root = (tmp_path / "legacy-compat").resolve()
    output_root.mkdir()
    preview = output_root / "legacy.preview.mp4"
    preview.write_bytes(b"legacy-preview")
    verifier = output_root / "verifier.json"
    qc = output_root / "technical-qc.json"
    verifier.write_bytes(b'{"status":"PASS","attempt_id":"legacy-attempt-1"}\n')
    qc.write_bytes(b'{"status":"PASS","attempt_id":"legacy-attempt-1"}\n')
    d = "c" * 64
    record = {
        "schema": "vip_fvs.real_preview_receipt.v1",
        "receipt_id": "preview-receipt:legacy-attempt-1",
        "run_id": "legacy-run-1",
        "attempt_id": "legacy-attempt-1",
        "status": "SUCCEEDED",
        "scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW",
        "source": {
            "source_revision_id": "legacy-rev",
            "source_sha256": d,
            "source_byte_count": 10,
            "selected_stream_index": 0,
            "timebase": {"num": 1, "den": 1000},
        },
        "lifecycle": {
            "review_bundle_ref": "bundle",
            "review_bundle_digest": d,
            "review_bundle_dependency_digest": d,
            "decision_ref": "decision",
            "decision_digest": d,
            "plan_ref": "plan",
            "plan_digest": d,
            "placement_digest": d,
            "mapping_digest": d,
        },
        "authorization": {
            "authorization_id": "legacy-auth",
            "authorization_digest": d,
            "policy_identity": "policy:preview",
            "scope": "NON_PRODUCTION_PREVIEW",
        },
        "preview": {
            "output_ref": str(preview),
            "output_sha256": hashlib.sha256(preview.read_bytes()).hexdigest(),
            "output_byte_count": preview.stat().st_size,
            "source_sha256_before": d,
            "source_sha256_after": d,
            "source_byte_count_before": 10,
            "source_byte_count_after": 10,
            "source_start_pts": 0,
            "source_end_pts": 1000,
            "preview_digest": d,
        },
        "verifier": {
            "status": "PASS",
            "attempt_id": "legacy-attempt-1",
            "digest": hashlib.sha256(verifier.read_bytes()).hexdigest(),
            "artifact_ref": str(verifier),
            "evidence_class": "MEASURED",
        },
        "technical_qc": {
            "status": "PASS",
            "attempt_id": "legacy-attempt-1",
            "digest": hashlib.sha256(qc.read_bytes()).hexdigest(),
            "artifact_ref": str(qc),
            "evidence_class": "MEASURED",
        },
        "tooling": {"ffprobe_digest": d, "ffmpeg_digest": d, "configuration_digest": d},
        "production_eligible": False,
        "export_eligible": False,
        "NOT_OBSERVED": ["VISUALLY_OBSERVED", "AUDIO_OBSERVED"],
    }
    receipt = RealPreviewReceipt.create(record, authorized_output_root=output_root)
    receipt_path = save_real_preview_receipt(receipt, output_root / "preview-receipt.json", authorized_output_root=output_root)
    loaded = load_real_preview_receipt(receipt_path, authorized_output_root=output_root)
    assert loaded.record_digest == receipt.record_digest

