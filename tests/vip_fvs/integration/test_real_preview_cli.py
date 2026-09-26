"""Public REAL preview CLI boundary tests (synthetic/injected only)."""
from __future__ import annotations

import json
import inspect
from pathlib import Path
import hashlib
import os
import stat
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from gate0.canonical_json import canonical_bytes
import pytest

from vip_fvs import cli
from persistent_local_index.model_space import semantic_space_id


def _write_prepare_artifact(tmp_path: Path, *, source: Path, runtime, query: str = "target") -> tuple[Path, dict[str, object]]:
    """Create one synthetic, fully digest-bound prepare artifact."""
    model_root = tmp_path / "model"
    index_root = tmp_path / "index"
    output_root = tmp_path / "out"
    space = runtime.semantic_space
    source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
    query_digest = hashlib.sha256(json.dumps(query, separators=(",", ":")).encode()).hexdigest()
    payload: dict[str, object] = {
        "source_path": str(source), "source_sha256": source_sha,
        "purpose": "REAL_SOURCE_FVS_PREPARE_ACCEPTANCE", "model_root": str(model_root),
        "model_revision": space.frozen_revision, "weights_sha256": space.weights_sha256,
        "runtime_root": str(tmp_path / "runtime"), "index_root": str(index_root),
        "output_root": str(output_root),
        "allowed_stages": ["decode", "embed", "index", "probe", "retrieve", "refine"],
        "authorization_id": "cli-prepare-auth", "source_revision_id": "rev-cli",
        "query_digest": query_digest, "semantic_space_id": semantic_space_id(space),
        "model_identity": space.model_identity,
        "index_digest": hashlib.sha256(json.dumps(str(index_root), separators=(",", ":")).encode()).hexdigest(),
        "local_only": True, "expires_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
        "revoked": False, "selected_stream_index": 0,
    }
    policy = {"allowed_stages": payload["allowed_stages"], "authorization_id": payload["authorization_id"],
              "excluded_operations": ["human_decision", "real_plan", "preview", "render", "export", "production", "gate_promotion", "sibling_directory_traversal"],
              "local_only": True, "model_download_allowed": False, "provider_network_allowed": False,
              "purpose": payload["purpose"], "revoked": False, "terminal_state": "AWAITING_EDITORIAL_DECISION"}
    scope = {"device": "cpu", "index_root": str(index_root), "model_identity": space.model_identity,
             "model_revision": space.frozen_revision, "output_root": str(output_root),
             "query_digest": query_digest, "run_dir": str(tmp_path / "run"), "selected_stream_index": 0,
             "semantic_space_id": semantic_space_id(space), "source_revision_id": "rev-cli",
             "source_sha256": source_sha, "weights_sha256": space.weights_sha256}
    payload["policy_digest"] = hashlib.sha256(canonical_bytes(policy)).hexdigest()
    payload["scope_digest"] = hashlib.sha256(canonical_bytes(scope)).hexdigest()
    payload["record_digest"] = hashlib.sha256(canonical_bytes(payload)).hexdigest()
    path = tmp_path / "prepare-authorization.json"
    path.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")
    return path, payload


def _cli_runtime():
    import numpy as np
    from vip_fvs.local_semantic import checked_runtime
    from vip_fvs.retrieval_adapter import fake_semantic_space
    return checked_runtime(image_embedder=lambda paths: np.ones((len(paths), 768), dtype=np.float32),
                           text_embedder=lambda texts: np.ones((len(texts), 768), dtype=np.float32),
                           semantic_space=fake_semantic_space(), fake=False,
                           runtime_identity="cli-test-runtime")


@pytest.mark.parametrize("payload", [{}, {"record_digest": "not-a-digest"}, {"purpose": "tampered"}])
def test_prepare_real_rejects_invalid_artifact_before_runtime_or_source_access(monkeypatch, tmp_path: Path, payload):
    auth_path = tmp_path / "authorization.json"
    auth_path.write_text(json.dumps(payload), encoding="utf-8")
    calls: list[str] = []
    monkeypatch.setattr(cli, "_real_runtime", lambda args: calls.append("runtime"))
    monkeypatch.setattr(cli, "prepare_real_source", lambda request: calls.append("prepare"))
    with pytest.raises(SystemExit, match="PREPARE_AUTHORIZATION_INVALID"):
        cli.main(["prepare-real", "--source", str(tmp_path / "missing.mp4"), "--query", "target",
                  "--index-root", str(tmp_path / "index"), "--output-root", str(tmp_path / "out"),
                  "--run-dir", str(tmp_path / "run"), "--source-revision-id", "rev-cli",
                  "--attempt-id", "attempt-cli", "--pilot-authorization", str(auth_path),
                  "--model-root", str(tmp_path / "model"), "--model-identity", "model",
                  "--model-revision", "revision", "--weights-sha256", "a" * 64,
                  "--selected-stream-index", "0", "--probe-executable", "ffprobe"])
    assert calls == []


