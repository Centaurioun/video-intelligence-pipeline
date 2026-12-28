"""Root pytest configuration enforcing fail-closed CI FFmpeg skip guards.

Contract (opt-in via ``VIP_REQUIRE_FFMPEG=1``):
- Tool availability: when enabled, ``ffmpeg`` and ``ffprobe`` must both be
  discoverable on ``PATH`` at session start; otherwise pytest exits nonzero.
- Mandatory execution & unexpected skips: within an enabled session (currently
  the Linux ``vip-mega-goal-synthetic.yml``,
  ``gate0-broad-synthetic-regressions.yml``, and
  ``active-synthetic-regressions.yml`` (``linux-synthetic-media``) workflows,
  which expect zero skips on ``ubuntu-latest``), any non-xfail skip during
  collection
  (``pytest.skip(..., allow_module_level=True)``) or runtest
  (setup/call/teardown) fails closed with ``ExitCode.TESTS_FAILED`` if the
  session would otherwise exit ``0``. Nonzero failure exits are preserved.
- Legitimate xfail & guard-disabled / historical / platform skips: ``xfail``
  reports (``report.wasxfail``) are never treated as unexpected skips.
  Workflows and local runs that do not set ``VIP_REQUIRE_FFMPEG`` do not
  register this plugin, preserving existing historical/platform skips and
  graceful local FFmpeg skipping without blanket repo-wide enforcement or
  reason-string matching.
"""
from __future__ import annotations

import os
import shutil

import pytest

_TRUTHY_VALUES = frozenset({"1", "true", "yes"})
_REQUIRED_MEDIA_TOOLS = ("ffmpeg", "ffprobe")


def _require_ffmpeg_enabled() -> bool:
    raw = os.environ.get("VIP_REQUIRE_FFMPEG", "")
    return raw.strip().lower() in _TRUTHY_VALUES


def _forbid_ffmpeg_skips_enabled() -> bool:
    raw = os.environ.get("VIP_FORBID_FFMPEG_SKIPS", "")
    return raw.strip().lower() in _TRUTHY_VALUES


def _missing_media_tools() -> list[str]:
    return [tool for tool in _REQUIRED_MEDIA_TOOLS if shutil.which(tool) is None]


def _skip_reason(report: pytest.TestReport | pytest.CollectReport) -> str:
    longrepr = report.longrepr
    if isinstance(longrepr, tuple) and len(longrepr) == 3:
        return str(longrepr[2])
    return str(longrepr or "skipped")


def _is_ffmpeg_skip_reason(reason: str) -> bool:
    lowered = reason.lower()
    return any(tool in lowered for tool in _REQUIRED_MEDIA_TOOLS)


class _FfmpegSkipGuardPlugin:
    """Fail closed when VIP_REQUIRE_FFMPEG=1 and media tools or items skip."""

    def __init__(self) -> None:
        self.skipped: list[tuple[str, str]] = []

    def _record_if_unexpected_skip(
        self,
        report: pytest.TestReport | pytest.CollectReport,
    ) -> None:
        if report.skipped and not getattr(report, "wasxfail", None):
            self.skipped.append((report.nodeid, _skip_reason(report)))

    def pytest_sessionstart(self, session: pytest.Session) -> None:
        missing = _missing_media_tools()
        if missing:
            tools = ", ".join(missing)
            pytest.exit(
                f"VIP_REQUIRE_FFMPEG=1 requires ffmpeg and ffprobe on PATH; missing: {tools}",
                returncode=1,
            )

    def pytest_collectreport(self, report: pytest.CollectReport) -> None:
        self._record_if_unexpected_skip(report)

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        self._record_if_unexpected_skip(report)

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
            f"Failing closed: {len(self.skipped)} unexpected skipped item(s) while VIP_REQUIRE_FFMPEG=1."
        )
        for nodeid, reason in self.skipped:
            terminalreporter.write_line(f"  SKIPPED {nodeid}: {reason}")


class _ForbidFfmpegSkipsPlugin:
    """Fail closed when VIP_FORBID_FFMPEG_SKIPS=1 and a test skips due to FFmpeg/FFprobe."""

    def __init__(self) -> None:
        self.skipped: list[tuple[str, str]] = []

    def _record_if_ffmpeg_skip(
        self,
        report: pytest.TestReport | pytest.CollectReport,
    ) -> None:
        if report.skipped and not getattr(report, "wasxfail", None):
            reason = _skip_reason(report)
            if _is_ffmpeg_skip_reason(reason):
                self.skipped.append((report.nodeid, reason))

    def pytest_collectreport(self, report: pytest.CollectReport) -> None:
        self._record_if_ffmpeg_skip(report)

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        self._record_if_ffmpeg_skip(report)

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
        terminalreporter.section("VIP_FORBID_FFMPEG_SKIPS skip guard")
        terminalreporter.write_line(
            f"Failing closed: {len(self.skipped)} FFmpeg/FFprobe skipped item(s) while VIP_FORBID_FFMPEG_SKIPS=1."
        )
        for nodeid, reason in self.skipped:
            terminalreporter.write_line(f"  SKIPPED {nodeid}: {reason}")


def pytest_configure(config: pytest.Config) -> None:
    if _require_ffmpeg_enabled():
        config.pluginmanager.register(_FfmpegSkipGuardPlugin(), name="vip_ffmpeg_skip_guard")
    elif _forbid_ffmpeg_skips_enabled():
        config.pluginmanager.register(
            _ForbidFfmpegSkipsPlugin(),
            name="vip_forbid_ffmpeg_skips_guard",
        )
