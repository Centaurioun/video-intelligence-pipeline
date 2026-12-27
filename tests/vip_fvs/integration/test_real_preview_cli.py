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


def _make_valid_preview_auth_record(output_root: Path) -> tuple[dict[str, object], str]:
    from vip_fvs.local_preview import PreviewAuthorization

    auth = PreviewAuthorization(
        authorization_id="auth-hardening-test",
        policy_identity="preview-policy",
        scope="NON_PRODUCTION_PREVIEW",
        plan_digest="1" * 64,
        source_revision_id="rev-1",
        source_sha256="2" * 64,
        placement_digest="3" * 64,
        mapping_digest="4" * 64,
        output_root=output_root,
        ffprobe_tool_digest="5" * 64,
        ffmpeg_tool_digest="6" * 64,
        tool_config_digest="7" * 64,
    )
    record = {**auth.__dict__, "output_root": str(output_root)}
    return record, auth.record_digest


def test_load_preview_authorization_accepts_valid_unwrapped_and_wrapped(tmp_path: Path):
    output_root = (tmp_path / "out").resolve()
    record, expected_digest = _make_valid_preview_auth_record(output_root)

    unwrapped_path = tmp_path / "auth.json"
    unwrapped_path.write_text(json.dumps(record), encoding="utf-8")
    loaded = cli._load_preview_authorization(unwrapped_path, output_root=output_root)
    assert loaded.record_digest == expected_digest
    assert loaded.output_root == output_root

    wrapped_path = tmp_path / "auth-wrapped.json"
    wrapped_path.write_text(json.dumps({"authorization": record}), encoding="utf-8")
    loaded_wrapped = cli._load_preview_authorization(wrapped_path, output_root=output_root)
    assert loaded_wrapped.record_digest == expected_digest
    assert loaded_wrapped.output_root == output_root


@pytest.mark.parametrize("bad_digest", [
    "__MISSING__",
    "",
    "   ",
    None,
    12345,
    "A" * 64,
    "a" * 63,
    "a" * 65,
    "g" * 64,
    "0" * 64,
])
def test_load_preview_authorization_rejects_missing_malformed_or_mismatched_digest(tmp_path: Path, bad_digest):
    output_root = (tmp_path / "out").resolve()
    record, _ = _make_valid_preview_auth_record(output_root)
    if bad_digest == "__MISSING__":
        record.pop("record_digest", None)
    else:
        record["record_digest"] = bad_digest
    auth_path = tmp_path / "tampered-auth.json"
    auth_path.write_text(json.dumps(record), encoding="utf-8")

    with pytest.raises(ValueError):
        cli._load_preview_authorization(auth_path, output_root=output_root)


def test_load_preview_authorization_rejects_tampered_field_with_original_digest(tmp_path: Path):
    output_root = (tmp_path / "out").resolve()
    record, _ = _make_valid_preview_auth_record(output_root)
    record["timeout_seconds"] = 999.0
    auth_path = tmp_path / "tampered-field-auth.json"
    auth_path.write_text(json.dumps(record), encoding="utf-8")

    with pytest.raises(ValueError, match="digest mismatch"):
        cli._load_preview_authorization(auth_path, output_root=output_root)


@pytest.mark.parametrize("bad_output_root", [
    "__MISSING__",
    "",
    "   ",
    None,
    123,
    "__OTHER__",
])
def test_load_preview_authorization_rejects_missing_or_mismatched_output_root(tmp_path: Path, bad_output_root):
    output_root = (tmp_path / "out").resolve()
    record, _ = _make_valid_preview_auth_record(output_root)
    if bad_output_root == "__MISSING__":
        record.pop("output_root", None)
    elif bad_output_root == "__OTHER__":
        other_root = (tmp_path / "other-out").resolve()
        record, _ = _make_valid_preview_auth_record(other_root)
    else:
        record["output_root"] = bad_output_root
    auth_path = tmp_path / "bad-root-auth.json"
    auth_path.write_text(json.dumps(record), encoding="utf-8")

    with pytest.raises(ValueError, match="output_root|output root"):
        cli._load_preview_authorization(auth_path, output_root=output_root)


