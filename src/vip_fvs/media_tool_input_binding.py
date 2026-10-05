"""Closed-operation, capability-only local ffprobe/ffmpeg input binding."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import stat
import subprocess
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping

from .media_source import MediaSourceCapability, MediaSourceError


_INPUT_SLOT = "media_input"
_INPUT_ROLE = "source_media"
_INPUT_MARKER = "{media_input}"
_INTERVAL_RE = re.compile(r"\d+(?:\.\d+)?(?:%[+-]\d+(?:\.\d+)?)?\Z")


class ToolInputError(RuntimeError):
    """A media-tool input or its evidence failed validation."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _canonical_digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def _digest_string(value: object) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def _deep_freeze(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({key: _deep_freeze(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_deep_freeze(item) for item in value)
    return value


def _deep_thaw(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _deep_thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_deep_thaw(item) for item in value]
    return value


def _mint_record(record_type: type, values: Mapping[str, Any], marker: str) -> Any:
    """Create immutable evidence without exposing a caller-facing constructor."""
    value = object.__new__(record_type)
    for name, item in values.items():
        object.__setattr__(value, name, item)
    object.__setattr__(value, marker, True)
    return value


@dataclass(frozen=True, init=False, slots=True)
class ToolInvocationEvidence:
    source_occurrence: str
    attempt_id: str
    acquisition_id: str
    expected_sha256: str
    verified_sha256: str
    byte_count: int
    input_role: str
    input_slot: str
    executable_identity: Mapping[str, Any]
    operation: str
    normalized_config: Mapping[str, Any]
    argv_recipe: tuple[str, ...]
    configuration_sha256: str
    actual_invocation_sha256: str
    exit_code: int
    stdout: bytes
    stderr: bytes
    stdout_sha256: str
    _runner_minted: bool

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        raise TypeError("ToolInvocationEvidence is runner-minted")

    def to_record(self) -> dict[str, Any]:
        """Return descriptive provenance without the ephemeral snapshot path."""
        return {
            "source_occurrence": self.source_occurrence,
            "attempt_id": self.attempt_id,
            "acquisition_id": self.acquisition_id,
            "expected_sha256": self.expected_sha256,
            "verified_sha256": self.verified_sha256,
            "byte_count": self.byte_count,
            "input_role": self.input_role,
            "input_slot": self.input_slot,
            "executable_identity": _deep_thaw(self.executable_identity),
            "operation": self.operation,
            "normalized_config": _deep_thaw(self.normalized_config),
            "argv_recipe": list(self.argv_recipe),
            "configuration_sha256": self.configuration_sha256,
            "actual_invocation_sha256": self.actual_invocation_sha256,
            "exit_code": self.exit_code,
            "tool_stdout_sha256": self.stdout_sha256,
        }


@dataclass(frozen=True, init=False, slots=True)
class ParserBoundEvidence:
    invocation: ToolInvocationEvidence
    parser_evidence: Mapping[str, Any]
    _binder_minted: bool

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        raise TypeError("ParserBoundEvidence is binder-minted")

    def to_record(self) -> dict[str, Any]:
        return {"tool_invocation": self.invocation.to_record(), "parser_evidence": _deep_thaw(self.parser_evidence)}


def _tool_identity(executable: str | os.PathLike[str]) -> tuple[str, dict[str, Any]]:
    try:
        path = Path(executable).resolve(strict=True)
        info = path.stat()
        if not stat.S_ISREG(info.st_mode) or not os.access(path, os.X_OK):
            raise ToolInputError("EXECUTABLE_NOT_REGULAR")
        digest = hashlib.sha256()
        size = 0
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
                size += len(chunk)
        return str(path), {
            "path": str(path),
            "sha256": digest.hexdigest(),
            "byte_count": size,
            "identity_scope": "PRELAUNCH_PATH_OBSERVATION",
            "executed_bytes_proven": False,
        }
    except ToolInputError:
        raise
    except OSError as exc:
        raise ToolInputError("EXECUTABLE_UNAVAILABLE") from exc


