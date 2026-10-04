"""Host-side macOS App-Sandbox OS-evidence instrument for Stage-B C2 (v2).

This module is HOST-SIDE ONLY. It captures PID-windowed macOS unified-log
sandbox-violation records, then parses, classifies and selects candidates with
pure functions. It must never be imported from the sandboxed probe payload path
and must never be imported by ``macos_stage_b_worker`` or
``macos_stage_b_network``. It imports only the standard library.

Evidence discipline (spec sections 9, 10, 16):

* ``observed_stage`` is a DERIVED value computed from the operation class and
  target form of a retained raw OS record -- never from intent labels.
* The sandbox action token ``deny(N)`` is a sandbox action ordinal, NOT an
  errno. ``ParsedDenial`` therefore exposes no ``errno`` attribute and never
  maps ``deny(1)`` to ``EPERM``.
* Attribution is a SET condition, not a per-operation ordinal: admission
  requires exactly one admissible resolver-support cluster and zero
  transport-class records, otherwise the selection fails closed.
* A record is admissible only when the structured sender is the kernel; a
  look-alike emitted by another process is excluded.
* Loss markers and malformed (``<private>`` / unparseable / schema-drift)
  evidence fail closed with ``query_status = "UNKNOWN"``.
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import re
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Iterable

OS_EVIDENCE_SCHEMA: str = "stage-b-os-evidence.v1"
OS_EVIDENCE_QUERY_STATUSES: frozenset[str] = frozenset({"COMPLETE", "PARTIAL", "UNKNOWN"})

SANDBOX_REPORTING_SUBSYSTEM: str = "com.apple.sandbox.reporting"
SANDBOX_VIOLATION_CATEGORY: str = "violation"
KERNEL_SENDER: str = "kernel"
NETWORK_OUTBOUND_OPERATION: str = "network-outbound"
MDNSRESPONDER_TARGET: str = "/private/var/run/mDNSResponder"

RESOLVER_SUPPORT: str = "RESOLVER_SUPPORT"
TRANSPORT: str = "TRANSPORT"
NOT_OBSERVED: str = "NOT_OBSERVED"

ATTRIBUTION_MULTIPLE_CANDIDATES: str = "ATTRIBUTION_MULTIPLE_CANDIDATES"
ATTRIBUTION_LINKAGE_BROKEN: str = "ATTRIBUTION_LINKAGE_BROKEN"

DEFAULT_LOG_PATH: str = "/usr/bin/log"
DEFAULT_MAX_WINDOW_SECONDS: float = 2.0
DEFAULT_SETTLE_ATTEMPTS: int = 3

# The full anchored parse pattern. The sandbox action token is captured as a
# string and is never an errno.
_SANDBOX_VIOLATION_PATTERN = re.compile(
    r"^Sandbox: .+\((\d+)\) deny\((\d+)\) (network-outbound) (\S+)$"
)
_REMOTE_WILDCARD_PORT_PATTERN = re.compile(r"^remote:\*:(\d+)$")
_RESOLVER_PORT = 53
_PRIVATE_MARKER = "<private>"

_LOSS_MARKERS = ("loss event detected", "log: loss", "entries were lost", "entries lost")

_RAW_RECORD_FIELDS: tuple[str, ...] = (
    "record_id", "timestamp", "sender", "subsystem", "category", "event_message", "verbatim_line",
)

_TARGET_PREFIXES = ("remote:", "local:")

CommandRunner = Callable[[tuple[str, ...]], tuple[int, str, str]]


class OsEvidenceError(RuntimeError):
    """Raised when the OS-evidence instrument cannot produce admissible evidence."""


@dataclass(frozen=True)
class CaptureWindow:
    started_at: str
    finished_at: str
    started_monotonic_ns: int
    finished_monotonic_ns: int
    boot_id: str


@dataclass(frozen=True)
class RawOsRecord:
    record_id: str
    timestamp: str
    sender: str
    subsystem: str
    category: str
    event_message: str
    verbatim_line: str


@dataclass(frozen=True)
class ParsedDenial:
    child_pid: int
    action_token: str
    operation: str
    target_form: str


@dataclass(frozen=True)
class CandidateSelection:
    observed_stage: str
    candidate_count: int
    failure_code: str | None


@dataclass(frozen=True)
class OsEvidenceCapture:
    schema_version: str
    probe_execution_id: str
    child_pid: int
    window: CaptureWindow
    predicate: str
    command: tuple[str, ...]
    records: tuple[RawOsRecord, ...]
    loss_reported: bool
    query_status: str
    capture_digest: str
    normalized_digest: str
    evidence_path: str


def run_command(argv: tuple[str, ...]) -> tuple[int, str, str]:
    """Default command runner: a tuple argv with no shell and no interpolation."""
    completed = subprocess.run(
        list(argv),
        capture_output=True,
        text=True,
        shell=False,
        check=False,
    )
    return completed.returncode, completed.stdout, completed.stderr


def build_capture_predicate(*, child_pid: int) -> str:
    """Anchored ``(<pid>)`` predicate; never a bare PID substring."""
    if isinstance(child_pid, bool) or not isinstance(child_pid, int) or child_pid <= 0:
        raise OsEvidenceError("OS_EVIDENCE_CHILD_PID_INVALID: child_pid must be a positive integer")
    return (
        f'subsystem == "{SANDBOX_REPORTING_SUBSYSTEM}" AND '
        f'category == "{SANDBOX_VIOLATION_CATEGORY}" AND '
        f'eventMessage CONTAINS "({int(child_pid)})"'
    )


def _parse_wall_clock(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _validate_window(window: CaptureWindow, max_window_seconds: float) -> None:
    if not isinstance(window, CaptureWindow):
        raise OsEvidenceError("OS_EVIDENCE_WINDOW_INVALID: window must be a CaptureWindow")
    if not window.started_at or not window.finished_at or not window.boot_id:
        raise OsEvidenceError(
            "OS_EVIDENCE_WINDOW_INVALID: started_at, finished_at and boot_id must be non-empty"
        )
    if not isinstance(max_window_seconds, (int, float)) or max_window_seconds <= 0:
        raise OsEvidenceError("OS_EVIDENCE_WINDOW_INVALID: max_window_seconds must be positive")
    try:
        started = _parse_wall_clock(window.started_at)
        finished = _parse_wall_clock(window.finished_at)
    except (TypeError, ValueError) as exc:
        raise OsEvidenceError(
            f"OS_EVIDENCE_WINDOW_INVALID: unparseable window timestamp: {exc}"
        ) from exc
    if finished < started:
        raise OsEvidenceError("OS_EVIDENCE_WINDOW_INVALID: finished_at precedes started_at")
    if (finished - started).total_seconds() > max_window_seconds:
        raise OsEvidenceError("OS_EVIDENCE_WINDOW_INVALID: wall-clock window exceeds max_window_seconds")
    if (
        isinstance(window.started_monotonic_ns, bool)
        or isinstance(window.finished_monotonic_ns, bool)
        or not isinstance(window.started_monotonic_ns, int)
        or not isinstance(window.finished_monotonic_ns, int)
        or window.started_monotonic_ns <= 0
        or window.finished_monotonic_ns <= window.started_monotonic_ns
    ):
        raise OsEvidenceError(
            "OS_EVIDENCE_WINDOW_INVALID: monotonic window is not a positive forward interval"
        )
    monotonic_seconds = (window.finished_monotonic_ns - window.started_monotonic_ns) / 1_000_000_000
    if monotonic_seconds > max_window_seconds:
        raise OsEvidenceError("OS_EVIDENCE_WINDOW_INVALID: monotonic window exceeds max_window_seconds")


def _scan_loss(text: str) -> bool:
    lowered = text.lower()
    return any(marker in lowered for marker in _LOSS_MARKERS)


def _parse_records(stdout: str) -> tuple[tuple[RawOsRecord, ...], bool]:
    """Return ``(records, drifted)``; any malformed line is schema drift."""
    records: list[RawOsRecord] = []
    for line in stdout.splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            return (), True
        if not isinstance(row, dict) or set(row.keys()) != set(_RAW_RECORD_FIELDS):
            return (), True
        if not all(isinstance(row[field], str) for field in _RAW_RECORD_FIELDS):
            return (), True
        records.append(RawOsRecord(**{field: row[field] for field in _RAW_RECORD_FIELDS}))
    return tuple(records), False


def capture_os_denials(
    *,
    probe_execution_id: str,
    child_pid: int,
    window: CaptureWindow,
    command_runner: CommandRunner = run_command,
    log_path: str = DEFAULT_LOG_PATH,
    max_window_seconds: float = DEFAULT_MAX_WINDOW_SECONDS,
    settle_attempts: int = DEFAULT_SETTLE_ATTEMPTS,
) -> OsEvidenceCapture:
    """Capture PID-windowed sandbox denials through an injectable runner.

    The window and every argument are validated before the runner is called for
    the first time. The command is always a tuple argv; ``shell=True`` and
    string interpolation are never used.
    """
    _validate_window(window, max_window_seconds)
    if not isinstance(probe_execution_id, str) or not probe_execution_id:
        raise OsEvidenceError("OS_EVIDENCE_PROBE_ID_INVALID: probe_execution_id must be a non-empty string")
    if isinstance(settle_attempts, bool) or not isinstance(settle_attempts, int) or settle_attempts < 1:
        raise OsEvidenceError("OS_EVIDENCE_SETTLE_ATTEMPTS_INVALID: settle_attempts must be >= 1")
    if not isinstance(log_path, str) or not log_path.startswith("/"):
        raise OsEvidenceError("OS_EVIDENCE_LOG_PATH_INVALID: log_path must be an absolute path")
    if not callable(command_runner):
        raise OsEvidenceError("OS_EVIDENCE_RUNNER_INVALID: command_runner must be callable")

    predicate = build_capture_predicate(child_pid=child_pid)
    command: tuple[str, ...] = (
        log_path, "show", "--style", "ndjson", "--timezone", "UTC",
        "--start", window.started_at, "--end", window.finished_at,
        "--predicate", predicate,
    )

    records: tuple[RawOsRecord, ...] = ()
    loss_reported = False
    query_status = "PARTIAL"
    previous_digest: str | None = None

    for _ in range(settle_attempts):
        result = command_runner(command)
        if not isinstance(result, tuple) or len(result) != 3:
            loss_reported = True
            query_status = "UNKNOWN"
            break
        returncode, stdout, stderr = result
        if isinstance(returncode, bool) or not isinstance(returncode, int) or returncode != 0:
            loss_reported = True
            query_status = "UNKNOWN"
            break
        if not isinstance(stdout, str) or not isinstance(stderr, str):
            loss_reported = True
            query_status = "UNKNOWN"
            break
        if _scan_loss(stderr) or _scan_loss(stdout):
            loss_reported = True
            query_status = "UNKNOWN"
            break
        parsed_records, drifted = _parse_records(stdout)
        if drifted:
            loss_reported = True
            query_status = "UNKNOWN"
            break
        records = parsed_records
        digest = normalized_evidence_digest(records)
        if previous_digest is not None and digest == previous_digest:
            query_status = "COMPLETE"
            break
        previous_digest = digest
    else:
        query_status = "PARTIAL"

    if query_status not in OS_EVIDENCE_QUERY_STATUSES:
        raise OsEvidenceError(f"OS_EVIDENCE_QUERY_STATUS_INVALID: {query_status!r}")

    capture_digest = hashlib.sha256(
        "\n".join(record.verbatim_line for record in records).encode("utf-8")
    ).hexdigest()

    return OsEvidenceCapture(
        schema_version=OS_EVIDENCE_SCHEMA,
        probe_execution_id=probe_execution_id,
        child_pid=child_pid,
        window=window,
        predicate=predicate,
        command=command,
        records=records,
        loss_reported=loss_reported,
        query_status=query_status,
        capture_digest=capture_digest,
        normalized_digest=normalized_evidence_digest(records),
        evidence_path=f"evidence/{probe_execution_id}.ndjson",
    )


def parse_sandbox_violation(record: RawOsRecord) -> ParsedDenial | None:
    """Full anchored parse; ``None`` on any non-match, drift or redaction.

    ``<private>`` redaction fails closed: a redacted record is never admitted
    as evidence even when the surrounding shape looks admissible.
    """
    message = getattr(record, "event_message", None)
    if not isinstance(message, str) or not message or _PRIVATE_MARKER in message:
        return None
    match = _SANDBOX_VIOLATION_PATTERN.match(message)
    if match is None:
        return None
    child_pid_text, action_token, operation, target_form = match.groups()
    return ParsedDenial(
        child_pid=int(child_pid_text),
        action_token=action_token,
        operation=operation,
        target_form=target_form,
    )


def _split_target_host_port(target: str) -> tuple[str, str | None]:
    rest = target
    for prefix in _TARGET_PREFIXES:
        if rest.startswith(prefix):
            rest = rest[len(prefix):]
            break
    if rest.startswith("["):
        end = rest.find("]")
        if end == -1:
            return rest, None
        return rest, rest[1:end]
    if ":" not in rest:
        return rest, None
    host, _, _port = rest.rpartition(":")
    return rest, host


def _is_literal_address_target(target: str) -> bool:
    _rest, host = _split_target_host_port(target)
    if not host:
        return False
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return False
    return True


def classify_stage(parsed: ParsedDenial) -> str:
    """The closed stage mapping; never a positive stage for a non-candidate."""
    if not isinstance(parsed, ParsedDenial) or parsed.operation != NETWORK_OUTBOUND_OPERATION:
        return NOT_OBSERVED
    target = parsed.target_form
    if not isinstance(target, str) or not target or _PRIVATE_MARKER in target:
        return NOT_OBSERVED
    if target == MDNSRESPONDER_TARGET:
        return RESOLVER_SUPPORT
    wildcard = _REMOTE_WILDCARD_PORT_PATTERN.match(target)
    if wildcard is not None:
        return RESOLVER_SUPPORT if int(wildcard.group(1)) == _RESOLVER_PORT else TRANSPORT
    if _is_literal_address_target(target):
        return TRANSPORT
    return NOT_OBSERVED


def _selection_window_bounds(window: CaptureWindow) -> tuple[datetime, datetime] | None:
    if not isinstance(window, CaptureWindow):
        return None
    if not window.started_at or not window.finished_at:
        return None
    try:
        started = _parse_wall_clock(window.started_at)
        finished = _parse_wall_clock(window.finished_at)
    except (TypeError, ValueError):
        return None
    if finished < started:
        return None
    return started, finished


def _timestamp_in_window(timestamp: str, started: datetime, finished: datetime) -> bool:
    if not isinstance(timestamp, str) or not timestamp:
        return False
    try:
        observed = _parse_wall_clock(timestamp)
    except (TypeError, ValueError):
        return False
    return started <= observed <= finished


def select_single_candidate(
    records: Iterable[RawOsRecord],
    *,
    child_pid: int,
    window: CaptureWindow,
) -> CandidateSelection:
    """The SET condition for attribution (spec A3/A6, sections 10.1-10.6).

    Admit iff the in-window, kernel-sender, PID-anchored, ``network-outbound``
    record set contains exactly one admissible resolver-support cluster and zero
    transport-class records. Otherwise fail closed as ``NOT_OBSERVED``.
    """
    bounds = _selection_window_bounds(window)
    if bounds is None:
        return CandidateSelection(NOT_OBSERVED, 0, ATTRIBUTION_LINKAGE_BROKEN)
    started, finished = bounds

    admissible: list[tuple[RawOsRecord, ParsedDenial]] = []
    for record in records:
        parsed = parse_sandbox_violation(record)
        if parsed is None:
            continue
        if parsed.operation != NETWORK_OUTBOUND_OPERATION:
            continue
        if parsed.child_pid != child_pid:
            continue
        if not isinstance(record.sender, str) or record.sender != KERNEL_SENDER:
            continue
        if record.subsystem != SANDBOX_REPORTING_SUBSYSTEM or record.category != SANDBOX_VIOLATION_CATEGORY:
            continue
        if not _timestamp_in_window(record.timestamp, started, finished):
            continue
        admissible.append((record, parsed))

    if not admissible:
        return CandidateSelection(NOT_OBSERVED, 0, ATTRIBUTION_LINKAGE_BROKEN)

    resolver_clusters: dict[tuple[str, str, str], int] = {}
    transport_present = False
    for _record, parsed in admissible:
        stage = classify_stage(parsed)
        if stage == TRANSPORT:
            transport_present = True
        elif stage == RESOLVER_SUPPORT:
            key = (stage, parsed.operation, parsed.target_form)
            resolver_clusters[key] = resolver_clusters.get(key, 0) + 1

    candidate_count = len(resolver_clusters)
    if transport_present or candidate_count > 1:
        return CandidateSelection(NOT_OBSERVED, candidate_count, ATTRIBUTION_MULTIPLE_CANDIDATES)
    if candidate_count == 1:
        return CandidateSelection(RESOLVER_SUPPORT, candidate_count, None)
    return CandidateSelection(NOT_OBSERVED, 0, ATTRIBUTION_LINKAGE_BROKEN)


def normalized_evidence_digest(records: Iterable[RawOsRecord]) -> str:
    """Repeatability digest over ordered ``(rule class, operation class, target form)``.

    Timestamps, PIDs, record ids and raw verbatim lines never contribute.
    """
    entries: list[list[str]] = []
    for record in records:
        parsed = parse_sandbox_violation(record)
        if parsed is None:
            entries.append([NOT_OBSERVED, "<unparseable>", "<unparseable>"])
            continue
        entries.append([classify_stage(parsed), parsed.operation, parsed.target_form])
    payload = json.dumps(entries, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