@pytest.mark.parametrize(
    ("mutation", "reason"),
    [
        ("expired", "PREPARE_AUTHORIZATION_EXPIRED"),
        ("revoked", "PREPARE_AUTHORIZATION_REVOKED"),
        ("non_local", "PREPARE_AUTHORIZATION_LOCAL_ONLY_REQUIRED"),
        ("alternate_purpose", "PREPARE_AUTHORIZATION_PURPOSE_MISMATCH"),
        ("policy_digest", "PREPARE_AUTHORIZATION_POLICY_DIGEST_MISMATCH"),
        ("scope_digest", "PREPARE_AUTHORIZATION_SCOPE_DIGEST_MISMATCH"),
    ],
)
def test_prepare_real_denial_matrix_stays_before_runtime_and_source_access(
    monkeypatch, tmp_path: Path, mutation: str, reason: str
):
    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic source")
    runtime = _cli_runtime()
    auth_path, payload = _write_prepare_artifact(tmp_path, source=source, runtime=runtime)
    if mutation == "expired":
        payload["expires_at"] = "2000-01-01T00:00:00+00:00"
    elif mutation == "revoked":
        payload["revoked"] = True
    elif mutation == "non_local":
        payload["local_only"] = False
    elif mutation == "alternate_purpose":
        payload["purpose"] = "ALTERNATE_PURPOSE"
    elif mutation == "policy_digest":
        payload["policy_digest"] = "0" * 64
    elif mutation == "scope_digest":
        payload["scope_digest"] = "0" * 64
    payload["record_digest"] = hashlib.sha256(canonical_bytes(
        {key: value for key, value in payload.items() if key != "record_digest"}
    )).hexdigest()
    auth_path.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")

    monkeypatch.setattr(cli, "_real_runtime", lambda args: pytest.fail("runtime opened before denial"))
    original_is_file = Path.is_file
    original_stat = Path.stat
    original_resolve = Path.resolve
    original_open = Path.open
    original_read_bytes = Path.read_bytes
    source_calls: list[str] = []

    def guard(method, name):
        def wrapped(path, *args, **kwargs):
            if path == source:
                source_calls.append(name)
                raise AssertionError(f"source accessed during Stage A: {name}")
            return method(path, *args, **kwargs)
        return wrapped

    monkeypatch.setattr(Path, "is_file", guard(original_is_file, "is_file"))
    monkeypatch.setattr(Path, "stat", guard(original_stat, "stat"))
    monkeypatch.setattr(Path, "resolve", guard(original_resolve, "resolve"))
    monkeypatch.setattr(Path, "open", guard(original_open, "open"))
    monkeypatch.setattr(Path, "read_bytes", guard(original_read_bytes, "read_bytes"))

    with pytest.raises(SystemExit, match=f"PREPARE_AUTHORIZATION_INVALID:.*{reason}"):
        cli.main([
            "prepare-real", "--source", str(source), "--query", "target",
            "--index-root", str(tmp_path / "index"), "--output-root", str(tmp_path / "out"),
            "--run-dir", str(tmp_path / "run"), "--source-revision-id", "rev-cli",
            "--attempt-id", "attempt-cli", "--pilot-authorization", str(auth_path),
            "--model-root", str(tmp_path / "model"), "--model-identity", runtime.semantic_space.model_identity,
            "--model-revision", runtime.semantic_space.frozen_revision,
            "--weights-sha256", runtime.semantic_space.weights_sha256,
            "--selected-stream-index", "0", "--probe-executable", "ffprobe",
        ])
    assert source_calls == []