def _build_recipe(operation: str, config: Mapping[str, Any] | None, executable_name: str) -> tuple[dict[str, Any], tuple[str, ...]]:
    if config is None:
        config = {}
    if not isinstance(config, Mapping):
        raise ToolInputError("TOOL_CONFIG_INVALID")
    if operation == "probe" and executable_name == "ffprobe":
        if set(config) - {"read_intervals"}:
            raise ToolInputError("TOOL_CONFIG_INVALID")
        normalized: dict[str, Any] = {}
        recipe = ["-v", "error", "-of", "json", "-show_streams"]
        if "read_intervals" in config:
            interval = config["read_intervals"]
            if not isinstance(interval, str) or not _INTERVAL_RE.fullmatch(interval):
                raise ToolInputError("TOOL_CONFIG_INVALID")
            normalized["read_intervals"] = interval
            recipe.extend(["-read_intervals", interval])
        recipe.append(_INPUT_MARKER)
    elif operation == "decode-seek" and executable_name == "ffmpeg":
        if set(config) != {"seek_seconds"}:
            raise ToolInputError("TOOL_CONFIG_INVALID")
        seek = config["seek_seconds"]
        if isinstance(seek, bool) or not isinstance(seek, (int, float)) or not math.isfinite(float(seek)) or seek < 0:
            raise ToolInputError("TOOL_CONFIG_INVALID")
        normalized = {"seek_seconds": format(float(seek), ".9g")}
        recipe = ("-v", "error", "-nostdin", "-ss", normalized["seek_seconds"], "-i", _INPUT_MARKER,
                  "-frames:v", "1", "-f", "null", "-")
    else:
        raise ToolInputError("TOOL_OPERATION_UNSUPPORTED")
    return normalized, tuple(recipe)


def _reject_source_aliases(capability: MediaSourceCapability, recipe: tuple[str, ...]) -> None:
    for arg in recipe:
        if arg == _INPUT_MARKER:
            continue
        if any(locator and locator in arg for locator in capability._source_locators):
            raise ToolInputError("SOURCE_LOCATOR_IN_RECIPE")
        try:
            candidate = Path(arg)
            info = candidate.stat()
        except (OSError, ValueError):
            continue
        if stat.S_ISREG(info.st_mode) and (info.st_dev, info.st_ino) == capability._source_identity:
            raise ToolInputError("ALTERNATE_MEDIA_INPUT")


def run_tool(capability: MediaSourceCapability, *, executable: str | os.PathLike[str],
             operation: str = "probe", config: Mapping[str, Any] | None = None,
             input_slot: str = _INPUT_SLOT, input_role: str = _INPUT_ROLE,
             timeout: float = 60.0) -> ToolInvocationEvidence:
    """Run one closed ffprobe/ffmpeg operation using a live snapshot capability.

    Probe accepts only ffprobe and one named source slot. Decode-seek accepts
    only one ffmpeg ``-i`` source slot and emits to the null muxer. The caller
    cannot supply argv, a second media path, a filter that opens media, or a
    fallback locator.
    """
    if type(capability) is not MediaSourceCapability:
        raise ToolInputError("LIVE_CAPABILITY_REQUIRED")
    try:
        capability._require_live()
    except (MediaSourceError, AttributeError) as exc:
        raise ToolInputError("CAPABILITY_EXPIRED") from exc
    if input_slot != _INPUT_SLOT or input_role != _INPUT_ROLE:
        raise ToolInputError("INPUT_SLOT_INVALID")
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or timeout <= 0:
        raise ToolInputError("TIMEOUT_INVALID")
    executable_path, executable_identity = _tool_identity(executable)
    executable_name = Path(executable_path).name
    normalized_config, recipe = _build_recipe(operation, config, executable_name)
    _reject_source_aliases(capability, recipe)
    if operation == "probe":
        if recipe[-1] != _INPUT_MARKER or "-i" in recipe:
            raise ToolInputError("ALTERNATE_MEDIA_INPUT")
    elif recipe.count("-i") != 1 or recipe[recipe.index("-i") + 1] != _INPUT_MARKER:
        raise ToolInputError("ALTERNATE_MEDIA_INPUT")

    with capability._use_guard():
        path = capability._tool_input_path()
        try:
            capability.verify_snapshot()
        except MediaSourceError as exc:
            raise ToolInputError(exc.code) from exc
        argv = [executable_path, *(str(path) if arg == _INPUT_MARKER else arg for arg in recipe)]
        normalized_recipe = ["{executable}", *recipe]
        config_digest = _canonical_digest({
            "operation": operation,
            "config": normalized_config,
            "executable_sha256": executable_identity["sha256"],
            "argv_recipe": normalized_recipe,
        })
        actual_digest = _canonical_digest({"executable_sha256": executable_identity["sha256"], "argv": argv})
        _, launch_identity = _tool_identity(executable_path)
        if launch_identity["sha256"] != executable_identity["sha256"]:
            raise ToolInputError("EXECUTABLE_CHANGED_BEFORE_LAUNCH")
        try:
            completed = subprocess.run(argv, shell=False, capture_output=True, check=False, timeout=timeout)
        except (OSError, subprocess.SubprocessError) as exc:
            raise ToolInputError("TOOL_INVOCATION_FAILED") from exc
        try:
            capability.verify_snapshot()
        except MediaSourceError as exc:
            raise ToolInputError(exc.code) from exc

        return _mint_record(ToolInvocationEvidence, {
            "source_occurrence": capability.source_occurrence,
            "attempt_id": capability.attempt_id,
            "acquisition_id": capability.acquisition_id,
            "expected_sha256": capability.expected_sha256,
            "verified_sha256": capability.verified_sha256,
            "byte_count": capability.byte_count,
            "input_role": _INPUT_ROLE,
            "input_slot": _INPUT_SLOT,
            "executable_identity": _deep_freeze(executable_identity),
            "operation": operation,
            "normalized_config": _deep_freeze(normalized_config),
            "argv_recipe": tuple(normalized_recipe),
            "configuration_sha256": config_digest,
            "actual_invocation_sha256": actual_digest,
            "exit_code": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
            "stdout_sha256": hashlib.sha256(completed.stdout).hexdigest(),
        }, "_runner_minted")



