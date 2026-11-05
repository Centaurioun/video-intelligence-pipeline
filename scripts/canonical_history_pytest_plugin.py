"""Small pytest plugin that records exact collection and node execution results."""
from __future__ import annotations

import json
import os
from pathlib import Path


def _call_report_result(report) -> str:
    if report.passed:
        return "PASS"
    return "SKIP" if report.skipped else "FAIL"


def _setup_report_result(report) -> str | None:
    if report.failed:
        return "ERROR"
    if report.skipped:
        return "SKIP"
    return None


def _teardown_report_result(report) -> str | None:
    return "ERROR" if report.failed else None


def _result_for_report(report) -> str | None:
    result_for_phase = {
        "call": _call_report_result,
        "setup": _setup_report_result,
        "teardown": _teardown_report_result,
    }.get(report.when)
    if result_for_phase is None:
        return None
    return result_for_phase(report)


class CanonicalHistoryPlugin:
    def __init__(self) -> None:
        self.collected: list[str] = []
        self.results: dict[str, str] = {}
        self.deselected = 0
        self.collection_error = False

    def pytest_collection_finish(self, session) -> None:
        self.collected = [item.nodeid for item in session.items]

    def pytest_collectreport(self, report) -> None:
        if report.failed:
            self.collection_error = True

    def pytest_deselected(self, items) -> None:
        self.deselected += len(items)

    def pytest_runtest_logreport(self, report) -> None:
        result = _result_for_report(report)
        if result is not None:
            self.results[report.nodeid] = result

    def pytest_sessionfinish(self, session, exitstatus) -> None:
        target = os.environ.get("CANONICAL_HISTORY_EXECUTION_JSON")
        if not target:
            return
        payload = {
            "collected_nodeids": self.collected,
            "node_results": self.results,
            "deselected": self.deselected,
            "collection_error": self.collection_error,
            "pytest_exit_code": int(exitstatus),
        }
        Path(target).write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def pytest_configure(config) -> None:
    config.pluginmanager.register(CanonicalHistoryPlugin(), "canonical-history-evidence")
