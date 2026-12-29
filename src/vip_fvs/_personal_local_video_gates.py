"""One-shot model construction gates, execution accounting, and query evidence."""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import math
import threading
import time
from pathlib import Path
from typing import Any, Mapping

from gate0.canonical_json import canonical_bytes

from ._personal_local_video_attempts import (
    _PinnedConsentContext,
    _validate_pinned_consent_context,
    claim_personal_local_attempt_constructor,
    get_personal_local_attempt_state,
    reserve_personal_local_attempt,
)
from ._personal_local_video_records import (
    PersonalLocalAttemptRecord,
    PersonalLocalConsentRecord,
    PersonalLocalContractError,
    PersonalLocalStartupConfig,
    PersonalLocalWorkloadPreview,
    _is_nonnegative_strict_int,
    _is_positive_strict_int,
)

_PERSONAL_LOCAL_GATE_SEAL = object()


def _require_positive_accounting_delta(count: int, code: str) -> None:
    if not _is_positive_strict_int(count):
        raise PersonalLocalContractError(code)


class PersonalLocalExecutionAccounting:
    """Thread-safe run-local counters for constructor and successful/attempted encodings."""

    __slots__ = (
        "_lock", "_started", "_constructor_entries", "_build_attempts", "_build_successes",
        "_query_attempts", "_query_successes",
    )

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._started = time.monotonic()
        self._constructor_entries = 0
        self._build_attempts = 0
        self._build_successes = 0
        self._query_attempts = 0
        self._query_successes = 0

    def physical_constructor_entry(self) -> None:
        with self._lock:
            self._constructor_entries += 1
            if self._constructor_entries > 1:
                raise PersonalLocalContractError("PERSONAL_LOCAL_CONSTRUCTOR_BUDGET_EXCEEDED")

    def build_attempt(self, count: int = 1) -> None:
        _require_positive_accounting_delta(count, "PERSONAL_LOCAL_BUILD_ACCOUNTING_INVALID")
        with self._lock:
            self._build_attempts += count

    def build_success(self, count: int = 1) -> None:
        _require_positive_accounting_delta(count, "PERSONAL_LOCAL_BUILD_ACCOUNTING_INVALID")
        with self._lock:
            self._build_successes += count
            if self._build_successes > self._build_attempts:
                raise PersonalLocalContractError("PERSONAL_LOCAL_BUILD_ACCOUNTING_INVALID")

    def query_attempt(self, count: int = 1) -> None:
        _require_positive_accounting_delta(count, "PERSONAL_LOCAL_QUERY_ACCOUNTING_INVALID")
        with self._lock:
            self._query_attempts += count

    def _check_budget_available_unlocked(self, additional: int, budget: int) -> None:
        if not _is_positive_strict_int(budget):
            raise PersonalLocalContractError("PERSONAL_LOCAL_ENCODING_BUDGET_INVALID")
        if self._build_attempts + self._query_attempts + additional > budget:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ENCODING_BUDGET_EXCEEDED")

    def reserve_build_encoding(self, *, budget: int) -> None:
        """Atomically debit one combined BUILD/query encoding slot before encoder entry."""
        with self._lock:
            self._check_budget_available_unlocked(1, budget)
            self._build_attempts += 1

    def reserve_query_encoding(self, *, budget: int) -> None:
        """Reserve the one bounded query atomically before retrieval can invoke its encoder."""
        with self._lock:
            self._check_budget_available_unlocked(1, budget)
            self._query_attempts += 1

    def query_success(self, count: int = 1) -> None:
        _require_positive_accounting_delta(count, "PERSONAL_LOCAL_QUERY_ACCOUNTING_INVALID")
        with self._lock:
            self._query_successes += count
            if self._query_successes > self._query_attempts:
                raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_ACCOUNTING_INVALID")

    def completion_snapshot(self, *, persisted_window_count: int) -> dict[str, int]:
        if not _is_nonnegative_strict_int(persisted_window_count):
            raise PersonalLocalContractError("PERSONAL_LOCAL_PERSISTED_WINDOW_COUNT_INVALID")
        with self._lock:
            return {
                "physical_constructor_entries": self._constructor_entries,
                "build_encoding_attempts": self._build_attempts,
                "build_encoding_successes": self._build_successes,
                "query_encoding_attempts": self._query_attempts,
                "query_encoding_successes": self._query_successes,
                "persisted_window_count": persisted_window_count,
                "elapsed_wall_clock_ms": max(0, math.ceil((time.monotonic() - self._started) * 1000)),
            }

    def require_encoding_budget(self, *, additional_encodings: int, budget: int) -> None:
        if not _is_positive_strict_int(additional_encodings) or not _is_positive_strict_int(budget):
            raise PersonalLocalContractError("PERSONAL_LOCAL_ENCODING_BUDGET_INVALID")
        with self._lock:
            self._check_budget_available_unlocked(additional_encodings, budget)

    @property
    def started_monotonic(self) -> float:
        with self._lock:
            return self._started


