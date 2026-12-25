"""Portable FFmpeg/FFprobe executable resolution for local and CI tests.

Kept intentionally free of third-party imports (such as ``numpy``) so
lightweight test modules can resolve tool paths without importing
``tests/vip_fvs/helpers.py``.
"""
from __future__ import annotations

from pathlib import Path
import shutil

DEFAULT_HOMEBREW_FFMPEG = Path("/opt/homebrew/bin/ffmpeg")
DEFAULT_HOMEBREW_FFPROBE = Path("/opt/homebrew/bin/ffprobe")


def resolve_ffmpeg() -> Path:
    """Resolve ``ffmpeg`` from ``PATH``, falling back to Apple Silicon Homebrew."""
    found = shutil.which("ffmpeg")
    return Path(found) if found else DEFAULT_HOMEBREW_FFMPEG


def resolve_ffprobe() -> Path:
    """Resolve ``ffprobe`` from ``PATH``, falling back to Apple Silicon Homebrew."""
    found = shutil.which("ffprobe")
    return Path(found) if found else DEFAULT_HOMEBREW_FFPROBE
