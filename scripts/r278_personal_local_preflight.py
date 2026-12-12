"""Run the model-free operational preflight for one frozen Personal Local argv.

This helper is task-scoped and consumes an independently bound release mapping
plus the exact effective CLI argument vector. It never creates output paths and
always cancels at the application's real consent boundary.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from gate0.canonical_json import canonical_bytes


SCHEMA_ID = "vip.r278.personal-local-operational-preflight.v1"
_CLI_PREFIX = ("-m", "vip_fvs.cli", "personal-local-run")
_FLAG_TO_EXPECTED = {
    "--workload": "workload_path",
    "--artifact-root": "artifact_root",
    "--pts-timebase-sha256": "pts_timebase_sha256",
    "--startup": "startup_path",
    "--startup-sha256": "startup_sha256",
    "--preview": "preview_path",
    "--preview-sha256": "preview_sha256",
    "--direct-modality-identity": "direct_modality_identity_path",
    "--attempt-id": "attempt_id",
}


class PreflightRejected(ValueError):
    """A fixed-code refusal that does not reveal local paths or private data."""


def effective_launch_sha256(argv: Sequence[str], working_directory: str) -> str:
    """Commit the exact vector and cwd used by preflight and any later replay."""
    return hashlib.sha256(canonical_bytes({
        "argv": list(argv), "working_directory": working_directory,
    })).hexdigest()


def _launch_options(argv: Sequence[str]) -> dict[str, str]:
    if (not isinstance(argv, (list, tuple)) or not argv or
            any(type(item) is not str for item in argv) or
            not Path(argv[0]).is_absolute() or tuple(argv[1:4]) != _CLI_PREFIX):
        raise PreflightRejected("EFFECTIVE_LAUNCH_VECTOR_INVALID")
    options: dict[str, str] = {}
    tail = argv[4:]
    if len(tail) % 2:
        raise PreflightRejected("EFFECTIVE_LAUNCH_VECTOR_INVALID")
    for flag, value in zip(tail[::2], tail[1::2]):
        if flag not in _FLAG_TO_EXPECTED or flag in options or not value:
            raise PreflightRejected("EFFECTIVE_LAUNCH_VECTOR_INVALID")
        options[flag] = value
    if set(options) != set(_FLAG_TO_EXPECTED):
        raise PreflightRejected("EFFECTIVE_LAUNCH_VECTOR_INVALID")
    return options


def _read_bytes(path: str, *, field: str) -> bytes:
    candidate = Path(path)
    if not candidate.is_absolute():
        raise PreflightRejected(f"{field}_PATH_INVALID")
    try:
        return candidate.read_bytes()
    except OSError as exc:
        raise PreflightRejected(f"{field}_UNAVAILABLE") from exc


def run_operational_preflight(
    record: Mapping[str, Any], *, runner: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    """Validate pins, regenerate the preview, then cancel the exact CLI vector.

    ``record.expected`` must come from the independently prepared release. The
    helper parses the frozen ``effective_argv`` rather than reconstructing a
    second command. Production preview regeneration runs before that same argv
    is passed to ``python -m vip_fvs.cli`` with a negative consent response.
    """
    if type(record) is not dict or record.get("schema_id") != SCHEMA_ID:
        raise PreflightRejected("PREFLIGHT_RECORD_INVALID")
    expected = record.get("expected")
    expected_sha = record.get("expected_sha256")
    argv = record.get("effective_argv")
    cwd_text = record.get("working_directory")
    argv_sha = record.get("effective_launch_sha256")
    required = {
        "artifact_root", "output_root", "workload_path", "workload_sha256",
        "pts_timebase_sha256", "startup_path", "startup_sha256", "preview_path",
        "preview_sha256", "direct_modality_identity_path",
        "direct_modality_identity_sha256", "query", "top_k", "preview_id",
        "attempt_id",
    }
    if (type(expected) is not dict or set(expected) != required or
            expected_sha != hashlib.sha256(canonical_bytes(expected)).hexdigest()):
        raise PreflightRejected("INDEPENDENT_EXPECTATIONS_INVALID")
    options = _launch_options(argv)
    if type(cwd_text) is not str or not Path(cwd_text).is_absolute():
        raise PreflightRejected("WORKING_DIRECTORY_INVALID")
    if argv_sha != effective_launch_sha256(argv, cwd_text):
        raise PreflightRejected("EFFECTIVE_LAUNCH_COMMITMENT_MISMATCH")

    for flag, expected_key in _FLAG_TO_EXPECTED.items():
        if options[flag] != expected[expected_key]:
            raise PreflightRejected("EFFECTIVE_LAUNCH_BINDING_MISMATCH")
    if (not Path(expected["artifact_root"]).is_absolute() or
            not Path(expected["output_root"]).is_absolute() or
            expected["artifact_root"] == expected["output_root"]):
        raise PreflightRejected("INPUT_OUTPUT_ROOT_BINDING_INVALID")
    if type(expected["top_k"]) is not int or expected["top_k"] <= 0:
        raise PreflightRejected("QUERY_BINDING_INVALID")

    # The existing output destination must still be unused. lexists catches a
    # dangling symlink as well as an existing file or directory.
    if os.path.lexists(expected["output_root"]):
        raise PreflightRejected("OUTPUT_ROOT_NOT_UNUSED")

    from gate0.canonical_json import canonical_bytes as json_canonical_bytes
    from vip_fvs.local_semantic import DirectModalityEG2Identity
    from vip_fvs.ordinary_v2_build import load_ordinary_v2_prepared_workload
    from vip_fvs.personal_local_video import (
        PersonalLocalStartupConfig, PersonalLocalWorkloadPreview,
        preview_personal_local_video_workload,
    )

    workload_raw = _read_bytes(expected["workload_path"], field="WORKLOAD")
    if hashlib.sha256(workload_raw).hexdigest() != expected["workload_sha256"]:
        raise PreflightRejected("WORKLOAD_COMMITMENT_MISMATCH")
    workload = load_ordinary_v2_prepared_workload(
        workload_raw,
        expected_workload_sha256=expected["workload_sha256"],
        expected_pts_timebase_evidence_sha256=expected["pts_timebase_sha256"],
    )

    startup_raw = _read_bytes(expected["startup_path"], field="STARTUP")
    if hashlib.sha256(startup_raw).hexdigest() != expected["startup_sha256"]:
        raise PreflightRejected("STARTUP_COMMITMENT_MISMATCH")
    startup = PersonalLocalStartupConfig.from_canonical_bytes(
        startup_raw, expected_sha256=expected["startup_sha256"],
    )
    if startup.output_root != expected["output_root"]:
        raise PreflightRejected("OUTPUT_ROOT_BINDING_MISMATCH")

    preview_raw = _read_bytes(expected["preview_path"], field="PREVIEW")
    if hashlib.sha256(preview_raw).hexdigest() != expected["preview_sha256"]:
        raise PreflightRejected("PREVIEW_COMMITMENT_MISMATCH")
    preview = PersonalLocalWorkloadPreview.from_canonical_bytes(
        preview_raw, expected_sha256=expected["preview_sha256"],
    )
    if (preview.output_root != expected["output_root"] or
            preview.workload_manifest_sha256 != expected["workload_sha256"] or
            preview.preview_id != expected["preview_id"] or
            preview.query != expected["query"] or preview.top_k != expected["top_k"]):
        raise PreflightRejected("PREVIEW_BINDING_MISMATCH")

    identity_raw = _read_bytes(
        expected["direct_modality_identity_path"], field="IDENTITY",
    )
    if hashlib.sha256(identity_raw).hexdigest() != expected["direct_modality_identity_sha256"]:
        raise PreflightRejected("IDENTITY_COMMITMENT_MISMATCH")
    try:
        identity_mapping = json.loads(identity_raw.decode("utf-8"))
        if json_canonical_bytes(identity_mapping) != identity_raw:
            raise ValueError("noncanonical")
        DirectModalityEG2Identity(**identity_mapping)
    except (TypeError, ValueError, UnicodeDecodeError) as exc:
        raise PreflightRejected("IDENTITY_INVALID") from exc

    try:
        current_preview = preview_personal_local_video_workload(
            workload=workload, artifact_root=Path(expected["artifact_root"]),
            startup=startup,
            expected_workload_sha256=expected["workload_sha256"],
            expected_pts_timebase_evidence_sha256=expected["pts_timebase_sha256"],
            query=preview.query, top_k=preview.top_k, preview_id=preview.preview_id,
            expected_startup_sha256=expected["startup_sha256"],
        )
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        raise PreflightRejected("PRODUCTION_PREVIEW_VALIDATION_FAILED") from exc
    if current_preview.sha256 != preview.sha256:
        raise PreflightRejected("PRODUCTION_PREVIEW_DIGEST_MISMATCH")

    # Reuse exactly the frozen argv and cwd. The CLI repeats the production
    # preview regeneration before showing consent; 'n' proves that its
    # pre-consent path completes without constructor entry or output creation.
    invoke = runner or subprocess.run
    try:
        completed = invoke(
            list(argv), cwd=cwd_text, input="n\n", capture_output=True,
            text=True, check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise PreflightRejected("PACKAGE_MODULE_CLI_UNAVAILABLE") from exc
    try:
        messages = []
        decoder = json.JSONDecoder()
        for line in completed.stdout.splitlines():
            cursor = 0
            while (start := line.find("{", cursor)) >= 0:
                try:
                    message, end = decoder.raw_decode(line[start:])
                except json.JSONDecodeError:
                    cursor = start + 1
                    continue
                if isinstance(message, dict):
                    messages.append(message)
                cursor = start + end
    except (TypeError, json.JSONDecodeError) as exc:
        raise PreflightRejected("PACKAGE_MODULE_CLI_OUTPUT_INVALID") from exc
    awaiting = any(message.get("status") == "AWAITING_ONE_TIME_CONFIRMATION" for message in messages)
    cancelled = next((m for m in reversed(messages) if m.get("status") == "CANCELLED"), None)
    if (completed.returncode != 0 or not awaiting or not cancelled or
            cancelled.get("constructor_entries") != 0):
        raise PreflightRejected("PACKAGE_MODULE_CLI_PRECONSENT_CHECK_FAILED")
    if os.path.lexists(expected["output_root"]):
        raise PreflightRejected("OUTPUT_ROOT_CREATED_DURING_PREFLIGHT")

    return {
        "status": "MODEL_FREE_PREFLIGHT_PASS",
        "effective_launch_sha256": argv_sha,
        "preview_sha256": current_preview.sha256,
        "production_preview_digest_match": True,
        "cli_reached_consent": True,
        "synthetic_consent_cancelled": True,
        "constructor_entries": 0,
        "output_root_still_absent": True,
    }
