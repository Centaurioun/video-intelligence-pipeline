"""Read-only reconciliation of a sealed BUILD output before pilot admission.

The returned object is an observation, not an attestation or authority. In
particular, computing the R240 output digest here cannot authorize admission;
that still requires a separately issued and verified post-run attestation.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
from types import MappingProxyType
from typing import Mapping

from persistent_local_index.storage import WriterLock
from persistent_local_index.video_persistence import (
    VideoRevisionPaths,
    _identity_from_persisted,
    _validate_seal_payload,
    observed_pilot_artifact_identities,
    parse_canonical_json,
)


_ARTIFACTS = ("manifest", "database", "vectors", "seal")
_OBSERVATION_SEAL = object()


@dataclass(frozen=True)
class ObservedPilotBuildOutput:
    """Immutable output measurements; this type carries no admission authority."""

    generation_id: str
    revision_id: str
    build_mode: str
    space_id: str
    policy_id: str
    runtime_identity: str
    declared_inventory_sha256: str
    expected_coverage_sha256: str
    window_fingerprints: tuple[str, ...]
    assets: tuple[tuple[str, str, str], ...]
    artifact_inventory: Mapping[str, str]
    observed_index_representation_sha256: str
    observed_inventory_coverage_sha256: str
    execution_output_evidence_sha256: str
    execution_checkpoint_sha256: str | None
    execution_checkpoint: Mapping[str, object] | None
    revision_paths: VideoRevisionPaths
    execution_evidence_dir: Path | None
    _seal: object

    def __post_init__(self) -> None:
        if self._seal is not _OBSERVATION_SEAL:
            raise TypeError("ObservedPilotBuildOutput is issued only by the read-only inspector")
        if set(self.artifact_inventory) != set(_ARTIFACTS):
            raise ValueError("PILOT_OUTPUT_ARTIFACT_INVENTORY_INVALID")
        if (type(self.window_fingerprints) is not tuple or not self.window_fingerprints
                or type(self.assets) is not tuple or not self.assets):
            raise ValueError("PILOT_OUTPUT_BUILD_SCOPE_INVALID")
        object.__setattr__(self, "artifact_inventory", MappingProxyType(dict(self.artifact_inventory)))
        if self.execution_checkpoint is not None:
            object.__setattr__(self, "execution_checkpoint", _freeze(self.execution_checkpoint))

def inspect_sealed_pilot_build_output(
    paths: VideoRevisionPaths, *, generation_id: str, revision_id: str,
    execution_evidence_dir: str | Path | None = None, attempt_id: str | None = None,
    expected_checkpoint_sha256: str | None = None,
) -> ObservedPilotBuildOutput:
    """Reopen and reconcile one complete sealed REAL_EG2 output, without admitting it.

    The function does not inspect source media, load a model, trust an execution
    process supplied digest, or write any artifact. It requires the finalization
    intent and persisted seal, recomputes the existing R240 output commitments,
    and refuses any pre-existing admission receipt so this phase cannot be
    mistaken for a post-admission retrieval snapshot.
    """
    if type(paths) is not VideoRevisionPaths:
        raise ValueError("PILOT_OUTPUT_REVISION_PATHS_REQUIRED")
    if type(generation_id) is not str or type(revision_id) is not str:
        raise ValueError("PILOT_OUTPUT_REVISION_IDENTITY_REQUIRED")
    if ((execution_evidence_dir is None) != (attempt_id is None)
            or (execution_evidence_dir is None) != (expected_checkpoint_sha256 is None)):
        raise ValueError("PILOT_OUTPUT_EXECUTION_CHECKPOINT_INPUTS_REQUIRED")
    if paths.admission_receipt.exists():
        raise ValueError("PILOT_BUILD_OUTPUT_ALREADY_ADMITTED")
    required = (paths.manifest, paths.database, paths.vectors, paths.finalization_intent, paths.seal_receipt)
    if any(not path.is_file() for path in required):
        raise ValueError("PILOT_BUILD_OUTPUT_INCOMPLETE")

    # Serialize against the existing index writer so the independent reader
    # observes one stable set of bytes. The lock is the persistence layer's
    # existing lock; this adds no new storage or trust mechanism.
    with WriterLock(paths.lock):
        if paths.admission_receipt.exists():
            raise ValueError("PILOT_BUILD_OUTPUT_ALREADY_ADMITTED")
        seal_raw = paths.seal_receipt.read_bytes()
        seal = parse_canonical_json(seal_raw)
        if (seal.get("generation_id"), seal.get("revision_id")) != (generation_id, revision_id):
            raise ValueError("PILOT_OUTPUT_REVISION_IDENTITY_MISMATCH")
        identity = _identity_from_persisted(paths, generation_id, revision_id)
        if identity.generation.get("qualification_mode") != "REAL_EG2":
            raise ValueError("PILOT_OUTPUT_REAL_EG2_REQUIRED")
        _validate_seal_payload(paths, identity, seal)
        inventory = {
            name: hashlib.sha256(path.read_bytes()).hexdigest()
            for name, path in zip(_ARTIFACTS, (paths.manifest, paths.database, paths.vectors, paths.seal_receipt))
        }
        observed = observed_pilot_artifact_identities(
            runtime_identity=identity.runtime_identity,
            space=identity.space,
            policy=identity.policy,
            declared_inventory=identity.declared_inventory,
            expected_coverage=identity.expected_coverage,
            seal=seal,
            artifact_inventory=inventory,
        )
        if set(observed) != {
            "observed_index_representation_sha256",
            "observed_inventory_coverage_sha256",
            "execution_output_evidence_sha256",
        }:
            raise ValueError("PILOT_OUTPUT_OBSERVATION_FIELDS_INVALID")
        checkpoint = None
        checkpoint_sha256 = None
        if execution_evidence_dir is not None:
            from .pilot_execution import PilotAttemptError, read_completed_build_checkpoint
            try:
                checkpoint = read_completed_build_checkpoint(
                    execution_evidence_dir, attempt_id=attempt_id,
                    expected_checkpoint_sha256=expected_checkpoint_sha256,
                )
            except PilotAttemptError as exc:
                raise ValueError("PILOT_OUTPUT_COMPLETED_BUILD_CHECKPOINT_INVALID") from exc
            output_commitments = checkpoint.get("sealed_output_commitments")
            telemetry = checkpoint.get("stage_c_telemetry")
            if (not isinstance(output_commitments, Mapping) or not isinstance(telemetry, Mapping)
                    or checkpoint.get("phase_state") != "BUILD_COMPLETED"
                    or (checkpoint.get("attempt_id") != attempt_id
                        or output_commitments.get("generation_id") != generation_id
                        or output_commitments.get("revision_id") != revision_id
                        or output_commitments.get("artifact_inventory") != inventory
                        or output_commitments.get("observed_index_representation_sha256")
                            != observed["observed_index_representation_sha256"]
                        or output_commitments.get("observed_inventory_coverage_sha256")
                            != observed["observed_inventory_coverage_sha256"]
                        or output_commitments.get("execution_output_evidence_sha256")
                            != observed["execution_output_evidence_sha256"])
                    or telemetry.get("is_test_double") is not False
                    or telemetry.get("terminal_stopped") is not False
                    or telemetry.get("stop_reason") is not None):
                raise ValueError("PILOT_OUTPUT_EXECUTION_CHECKPOINT_MISMATCH")
            checkpoint_sha256 = expected_checkpoint_sha256
        return ObservedPilotBuildOutput(
            generation_id,
            revision_id,
            "REAL_EG2",
            identity.video_space_id,
            identity.video_policy_id,
            identity.runtime_identity,
            identity.declared_inventory_sha256,
            identity.expected_coverage_sha256,
            tuple(item["window_fingerprint"] for item in identity.expected_coverage),
            tuple((item["source_sha256"], item["source_revision_id"], item["authorization_ref"])
                  for item in identity.declared_inventory),
            inventory,
            observed["observed_index_representation_sha256"],
            observed["observed_inventory_coverage_sha256"],
            observed["execution_output_evidence_sha256"],
            checkpoint_sha256,
            checkpoint,
            paths,
            Path(execution_evidence_dir) if execution_evidence_dir is not None else None,
            _OBSERVATION_SEAL,
        )


def _freeze(value):
    if isinstance(value, Mapping):
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if type(value) in (list, tuple):
        return tuple(_freeze(item) for item in value)
    return value


__all__ = ["ObservedPilotBuildOutput", "inspect_sealed_pilot_build_output"]
