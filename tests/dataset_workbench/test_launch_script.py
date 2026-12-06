from __future__ import annotations

import os
import subprocess
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
LAUNCH_SCRIPT = REPO_ROOT / "experiments" / "dataset_workbench" / "launch_workbench.sh"


def test_launch_script_help_and_non_destructive_init(tmp_path: Path) -> None:
    assert LAUNCH_SCRIPT.exists()
    assert os.access(LAUNCH_SCRIPT, os.X_OK)

    help_res = subprocess.run(
        [str(LAUNCH_SCRIPT), "--help"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert help_res.returncode == 0
    assert "127.0.0.1" in help_res.stdout
    assert "--demo" in help_res.stdout

    ws = tmp_path / "persistent_ws"
    init1 = subprocess.run(
        [str(LAUNCH_SCRIPT), "--workspace", str(ws), "--init-only", "--no-open"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert init1.returncode == 0, init1.stderr
    db_path = ws / "workbench.sqlite"
    assert db_path.exists()
    assert "Initializing new workspace" in init1.stdout

    # Write a marker file and verify second run does not reset or overwrite
    marker = ws / "owner_marker.txt"
    marker.write_text("keep", encoding="utf-8")
    mtime_before = db_path.stat().st_mtime_ns

    init2 = subprocess.run(
        [str(LAUNCH_SCRIPT), "--workspace", str(ws), "--init-only", "--no-open"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert init2.returncode == 0, init2.stderr
    assert "Using existing workspace" in init2.stdout
    assert marker.read_text(encoding="utf-8") == "keep"
    assert db_path.stat().st_mtime_ns == mtime_before
