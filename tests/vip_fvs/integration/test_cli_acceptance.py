"""Subprocess acceptance checks for the developer-facing FVS CLI."""

from __future__ import annotations

import hashlib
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


def test_index_local_cli_rejects_snapshot_digest_drift_before_runtime(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A source change after scope authorization must fail before runtime open."""
    from types import SimpleNamespace

    from vip_fvs import cli, coordinator

    source = tmp_path / "generated-source.bin"
    original = b"authorized synthetic source"
    source.write_bytes(original)
    authorization = SimpleNamespace(
        source_sha256=hashlib.sha256(original).hexdigest(),
        authorization_id="synthetic-auth-1",
        source_revision_id="synthetic-revision-1",
    )

    def authorize_scope_then_mutate(*args, **kwargs) -> None:
        # Models a source changing after the no-content preliminary check.
        source.write_bytes(b"changed after authorization")

    monkeypatch.setattr(coordinator, "load_index_local_authorization", lambda _path: authorization)
    monkeypatch.setattr(coordinator, "require_index_local_authorization", authorize_scope_then_mutate)
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: pytest.fail("runtime opened before snapshot verification"))
    args = SimpleNamespace(
        fake_embedder=False, model_profile_json=None,
        model_root=str(tmp_path / "model"), model_identity="synthetic-model",
        model_revision="synthetic-revision", weights_sha256="a" * 64,
        pilot_authorization=str(tmp_path / "authorization.json"),
        output_root=str(tmp_path / "output"), source=str(source),
        index_root=str(tmp_path / "index"), device="cpu",
        source_snapshot_root=str(tmp_path / "snapshot-store"),
        max_source_bytes=1024, max_store_bytes=8192,
    )

    with pytest.raises(ValueError, match="SOURCE_DIGEST_MISMATCH"):
        cli._product_runtime(args, index_operation=True)
