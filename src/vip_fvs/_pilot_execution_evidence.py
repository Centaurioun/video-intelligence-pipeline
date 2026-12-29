"""Durable build checkpoints, terminal phase evidence, and supervisor finish attachment."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping

from ._pilot_execution_io import (
    PilotAttemptError,
    _ATTEMPT_ID,
    _canonical,
    _digests_valid,
    _fsync_directory,
    _mapping_matches,
    _operational_namespace_matches,
    _read_checkpoint_json,
    _read_checkpoint_json_with_raw,
    _reservation_lock,
    _valid_digest,
    _write_all_and_fsync,
    _write_exclusive_bytes,
)
from ._pilot_execution_telemetry import (
    _is_nonneg_int,
    _terminal_budget_extends,
    _validate_build_resource_ceilings,
    _validate_completed_build_budget,
    _validate_stage_c_telemetry,
)

_BUILD_CHECKPOINT_DOMAIN = b"VIP07:PILOT-COMPLETED-BUILD-CHECKPOINT:v1\x00"
_BUILD_CHECKPOINT_FIELDS = frozenset({
    "schema_id", "attempt_id", "reservation_id", "release_sha256", "workload_sha256",
    "build_authority_sha256", "execution_identity_sha256", "runtime_representation_identity_sha256",
    "command_sha256", "configuration_sha256", "source_window_manifest_sha256",
    "ordered_window_fingerprints", "budget_snapshot", "resource_ceilings", "stage_c_telemetry",
    "sealed_output_commitments", "phase_state",
})
_TERMINAL_PHASE_DOMAIN = b"VIP07:PILOT-TERMINAL-PHASE-EVIDENCE:v1\x00"
_SEALED_OUTPUT_COMMITMENT_KEYS = frozenset({
    "generation_id", "revision_id", "observed_index_representation_sha256",
    "observed_inventory_coverage_sha256", "execution_output_evidence_sha256", "artifact_inventory",
})
_SEALED_OUTPUT_DIGEST_KEYS = (
    "observed_index_representation_sha256", "observed_inventory_coverage_sha256",
    "execution_output_evidence_sha256",
)
_ARTIFACT_INVENTORY_KEYS = frozenset({"manifest", "database", "vectors", "seal"})
_RETRIEVAL_SUMMARY_KEYS = frozenset({
    "retrieval_authority_sha256", "query_sha256", "generation_id",
    "revision_id", "hit_count", "ranked_windows_sha256",
})
_RETRIEVAL_SUMMARY_DIGEST_KEYS = ("retrieval_authority_sha256", "query_sha256", "ranked_windows_sha256")
_TERMINAL_ATTEMPT_STATUSES = frozenset({"SUCCEEDED", "FAILED", "TIMED_OUT", "INTERRUPTED"})
_CHECKPOINT_IDENTITY_DIGEST_KEYS = (
    "release_sha256", "workload_sha256", "build_authority_sha256",
    "execution_identity_sha256", "runtime_representation_identity_sha256",
)
_CHECKPOINT_OPERATIONAL_KEYS = ("reservation_id", *_CHECKPOINT_IDENTITY_DIGEST_KEYS)


def _is_valid_digest_sequence(values: object) -> bool:
    if type(values) not in (tuple, list) or not values:
        return False
    return all(_valid_digest(v) for v in values)


def _checkpoint_write_inputs_valid(identity: Mapping[str, Any], evidence: Mapping[str, Any]) -> bool:
    if not _ATTEMPT_ID.fullmatch(identity["attempt_id"]) or not _ATTEMPT_ID.fullmatch(identity["reservation_id"]):
        return False
    if not _digests_valid(identity, (*_CHECKPOINT_IDENTITY_DIGEST_KEYS, "source_window_manifest_sha256")):
        return False
    mapping_keys = ("stage_c_telemetry", "budget_snapshot", "resource_ceilings", "sealed_output_commitments")
    if not all(isinstance(evidence[k], Mapping) for k in mapping_keys):
        return False
    return _is_valid_digest_sequence(evidence["ordered_window_fingerprints"])


def _checkpoint_binding_matches_records(
    identity: Mapping[str, Any], attempt_record: Mapping[str, object], consumed: Mapping[str, object],
) -> bool:
    operational = attempt_record.get("operational_reservation")
    if not isinstance(operational, Mapping):
        return False
    attempt_expected = {
        "schema_id": "vip07.pilot-attempt.v1", "status": "RUNNING", "attempt_id": identity["attempt_id"],
    }
    if not _mapping_matches(attempt_record, attempt_expected):
        return False
    op_expected = {key: identity[key] for key in _CHECKPOINT_OPERATIONAL_KEYS}
    consumed_expected = {
        "schema_id": "vip07.operational-reservation-consumed.v1",
        "attempt_id": identity["attempt_id"], "reservation_id": identity["reservation_id"],
        "release_sha256": identity["release_sha256"], "workload_sha256": identity["workload_sha256"],
        "evidence_namespace": operational.get("evidence_namespace"),
    }
    return _mapping_matches(operational, op_expected) and _mapping_matches(consumed, consumed_expected)


def _sealed_output_commitments_valid(commitments: object) -> bool:
    if not isinstance(commitments, Mapping) or set(commitments) != _SEALED_OUTPUT_COMMITMENT_KEYS:
        return False
    if not _digests_valid(commitments, _SEALED_OUTPUT_DIGEST_KEYS):
        return False
    inventory = commitments.get("artifact_inventory")
    if not isinstance(inventory, Mapping) or set(inventory) != _ARTIFACT_INVENTORY_KEYS:
        return False
    return all(_valid_digest(val) for val in inventory.values())


def _validate_sealed_output_commitments(commitments: object) -> dict[str, object]:
    if not _sealed_output_commitments_valid(commitments):
        raise PilotAttemptError("INVALID_SEALED_OUTPUT_COMMITMENTS")
    return dict(commitments)  # type: ignore[arg-type]


def _is_valid_checkpoint_write_directory(directory: Path) -> bool:
    if directory.is_symlink() or not directory.is_dir():
        return False
    return _operational_namespace_matches(directory, str(directory))


def _require_valid_checkpoint_write_dir(
    reservation_dir: str | Path, identity: Mapping[str, Any], evidence: Mapping[str, Any],
) -> Path:
    if not _checkpoint_write_inputs_valid(identity, evidence):
        raise PilotAttemptError("INVALID_COMPLETED_BUILD_CHECKPOINT")
    directory = Path(reservation_dir)
    if not _is_valid_checkpoint_write_directory(directory):
        raise PilotAttemptError("INVALID_RESERVATION_DIRECTORY")
    return directory


def _validate_build_checkpoint_evidence(
    evidence: Mapping[str, Any],
) -> tuple[dict[str, object], dict[str, object], dict[str, int], dict[str, object]]:
    telemetry = _validate_stage_c_telemetry(evidence["stage_c_telemetry"])
    budget = _validate_completed_build_budget(evidence["budget_snapshot"])
    if budget["query_invocations"] != 0 or budget["terminal"] is not False:
        raise PilotAttemptError("PILOT_BUILD_BUDGET_SNAPSHOT_INVALID")
    ceilings = _validate_build_resource_ceilings(evidence["resource_ceilings"], telemetry)
    commitments = _validate_sealed_output_commitments(evidence["sealed_output_commitments"])
    return telemetry, budget, ceilings, commitments


def _write_completed_build_checkpoint(
    reservation_dir: str | Path, identity: dict[str, Any], evidence: dict[str, Any],
) -> tuple[Path, str]:
    directory = _require_valid_checkpoint_write_dir(reservation_dir, identity, evidence)
    attempt_id = identity["attempt_id"]
    marker_id = hashlib.sha256(identity["reservation_id"].encode("utf-8")).hexdigest()
    checkpoint = directory / f"build-checkpoint-{attempt_id}.json"
    with _reservation_lock(directory):
        attempt_record = _read_checkpoint_json(directory / f"{attempt_id}.json")
        consumed = _read_checkpoint_json(directory / f"operational-{marker_id}.consumed.json")
        if not _checkpoint_binding_matches_records(identity, attempt_record, consumed):
            raise PilotAttemptError("COMPLETED_BUILD_ATTEMPT_BINDING_MISMATCH")
        telemetry, budget, ceilings, commitments = _validate_build_checkpoint_evidence(evidence)
        payload: dict[str, object] = {
            "schema_id": "vip07.pilot-completed-build-checkpoint.v1",
            **identity,
            "command_sha256": attempt_record.get("command_sha256"),
            "configuration_sha256": attempt_record.get("config_sha256"),
            "ordered_window_fingerprints": list(evidence["ordered_window_fingerprints"]),
            "budget_snapshot": budget,
            "resource_ceilings": ceilings,
            "stage_c_telemetry": telemetry,
            "sealed_output_commitments": commitments,
            "phase_state": "BUILD_COMPLETED",
        }
        digest = hashlib.sha256(_BUILD_CHECKPOINT_DOMAIN + _canonical(payload)).hexdigest()
        _write_exclusive_bytes(
            checkpoint,
            _canonical({"payload": payload, "checkpoint_sha256": digest}) + b"\n",
            exists_code="COMPLETED_BUILD_CHECKPOINT_ALREADY_EXISTS",
            error_code="COMPLETED_BUILD_CHECKPOINT_WRITE_FAILED",
        )
    return checkpoint, digest


def _is_existing_regular_dir(directory: Path) -> bool:
    return not directory.is_symlink() and directory.is_dir()


def _require_checkpoint_directory(reservation_dir: str | Path, attempt_id: str) -> Path:
    directory = Path(reservation_dir)
    if not _ATTEMPT_ID.fullmatch(attempt_id) or not _is_existing_regular_dir(directory):
        raise PilotAttemptError("INVALID_COMPLETED_BUILD_CHECKPOINT")
    return directory


def _is_valid_checkpoint_payload_shape(payload: object, attempt_id: str) -> bool:
    if not isinstance(payload, Mapping) or set(payload) != _BUILD_CHECKPOINT_FIELDS:
        return False
    expected = {
        "schema_id": "vip07.pilot-completed-build-checkpoint.v1",
        "attempt_id": attempt_id,
        "phase_state": "BUILD_COMPLETED",
    }
    return _mapping_matches(payload, expected)


def _checkpoint_envelope_valid(
    checkpoint: Mapping[str, object], raw: bytes, attempt_id: str, expected_sha256: str | None,
) -> bool:
    if raw != _canonical(checkpoint) + b"\n" or set(checkpoint) != {"payload", "checkpoint_sha256"}:
        return False
    payload, digest = checkpoint.get("payload"), checkpoint.get("checkpoint_sha256")
    if not _is_valid_checkpoint_payload_shape(payload, attempt_id) or not _valid_digest(digest):
        return False
    if hashlib.sha256(_BUILD_CHECKPOINT_DOMAIN + _canonical(payload)).hexdigest() != digest:
        return False
    return expected_sha256 is None or expected_sha256 == digest


def _attempt_status_matches_checkpoint(record: Mapping[str, object], attempt_id: object, digest: str) -> bool:
    if record.get("attempt_id") != attempt_id:
        return False
    if record.get("status") in _TERMINAL_ATTEMPT_STATUSES:
        return record.get("completed_build_checkpoint_sha256") == digest
    return record.get("status") == "RUNNING"


def _checkpoint_matches_attempt_records(
    payload: Mapping[str, object], digest: str, record: Mapping[str, object], consumed: Mapping[str, object],
) -> bool:
    attempt_id = payload["attempt_id"]
    operational = record.get("operational_reservation")
    if not _attempt_status_matches_checkpoint(record, attempt_id, digest) or not isinstance(operational, Mapping):
        return False
    op_expected = {key: payload.get(key) for key in _CHECKPOINT_OPERATIONAL_KEYS}
    consumed_expected = {
        "attempt_id": attempt_id, "reservation_id": payload.get("reservation_id"),
        "release_sha256": payload.get("release_sha256"), "workload_sha256": payload.get("workload_sha256"),
    }
    return _mapping_matches(operational, op_expected) and _mapping_matches(consumed, consumed_expected)


def _persisted_telemetry_matches(path: Path, digest: object, expected_record: object) -> bool:
    if not _valid_digest(digest):
        return False
    try:
        parsed, raw = _read_checkpoint_json_with_raw(path)
    except PilotAttemptError:
        return False
    return hashlib.sha256(raw).hexdigest() == digest and parsed == expected_record


def _verify_terminal_telemetry_record(directory: Path, attempt_id: str, record: Mapping[str, object]) -> None:
    digest, saved = record.get("terminal_stage_c_telemetry_sha256"), record.get("terminal_stage_c_telemetry")
    if digest == "NOT_OBSERVED":
        if saved != "NOT_OBSERVED":
            raise PilotAttemptError("TERMINAL_EXECUTION_EVIDENCE_MISMATCH")
        return
    if not _persisted_telemetry_matches(directory / f"stage-c-telemetry-{attempt_id}.json", digest, saved):
        raise PilotAttemptError("TERMINAL_EXECUTION_EVIDENCE_MISMATCH")


def _persisted_phase_matches(
    persisted: Mapping[str, object], phase_digest: object, phase_record: object, checkpoint_digest: str,
) -> bool:
    if not _valid_digest(phase_digest) or not isinstance(phase_record, Mapping):
        return False
    phase_payload = persisted.get("payload")
    if persisted.get("terminal_evidence_sha256") != phase_digest or not isinstance(phase_payload, Mapping):
        return False
    if phase_payload != phase_record or phase_payload.get("build_checkpoint_sha256") != checkpoint_digest:
        return False
    return hashlib.sha256(_TERMINAL_PHASE_DOMAIN + _canonical(phase_payload)).hexdigest() == phase_digest


def _terminal_budget_and_outcome_valid(
    phase_payload: Mapping[str, object], initial_budget: Mapping[str, object], status: object,
) -> bool:
    final_budget = phase_payload.get("budget_snapshot")
    if not isinstance(final_budget, Mapping) or not _terminal_budget_extends(initial_budget, final_budget):
        return False
    outcome = phase_payload.get("outcome")
    return outcome == "RETRIEVAL_COMPLETED" if status == "SUCCEEDED" else outcome != "RETRIEVAL_COMPLETED"


def _require_unobserved_phase_allowed(phase_record: object, status: object) -> None:
    if phase_record != "NOT_OBSERVED" or status == "SUCCEEDED":
        raise PilotAttemptError("TERMINAL_PHASE_EVIDENCE_MISSING")


def _verify_terminal_phase_record(
    directory: Path, attempt_id: str, record: Mapping[str, object], checkpoint_info: tuple[Mapping[str, Any], str],
) -> None:
    payload, checkpoint_digest = checkpoint_info
    phase_digest, phase_record = record.get("terminal_phase_evidence_sha256"), record.get("terminal_phase_evidence")
    if phase_digest == "NOT_OBSERVED":
        _require_unobserved_phase_allowed(phase_record, record.get("status"))
        return
    persisted = _read_checkpoint_json(directory / f"terminal-phase-{attempt_id}.json")
    if not _persisted_phase_matches(persisted, phase_digest, phase_record, checkpoint_digest):
        raise PilotAttemptError("TERMINAL_PHASE_EVIDENCE_MISMATCH")
    if not _terminal_budget_and_outcome_valid(persisted["payload"], payload["budget_snapshot"], record.get("status")):  # type: ignore[arg-type]
        raise PilotAttemptError("TERMINAL_BUDGET_OR_OUTCOME_MISMATCH")


def _read_completed_build_checkpoint_unlocked(
    reservation_dir: str | Path, *, attempt_id: str, expected_checkpoint_sha256: str | None = None,
) -> Mapping[str, object]:
    """Validate the checkpoint and its supervisor-owned attempt records."""
    directory = _require_checkpoint_directory(reservation_dir, attempt_id)
    checkpoint_path = directory / f"build-checkpoint-{attempt_id}.json"
    checkpoint, checkpoint_raw = _read_checkpoint_json_with_raw(checkpoint_path)
    if not _checkpoint_envelope_valid(checkpoint, checkpoint_raw, attempt_id, expected_checkpoint_sha256):
        raise PilotAttemptError("COMPLETED_BUILD_CHECKPOINT_DIGEST_MISMATCH")
    payload: Mapping[str, Any] = checkpoint["payload"]  # type: ignore[assignment]
    digest = str(checkpoint["checkpoint_sha256"])
    _validate_stage_c_telemetry(payload["stage_c_telemetry"])
    _validate_completed_build_budget(payload["budget_snapshot"])
    _validate_build_resource_ceilings(payload["resource_ceilings"], payload["stage_c_telemetry"])
    record = _read_checkpoint_json(directory / f"{attempt_id}.json")
    marker_id = hashlib.sha256(str(payload.get("reservation_id")).encode("utf-8")).hexdigest()
    consumed = _read_checkpoint_json(directory / f"operational-{marker_id}.consumed.json")
    if not _checkpoint_matches_attempt_records(payload, digest, record, consumed):
        raise PilotAttemptError("COMPLETED_BUILD_CHECKPOINT_RECORD_MISMATCH")
    if record.get("status") in _TERMINAL_ATTEMPT_STATUSES:
        _verify_terminal_telemetry_record(directory, attempt_id, record)
        _verify_terminal_phase_record(directory, attempt_id, record, (payload, digest))
    return payload


def read_completed_build_checkpoint(
    reservation_dir: str | Path, *, attempt_id: str, expected_checkpoint_sha256: str | None = None,
) -> Mapping[str, object]:
    """Reopen and digest-check the checkpoint under the reservation lock."""
    directory = _require_checkpoint_directory(reservation_dir, attempt_id)
    with _reservation_lock(directory):
        return _read_completed_build_checkpoint_unlocked(
            directory, attempt_id=attempt_id, expected_checkpoint_sha256=expected_checkpoint_sha256,
        )


def read_completed_build_checkpoint_identity(
    reservation_dir: str | Path, *, attempt_id: str,
) -> tuple[Mapping[str, object], str]:
    """Return the independently revalidated immutable BUILD payload and digest."""
    directory = _require_checkpoint_directory(reservation_dir, attempt_id)
    with _reservation_lock(directory):
        checkpoint = _read_checkpoint_json(directory / f"build-checkpoint-{attempt_id}.json")
        digest = checkpoint.get("checkpoint_sha256")
        if not _valid_digest(digest):
            raise PilotAttemptError("COMPLETED_BUILD_CHECKPOINT_DIGEST_MISMATCH")
        payload = _read_completed_build_checkpoint_unlocked(
            directory, attempt_id=attempt_id, expected_checkpoint_sha256=str(digest),
        )
        return payload, str(digest)


def _is_valid_failure_reason_code(reason_code: object) -> bool:
    if type(reason_code) is not str or not reason_code:
        return False
    return all(ch.isupper() or ch.isdigit() or ch in "_:-" for ch in reason_code)


def _terminal_outcome_fields_valid(
    outcome: str, reason_code: str | None, retrieval_summary: Mapping[str, object] | None,
) -> bool:
    if outcome == "RETRIEVAL_COMPLETED":
        return reason_code is None and isinstance(retrieval_summary, Mapping)
    if outcome == "RETRIEVAL_FAILED":
        return _is_valid_failure_reason_code(reason_code) and retrieval_summary is None
    return False


def _retrieval_summary_valid(summary: Mapping[str, object]) -> bool:
    if set(summary) != _RETRIEVAL_SUMMARY_KEYS or not _digests_valid(summary, _RETRIEVAL_SUMMARY_DIGEST_KEYS):
        return False
    return _is_nonneg_int(summary.get("hit_count"))


def _normalize_terminal_summary(summary: Mapping[str, object] | None) -> dict[str, object] | None:
    if summary is None:
        return None
    if not _retrieval_summary_valid(summary):
        raise PilotAttemptError("INVALID_TERMINAL_RETRIEVAL_SUMMARY")
    return json.loads(_canonical(summary))


def _write_terminal_phase_evidence(
    reservation_dir: str | Path,
    attempt_and_checkpoint: tuple[str, str],
    outcome_and_reason: tuple[str, str | None],
    budget_and_summary: tuple[Mapping[str, object], Mapping[str, object] | None],
) -> tuple[Path, str]:
    attempt_id, build_checkpoint_sha256 = attempt_and_checkpoint
    outcome, reason_code = outcome_and_reason
    budget_snapshot, retrieval_summary = budget_and_summary
    if not _terminal_outcome_fields_valid(outcome, reason_code, retrieval_summary) or not _valid_digest(build_checkpoint_sha256):
        raise PilotAttemptError("INVALID_TERMINAL_PHASE_EVIDENCE")
    budget = _validate_completed_build_budget(budget_snapshot)
    directory = _require_checkpoint_directory(reservation_dir, attempt_id)
    summary = _normalize_terminal_summary(retrieval_summary)
    path = directory / f"terminal-phase-{attempt_id}.json"
    with _reservation_lock(directory):
        build_payload = _read_completed_build_checkpoint_unlocked(
            directory, attempt_id=attempt_id, expected_checkpoint_sha256=build_checkpoint_sha256,
        )
        if not _terminal_budget_extends(build_payload["budget_snapshot"], budget):  # type: ignore[arg-type]
            raise PilotAttemptError("TERMINAL_BUDGET_REGRESSION")
        payload = {
            "schema_id": "vip07.pilot-terminal-phase-evidence.v1",
            "attempt_id": attempt_id,
            "build_checkpoint_sha256": build_checkpoint_sha256,
            "outcome": outcome,
            "reason_code": reason_code,
            "budget_snapshot": budget,
            "retrieval_summary": summary,
        }
        digest = hashlib.sha256(_TERMINAL_PHASE_DOMAIN + _canonical(payload)).hexdigest()
        _write_exclusive_bytes(
            path,
            _canonical({"payload": payload, "terminal_evidence_sha256": digest}) + b"\n",
            exists_code="TERMINAL_PHASE_EVIDENCE_ALREADY_EXISTS",
            error_code="TERMINAL_PHASE_EVIDENCE_WRITE_FAILED",
        )
    return path, digest


def _is_matching_attempt_payload(payload: object, digest: object, attempt_id: object) -> bool:
    if not isinstance(payload, Mapping) or not _valid_digest(digest):
        return False
    return payload.get("attempt_id") == attempt_id


def _observe_checkpoint_for_finish(parent_dir: Path, attempt_id: object) -> str:
    checkpoint_path = parent_dir / f"build-checkpoint-{attempt_id}.json"
    if not checkpoint_path.is_file() or checkpoint_path.is_symlink():
        return "NOT_OBSERVED"
    try:
        checkpoint = _read_checkpoint_json(checkpoint_path)
    except PilotAttemptError:
        return "INVALID"
    payload, digest = checkpoint.get("payload"), checkpoint.get("checkpoint_sha256")
    if not _is_matching_attempt_payload(payload, digest, attempt_id):
        return "INVALID"
    expected_sha = hashlib.sha256(_BUILD_CHECKPOINT_DOMAIN + _canonical(payload)).hexdigest()
    return str(digest) if expected_sha == digest else "INVALID"


def _observe_telemetry_for_finish(parent_dir: Path, attempt_id: object) -> tuple[str, object]:
    telemetry_path = parent_dir / f"stage-c-telemetry-{attempt_id}.json"
    try:
        telemetry, raw_telemetry = _read_checkpoint_json_with_raw(telemetry_path)
        return hashlib.sha256(raw_telemetry).hexdigest(), telemetry
    except (OSError, PilotAttemptError):
        return "NOT_OBSERVED", "NOT_OBSERVED"


def _terminal_phase_finish_valid(
    terminal_phase: Mapping[str, object], raw_terminal: bytes, attempt_id: object,
) -> bool:
    if raw_terminal != _canonical(terminal_phase) + b"\n":
        return False
    payload, digest = terminal_phase.get("payload"), terminal_phase.get("terminal_evidence_sha256")
    if not _is_matching_attempt_payload(payload, digest, attempt_id):
        return False
    return hashlib.sha256(_TERMINAL_PHASE_DOMAIN + _canonical(payload)).hexdigest() == digest


def _observe_terminal_phase_for_finish(parent_dir: Path, attempt_id: object) -> tuple[str, object]:
    terminal_path = parent_dir / f"terminal-phase-{attempt_id}.json"
    try:
        terminal_phase, raw_terminal = _read_checkpoint_json_with_raw(terminal_path)
    except (OSError, PilotAttemptError):
        return "NOT_OBSERVED", "NOT_OBSERVED"
    if _terminal_phase_finish_valid(terminal_phase, raw_terminal, attempt_id):
        return str(terminal_phase["terminal_evidence_sha256"]), terminal_phase["payload"]
    return "INVALID", "INVALID"


def _attach_operational_finish_evidence(parent_dir: Path, record: dict[str, object]) -> None:
    if not isinstance(record.get("operational_reservation"), Mapping):
        return
    attempt_id = record.get("attempt_id")
    record["completed_build_checkpoint_sha256"] = _observe_checkpoint_for_finish(parent_dir, attempt_id)
    record["terminal_stage_c_telemetry_sha256"], record["terminal_stage_c_telemetry"] = (
        _observe_telemetry_for_finish(parent_dir, attempt_id)
    )
    record["terminal_phase_evidence_sha256"], record["terminal_phase_evidence"] = (
        _observe_terminal_phase_for_finish(parent_dir, attempt_id)
    )
