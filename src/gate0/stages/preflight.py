"""Synthetic/local preflight gate and sandbox attestation contract."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import hashlib
import json
import shutil

from gate0.identity import digest_json
from gate0.policy import PolicyDecision, PolicyDenied, PolicyUseContext, require_allow


@dataclass(frozen=True)
class SandboxAttestation:
    bwrap_path: str
    bwrap_version: str
    bwrap_digest: str
    interpreter_path: str
    interpreter_version: str
    interpreter_digest: str
    read_only_mounts: tuple[str, ...]
    writable_mounts: tuple[str, ...]
    clearenv: bool
    net_unshared: bool
    child_network_sentinel: bool

    @classmethod
    def synthetic(cls, digest: str) -> "SandboxAttestation":
        return cls("/usr/bin/bwrap", "synthetic", digest, "/usr/bin/python3.11", "3.11.9",
                   digest, ("REPO_ROOT", "INPUT_ROOT", "/usr", "/lib", "/lib64", "/etc/ld.so.cache"),
                   ("OUTPUT_ROOT",), True, True, True)

    def to_dict(self) -> dict[str, Any]:
        return {"bwrap_path": self.bwrap_path, "bwrap_version": self.bwrap_version,
                "bwrap_digest": self.bwrap_digest, "interpreter_path": self.interpreter_path,
                "interpreter_version": self.interpreter_version, "interpreter_digest": self.interpreter_digest,
                "read_only_mounts": list(self.read_only_mounts), "writable_mounts": list(self.writable_mounts),
                "clearenv": self.clearenv, "net_unshared": self.net_unshared,
                "child_network_sentinel": self.child_network_sentinel}


@dataclass(frozen=True)
class PreflightResult:
    stage_status: str
    exit_code: int
    attempt_id: str
    failure_refs: tuple[str, ...]
    policy_decisions: tuple[PolicyDecision, ...]
    egress_events: tuple[object, ...]
    sandbox_attestation: SandboxAttestation | None
    preflight_status: str
    decision_digests: tuple[str, ...]


def _result(status: str, code: int, failures: tuple[str, ...], discovery, processing, sandbox, attempt_id: str):
    decisions = tuple(item for item in (discovery, processing) if item is not None)
    return PreflightResult(status, code, attempt_id, failures, decisions, (), sandbox, status,
                           tuple(digest_json(d.to_dict()) for d in decisions))


def preflight(*, revision_id: str, discovery_decision: PolicyDecision | None,
              processing_decision: PolicyDecision | None,
              expected_egress_manifest_digest: str, sandbox: SandboxAttestation | None,
              output_root: Path | None = None, attempt_id: str = "attempt_preflight",
              now: str = "2026-09-12T12:00:00Z") -> PreflightResult:
    if sandbox is None or not (sandbox.clearenv and sandbox.net_unshared and sandbox.child_network_sentinel):
        return _result("BLOCKED_PREREQUISITE", 20, ("SANDBOX_ATTESTATION",), discovery_decision, processing_decision, sandbox, attempt_id)
    try:
        require_allow(PolicyUseContext(revision_id, "PROCESS", "PROCESS", "window_sample_manifest",
                                       "local_only", "DERIVED_REPLAYABLE", now,
                                       expected_egress_manifest_digest, discovery_decision, processing_decision))
    except PolicyDenied:
        return _result("BLOCKED_POLICY", 20, ("POLICY_DENIED",), discovery_decision, processing_decision, sandbox, attempt_id)
    return _result("SUCCEEDED", 0, (), discovery_decision, processing_decision, sandbox, attempt_id)
