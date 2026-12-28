"""Unit tests for portable FFmpeg/FFprobe executable resolution."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys

from tests.vip_fvs import tool_paths


def test_resolve_prefers_path_over_homebrew_fallback(monkeypatch) -> None:
    def fake_which(name: str) -> str | None:
        return f"/usr/bin/{name}"

    monkeypatch.setattr(tool_paths.shutil, "which", fake_which)

    assert tool_paths.resolve_ffmpeg() == Path("/usr/bin/ffmpeg")
    assert tool_paths.resolve_ffprobe() == Path("/usr/bin/ffprobe")


def test_resolve_falls_back_to_homebrew_when_missing_from_path(monkeypatch) -> None:
    monkeypatch.setattr(tool_paths.shutil, "which", lambda _name: None)

    expected_ffmpeg = Path("/opt") / "homebrew" / "bin" / "ffmpeg"
    expected_ffprobe = Path("/opt") / "homebrew" / "bin" / "ffprobe"

    assert tool_paths.resolve_ffmpeg() == expected_ffmpeg
    assert tool_paths.resolve_ffprobe() == expected_ffprobe


def test_tool_paths_import_does_not_require_numpy() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import sys; "
                "import tests.vip_fvs.tool_paths as tp; "
                "assert 'numpy' not in sys.modules; "
                "assert callable(tp.resolve_ffmpeg) and callable(tp.resolve_ffprobe)"
            ),
        ],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_require_ffmpeg_or_skip_returns_path_when_available(monkeypatch) -> None:
    monkeypatch.setattr(tool_paths.shutil, "which", lambda name: f"/usr/bin/{name}")
    assert tool_paths.require_ffmpeg_or_skip("missing") == "/usr/bin/ffmpeg"
    assert tool_paths.require_ffmpeg_and_ffprobe_or_skip("missing") == (
        "/usr/bin/ffmpeg",
        "/usr/bin/ffprobe",
    )


def test_require_ffmpeg_or_skip_skips_when_not_required(monkeypatch) -> None:
    import pytest

    monkeypatch.delenv("VIP_REQUIRE_FFMPEG", raising=False)
    monkeypatch.setattr(tool_paths.shutil, "which", lambda _name: None)

    with pytest.raises(pytest.skip.Exception, match="ffmpeg missing locally"):
        tool_paths.require_ffmpeg_or_skip("ffmpeg missing locally")

    with pytest.raises(pytest.skip.Exception, match="media tools missing locally"):
        tool_paths.require_ffmpeg_and_ffprobe_or_skip("media tools missing locally")


def test_require_ffmpeg_or_skip_fails_closed_when_required(monkeypatch) -> None:
    import pytest

    monkeypatch.setenv("VIP_REQUIRE_FFMPEG", "1")
    monkeypatch.setattr(tool_paths.shutil, "which", lambda _name: None)

    with pytest.raises(pytest.fail.Exception, match="VIP_REQUIRE_FFMPEG=1 requires ffmpeg"):
        tool_paths.require_ffmpeg_or_skip("ffmpeg missing in CI")

    with pytest.raises(
        pytest.fail.Exception,
        match="VIP_REQUIRE_FFMPEG=1 requires ffmpeg, ffprobe",
    ):
        tool_paths.require_ffmpeg_and_ffprobe_or_skip("media tools missing in CI")
