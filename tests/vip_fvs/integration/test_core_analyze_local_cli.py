from __future__ import annotations

import json
import hashlib
from fractions import Fraction
import os
import shutil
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
    ffmpeg = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    ffprobe = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"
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
    ffmpeg = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    ffprobe = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"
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
                       "--ffprobe-executable", shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"])
    captured = capsys.readouterr()
    assert status in (1, 2)
    assert captured.err == ""
    output_lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(output_lines) == 1
    assert json.loads(output_lines[0])["error_code"] == expected
    if report_path == "report.json":
        assert (output / report_path).read_bytes() == b"prior report bytes"


def _write_synthetic_model_bundle(
    model_root: Path,
    *,
    model_identity: str = "google/siglip-base-patch16-224",
    model_revision: str = "9f23a10b" * 5,
    weights_bytes: bytes = b"synthetic-siglip-v1-weights-header\0",
):
    from persistent_local_index.local_model import LocalModelSpec
    from persistent_local_index.model_space import (
        EMBEDDING_DIM, EMBEDDING_DTYPE, TEXT_PREPROCESSING_CONTRACT,
        SemanticSpace, digest_image_preprocessing_assets, digest_processor_assets,
    )

    model_root.mkdir(parents=True, exist_ok=True)
    weights_path = model_root / "model.safetensors"
    weights_path.write_bytes(weights_bytes)
    weights_sha256 = hashlib.sha256(weights_bytes).hexdigest()
    (model_root / "revision.txt").write_text(f"{model_revision}\n", encoding="utf-8")
    processor_files = {
        "config.json": b'{"model_type":"siglip"}\n',
        "preprocessor_config.json": b'{"size":{"height":224,"width":224}}\n',
        "tokenizer.json": b'{"version":"1.0"}\n',
        "tokenizer_config.json": b'{"model_max_length":64}\n',
        "special_tokens_map.json": b'{"eos_token":"</s>"}\n',
        "spiece.model": b"synthetic-spiece-model-bytes",
    }
    for name, content in processor_files.items():
        (model_root / name).write_bytes(content)

    processor_digest = digest_processor_assets(model_root)
    image_digest = digest_image_preprocessing_assets(model_root)
    spec = LocalModelSpec(
        model_root=model_root.resolve(),
        weights_sha256=weights_sha256,
        processor_digest=processor_digest,
        frozen_revision=model_revision,
        device="cpu",
        offline_only=True,
    )
    space = SemanticSpace(
        model_identity=model_identity,
        frozen_revision=model_revision,
        weights_sha256=weights_sha256,
        processor_digest=processor_digest,
        image_preprocessing_digest=image_digest,
        text_preprocessing_contract=TEXT_PREPROCESSING_CONTRACT,
        embedding_dim=EMBEDDING_DIM,
        dtype=EMBEDDING_DTYPE,
        normalization="l2",
    )
    return spec, space


