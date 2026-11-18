from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


def _env(repo_root: Path) -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join((str(repo_root / "src"), str(repo_root / "experiments")))
    return env


def test_operator_runs_explicit_generated_occurrences_through_fresh_processes(tmp_path: Path) -> None:
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("ffmpeg/ffprobe not available")
    repo_root = Path(__file__).resolve().parents[3]
    output_root = tmp_path / "operator-run"
    result = subprocess.run(
        [
            sys.executable, "-m", "vip_fvs.cli_multi_source",
            "--output-root", str(output_root),
            "--source-occurrence", "amber",
            "--source-occurrence", "azure",
            "--query", "synthetic color clip",
        ],
        cwd=repo_root, env=_env(repo_root), capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr or result.stdout
    summary = json.loads(result.stdout)
    assert summary["status"] == "SYNTHETIC_ONLY"
    assert summary["source_occurrences"] == ["amber", "azure"]
    assert summary["indexed"] == 2
    assert summary["query_processes"] == 2
    assert summary["queries_identical"] is True
    assert summary["candidate_types"] == ["POINT", "POINT"]
    assert summary["export_eligible"] is False
    assert json.loads((output_root / "selection" / "proposal.json").read_text())["authority"] == "NONE"
    manifest = json.loads((output_root / "manifest.json").read_text())
    assert [row["revision_id"] for row in manifest["entries"]] == ["synthetic_amber", "synthetic_azure"]
    assert summary["manifest_digest"] == manifest["manifest_digest"]
    assert len(summary["source_bindings"]) == 2
    provenance = json.loads((output_root / "generated-fixture-provenance.json").read_text())
    assert provenance["authority"] == "SYNTHETIC_ONLY"
    assert [item["revision_id"] for item in provenance["occurrences"]] == [
        "synthetic_amber", "synthetic_azure",
    ]
    assert {item["source_sha256"] for item in provenance["occurrences"]} == {
        item["source_sha256"] for item in manifest["entries"]
    }
    assert ((output_root / "query-1.json").read_bytes()
            == (output_root / "query-2.json").read_bytes())


def test_operator_preserves_duplicate_content_occurrences_and_reports_ambiguous_query(tmp_path: Path) -> None:
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("ffmpeg/ffprobe not available")
    repo_root = Path(__file__).resolve().parents[3]
    output_root = tmp_path / "duplicate-run"
    result = subprocess.run(
        [sys.executable, "-m", "vip_fvs.cli_multi_source", "--output-root", str(output_root),
         "--source-occurrence", "amber", "--source-occurrence", "amber_copy",
         "--query", "synthetic color clip"],
        cwd=repo_root, env=_env(repo_root), capture_output=True, text=True, check=False,
    )
    assert result.returncode != 0
    assert json.loads(result.stdout)["error"] == "SOURCE_OCCURRENCE_AMBIGUOUS"
    manifest = json.loads((output_root / "manifest.json").read_text())
    assert [row["revision_id"] for row in manifest["entries"]] == ["synthetic_amber", "synthetic_amber_copy"]
    assert len({row["source_path"] for row in manifest["entries"]}) == 2
    assert manifest["entries"][0]["source_sha256"] == manifest["entries"][1]["source_sha256"]
    assert (output_root / "index" / ".vip_fvs_multi_source_binding.json").is_file()


@pytest.mark.parametrize("occurrences", [("unknown",), ("amber", "amber")])
def test_operator_rejects_unlisted_or_duplicate_occurrences_before_creating_output(
    tmp_path: Path, occurrences: tuple[str, ...],
) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    output_root = tmp_path / "must-not-exist"
    result = subprocess.run(
        [sys.executable, "-m", "vip_fvs.cli_multi_source", "--output-root", str(output_root),
         *[item for occurrence in occurrences for item in ("--source-occurrence", occurrence)],
         "--query", "synthetic query"],
        cwd=repo_root, env=_env(repo_root), capture_output=True, text=True, check=False,
    )
    assert result.returncode != 0
    assert not output_root.exists()


def test_operator_refuses_symlinked_output_parent_before_source_generation(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    target = tmp_path / "target"
    target.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(target, target_is_directory=True)
    output_root = alias / "operator-run"
    result = subprocess.run(
        [sys.executable, "-m", "vip_fvs.cli_multi_source", "--output-root", str(output_root),
         "--source-occurrence", "amber", "--query", "synthetic query"],
        cwd=repo_root, env=_env(repo_root), capture_output=True, text=True, check=False,
    )
    assert result.returncode != 0
    assert list(target.iterdir()) == []
