"""Small pytest plugin that records exact collection and node execution results."""
from __future__ import annotations

import json
import os
from pathlib import Path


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
        if report.when == "call":
            self.results[report.nodeid] = "PASS" if report.passed else "SKIP" if report.skipped else "FAIL"
        elif report.when == "setup" and (report.failed or report.skipped):
            self.results[report.nodeid] = "ERROR" if report.failed else "SKIP"
        elif report.when == "teardown" and report.failed:
            self.results[report.nodeid] = "ERROR"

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
