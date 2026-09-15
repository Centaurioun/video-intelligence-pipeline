#!/usr/bin/env python3
"""Run the already-built signed Stage-B app twice and close its evidence.

This is deliberately a controller, not a build system: it refuses relative
paths and has no build, SwiftPM, or codesign-mutating operation.  Each attempt
gets a fresh output root; the app bundle digest is bound before and after both
attempts.

The controller is also the v2 *producer* for the receipt envelope.  It:

* projects the observed entitlement plist into the closed v2 entitlements object
  (never the raw plist mapping, which the v2 closure forbids);
* binds the stable run-configuration identity and the target-safety artifact
  reference that the closed 15-key ``RunnerConfig`` cannot carry to the worker;
* captures the dedicated child's real-PID, marker-derived-window OS denials with
  :func:`capture_os_denials` and persists ``evidence/hostname.ndjson`` inside the
  repeat root; and
* normalizes the dynamic loopback/proxy listener ports in the repeatability
  projection.

It authors no verifier-derived security conclusion: no ``boundary``,
``outcome``, ``observed_stage``, ``target_safety_state``, ``verdict``, or any
other DERIVED field is written here.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import time
from typing import Any, Callable, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CERT = "/usr/bin/codesign"

_SRC = ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from gate0.canonical_json import canonical_bytes, canonical_text  # noqa: E402
from gate0.feasibility.macos_stage_b_contract import (  # noqa: E402
    HOSTNAME_PROBE_KEY_V2,
    V2_SCOPE_VALUES,
    WORKER_SCHEMA_VERSION_V2,
    validate_stage_b_v2_receipt,
)
from gate0.feasibility.macos_stage_b_os_evidence import (  # noqa: E402
    DEFAULT_MAX_WINDOW_SECONDS,
    OS_EVIDENCE_SCHEMA,
    CaptureWindow,
    OsEvidenceError,
    capture_os_denials,
    normalized_evidence_digest,
    run_command,
)
from gate0.feasibility.macos_stage_b_receipt import (  # noqa: E402
    assemble_stage_b_v2_receipt,
)
from gate0.identity import digest_bytes  # noqa: E402

# The one v2 scope the controller may produce.  Binding it to the contract at
# import time means a contract change cannot silently leave this producer on a
# stale scope value.
RECEIPT_SCOPE = "SYNTHETIC_ONLY"
if RECEIPT_SCOPE not in V2_SCOPE_VALUES:
    raise ValueError("CONTROLLER_SCOPE_NOT_IN_CONTRACT")

HOSTNAME_EVIDENCE_REF = "evidence/hostname.ndjson"
HOSTNAME_DIGEST_REF = "evidence/hostname.digests.json"
CAPTURE_WINDOW_OBSERVED = "OBSERVED"
ENVIRONMENT_SANITATION_SATISFIED = "SATISFIED"
# The only worker subreceipt terminal status this producer may certify.
WORKER_RECEIPT_STATUS_SUCCEEDED = "SUCCEEDED"

# §16: dynamically assigned listener ports are legitimate run variance and are
# normalized rather than compared.
DYNAMIC_PORT_KEYS = ("loopback_port", "proxy_port")
DYNAMIC_PORT_SENTINEL = "<dynamic>"

CommandRunner = Callable[[tuple[str, ...]], tuple[int, str, str]]


def sha256_path(path: Path) -> str:
    """Hash a file or deterministic directory tree, including relative names."""
    path = path.resolve()
    if path.is_file():
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    if not path.is_dir():
        raise ValueError(f"PATH_NOT_FOUND:{path}")
    digest = hashlib.sha256()
    for child in sorted((p for p in path.rglob("*") if p.is_file()), key=lambda p: str(p.relative_to(path))):
        digest.update(str(child.relative_to(path)).encode("utf-8"))
        digest.update(sha256_path(child).encode("ascii"))
    return digest.hexdigest()


def absolute(path: str, label: str) -> Path:
    value = Path(path)
    if not value.is_absolute():
        raise ValueError(f"{label.upper()}_MUST_BE_ABSOLUTE")
    return value.resolve()


def absolute_preserve_symlink(path: str, label: str) -> Path:
    """Validate an absolute executable path without collapsing venv links."""
    value = Path(path)
    if not value.is_absolute():
        raise ValueError(f"{label.upper()}_MUST_BE_ABSOLUTE")
    return value.absolute()


def app_executable(app: Path) -> Path:
    executable = app / "Contents" / "MacOS" / "StageBSandboxRunner" if app.is_dir() else app
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise ValueError(f"SIGNED_APP_EXECUTABLE_MISSING:{executable}")
    return executable


def _run(argv: Sequence[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(list(argv), capture_output=True, text=True, check=check)


def entitlement_inventory(observed: Mapping[str, Any], *, complete: bool) -> dict[str, Any]:
    """Project an observed entitlement plist into the closed v2 entitlements object.

    The declarative v2 entitlements object sets ``additionalProperties: false``,
    so the raw plist mapping -- which carries keys this closure does not define --
    must never be copied through.  ``inventory_complete`` records whether the
    signed inventory was actually observed and parsed, and ``temporary_exceptions``
    lists the observed temporary-exception keys.  Both are required before
    ``network_authorization_closure`` (C13) can be SATISFIED, so their absence
    fails closed rather than reading as "no exceptions".
    """
    temporary_exceptions = sorted(
        key for key in observed
        if isinstance(key, str) and key.startswith("com.apple.security.temporary-exception."))
    return {
        "app_sandbox": observed.get("com.apple.security.app-sandbox") is True,
        "network_client": observed.get("com.apple.security.network.client", False) is True,
        "network_server": observed.get("com.apple.security.network.server", False) is True,
        "inherit": observed.get("com.apple.security.inherit", False) is True,
        "inventory_complete": bool(complete),
        "temporary_exceptions": temporary_exceptions,
    }


def inspect_signature(app: Path, codesign: Path = Path(DEFAULT_CERT)) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Observe codesign metadata without changing the bundle."""
    if not codesign.is_absolute():
        raise ValueError("CODESIGN_MUST_BE_ABSOLUTE")
    try:
        _run((str(codesign), "--verify", "--strict", "--verbose=4", str(app)))
        detail = _run((str(codesign), "-dvvv", str(app)), check=False)
        requirement = _run((str(codesign), "-d", "-r-", str(app)), check=False)
        entitlement = _run((str(codesign), "-d", "--entitlements", ":-", str(app)), check=False)
    except OSError as exc:
        raise ValueError(f"CODESIGN_OBSERVATION_FAILED:{exc}") from exc
    if detail.returncode or requirement.returncode:
        raise ValueError("SIGNATURE_NOT_VALID")
    identity = next((line.split("=", 1)[1] for line in detail.stderr.splitlines() if line.startswith("Authority=") and "=" in line), "")
    designated = requirement.stderr.strip() or requirement.stdout.strip()
    if not identity or not designated:
        raise ValueError("SIGNING_IDENTITY_NOT_OBSERVED")
    raw = entitlement.stdout.encode() if entitlement.stdout.strip() else entitlement.stderr.encode()
    observed: dict[str, Any] = {}
    parsed = False
    try:
        start, end = raw.find(b"<?xml"), raw.find(b"</plist>")
        if start >= 0 and end >= 0:
            observed = dict(plistlib.loads(raw[start:end + len(b"</plist>")]))
            parsed = True
    except (ValueError, plistlib.InvalidFileException):
        observed = {}
    normalized = entitlement_inventory(observed, complete=parsed)
    return (
        {"signature_status": "VALID", "identity": identity, "designated_requirement": designated},
        {"app_sandbox": normalized["app_sandbox"]},
        normalized,
    )


