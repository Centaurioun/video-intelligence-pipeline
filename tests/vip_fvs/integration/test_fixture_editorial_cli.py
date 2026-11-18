from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import shutil

import pytest

from tests.vip_fvs.integration.test_generated_full_editorial_qc import _generated_fresh_process_hit
from tests.vip_fvs.integration.test_local_preview_real_tools_generated import (
    FFMPEG, FFPROBE, _generated_selection,
)
from tests.vip_fvs.integration.test_preview_fixture_cli import _provenance


pytestmark = pytest.mark.skipif(not (FFMPEG.is_file() and FFPROBE.is_file()), reason="FFmpeg tools required")


def _run(repo: Path, env: dict[str, str], *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "vip_fvs.fixture_editorial_cli", *args], cwd=repo,
                          env=env, capture_output=True, text=True)


def test_operator_fixture_flow_uses_point_measured_pts_and_supplied_decision(tmp_path):
    workspace = tmp_path / "workspace"
    (workspace / "source").mkdir(parents=True)
    _, initial_source = _generated_selection(tmp_path, "cli-generated", "rev-cli", target_revision=1)
    source = workspace / "source" / "generated.mp4"
    shutil.copyfile(initial_source, source)
    provenance = _provenance(source)
    _, _, query, index_root = _generated_fresh_process_hit(source, tmp_path)
    shutil.move(index_root, workspace / "index")
    repo = Path(__file__).resolve().parents[3]
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join((str(repo / "src"), str(repo / "experiments"), str(repo / "scripts"), str(repo)))
    interval_path = workspace / "interval.json"
    interval_path.write_text(json.dumps({"start_pts": 40, "end_pts": 80}, sort_keys=True))
    profile_path = workspace / "profile.json"
    shutil.copyfile(tmp_path / "synthetic-profile.json", profile_path)
    original_source = source.read_bytes()
    subprocess.run([str(FFMPEG), "-v", "error", "-y", "-f", "lavfi", "-i",
        "color=c=red:size=160x90:rate=25", "-frames:v", "3", "-c:v", "mpeg4", "-g", "3",
        "-pix_fmt", "yuv420p", "-video_track_timescale", "1000", str(source)],
        check=True, capture_output=True)
    _provenance(source)
    forged = _run(repo, env, "prepare", "--workspace", str(workspace), "--source-revision-id", "rev-cli",
        "--query", query, "--run-id", "run-cli", "--attempt-id", "forged",
        "--ffprobe", str(FFPROBE), "--ffmpeg", str(FFMPEG))
    assert forged.returncode != 0 and "FIXTURE_RECIPE_MISMATCH" in forged.stderr
    assert not (workspace / "prepared").exists()
    source.write_bytes(original_source)
    _provenance(source)
    source.unlink()
    source.symlink_to(initial_source)
    linked = _run(repo, env, "prepare", "--workspace", str(workspace), "--source-revision-id", "rev-cli",
        "--query", query, "--run-id", "run-cli", "--attempt-id", "linked",
        "--ffprobe", str(FFPROBE), "--ffmpeg", str(FFMPEG))
    assert linked.returncode != 0 and "SYMLINK_REFUSED" in linked.stderr
    source.unlink()
    source.write_bytes(original_source)
    source.unlink()
    source.hardlink_to(initial_source)
    hardlinked = _run(repo, env, "prepare", "--workspace", str(workspace), "--source-revision-id", "rev-cli",
        "--query", query, "--run-id", "run-cli", "--attempt-id", "hardlinked",
        "--ffprobe", str(FFPROBE), "--ffmpeg", str(FFMPEG))
    assert hardlinked.returncode != 0 and "FIXTURE_PATH_LINK_COUNT_INVALID" in hardlinked.stderr
    assert not (workspace / "prepared").exists()
    source.unlink()
    shutil.copyfile(initial_source, source)
    prepared = _run(repo, env, "prepare", "--workspace", str(workspace),
        "--source-revision-id", "rev-cli", "--query", query,
        "--run-id", "run-cli",
        "--attempt-id", "attempt-cli", "--ffprobe", str(FFPROBE), "--ffmpeg", str(FFMPEG))
    assert prepared.returncode == 0, prepared.stderr
    result = json.loads(prepared.stdout)
    assert result["evidence_class"] == "MATCHED" and result["binding_eligible"] is False
    assert result["point_pts"] not in result["requested_pts"]
    record = json.loads(Path(result["bundle_path"]).read_text())
    assert record["record_schema_version"] == "vip_fvs.review_bundle.v4"
    assert record["payload"]["candidate_provenance"]["location_kind"] == "POINT"

    preview_root = workspace / "preview"
    no_decision = _run(repo, env, "preview", "--workspace", str(workspace),
        "--ffprobe", str(FFPROBE), "--ffmpeg", str(FFMPEG),
        "--run-id", "run-cli", "--attempt-id", "preview-cli")
    assert no_decision.returncode != 0 and "FIXTURE_DECISION_REQUIRED" in no_decision.stderr
    assert not preview_root.exists()

    refinement = record["payload"]["refinement"]
    decision_path = tmp_path / "decision.json"
    decision_path.write_text(json.dumps({"decision_id": "caller-fixture-decision", "principal_kind": "SYNTHETIC_HUMAN",
        "principal_ref": "fixture:operator", "refinement_id": refinement["refinement_id"], "plan_revision": 1,
        "decision_class": "ACCEPT", "rationale": "Explicit generated fixture input.",
        "fixture_scope": "SYNTHETIC_FIXTURE"}, sort_keys=True))
    shutil.copyfile(decision_path, workspace / "decision.json")
    original_bundle = Path(result["bundle_path"]).read_bytes()
    swapped = json.loads(original_bundle)
    swapped["payload"]["refinement"]["request_identity"]["request"]["source_locator"] = str(tmp_path / "other.mp4")
    Path(result["bundle_path"]).write_text(json.dumps(swapped, sort_keys=True))
    swapped_result = _run(repo, env, "preview", "--workspace", str(workspace),
        "--ffprobe", str(FFPROBE), "--ffmpeg", str(FFMPEG), "--run-id", "run-cli", "--attempt-id", "swapped")
    assert swapped_result.returncode != 0 and "FIXTURE_LOCATOR_MISMATCH" in swapped_result.stderr
    Path(result["bundle_path"]).write_bytes(original_bundle)
    wrong_path = tmp_path / "wrong-decision.json"
    wrong_path.write_text(json.dumps({"decision_id": "wrong-decision", "principal_kind": "MODEL",
        "principal_ref": "model:fake", "refinement_id": refinement["refinement_id"], "plan_revision": 1,
        "decision_class": "ACCEPT", "rationale": "Not caller synthetic input.", "fixture_scope": None}, sort_keys=True))
    shutil.copyfile(wrong_path, workspace / "decision.json")
    wrong = _run(repo, env, "preview", "--workspace", str(workspace),
        "--ffprobe", str(FFPROBE), "--ffmpeg", str(FFMPEG),
        "--run-id", "run-cli", "--attempt-id", "wrong-preview")
    assert wrong.returncode != 0
    assert not preview_root.exists()
    shutil.copyfile(decision_path, workspace / "decision.json")
    tampered = tmp_path / "tampered-bundle.json"
    altered = json.loads(Path(result["bundle_path"]).read_text())
    altered["payload"]["query"]["text"] += " altered"
    tampered.write_text(json.dumps(altered, sort_keys=True))
    Path(result["bundle_path"]).write_bytes(tampered.read_bytes())
    tampered_result = _run(repo, env, "preview", "--workspace", str(workspace),
        "--ffprobe", str(FFPROBE),
        "--ffmpeg", str(FFMPEG), "--run-id", "run-cli", "--attempt-id", "tampered-preview")
    assert tampered_result.returncode != 0
    assert not preview_root.exists()
    Path(result["bundle_path"]).write_bytes(original_bundle)
    manifest = next((workspace / "index" / "generations").glob("*/manifest.json"))
    manifest_bytes = manifest.read_bytes()
    manifest.write_bytes(manifest_bytes + b" ")
    stale = _run(repo, env, "preview", "--workspace", str(workspace), "--ffprobe", str(FFPROBE),
        "--ffmpeg", str(FFMPEG), "--run-id", "run-cli", "--attempt-id", "stale-index")
    assert stale.returncode != 0 and "FIXTURE_INDEX_FINGERPRINT_MISMATCH" in stale.stderr
    assert not preview_root.exists()
    manifest.write_bytes(manifest_bytes)
    completed = _run(repo, env, "preview", "--workspace", str(workspace),
        "--ffprobe", str(FFPROBE),
        "--ffmpeg", str(FFMPEG), "--run-id", "run-cli", "--attempt-id", "preview-cli")
    assert completed.returncode == 0, completed.stderr
    receipt = json.loads(completed.stdout)
    assert receipt["status"] == "PASS"
    assert receipt["export_eligible"] is False and receipt["production_eligible"] is False
    assert source.read_bytes() == original_source


def test_prepare_rejects_interval_without_two_integer_endpoints(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    interval = workspace / "interval.json"
    interval.write_text('{"start_pts": true, "end_pts": 80}')
    repo = Path(__file__).resolve().parents[3]
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join((str(repo / "src"), str(repo / "experiments"), str(repo / "scripts"), str(repo)))
    result = _run(repo, env, "prepare", "--workspace", str(workspace),
        "--source-revision-id", "rev", "--query", "query", "--run-id", "run", "--attempt-id", "attempt",
        "--ffprobe", str(FFPROBE), "--ffmpeg", str(FFMPEG))
    assert result.returncode != 0
    assert "SOURCE_PTS_INTERVAL_INVALID" in result.stderr
