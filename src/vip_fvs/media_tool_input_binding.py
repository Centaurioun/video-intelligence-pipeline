"""Capability-only local media-tool launch and descriptive evidence binding."""

from __future__ import annotations

import hashlib
import json
import os
import stat
import subprocess
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping, Sequence

from .media_source import MediaSourceCapability, MediaSourceError


_INPUT_SLOT = "media_input"
_INPUT_ROLE = "source_media"


class ToolInputError(RuntimeError):
    """A media-tool input or its evidence failed validation."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _canonical_digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def _digest_string(value: object) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


@dataclass(frozen=True)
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
    argv_recipe: tuple[str, ...]
    configuration_sha256: str
    actual_invocation_sha256: str
    exit_code: int
    stdout: bytes
    stderr: bytes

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
            "executable_identity": dict(self.executable_identity),
            "argv_recipe": list(self.argv_recipe),
            "configuration_sha256": self.configuration_sha256,
            "actual_invocation_sha256": self.actual_invocation_sha256,
            "exit_code": self.exit_code,
        }


@dataclass(frozen=True)
class ParserBoundEvidence:
    invocation: ToolInvocationEvidence
    parser_evidence: Mapping[str, Any]

    def to_record(self) -> dict[str, Any]:
        return {"tool_invocation": self.invocation.to_record(), "parser_evidence": dict(self.parser_evidence)}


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
        return str(path), {"path": str(path), "sha256": digest.hexdigest(), "byte_count": size}
    except ToolInputError:
        raise
    except OSError as exc:
        raise ToolInputError("EXECUTABLE_UNAVAILABLE") from exc


def run_tool(capability: MediaSourceCapability, *, executable: str | os.PathLike[str],
             argv_recipe: Sequence[str], input_slot: str = _INPUT_SLOT,
             input_role: str = _INPUT_ROLE, timeout: float = 60.0) -> ToolInvocationEvidence:
    """Run a local executable with exactly one live capability input slot.

    ``argv_recipe`` contains ``{media_input}`` as one complete argument. The
    external locator is never used as a fallback input.
    """
    if not isinstance(capability, MediaSourceCapability):
        raise ToolInputError("LIVE_CAPABILITY_REQUIRED")
    try:
        capability._require_live()
    except MediaSourceError as exc:
        raise ToolInputError(exc.code) from exc
    if input_slot != _INPUT_SLOT or input_role != _INPUT_ROLE:
        raise ToolInputError("INPUT_SLOT_INVALID")
    if not isinstance(argv_recipe, Sequence) or isinstance(argv_recipe, (str, bytes)):
        raise ToolInputError("ARGV_RECIPE_INVALID")
    recipe = tuple(argv_recipe)
    marker = "{media_input}"
    if not recipe or any(not isinstance(arg, str) or "\x00" in arg for arg in recipe):
        raise ToolInputError("ARGV_RECIPE_INVALID")
    if any(locator and locator in arg for locator in capability._source_locators for arg in recipe):
        raise ToolInputError("SOURCE_LOCATOR_IN_RECIPE")
    if sum(arg == marker for arg in recipe) != 1:
        raise ToolInputError("INPUT_SLOT_INVALID")
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or timeout <= 0:
        raise ToolInputError("TIMEOUT_INVALID")

    path = capability._tool_input_path()
    try:
        capability.verify_snapshot()
    except MediaSourceError as exc:
        raise ToolInputError(exc.code) from exc
    executable_path, executable_identity = _tool_identity(executable)
    argv = [executable_path, *(str(path) if arg == marker else arg for arg in recipe)]
    recipe_digest = _canonical_digest({"executable_sha256": executable_identity["sha256"], "argv_recipe": list(recipe)})
    actual_digest = _canonical_digest({"executable_sha256": executable_identity["sha256"], "argv": argv})
    try:
        completed = subprocess.run(argv, shell=False, capture_output=True, check=False, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ToolInputError("TOOL_INVOCATION_FAILED") from exc
    try:
        capability.verify_snapshot()
    except MediaSourceError as exc:
        raise ToolInputError(exc.code) from exc

    return ToolInvocationEvidence(
        source_occurrence=capability.source_occurrence,
        attempt_id=capability.attempt_id,
        acquisition_id=capability.acquisition_id,
        expected_sha256=capability.expected_sha256,
        verified_sha256=capability.verified_sha256,
        byte_count=capability.byte_count,
        input_role=_INPUT_ROLE,
        input_slot=_INPUT_SLOT,
        executable_identity=MappingProxyType(dict(executable_identity)),
        argv_recipe=recipe,
        configuration_sha256=recipe_digest,
        actual_invocation_sha256=actual_digest,
        exit_code=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
    )


def bind_parser_evidence(invocation: ToolInvocationEvidence,
                         parser_evidence: Mapping[str, Any]) -> ParserBoundEvidence:
    """Bind parser output to the invocation's acquisition and byte identity."""
    if not isinstance(invocation, ToolInvocationEvidence) or not isinstance(parser_evidence, Mapping):
        raise ToolInputError("PARSER_EVIDENCE_MISMATCH")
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
        "parser_digest": invocation.verified_sha256,
    }
    for field, expected in required.items():
        if field not in parser_evidence or parser_evidence[field] != expected:
            raise ToolInputError("PARSER_EVIDENCE_MISMATCH")
    if not _digest_string(parser_evidence.get("parser_digest")) or isinstance(parser_evidence.get("byte_count"), bool):
        raise ToolInputError("PARSER_EVIDENCE_MISMATCH")
    try:
        detached = json.loads(json.dumps(dict(parser_evidence), sort_keys=True, separators=(",", ":")))
    except (TypeError, ValueError) as exc:
        raise ToolInputError("PARSER_EVIDENCE_MISMATCH") from exc
    return ParserBoundEvidence(invocation=invocation, parser_evidence=MappingProxyType(detached))