@dataclass(frozen=True)
class _LoaderValidationRequest:
    model_root: str | Path
    model_revision: str
    weights_sha256: str
    processor_digest: str
    artifact_inventory_sha256: str | None
    direct_modality_identity: object
    expected_profile_fingerprints: tuple[str, str] | None
    application_identity: str | None
    application_version: str | None
    application_implementation_sha256: str | None
    runtime_implementation_sha256: str
    precall_binding: object | None


def _loader_request_matches_startup_commitments(
    gate: PersonalLocalConstructionGate,
    req: _LoaderValidationRequest,
) -> bool:
    from .local_semantic import DirectModalityEG2Identity

    if type(req.direct_modality_identity) is not DirectModalityEG2Identity:
        return False
    if req.expected_profile_fingerprints is None or len(req.expected_profile_fingerprints) != 2:
        return False
    tech = gate._startup.technical_commitments
    profiles = tech["modality_profile"]
    expected_pairs = (
        (str(Path(req.model_root)), gate._startup.model_root),
        (req.model_revision, tech["model"]["revision"]),
        (req.weights_sha256, tech["model"]["weights_sha256"]),
        (req.artifact_inventory_sha256, tech["model"]["artifact_inventory_sha256"]),
        (req.processor_digest, tech["processor"]["artifact_inventory_sha256"]),
        (req.expected_profile_fingerprints, (profiles["point_fingerprint"], profiles["video_fingerprint"])),
        (req.application_identity, tech["application"]["identity"]),
        (req.application_version, tech["application"]["version"]),
        (req.application_implementation_sha256, tech["application"]["implementation_sha256"]),
        (req.runtime_implementation_sha256, tech["runtime"]["implementation_sha256"]),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        return False
    state = get_personal_local_attempt_state(
        startup=gate._startup,
        attempt_id=gate._reservation.attempt_id,
        expected_startup_sha256=gate._pins[0],
        expected_attempt_sha256=gate._reservation.sha256,
    )
    return state == "RESERVED"


def _direct_identity_matches_loader_commitments(
    tech: Mapping[str, Any],
    direct_identity: Any,
    processor_digest: str,
) -> bool:
    model = tech["model"]
    processor = tech["processor"]
    runtime = tech["runtime"]
    expected_pairs = (
        (direct_identity.model_revision, model["revision"]),
        (direct_identity.weights_sha256, model["weights_sha256"]),
        (direct_identity.model_inventory_sha256, model["artifact_inventory_sha256"]),
        (direct_identity.processor_identity, processor["identity"]),
        (direct_identity.processor_digest, processor_digest),
        (direct_identity.runtime_identity, runtime["identity"]),
        (direct_identity.runtime_lock_sha256, runtime["runtime_lock_sha256"]),
        (direct_identity.package_set_sha256, runtime["package_set_sha256"]),
    )
    return all(actual == expected for actual, expected in expected_pairs)


def _validate_gate_loader_request(
    gate: PersonalLocalConstructionGate,
    req: _LoaderValidationRequest,
) -> None:
    startup_pin, preview_pin, consent_pin = gate._pins
    _validate_pinned_consent_context(
        _PinnedConsentContext(
            startup=gate._startup,
            preview=gate._preview,
            consent=gate._consent,
            expected_startup_sha256=startup_pin,
            expected_preview_sha256=preview_pin,
            expected_consent_sha256=consent_pin,
        )
    )
    if not _loader_request_matches_startup_commitments(gate, req):
        raise PersonalLocalContractError("PERSONAL_LOCAL_LOADER_COMMITMENT_MISMATCH")
    if not _direct_identity_matches_loader_commitments(
        gate._startup.technical_commitments, req.direct_modality_identity, req.processor_digest,
    ):
        raise PersonalLocalContractError("PERSONAL_LOCAL_LOADER_IDENTITY_MISMATCH")


class PersonalLocalConstructionGate:
    """Internal one-shot loader gate issued only after local consent and reservation."""

    __slots__ = (
        "_seal", "_startup", "_preview", "_consent", "_reservation", "_pins", "_accounting",
        "_claimed", "_claim_lock",
    )

    def __init__(
        self,
        seal: object,
        startup: PersonalLocalStartupConfig,
        preview: PersonalLocalWorkloadPreview,
        consent: PersonalLocalConsentRecord,
        reservation: PersonalLocalAttemptRecord,
        pins: tuple[str, str, str],
        accounting: PersonalLocalExecutionAccounting | None = None,
    ) -> None:
        if seal is not _PERSONAL_LOCAL_GATE_SEAL:
            raise TypeError("Personal Local construction gates are issued by the consent workflow")
        object.__setattr__(self, "_seal", seal)
        object.__setattr__(self, "_startup", startup)
        object.__setattr__(self, "_preview", preview)
        object.__setattr__(self, "_consent", consent)
        object.__setattr__(self, "_reservation", reservation)
        object.__setattr__(self, "_pins", pins)
        object.__setattr__(self, "_accounting", accounting)
        object.__setattr__(self, "_claimed", False)
        object.__setattr__(self, "_claim_lock", threading.Lock())

    def __setattr__(self, name: str, value: object) -> None:
        del name, value
        raise AttributeError("Personal Local construction gates are immutable")

    def validate_loader_request(
        self,
        *,
        model_root: str | Path,
        model_revision: str,
        weights_sha256: str,
        processor_digest: str,
        artifact_inventory_sha256: str | None,
        direct_modality_identity: object,
        expected_profile_fingerprints: tuple[str, str] | None,
        application_identity: str | None,
        application_version: str | None,
        application_implementation_sha256: str | None,
        runtime_implementation_sha256: str,
        precall_binding: object | None,
    ) -> None:
        if self._seal is not _PERSONAL_LOCAL_GATE_SEAL or precall_binding is not None:
            raise PersonalLocalContractError("PERSONAL_LOCAL_LOADER_GATE_INVALID")
        _validate_gate_loader_request(
            self,
            _LoaderValidationRequest(
                model_root=model_root,
                model_revision=model_revision,
                weights_sha256=weights_sha256,
                processor_digest=processor_digest,
                artifact_inventory_sha256=artifact_inventory_sha256,
                direct_modality_identity=direct_modality_identity,
                expected_profile_fingerprints=expected_profile_fingerprints,
                application_identity=application_identity,
                application_version=application_version,
                application_implementation_sha256=application_implementation_sha256,
                runtime_implementation_sha256=runtime_implementation_sha256,
                precall_binding=precall_binding,
            ),
        )

    def claim_constructor(self) -> None:
        with self._claim_lock:
            if self._seal is not _PERSONAL_LOCAL_GATE_SEAL or self._claimed:
                raise PersonalLocalContractError("PERSONAL_LOCAL_CONSTRUCTOR_ALREADY_CLAIMED")
            claim_personal_local_attempt_constructor(
                startup=self._startup,
                attempt_id=self._reservation.attempt_id,
                expected_startup_sha256=self._pins[0],
                expected_attempt_sha256=self._reservation.sha256,
            )
            object.__setattr__(self, "_claimed", True)
            if self._accounting is not None:
                self._accounting.physical_constructor_entry()


def open_personal_local_construction_gate(
    *,
    startup: PersonalLocalStartupConfig,
    preview: PersonalLocalWorkloadPreview,
    consent: PersonalLocalConsentRecord,
    attempt_id: str,
    created_at: str,
    expected_startup_sha256: str,
    expected_preview_sha256: str,
    expected_consent_sha256: str,
    accounting: PersonalLocalExecutionAccounting | None = None,
) -> tuple[PersonalLocalConstructionGate, PersonalLocalAttemptRecord]:
    """Validate consent and durably reserve before issuing the one-constructor gate."""
    # Resolve the public binding at call time for instrumented workflows.
    from . import personal_local_video as video

    if accounting is not None and type(accounting) is not video.PersonalLocalExecutionAccounting:
        raise PersonalLocalContractError("PERSONAL_LOCAL_EXECUTION_ACCOUNTING_INVALID")
    reservation = reserve_personal_local_attempt(
        startup=startup,
        preview=preview,
        consent=consent,
        attempt_id=attempt_id,
        created_at=created_at,
        expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256,
        expected_consent_sha256=expected_consent_sha256,
    )
    pins = (expected_startup_sha256, expected_preview_sha256, expected_consent_sha256)
    return (
        PersonalLocalConstructionGate(
            _PERSONAL_LOCAL_GATE_SEAL, startup, preview, consent, reservation, pins, accounting,
        ),
        reservation,
    )


_PERSONAL_LOCAL_QUERY_SEAL = object()


@dataclass(frozen=True)
class PersonalLocalQueryEvidence:
    query_sha256: str
    runtime_identity: str
    runtime_object_id: int
    top_k: int
    hit_count: int
    attempt_id: str
    reservation_sha256: str
    generation_id: str
    revision_id: str
    artifact_inventory_sha256: str
    _payload_sha256: str = field(default="", repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        raw = canonical_bytes({
            "query_sha256": self.query_sha256,
            "runtime_identity": self.runtime_identity,
            "runtime_object_id": self.runtime_object_id,
            "top_k": self.top_k,
            "hit_count": self.hit_count,
            "attempt_id": self.attempt_id,
            "reservation_sha256": self.reservation_sha256,
            "generation_id": self.generation_id,
            "revision_id": self.revision_id,
            "artifact_inventory_sha256": self.artifact_inventory_sha256,
        })
        if self._seal is not _PERSONAL_LOCAL_QUERY_SEAL:
            raise TypeError("Personal Local query evidence is session-issued")
        if hashlib.sha256(raw).hexdigest() != self._payload_sha256:
            raise TypeError("Personal Local query evidence is session-issued")
