"""Unit tests for portable FFmpeg/FFprobe executable resolution."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import pytest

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


@pytest.mark.parametrize(
    ("raw_value", "expected"),
    [
        (None, False),
        ("", False),
        ("0", False),
        ("false", False),
        ("no", False),
        ("1", True),
        ("true", True),
        ("TRUE", True),
        ("yes", True),
        (" Yes ", True),
    ],
)
def test_is_ffmpeg_required_matches_conftest_truthy_semantics(
    monkeypatch: pytest.MonkeyPatch,
    raw_value: str | None,
    expected: bool,
) -> None:
    if raw_value is None:
        monkeypatch.delenv("VIP_REQUIRE_FFMPEG", raising=False)
    else:
        monkeypatch.setenv("VIP_REQUIRE_FFMPEG", raw_value)
    assert tool_paths.is_ffmpeg_required() is expected


def test_require_ffmpeg_tools_returns_paths_when_present(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(tool_paths.shutil, "which", lambda name: f"/usr/bin/{name}")
    assert tool_paths.require_ffmpeg_tools() == ("/usr/bin/ffmpeg", "/usr/bin/ffprobe")


def test_require_ffmpeg_tools_fails_when_required_and_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("VIP_REQUIRE_FFMPEG", "1")
    monkeypatch.setattr(
        tool_paths.shutil,
        "which",
        lambda name: "/usr/bin/ffmpeg" if name == "ffmpeg" else None,
    )
    with pytest.raises(pytest.fail.Exception) as exc_info:
        tool_paths.require_ffmpeg_tools("ffprobe missing")
    assert "ffprobe" in str(exc_info.value)


def test_require_ffmpeg_tools_skips_when_not_required_and_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("VIP_REQUIRE_FFMPEG", raising=False)
    monkeypatch.setattr(tool_paths.shutil, "which", lambda _name: None)
    with pytest.raises(pytest.skip.Exception) as exc_info:
        tool_paths.require_ffmpeg_tools("ffmpeg unavailable")
    assert "ffmpeg unavailable" in str(exc_info.value)
