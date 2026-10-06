"""Frozen shared discriminants for the B05 v2 support package."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Protocol

PURPOSE = "LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION"

class Status(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    NOT_OBSERVED = "NOT_OBSERVED"
    UNRESOLVED = "UNRESOLVED"

@dataclass(frozen=True)
class SchemaViolation:
    code: str
    instance_path: tuple[str | int, ...]
    schema_path: tuple[str | int, ...]
    message: str

@dataclass(frozen=True)
class ValidationResult:
    status: str
    schema_id: str
    errors: tuple[SchemaViolation, ...] = ()

@dataclass(frozen=True)
class SchemaValidationFailure:
    schema_id: str
    errors: tuple[SchemaViolation, ...]

@dataclass(frozen=True)
class ArtifactInventoryEntry:
    path: str
    byte_size: int
    sha256: str

@dataclass(frozen=True)
class ManifestComponent:
    component_id: str
    name: str
    version: str
    manifest_runtime_revision: str
    implementation_digest: str

@dataclass(frozen=True)
class ManifestRuntimeProjection:
    selected_component_id: str
    name: str
    version: str
    revision: str
    implementation_digest: str

@dataclass(frozen=True)
class AuthenticatedExecutionEnvelope:
    schema: str
    execution_id: str
    package_identity: str
    exact_version: str
    distribution_build_identity: str
    artifact_inventory_digest: str
    use_state: str
    authenticator: tuple[tuple[str, str], ...]

@dataclass(frozen=True)
class AuthenticatorVerificationResult:
    status: str
    key_ref: str | None
    covered_fields: tuple[str, ...]
    reasons: tuple[str, ...]

class AuthenticatorVerifier(Protocol):
    def verify_envelope(self, envelope: AuthenticatedExecutionEnvelope) -> AuthenticatorVerificationResult: ...

class SchemaValidatorUnavailable(RuntimeError):
    """The exact pinned validator is unavailable in this environment."""
