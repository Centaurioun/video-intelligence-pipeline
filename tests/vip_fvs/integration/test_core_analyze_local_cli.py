from __future__ import annotations

import json
import hashlib
from fractions import Fraction
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from datetime import datetime, timedelta, timezone

from vip_fvs import cli
from vip_fvs.core_report import compute_core_report_digest


ROOT = Path(__file__).resolve().parents[3]


def test_analyze_local_help_and_parser(capsys):
    with pytest.raises(SystemExit) as exited:
        cli.main(["analyze-local", "--help"])
    assert exited.value.code == 0
    help_text = capsys.readouterr().out
    for flag in ("--source", "--query", "--index-root", "--output-root", "--attempt-id", "--source-revision-id", "--report-path", "--top-k", "--selected-stream-index", "--provenance", "--fake-embedder"):
        assert flag in help_text
    assert "prepare-real" in cli._parser().format_help()


def _write_fixture_grant(source, query, output, runtime, *, revision, timebase_num, timebase_den, occurrence="fixture-occurrence-cli-01"):
    from persistent_local_index.model_space import semantic_space_id

    payload = {
        "schema_version": 1, "grant_kind": "SYNTHETIC_FIXTURE_ONLY", "source_kind": "synthetic",
        "generator": "pytest-generated-synthetic-fixture", "operation": "analyze-local",
        "occurrence_id": occurrence, "authorization_id": "fixture-grant-cli-01",
        "source_locator": str(source.resolve()), "source_revision_id": revision,
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "source_byte_count": source.stat().st_size, "selected_stream_index": 0,
        "timebase_num": timebase_num, "timebase_den": timebase_den,
        "query_digest": hashlib.sha256(json.dumps(query.strip(), ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest(),
        "model_identity": runtime.semantic_space.model_identity,
        "model_revision": runtime.semantic_space.frozen_revision,
        "weights_sha256": runtime.semantic_space.weights_sha256,
        "semantic_space_id": semantic_space_id(runtime.semantic_space),
        "output_root": str(output.resolve()),
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(), "revoked": False,
    }
    path = source.parent / "fixture.grant.json"
    path.write_text(json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    return path


def test_synthetic_cli_dispatch_emits_one_json_summary(tmp_path, monkeypatch, capsys):
    source = tmp_path / "fixture.mp4"; source.write_bytes(b"generated synthetic bytes")
    output = tmp_path / "output"; output.mkdir()
    runtime = cli._fake_runtime()
    provenance = _write_fixture_grant(source, "a query", output, runtime, revision="revision-synthetic", timebase_num=1, timebase_den=5)
    outcome = SimpleNamespace(report={"stage_status": "SUCCEEDED", "result_kind": "ZERO_MATCH"},
                              report_path=output / "report.json",
                              summary={"stage_status": "SUCCEEDED", "result_kind": "ZERO_MATCH"})
    monkeypatch.setattr(cli, "_fixture_provenance", lambda *_: None)
    monkeypatch.setattr(cli, "_probe_synthetic_analysis_source", lambda *_a, **_k: SimpleNamespace())
    monkeypatch.setattr(cli, "_fake_runtime", lambda: runtime)
    monkeypatch.setattr(cli, "_run_core_analysis", lambda _args, _runtime, _probe, _grant, _snapshot: outcome)
    status = cli.main(["analyze-local", "--source", str(source), "--query", "a query",
                       "--index-root", str(tmp_path / "index"), "--output-root", str(output),
                       "--attempt-id", "attempt-synthetic", "--source-revision-id", "revision-synthetic",
                       "--report-path", "report.json", "--top-k", "5", "--fake-embedder",
                       "--selected-stream-index", "0",
                       "--provenance", str(provenance), "--ffprobe-executable", "/usr/bin/ffprobe"])
    captured = capsys.readouterr()
    assert status == 0
    assert captured.err == ""
    lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(lines) == 1
    assert json.loads(lines[0])["result_kind"] == "ZERO_MATCH"


def test_real_without_fake_refuses_before_media_or_model_access_in_fresh_process(tmp_path):
    command = [sys.executable, "-m", "vip_fvs.cli", "analyze-local", "--source", str(tmp_path / "unreadable.mp4"),
               "--query", "secret", "--index-root", str(tmp_path / "index"), "--output-root", str(tmp_path / "out"),
               "--attempt-id", "attempt-1", "--source-revision-id", "revision-1", "--report-path", "report.json",
               "--provenance", str(tmp_path / "missing.json"), "--ffprobe-executable", "/usr/bin/ffprobe"]
    environment = os.environ.copy(); environment["PYTHONPATH"] = os.pathsep.join(["src", "experiments", "."])
    completed = subprocess.run(command, cwd=ROOT, env=environment, capture_output=True, text=True, check=False)
    assert completed.returncode == 2
    assert completed.stderr == ""
    lines = [line for line in completed.stdout.splitlines() if line.strip()]
    assert len(lines) == 1
    summary = json.loads(lines[0])
    assert summary["error_code"] == "QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED"


def test_generated_media_cli_publishes_snapshot_bound_multihit_report_and_topk_saturation(tmp_path):
    ffmpeg = "/opt/homebrew/bin/ffmpeg"
    ffprobe = "/opt/homebrew/bin/ffprobe"
    if not Path(ffmpeg).is_file() or not Path(ffprobe).is_file():
        pytest.skip("generated synthetic media verification requires installed FFmpeg/ffprobe")
    source = tmp_path / "synthetic.mp4"
    subprocess.run([ffmpeg, "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=64x64:d=20:r=5",
                    "-an", "-c:v", "mpeg4", str(source)], check=True, capture_output=True)
    measured = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries",
                               "stream=index,time_base", "-of", "json", str(source)],
                              check=True, capture_output=True, text=True)
    stream = json.loads(measured.stdout)["streams"][0]
    timebase_num, timebase_den = map(int, stream["time_base"].split("/"))
    runtime = cli._fake_runtime()
    query = "red frame"
    output = tmp_path / "out"; output.mkdir()
    grant_path = _write_fixture_grant(source, query, output, runtime, revision="revision-generated-synthetic",
                                      timebase_num=timebase_num, timebase_den=timebase_den)
    command = [sys.executable, "-m", "vip_fvs.cli", "analyze-local", "--source", str(source),
               "--query", query, "--index-root", str(tmp_path / "index"), "--output-root", str(output),
               "--attempt-id", "attempt-generated-synthetic", "--source-revision-id", "revision-generated-synthetic",
               "--selected-stream-index", str(stream["index"]), "--report-path", "report.json", "--top-k", "4",
               "--fake-embedder", "--provenance", str(grant_path), "--ffprobe-executable", ffprobe]
    environment = os.environ.copy(); environment["PYTHONPATH"] = os.pathsep.join(["src", "experiments", "."])
    completed = subprocess.run(command, cwd=ROOT, env=environment, capture_output=True, text=True, check=False)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert completed.stderr == ""
    summaries = [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]
    assert len(summaries) == 1
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert compute_core_report_digest(report) == report["report_digest"]
    assert report["result_kind"] == "MATCHES_FOUND"
    assert len(report["matches"]) >= 2
    assert report["source"]["occurrence_id"] == "fixture-occurrence-cli-01"
    assert report["source"]["snapshot_identity"]["evidence_state"] == "SYNTHETIC_VERIFIED"
    assert report["matches"][0]["approx_semantic_location"]["location_kind"] == "POINT"
    exact_position = Fraction(report["matches"][0]["source_pts"] * timebase_num, timebase_den)
    assert report["matches"][0]["approx_semantic_location"]["position_seconds"] == {
        "num": exact_position.numerator, "den": exact_position.denominator,
        "canonical": f"{exact_position.numerator}/{exact_position.denominator}",
    }
    assert report["matches"][0]["timebase"] == {"num": timebase_num, "den": timebase_den}
    assert report["matches"][0]["timing"] == {"evidence_class": "MEASURED", "availability": "OBSERVED"}

    saturated = output / "saturated"; saturated.mkdir()
    saturated_grant = _write_fixture_grant(source, query, saturated, runtime, revision="revision-generated-synthetic",
                                           timebase_num=timebase_num, timebase_den=timebase_den,
                                           occurrence="fixture-occurrence-cli-topk")
    saturated_command = [sys.executable, "-m", "vip_fvs.cli", "analyze-local", "--source", str(source),
                         "--query", query, "--index-root", str(tmp_path / "index-topk"),
                         "--output-root", str(saturated), "--attempt-id", "attempt-generated-topk",
                         "--source-revision-id", "revision-generated-synthetic", "--selected-stream-index", str(stream["index"]),
                         "--report-path", "report.json", "--top-k", "1", "--fake-embedder",
                         "--provenance", str(saturated_grant), "--ffprobe-executable", ffprobe]
    saturated_result = subprocess.run(saturated_command, cwd=ROOT, env=environment, capture_output=True, text=True, check=False)
    assert saturated_result.returncode == 0, saturated_result.stdout + saturated_result.stderr
    saturated_report = json.loads((saturated / "report.json").read_text(encoding="utf-8"))
    assert saturated_report["match_count"] == {"returned": 1, "total_eligible": "NOT_OBSERVED", "total_eligible_state": "NOT_OBSERVED"}
    previous = (output / "report.json").read_bytes()
    collision = subprocess.run(command, cwd=ROOT, env=environment, capture_output=True, text=True, check=False)
    assert collision.returncode in (1, 2)
    assert json.loads(collision.stdout)["error_code"] == "REPORT_OUTPUT_EXISTS"
    assert (output / "report.json").read_bytes() == previous


def test_generated_media_cli_publishes_zero_match_for_empty_injected_query(tmp_path, monkeypatch, capsys):
    ffmpeg = "/opt/homebrew/bin/ffmpeg"
    ffprobe = "/opt/homebrew/bin/ffprobe"
    if not Path(ffmpeg).is_file() or not Path(ffprobe).is_file():
        pytest.skip("generated synthetic media verification requires installed FFmpeg/ffprobe")
    source = tmp_path / "synthetic.mp4"
    subprocess.run([ffmpeg, "-v", "error", "-f", "lavfi", "-i", "color=c=blue:s=64x64:d=2:r=5",
                    "-an", "-c:v", "mpeg4", str(source)], check=True, capture_output=True)
    measured = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries",
                               "stream=index,time_base", "-of", "json", str(source)],
                              check=True, capture_output=True, text=True)
    stream = json.loads(measured.stdout)["streams"][0]
    timebase_num, timebase_den = map(int, stream["time_base"].split("/"))
    runtime = cli._fake_runtime()
    query = "not present"
    output = tmp_path / "out"; output.mkdir()
    grant_path = _write_fixture_grant(source, query, output, runtime, revision="revision-zero-match",
                                      timebase_num=timebase_num, timebase_den=timebase_den)
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
    monkeypatch.setattr(PersistentLocalSemanticIndexEngine, "query", lambda _self, _root, _spec, texts, _embedder, *, top_k: {texts[0]: ()})
    status = cli.main(["analyze-local", "--source", str(source), "--query", query,
                       "--index-root", str(tmp_path / "index"), "--output-root", str(output),
                       "--attempt-id", "attempt-zero", "--source-revision-id", "revision-zero-match",
                       "--selected-stream-index", str(stream["index"]), "--report-path", "report.json",
                       "--top-k", "5", "--fake-embedder", "--provenance", str(grant_path),
                       "--ffprobe-executable", ffprobe])
    captured = capsys.readouterr()
    assert status == 0, captured.out + captured.err
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert report["result_kind"] == "ZERO_MATCH"
    assert report["match_count"] == {"returned": 0, "total_eligible": 0, "total_eligible_state": "OBSERVED"}