def _install_real_mode_guards(monkeypatch, source_path: Path, model_root: Path):
    """Spy on all 4 access classes AFTER fixture setup without masking legitimate fixture reads."""
    import persistent_local_index.embedding as embedding_mod
    import persistent_local_index.model_space as model_space_mod
    from vip_fvs import core_report
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
    from vip_fvs.source_snapshot import SourceSnapshotStore

    expected_source_sha = hashlib.sha256(source_path.read_bytes()).hexdigest()
    expected_source_size = source_path.stat().st_size

    events = {
        "source_reads": 0,
        "snapshot_captures": 0,
        "probe_calls": 0,
        "probe_stream_indices": [],
        "model_asset_digest_calls": 0,
        "model_loads": 0,
        "analysis_calls": 0,
        "analysis_stream_indices": [],
        "index_calls": 0,
        "report_publishes": 0,
    }
    resolved_source = source_path.resolve(strict=False)
    resolved_model_root = model_root.resolve(strict=False)

    orig_open = Path.open

    def guarded_open(self, mode="r", *args, **kwargs):
        target = self.resolve(strict=False)
        if target == resolved_source and "w" not in str(mode) and "x" not in str(mode):
            events["source_reads"] += 1
        elif target.parent == resolved_model_root:
            events["model_asset_digest_calls"] += 1
        return orig_open(self, mode, *args, **kwargs)

    orig_read_bytes = Path.read_bytes

    def guarded_read_bytes(self):
        target = self.resolve(strict=False)
        if target == resolved_source:
            events["source_reads"] += 1
        elif target.parent == resolved_model_root:
            events["model_asset_digest_calls"] += 1
        return orig_read_bytes(self)

    monkeypatch.setattr(Path, "open", guarded_open)
    monkeypatch.setattr(Path, "read_bytes", guarded_read_bytes)

    orig_digest_proc = model_space_mod.digest_processor_assets

    def spied_digest_proc(root, *args, **kwargs):
        events["model_asset_digest_calls"] += 1
        return orig_digest_proc(root, *args, **kwargs)

    monkeypatch.setattr(model_space_mod, "digest_processor_assets", spied_digest_proc)

    orig_capture = SourceSnapshotStore.capture

    def spied_capture(self, src, *args, **kwargs):
        events["snapshot_captures"] += 1
        return orig_capture(self, src, *args, **kwargs)

    monkeypatch.setattr(SourceSnapshotStore, "capture", spied_capture)

    def spied_probe(_args, snapshot_path, *, source_locator, selected_stream_index=None):
        events["probe_calls"] += 1
        events["probe_stream_indices"].append(selected_stream_index)
        return SimpleNamespace(
            source_path=snapshot_path,
            source_locator=source_locator,
            source_revision_id=_args.source_revision_id,
            source_sha256=expected_source_sha,
            source_byte_count=expected_source_size,
            selected_stream_index=selected_stream_index,
            timebase_num=1,
            timebase_den=90000,
            probe_digest="d" * 64,
        )

    monkeypatch.setattr(cli, "_probe_real_analysis_source", spied_probe)

    def spied_load_session(checked_root, weights_sha256, *, device="cpu"):
        events["model_loads"] += 1
        return SimpleNamespace(model_root=checked_root, weights_sha256=weights_sha256, device=device)

    monkeypatch.setattr(embedding_mod, "load_session", spied_load_session)
    monkeypatch.setattr(PersistentLocalSemanticIndexEngine, "index_source", lambda *_a, **_k: events.__setitem__("index_calls", events["index_calls"] + 1) or SimpleNamespace(indexed=0, skipped=0, reused=0, failed=1))
    monkeypatch.setattr(PersistentLocalSemanticIndexEngine, "query", lambda *_a, **_k: events.__setitem__("index_calls", events["index_calls"] + 1) or {})
    orig_publish = core_report.publish_core_semantic_report

    def spied_publish(*args, **kwargs):
        events["report_publishes"] += 1
        return orig_publish(*args, **kwargs)

    monkeypatch.setattr(core_report, "publish_core_semantic_report", spied_publish)
    return events