def test_load_preview_authorization_rejects_symlinks_and_non_regular_files(tmp_path: Path):
    output_root = (tmp_path / "out").resolve()
    record, _ = _make_valid_preview_auth_record(output_root)
    real_dir = tmp_path / "real-dir"
    real_dir.mkdir()
    real_auth = real_dir / "auth.json"
    real_auth.write_text(json.dumps(record), encoding="utf-8")

    direct_symlink = tmp_path / "auth-link.json"
    direct_symlink.symlink_to(real_auth)
    with pytest.raises(ValueError, match="symlink"):
        cli._load_preview_authorization(direct_symlink, output_root=output_root)

    dangling_symlink = tmp_path / "dangling-auth-link.json"
    dangling_symlink.symlink_to(tmp_path / "does-not-exist.json")
    with pytest.raises(ValueError, match="symlink"):
        cli._load_preview_authorization(dangling_symlink, output_root=output_root)

    parent_symlink = tmp_path / "link-dir"
    parent_symlink.symlink_to(real_dir)
    with pytest.raises(ValueError, match="symlink"):
        cli._load_preview_authorization(parent_symlink / "auth.json", output_root=output_root)

    with pytest.raises(ValueError, match="regular file"):
        cli._load_preview_authorization(real_dir, output_root=output_root)

    fifo_path = tmp_path / "auth.fifo"
    os.mkfifo(fifo_path)
    with pytest.raises(ValueError, match="regular file"):
        cli._load_preview_authorization(fifo_path, output_root=output_root)


def test_preview_real_and_admission_reject_symlinked_authorization_before_adapter_or_preflight(
        monkeypatch, tmp_path: Path):
    from types import SimpleNamespace
    import vip_fvs.cli_admission as cli_admission
    import vip_fvs.local_preview as local_preview
    import vip_fvs.real_plan as real_plan

    output_root = (tmp_path / "out").resolve()
    output_root.mkdir()
    record, _ = _make_valid_preview_auth_record(output_root)
    real_auth = tmp_path / "real-auth.json"
    real_auth.write_text(json.dumps(record), encoding="utf-8")
    auth_symlink = tmp_path / "auth-symlink.json"
    auth_symlink.symlink_to(real_auth)

    artifacts = SimpleNamespace(plan=SimpleNamespace(plan_scope="REAL", digest="1" * 64))
    monkeypatch.setattr(real_plan, "load_real_plan", lambda _path: artifacts)

    class FailIfCalledAdapter:
        def render_preview(self, *_args, **_kwargs):
            pytest.fail("LocalPreviewAdapter.render_preview must not execute for symlinked authorization")

    monkeypatch.setattr(local_preview, "LocalPreviewAdapter", FailIfCalledAdapter)

    args = SimpleNamespace(
        plan=str(tmp_path / "plan.json"),
        source=str(tmp_path / "source.mp4"),
        output_root=str(output_root),
        authorization=str(auth_symlink),
        ffprobe_executable="ffprobe",
        ffmpeg_executable="ffmpeg",
        attempt_id="attempt-1",
        run_id="run-1",
        receipt_path=None,
    )

    with pytest.raises(ValueError, match="symlink"):
        cli._preview_real(args)

    with pytest.raises(ValueError, match="symlink"):
        cli_admission._load_cli_preview_plan_authorization(args, cli._load_preview_authorization)


