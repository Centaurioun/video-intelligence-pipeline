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


def _env_flag_enabled(var_name: str) -> bool:
    raw = os.environ.get(var_name, "")
    return raw.strip().lower() in _TRUTHY_VALUES


def _require_ffmpeg_enabled() -> bool:
    return _env_flag_enabled("VIP_REQUIRE_FFMPEG")


def _forbid_ffmpeg_skips_enabled() -> bool:
    return _env_flag_enabled("VIP_FORBID_FFMPEG_SKIPS")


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
    """Fail closed on unexpected skips under VIP_REQUIRE_FFMPEG or VIP_FORBID_FFMPEG_SKIPS."""

    def __init__(self, *, require_tools: bool) -> None:
        self._require_tools = require_tools
        self.skipped: list[tuple[str, str]] = []

    def _record_if_blocked_skip(
        self,
        report: pytest.TestReport | pytest.CollectReport,
    ) -> None:
        if not report.skipped or getattr(report, "wasxfail", None):
            return
        reason = _skip_reason(report)
        if self._require_tools or _is_ffmpeg_skip_reason(reason):
            self.skipped.append((report.nodeid, reason))

    def pytest_sessionstart(self, session: pytest.Session) -> None:
        if not self._require_tools:
            return
        missing = _missing_media_tools()
        if missing:
            tools = ", ".join(missing)
            pytest.exit(
                f"VIP_REQUIRE_FFMPEG=1 requires ffmpeg and ffprobe on PATH; missing: {tools}",
                returncode=1,
            )

    def pytest_collectreport(self, report: pytest.CollectReport) -> None:
        self._record_if_blocked_skip(report)

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        self._record_if_blocked_skip(report)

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
        env_var = "VIP_REQUIRE_FFMPEG" if self._require_tools else "VIP_FORBID_FFMPEG_SKIPS"
        item_label = "unexpected" if self._require_tools else "FFmpeg/FFprobe"
        terminalreporter.section(f"{env_var} skip guard")
        terminalreporter.write_line(
            f"Failing closed: {len(self.skipped)} {item_label} skipped item(s) while {env_var}=1."
        )
        for nodeid, reason in self.skipped:
            terminalreporter.write_line(f"  SKIPPED {nodeid}: {reason}")


def pytest_configure(config: pytest.Config) -> None:
    if _require_ffmpeg_enabled():
        config.pluginmanager.register(
            _FfmpegSkipGuardPlugin(require_tools=True),
            name="vip_ffmpeg_skip_guard",
        )
    elif _forbid_ffmpeg_skips_enabled():
        config.pluginmanager.register(
            _FfmpegSkipGuardPlugin(require_tools=False),
            name="vip_forbid_ffmpeg_skips_guard",
        )