@pytest.mark.parametrize(("report_path", "expected"), [("report.json", "REPORT_OUTPUT_EXISTS"), ("../escape.json", "REPORT_OUTPUT_PATH_ESCAPE")])
def test_output_collision_and_escape_refuse_before_source_read(tmp_path, capsys, report_path, expected):
    output = tmp_path / "out"; output.mkdir()
    if report_path == "report.json":
        (output / report_path).write_bytes(b"prior report bytes")
    status = cli.main(["analyze-local", "--source", str(tmp_path / "missing.mp4"), "--query", "q",
                       "--index-root", str(tmp_path / "index"), "--output-root", str(output),
                       "--attempt-id", "attempt-1", "--source-revision-id", "revision-1",
                       "--report-path", report_path, "--fake-embedder", "--provenance", str(tmp_path / "missing.json"),
                       "--ffprobe-executable", "/opt/homebrew/bin/ffprobe"])
    captured = capsys.readouterr()
    assert status in (1, 2)
    assert captured.err == ""
    output_lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(output_lines) == 1
    assert json.loads(output_lines[0])["error_code"] == expected
    if report_path == "report.json":
        assert (output / report_path).read_bytes() == b"prior report bytes"


def _write_pilot_authorization(
    source: Path,
    query: str,
    output: Path,
    model_root: Path,
    index_root: Path,
    runtime: Any,
    *,
    revision: str = "revision-real-cli",
    selected_stream_index: int = 0,
    authorization_id: str = "pilot-auth-cli-01",
    wrong_query: bool = False,
) -> Path:
    from persistent_local_index.model_space import semantic_space_id

    source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
    query_digest = hashlib.sha256(json.dumps(query.strip(), ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()
    if wrong_query:
        query_digest = "f" * 64

    body = {
        "source_path": str(source.resolve()),
        "source_sha256": source_sha,
        "purpose": "developer-local real semantic query analysis",
        "model_root": str(model_root.resolve()),
        "model_revision": runtime.semantic_space.frozen_revision,
        "weights_sha256": runtime.semantic_space.weights_sha256,
        "runtime_root": str(model_root.resolve()),
        "index_root": str(index_root.resolve()),
        "output_root": str(output.resolve()),
        "allowed_stages": ["decode", "embed", "index", "probe", "retrieve"],
        "authorization_id": authorization_id,
        "source_revision_id": revision,
        "query_digest": query_digest,
        "semantic_space_id": semantic_space_id(runtime.semantic_space),
        "model_identity": runtime.semantic_space.model_identity,
        "index_digest": hashlib.sha256(json.dumps(str(index_root.resolve()), sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        "local_only": True,
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        "revoked": False,
        "selected_stream_index": selected_stream_index,
        "policy_digest": "1" * 64,
        "scope_digest": "2" * 64,
    }
    record_digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    body["record_digest"] = record_digest
    path = output / "pilot-authorization.json"
    path.write_text(json.dumps(body, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    return path


def test_real_mode_mixed_fake_and_real_flags_refuses(tmp_path, capsys):
    status = cli.main([
        "analyze-local", "--real-mode", "--fake-embedder",
        "--source", str(tmp_path / "dummy.mp4"), "--query", "test",
        "--index-root", str(tmp_path / "idx"), "--output-root", str(tmp_path / "out"),
        "--attempt-id", "att-1", "--source-revision-id", "rev-1",
        "--report-path", "report.json", "--ffprobe-executable", "/bin/echo",
    ])
    assert status == 2
    captured = capsys.readouterr()
    lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(lines) == 1
    assert json.loads(lines[0])["error_code"] == "FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS"


def test_real_mode_with_provenance_refuses(tmp_path, capsys):
    status = cli.main([
        "analyze-local", "--real-mode",
        "--provenance", str(tmp_path / "fake-grant.json"),
        "--source", str(tmp_path / "dummy.mp4"), "--query", "test",
        "--index-root", str(tmp_path / "idx"), "--output-root", str(tmp_path / "out"),
        "--attempt-id", "att-1", "--source-revision-id", "rev-1",
        "--report-path", "report.json", "--ffprobe-executable", "/bin/echo",
    ])
    assert status == 2
    captured = capsys.readouterr()
    lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(lines) == 1
    assert json.loads(lines[0])["error_code"] == "FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS"


def test_real_mode_missing_required_flags_refuses(tmp_path, capsys):
    status = cli.main([
        "analyze-local", "--real-mode",
        "--source", str(tmp_path / "dummy.mp4"), "--query", "test",
        "--index-root", str(tmp_path / "idx"), "--output-root", str(tmp_path / "out"),
        "--attempt-id", "att-1", "--source-revision-id", "rev-1",
        "--report-path", "report.json", "--ffprobe-executable", "/bin/echo",
    ])
    assert status == 2
    captured = capsys.readouterr()
    lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(lines) == 1
    assert json.loads(lines[0])["error_code"] == "QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED"


def test_real_mode_authorized_cli_dispatch_emits_one_json_summary(tmp_path, monkeypatch, capsys):
    from persistent_local_index.model_space import SemanticSpace
    from vip_fvs.local_semantic import checked_runtime

    source = tmp_path / "real.mp4"
    source.write_bytes(b"authorized real source test bytes")
    output = (tmp_path / "out").resolve()
    output.mkdir()
    model_root = (tmp_path / "model").resolve()
    model_root.mkdir()
    index_root = (tmp_path / "idx").resolve()
    snapshot_root = (tmp_path / "snapshots").resolve()

    space = SemanticSpace("fixture-model", "fixture-rev", "a" * 64, "b" * 64, "c" * 64, "padding=max_length", 2, "float32", "l2")
    runtime = checked_runtime(
        image_embedder=lambda imgs: np.ones((len(imgs), 2), dtype=np.float32),
        text_embedder=lambda texts: np.ones((len(texts), 2), dtype=np.float32),
        semantic_space=space, fake=False, runtime_identity="fixture-model",
    )
    auth_path = _write_pilot_authorization(
        source, "real query", output, model_root, index_root, runtime,
        revision="rev-real-cli-1", selected_stream_index=0,
    )

    monkeypatch.setattr(cli, "_probe_real_analysis_source", lambda *_a, **_k: SimpleNamespace(
        source_path=source, source_locator=str(source),
        source_revision_id="rev-real-cli-1", source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        source_byte_count=source.stat().st_size, selected_stream_index=0,
        timebase_num=1, timebase_den=90000, probe_digest="d" * 64,
    ))
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: runtime)

    outcome = SimpleNamespace(
        report={"stage_status": "SUCCEEDED", "result_kind": "ZERO_MATCH", "runtime_mode": "REAL"},
        report_path=output / "report.json",
        summary={"stage_status": "SUCCEEDED", "result_kind": "ZERO_MATCH"},
    )
    monkeypatch.setattr(cli, "_run_real_core_analysis", lambda _args, _runtime, _probe, _auth, _snapshot: outcome)

    status = cli.main([
        "analyze-local", "--real-mode",
        "--authorization", str(auth_path),
        "--source", str(source), "--query", "real query",
        "--index-root", str(index_root), "--output-root", str(output),
        "--attempt-id", "att-real-1", "--source-revision-id", "rev-real-cli-1",
        "--selected-stream-index", "0",
        "--report-path", "report.json", "--top-k", "5",
        "--model-root", str(model_root), "--model-identity", space.model_identity,
        "--model-revision", space.frozen_revision, "--weights-sha256", space.weights_sha256,
        "--source-snapshot-root", str(snapshot_root),
        "--max-source-bytes", "1048576", "--max-store-bytes", "10485760",
        "--ffprobe-executable", "/bin/echo",
    ])
    assert status == 0
    captured = capsys.readouterr()
    lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(lines) == 1
    summary = json.loads(lines[0])
    assert summary["command"] == "analyze-local"
    assert summary["runtime_mode"] == "REAL"
    assert summary["stage_status"] == "SUCCEEDED"


def test_real_mode_scope_mismatch_refuses(tmp_path, monkeypatch, capsys):
    from persistent_local_index.model_space import SemanticSpace
    from vip_fvs.local_semantic import checked_runtime

    source = tmp_path / "real.mp4"
    source.write_bytes(b"authorized real source test bytes")
    output = (tmp_path / "out").resolve()
    output.mkdir()
    model_root = (tmp_path / "model").resolve()
    model_root.mkdir()
    index_root = (tmp_path / "idx").resolve()
    snapshot_root = (tmp_path / "snapshots").resolve()

    space = SemanticSpace("fixture-model", "fixture-rev", "a" * 64, "b" * 64, "c" * 64, "padding=max_length", 2, "float32", "l2")
    runtime = checked_runtime(
        image_embedder=lambda imgs: np.ones((len(imgs), 2), dtype=np.float32),
        text_embedder=lambda texts: np.ones((len(texts), 2), dtype=np.float32),
        semantic_space=space, fake=False, runtime_identity="fixture-model",
    )
    auth_path = _write_pilot_authorization(
        source, "real query", output, model_root, index_root, runtime,
        revision="rev-real-cli-1", selected_stream_index=0, wrong_query=True,
    )

    monkeypatch.setattr(cli, "_probe_real_analysis_source", lambda *_a, **_k: SimpleNamespace(
        source_path=source, source_locator=str(source),
        source_revision_id="rev-real-cli-1", source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        source_byte_count=source.stat().st_size, selected_stream_index=0,
        timebase_num=1, timebase_den=90000, probe_digest="d" * 64,
    ))
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: runtime)

    status = cli.main([
        "analyze-local", "--real-mode",
        "--authorization", str(auth_path),
        "--source", str(source), "--query", "real query",
        "--index-root", str(index_root), "--output-root", str(output),
        "--attempt-id", "att-real-1", "--source-revision-id", "rev-real-cli-1",
        "--selected-stream-index", "0",
        "--report-path", "report.json", "--top-k", "5",
        "--model-root", str(model_root), "--model-identity", space.model_identity,
        "--model-revision", space.frozen_revision, "--weights-sha256", space.weights_sha256,
        "--source-snapshot-root", str(snapshot_root),
        "--max-source-bytes", "1048576", "--max-store-bytes", "10485760",
        "--ffprobe-executable", "/bin/echo",
    ])
    assert status == 2
    assert not (output / "report.json").exists()
    captured = capsys.readouterr()
    lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(lines) == 1
    assert json.loads(lines[0])["error_code"] == "QUERY_ANALYSIS_QUERY_DIGEST_SCOPE_MISMATCH"
