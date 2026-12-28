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
_VIP_REQUIRE_FFMPEG_TRUTHY = frozenset({"1", "true", "yes"})


def is_ffmpeg_required() -> bool:
    """Return True when ``VIP_REQUIRE_FFMPEG`` is truthy (``1``, ``true``, ``yes``)."""
    raw = os.environ.get("VIP_REQUIRE_FFMPEG", "")
    return raw.strip().lower() in _VIP_REQUIRE_FFMPEG_TRUTHY


def require_ffmpeg_tools(reason: str = "ffmpeg/ffprobe unavailable") -> tuple[str, str]:
    """Return ``(ffmpeg, ffprobe)`` paths from ``PATH`` or fail/skip per ``VIP_REQUIRE_FFMPEG``.

    Calls ``pytest.fail`` when ``VIP_REQUIRE_FFMPEG`` is truthy and ``ffmpeg``
    or ``ffprobe`` is absent; calls ``pytest.skip`` only when unset/non-truthy.
    """
    import pytest

    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    missing = [
        name
        for name, resolved in (("ffmpeg", ffmpeg), ("ffprobe", ffprobe))
        if resolved is None
    ]
    if missing:
        tools = ", ".join(missing)
        if is_ffmpeg_required():
            pytest.fail(
                f"VIP_REQUIRE_FFMPEG=1 requires ffmpeg and ffprobe on PATH; "
                f"missing: {tools} ({reason})"
            )
        pytest.skip(reason)
    assert ffmpeg is not None and ffprobe is not None
    return ffmpeg, ffprobe


def resolve_ffmpeg() -> Path:
    """Resolve ``ffmpeg`` from ``PATH``, falling back to Apple Silicon Homebrew."""
    found = shutil.which("ffmpeg")
    return Path(found) if found else DEFAULT_HOMEBREW_FFMPEG


def resolve_ffprobe() -> Path:
    """Resolve ``ffprobe`` from ``PATH``, falling back to Apple Silicon Homebrew."""
    found = shutil.which("ffprobe")
    return Path(found) if found else DEFAULT_HOMEBREW_FFPROBE