def _write_pilot_authorization(
    source: Path,
    query: str,
    output: Path,
    model_root: Path,
    index_root: Path,
    runtime: Any,
    *,
    revision: str = "revision-real-cli",
    selected_stream_index: int | None = 0,
    authorization_id: str = "pilot-auth-cli-01",
    wrong_query: bool = False,
    revoked: bool = False,
    expires_at: str | None = None,
    allowed_stages: list[str] | None = None,
    drop_extended_fields: bool = False,
    overrides: dict[str, Any] | None = None,
) -> Path:
    from persistent_local_index.model_space import semantic_space_id

    space = getattr(runtime, "semantic_space", runtime)
    source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
    query_digest = hashlib.sha256(json.dumps(query.strip(), ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()
    if wrong_query:
        query_digest = "f" * 64

    body: dict[str, Any] = {
        "source_path": str(source.resolve()),
        "source_sha256": source_sha,
        "purpose": "developer-local real semantic query analysis",
        "model_root": str(model_root.resolve()),
        "model_revision": space.frozen_revision,
        "weights_sha256": space.weights_sha256,
        "runtime_root": str(model_root.resolve()),
        "index_root": str(index_root.resolve()),
        "output_root": str(output.resolve()),
        "allowed_stages": list(allowed_stages) if allowed_stages is not None else ["decode", "embed", "index", "probe", "retrieve"],
    }
    if not drop_extended_fields:
        body.update({
            "authorization_id": authorization_id,
            "source_revision_id": revision,
            "query_digest": query_digest,
            "semantic_space_id": semantic_space_id(space),
            "model_identity": space.model_identity,
            "index_digest": hashlib.sha256(json.dumps(str(index_root.resolve()), sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
            "local_only": True,
            "expires_at": expires_at or (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
            "revoked": revoked,
            "selected_stream_index": selected_stream_index,
            "policy_digest": "1" * 64,
            "scope_digest": "2" * 64,
        })
        if overrides:
            body.update(overrides)
        record_digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
        body["record_digest"] = record_digest
    elif overrides:
        body.update(overrides)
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


def _real_cli_argv(
    *,
    auth_path: Path,
    source: Path,
    query: str,
    index_root: Path,
    output: Path,
    model_root: Path,
    space: Any,
    snapshot_root: Path,
    source_revision_id: str = "rev-real-cli-1",
    selected_stream_index: int | None = 0,
) -> list[str]:
    argv = [
        "analyze-local", "--real-mode",
        "--authorization", str(auth_path),
        "--source", str(source), "--query", query,
        "--index-root", str(index_root), "--output-root", str(output),
        "--attempt-id", "att-real-1", "--source-revision-id", source_revision_id,
        "--report-path", "report.json", "--top-k", "5",
        "--model-root", str(model_root), "--model-identity", space.model_identity,
        "--model-revision", space.frozen_revision, "--weights-sha256", space.weights_sha256,
        "--source-snapshot-root", str(snapshot_root),
        "--max-source-bytes", "1048576", "--max-store-bytes", "10485760",
        "--ffprobe-executable", "/bin/echo",
    ]
    if selected_stream_index is not None:
        argv.extend(["--selected-stream-index", str(selected_stream_index)])
    return argv


def test_real_mode_authorized_cli_dispatch_emits_one_json_summary(tmp_path, monkeypatch, capsys):
    source = tmp_path / "real.mp4"
    source.write_bytes(b"authorized real source test bytes")
    output = (tmp_path / "out").resolve()
    output.mkdir()
    model_root = (tmp_path / "model").resolve()
    index_root = (tmp_path / "idx").resolve()
    snapshot_root = (tmp_path / "snapshots").resolve()

    _, space = _write_synthetic_model_bundle(model_root)
    auth_path = _write_pilot_authorization(
        source, "real query", output, model_root, index_root, space,
        revision="rev-real-cli-1", selected_stream_index=0,
    )
    events = _install_real_mode_guards(monkeypatch, source, model_root)

    outcome = SimpleNamespace(
        report={"stage_status": "SUCCEEDED", "result_kind": "ZERO_MATCH", "runtime_mode": "REAL"},
        report_path=output / "report.json",
        summary={"stage_status": "SUCCEEDED", "result_kind": "ZERO_MATCH"},
    )

    def spied_core(_args, _runtime, _probe, _auth, _snapshot, *, selected_stream_index=None):
        events["analysis_calls"] += 1
        events["analysis_stream_indices"].append(selected_stream_index)
        return outcome

    monkeypatch.setattr(cli, "_run_real_core_analysis", spied_core)

    status = cli.main(_real_cli_argv(
        auth_path=auth_path, source=source, query="real query", index_root=index_root,
        output=output, model_root=model_root, space=space, snapshot_root=snapshot_root,
        selected_stream_index=0,
    ))
    assert status == 0
    assert events["model_asset_digest_calls"] >= 1
    assert events["snapshot_captures"] == 1
    assert events["probe_calls"] == 1
    assert events["model_loads"] == 1
    assert events["analysis_calls"] == 1
    captured = capsys.readouterr()
    lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(lines) == 1
    summary = json.loads(lines[0])
    assert summary["command"] == "analyze-local"
    assert summary["runtime_mode"] == "REAL"
    assert summary["stage_status"] == "SUCCEEDED"


def test_real_mode_inherits_selected_stream_index_from_authorization_when_cli_omits_flag(tmp_path, monkeypatch, capsys):
    source = tmp_path / "real.mp4"
    source.write_bytes(b"authorized real source test bytes")
    output = (tmp_path / "out").resolve()
    output.mkdir()
    model_root = (tmp_path / "model").resolve()
    index_root = (tmp_path / "idx").resolve()
    snapshot_root = (tmp_path / "snapshots").resolve()

    _, space = _write_synthetic_model_bundle(model_root)
    auth_path = _write_pilot_authorization(
        source, "real query", output, model_root, index_root, space,
        revision="rev-real-cli-1", selected_stream_index=2,
    )
    events = _install_real_mode_guards(monkeypatch, source, model_root)

    outcome = SimpleNamespace(
        report={"stage_status": "SUCCEEDED", "result_kind": "ZERO_MATCH", "runtime_mode": "REAL"},
        report_path=output / "report.json",
        summary={"stage_status": "SUCCEEDED", "result_kind": "ZERO_MATCH"},
    )

    def spied_core(_args, _runtime, _probe, _auth, _snapshot, *, selected_stream_index=None):
        events["analysis_calls"] += 1
        events["analysis_stream_indices"].append(selected_stream_index)
        return outcome

    monkeypatch.setattr(cli, "_run_real_core_analysis", spied_core)

    status = cli.main(_real_cli_argv(
        auth_path=auth_path, source=source, query="real query", index_root=index_root,
        output=output, model_root=model_root, space=space, snapshot_root=snapshot_root,
        selected_stream_index=None,
    ))
    assert status == 0
    assert events["probe_stream_indices"] == [2]
    assert events["analysis_stream_indices"] == [2]
    assert events["model_loads"] == 1


def _assert_no_execution_side_effects(events: dict[str, Any], snapshot_root: Path, output: Path) -> None:
    assert events["source_reads"] == 0
    assert events["snapshot_captures"] == 0
    assert not snapshot_root.exists()
    assert events["probe_calls"] == 0
    assert events["model_loads"] == 0
    assert events["analysis_calls"] == 0
    assert events["index_calls"] == 0
    assert events["report_publishes"] == 0
    assert not (output / "report.json").exists()


def test_real_mode_scope_mismatch_refuses(tmp_path, monkeypatch, capsys):
    source = tmp_path / "real.mp4"
    source.write_bytes(b"authorized real source test bytes")
    output = (tmp_path / "out").resolve()
    output.mkdir()
    model_root = (tmp_path / "model").resolve()
    index_root = (tmp_path / "idx").resolve()
    snapshot_root = (tmp_path / "snapshots").resolve()

    _, space = _write_synthetic_model_bundle(model_root)
    auth_path = _write_pilot_authorization(
        source, "real query", output, model_root, index_root, space,
        revision="rev-real-cli-1", selected_stream_index=0, wrong_query=True,
    )
    events = _install_real_mode_guards(monkeypatch, source, model_root)

    status = cli.main(_real_cli_argv(
        auth_path=auth_path, source=source, query="real query", index_root=index_root,
        output=output, model_root=model_root, space=space, snapshot_root=snapshot_root,
        selected_stream_index=0,
    ))
    assert status == 2
    assert events["model_asset_digest_calls"] == 0
    _assert_no_execution_side_effects(events, snapshot_root, output)
    captured = capsys.readouterr()
    lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(lines) == 1
    assert json.loads(lines[0])["error_code"] == "QUERY_ANALYSIS_QUERY_DIGEST_SCOPE_MISMATCH"


@pytest.mark.parametrize(
    ("case_name", "expected_code"),
    [
        ("revoked", "QUERY_ANALYSIS_AUTHORIZATION_REVOKED"),
        ("expired", "QUERY_ANALYSIS_AUTHORIZATION_EXPIRED"),
        ("base_envelope", "QUERY_ANALYSIS_EXACT_SCOPE_REQUIRED"),
        ("missing_retrieve", "QUERY_ANALYSIS_OPERATION_SCOPE_MISMATCH"),
        ("includes_refine", "QUERY_ANALYSIS_OPERATION_SCOPE_MISMATCH"),
        ("missing_stream", "QUERY_ANALYSIS_STREAM_SCOPE_REQUIRED"),
        ("wrong_stream", "QUERY_ANALYSIS_STREAM_SCOPE_MISMATCH"),
        ("wrong_source_path", "QUERY_ANALYSIS_SOURCE_PATH_SCOPE_MISMATCH"),
        ("wrong_source_revision", "QUERY_ANALYSIS_SOURCE_REVISION_SCOPE_MISMATCH"),
        ("wrong_model_root", "QUERY_ANALYSIS_MODEL_ROOT_SCOPE_MISMATCH"),
        ("wrong_model_identity", "QUERY_ANALYSIS_MODEL_IDENTITY_SCOPE_MISMATCH"),
        ("wrong_model_revision", "QUERY_ANALYSIS_MODEL_REVISION_SCOPE_MISMATCH"),
        ("wrong_weights_sha256", "QUERY_ANALYSIS_WEIGHTS_DIGEST_SCOPE_MISMATCH"),
        ("wrong_index_root", "QUERY_ANALYSIS_INDEX_ROOT_SCOPE_MISMATCH"),
        ("wrong_index_digest", "QUERY_ANALYSIS_INDEX_DIGEST_MISMATCH"),
        ("wrong_output_root", "QUERY_ANALYSIS_OUTPUT_ROOT_SCOPE_MISMATCH"),
    ],
)
def test_real_mode_gate1_preflight_refusals_prevent_model_hashing_and_execution(
    tmp_path, monkeypatch, capsys, case_name: str, expected_code: str,
):
    from persistent_local_index.model_space import SemanticSpace

    source = tmp_path / "real.mp4"
    source.write_bytes(b"protected real video payload")
    alt_source = tmp_path / "other.mp4"
    alt_source.write_bytes(b"other source bytes")
    output = (tmp_path / "out").resolve()
    output.mkdir()
    other_output = (tmp_path / "other-out").resolve()
    other_output.mkdir()
    model_root = (tmp_path / "model").resolve()
    other_model_root = (tmp_path / "other-model").resolve()
    index_root = (tmp_path / "idx").resolve()
    other_index_root = (tmp_path / "other-idx").resolve()
    snapshot_root = (tmp_path / "snapshots").resolve()

    _, space = _write_synthetic_model_bundle(model_root)
    auth_kwargs: dict[str, Any] = {"revision": "rev-real-cli-1", "selected_stream_index": 0}
    cli_source = source
    cli_source_rev = "rev-real-cli-1"
    cli_stream: int | None = 0
    cli_model_root = model_root
    cli_space = space
    cli_index_root = index_root
    cli_output = output

    if case_name == "revoked":
        auth_kwargs["revoked"] = True
    elif case_name == "expired":
        auth_kwargs["expires_at"] = "2020-01-01T00:00:00+00:00"
    elif case_name == "base_envelope":
        auth_kwargs["drop_extended_fields"] = True
    elif case_name == "missing_retrieve":
        auth_kwargs["allowed_stages"] = ["decode", "embed", "index", "probe"]
    elif case_name == "includes_refine":
        auth_kwargs["allowed_stages"] = ["decode", "embed", "index", "probe", "retrieve", "refine"]
    elif case_name == "missing_stream":
        auth_kwargs["selected_stream_index"] = None
        cli_stream = None
    elif case_name == "wrong_stream":
        cli_stream = 1
    elif case_name == "wrong_source_path":
        cli_source = alt_source
    elif case_name == "wrong_source_revision":
        cli_source_rev = "rev-other"
    elif case_name == "wrong_model_root":
        cli_model_root = other_model_root
    elif case_name == "wrong_model_identity":
        cli_space = SemanticSpace(
            "wrong/model-identity", space.frozen_revision, space.weights_sha256,
            space.processor_digest, space.image_preprocessing_digest,
            space.text_preprocessing_contract, space.embedding_dim, space.dtype, space.normalization,
        )
    elif case_name == "wrong_model_revision":
        cli_space = SemanticSpace(
            space.model_identity, "0123abcd" * 5, space.weights_sha256,
            space.processor_digest, space.image_preprocessing_digest,
            space.text_preprocessing_contract, space.embedding_dim, space.dtype, space.normalization,
        )
    elif case_name == "wrong_weights_sha256":
        cli_space = SemanticSpace(
            space.model_identity, space.frozen_revision, "e" * 64,
            space.processor_digest, space.image_preprocessing_digest,
            space.text_preprocessing_contract, space.embedding_dim, space.dtype, space.normalization,
        )
    elif case_name == "wrong_index_root":
        cli_index_root = other_index_root
    elif case_name == "wrong_index_digest":
        auth_kwargs["overrides"] = {"index_digest": "0" * 64}
    elif case_name == "wrong_output_root":
        cli_output = other_output

    auth_path = _write_pilot_authorization(
        source, "real query", output, model_root, index_root, space, **auth_kwargs,
    )
    events = _install_real_mode_guards(monkeypatch, source, model_root)

    status = cli.main(_real_cli_argv(
        auth_path=auth_path, source=cli_source, query="real query", index_root=cli_index_root,
        output=cli_output, model_root=cli_model_root, space=cli_space, snapshot_root=snapshot_root,
        source_revision_id=cli_source_rev, selected_stream_index=cli_stream,
    ))
    assert status == 2
    assert events["model_asset_digest_calls"] == 0
    _assert_no_execution_side_effects(events, snapshot_root, cli_output)
    _assert_no_execution_side_effects(events, snapshot_root, output)
    captured = capsys.readouterr()
    lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(lines) == 1
    assert json.loads(lines[0])["error_code"] == expected_code


def test_real_mode_gate2_rejects_modified_model_weights_before_source_or_model_load(tmp_path, monkeypatch, capsys):
    source = tmp_path / "real.mp4"
    source.write_bytes(b"protected real video payload")
    output = (tmp_path / "out").resolve()
    output.mkdir()
    model_root = (tmp_path / "model").resolve()
    index_root = (tmp_path / "idx").resolve()
    snapshot_root = (tmp_path / "snapshots").resolve()

    _, space = _write_synthetic_model_bundle(model_root)
    auth_path = _write_pilot_authorization(
        source, "real query", output, model_root, index_root, space,
        revision="rev-real-cli-1", selected_stream_index=0,
    )
    # Tamper on-disk weights AFTER authorization creation so Gate 1 passes and Gate 2 catches byte tampering.
    (model_root / "model.safetensors").write_bytes(b"tampered-weights-payload")
    events = _install_real_mode_guards(monkeypatch, source, model_root)

    status = cli.main(_real_cli_argv(
        auth_path=auth_path, source=source, query="real query", index_root=index_root,
        output=output, model_root=model_root, space=space, snapshot_root=snapshot_root,
        selected_stream_index=0,
    ))
    assert status == 2
    assert events["model_asset_digest_calls"] >= 1
    _assert_no_execution_side_effects(events, snapshot_root, output)
    captured = capsys.readouterr()
    lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(lines) == 1
    assert json.loads(lines[0])["error_code"] == "MODEL_WEIGHTS_DIGEST_MISMATCH"


def test_real_mode_gate2_rejects_processor_or_semantic_space_mismatch_before_source_or_model_load(
    tmp_path, monkeypatch, capsys,
):
    source = tmp_path / "real.mp4"
    source.write_bytes(b"protected real video payload")
    output = (tmp_path / "out").resolve()
    output.mkdir()
    model_root = (tmp_path / "model").resolve()
    index_root = (tmp_path / "idx").resolve()
    snapshot_root = (tmp_path / "snapshots").resolve()

    _, space = _write_synthetic_model_bundle(model_root)
    auth_path = _write_pilot_authorization(
        source, "real query", output, model_root, index_root, space,
        revision="rev-real-cli-1", selected_stream_index=0,
    )
    # Modify on-disk processor config AFTER authorization so Gate 1 passes, validate_local_model derives the real
    # processor_digest, and full Gate 2 catches that SemanticSpace diverges from auth.semantic_space_id.
    (model_root / "preprocessor_config.json").write_bytes(b'{"size":{"height":384,"width":384}}\n')
    events = _install_real_mode_guards(monkeypatch, source, model_root)

    status = cli.main(_real_cli_argv(
        auth_path=auth_path, source=source, query="real query", index_root=index_root,
        output=output, model_root=model_root, space=space, snapshot_root=snapshot_root,
        selected_stream_index=0,
    ))
    assert status == 2
    assert events["model_asset_digest_calls"] >= 1
    _assert_no_execution_side_effects(events, snapshot_root, output)
    captured = capsys.readouterr()
    lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(lines) == 1
    assert json.loads(lines[0])["error_code"] == "QUERY_ANALYSIS_SEMANTIC_SPACE_SCOPE_MISMATCH"


def test_real_mode_gate2_rejects_claimed_semantic_space_mismatch_without_self_comparison(
    tmp_path, monkeypatch, capsys,
):
    source = tmp_path / "real.mp4"
    source.write_bytes(b"protected real video payload")
    output = (tmp_path / "out").resolve()
    output.mkdir()
    model_root = (tmp_path / "model").resolve()
    index_root = (tmp_path / "idx").resolve()
    snapshot_root = (tmp_path / "snapshots").resolve()

    _, space = _write_synthetic_model_bundle(model_root)
    auth_path = _write_pilot_authorization(
        source, "real query", output, model_root, index_root, space,
        revision="rev-real-cli-1", selected_stream_index=0,
        overrides={"semantic_space_id": "0" * 64},
    )
    events = _install_real_mode_guards(monkeypatch, source, model_root)

    status = cli.main(_real_cli_argv(
        auth_path=auth_path, source=source, query="real query", index_root=index_root,
        output=output, model_root=model_root, space=space, snapshot_root=snapshot_root,
        selected_stream_index=0,
    ))
    assert status == 2
    assert events["model_asset_digest_calls"] >= 1
    _assert_no_execution_side_effects(events, snapshot_root, output)
    captured = capsys.readouterr()
    lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(lines) == 1
    assert json.loads(lines[0])["error_code"] == "QUERY_ANALYSIS_SEMANTIC_SPACE_SCOPE_MISMATCH"


def test_real_mode_gate3_source_digest_mismatch_refuses_before_probe_or_model_load(
    tmp_path, monkeypatch, capsys,
):
    source = tmp_path / "real.mp4"
    source.write_bytes(b"original authorized source bytes")
    output = (tmp_path / "out").resolve()
    output.mkdir()
    model_root = (tmp_path / "model").resolve()
    index_root = (tmp_path / "idx").resolve()
    snapshot_root = (tmp_path / "snapshots").resolve()

    _, space = _write_synthetic_model_bundle(model_root)
    auth_path = _write_pilot_authorization(
        source, "real query", output, model_root, index_root, space,
        revision="rev-real-cli-1", selected_stream_index=0,
    )
    # Modify source bytes AFTER authorization so Gate 1 & Gate 2 pass and Gate 3 detects content mismatch.
    source.write_bytes(b"mutated source video bytes")
    events = _install_real_mode_guards(monkeypatch, source, model_root)

    status = cli.main(_real_cli_argv(
        auth_path=auth_path, source=source, query="real query", index_root=index_root,
        output=output, model_root=model_root, space=space, snapshot_root=snapshot_root,
        selected_stream_index=0,
    ))
    assert status == 2
    assert events["model_asset_digest_calls"] >= 1
    assert events["snapshot_captures"] == 1
    assert events["probe_calls"] == 0
    assert events["model_loads"] == 0
    assert events["analysis_calls"] == 0
    assert events["index_calls"] == 0
    assert events["report_publishes"] == 0
    assert not (output / "report.json").exists()
    captured = capsys.readouterr()
    lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(lines) == 1
    assert json.loads(lines[0])["error_code"] == "SOURCE_DIGEST_MISMATCH"


@pytest.mark.parametrize("overrides,expected_code", [
    ({"query": "   "}, "QUERY_REQUIRED"),
    ({"attempt_id": "   "}, "SOURCE_REVISION_OR_ATTEMPT_REQUIRED"),
])
def test_analyze_local_real_mode_rejects_invalid_request_inputs_before_auth_read(
    tmp_path, capsys, overrides, expected_code,
):
    source = tmp_path / "real.mp4"
    source.write_bytes(b"source bytes")
    output = (tmp_path / "out").resolve()
    output.mkdir()
    model_root = (tmp_path / "model").resolve()
    index_root = (tmp_path / "idx").resolve()
    snapshot_root = (tmp_path / "snapshots").resolve()
    _, space = _write_synthetic_model_bundle(model_root)
    missing_auth = tmp_path / "does-not-exist-auth.json"
    argv = _real_cli_argv(
        auth_path=missing_auth, source=source, query=overrides.get("query", "real query"),
        index_root=index_root, output=output, model_root=model_root, space=space,
        snapshot_root=snapshot_root, selected_stream_index=0,
    )
    if "attempt_id" in overrides:
        idx = argv.index("--attempt-id") + 1
        argv[idx] = overrides["attempt_id"]
    status = cli.main(argv)
    assert status == 2
    captured = capsys.readouterr()
    lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(lines) == 1
    payload = json.loads(lines[0])
    assert payload["command"] == "analyze-local"
    assert payload["error_code"] == expected_code


def test_analyze_local_rejects_non_positive_top_k_at_parser(tmp_path):
    source = tmp_path / "real.mp4"
    source.write_bytes(b"source bytes")
    output = (tmp_path / "out").resolve()
    output.mkdir()
    model_root = (tmp_path / "model").resolve()
    _, space = _write_synthetic_model_bundle(model_root)
    argv = _real_cli_argv(
        auth_path=tmp_path / "missing-auth.json", source=source, query="real query",
        index_root=tmp_path / "idx", output=output, model_root=model_root, space=space,
        snapshot_root=tmp_path / "snapshots", selected_stream_index=0,
    )
    argv[argv.index("--top-k") + 1] = "0"
    with pytest.raises(SystemExit) as exc:
        cli.main(argv)
    assert exc.value.code == 2


def test_analyze_local_real_mode_rejects_symlink_source_before_auth_read(tmp_path, capsys):
    target = tmp_path / "target.mp4"
    target.write_bytes(b"source bytes")
    link = tmp_path / "link.mp4"
    link.symlink_to(target)
    output = (tmp_path / "out").resolve()
    output.mkdir()
    model_root = (tmp_path / "model").resolve()
    index_root = (tmp_path / "idx").resolve()
    snapshot_root = (tmp_path / "snapshots").resolve()
    _, space = _write_synthetic_model_bundle(model_root)
    status = cli.main(_real_cli_argv(
        auth_path=tmp_path / "missing-auth.json", source=link, query="real query",
        index_root=index_root, output=output, model_root=model_root, space=space,
        snapshot_root=snapshot_root, selected_stream_index=0,
    ))
    assert status == 2
    payload = json.loads(capsys.readouterr().out.strip())
    assert payload["error_code"] == "LOCAL_SOURCE_SYMLINK_REFUSED"


def test_handle_analyze_local_helper_dispatches_real_mode(tmp_path, monkeypatch, capsys):
    assert hasattr(cli, "_handle_analyze_local")
    source = tmp_path / "real.mp4"
    source.write_bytes(b"authorized source bytes")
    output = (tmp_path / "out").resolve()
    output.mkdir()
    model_root = (tmp_path / "model").resolve()
    index_root = (tmp_path / "idx").resolve()
    snapshot_root = (tmp_path / "snapshots").resolve()
    _, space = _write_synthetic_model_bundle(model_root)
    auth_path = _write_pilot_authorization(
        source, "real query", output, model_root, index_root, space,
        revision="rev-real-cli-1", selected_stream_index=0,
    )
    events = _install_real_mode_guards(monkeypatch, source, model_root)
    monkeypatch.setattr(
        cli,
        "_run_real_core_analysis",
        lambda *_a, **_kw: SimpleNamespace(
            report_path=output / "report.json",
            summary={"stage_status": "SUCCEEDED", "result_kind": "ZERO_MATCH"},
        ),
    )
    args = cli._parser().parse_args(_real_cli_argv(
        auth_path=auth_path, source=source, query="real query", index_root=index_root,
        output=output, model_root=model_root, space=space, snapshot_root=snapshot_root,
        selected_stream_index=0,
    ))
    status = cli._handle_analyze_local(args)
    assert status == 0
    assert events["probe_calls"] == 1
    assert events["model_loads"] == 1
    assert json.loads(capsys.readouterr().out.strip())["runtime_mode"] == "REAL"
