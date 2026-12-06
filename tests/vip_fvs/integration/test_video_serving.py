from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path
from types import SimpleNamespace

import numpy as np

import pytest


def _args(tmp_path, *extra):
    return [
        "query-video",
        "--query", "a dancer turns",
        "--index-root", str(tmp_path / "index"),
        "--generation-id", "a" * 64,
        "--revision-id", str(uuid.UUID("11111111-1111-4111-8111-111111111111")),
        "--admission-receipt-sha256", "b" * 64,
        "--runtime-profile", "vip07-query-video-synthetic-v1",
        *extra,
    ]


def test_video_query_cli_dispatches_checked_profile_to_admitted_ranker(monkeypatch, capsys, tmp_path):
    import vip_fvs.cli as cli
    import vip_fvs.video_retrieval as video_retrieval

    calls = []
    result = SimpleNamespace(
        query="a dancer turns", generation_id="a" * 64, revision_id=str(uuid.UUID(
            "11111111-1111-4111-8111-111111111111")), video_space_id="video-space",
        profile_fingerprint="c" * 64, hits=(),
    )
    monkeypatch.setattr(video_retrieval, "rank_admitted_video_windows",
                        lambda *args, **kwargs: (calls.append((args, kwargs)) or result))

    assert cli.main(_args(tmp_path)) == 0
    output = json.loads(capsys.readouterr().out)
    assert len(calls) == 1
    assert output["operation"] == "query-video"
    assert output["runtime_mode"] == "synthetic-eg2"
    assert output["generation_id"] == "a" * 64
    assert output["profile_fingerprint"] == "c" * 64
    assert str(tmp_path) not in json.dumps(output)


def test_video_query_cli_refuses_empty_explicit_real_model_input_before_ranking(
    monkeypatch, capsys, tmp_path,
):
    import vip_fvs.cli as cli
    import vip_fvs.video_retrieval as video_retrieval

    calls = []
    monkeypatch.setattr(video_retrieval, "rank_admitted_video_windows",
                        lambda *args, **kwargs: calls.append((args, kwargs)))
    assert cli.main(_args(tmp_path, "--model-root", "")) == 1
    output = json.loads(capsys.readouterr().out)
    assert output["error_code"] == "VIDEO_QUERY_SYNTHETIC_REAL_INPUTS_AMBIGUOUS"
    assert calls == []


def test_video_query_cli_rejects_unknown_profile_before_effect(monkeypatch, capsys, tmp_path):
    import vip_fvs.cli as cli
    import vip_fvs.video_retrieval as video_retrieval

    calls = []
    monkeypatch.setattr(video_retrieval, "rank_admitted_video_windows",
                        lambda *args, **kwargs: calls.append((args, kwargs)))
    with pytest.raises(SystemExit) as error:
        cli.main(_args(tmp_path, "--runtime-profile", "unknown-profile"))
    assert error.value.code == 2
    assert "invalid choice: 'unknown-profile'" in capsys.readouterr().err
    assert calls == []


def test_video_query_cli_requires_explicit_profile_before_effect(monkeypatch, capsys, tmp_path):
    import vip_fvs.cli as cli
    import vip_fvs.video_retrieval as video_retrieval

    calls = []
    monkeypatch.setattr(video_retrieval, "rank_admitted_video_windows",
                        lambda *args, **kwargs: calls.append((args, kwargs)))
    args = _args(tmp_path)
    args.remove("--runtime-profile")
    args.remove("vip07-query-video-synthetic-v1")
    with pytest.raises(SystemExit) as error:
        cli.main(args)
    assert error.value.code == 2
    assert "following arguments are required: --runtime-profile" in capsys.readouterr().err
    assert calls == []


