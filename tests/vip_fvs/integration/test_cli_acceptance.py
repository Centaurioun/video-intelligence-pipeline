"""Subprocess acceptance checks for the developer-facing FVS CLI."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.vip_fvs.fixtures.materialize import materialize_fixture


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize("recipe", ["cfr_4s_shape", "vfr_nonuniform"])
def test_cli_run_emits_success_summary_and_artifacts(recipe: str, tmp_path: Path) -> None:
    """The installed-in-place CLI completes each bounded synthetic recipe.

    Running a fresh Python process is important here: it verifies that the
    package's normal module entry point wires the coordinator, rather than
    relying on test-process imports or an already configured service seam.
    """

    source = materialize_fixture(recipe, tmp_path)
    index_root = tmp_path / "index"
    run_dir = tmp_path / "run"
    before_source = source.read_bytes()
    environment = os.environ.copy()
    environment["PYTHONPATH"] = os.pathsep.join(
        ["src", "experiments", "."]
    )

    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "vip_fvs.cli",
            "run",
            "--source",
            str(source),
            "--query",
            "target phrase",
            "--index-root",
            str(index_root),
            "--fake-embedder",
            "--scenario",
            recipe,
            "--run-dir",
            str(run_dir),
        ],
        cwd=REPOSITORY_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr or completed.stdout
    assert completed.stderr == ""
    lines = [line for line in completed.stdout.splitlines() if line.strip()]
    assert len(lines) == 1
    summary = json.loads(lines[0])
    assert summary["all_checks_passed"] is True
    assert summary["export_eligible"] is False

    artifact_paths = summary["artifact_paths"]
    assert isinstance(artifact_paths, (list, dict))
    paths = artifact_paths.values() if isinstance(artifact_paths, dict) else artifact_paths
    for artifact in paths:
        artifact_path = Path(artifact)
        if not artifact_path.is_absolute():
            artifact_path = REPOSITORY_ROOT / artifact_path
        assert artifact_path.is_file(), artifact_path

    assert source.read_bytes() == before_source
