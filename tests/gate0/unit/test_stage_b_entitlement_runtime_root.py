import json
import plistlib
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_renderer_includes_python_venv_runtime_root(tmp_path):
    discovery = tmp_path / "discovery.json"
    entitlements = tmp_path / "entitlements.plist"
    discovery.write_text(json.dumps({"roots": {
        "worktree_src": str(ROOT / "src"),
        "python": "/opt/homebrew/Cellar/python@3.14/3.14.7",
        "python_runtime": str(tmp_path / "venv"),
        "model": str(tmp_path / "model"),
        "synthetic": str(tmp_path / "synthetic"),
        "ffmpeg": "/opt/homebrew/Cellar/ffmpeg/9.0.1_1",
        "ffprobe": "/opt/homebrew/Cellar/ffmpeg/9.0.1_1",
    }}))
    (tmp_path / "venv").mkdir()
    (tmp_path / "model").mkdir()
    (tmp_path / "synthetic").mkdir()
    result = subprocess.run([
        sys.executable, str(ROOT / "scripts/stage-b-render-entitlements.py"),
        "--discovery", str(discovery), "--output", str(entitlements),
        "--output-root", str(tmp_path / "output"),
    ], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    values = plistlib.loads(entitlements.read_bytes())["com.apple.security.temporary-exception.files.absolute-path.read-only"]
    assert str((tmp_path / "venv").resolve()) + "/" in values


def test_renderer_includes_tool_dependency_roots(tmp_path):
    discovery = tmp_path / "discovery.json"
    entitlements = tmp_path / "entitlements.plist"
    discovery.write_text(json.dumps({"roots": {"worktree_src": str(ROOT / "src")}, "tool_dependency_roots": [str(tmp_path / "ffmpeg-lib")] }))
    (tmp_path / "ffmpeg-lib").mkdir()
    result = subprocess.run([
        sys.executable, str(ROOT / "scripts/stage-b-render-entitlements.py"),
        "--discovery", str(discovery), "--output", str(entitlements),
        "--output-root", str(tmp_path / "output"),
    ], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    values = plistlib.loads(entitlements.read_bytes())["com.apple.security.temporary-exception.files.absolute-path.read-only"]
    assert str((tmp_path / "ffmpeg-lib").resolve()) + "/" in values
