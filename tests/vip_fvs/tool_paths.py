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
_TRUTHY_VALUES = frozenset({"1", "true", "yes"})


def is_ffmpeg_required() -> bool:
    """Return True when VIP_REQUIRE_FFMPEG is set to a truthy value."""
    return os.environ.get("VIP_REQUIRE_FFMPEG", "").strip().lower() in _TRUTHY_VALUES


def resolve_ffmpeg() -> Path:
    """Resolve ``ffmpeg`` from ``PATH``, falling back to Apple Silicon Homebrew."""
    found = shutil.which("ffmpeg")
    return Path(found) if found else DEFAULT_HOMEBREW_FFMPEG


def resolve_ffprobe() -> Path:
    """Resolve ``ffprobe`` from ``PATH``, falling back to Apple Silicon Homebrew."""
    found = shutil.which("ffprobe")
    return Path(found) if found else DEFAULT_HOMEBREW_FFPROBE


def require_media_tools(
    tools: tuple[str, ...] = ("ffmpeg", "ffprobe"),
    *,
    reason: str | None = None,
) -> dict[str, str]:
    """Resolve required media executables or fail/skip based on VIP_REQUIRE_FFMPEG."""
    resolved = {tool: shutil.which(tool) for tool in tools}
    missing = [tool for tool, path in resolved.items() if not path]
    if missing:
        import pytest

        detail = reason or f"{'/'.join(missing)} unavailable"
        if is_ffmpeg_required():
            pytest.fail(f"VIP_REQUIRE_FFMPEG requires {', '.join(missing)} on PATH: {detail}")
        pytest.skip(detail)
    return {tool: path for tool, path in resolved.items() if path is not None}