def test_prepare_real_passes_typed_authority_handoff_after_runtime_validation(monkeypatch, tmp_path: Path, capsys):
    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic source")
    runtime = _cli_runtime()
    auth_path, payload = _write_prepare_artifact(tmp_path, source=source, runtime=runtime)
    seen = {}
    monkeypatch.setattr(cli, "_real_runtime", lambda args: runtime)
    monkeypatch.setattr(cli, "prepare_real_source", lambda request: (
        seen.__setitem__("request", request) or
        SimpleNamespace(bundle_path=tmp_path / "bundle.json", record_digest="bundle-digest")
    ))
    monkeypatch.setattr(cli, "build_preparation_receipt", lambda result, **kwargs: SimpleNamespace(record={"status": "SUCCEEDED"}, record_digest="receipt"))
    monkeypatch.setattr(cli, "save_real_receipt", lambda receipt, path: path)
    assert cli.main(["prepare-real", "--source", str(source), "--query", "target",
                     "--index-root", str(tmp_path / "index"), "--output-root", str(tmp_path / "out"),
                     "--run-dir", str(tmp_path / "run"), "--source-revision-id", "rev-cli",
                     "--attempt-id", "attempt-cli", "--pilot-authorization", str(auth_path),
                     "--model-root", str(tmp_path / "model"), "--model-identity", runtime.semantic_space.model_identity,
                     "--model-revision", runtime.semantic_space.frozen_revision,
                     "--weights-sha256", runtime.semantic_space.weights_sha256,
                     "--selected-stream-index", "0", "--probe-executable", "ffprobe"]) == 0
    request = seen["request"]
    assert request.authorization_path == auth_path
    assert request.authorization_record_digest == payload["record_digest"]
    assert request.model_root == Path(payload["model_root"])
    assert request.device == "cpu" and request.selected_stream_index == 0
    assert not hasattr(request, "authorization")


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
        lambda *a, **k: SimpleNamespace(space_id=semantic_space_id(runtime.semantic_space), generation_id="generated-generation", hits=(SimpleNamespace(source_sha256=source_sha, source_path=str(source), rank=1, score=.9, pts=0, timebase_num=1, timebase_den=25),)),
    )
    auth = {
        "authorization_id": "prepare-auth-v3", "source_path": str(source.resolve()),
        "purpose": "REAL_SOURCE_FVS_PREPARE_ACCEPTANCE",
        "source_revision_id": "generated-rev", "source_sha256": source_sha,
        "query_digest": hashlib.sha256(b'"target"').hexdigest(),
        "model_identity": runtime.semantic_space.model_identity,
        "model_revision": runtime.semantic_space.frozen_revision,
        "weights_sha256": runtime.semantic_space.weights_sha256,
        "semantic_space_id": semantic_space_id(runtime.semantic_space),
        "model_root": str((tmp_path / "model").resolve()), "runtime_root": str((tmp_path / "runtime").resolve()),
        "index_root": str(index_root.resolve()), "index_digest": hashlib.sha256((f'"{index_root}"').encode()).hexdigest(),
        "output_root": str(output_root.resolve()), "allowed_stages": ["decode", "embed", "index", "probe", "retrieve", "refine"],
        "local_only": True,
        "expires_at": "2099-01-01T00:00:00+00:00", "revoked": False, "selected_stream_index": 0,
    }
    policy = {"allowed_stages": auth["allowed_stages"], "authorization_id": auth["authorization_id"],
                  "excluded_operations": ["human_decision", "real_plan", "preview", "render", "export", "production", "gate_promotion", "sibling_directory_traversal"],
              "local_only": True, "model_download_allowed": False, "provider_network_allowed": False,
              "purpose": "REAL_SOURCE_FVS_PREPARE_ACCEPTANCE", "revoked": False, "terminal_state": "AWAITING_EDITORIAL_DECISION"}
    scope = {"device": "cpu", "index_root": str(index_root), "model_identity": runtime.semantic_space.model_identity,
                 "model_revision": runtime.semantic_space.frozen_revision, "output_root": str(output_root),
                 "query_digest": auth["query_digest"], "run_dir": str(run_dir), "selected_stream_index": 0,
             "semantic_space_id": semantic_space_id(runtime.semantic_space), "source_revision_id": "generated-rev",
             "source_sha256": source_sha, "weights_sha256": runtime.semantic_space.weights_sha256}
    auth["policy_digest"] = hashlib.sha256(canonical_bytes(policy)).hexdigest()
    auth["scope_digest"] = hashlib.sha256(canonical_bytes(scope)).hexdigest()
    auth["record_digest"] = hashlib.sha256(canonical_bytes(auth)).hexdigest()
    authorization_path = tmp_path / "prepare-authorization.json"
    authorization_path.write_text(json.dumps(auth, sort_keys=True), encoding="utf-8")
    result = prepare_real_source(RealSourceRequest(
        source_path=source, query="target", authorization_path=authorization_path,
        authorization_record_digest=auth["record_digest"], device="cpu", model_root=tmp_path / "model", runtime=runtime,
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
