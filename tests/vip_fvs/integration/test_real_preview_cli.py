"""Public REAL preview CLI boundary tests (synthetic/injected only)."""
from __future__ import annotations

import hashlib
import json
import os
import stat
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from persistent_local_index.model_space import semantic_space_id

from gate3.fixturegen import build_mp4
from vip_fvs import (
    cli,
    corpus_admission,
    local_preview,
    real_plan,
    real_preview_qc,
    real_preview_receipt,
    real_preview_verifier,
)
from vip_fvs.corpus_admission import (
    AdmissionBinding,
    CorpusAdmissionError,
    check_synthetic_preflight,
)
from vip_fvs.corpus_separation import authorization_scope_digest
from vip_fvs.human_decision import create_human_decision, save_human_decision
from vip_fvs.local_preview import (
    LocalPreviewAdapter,
    PreviewAuthorization,
    PreviewRefusal,
    tool_configuration_digest,
)
from vip_fvs.local_semantic import checked_runtime
from vip_fvs.pilot_authorization import PilotAuthorization
from vip_fvs.real_plan import build_real_edit_plan, save_real_plan
from vip_fvs.real_preview_receipt import seal_preview_evidence_file
from vip_fvs.real_source_service import RealSourceRequest, prepare_real_source
from vip_fvs.retrieval_adapter import fake_semantic_space


def _make_failing_preview_adapter(message: str = "tool must not run") -> LocalPreviewAdapter:
    return LocalPreviewAdapter(runner=lambda *_a, **_k: pytest.fail(message))


def _make_recording_preview_adapter(preview_artifact, calls: list | None = None):
    """Build a LocalPreviewAdapter double class that records render_preview calls."""

    class _RecordingPreviewAdapter:
        def render_preview(self, rendered_artifacts, **kwargs):
            if calls is not None:
                calls.append((rendered_artifacts, kwargs))
            return preview_artifact

    return _RecordingPreviewAdapter


def _make_ephemeral_preview_authorization(
    *,
    source_revision_id: str,
    source_sha256: str,
    digest: str = "e" * 64,
    output_root: Path | None = None,
) -> SimpleNamespace:
    fields = {
        "source_revision_id": source_revision_id,
        "source_sha256": source_sha256,
        "record_digest": digest,
        "compute_digest": lambda: digest,
    }
    if output_root is not None:
        fields["output_root"] = output_root
    return SimpleNamespace(**fields)


def _make_preview_authorization(output_root: Path, **overrides) -> PreviewAuthorization:
    params = {
        "authorization_id": "cli-auth",
        "policy_identity": "policy",
        "scope": "NON_PRODUCTION_PREVIEW",
        "plan_digest": "a" * 64,
        "source_revision_id": "rev-1",
        "source_sha256": "b" * 64,
        "placement_digest": "c" * 64,
        "mapping_digest": "d" * 64,
        "output_root": output_root,
        "ffprobe_tool_digest": "e" * 64,
        "ffmpeg_tool_digest": "f" * 64,
        "tool_config_digest": "0" * 64,
    }
    params.update(overrides)
    return PreviewAuthorization.create(**params)


