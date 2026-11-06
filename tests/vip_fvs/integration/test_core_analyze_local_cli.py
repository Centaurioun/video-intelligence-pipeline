from __future__ import annotations

import json
import hashlib
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs import cli


ROOT = Path(__file__).resolve().parents[3]


def test_analyze_local_help_and_parser(capsys):
    with pytest.raises(SystemExit) as exited:
        cli.main(["analyze-local", "--help"])
    assert exited.value.code == 0
    help_text = capsys.readouterr().out
    for flag in ("--source", "--query", "--index-root", "--output-root", "--attempt-id", "--source-revision-id", "--report-path", "--top-k", "--fake-embedder"):
        assert flag in help_text
    assert "prepare-real" in cli._parser().format_help()


def test_synthetic_cli_dispatch_emits_one_json_summary(tmp_path, monkeypatch, capsys):
    source = tmp_path / "fixture.mp4"; source.write_bytes(b"generated synthetic bytes")
    provenance = tmp_path / "fixture.provenance.json"; provenance.write_text("{}", encoding="utf-8")
    output = tmp_path / "output"; output.mkdir()
    outcome = SimpleNamespace(report={"stage_status": "SUCCEEDED", "result_kind": "ZERO_MATCH"},
                              report_path=output / "report.json",
                              summary={"stage_status": "SUCCEEDED", "result_kind": "ZERO_MATCH"})
    monkeypatch.setattr(cli, "_fixture_provenance", lambda *_: None)
    monkeypatch.setattr(cli, "_probe_synthetic_analysis_source", lambda *_: SimpleNamespace())
    monkeypatch.setattr(cli, "_product_runtime", lambda *_a, **_k: (SimpleNamespace(fake=True), None))
    monkeypatch.setattr(cli, "_run_core_analysis", lambda _args, _runtime, _probe: outcome)
    status = cli.main(["analyze-local", "--source", str(source), "--query", "a query",
                       "--index-root", str(tmp_path / "index"), "--output-root", str(output),
                       "--attempt-id", "attempt-synthetic", "--source-revision-id", "revision-synthetic",
                       "--report-path", "report.json", "--top-k", "5", "--fake-embedder",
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
    assert completed.returncode == 1
    assert completed.stderr == ""
    lines = [line for line in completed.stdout.splitlines() if line.strip()]
    assert len(lines) == 1
    summary = json.loads(lines[0])
    assert summary["error_code"] == "QUERY_ANALYSIS_REAL_SCOPE_NOT_AUTHORIZED"


def test_generated_media_cli_fails_closed_when_index_drops_source_revision(tmp_path):
    ffmpeg = "/opt/homebrew/bin/ffmpeg"
    ffprobe = "/opt/homebrew/bin/ffprobe"
    if not Path(ffmpeg).is_file() or not Path(ffprobe).is_file():
        pytest.skip("generated synthetic media verification requires installed FFmpeg/ffprobe")
    source = tmp_path / "synthetic.mp4"
    subprocess.run([ffmpeg, "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=64x64:d=2:r=5",
                    "-an", "-c:v", "mpeg4", str(source)], check=True, capture_output=True)
    provenance = tmp_path / "source-provenance.json"
    provenance.write_text(json.dumps({"source_kind": "synthetic",
                                      "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                                      "generator": "ffmpeg-lavfi-color"}, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    output = tmp_path / "out"; output.mkdir()
    command = [sys.executable, "-m", "vip_fvs.cli", "analyze-local", "--source", str(source),
               "--query", "red frame", "--index-root", str(tmp_path / "index"), "--output-root", str(output),
               "--attempt-id", "attempt-generated-synthetic", "--source-revision-id", "revision-generated-synthetic",
               "--report-path", "report.json", "--fake-embedder", "--provenance", str(provenance),
               "--ffprobe-executable", ffprobe]
    environment = os.environ.copy(); environment["PYTHONPATH"] = os.pathsep.join(["src", "experiments", "."])
    completed = subprocess.run(command, cwd=ROOT, env=environment, capture_output=True, text=True, check=False)
    assert completed.returncode == 1
    assert completed.stderr == ""
    summaries = [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]
    assert len(summaries) == 1
    assert summaries[0]["error_code"] == "SOURCE_SCOPE_UNPROVABLE"
    assert not (output / "report.json").exists()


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
    assert status == 1
    assert captured.err == ""
    output_lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(output_lines) == 1
    assert json.loads(output_lines[0])["error_code"] == expected
    if report_path == "report.json":
        assert (output / report_path).read_bytes() == b"prior report bytes"
