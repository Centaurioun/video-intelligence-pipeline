from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import uuid
from dataclasses import replace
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


def test_video_query_cli_uses_shared_video_serving_boundary(monkeypatch, capsys, tmp_path):
    import vip_fvs.cli as cli
    import vip_fvs.video_serving as video_serving

    calls = []
    result = {"operation": "query-video", "status": "OK", "hits": [],
              "generation_id": "a" * 64, "revision_id": str(uuid.UUID(
                  "11111111-1111-4111-8111-111111111111")),
              "video_space_id": "video-space", "profile_fingerprint": "c" * 64}
    monkeypatch.setattr(video_serving, "search_admitted_video",
                        lambda **kwargs: (calls.append(kwargs) or result))

    assert cli.main(_args(tmp_path)) == 0
    output = json.loads(capsys.readouterr().out)
    assert len(calls) == 1
    assert calls[0]["query"] == "a dancer turns"
    assert calls[0]["top_k"] == 10
    assert output["generation_id"] == "a" * 64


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


@pytest.mark.parametrize(
    ("field", "unsafe_value"),
    (
        ("occurrence_id", "/private"),
        ("source_revision_id", "relative/private.txt"),
        ("frame_id", "~/private.txt"),
        ("frame_id", r"relative\private.txt"),
        ("frame_id", "./private.txt"),
        ("source_revision_id", "file:///private"),
    ),
)
def test_video_query_cli_refuses_path_like_authenticated_identifiers(
    field, unsafe_value, capsys, tmp_path,
):
    import vip_fvs.cli as cli

    profile, identity, trust = _persist_admitted_synthetic_revision(
        tmp_path / "index", **{field: unsafe_value},
    )
    assert cli.main([
        "query-video", "--query", "a dancer turns",
        "--index-root", str(tmp_path / "index"),
        "--generation-id", identity.video_generation_id,
        "--revision-id", identity.video_revision_id,
        "--admission-receipt-sha256", trust.admission_receipt_sha256,
        "--runtime-profile", profile.profile_id,
    ]) == 1
    output = json.loads(capsys.readouterr().out)
    assert output["error"] == "VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"
    assert unsafe_value not in json.dumps(output)


def test_video_query_cli_refuses_non_synthetic_authorization_reference(capsys, tmp_path):
    import vip_fvs.cli as cli

    private_value = "opaque-private-token"
    profile, identity, trust = _persist_admitted_synthetic_revision(
        tmp_path / "index", authorization_ref=private_value,
    )
    assert cli.main([
        "query-video", "--query", "a dancer turns",
        "--index-root", str(tmp_path / "index"),
        "--generation-id", identity.video_generation_id,
        "--revision-id", identity.video_revision_id,
        "--admission-receipt-sha256", trust.admission_receipt_sha256,
        "--runtime-profile", profile.profile_id,
    ]) == 1
    output = json.loads(capsys.readouterr().out)
    assert output["error"] == "VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"
    assert private_value not in json.dumps(output)


def test_video_query_public_projection_refuses_unsafe_policy_identifier():
    import vip_fvs.cli as cli

    unsafe_value = "relative\\private-policy.txt"
    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        cli._json_safe_value({"source_time_policy_id": unsafe_value})


def test_video_query_cli_refuses_corrupt_sqlite_as_structured_error_without_embedding(
    monkeypatch, capsys, tmp_path,
):
    from persistent_local_index.video_persistence import video_revision_paths
    import vip_fvs.cli as cli
    import vip_fvs.retrieval_adapter as retrieval_adapter

    profile, identity, trust = _persist_admitted_synthetic_revision(tmp_path / "index")
    paths = video_revision_paths(
        tmp_path / "index", identity.video_generation_id, identity.video_revision_id,
    )
    paths.database.write_bytes(b"not a sqlite database")
    corrupt_bytes = paths.database.read_bytes()
    embed_calls = []
    monkeypatch.setattr(
        retrieval_adapter, "fake_text_embedder",
        lambda texts: (embed_calls.append(tuple(texts)) or (_ for _ in ()).throw(
            AssertionError("storage refusal must precede query embedding"))),
    )
    try:
        exit_code = cli.main([
            "query-video", "--query", "a dancer turns",
            "--index-root", str(tmp_path / "index"),
            "--generation-id", identity.video_generation_id,
            "--revision-id", identity.video_revision_id,
            "--admission-receipt-sha256", trust.admission_receipt_sha256,
            "--runtime-profile", profile.profile_id,
        ])
    except sqlite3.DatabaseError as error:
        pytest.fail(f"SQLite failure escaped the structured CLI refusal: {error}")
    output = json.loads(capsys.readouterr().out)
    assert exit_code == 1
    assert output["error"] == "VIDEO_QUERY_STORAGE_UNAVAILABLE"
    assert str(tmp_path) not in json.dumps(output)
    assert embed_calls == []
    assert paths.database.read_bytes() == corrupt_bytes


