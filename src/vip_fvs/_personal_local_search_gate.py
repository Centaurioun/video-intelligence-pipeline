"""Construction gate, resource reporting, and evidence types for Personal Local search."""
from __future__ import annotations

from dataclasses import dataclass
import time

from ._personal_local_search_auth import (
    ConsumedSearchAuthorization,
    PersonalLocalSearchAuthorization,
    PersonalLocalSearchDenied,
    _parse_time,
)


_CONSTRUCTION_GATE_SEAL = object()
_PREPARATION_SEAL = object()
_RESOURCE_KEYS = ("rss_bytes", "mps_driver_bytes", "temp_bytes")
_RESOURCE_SEMANTICS = {
    "rss_bytes": "PROCESS_LIFETIME_HIGH_WATER",
    "mps_driver_bytes": "SAMPLED_ALLOCATION_NOT_CONTINUOUS_PEAK",
    "temp_bytes": "SAMPLED_USAGE",
    "deadline": "CHECKED_AT_BOUNDARIES_ONLY",
    "continuous_constructor_interruption": "NOT_OBSERVED",
    "unsampled_peaks": "NOT_OBSERVED",
}


def _resolve_loader_model_identity(direct_modality_identity: object) -> object:
    try:
        from .local_semantic import DirectModalityEG2Identity

        if type(direct_modality_identity) is DirectModalityEG2Identity:
            from .eg2_model_loader import _build_direct_modality_eg2_profiles

            return _build_direct_modality_eg2_profiles(direct_modality_identity)[1].model_identity
        return getattr(direct_modality_identity, "model_identity", None)
    except (TypeError, ValueError, AttributeError) as exc:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_LOADER_BINDING_MISMATCH") from exc


def _is_within_limit(value: object, limit: int) -> bool:
    if value is None:
        return True
    return type(value) is int and 0 <= value <= limit


def _sample_and_enforce_search_resources(
    resource_sampler: object,
    authorization: PersonalLocalSearchAuthorization,
) -> dict[str, object]:
    values: dict[str, object] = {key: None for key in _RESOURCE_KEYS}
    if resource_sampler is None:
        return values
    sample = resource_sampler()  # type: ignore[operator]
    values = {
        "rss_bytes": getattr(sample, "peak_rss_bytes", None),
        "mps_driver_bytes": getattr(sample, "mps_driver_bytes", None),
        "temp_bytes": getattr(sample, "temp_bytes", None),
    }
    limits = {
        "rss_bytes": authorization.max_rss_bytes,
        "mps_driver_bytes": authorization.max_mps_driver_bytes,
        "temp_bytes": authorization.max_temp_bytes,
    }
    for name, value in values.items():
        if not _is_within_limit(value, limits[name]):
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_RESOURCE_LIMIT_EXCEEDED")
    return values


def _format_boundary_sample(boundary: str, values: dict[str, object]) -> dict[str, object]:
    statuses = {
        f"{name}_status": "SAMPLED" if value is not None else "NOT_OBSERVED"
        for name, value in values.items()
    }
    classification = "SAMPLED" if any(v is not None for v in values.values()) else "NOT_OBSERVED"
    return {"boundary": boundary, **values, **statuses, "classification": classification}


def _classify_resource_observation(observed_count: int) -> str:
    if observed_count == len(_RESOURCE_KEYS):
        return "SAMPLED"
    return "PARTIAL" if observed_count else "NOT_OBSERVED"


def _build_resource_report(samples: list[dict[str, object]]) -> dict[str, object]:
    values: dict[str, object] = {}
    observed_count = 0
    for key in _RESOURCE_KEYS:
        peak = max((sample[key] for sample in samples if sample[key] is not None), default=None)
        values[key] = peak
        values[f"{key}_status"] = "SAMPLED" if peak is not None else "NOT_OBSERVED"
        if peak is not None:
            observed_count += 1
    values["classification"] = _classify_resource_observation(observed_count)
    values["boundary_samples"] = tuple(dict(sample) for sample in samples)
    values["semantics"] = dict(_RESOURCE_SEMANTICS)
    return values


def _is_valid_gate_init(authorization: object, consumed: object, seal: object) -> bool:
    if seal is not _CONSTRUCTION_GATE_SEAL:
        return False
    if type(authorization) is not PersonalLocalSearchAuthorization:
        return False
    if type(consumed) is not ConsumedSearchAuthorization:
        return False
    return consumed.authorization_sha256 == authorization.sha256