def _setup_preview_real_doubles(monkeypatch, tmp_path: Path, output_root: Path):
    from types import SimpleNamespace
    import vip_fvs.local_preview as local_preview
    import vip_fvs.real_plan as real_plan
    import vip_fvs.real_preview_qc as real_preview_qc
    import vip_fvs.real_preview_receipt as real_preview_receipt
    import vip_fvs.real_preview_verifier as real_preview_verifier

    artifacts = SimpleNamespace(plan=SimpleNamespace(plan_scope="REAL", digest="1" * 64))
    authorization = SimpleNamespace(output_root=output_root)
    preview_artifact = SimpleNamespace(output_path=output_root / "preview.mp4")
    verifier_record = {"status": "PASS", "attempt_id": "attempt-1"}
    qc_record = {"status": "PASS", "attempt_id": "attempt-1"}
    verification = SimpleNamespace(status="PASS", to_record=lambda: verifier_record)
    qc_report = SimpleNamespace(status="PASS", to_record=lambda: qc_record)
    receipt = SimpleNamespace(
        record={"scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW", "status": "SUCCEEDED"},
        record_digest="d" * 64,
    )

    class PreviewAdapterDouble:
        def render_preview(self, _artifacts, **_kwargs):
            return preview_artifact

    class TechnicalQCDouble:
        @staticmethod
        def evaluate(_result):
            return qc_report

    monkeypatch.setattr(real_plan, "load_real_plan", lambda _path: artifacts)
    monkeypatch.setattr(cli, "_load_preview_authorization", lambda _path, *, output_root: authorization)
    monkeypatch.setattr(local_preview, "LocalPreviewAdapter", PreviewAdapterDouble)
    monkeypatch.setattr(real_preview_verifier, "verify_preview", lambda *_a, **_k: verification)
    monkeypatch.setattr(real_preview_qc, "TechnicalQC", TechnicalQCDouble)
    monkeypatch.setattr(real_preview_receipt, "build_real_preview_receipt", lambda **_kwargs: receipt)
    monkeypatch.setattr(real_preview_receipt, "save_real_preview_receipt",
                        lambda _saved, path, *, authorized_output_root: path)
    args = SimpleNamespace(
        plan=str(tmp_path / "plan.json"),
        source=str(tmp_path / "source.mp4"),
        output_root=str(output_root),
        authorization=str(tmp_path / "authorization.json"),
        ffprobe_executable="ffprobe",
        ffmpeg_executable="ffmpeg",
        attempt_id="attempt-1",
        run_id="run-1",
        receipt_path=None,
    )
    return args, verifier_record, qc_record


@pytest.mark.parametrize("target_name", ["verifier.json", "technical-qc.json"])
def test_preview_real_evidence_writer_rejects_symlinks_non_regular_and_differing_files(
        monkeypatch, tmp_path: Path, target_name: str):
    # 1. Live symlink target must fail closed without mutating destination or leaving stray temp files.
    out_symlink = (tmp_path / "out-symlink").resolve()
    out_symlink.mkdir()
    outside_secret = tmp_path / "outside.json"
    outside_secret.write_text('{"preserved":true}\n', encoding="utf-8")
    (out_symlink / target_name).symlink_to(outside_secret)
    args, _, _ = _setup_preview_real_doubles(monkeypatch, tmp_path, out_symlink)
    with pytest.raises(ValueError, match="symlink"):
        cli._preview_real(args)
    assert outside_secret.read_text(encoding="utf-8") == '{"preserved":true}\n'
    assert not [p for p in out_symlink.iterdir() if p.name.startswith(".")]

    # 2. Dangling symlink target must fail closed and leave no stray temp files.
    out_dangling = (tmp_path / "out-dangling").resolve()
    out_dangling.mkdir()
    (out_dangling / target_name).symlink_to(tmp_path / "nonexistent-target.json")
    args, _, _ = _setup_preview_real_doubles(monkeypatch, tmp_path, out_dangling)
    with pytest.raises(ValueError, match="symlink"):
        cli._preview_real(args)
    assert not (tmp_path / "nonexistent-target.json").exists()
    assert not [p for p in out_dangling.iterdir() if p.name.startswith(".")]

    # 3. Non-regular target (directory) must fail closed and leave no stray temp files.
    out_dir = (tmp_path / "out-dir").resolve()
    out_dir.mkdir()
    (out_dir / target_name).mkdir()
    args, _, _ = _setup_preview_real_doubles(monkeypatch, tmp_path, out_dir)
    with pytest.raises(ValueError, match="regular file"):
        cli._preview_real(args)
    assert not [p for p in out_dir.iterdir() if p.name.startswith(".")]

    # 4. Pre-existing regular file with differing bytes must fail closed without clobbering bytes.
    out_diff = (tmp_path / "out-diff").resolve()
    out_diff.mkdir()
    (out_diff / target_name).write_text('{"status":"PRIOR_SEALED"}\n', encoding="utf-8")
    args, _, _ = _setup_preview_real_doubles(monkeypatch, tmp_path, out_diff)
    with pytest.raises(ValueError, match="differs"):
        cli._preview_real(args)
    assert (out_diff / target_name).read_text(encoding="utf-8") == '{"status":"PRIOR_SEALED"}\n'
    assert not [p for p in out_diff.iterdir() if p.name.startswith(".")]