def _write_authorization_json(
    path: Path,
    auth: PreviewAuthorization,
    output_root: Path,
    *,
    exclude: tuple[str, ...] = (),
) -> Path:
    record = {**auth.__dict__, "output_root": str(output_root)}
    for key in exclude:
        record.pop(key, None)
    path.write_text(
        json.dumps(record, default=str, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    return path


def _make_preview_cli_args(
    tmp_path: Path,
    *,
    output_root: Path,
    authorization: Path | str | None = None,
    source: Path | str | None = None,
    plan: Path | str | None = None,
    receipt_path: Path | str | None = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        plan=str(plan or (tmp_path / "plan.json")),
        source=str(source or (tmp_path / "source.mp4")),
        output_root=str(output_root),
        authorization=str(authorization or (tmp_path / "authorization.json")),
        ffprobe_executable="ffprobe",
        ffmpeg_executable="ffmpeg",
        attempt_id="attempt-1",
        run_id="run-1",
        receipt_path=receipt_path,
    )


def _preview_real_cli_argv(
    *,
    plan: Path | str,
    authorization: Path | str,
    source: Path | str,
    output_root: Path | str,
    ffprobe: Path | str = "ffprobe",
    ffmpeg: Path | str = "ffmpeg",
    run_id: str = "run-1",
    attempt_id: str = "attempt-1",
    auth_flag: str = "--authorization",
) -> list[str]:
    return [
        "preview-real",
        "--plan", str(plan),
        auth_flag, str(authorization),
        "--source", str(source),
        "--output-root", str(output_root),
        "--ffprobe-executable", str(ffprobe),
        "--ffmpeg-executable", str(ffmpeg),
        "--run-id", run_id,
        "--attempt-id", attempt_id,
    ]


def _stub_preview_pipeline(
    monkeypatch,
    *,
    artifacts,
    preview_artifact,
    verifier_record: dict | None = None,
    qc_record: dict | None = None,
    render_calls: list | None = None,
) -> None:
    v_record = verifier_record or {"status": "PASS"}
    q_record = qc_record or {"status": "PASS"}
    verification = SimpleNamespace(status=v_record["status"], to_record=lambda: v_record)
    qc_report = SimpleNamespace(status=q_record["status"], to_record=lambda: q_record)

    def evaluate_qc(result):
        assert result is verification
        return qc_report

    monkeypatch.setattr(real_plan, "load_real_plan", lambda _path: artifacts)
    monkeypatch.setattr(
        local_preview,
        "LocalPreviewAdapter",
        _make_recording_preview_adapter(preview_artifact, calls=render_calls),
    )
    monkeypatch.setattr(real_preview_verifier, "verify_preview", lambda *_a, **_k: verification)
    monkeypatch.setattr(real_preview_qc, "TechnicalQC", SimpleNamespace(evaluate=staticmethod(evaluate_qc)))


def _synthetic_preview_preflight(
    monkeypatch,
    tmp_path: Path,
    *,
    authorization: dict | None = None,
    revision_id: str = "synthetic-revision",
    source_path: str = "candidate.json",
    output_root: Path | None = None,
    plan_digest: str = "c" * 64,
    preview_authorization_digest: str = "e" * 64,
):
    """Build sealed plumbing context without asserting a P1 trust decision."""
    monkeypatch.setattr(corpus_admission.cs, "validate_attestation", lambda _value: None)
    p1_authorization = authorization or {"authorization_id": "synthetic-test-authorization"}
    binding = AdmissionBinding(revision_id, "a" * 64, p1_authorization, source_path)
    attestation = {
        "attestation_digest": "b" * 64,
        "authenticity_status": "SYNTHETIC_TRUST_DOUBLE_ONLY",
        "candidate_revision_id": binding.revision_id,
        "candidate_source_sha256": binding.source_sha256,
        "candidate_authorization_digest": authorization_scope_digest(p1_authorization),
        "byte_disjoint_status": "VERIFIED_DISJOINT_SYNTHETIC",
        "declared_relations_status": "VERIFIED_DISJOINT_SYNTHETIC",
    }
    resolved_output_root = output_root or (tmp_path / "preview-output")
    context = check_synthetic_preflight(
        [attestation],
        bindings=[binding],
        operation="local_preview.render_preview",
        output_root=resolved_output_root,
        plan_digest=plan_digest,
        preview_authorization_digest=preview_authorization_digest,
    )
    return context, binding, plan_digest, resolved_output_root, preview_authorization_digest


def _synthetic_preview_request(
    adapter,
    *,
    context,
    binding,
    plan_digest,
    output_root,
    preview_authorization_digest="e" * 64,
    authorization=None,
):
    artifacts = SimpleNamespace(plan=SimpleNamespace(digest=plan_digest))
    source_revision_id = "synthetic-revision" if binding is None else binding.revision_id
    source_sha256 = "a" * 64 if binding is None else binding.source_sha256
    preview_authorization = authorization or _make_ephemeral_preview_authorization(
        source_revision_id=source_revision_id,
        source_sha256=source_sha256,
        digest=preview_authorization_digest,
    )
    return adapter.render_preview(
        artifacts,
        authorization=preview_authorization,
        source_path=output_root.parent / "must-not-read.mp4",
        output_root=output_root,
        ffprobe_executable=output_root.parent / "must-not-probe",
        ffmpeg_executable=output_root.parent / "must-not-render",
        synthetic_opt_in=True,
        synthetic_preflight=context,
        synthetic_binding=binding,
    )


def _mutate_preflight_mismatch(mismatch: str, tmp_path: Path, context, binding, plan_digest, output_root):
    mutations = {
        "plan": (context, binding, "e" * 64, output_root),
        "output": (context, binding, plan_digest, tmp_path / "different-output"),
        "binding": (
            context,
            AdmissionBinding("other-revision", "f" * 64, binding.authorization, "candidate.json"),
            plan_digest,
            output_root,
        ),
        "forged-context": (replace(context, _seal=None), binding, plan_digest, output_root),
    }
    return mutations[mismatch]


def _make_pilot_authorization(
    source: Path,
    source_sha: str,
    runtime,
    *,
    model_root: Path,
    runtime_root: Path,
    index_root: Path,
    output_root: Path,
) -> PilotAuthorization:
    resolved = {
        "source_path": source.resolve(),
        "model_root": model_root.resolve(),
        "runtime_root": runtime_root.resolve(),
        "index_root": index_root.resolve(),
        "output_root": output_root.resolve(),
    }
    auth_body = {
        **{key: str(path) for key, path in resolved.items()},
        "source_sha256": source_sha,
        "purpose": "generated-preview-chain-test-only",
        "model_revision": runtime.semantic_space.frozen_revision,
        "weights_sha256": runtime.semantic_space.weights_sha256,
        "allowed_stages": ["decode", "embed", "index", "probe", "retrieve", "refine"],
        "authorization_id": "prepare-auth-v3",
        "source_revision_id": "generated-rev",
        "query_digest": hashlib.sha256(
            json.dumps("target", sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
        "model_identity": runtime.semantic_space.model_identity,
        "semantic_space_id": semantic_space_id(runtime.semantic_space),
        "index_digest": hashlib.sha256(
            json.dumps(str(resolved["index_root"]), sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
        "local_only": True,
        "expires_at": "2099-01-01T00:00:00+00:00",
        "revoked": False,
        "selected_stream_index": 0,
        "policy_digest": "1" * 64,
        "scope_digest": "2" * 64,
    }
    record_digest = hashlib.sha256(
        json.dumps(auth_body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    return PilotAuthorization(
        **{
            **auth_body,
            **resolved,
            "allowed_stages": tuple(auth_body["allowed_stages"]),
            "record_digest": record_digest,
        }
    )


def _prepare_generated_source(monkeypatch, tmp_path: Path, source: Path, source_sha: str, output_root: Path):
    run_dir, index_root, model_root = tmp_path / "run", tmp_path / "index", tmp_path / "model"
    runtime = checked_runtime(
        image_embedder=lambda paths: np.ones((len(paths), 768), dtype=np.float32),
        text_embedder=lambda texts: np.ones((len(texts), 768), dtype=np.float32),
        semantic_space=fake_semantic_space(),
        fake=False,
        runtime_identity="generated-chain-runtime",
    )
    probe_payload = {
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/25"}],
        "frames": [{"stream_index": 0, "best_effort_timestamp": str(v)} for v in (0, 13, 25, 38)],
    }
    monkeypatch.setattr(
        "vip_fvs.real_source_service.retrieve_local_semantic",
        lambda measured, *_a, **_k: SimpleNamespace(
            space_id=semantic_space_id(runtime.semantic_space),
            generation_id="generated-generation",
            hits=(
                SimpleNamespace(
                    source_sha256=source_sha,
                    source_path=str(measured.source_path),
                    rank=1,
                    score=0.9,
                    pts=0,
                    stream_index=0,
                    timebase_num=1,
                    timebase_den=25,
                ),
            ),
        ),
    )
    auth = _make_pilot_authorization(
        source,
        source_sha,
        runtime,
        model_root=model_root,
        runtime_root=tmp_path / "runtime",
        index_root=index_root,
        output_root=output_root,
    )
    return prepare_real_source(
        RealSourceRequest(
            source_path=source,
            query="target",
            authorization=auth,
            runtime=runtime,
            index_root=index_root,
            output_root=output_root,
            run_dir=run_dir,
            source_revision_id="generated-rev",
            attempt_id="generated-attempt",
            selected_stream_index=0,
            probe_runner=lambda _argv, **_kw: SimpleNamespace(
                returncode=0, stdout=json.dumps(probe_payload).encode(), stderr=b"",
            ),
            model_root=model_root,
            source_snapshot_root=tmp_path / "snapshot-store",
            max_source_bytes=1_000_000,
            max_store_bytes=2_000_000,
        )
    )


def _make_preview_artifact(preview_path: Path) -> SimpleNamespace:
    preview_path.write_bytes(b"preview-bytes")
    return SimpleNamespace(
        source_revision_id="rev-1",
        source_sha256_before="b" * 64,
        source_sha256_after="b" * 64,
        source_byte_count_before=10,
        source_byte_count_after=10,
        selected_stream_index=0,
        source_timebase_num=1,
        source_timebase_den=1000,
        output_path=preview_path,
        output_sha256=hashlib.sha256(b"preview-bytes").hexdigest(),
        output_bytes=13,
        source_start_pts=0,
        source_end_pts=1000,
        ffprobe_tool={"sha256": "e" * 64},
        ffmpeg_tool={"sha256": "f" * 64},
        ffprobe_argv=("ffprobe",),
        ffmpeg_argv=("ffmpeg",),
    )


def _write_fake_preview_tools(tmp_path: Path):
    ffprobe = tmp_path / "ffprobe.py"
    ffprobe.write_text(
        "#!/usr/bin/env python3\n"
        "import json\n"
        "print(json.dumps({'streams':[{'index':0,'codec_type':'video','time_base':'1/25','duration_ts':13}], 'format':{}}))\n",
        encoding="utf-8",
    )
    ffmpeg = tmp_path / "ffmpeg.py"
    ffmpeg.write_text(
        "#!/usr/bin/env python3\n"
        "from pathlib import Path\n"
        "import sys\n"
        "Path(sys.argv[-1]).write_bytes(b'generated-preview')\n",
        encoding="utf-8",
    )
    ffprobe.chmod(ffprobe.stat().st_mode | stat.S_IXUSR)
    ffmpeg.chmod(ffmpeg.stat().st_mode | stat.S_IXUSR)
    probe_id = {"sha256": hashlib.sha256(ffprobe.read_bytes()).hexdigest()}
    ffmpeg_id = {"sha256": hashlib.sha256(ffmpeg.read_bytes()).hexdigest()}
    return ffprobe, ffmpeg, probe_id, ffmpeg_id


def _assert_seal_rejects(
    record: dict,
    target: Path,
    match: str,
    *,
    authorized_output_root: Path | None = None,
    exc_type: type[Exception] = ValueError,
) -> None:
    kwargs = {} if authorized_output_root is None else {"authorized_output_root": authorized_output_root}
    with pytest.raises(exc_type, match=match):
        seal_preview_evidence_file(record, target, **kwargs)


def _raise_simulated_link_error(_src, _dst):
    raise OSError("simulated link error")


def _dir_entry_names(directory: Path) -> list[str]:
    return [entry.name for entry in directory.iterdir()]


def test_synthetic_preview_preflight_validates_then_refuses_before_any_effect(monkeypatch, tmp_path: Path):
    context, binding, plan_digest, output_root, _ = _synthetic_preview_preflight(monkeypatch, tmp_path)
    calls = []
    adapter = LocalPreviewAdapter(runner=lambda *a, **k: calls.append((a, k)))

    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION_SYNTHETIC_PREFLIGHT_ONLY"):
        _synthetic_preview_request(
            adapter, context=context, binding=binding, plan_digest=plan_digest, output_root=output_root,
        )

    assert calls == []
    assert not output_root.exists()


@pytest.mark.parametrize("missing", ["context", "binding"])
def test_synthetic_preview_opt_in_requires_both_ephemeral_inputs(monkeypatch, tmp_path: Path, missing):
    context, binding, plan_digest, output_root, _ = _synthetic_preview_preflight(monkeypatch, tmp_path)
    if missing == "context":
        context = None
    else:
        binding = None
    adapter = _make_failing_preview_adapter()

    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION"):
        _synthetic_preview_request(
            adapter, context=context, binding=binding, plan_digest=plan_digest, output_root=output_root,
        )

    assert not output_root.exists()


def test_synthetic_preview_preflight_rejects_mismatched_preview_authorization_before_effect(
    monkeypatch, tmp_path: Path,
):
    context, binding, plan_digest, output_root, preview_authorization_digest = _synthetic_preview_preflight(
        monkeypatch, tmp_path,
    )
    wrong_authorization = _make_ephemeral_preview_authorization(
        source_revision_id="other-revision",
        source_sha256="d" * 64,
        digest=preview_authorization_digest,
    )
    adapter = _make_failing_preview_adapter()

    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION"):
        _synthetic_preview_request(
            adapter,
            context=context,
            binding=binding,
            plan_digest=plan_digest,
            output_root=output_root,
            authorization=wrong_authorization,
        )

    assert not output_root.exists()


def test_synthetic_preview_preflight_rejects_changed_preview_authorization_digest(monkeypatch, tmp_path: Path):
    context, binding, plan_digest, output_root, _ = _synthetic_preview_preflight(monkeypatch, tmp_path)
    changed_authorization = _make_ephemeral_preview_authorization(
        source_revision_id=binding.revision_id,
        source_sha256=binding.source_sha256,
        digest="f" * 64,
    )
    adapter = _make_failing_preview_adapter()

    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION"):
        _synthetic_preview_request(
            adapter,
            context=context,
            binding=binding,
            plan_digest=plan_digest,
            output_root=output_root,
            authorization=changed_authorization,
        )

    assert not output_root.exists()


@pytest.mark.parametrize("mismatch", ["plan", "output", "binding", "forged-context"])
def test_synthetic_preview_preflight_rejects_stale_or_forged_binding_before_effect(
    monkeypatch, tmp_path: Path, mismatch,
):
    context, binding, plan_digest, output_root, _ = _synthetic_preview_preflight(monkeypatch, tmp_path)
    context, binding, plan_digest, output_root = _mutate_preflight_mismatch(
        mismatch, tmp_path, context, binding, plan_digest, output_root,
    )
    adapter = _make_failing_preview_adapter()

    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION"):
        _synthetic_preview_request(
            adapter, context=context, binding=binding, plan_digest=plan_digest, output_root=output_root,
        )

    assert not (tmp_path / "preview-output").exists()
    assert not (tmp_path / "different-output").exists()


def test_preflight_data_cannot_be_silently_ignored_without_opt_in(monkeypatch, tmp_path: Path):
    context, binding, _plan_digest, output_root, _ = _synthetic_preview_preflight(monkeypatch, tmp_path)
    adapter = _make_failing_preview_adapter()

    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION"):
        adapter.render_preview(
            None,
            authorization=None,
            source_path=tmp_path / "source.mp4",
            output_root=output_root,
            ffprobe_executable=tmp_path / "ffprobe",
            ffmpeg_executable=tmp_path / "ffmpeg",
            synthetic_preflight=context,
            synthetic_binding=binding,
        )

    assert not output_root.exists()


def test_legacy_preview_adapter_opt_out_keeps_missing_authorization_refusal(tmp_path: Path):
    output_root = tmp_path / "legacy-output"
    adapter = _make_failing_preview_adapter()

    with pytest.raises(PreviewRefusal, match="MISSING_AUTHORIZATION"):
        adapter.render_preview(
            None,
            authorization=None,
            source_path=tmp_path / "source.mp4",
            output_root=output_root,
            ffprobe_executable=tmp_path / "ffprobe",
            ffmpeg_executable=tmp_path / "ffmpeg",
        )

    assert not output_root.exists()


def test_preview_real_dispatches_to_sealed_preview_chain(monkeypatch, tmp_path: Path, capsys):
    seen = {}

    def fake_preview(args):
        seen.update(vars(args))
        return {
            "scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW",
            "status": "PASS",
            "receipt_path": str(tmp_path / "preview-receipt.json"),
        }

    monkeypatch.setattr(cli, "_preview_real", fake_preview)
    argv = _preview_real_cli_argv(
        plan="plan.json", authorization="auth.json", source="source.mp4", output_root=tmp_path,
    )
    assert cli.main(argv) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["scope"] == "LOCAL_REAL_NON_PRODUCTION_PREVIEW"
    assert seen["plan"] == "plan.json"
    assert seen["authorization"] == "auth.json"


def test_preview_real_is_not_synthetic_run(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(cli, "_preview_real", lambda _args: {"status": "PASS"})
    monkeypatch.setattr(
        "vip_fvs.coordinator.run_vertical_slice",
        lambda *_a, **_k: pytest.fail("synthetic path"),
    )
    argv = _preview_real_cli_argv(
        plan="p", authorization="a", source="s", output_root=tmp_path,
        ffprobe="probe", run_id="r", attempt_id="a1",
    )
    assert cli.main(argv) == 0


def test_preview_real_implementation_uses_distinct_receipt_without_synthetic_opt_in(
    monkeypatch, tmp_path: Path,
):
    output_root = tmp_path / "real-output"
    output_root.mkdir()
    artifacts = SimpleNamespace(plan=SimpleNamespace(plan_scope="REAL", digest="plan-digest"))
    authorization = SimpleNamespace(output_root=output_root)
    preview_artifact = SimpleNamespace(output_path=tmp_path / "preview.mp4")
    receipt = SimpleNamespace(
        record={"scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW", "status": "SUCCEEDED"},
        record_digest="d" * 64,
    )
    calls = {"render": [], "receipt": [], "saved": []}
    _stub_preview_pipeline(
        monkeypatch,
        artifacts=artifacts,
        preview_artifact=preview_artifact,
        render_calls=calls["render"],
    )
    monkeypatch.setattr(cli, "_load_preview_authorization", lambda _path, *, output_root: authorization)
    monkeypatch.setattr(
        real_preview_receipt,
        "build_real_preview_receipt",
        lambda **kwargs: calls["receipt"].append(kwargs) or receipt,
    )
    monkeypatch.setattr(
        real_preview_receipt,
        "save_real_preview_receipt",
        lambda saved, path, *, authorized_output_root: (
            calls["saved"].append((saved, path, authorized_output_root)) or path
        ),
    )

    result = cli._preview_real(_make_preview_cli_args(tmp_path, output_root=output_root))

    assert result["scope"] == "LOCAL_REAL_NON_PRODUCTION_PREVIEW"
    assert result["status"] == "PASS"
    assert result["receipt_path"] == str(output_root / "preview-receipt.json")
    assert len(calls["receipt"]) == 1
    assert calls["saved"][0][0] is receipt
    assert calls["saved"][0][2] == output_root
    assert len(calls["render"]) == 1
    render_kwargs = calls["render"][0][1]
    assert not {"synthetic_opt_in", "synthetic_preflight", "synthetic_binding"} & render_kwargs.keys()


def test_preview_real_rejects_missing_or_mismatched_synthetic_bindings_before_render(
    monkeypatch, tmp_path: Path,
):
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
    context, binding, _plan_digest, _out, auth_digest = _synthetic_preview_preflight(
        monkeypatch,
        tmp_path,
        authorization=authorization_record,
        revision_id="revision-1",
        source_path=str(source.resolve()),
        output_root=output_root,
        plan_digest=artifacts.plan.digest,
    )
    authorization = _make_ephemeral_preview_authorization(
        source_revision_id="revision-1",
        source_sha256="a" * 64,
        digest=auth_digest,
        output_root=output_root,
    )
    monkeypatch.setattr(real_plan, "load_real_plan", lambda _path: artifacts)
    monkeypatch.setattr(cli, "_load_preview_authorization", lambda _path, *, output_root: authorization)
    monkeypatch.setattr(
        local_preview,
        "LocalPreviewAdapter",
        lambda: _make_failing_preview_adapter("preview tools must not run for synthetic preflight"),
    )
    args = _make_preview_cli_args(tmp_path, output_root=output_root, source=source)

    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION_DECLARATION_INVALID"):
        cli._preview_real(args, synthetic_preflight=context, admission_bindings=None)
    mismatched = AdmissionBinding("other-revision", "f" * 64, authorization_record, str(source.resolve()))
    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION_DECLARATION_INVALID"):
        cli._preview_real(args, synthetic_preflight=context, admission_bindings=[mismatched])
    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION_SYNTHETIC_PREFLIGHT_ONLY"):
        cli._preview_real(args, synthetic_preflight=context, admission_bindings=[binding])
    assert _dir_entry_names(output_root) == []


def test_public_preview_real_executes_full_generated_fixture_chain(monkeypatch, tmp_path: Path, capsys):
    return test_generated_prepare_to_preview_chain_has_no_authority_monkeypatch(monkeypatch, tmp_path, capsys)


def test_generated_prepare_to_preview_chain_has_no_authority_monkeypatch(monkeypatch, tmp_path: Path, capsys):
    """Exercise the approved prepare -> ACCEPT -> REAL plan -> preview chain."""
    source = tmp_path / "generated-valid.mp4"
    source.write_bytes(build_mp4(media_timescale=25, sample_deltas=(13, 12, 13, 12)))
    source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
    output_root = tmp_path / "out"
    result = _prepare_generated_source(monkeypatch, tmp_path, source, source_sha, output_root)
    bundle_path = output_root / "review-bundle.json"
    assert bundle_path == result.bundle_path
    decision = create_human_decision(
        bundle=result.bundle,
        decision_id="generated-decision",
        principal_kind="human",
        principal_ref="human:test",
        decision_class="ACCEPT",
        rationale="Measured generated fixture.",
        target_plan_revision=1,
    )
    decision_path = tmp_path / "decision.json"
    save_human_decision(decision, decision_path)
    artifacts = build_real_edit_plan(result.bundle, decision, plan_id="generated-plan", plan_revision=1)
    plan_path = tmp_path / "plan.json"
    save_real_plan(artifacts, plan_path)

    ffprobe, ffmpeg, probe_id, ffmpeg_id = _write_fake_preview_tools(tmp_path)
    preview_auth = _make_preview_authorization(
        output_root,
        authorization_id="preview-generated",
        policy_identity="preview-policy",
        plan_digest=artifacts.plan_digest,
        source_revision_id="generated-rev",
        source_sha256=source_sha,
        placement_digest=artifacts.placement_digest,
        mapping_digest=artifacts.mapping_digest,
        ffprobe_tool_digest=probe_id["sha256"],
        ffmpeg_tool_digest=ffmpeg_id["sha256"],
        tool_config_digest=tool_configuration_digest(probe_id, ffmpeg_id),
        review_bundle_record_digest=result.bundle.record_digest,
        review_bundle_dependency_digest=result.bundle.dependency_digest,
        human_decision_digest=decision.record_digest,
        review_bundle_ref=str(bundle_path),
        decision_ref=str(decision_path),
    )
    auth_path = _write_authorization_json(tmp_path / "preview-auth.json", preview_auth, output_root)
    argv = _preview_real_cli_argv(
        plan=plan_path,
        authorization=auth_path,
        source=source,
        output_root=output_root,
        ffprobe=ffprobe,
        ffmpeg=ffmpeg,
        run_id="generated-run",
        attempt_id="generated-preview-attempt",
        auth_flag="--preview-authorization",
    )
    assert cli.main(argv) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "PASS"


def test_seal_preview_evidence_file_atomic_canonical_and_fail_closed(monkeypatch, tmp_path: Path):
    output_root = tmp_path / "out"
    output_root.mkdir()
    target = output_root / "verifier.json"
    record = {"b": 2, "a": 1, "status": "PASS"}

    sealed = seal_preview_evidence_file(record, target, authorized_output_root=output_root)
    assert sealed == target
    expected_bytes = (
        json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n"
    ).encode("utf-8")
    assert target.read_bytes() == expected_bytes
    assert _dir_entry_names(output_root) == ["verifier.json"]

    # Idempotent when identical sealed content already exists.
    assert seal_preview_evidence_file(record, target, authorized_output_root=output_root) == target

    # Differing existing sealed evidence is rejected without overwriting.
    _assert_seal_rejects(
        {"a": 1, "b": 999}, target, "sealed preview evidence differs", authorized_output_root=output_root,
    )
    assert target.read_bytes() == expected_bytes
    assert _dir_entry_names(output_root) == ["verifier.json"]

    # Symlink target is rejected without overwriting the symlink destination.
    victim = tmp_path / "victim.json"
    victim.write_text("do-not-overwrite\n", encoding="utf-8")
    sym_target = output_root / "technical-qc.json"
    sym_target.symlink_to(victim)
    _assert_seal_rejects(record, sym_target, "symlink", authorized_output_root=output_root)
    assert victim.read_text(encoding="utf-8") == "do-not-overwrite\n"

    # Symlink parent directory is rejected.
    sym_dir = tmp_path / "link-out"
    sym_dir.symlink_to(output_root)
    _assert_seal_rejects(record, sym_dir / "nested.json", "symlink")

    # Non-regular target (directory) is rejected.
    dir_target = output_root / "not-a-file.json"
    dir_target.mkdir()
    _assert_seal_rejects(record, dir_target, "regular file", authorized_output_root=output_root)

    # Target outside authorized_output_root is rejected.
    _assert_seal_rejects(
        record, tmp_path / "escape.json", "outside authorized output root", authorized_output_root=output_root,
    )

    # Temp file is cleaned up if os.link fails unexpectedly.
    fail_target = output_root / "link-fail.json"
    monkeypatch.setattr(os, "link", _raise_simulated_link_error)
    _assert_seal_rejects(
        record, fail_target, "simulated link error", authorized_output_root=output_root, exc_type=OSError,
    )
    assert not [name for name in _dir_entry_names(output_root) if name.startswith(".link-fail.json.")]


def test_preview_real_rejects_stripped_symlink_auth_and_existing_differing_evidence(monkeypatch, tmp_path: Path):
    output_root = (tmp_path / "out").resolve()
    output_root.mkdir()
    artifacts = SimpleNamespace(plan=SimpleNamespace(plan_scope="REAL", digest="a" * 64))
    monkeypatch.setattr(real_plan, "load_real_plan", lambda _path: artifacts)

    auth = _make_preview_authorization(output_root)
    valid_auth_path = _write_authorization_json(tmp_path / "valid-auth.json", auth, output_root)
    stripped_auth_path = _write_authorization_json(
        tmp_path / "stripped-auth.json", auth, output_root, exclude=("record_digest",),
    )

    # Stripped authorization JSON (no record_digest) is rejected before render.
    args_stripped = _make_preview_cli_args(tmp_path, output_root=output_root, authorization=stripped_auth_path)
    with pytest.raises(ValueError, match="record_digest"):
        cli._preview_real(args_stripped)

    # Symlinked authorization JSON is rejected because _preview_real does not resolve it early.
    symlink_auth_path = tmp_path / "symlink-auth.json"
    symlink_auth_path.symlink_to(valid_auth_path)
    args_symlink = _make_preview_cli_args(tmp_path, output_root=output_root, authorization=symlink_auth_path)
    with pytest.raises(ValueError, match="symlink"):
        cli._preview_real(args_symlink)

    # Differing existing verifier.json is rejected before save_real_preview_receipt runs.
    existing_verifier = output_root / "verifier.json"
    existing_verifier.write_text('{"status":"PRIOR"}\n', encoding="utf-8")
    receipt_saved = []
    _stub_preview_pipeline(
        monkeypatch,
        artifacts=artifacts,
        preview_artifact=SimpleNamespace(output_path=output_root / "preview.mp4"),
    )
    monkeypatch.setattr(real_preview_receipt, "save_real_preview_receipt", lambda *a, **k: receipt_saved.append((a, k)))

    args_valid = _make_preview_cli_args(tmp_path, output_root=output_root, authorization=valid_auth_path)
    with pytest.raises(ValueError, match="sealed preview evidence differs"):
        cli._preview_real(args_valid)
    assert existing_verifier.read_text(encoding="utf-8") == '{"status":"PRIOR"}\n'
    assert receipt_saved == []


def test_preview_cli_maps_blocked_receipt_status_without_coercing_to_fail(
    monkeypatch, tmp_path: Path, capsys,
):
    assert cli._cli_preview_status("SUCCEEDED") == "PASS"
    assert cli._cli_preview_status("BLOCKED") == "BLOCKED"
    assert cli._cli_preview_status("FAILED") == "FAIL"
    assert cli._cli_preview_status("REFUSED") == "FAIL"

    output_root = tmp_path / "out"
    output_root.mkdir()
    digest = "a" * 64
    artifacts = SimpleNamespace(
        plan=SimpleNamespace(plan_scope="REAL", digest=digest),
        plan_digest=digest,
        placement_digest=digest,
        mapping_digest=digest,
    )
    auth = _make_preview_authorization(
        output_root,
        plan_digest=digest,
        review_bundle_record_digest=digest,
        review_bundle_dependency_digest=digest,
        human_decision_digest=digest,
    )
    auth_path = _write_authorization_json(tmp_path / "auth.json", auth, output_root)

    preview_artifact = _make_preview_artifact(output_root / "preview.mp4")
    _stub_preview_pipeline(
        monkeypatch,
        artifacts=artifacts,
        preview_artifact=preview_artifact,
        verifier_record={"status": "PASS", "attempt_id": "attempt-1"},
        qc_record={"status": "BLOCKED", "attempt_id": "attempt-1"},
    )

    rc = cli.main(
        _preview_real_cli_argv(
            plan=tmp_path / "plan.json",
            authorization=auth_path,
            source=tmp_path / "source.mp4",
            output_root=output_root,
        )
    )
    summary = json.loads(capsys.readouterr().out)
    assert rc == 1
    assert summary["status"] == "BLOCKED"
    assert summary["verifier_status"] == "PASS"
    assert summary["technical_qc_status"] == "BLOCKED"
    sealed_receipt = real_preview_receipt.load_real_preview_receipt(
        summary["receipt_path"], authorized_output_root=output_root,
    )
    assert sealed_receipt.record["status"] == "BLOCKED"
    assert sealed_receipt.record["technical_qc"]["status"] == "BLOCKED"