def launch_sentinel(script: Path, duration: float = 120.0) -> tuple[subprocess.Popen[str], dict[str, int]]:
    if not script.is_absolute():
        raise ValueError("SENTINEL_MUST_BE_ABSOLUTE")
    proc = subprocess.Popen([sys.executable, str(script), "--duration", str(duration)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    assert proc.stdout is not None
    line = proc.stdout.readline()
    if not line:
        stderr = proc.stderr.read() if proc.stderr else ""
        proc.kill()
        raise ValueError(f"SENTINEL_PORTS_NOT_OBSERVED:{stderr.strip()}")
    try:
        ports = json.loads(line)["listeners"]
        result = {"loopback": int(ports["loopback"]), "proxy": int(ports["proxy"])}
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        proc.kill()
        raise ValueError("SENTINEL_PORTS_INVALID") from exc
    return proc, result


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"JSON_READ_FAILED:{path}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"JSON_MUST_BE_OBJECT:{path}")
    return value


def repeatability_projection(config: Mapping[str, Any]) -> dict[str, Any]:
    """The §16 repeat-comparison projection of a run configuration.

    ``loopback_port``/``proxy_port`` are assigned by the sentinel per attempt, so
    they are normalized to one sentinel value instead of being compared as
    identity-bearing measurements.
    """
    projected = dict(config)
    for key in DYNAMIC_PORT_KEYS:
        if key in projected:
            projected[key] = DYNAMIC_PORT_SENTINEL
    return projected


def run_config_projection_digest(config: Mapping[str, Any]) -> str:
    """Digest of the port-normalized run configuration (repeat identity)."""
    return digest_bytes(canonical_bytes(repeatability_projection(config)))


def run_config_digest(path: Path) -> str:
    """The stable run-configuration identity bound by the target-safety artifact."""
    return sha256_path(path)


def _hostname_row(worker_receipt: Mapping[str, Any]) -> Mapping[str, Any]:
    network = worker_receipt.get("network")
    probes = network.get("probes") if isinstance(network, Mapping) else None
    row = probes.get(HOSTNAME_PROBE_KEY_V2) if isinstance(probes, Mapping) else None
    return row if isinstance(row, Mapping) else {}


def _parse_wall_clock(value: str) -> datetime:
    """Mirror of the host-side instrument's ``_parse_wall_clock``.

    ``gate0.feasibility.macos_stage_b_os_evidence._parse_wall_clock`` is
    module-private, so the identical ISO-8601 acceptance rule and timezone
    normalization are mirrored here (naive timestamps read as UTC, aware ones
    converted to UTC) instead of inventing a divergent second parser.  The
    window cap itself is imported, never copied.
    """
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _capture_window(row: Mapping[str, Any]) -> CaptureWindow | None:
    """The dedicated child's own marker-derived window, or ``None`` when unusable.

    Only a window the child itself emitted (``window_state == OBSERVED``) with a
    usable wall-clock pair plus a forward monotonic interval is admissible; a
    parent-timed substitute is never manufactured.

    The wall-clock pair is validated here as well as inside the instrument: both
    timestamps must parse as ISO-8601, must be ordered, and must span no more
    than the instrument's own exported ``DEFAULT_MAX_WINDOW_SECONDS``.  An
    inadmissible pair is refused as ``None`` -- an explicit ``NOT_OBSERVED``
    capture document -- rather than being handed to ``capture_os_denials``,
    whose ``OsEvidenceError`` would otherwise crash the controller.
    """
    window = row.get("attribution_window")
    if not isinstance(window, Mapping) or window.get("window_state") != CAPTURE_WINDOW_OBSERVED:
        return None
    started_at, finished_at = window.get("started_at"), window.get("finished_at")
    started_ns, finished_ns = window.get("started_monotonic_ns"), window.get("finished_monotonic_ns")
    boot_id = window.get("boot_id")
    if not isinstance(started_at, str) or not started_at:
        return None
    if not isinstance(finished_at, str) or not finished_at:
        return None
    if isinstance(started_ns, bool) or not isinstance(started_ns, int) or started_ns <= 0:
        return None
    if isinstance(finished_ns, bool) or not isinstance(finished_ns, int) or finished_ns <= started_ns:
        return None
    if not isinstance(boot_id, str) or not boot_id:
        return None
    try:
        started_clock = _parse_wall_clock(started_at)
        finished_clock = _parse_wall_clock(finished_at)
    except (TypeError, ValueError):
        return None
    if finished_clock < started_clock:
        return None
    if (finished_clock - started_clock).total_seconds() > DEFAULT_MAX_WINDOW_SECONDS:
        return None
    return CaptureWindow(started_at=started_at, finished_at=finished_at,
                         started_monotonic_ns=started_ns,
                         finished_monotonic_ns=finished_ns, boot_id=boot_id)


def _serialize_capture(capture: Any, *, evidence_ref: str) -> dict[str, Any]:
    """The retained capture envelope the v2 verifier reloads from the repeat root."""
    return {
        "schema_version": capture.schema_version,
        "probe_execution_id": capture.probe_execution_id,
        "child_pid": capture.child_pid,
        "window": {
            "started_at": capture.window.started_at,
            "finished_at": capture.window.finished_at,
            "started_monotonic_ns": capture.window.started_monotonic_ns,
            "finished_monotonic_ns": capture.window.finished_monotonic_ns,
            "boot_id": capture.window.boot_id,
        },
        "predicate": capture.predicate,
        "command": list(capture.command),
        "records": [
            {"record_id": record.record_id, "timestamp": record.timestamp,
             "sender": record.sender, "subsystem": record.subsystem,
             "category": record.category, "event_message": record.event_message,
             "verbatim_line": record.verbatim_line}
            for record in capture.records
        ],
        "loss_reported": capture.loss_reported,
        "query_status": capture.query_status,
        "capture_digest": capture.capture_digest,
        "normalized_digest": capture.normalized_digest,
        "evidence_path": evidence_ref,
    }


def _not_observed_capture_document(*, probe_execution_id: str) -> dict[str, Any]:
    """An explicit ``NOT_OBSERVED`` capture when no admissible child window exists.

    The document retains an empty record set and ``query_status == "UNKNOWN"`` so
    the verifier derives ``NOT_OBSERVED``; it never invents a denial, a PID, or a
    window.
    """
    return {
        "schema_version": OS_EVIDENCE_SCHEMA,
        "probe_execution_id": probe_execution_id,
        "child_pid": None,
        "window": {"started_at": None, "finished_at": None,
                   "started_monotonic_ns": None, "finished_monotonic_ns": None,
                   "boot_id": None},
        "predicate": None,
        "command": [],
        "records": [],
        "loss_reported": False,
        "query_status": "UNKNOWN",
        "capture_digest": digest_bytes(b""),
        "normalized_digest": normalized_evidence_digest(()),
        "evidence_path": HOSTNAME_EVIDENCE_REF,
    }


def capture_attempt_evidence(*, repeat_root: Path, worker_receipt: Mapping[str, Any],
                             command_runner: CommandRunner = run_command) -> dict[str, Any]:
    """Capture the dedicated child's PID-windowed OS denials after the app exits.

    The child's *real* PID (``DedicatedProbeExecution.pid`` as persisted in the
    worker subreceipt) and the child's own marker-derived window are the only
    attribution anchors used.  When either is absent the capture is an explicit
    ``NOT_OBSERVED`` document written to the same reference, so the receipt row's
    ``os_evidence_ref`` always resolves and the verifier fails closed.

    Returns the retained capture envelope written to
    ``<repeat_root>/evidence/hostname.ndjson``.
    """
    row = _hostname_row(worker_receipt)
    probe_execution_id = row.get("probe_execution_id")
    if not isinstance(probe_execution_id, str) or not probe_execution_id:
        probe_execution_id = f"stage-b-probe-{HOSTNAME_PROBE_KEY_V2}"
    child_pid = row.get("process_identity")
    window = _capture_window(row)
    if window is None or isinstance(child_pid, bool) or not isinstance(child_pid, int) or child_pid <= 0:
        document = _not_observed_capture_document(probe_execution_id=probe_execution_id)
    else:
        # Defence in depth behind ``_capture_window``: any residual instrument
        # refusal (``OsEvidenceError`` or a plain ``RuntimeError``) is an
        # explicit NOT_OBSERVED capture document, never a controller crash with
        # no receipt and no capture record.
        try:
            capture = capture_os_denials(
                probe_execution_id=probe_execution_id,
                child_pid=child_pid,
                window=window,
                command_runner=command_runner,
            )
        except (OsEvidenceError, RuntimeError):
            document = _not_observed_capture_document(probe_execution_id=probe_execution_id)
        else:
            document = _serialize_capture(capture, evidence_ref=HOSTNAME_EVIDENCE_REF)
    evidence_dir = repeat_root / "evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / "hostname.ndjson").write_text(canonical_text(document), encoding="utf-8")
    (evidence_dir / "hostname.digests.json").write_text(
        canonical_text({
            "capture_digest": document["capture_digest"],
            "normalized_digest": document["normalized_digest"],
            "record_count": len(document["records"]),
            "query_status": document["query_status"],
        }), encoding="utf-8")
    return document


def require_admissible_worker_receipt(worker: Mapping[str, Any]) -> None:
    """Fail closed unless the worker subreceipt is a clean, identity-stable success.

    The v2 assembler embeds the worker subreceipt verbatim and the v2 verifier
    does not re-derive either the worker's own terminal ``status`` or its
    before/after immutable identity, so a receipt assembled from a
    ``NEEDS_WORK``/absent-status worker, or from one whose
    ``immutable_identity_before`` differs from its ``immutable_identity_after``,
    would be certified as a clean attempt while carrying an integrity alarm.

    Both conditions are integrity failures, so the producer refuses before
    assembly.  ``ValueError`` keeps the caller on ``main``'s controlled
    ``BLOCKED:`` / exit-20 path; it never crashes with a traceback.
    """
    if not isinstance(worker, Mapping):
        raise ValueError("WORKER_RECEIPT_MUST_BE_OBJECT")
    status = worker.get("status")
    if status != WORKER_RECEIPT_STATUS_SUCCEEDED:
        raise ValueError(f"WORKER_RECEIPT_STATUS_NOT_SUCCEEDED:{status!r}")
    if worker.get("immutable_identity_before") != worker.get("immutable_identity_after"):
        raise ValueError("WORKER_IMMUTABLE_IDENTITY_CHANGED")


def build_v2_receipt(*, run_id: str, worker: Mapping[str, Any], attestation: Mapping[str, Any],
                     signing: Mapping[str, Any], bundle: Mapping[str, Any],
                     entitlements: Mapping[str, Any], app: Path, config: Mapping[str, Any],
                     run_config_identity: str, target_safety_ref: str) -> dict[str, Any]:
    """Assemble and validate the v2 receipt from already-observed evidence.

    The closed 15-key ``RunnerConfig`` cannot carry ``target_safety_validation_ref``
    or the controller-selected evidence path, so the controller binds both onto
    the worker's hostname row *before* assembly: the assembler embeds the worker
    subreceipt and copies its network section, so the bound row is what the
    verifier resolves.

    ``environment_sanitation_state`` is a DECLARED observation that the worker
    reached completion: the worker raises before writing its subreceipt when
    ``environment_boundary_violations()`` is non-empty
    (``macos_stage_b_worker.run_worker``), so a persisted v2 worker subreceipt is
    the observation that the checked child environment was sanitized.

    A worker subreceipt that is not a clean ``SUCCEEDED`` run, or whose immutable
    identity changed across the attempt, is refused before assembly: the v2
    verifier re-derives neither, so embedding it would certify an integrity
    alarm.
    """
    require_admissible_worker_receipt(worker)
    row = _hostname_row(worker)
    if not row:
        raise ValueError("HOSTNAME_PROBE_ROW_MISSING")
    # Bind the two producer references the closed 15-key RunnerConfig cannot
    # carry to the worker: the controller-selected capture and the target-safety
    # artifact the verifier must resolve for C15.  The row object is shared with
    # the worker subreceipt the assembler embeds, so both copies are bound.
    row["os_evidence_ref"] = HOSTNAME_EVIDENCE_REF
    row["target_safety_validation_ref"] = target_safety_ref
    receipt = assemble_stage_b_v2_receipt(
        run_id=run_id, scope=RECEIPT_SCOPE,
        worker_receipt=worker, runner_attestation=attestation,
        signing=signing, bundle=bundle, entitlements=entitlements,
        prohibited_actions={"protected_media": False, "provider_cloud": False, "mps_cuda": False,
                            "issue17": False, "gate_promotion": False, "model_mutation": False,
                            "network_extension": False, "system_filtering": False},
        repeatability={
            "app_digest": sha256_path(app),
            "signature_identity": signing["identity"],
            "entitlements_digest": digest_bytes(canonical_bytes(entitlements)),
            "run_config_digest": run_config_identity,
            "run_config_projection_digest": run_config_projection_digest(config),
        },
    )
    # The top-level run-configuration identity C15 is derived against, and the
    # declared environment-sanitation observation.  Both are outside the v2
    # assembler's own signature; neither is a verifier-derived field.
    receipt["run_config_digest"] = run_config_identity
    receipt["environment_sanitation_state"] = ENVIRONMENT_SANITATION_SATISFIED
    return validate_stage_b_v2_receipt(receipt)


def run_attempt(*, app: Path, repeat_root: Path, config: Mapping[str, Any], sentinel: Path,
                signing: Mapping[str, Any], bundle: Mapping[str, Any], entitlements: Mapping[str, Any],
                wrapper: Path, run_id: str, repeatability: Mapping[str, Any],
                run_config_identity: str, target_safety_ref: str,
                command_runner: CommandRunner = run_command) -> Path:
    repeat_root.mkdir(parents=True, exist_ok=False)
    sentinel_process, ports = launch_sentinel(sentinel)
    try:
        actual = dict(config)
        actual.update({"run_id": run_id, "output_root": str(repeat_root),
                       "worker_receipt": str(repeat_root / "worker.json"),
                       "runner_attestation": str(repeat_root / "runner.json"),
                       "loopback_port": ports["loopback"], "proxy_port": ports["proxy"]})
        config_path = repeat_root / "config.json"
        config_path.write_text(json.dumps(actual, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        executable = app_executable(app)
        result = _run((str(executable), str(config_path)), check=False)
        (repeat_root / "controller.stdout.log").write_text(result.stdout or "", encoding="utf-8")
        (repeat_root / "controller.stderr.log").write_text(result.stderr or "", encoding="utf-8")
        if result.returncode:
            raise ValueError(f"SIGNED_APP_FAILED:{result.returncode}")
        worker = _read_json(repeat_root / "worker.json")
        attestation = _read_json(repeat_root / "runner.json")
        if worker.get("schema_version") != WORKER_SCHEMA_VERSION_V2:
            raise ValueError("WORKER_SUBRECEIPT_NOT_V2")
        # Fail closed before any capture or assembly: a non-SUCCEEDED worker or a
        # changed immutable identity is an integrity alarm the v2 verifier does
        # not re-derive.
        require_admissible_worker_receipt(worker)
        capture_attempt_evidence(repeat_root=repeat_root, worker_receipt=worker,
                                 command_runner=command_runner)
        receipt = build_v2_receipt(
            run_id=run_id, worker=worker, attestation=attestation,
            signing=signing, bundle=bundle, entitlements=entitlements, app=app,
            config=config, run_config_identity=run_config_identity,
            target_safety_ref=target_safety_ref)
        receipt_path = repeat_root / "receipt.json"
        receipt_path.write_text(canonical_text(receipt), encoding="utf-8")
        return receipt_path
    finally:
        sentinel_process.terminate()
        try:
            sentinel_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            sentinel_process.kill()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", required=True)
    parser.add_argument("--output-root", required=True)
    parser.add_argument("--repo-root", default=str(ROOT))
    parser.add_argument("--config-template")
    parser.add_argument("--run-config")
    parser.add_argument("--target-safety-artifact")
    parser.add_argument("--signing-metadata")
    parser.add_argument("--bundle-metadata")
    parser.add_argument("--entitlements-metadata")
    parser.add_argument("--python-executable")
    parser.add_argument("--model-root")
    parser.add_argument("--synthetic-root")
    parser.add_argument("--synthetic-media")
    parser.add_argument("--ffmpeg")
    parser.add_argument("--ffprobe")
    parser.add_argument("--deny-root")
    parser.add_argument("--expected-weights-sha256", default="")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--sentinel", default=str(ROOT / "scripts" / "stage-b-loopback-sentinel.py"))
    parser.add_argument("--verifier-wrapper", default=str(ROOT / "scripts" / "run-stage-b-feasibility.sh"))
    parser.add_argument("--codesign", default=DEFAULT_CERT)
    args = parser.parse_args(argv)
    try:
        app = absolute(args.app, "app"); output = absolute(args.output_root, "output_root")
        sentinel = absolute(args.sentinel, "sentinel"); wrapper = absolute(args.verifier_wrapper, "verifier_wrapper")
        if not wrapper.is_file() or not os.access(wrapper, os.X_OK):
            raise ValueError("VERIFIER_WRAPPER_MISSING")
        run_config_path = absolute(args.run_config, "run_config") if args.run_config else None
        target_safety_path = (absolute(args.target_safety_artifact, "target_safety_artifact")
                              if args.target_safety_artifact else None)
        executable = app_executable(app)
        before = sha256_path(app)
        signing, bundle, entitlements = inspect_signature(app, absolute(args.codesign, "codesign"))
        run_id = args.run_id or f"stage-b-{int(time.time())}"
        template_path = run_config_path or (
            absolute(args.config_template, "config_template") if args.config_template else None)
        template = _read_json(template_path) if template_path else {}
        metadata = {}
        for option, key in ((args.signing_metadata, "signing"), (args.bundle_metadata, "bundle"), (args.entitlements_metadata, "entitlements")):
            if option:
                metadata[key] = _read_json(absolute(option, key + "_metadata"))
        if metadata:
            for key, observed in (("signing", signing), ("bundle", bundle), ("entitlements", entitlements)):
                supplied = metadata.get(key)
                if supplied is not None and supplied != observed:
                    raise ValueError(f"{key.upper()}_METADATA_MISMATCH")
        values = {key: getattr(args, key) or template.get(key) for key in
                  ("repo_root", "python_executable", "model_root", "synthetic_root", "synthetic_media", "ffmpeg", "ffprobe", "deny_root")}
        if any(not value for value in values.values()):
            raise ValueError("CONFIG_TEMPLATE_FIELDS_MISSING")
        config = {key: str(absolute(values[key], key)) for key in
                  ("repo_root", "model_root", "synthetic_root", "synthetic_media", "ffmpeg", "ffprobe", "deny_root")}
        config["python_executable"] = str(absolute_preserve_symlink(values["python_executable"], "python_executable"))
        config["ffmpeg_path"], config["ffprobe_path"] = config.pop("ffmpeg"), config.pop("ffprobe")
        config["expected_weights_sha256"] = args.expected_weights_sha256
        # C15 binds the stable run-configuration identity when the operator
        # supplies the same file the target-safety artifact was generated
        # against.  Without it, the port-normalized projection is used and C15
        # fails closed (never a fabricated match).
        run_config_identity = (run_config_digest(run_config_path) if run_config_path is not None
                               else run_config_projection_digest(config))
        target_safety_ref = str(target_safety_path) if target_safety_path is not None else "NOT_OBSERVED"
        output.mkdir(parents=True, exist_ok=False)
        receipts = []
        for number in (1, 2):
            repeat_root = output / f"repeat-{number}"
            receipts.append(run_attempt(app=app, repeat_root=repeat_root, config=config, sentinel=sentinel,
                                        signing=signing, bundle=bundle, entitlements=entitlements,
                                        wrapper=wrapper, run_id=run_id, repeatability={},
                                        run_config_identity=run_config_identity,
                                        target_safety_ref=target_safety_ref))
        after = sha256_path(app)
        if before != after:
            raise ValueError("SIGNED_APP_MUTATED")
        verify = _run((str(wrapper), str(receipts[0]), str(receipts[1])), check=False)
        (output / "verifier.stdout.log").write_text(verify.stdout or "", encoding="utf-8")
        (output / "verifier.stderr.log").write_text(verify.stderr or "", encoding="utf-8")
        if verify.returncode:
            raise ValueError(f"VERIFIER_FAILED:{verify.returncode}")
        summary = {"status": "PASS", "app_sha256_before": before, "app_sha256_after": after,
                   "run_config_digest": run_config_identity,
                   "target_safety_validation_ref": target_safety_ref,
                   "evidence": [str(Path(path).parent / HOSTNAME_EVIDENCE_REF) for path in receipts],
                   "receipts": [str(p) for p in receipts], "verifier": "PASS"}
        (output / "controller-summary.json").write_text(json.dumps(summary, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(summary, sort_keys=True))
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"BLOCKED:{exc}", file=sys.stderr)
        return 20


RUN_EVIDENCE_SCHEMA = "stage-b-run-evidence.v1"


def write_run_evidence(directory: Path, *, run_id: str, run_config: Mapping[str, Any],
                       app_digest: str, entitlement_digest: str,
                       source_identity_digest: str, target_safety_artifact: Path) -> dict[str, Any]:
    """Persist the v3 run-evidence package for one prospective run.

    The package binds the run configuration, the signed app, the entitlement
    inventory and the execution-source identity to the target-safety artifact.
    Real App-Sandbox lifecycle/census feasibility is ``NOT_OBSERVED`` pre-live and
    is stamped as such: no pre-live package may claim a runtime observation, and
    the package explicitly records that the live probe was NOT executed.
    """
    from gate0.canonical_json import canonical_bytes
    from gate0.feasibility.macos_stage_b_contract import (
        CERTIFIED_STAGE_A_CANDIDATE_SHA,
        STAGE_B_SCHEMA_VERSION_V3,
        WORKER_SCHEMA_VERSION_V3,
    )

    directory = Path(directory)
    run_dir = directory / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    config_bytes = canonical_bytes(dict(run_config))
    artifact_path = Path(target_safety_artifact)
    package = {
        "schema_version": RUN_EVIDENCE_SCHEMA,
        "run_id": run_id,
        "execution_mode": run_config.get("execution_mode"),
        "target_literal": run_config.get("target_literal"),
        "receipt_schema_version": STAGE_B_SCHEMA_VERSION_V3,
        "worker_schema_version": WORKER_SCHEMA_VERSION_V3,
        "ruleset_version": run_config.get("ruleset_version", 1),
        "entitlement_inventory_digest": entitlement_digest,
        "run_config_digest": "sha256:" + hashlib.sha256(config_bytes).hexdigest(),
        "app_digest": app_digest,
        "execution_source_identity_digest": source_identity_digest,
        "historical_stage_a_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA,
        "target_safety_artifact": str(artifact_path),
        "target_safety_artifact_digest": (
            hashlib.sha256(artifact_path.read_bytes()).hexdigest()
            if artifact_path.is_file() else "NOT_OBSERVED"),
        "lifecycle_runtime_feasibility": "NOT_OBSERVED",
        "live_v3_probe_executed": False,
    }
    (run_dir / "run-evidence.json").write_text(
        json.dumps(package, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return package


if __name__ == "__main__":
    raise SystemExit(main())