def test_preview_real_evidence_writer_is_idempotent_on_identical_canonical_bytes(monkeypatch, tmp_path: Path):
    output_root = (tmp_path / "out-idempotent").resolve()
    output_root.mkdir()
    args, verifier_record, qc_record = _setup_preview_real_doubles(monkeypatch, tmp_path, output_root)

    first = cli._preview_real(args)
    assert first["status"] == "PASS"
    verifier_bytes = (output_root / "verifier.json").read_bytes()
    qc_bytes = (output_root / "technical-qc.json").read_bytes()
    assert verifier_bytes == cli._canonical_json_bytes(verifier_record) + b"\n"
    assert qc_bytes == cli._canonical_json_bytes(qc_record) + b"\n"

    # Re-running with identical canonical evidence succeeds idempotently and leaves no stray temp files.
    second = cli._preview_real(args)
    assert second["status"] == "PASS"
    assert (output_root / "verifier.json").read_bytes() == verifier_bytes
    assert (output_root / "technical-qc.json").read_bytes() == qc_bytes
    assert not [p for p in output_root.iterdir() if p.name.startswith(".")]


def test_write_sealed_evidence_json_handles_link_race_and_cleans_temp_file(monkeypatch, tmp_path: Path):
    payload = {"status": "PASS", "attempt_id": "attempt-race"}
    canonical = cli._canonical_json_bytes(payload) + b"\n"

    # Race with differing regular file
    diff_dir = tmp_path / "race-diff"
    diff_dir.mkdir()
    diff_target = diff_dir / "verifier.json"

    def race_diff(src, dst):
        Path(dst).write_bytes(b'{"status":"DIFFERENT"}\n')
        raise FileExistsError(dst)

    monkeypatch.setattr(os, "link", race_diff)
    with pytest.raises(ValueError, match="differs"):
        cli._write_sealed_evidence_json(diff_target, payload)
    assert diff_target.read_bytes() == b'{"status":"DIFFERENT"}\n'
    assert [p.name for p in diff_dir.iterdir()] == ["verifier.json"]

    # Race with symlink target
    sym_dir = tmp_path / "race-sym"
    sym_dir.mkdir()
    sym_target = sym_dir / "verifier.json"
    outside = tmp_path / "outside-race.json"
    outside.write_bytes(canonical)

    def race_symlink(src, dst):
        Path(dst).symlink_to(outside)
        raise FileExistsError(dst)

    monkeypatch.setattr(os, "link", race_symlink)
    with pytest.raises(ValueError, match="symlink"):
        cli._write_sealed_evidence_json(sym_target, payload)
    assert [p.name for p in sym_dir.iterdir()] == ["verifier.json"]

    # Race with identical regular file succeeds idempotently and cleans up temp file
    same_dir = tmp_path / "race-same"
    same_dir.mkdir()
    same_target = same_dir / "verifier.json"

    def race_identical(src, dst):
        Path(dst).write_bytes(canonical)
        raise FileExistsError(dst)

    monkeypatch.setattr(os, "link", race_identical)
    assert cli._write_sealed_evidence_json(same_target, payload) == same_target
    assert same_target.read_bytes() == canonical
    assert [p.name for p in same_dir.iterdir()] == ["verifier.json"]