def _persist_admitted_synthetic_revision(index_root):
    from persistent_local_index.video_persistence import (
        AdmissionDecision, AdmissionTrustExpectation, VideoBuildSpec, append_video_window,
        begin_video_finalization, build_video_identity, open_video_revision,
        publish_video_admission, resume_video_finalization, video_revision_paths,
    )
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt
    from vip_fvs.local_semantic import (
        SyntheticEG2Profile, fake_text_embedder, resolve_synthetic_eg2_runtime,
    )

    profile = SyntheticEG2Profile(
        profile_id="vip07-query-video-synthetic-v1",
        model_identity="vip07-query-video-model-synthetic-v1",
        processor_identity="vip07-query-video-processor-synthetic-v1",
        encoder_contract_id="vip07-query-video-encoder-contract-v1",
        preprocessing_id="vip07-query-video-preprocessing-v1",
        dimension=768, normalization_tolerance=1e-6,
        runtime_identity="vip07-query-video-runtime-v1",
    )
    runtime = resolve_synthetic_eg2_runtime(
        profile=profile, text_encoder=fake_text_embedder,
        video_encoder=lambda _windows: None,
    )
    spec = runtime.bind_video_build_spec(VideoBuildSpec.synthetic_fixture())
    identity = build_video_identity(spec)
    expected = spec.expected_coverage[0]
    window = OrderedVideoWindow(
        expected["source_sha256"], expected["stream_index"], expected["start_pts"],
        expected["end_pts_exclusive"], expected["timebase_num"], expected["timebase_den"],
        expected["construction_id"], expected["sampling_policy_id"],
        expected["sampling_policy_version"],
        (OrderedVideoFrame("frame-0", expected["start_pts"], "b" * 64, None),),
    )
    receipt = ProcessorReceipt(
        expected["window_fingerprint"], ("frame-0",), ("b" * 64,), 1,
        None, "preflight", None, None,
    )
    paths = video_revision_paths(index_root, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        append_video_window(
            store, window, receipt, expected["occurrence_bindings"],
            fake_text_embedder(("a dancer turns",))[0],
        )
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    canonical = lambda value: json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode()
    admission = {
        "schema_id": "vip07.video-admission-receipt.v1",
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "seal_receipt_sha256": hashlib.sha256(
            b"VIP07:VIDEO-SEAL-RECEIPT:v1\0" + canonical(seal)
        ).hexdigest(),
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE",
        "decision": "ADMITTED",
        "trusted_authorization_ref": "query-video-synthetic-trust",
    }
    trust = AdmissionTrustExpectation(
        identity.video_generation_id, identity.video_revision_id,
        hashlib.sha256(
            b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\0" + canonical(admission)
        ).hexdigest(),
    )
    publish_video_admission(
        paths, seal, AdmissionDecision("ADMITTED", "query-video-synthetic-trust"), trust
    )
    return profile, identity, trust


def test_video_query_cli_subprocess_reads_authenticated_persistent_window(tmp_path):
    profile, identity, trust = _persist_admitted_synthetic_revision(tmp_path / "index")
    repo_root = Path(__file__).resolve().parents[3]
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(("src", "experiments", "scripts"))
    completed = subprocess.run(
        [
            sys.executable, "-m", "vip_fvs.cli", "query-video",
            "--query", "a dancer turns", "--index-root", str(tmp_path / "index"),
            "--generation-id", identity.video_generation_id,
            "--revision-id", identity.video_revision_id,
            "--admission-receipt-sha256", trust.admission_receipt_sha256,
            "--runtime-profile", profile.profile_id,
        ],
        cwd=repo_root, env=env, capture_output=True, text=True, timeout=30, check=False,
    )
    assert completed.returncode == 0, completed.stderr
    output = json.loads(completed.stdout)
    assert output["status"] == "OK"
    assert output["runtime_mode"] == "synthetic-eg2"
    assert output["query"] == "a dancer turns"
    assert output["generation_id"] == identity.video_generation_id
    assert output["revision_id"] == identity.video_revision_id
    assert output["profile_fingerprint"] == profile.profile_fingerprint
    assert len(output["hits"]) == 1
    hit = output["hits"][0]
    assert hit["evidence_class"] == "MATCHED"
    assert hit["binding_eligible"] is False
    assert hit["frames"][0]["frame_id"] == "frame-0"
    assert (hit["start_pts"], hit["end_pts_exclusive"],
            hit["timebase_num"], hit["timebase_den"]) == (0, 2, 1, 30)
    assert hit["frames"][0]["pts"] == 0
    assert hit["processor_receipt"]["frame_ids"] == ["frame-0"]
    assert hit["processor_receipt"]["decoded_input_sha256s"] == ["b" * 64]
    assert str(tmp_path) not in completed.stdout

    repeated = subprocess.run(
        [
            sys.executable, "-m", "vip_fvs.cli", "query-video",
            "--query", "a dancer turns", "--index-root", str(tmp_path / "index"),
            "--generation-id", identity.video_generation_id,
            "--revision-id", identity.video_revision_id,
            "--admission-receipt-sha256", trust.admission_receipt_sha256,
            "--runtime-profile", profile.profile_id,
        ],
        cwd=repo_root, env=env, capture_output=True, text=True, timeout=30, check=False,
    )
    assert repeated.returncode == 0, repeated.stderr
    assert repeated.stdout == completed.stdout


def test_video_query_cli_rejects_invalid_admission_before_query_embedding(monkeypatch, capsys, tmp_path):
    _, identity, trust = _persist_admitted_synthetic_revision(tmp_path / "index")
    import vip_fvs.cli as cli
    import vip_fvs.retrieval_adapter as retrieval_adapter
    import vip_fvs.video_retrieval as video_retrieval

    embed_calls = []
    rank_calls = []
    monkeypatch.setattr(retrieval_adapter, "fake_text_embedder",
                        lambda texts: (embed_calls.append(tuple(texts)) or (_ for _ in ()).throw(
                            AssertionError("query embedding must not run before admission"))))
    original = video_retrieval.rank_admitted_video_windows
    def capture_rank(*args, **kwargs):
        rank_calls.append((args, kwargs))
        return original(*args, **kwargs)
    monkeypatch.setattr(video_retrieval, "rank_admitted_video_windows", capture_rank)
    assert cli.main([
        "query-video", "--query", "a dancer turns",
        "--index-root", str(tmp_path / "index"),
        "--generation-id", identity.video_generation_id,
        "--revision-id", identity.video_revision_id,
        "--admission-receipt-sha256", "e" * 64,
        "--runtime-profile", "vip07-query-video-synthetic-v1",
    ]) == 1
    output = json.loads(capsys.readouterr().out)
    assert output["error"] == "VIDEO_ADMISSION_TRUST_DIGEST_MISMATCH"
    assert len(rank_calls) == 1
    assert embed_calls == []


def test_video_query_cli_rejects_wrong_generation_without_query_embedding(monkeypatch, capsys, tmp_path):
    _, identity, trust = _persist_admitted_synthetic_revision(tmp_path / "index")
    import vip_fvs.cli as cli
    import vip_fvs.retrieval_adapter as retrieval_adapter

    embed_calls = []
    monkeypatch.setattr(retrieval_adapter, "fake_text_embedder",
                        lambda texts: (embed_calls.append(tuple(texts)) or (_ for _ in ()).throw(
                            AssertionError("query embedding must not run for another generation"))))
    assert cli.main([
        "query-video", "--query", "a dancer turns",
        "--index-root", str(tmp_path / "index"),
        "--generation-id", "f" * 64,
        "--revision-id", identity.video_revision_id,
        "--admission-receipt-sha256", trust.admission_receipt_sha256,
        "--runtime-profile", "vip07-query-video-synthetic-v1",
    ]) == 1
    output = json.loads(capsys.readouterr().out)
    assert output["error"] == "GENERATION_LOCK_MISSING"
    assert str(tmp_path) not in json.dumps(output)
    assert embed_calls == []
