"""Portable FFmpeg/FFprobe executable resolution for local and CI tests.

Kept intentionally free of third-party imports (such as ``numpy``) so
lightweight test modules can resolve tool paths without importing
``tests/vip_fvs/helpers.py``.
"""
from __future__ import annotations

import os
from pathlib import Path
import shutil

DEFAULT_HOMEBREW_FFMPEG = Path("/opt/homebrew/bin/ffmpeg")
DEFAULT_HOMEBREW_FFPROBE = Path("/opt/homebrew/bin/ffprobe")
_TRUTHY_ENV_VALUES = frozenset({"1", "true", "yes"})


def resolve_ffmpeg() -> Path:
    """Resolve ``ffmpeg`` from ``PATH``, falling back to Apple Silicon Homebrew."""
    found = shutil.which("ffmpeg")
    return Path(found) if found else DEFAULT_HOMEBREW_FFMPEG


def resolve_ffprobe() -> Path:
    """Resolve ``ffprobe`` from ``PATH``, falling back to Apple Silicon Homebrew."""
    found = shutil.which("ffprobe")
    return Path(found) if found else DEFAULT_HOMEBREW_FFPROBE


def _require_ffmpeg_enabled() -> bool:
    return os.environ.get("VIP_REQUIRE_FFMPEG", "").strip().lower() in _TRUTHY_ENV_VALUES


def _require_media_tools(tools: tuple[str, ...], *, reason: str) -> tuple[str, ...]:
    resolved = {tool: shutil.which(tool) for tool in tools}
    missing = [tool for tool, path in resolved.items() if path is None]
    if missing:
        import pytest

        if _require_ffmpeg_enabled():
            missing_list = ", ".join(missing)
            pytest.fail(
                f"VIP_REQUIRE_FFMPEG=1 requires {missing_list} on PATH ({reason})"
            )
        pytest.skip(reason)
    return tuple(resolved[tool] for tool in tools if resolved[tool] is not None)


def require_ffmpeg_or_skip(reason: str = "ffmpeg unavailable") -> str:
    """Return resolved ``ffmpeg`` path, failing closed under ``VIP_REQUIRE_FFMPEG``."""
    (ffmpeg,) = _require_media_tools(("ffmpeg",), reason=reason)
    return ffmpeg


def require_ffmpeg_and_ffprobe_or_skip(
    reason: str = "ffmpeg/ffprobe unavailable",
) -> tuple[str, str]:
    """Return ``(ffmpeg, ffprobe)`` paths, failing closed under ``VIP_REQUIRE_FFMPEG``."""
    ffmpeg, ffprobe = _require_media_tools(("ffmpeg", "ffprobe"), reason=reason)
    return ffmpeg, ffprobe
