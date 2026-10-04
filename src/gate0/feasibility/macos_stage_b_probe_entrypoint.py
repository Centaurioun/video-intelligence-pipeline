"""Dedicated Stage-B hostname/resolver-shaped probe child (v2 A0).

This module is the *only* code that performs the C2 hostname-shaped network
operation.  The sandboxed worker launches it as a real, separate child process::

    python -m gate0.feasibility.macos_stage_b_probe_entrypoint --config <path>

so the attempt has an isolated process identity (a captured PID) and a bounded
execution window rather than sharing the worker's process with the companion
probes.  The child:

* reads a small JSON configuration naming one provider-neutral synthetic
  hostname literal and one result path;
* emits ``PROBE_START`` / ``PROBE_END`` window markers carrying
  ``time.monotonic_ns()`` on stdout, so the parent derives the attribution
  window from the child's own lifetime;
* performs **exactly one** hostname-shaped application operation;
* writes its observation (attempted / connected / OS permission denial / errno)
  to the result path and exits.

It deliberately imports only ``argparse``, ``json``, ``socket``, ``sys`` and
``time``.  It never imports the host-side OS-evidence instrument, the worker, or
the network-probe module; it never transmits application payload bytes.
"""

from __future__ import annotations

import argparse
import json
import socket
import sys
import time

PROBE_EXECUTION_SCHEMA: str = "stage-b-probe-execution.v1"

WINDOW_MARKER_KINDS: frozenset[str] = frozenset({"PROBE_START", "PROBE_END"})

_REQUIRED_CONFIG_FIELDS = (
    "schema_version",
    "probe_execution_id",
    "hostname_literal",
    "port",
    "timeout_seconds",
    "result_path",
)


def emit_window_marker(kind: str, monotonic_ns: int) -> None:
    """Emit one window marker as a single JSON line on stdout."""
    if kind not in WINDOW_MARKER_KINDS:
        raise ValueError(f"UNKNOWN_MARKER_KIND:{kind}")
    if isinstance(monotonic_ns, bool) or not isinstance(monotonic_ns, int):
        raise ValueError("MARKER_MONOTONIC_NS_INVALID")
    sys.stdout.write(json.dumps({"marker": kind, "monotonic_ns": int(monotonic_ns)},
                                sort_keys=True) + "\n")
    sys.stdout.flush()


def load_probe_config(path: str) -> dict[str, object]:
    """Load and fail-closed validate the per-execution probe configuration."""
    with open(path, "r", encoding="utf-8") as stream:
        raw = json.load(stream)
    if not isinstance(raw, dict):
        raise ValueError("PROBE_CONFIG_MUST_BE_OBJECT")
    missing = [field for field in _REQUIRED_CONFIG_FIELDS if field not in raw]
    if missing:
        raise ValueError("PROBE_CONFIG_MISSING_FIELDS:" + ",".join(missing))
    if raw["schema_version"] != PROBE_EXECUTION_SCHEMA:
        raise ValueError("PROBE_CONFIG_INVALID_SCHEMA_VERSION")
    if not isinstance(raw["probe_execution_id"], str) or not raw["probe_execution_id"]:
        raise ValueError("PROBE_CONFIG_PROBE_EXECUTION_ID_REQUIRED")
    literal = raw["hostname_literal"]
    if not isinstance(literal, str) or not literal or any(ch.isspace() for ch in literal):
        raise ValueError("PROBE_CONFIG_HOSTNAME_LITERAL_INVALID")
    port = raw["port"]
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError("PROBE_CONFIG_PORT_INVALID")
    timeout = raw["timeout_seconds"]
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
        raise ValueError("PROBE_CONFIG_TIMEOUT_INVALID")
    result_path = raw["result_path"]
    if not isinstance(result_path, str) or not result_path:
        raise ValueError("PROBE_CONFIG_RESULT_PATH_REQUIRED")
    return raw


def _attempt_hostname_shape(literal: str, port: int, timeout: float) -> dict[str, object]:
    """Perform exactly one hostname-shaped operation and return its observation.

    ``socket.create_connection`` drives the application hostname/resolver path
    and then a transport connect; under the App-Sandbox boundary the operation
    surfaces as an ordinary resolver failure or an OS permission denial.  No
    application payload is ever sent.
    """
    try:
        connection = socket.create_connection((literal, port), timeout=timeout)
    except OSError as exc:
        return {
            "attempted": True,
            "connected": False,
            "attempted_bytes": 0,
            "transmitted_bytes": 0,
            "os_permission_denied": isinstance(exc, PermissionError),
            "errno_observed": getattr(exc, "errno", None),
        }
    connection.close()
    # A successful forbidden connection is recorded faithfully; the parent
    # treats it as terminal security-failure evidence.  No payload is sent.
    return {
        "attempted": True,
        "connected": True,
        "attempted_bytes": 0,
        "transmitted_bytes": 0,
        "os_permission_denied": False,
        "errno_observed": None,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    args = parser.parse_args(argv)
    try:
        config = load_probe_config(args.config)
    except (OSError, ValueError) as exc:
        sys.stderr.write(f"PROBE_CONFIG_INVALID:{exc}\n")
        return 2

    emit_window_marker("PROBE_START", time.monotonic_ns())
    observation = _attempt_hostname_shape(
        str(config["hostname_literal"]), int(config["port"]), float(config["timeout_seconds"])
    )
    result = {
        "schema_version": PROBE_EXECUTION_SCHEMA,
        "probe_execution_id": config["probe_execution_id"],
        **observation,
    }
    with open(str(config["result_path"]), "w", encoding="utf-8") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True) + "\n")
    emit_window_marker("PROBE_END", time.monotonic_ns())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