def bind_parser_evidence(invocation: ToolInvocationEvidence,
                         parser_evidence: Mapping[str, Any]) -> ParserBoundEvidence:
    """Validate a named ffprobe JSON parse against the exact captured stdout."""
    if (type(invocation) is not ToolInvocationEvidence
            or getattr(invocation, "_runner_minted", False) is not True
            or not isinstance(parser_evidence, Mapping)):
        raise ToolInputError("PARSER_EVIDENCE_MISMATCH")
    if invocation.exit_code != 0 or invocation.operation != "probe" or not isinstance(invocation.stdout, bytes):
        raise ToolInputError("PARSER_EVIDENCE_MISMATCH")
    try:
        parsed_stdout = json.loads(invocation.stdout)
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as exc:
        raise ToolInputError("PARSER_EVIDENCE_MISMATCH") from exc
    if not isinstance(parsed_stdout, dict) or not isinstance(parsed_stdout.get("streams"), list):
        raise ToolInputError("PARSER_EVIDENCE_MISMATCH")
    canonical_output = json.dumps(parsed_stdout, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    parser_output_digest = hashlib.sha256(canonical_output).hexdigest()
    required = {
        "source_occurrence": invocation.source_occurrence,
        "attempt_id": invocation.attempt_id,
        "acquisition_id": invocation.acquisition_id,
        "input_slot": invocation.input_slot,
        "input_role": invocation.input_role,
        "expected_sha256": invocation.expected_sha256,
        "verified_sha256": invocation.verified_sha256,
        "byte_count": invocation.byte_count,
        "actual_invocation_sha256": invocation.actual_invocation_sha256,
        "tool_stdout_sha256": invocation.stdout_sha256,
        "parser_contract": "ffprobe-json-v1",
        "parser_output": parsed_stdout,
        "parser_output_sha256": parser_output_digest,
        "parser_digest": parser_output_digest,
    }
    if set(parser_evidence) != set(required):
        raise ToolInputError("PARSER_EVIDENCE_MISMATCH")
    for field, expected in required.items():
        if field not in parser_evidence or parser_evidence[field] != expected:
            raise ToolInputError("PARSER_EVIDENCE_MISMATCH")
    if (not _digest_string(parser_evidence.get("parser_digest"))
            or not _digest_string(parser_evidence.get("tool_stdout_sha256"))
            or isinstance(parser_evidence.get("byte_count"), bool)):
        raise ToolInputError("PARSER_EVIDENCE_MISMATCH")
    try:
        detached = json.loads(json.dumps(dict(parser_evidence), sort_keys=True, separators=(",", ":")))
    except (TypeError, ValueError) as exc:
        raise ToolInputError("PARSER_EVIDENCE_MISMATCH") from exc
    return _mint_record(ParserBoundEvidence, {
        "invocation": invocation,
        "parser_evidence": _deep_freeze(detached),
    }, "_binder_minted")