def test_video_query_cli_refuses_incompatible_persisted_profile_before_embedding(
    monkeypatch, capsys, tmp_path,
):
    import vip_fvs.cli as cli
    from vip_fvs.local_semantic import resolve_synthetic_eg2_runtime

    profile, identity, trust = _persist_admitted_synthetic_revision(tmp_path / "index")
    incompatible = replace(profile, model_identity="different-persisted-model")
    embed_calls = []
    runtime = resolve_synthetic_eg2_runtime(
        profile=incompatible,
        text_encoder=lambda texts: (embed_calls.append(tuple(texts)) or None),
        video_encoder=lambda _windows: None,
    )
    monkeypatch.setattr(cli, "_product_runtime", lambda *_args, **_kwargs: (runtime, None))
    assert cli.main([
        "query-video", "--query", "a dancer turns",
        "--index-root", str(tmp_path / "index"),
        "--generation-id", identity.video_generation_id,
        "--revision-id", identity.video_revision_id,
        "--admission-receipt-sha256", trust.admission_receipt_sha256,
        "--runtime-profile", profile.profile_id,
    ]) == 1
    output = json.loads(capsys.readouterr().out)
    assert output["error"] == "VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE"
    assert embed_calls == []


def test_video_query_cli_refuses_missing_persisted_temporal_coordinate(
    monkeypatch, capsys, tmp_path,
):
    import hashlib
    from persistent_local_index.video_persistence import video_revision_paths
    import vip_fvs.cli as cli
    import vip_fvs.retrieval_adapter as retrieval_adapter

    profile, identity, trust = _persist_admitted_synthetic_revision(tmp_path / "index")
    paths = video_revision_paths(
        tmp_path / "index", identity.video_generation_id, identity.video_revision_id,
    )
    connection = sqlite3.connect(paths.database)
    try:
        metadata_raw, = connection.execute(
            "SELECT metadata_json FROM video_windows WHERE vector_row_id=0"
        ).fetchone()
        metadata = json.loads(metadata_raw)
        del metadata["start_pts"]
        malformed = json.dumps(metadata, sort_keys=True, separators=(",", ":")).encode()
        connection.execute(
            "UPDATE video_windows SET metadata_json=?,metadata_sha256=? WHERE vector_row_id=0",
            (malformed, hashlib.sha256(malformed).hexdigest()),
        )
        connection.commit()
    finally:
        connection.close()
    embed_calls = []
    monkeypatch.setattr(
        retrieval_adapter, "fake_text_embedder",
        lambda texts: (embed_calls.append(tuple(texts)) or (_ for _ in ()).throw(
            AssertionError("invalid temporal evidence must be refused before encoding"))),
    )
    assert cli.main([
        "query-video", "--query", "a dancer turns",
        "--index-root", str(tmp_path / "index"),
        "--generation-id", identity.video_generation_id,
        "--revision-id", identity.video_revision_id,
        "--admission-receipt-sha256", trust.admission_receipt_sha256,
        "--runtime-profile", profile.profile_id,
    ]) == 1
    output = json.loads(capsys.readouterr().out)
    assert output["command"] == "query-video"
    assert output["error"] == "VIDEO_SEALED_PAYLOAD_DIGEST_MISMATCH"
    assert "hits" not in output
    assert str(tmp_path) not in json.dumps(output)
    assert embed_calls == []


