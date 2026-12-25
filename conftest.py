"""Root pytest configuration enforcing fail-closed CI FFmpeg skip guards."""
from __future__ import annotations

import os
import shutil

import pytest

_TRUTHY_VALUES = frozenset({"1", "true", "yes"})
_REQUIRED_MEDIA_TOOLS = ("ffmpeg", "ffprobe")


def _require_ffmpeg_enabled() -> bool:
    raw = os.environ.get("VIP_REQUIRE_FFMPEG", "")
    return raw.strip().lower() in _TRUTHY_VALUES


def _missing_media_tools() -> list[str]:
    return [tool for tool in _REQUIRED_MEDIA_TOOLS if shutil.which(tool) is None]


def _skip_reason(report: pytest.TestReport) -> str:
    longrepr = report.longrepr
    if isinstance(longrepr, tuple) and len(longrepr) == 3:
        return str(longrepr[2])
    return str(longrepr or "skipped")


class _FfmpegSkipGuardPlugin:
    """Fail closed when VIP_REQUIRE_FFMPEG=1 and media tools or tests skip."""

    def __init__(self) -> None:
        self.skipped: list[tuple[str, str]] = []

    def pytest_sessionstart(self, session: pytest.Session) -> None:
        missing = _missing_media_tools()
        if missing:
            tools = ", ".join(missing)
            pytest.exit(
                f"VIP_REQUIRE_FFMPEG=1 requires ffmpeg and ffprobe on PATH; missing: {tools}",
                returncode=1,
            )

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        if report.skipped and not getattr(report, "wasxfail", None):
            self.skipped.append((report.nodeid, _skip_reason(report)))

    def pytest_sessionfinish(self, session: pytest.Session, exitstatus: int) -> None:
        if self.skipped and session.exitstatus == 0:
            session.exitstatus = int(pytest.ExitCode.TESTS_FAILED)

    def pytest_terminal_summary(
        self,
        terminalreporter: pytest.TerminalReporter,
        exitstatus: int,
        config: pytest.Config,
    ) -> None:
        if not self.skipped:
            return
        terminalreporter.section("VIP_REQUIRE_FFMPEG skip guard")
        terminalreporter.write_line(
            f"Failing closed: {len(self.skipped)} unexpected skipped test(s) while VIP_REQUIRE_FFMPEG=1."
        )
        for nodeid, reason in self.skipped:
            terminalreporter.write_line(f"  SKIPPED {nodeid}: {reason}")


def pytest_configure(config: pytest.Config) -> None:
    if _require_ffmpeg_enabled():
        config.pluginmanager.register(_FfmpegSkipGuardPlugin(), name="vip_ffmpeg_skip_guard")