class PersonalLocalSearchConstructionGate:
    """Purpose-specific model-constructor gate for query encoding only."""

    __slots__ = (
        "_authorization", "_consumed", "_claimed", "_seal", "_started", "_clock",
        "_resource_sampler", "_samples",
    )

    def __init__(self, authorization: object, consumed: object, *, _seal: object = None):
        if not _is_valid_gate_init(authorization, consumed, _seal):
            raise TypeError("PERSONAL_LOCAL_SEARCH_GATE_NOT_ISSUED")
        self._authorization = authorization
        self._consumed = consumed
        self._claimed = False
        self._seal = _seal
        self._started = None
        self._clock = time.monotonic
        self._resource_sampler = None
        self._samples: list[dict[str, object]] = []

    def validate_loader_request(
        self,
        *,
        direct_modality_identity: object,
        expected_profile_fingerprints: object,
    ) -> None:
        self.verify_current_implementation()
        model_identity = _resolve_loader_model_identity(direct_modality_identity)
        if type(self._authorization) is not PersonalLocalSearchAuthorization:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_LOADER_BINDING_MISMATCH")
        if type(expected_profile_fingerprints) is not tuple or len(expected_profile_fingerprints) != 2:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_LOADER_BINDING_MISMATCH")
        if expected_profile_fingerprints[1] != self._authorization.runtime_identity:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_LOADER_BINDING_MISMATCH")
        if model_identity != self._authorization.model_identity:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_LOADER_BINDING_MISMATCH")
        self._consumed.verify()

    def verify_current_implementation(self) -> None:
        from .personal_local_search import current_personal_local_search_implementation_sha256

        digest = current_personal_local_search_implementation_sha256()
        if digest != self._authorization.query_implementation_sha256:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_IMPLEMENTATION_MISMATCH")

    def configure_execution_budget(
        self,
        *,
        started_monotonic: float,
        resource_sampler: object,
        clock: object = time.monotonic,
    ) -> None:
        if self._started is not None or not callable(clock):
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_EXECUTION_BUDGET_INVALID")
        if resource_sampler is not None and not callable(resource_sampler):
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_RESOURCE_SAMPLER_INVALID")
        self._started = started_monotonic
        self._clock = clock
        self._resource_sampler = resource_sampler

    def _require_within_wall_clock(self) -> None:
        if self._started is not None and self._clock() - self._started > self._authorization.max_wall_clock_seconds:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_DEADLINE_EXCEEDED")

    def check_boundary(self, boundary: str) -> dict[str, object]:
        from .personal_local_search import _utc_now

        self.verify_current_implementation()
        if _utc_now() >= _parse_time(self._authorization.expires_at):
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_EXPIRED")
        self._require_within_wall_clock()
        values = _sample_and_enforce_search_resources(self._resource_sampler, self._authorization)
        self._require_within_wall_clock()
        result = _format_boundary_sample(boundary, values)
        self._samples.append(result)
        return result

    def constructor_completed(self) -> None:
        self.check_boundary("after_constructor")

    def resource_report(self) -> dict[str, object]:
        return _build_resource_report(self._samples)

    def claim_constructor(self) -> None:
        if self._claimed:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_CONSTRUCTOR_ALREADY_CLAIMED")
        self._consumed.verify()
        self.check_boundary("before_constructor")
        self._claimed = True


@dataclass
class PersonalLocalSearchPreparation:
    paths: object
    authorization: PersonalLocalSearchAuthorization
    completion_raw: bytes
    completion_sha256: str
    startup_raw: bytes
    startup_sha256: str
    query: str
    snapshot: object
    observed_output: object
    construction_gate: PersonalLocalSearchConstructionGate
    started_monotonic: float
    query_encoding_attempts: int = 0
    query_encoding_successes: int = 0
    _used: bool = False
    _seal: object = None

    def __post_init__(self) -> None:
        if self._seal is not _PREPARATION_SEAL:
            raise TypeError("PERSONAL_LOCAL_SEARCH_PREPARATION_NOT_VERIFIED")


@dataclass(frozen=True)
class PersonalLocalSearchExecutionEvidence:
    constructor_entries: int
    query_encoding_attempts: int
    query_encoding_successes: int
    elapsed_wall_clock_ms: int = 0
    resource_observations: dict[str, object] | None = None


@dataclass(frozen=True)
class PersonalLocalSearchEvidence:
    authorization_sha256: str
    authorization_mode: str
    authorization_reference: str
    query_attempt_id: str
    completion_sha256: str
    generation_id: str
    revision_id: str
    query_sha256: str
    runtime_identity: str
    top_k: int
    hit_count: int
    artifact_inventory_sha256: str
    query_implementation_sha256: str
    execution: PersonalLocalSearchExecutionEvidence


def _build_personal_local_search_evidence(
    preparation: PersonalLocalSearchPreparation,
    runtime: object,
    result: object,
    gate: PersonalLocalSearchConstructionGate,
) -> PersonalLocalSearchEvidence:
    authorization = preparation.authorization
    return PersonalLocalSearchEvidence(
        authorization_sha256=authorization.sha256,
        completion_sha256=preparation.completion_sha256,
        authorization_mode=authorization.authorization_mode,
        authorization_reference=authorization.authorization_reference,
        query_attempt_id=authorization.query_attempt_id,
        generation_id=preparation.snapshot.generation_id,
        revision_id=preparation.snapshot.revision_id,
        query_sha256=authorization.query_sha256,
        runtime_identity=runtime.profile.profile_fingerprint,
        top_k=authorization.top_k,
        hit_count=len(result.hits),
        artifact_inventory_sha256=preparation.observed_output.artifact_inventory_sha256,
        query_implementation_sha256=authorization.query_implementation_sha256,
        execution=PersonalLocalSearchExecutionEvidence(
            constructor_entries=int(gate._claimed),
            query_encoding_attempts=preparation.query_encoding_attempts,
            query_encoding_successes=preparation.query_encoding_successes,
            elapsed_wall_clock_ms=int((time.monotonic() - preparation.started_monotonic) * 1000),
            resource_observations=gate.resource_report(),
        ),
    )