def test_video_query_cli_preserves_original_query_whitespace_in_response(
    monkeypatch, capsys, tmp_path,
):
    import vip_fvs.cli as cli
    import vip_fvs.video_retrieval as video_retrieval

    query = "  a dancer turns  "
    result = SimpleNamespace(
        query=query, generation_id="a" * 64,
        revision_id=str(uuid.UUID("11111111-1111-4111-8111-111111111111")),
        video_space_id="video-space", profile_fingerprint="c" * 64, hits=(),
    )
    monkeypatch.setattr(video_retrieval, "rank_admitted_video_windows", lambda *_a, **_k: result)
    args = _args(tmp_path)
    args[args.index("a dancer turns")] = query
    assert cli.main(args) == 0
    assert json.loads(capsys.readouterr().out)["query"] == query


def _persist_admitted_synthetic_revision(
    index_root, *, frame_id="frame-0", occurrence_id=None,
    source_revision_id=None, authorization_ref=None,
):
    from persistent_local_index.video_persistence import (
        AdmissionDecision, AdmissionTrustExpectation, VideoBuildSpec, append_video_window,
        begin_video_finalization, build_video_identity, open_video_revision,
        publish_video_admission, resume_video_finalization, temporal_binding_sha256,
        video_revision_paths,
    )
    from vip_fvs.eg2_runtime import (
        OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt,
        ordered_video_window_fingerprint,
    )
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
    template = VideoBuildSpec.synthetic_fixture()
    original_coverage = dict(template.expected_coverage[0])
    original_binding = dict(original_coverage["occurrence_bindings"][0])
    original_inventory = dict(template.declared_inventory[0])
    occurrence_id = occurrence_id or original_binding["occurrence_id"]
    source_revision_id = source_revision_id or original_binding["source_revision_id"]
    authorization_ref = authorization_ref or original_binding["authorization_ref"]
    frame = OrderedVideoFrame(frame_id, original_coverage["start_pts"], "b" * 64, None)
    window = OrderedVideoWindow(
        original_coverage["source_sha256"], original_coverage["stream_index"],
        original_coverage["start_pts"], original_coverage["end_pts_exclusive"],
        original_coverage["timebase_num"], original_coverage["timebase_den"],
        original_coverage["construction_id"], original_coverage["sampling_policy_id"],
        original_coverage["sampling_policy_version"], (frame,),
    )
    fingerprint = ordered_video_window_fingerprint(window)
    binding = {
        **original_binding, "occurrence_id": occurrence_id,
        "source_revision_id": source_revision_id, "authorization_ref": authorization_ref,
    }
    binding["temporal_binding_sha256"] = temporal_binding_sha256(
        window_fingerprint=fingerprint,
        occurrence_id=occurrence_id,
        source_revision_id=source_revision_id,
        source_sha256=window.source_sha256,
        authorization_ref=authorization_ref,
        stream_index=window.stream_index,
        start_pts=window.start_pts,
        end_pts_exclusive=window.end_pts_exclusive,
        timebase_num=window.timebase_num,
        timebase_den=window.timebase_den,
    )
    original_coverage["window_fingerprint"] = fingerprint
    original_coverage["occurrence_bindings"] = (binding,)
    original_inventory.update({
        "occurrence_id": occurrence_id,
        "source_revision_id": source_revision_id,
        "authorization_ref": authorization_ref,
    })
    template = replace(
        template, declared_inventory=(original_inventory,),
        expected_coverage=(original_coverage,),
    )
    runtime = resolve_synthetic_eg2_runtime(
        profile=profile, text_encoder=fake_text_embedder,
        video_encoder=lambda _windows: None,
    )
    spec = runtime.bind_video_build_spec(template)
    identity = build_video_identity(spec)
    expected = spec.expected_coverage[0]
    receipt = ProcessorReceipt(
        expected["window_fingerprint"], (frame_id,), ("b" * 64,), 1,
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
    assert hit["occurrence_bindings"][0]["occurrence_id"] == "synthetic-occurrence-0"
    assert hit["occurrence_bindings"][0]["source_revision_id"] == "synthetic-source-revision-0"
    assert hit["occurrence_bindings"][0]["authorization_ref"] == "synthetic-authorization-0"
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


def test_video_serving_preserves_multi_source_windows_and_native_pts_without_path_leakage(
    monkeypatch, capsys, tmp_path,
):
    from persistent_local_index.video_persistence import (
        AdmissionDecision, AdmissionTrustExpectation, VideoBuildSpec, append_video_window,
        begin_video_finalization, build_video_identity, open_video_revision,
        publish_video_admission, resume_video_finalization, temporal_binding_sha256,
        video_revision_paths,
    )
    import vip_fvs.cli as cli
    from vip_fvs.eg2_runtime import (
        OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt,
        ordered_video_window_fingerprint,
    )
    from vip_fvs.local_semantic import SyntheticEG2Profile, resolve_synthetic_eg2_runtime
    from vip_fvs.video_serving import search_admitted_video

    profile = SyntheticEG2Profile(
        profile_id="vip07-query-video-synthetic-v1",
        model_identity="vip07-query-video-model-synthetic-v1",
        processor_identity="vip07-query-video-processor-synthetic-v1",
        encoder_contract_id="vip07-query-video-encoder-contract-v1",
        preprocessing_id="vip07-query-video-preprocessing-v1",
        dimension=4, normalization_tolerance=1e-6,
        runtime_identity="vip07-query-video-runtime-v1",
    )
    sources = [f"{i + 1}" * 64 for i in range(5)]
    specs = [
        # src_0 contributes 5 top-scoring overlapping + VFR jump + stream-1 mixed-timebase windows
        (0, sources[0], "occ-0", "rev-0", 0, 0, 90000, 1, 90000, [1.0, 0.0, 0.0, 0.0]),
        (1, sources[0], "occ-0", "rev-0", 0, 45000, 135000, 1, 90000, [0.99, 0.14106736, 0.0, 0.0]),
        (2, sources[0], "occ-0", "rev-0", 0, 90000, 180000, 1, 90000, [0.98, 0.19899749, 0.0, 0.0]),
        (3, sources[0], "occ-0", "rev-0", 0, 900000, 990000, 1, 90000, [0.97, 0.24310492, 0.0, 0.0]),
        (4, sources[0], "occ-0", "rev-0", 1, 50000, 80000, 1, 1000, [0.96, 0.28, 0.0, 0.0]),
        # src_1..src_4 follow with distinct timebases
        (5, sources[1], "occ-1", "rev-1", 0, 0, 3003, 1001, 30000, [0.94, 0.34117444, 0.0, 0.0]),
        (6, sources[2], "occ-2", "rev-2", 0, 120, 240, 1, 60, [0.93, 0.36755952, 0.0, 0.0]),
        (7, sources[3], "occ-3", "rev-3", 1, 1000, 2000, 1, 1000, [0.92, 0.39191836, 0.0, 0.0]),
        (8, sources[4], "occ-4", "rev-4", 0, 15, 45, 1, 30, [0.91, 0.41460825, 0.0, 0.0]),
    ]
    declared_inventory = [
        {
            "inventory_ordinal": i, "occurrence_id": f"occ-{i}",
            "source_revision_id": f"rev-{i}", "source_sha256": src,
            "authorization_ref": f"synthetic-authorization-{i}",
        }
        for i, src in enumerate(sources)
    ]
    expected_coverage = []
    windows = []
    receipts = []
    vectors = []
    for ordinal, src, occ, rev, stream_idx, s_pts, e_pts, tb_n, tb_d, raw_vec in specs:
        frame_id = f"frame-{ordinal}"
        frame = OrderedVideoFrame(frame_id, s_pts, "b" * 64, None)
        win = OrderedVideoWindow(
            src, stream_idx, s_pts, e_pts, tb_n, tb_d,
            profile.window_construction_id, profile.sampling_policy_id,
            profile.sampling_policy_version, (frame,),
        )
        wf = ordered_video_window_fingerprint(win)
        tb = temporal_binding_sha256(
            window_fingerprint=wf, occurrence_id=occ, source_revision_id=rev,
            source_sha256=src, authorization_ref=f"synthetic-authorization-{occ.split('-')[1]}",
            stream_index=stream_idx, start_pts=s_pts, end_pts_exclusive=e_pts,
            timebase_num=tb_n, timebase_den=tb_d,
        )
        binding = {
            "occurrence_id": occ, "source_revision_id": rev,
            "authorization_ref": f"synthetic-authorization-{occ.split('-')[1]}",
            "temporal_binding_sha256": tb,
        }
        expected_coverage.append({
            "expected_ordinal": ordinal, "window_fingerprint": wf, "source_sha256": src,
            "stream_index": stream_idx, "start_pts": s_pts, "end_pts_exclusive": e_pts,
            "timebase_num": tb_n, "timebase_den": tb_d,
            "construction_id": profile.window_construction_id,
            "sampling_policy_id": profile.sampling_policy_id,
            "sampling_policy_version": profile.sampling_policy_version,
            "occurrence_bindings": (binding,),
        })
        windows.append(win)
        receipts.append(ProcessorReceipt(wf, (frame_id,), ("b" * 64,), 1, None, "preflight", None, None))
        vec = np.asarray(raw_vec, dtype=np.float64)
        vectors.append((vec / np.linalg.norm(vec)).astype(np.float32))

    template = VideoBuildSpec(
        runtime_identity=profile.runtime_identity,
        space={
            "schema_id": "vip07.video-space.v1", "representation_kind": "VIDEO_WINDOW",
            "model_identity": profile.model_identity, "processor_identity": profile.processor_identity,
            "encoder_contract_id": profile.encoder_contract_id, "d01_fingerprint": profile.d01_fingerprint,
            "dimension": profile.dimension, "dtype": "<f4",
            "normalization_tolerance": profile.normalization_tolerance,
        },
        policy={
            "schema_id": "vip07.video-policy.v1", "window_construction_id": profile.window_construction_id,
            "sampling_policy_id": profile.sampling_policy_id,
            "sampling_policy_version": profile.sampling_policy_version,
            "preprocessing_id": profile.preprocessing_id,
            "stream_selection_policy_id": profile.stream_selection_policy_id,
            "source_time_policy_id": profile.source_time_policy_id,
        },
        declared_inventory=tuple(declared_inventory),
        expected_coverage=tuple(expected_coverage),
        qualification_mode="SYNTHETIC",
    )
    runtime = resolve_synthetic_eg2_runtime(
        profile=profile,
        text_encoder=lambda texts: np.tile(np.asarray([[1.0, 0.0, 0.0, 0.0]], dtype=np.float32), (len(texts), 1)),
        video_encoder=lambda _windows: None,
    )
    spec = runtime.bind_video_build_spec(template)
    identity = build_video_identity(spec)
    index_root = tmp_path / "index"
    paths = video_revision_paths(index_root, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        for win, receipt, cov, vec in zip(windows, receipts, spec.expected_coverage, vectors, strict=True):
            append_video_window(store, win, receipt, cov["occurrence_bindings"], vec)
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    canonical = lambda value: json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    admission = {
        "schema_id": "vip07.video-admission-receipt.v1",
        "generation_id": identity.video_generation_id, "revision_id": identity.video_revision_id,
        "seal_receipt_sha256": hashlib.sha256(b"VIP07:VIDEO-SEAL-RECEIPT:v1\0" + canonical(seal)).hexdigest(),
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE", "decision": "ADMITTED",
        "trusted_authorization_ref": "query-video-synthetic-trust",
    }
    trust = AdmissionTrustExpectation(
        identity.video_generation_id, identity.video_revision_id,
        hashlib.sha256(b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\0" + canonical(admission)).hexdigest(),
    )
    publish_video_admission(paths, seal, AdmissionDecision("ADMITTED", "query-video-synthetic-trust"), trust)

    served_top5 = search_admitted_video(
        index_root=index_root, generation_id=identity.video_generation_id,
        revision_id=identity.video_revision_id, admission_receipt_sha256=trust.admission_receipt_sha256,
        runtime=runtime, query="find moments", top_k=5,
    )
    assert [hit["source_sha256"] for hit in served_top5["hits"]] == [sources[0]] * 5

    monkeypatch.setattr(cli, "_product_runtime", lambda *_a, **_kw: (runtime, None))
    assert cli.main([
        "query-video", "--query", "find moments", "--index-root", str(index_root),
        "--generation-id", identity.video_generation_id, "--revision-id", identity.video_revision_id,
        "--admission-receipt-sha256", trust.admission_receipt_sha256,
        "--runtime-profile", profile.profile_id, "--top-k", "12",
    ]) == 0
    cli_out = json.loads(capsys.readouterr().out)
    assert str(tmp_path) not in json.dumps(cli_out)
    assert len(cli_out["hits"]) == 9
    assert [hit["source_sha256"] for hit in cli_out["hits"][5:]] == sources[1:]
    assert [(hit["stream_index"], hit["start_pts"], hit["end_pts_exclusive"],
             hit["timebase_num"], hit["timebase_den"]) for hit in cli_out["hits"]] == [
        (s[4], s[5], s[6], s[7], s[8]) for s in specs
    ]
