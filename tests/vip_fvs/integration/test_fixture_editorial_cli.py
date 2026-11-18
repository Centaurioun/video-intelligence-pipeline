from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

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
    _, source = _generated_selection(tmp_path, "cli-generated", "rev-cli", target_revision=1)
    provenance = _provenance(source)
    _, _, query, index_root = _generated_fresh_process_hit(source, tmp_path)
    repo = Path(__file__).resolve().parents[3]
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join((str(repo / "src"), str(repo / "experiments"), str(repo / "scripts"), str(repo)))
    interval_path = tmp_path / "interval.json"
    interval_path.write_text(json.dumps({"start_pts": 40, "end_pts": 80}, sort_keys=True))
    bundle_output = tmp_path / "prepared"
    prepared = _run(repo, env, "prepare", "--source", str(source), "--provenance", str(provenance),
        "--index-root", index_root, "--source-revision-id", "rev-cli", "--query", query,
        "--interval", str(interval_path), "--output", str(bundle_output), "--run-id", "run-cli",
        "--attempt-id", "attempt-cli", "--ffprobe", str(FFPROBE), "--model-profile-json",
        str(tmp_path / "synthetic-profile.json"))
    assert prepared.returncode == 0, prepared.stderr
    result = json.loads(prepared.stdout)
    assert result["evidence_class"] == "MATCHED" and result["binding_eligible"] is False
    assert result["point_pts"] not in result["requested_pts"]
    record = json.loads(Path(result["bundle_path"]).read_text())
    assert record["record_schema_version"] == "vip_fvs.review_bundle.v4"
    assert record["payload"]["candidate_provenance"]["location_kind"] == "POINT"

    preview_root = tmp_path / "preview"
    no_decision = _run(repo, env, "preview", "--bundle", result["bundle_path"], "--provenance", str(provenance),
        "--output-root", str(preview_root), "--ffprobe", str(FFPROBE), "--ffmpeg", str(FFMPEG),
        "--run-id", "run-cli", "--attempt-id", "preview-cli")
    assert no_decision.returncode != 0 and "FIXTURE_DECISION_REQUIRED" in no_decision.stderr
    assert not preview_root.exists()

    refinement = record["payload"]["refinement"]
    decision_path = tmp_path / "decision.json"
    decision_path.write_text(json.dumps({"decision_id": "caller-fixture-decision", "principal_kind": "SYNTHETIC_HUMAN",
        "principal_ref": "fixture:operator", "refinement_id": refinement["refinement_id"], "plan_revision": 1,
        "decision_class": "ACCEPT", "rationale": "Explicit generated fixture input.",
        "fixture_scope": "SYNTHETIC_FIXTURE"}, sort_keys=True))
    wrong_path = tmp_path / "wrong-decision.json"
    wrong_path.write_text(json.dumps({"decision_id": "wrong-decision", "principal_kind": "MODEL",
        "principal_ref": "model:fake", "refinement_id": refinement["refinement_id"], "plan_revision": 1,
        "decision_class": "ACCEPT", "rationale": "Not caller synthetic input.", "fixture_scope": None}, sort_keys=True))
    wrong = _run(repo, env, "preview", "--bundle", result["bundle_path"], "--provenance", str(provenance),
        "--decision", str(wrong_path), "--output-root", str(tmp_path / "wrong-preview"), "--ffprobe", str(FFPROBE),
        "--ffmpeg", str(FFMPEG), "--run-id", "run-cli", "--attempt-id", "wrong-preview")
    assert wrong.returncode != 0
    assert not (tmp_path / "wrong-preview").exists()
    tampered = tmp_path / "tampered-bundle.json"
    altered = json.loads(Path(result["bundle_path"]).read_text())
    altered["payload"]["query"]["text"] += " altered"
    tampered.write_text(json.dumps(altered, sort_keys=True))
    tampered_result = _run(repo, env, "preview", "--bundle", str(tampered), "--provenance", str(provenance),
        "--decision", str(decision_path), "--output-root", str(tmp_path / "tampered-preview"), "--ffprobe", str(FFPROBE),
        "--ffmpeg", str(FFMPEG), "--run-id", "run-cli", "--attempt-id", "tampered-preview")
    assert tampered_result.returncode != 0
    assert not (tmp_path / "tampered-preview").exists()
    completed = _run(repo, env, "preview", "--bundle", result["bundle_path"], "--provenance", str(provenance),
        "--decision", str(decision_path), "--output-root", str(preview_root), "--ffprobe", str(FFPROBE),
        "--ffmpeg", str(FFMPEG), "--run-id", "run-cli", "--attempt-id", "preview-cli")
    assert completed.returncode == 0, completed.stderr
    receipt = json.loads(completed.stdout)
    assert receipt["status"] == "PASS"
    assert receipt["export_eligible"] is False and receipt["production_eligible"] is False


def test_prepare_rejects_interval_without_two_integer_endpoints(tmp_path):
    interval = tmp_path / "bad.json"
    interval.write_text('{"start_pts": true, "end_pts": 80}')
    repo = Path(__file__).resolve().parents[3]
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join((str(repo / "src"), str(repo / "experiments"), str(repo / "scripts"), str(repo)))
    result = _run(repo, env, "prepare", "--interval", str(interval), "--source", "/missing", "--provenance",
        "/missing", "--index-root", "/missing", "--source-revision-id", "rev", "--query", "query",
        "--output", str(tmp_path / "out"), "--run-id", "run", "--attempt-id", "attempt", "--ffprobe", str(FFPROBE))
    assert result.returncode != 0
    assert "SOURCE_PTS_INTERVAL_INVALID" in result.stderr
