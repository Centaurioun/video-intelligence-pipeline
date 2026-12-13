"""Query-only search over one completed sealed Personal Local generation."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
import re
import time
from pathlib import Path
from types import MappingProxyType

from gate0.canonical_json import canonical_bytes


_FIELDS = frozenset({
    "schema_id", "authorization_mode", "authorization_reference", "authorization_id",
    "query_attempt_id", "generation_id", "revision_id", "attempt_id",
    "startup_sha256", "reservation_sha256", "build_evidence_sha256",
    "artifact_inventory_sha256", "runtime_identity", "model_identity", "query_sha256", "top_k",
    "query_budget", "issued_at", "expires_at", "max_wall_clock_seconds", "max_rss_bytes",
    "max_mps_driver_bytes", "max_temp_bytes",
})
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
_AUTH_SEAL = object()
_CONSTRUCTION_GATE_SEAL = object()
_REQUIRED_AUTHORIZATION_REFERENCE = (
    "codex-thread:01a26c87-7a22-7c81-90af-86d718f7cc36#R279_P1_AUTHORIZATION_DECISION"
)


class PersonalLocalSearchDenied(ValueError):
    """A query-only Personal Local search failed its closed contract."""


class PersonalLocalSearchConstructionGate:
    """Purpose-specific model-constructor gate for query encoding only."""

    __slots__ = ("_authorization", "_consumed", "_claimed", "_seal")

    def __init__(self, authorization: object, consumed: object, *, _seal: object = None):
        if (type(authorization) is not PersonalLocalSearchAuthorization
                or type(consumed) is not ConsumedSearchAuthorization
                or consumed.authorization_sha256 != authorization.sha256
                or _seal is not _CONSTRUCTION_GATE_SEAL):
            raise TypeError("PERSONAL_LOCAL_SEARCH_GATE_NOT_ISSUED")
        self._authorization = authorization
        self._consumed = consumed
        self._claimed = False
        self._seal = _seal

    def validate_loader_request(
        self, *, direct_modality_identity: object, expected_profile_fingerprints: object,
    ) -> None:
        if (type(self._authorization) is not PersonalLocalSearchAuthorization
                or type(expected_profile_fingerprints) is not tuple
                or len(expected_profile_fingerprints) != 2
                or expected_profile_fingerprints[1] != self._authorization.runtime_identity
                or getattr(direct_modality_identity, "model_identity", None) != self._authorization.model_identity):
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_LOADER_BINDING_MISMATCH")
        self._consumed.verify()

    def claim_constructor(self) -> None:
        if self._claimed:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_CONSTRUCTOR_ALREADY_CLAIMED")
        self._claimed = True


def _create_personal_local_search_construction_gate(
    authorization: PersonalLocalSearchAuthorization, consumed: "ConsumedSearchAuthorization",
) -> PersonalLocalSearchConstructionGate:
    return PersonalLocalSearchConstructionGate(authorization, consumed, _seal=_CONSTRUCTION_GATE_SEAL)


_PREPARATION_SEAL = object()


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
    _used: bool = False
    _seal: object = None

    def __post_init__(self) -> None:
        if self._seal is not _PREPARATION_SEAL:
            raise TypeError("PERSONAL_LOCAL_SEARCH_PREPARATION_NOT_VERIFIED")


def prepare_persistent_personal_local_search(
    *, paths: object, authorization: PersonalLocalSearchAuthorization,
    completion_raw: bytes, expected_completion_sha256: str,
    startup_raw: bytes, expected_startup_sha256: str, query: str,
) -> PersonalLocalSearchPreparation:
    """Verify completed historical evidence and consume query authority before loader entry."""
    from persistent_local_index.video_persistence import video_revision_paths
    from .ordinary_v2_output_evidence import read_persistent_personal_local_video_snapshot
    from .personal_local_video import PersonalLocalStartupConfig

    if type(authorization) is not PersonalLocalSearchAuthorization:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_REQUIRED")
    if type(paths) is not type(video_revision_paths(Path("/tmp"), authorization.generation_id,
                                                   authorization.revision_id)):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_PATHS_INVALID")
    if type(query) is not str or not query.strip() or hashlib.sha256(query.encode("utf-8")).hexdigest() != authorization.query_sha256:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_QUERY_MISMATCH")
    if (hashlib.sha256(completion_raw).hexdigest() != expected_completion_sha256
            or expected_completion_sha256 != authorization.build_evidence_sha256):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_BUILD_EVIDENCE_MISMATCH")
    if (hashlib.sha256(startup_raw).hexdigest() != expected_startup_sha256
            or expected_startup_sha256 != authorization.startup_sha256):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_STARTUP_EVIDENCE_MISMATCH")
    startup = PersonalLocalStartupConfig.from_canonical_bytes(
        startup_raw, expected_sha256=expected_startup_sha256,
    )
    startup_limits = startup.resource_ceilings
    if (authorization.max_wall_clock_seconds > startup.max_wall_clock_seconds
            or any(getattr(authorization, name) > startup_limits[name] for name in (
                "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
            ))):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_LIMIT_EXCEEDS_STARTUP")
    now = datetime.now(timezone.utc)
    if not (_parse_time(authorization.issued_at) <= now < _parse_time(authorization.expires_at)):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_EXPIRED")
    if (paths.root.parent.name, paths.root.name) != (authorization.generation_id, authorization.revision_id):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_GENERATION_MISMATCH")
    snapshot, observed = read_persistent_personal_local_video_snapshot(
        paths, generation_id=authorization.generation_id, revision_id=authorization.revision_id,
        completion_raw=completion_raw, expected_completion_sha256=expected_completion_sha256,
        expected_artifact_inventory_sha256=authorization.artifact_inventory_sha256,
        startup_raw=startup_raw, expected_startup_sha256=expected_startup_sha256,
        attempt_id=authorization.attempt_id, expected_reservation_sha256=authorization.reservation_sha256,
    )
    if snapshot.runtime_identity != authorization.runtime_identity:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_SNAPSHOT_PROFILE_MISMATCH")
    consumed = consume_search_authorization(paths.root.parents[2], authorization)
    return PersonalLocalSearchPreparation(
        paths=paths, authorization=authorization, completion_raw=completion_raw,
        completion_sha256=expected_completion_sha256, startup_raw=startup_raw,
        startup_sha256=expected_startup_sha256, query=query, snapshot=snapshot,
        observed_output=observed,
        construction_gate=_create_personal_local_search_construction_gate(authorization, consumed),
        started_monotonic=time.monotonic(), _seal=_PREPARATION_SEAL,
    )


@dataclass(frozen=True)
class PersonalLocalSearchAuthorization:
    _raw: bytes
    _value: dict[str, object]
    _seal: object

    def __post_init__(self) -> None:
        if self._seal is not _AUTH_SEAL:
            raise TypeError("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_NOT_VERIFIED")

    @classmethod
    def from_canonical_bytes(cls, raw: bytes, *, expected_sha256: str) -> "PersonalLocalSearchAuthorization":
        if type(raw) is not bytes or len(raw) > 65536:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_BYTES_INVALID")
        if type(expected_sha256) is not str or _DIGEST.fullmatch(expected_sha256) is None:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_DIGEST_INVALID")
        if hashlib.sha256(raw).hexdigest() != expected_sha256:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_DIGEST_MISMATCH")
        try:
            value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_JSON_INVALID") from exc
        if type(value) is not dict or set(value) != _FIELDS:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_FIELDS_INVALID")
        if canonical_bytes(value) != raw:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_NONCANONICAL")
        if value["schema_id"] != "vip.personal-local.search-authorization.v1":
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_SCHEMA_INVALID")
        if value["authorization_mode"] != "DELEGATED_OWNER_AUTHORIZED":
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_MODE_INVALID")
        reference = value["authorization_reference"]
        if (type(reference) is not str or reference != _REQUIRED_AUTHORIZATION_REFERENCE):
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_REFERENCE_INVALID")
        for name in ("generation_id", "build_evidence_sha256", "artifact_inventory_sha256", "query_sha256"):
            if type(value[name]) is not str or _DIGEST.fullmatch(value[name]) is None:
                label = "QUERY_DIGEST" if name == "query_sha256" else name.upper()
                raise PersonalLocalSearchDenied(f"PERSONAL_LOCAL_SEARCH_{label}_INVALID")
        for name in ("revision_id", "attempt_id", "query_attempt_id", "runtime_identity", "model_identity"):
            if type(value[name]) is not str or not value[name]:
                raise PersonalLocalSearchDenied(f"PERSONAL_LOCAL_SEARCH_{name.upper()}_INVALID")
        if _ID.fullmatch(value["query_attempt_id"]) is None:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_QUERY_ATTEMPT_ID_INVALID")
        if type(value["authorization_id"]) is not str or _ID.fullmatch(value["authorization_id"]) is None:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_ID_INVALID")
        for name in ("startup_sha256", "reservation_sha256"):
            if type(value[name]) is not str or _DIGEST.fullmatch(value[name]) is None:
                raise PersonalLocalSearchDenied(f"PERSONAL_LOCAL_SEARCH_{name.upper()}_INVALID")
        if (type(value["top_k"]) is not int or value["top_k"] <= 0
                or type(value["query_budget"]) is not int or value["query_budget"] != 1):
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_BUDGET_OR_TOP_K_INVALID")
        if (type(value["max_wall_clock_seconds"]) not in (int, float)
                or type(value["max_wall_clock_seconds"]) is bool
                or value["max_wall_clock_seconds"] <= 0):
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_WALL_CLOCK_INVALID")
        for name in ("max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes"):
            if type(value[name]) is not int or value[name] <= 0:
                raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_RESOURCE_LIMIT_INVALID")
        try:
            issued = _parse_time(value["issued_at"])
            expires = _parse_time(value["expires_at"])
        except (TypeError, ValueError) as exc:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_EXPIRY_INVALID") from exc
        if expires <= issued:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_EXPIRY_INVALID")
        return cls(raw, MappingProxyType(value), _AUTH_SEAL)

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self._raw).hexdigest()

    def __getattr__(self, name: str):
        if name.startswith("_"):
            raise AttributeError(name)
        try:
            return self._value[name]
        except KeyError as exc:
            raise AttributeError(name) from exc


def prepare_personal_local_search_authorization(
    *, authorization_mode: str, authorization_reference: str, authorization_id: str,
    query_attempt_id: str, generation_id: str, revision_id: str, attempt_id: str,
    startup_sha256: str, reservation_sha256: str, build_evidence_sha256: str,
    artifact_inventory_sha256: str, runtime_identity: str, model_identity: str,
    query: str, top_k: int, max_wall_clock_seconds: float, max_rss_bytes: int,
    max_mps_driver_bytes: int, max_temp_bytes: int, expires_at: str,
) -> PersonalLocalSearchAuthorization:
    """Prepare one stable, digest-pinned query grant from a delegated owner declaration."""
    if type(query) is not str or not query.strip():
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_QUERY_INVALID")
    issued_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    value = {
        "schema_id": "vip.personal-local.search-authorization.v1",
        "authorization_mode": authorization_mode,
        "authorization_reference": authorization_reference,
        "authorization_id": authorization_id, "query_attempt_id": query_attempt_id,
        "generation_id": generation_id, "revision_id": revision_id, "attempt_id": attempt_id,
        "startup_sha256": startup_sha256, "reservation_sha256": reservation_sha256,
        "build_evidence_sha256": build_evidence_sha256,
        "artifact_inventory_sha256": artifact_inventory_sha256,
        "runtime_identity": runtime_identity, "model_identity": model_identity,
        "query_sha256": hashlib.sha256(query.encode("utf-8")).hexdigest(), "top_k": top_k,
        "query_budget": 1, "issued_at": issued_at, "expires_at": expires_at,
        "max_wall_clock_seconds": max_wall_clock_seconds, "max_rss_bytes": max_rss_bytes,
        "max_mps_driver_bytes": max_mps_driver_bytes, "max_temp_bytes": max_temp_bytes,
    }
    raw = canonical_bytes(value)
    return PersonalLocalSearchAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("DUPLICATE_FIELD")
        result[key] = value
    return result


def _parse_time(value: object) -> datetime:
    if type(value) is not str:
        raise ValueError("TIMESTAMP_TYPE")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("TIMESTAMP_TIMEZONE")
    return parsed.astimezone(timezone.utc)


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
    execution: PersonalLocalSearchExecutionEvidence


_CONSUMED_SEAL = object()


@dataclass(frozen=True)
class ConsumedSearchAuthorization:
    authorization_sha256: str
    authorization_reference: str
    query_attempt_id: str
    path: Path
    _seal: object

    def __post_init__(self) -> None:
        if self._seal is not _CONSUMED_SEAL:
            raise TypeError("PERSONAL_LOCAL_SEARCH_CONSUMPTION_NOT_VERIFIED")

    def verify(self) -> None:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(self.path, flags)
            with os.fdopen(fd, "rb") as stream:
                raw = stream.read(65537)
        except OSError as exc:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_CONSUMPTION_MARKER_UNAVAILABLE") from exc
        expected = canonical_bytes({
            "authorization_sha256": self.authorization_sha256,
            "authorization_reference": self.authorization_reference,
            "query_attempt_id": self.query_attempt_id,
            "consumed_at": json.loads(raw).get("consumed_at") if raw else None,
        })
        if raw != expected:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_CONSUMPTION_MARKER_INVALID")


def consume_search_authorization(
    output_root: Path, authorization: PersonalLocalSearchAuthorization,
) -> ConsumedSearchAuthorization:
    """Durably consume a one-query authorization outside the sealed generation."""
    if not isinstance(output_root, Path) or type(authorization) is not PersonalLocalSearchAuthorization:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_CONSUMPTION_INPUT_INVALID")
    flags_dir = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        root_fd = os.open(output_root, flags_dir)
    except OSError as exc:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_OUTPUT_ROOT_UNSAFE") from exc
    try:
        try:
            os.mkdir("personal-local-search-attempts", 0o700, dir_fd=root_fd)
        except FileExistsError:
            pass
        state_fd = os.open("personal-local-search-attempts", flags_dir, dir_fd=root_fd)
        try:
            payload = canonical_bytes({"authorization_sha256": authorization.sha256,
                                       "authorization_reference": authorization.authorization_reference,
                                       "query_attempt_id": authorization.query_attempt_id,
                                       "consumed_at": datetime.now(timezone.utc).isoformat()})
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
            try:
                fd = os.open(f"{authorization.query_attempt_id}.json", flags, 0o600, dir_fd=state_fd)
            except FileExistsError as exc:
                raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_AUTHORIZATION_REPLAY") from exc
            try:
                with os.fdopen(fd, "wb", closefd=False) as stream:
                    stream.write(payload)
                    stream.flush()
                    os.fsync(fd)
                os.fsync(state_fd)
            finally:
                os.close(fd)
        finally:
            os.close(state_fd)
    finally:
        os.close(root_fd)
    marker = output_root / "personal-local-search-attempts" / f"{authorization.query_attempt_id}.json"
    return ConsumedSearchAuthorization(
        authorization_sha256=authorization.sha256,
        authorization_reference=authorization.authorization_reference,
        query_attempt_id=authorization.query_attempt_id,
        path=marker, _seal=_CONSUMED_SEAL,
    )


def search_persistent_personal_local_generation(
    *, paths: object, authorization: PersonalLocalSearchAuthorization,
    completion_raw: bytes, expected_completion_sha256: str,
    startup_raw: bytes, expected_startup_sha256: str, query: str, runtime: object,
) -> tuple[object, PersonalLocalSearchEvidence]:
    """Validate one query grant, reopen sealed vectors, and encode only query text."""
    from .local_semantic import CheckedRealEG2Runtime, CheckedSyntheticEG2Runtime
    from .ordinary_v2_output_evidence import read_persistent_personal_local_video_snapshot
    from .video_retrieval import search_video_window_snapshot
    preparation = prepare_persistent_personal_local_search(
        paths=paths, authorization=authorization, completion_raw=completion_raw,
        expected_completion_sha256=expected_completion_sha256, startup_raw=startup_raw,
        expected_startup_sha256=expected_startup_sha256, query=query,
    )
    return execute_prepared_personal_local_search(preparation, runtime)


def execute_prepared_personal_local_search(
    preparation: PersonalLocalSearchPreparation, runtime: object, *, resource_sampler: object = None,
) -> tuple[object, PersonalLocalSearchEvidence]:
    from .local_semantic import CheckedRealEG2Runtime, CheckedSyntheticEG2Runtime
    from .ordinary_v2_output_evidence import read_persistent_personal_local_video_snapshot
    from .video_retrieval import search_video_window_snapshot

    if type(preparation) is not PersonalLocalSearchPreparation or preparation._seal is not _PREPARATION_SEAL:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_PREPARATION_INVALID")
    if preparation._used:
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_PREPARATION_ALREADY_USED")
    preparation._used = True
    paths, authorization = preparation.paths, preparation.authorization
    if type(runtime) not in (CheckedRealEG2Runtime, CheckedSyntheticEG2Runtime):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_CHECKED_RUNTIME_REQUIRED")
    if (runtime.profile.profile_fingerprint != authorization.runtime_identity
            or getattr(runtime.profile, "representation_kind", "VIDEO_WINDOW") != "VIDEO_WINDOW"):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_RUNTIME_MISMATCH")
    started = preparation.started_monotonic
    snapshot, observed = preparation.snapshot, preparation.observed_output
    if (runtime.profile.profile_fingerprint != snapshot.runtime_identity
            or runtime.profile.model_identity != authorization.model_identity):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_SNAPSHOT_PROFILE_MISMATCH")
    if resource_sampler is not None and not callable(resource_sampler):
        raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_RESOURCE_SAMPLER_INVALID")

    def sample_and_enforce() -> dict[str, object]:
        if resource_sampler is None:
            return {"classification": "NOT_OBSERVED", "rss_bytes": None,
                    "mps_driver_bytes": None, "temp_bytes": None}
        sample = resource_sampler()
        values = {
            "rss_bytes": getattr(sample, "peak_rss_bytes", None),
            "mps_driver_bytes": getattr(sample, "mps_driver_bytes", None),
            "temp_bytes": getattr(sample, "temp_bytes", None),
        }
        limits = {"rss_bytes": authorization.max_rss_bytes,
                  "mps_driver_bytes": authorization.max_mps_driver_bytes,
                  "temp_bytes": authorization.max_temp_bytes}
        for name, value in values.items():
            if value is not None and (type(value) is not int or value < 0 or value > limits[name]):
                raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_RESOURCE_LIMIT_EXCEEDED")
        return {"classification": "SAMPLED", **values}

    resource_before = sample_and_enforce()

    def revalidate() -> None:
        if time.monotonic() - started > authorization.max_wall_clock_seconds:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_DEADLINE_EXCEEDED")
        _, current = read_persistent_personal_local_video_snapshot(
            paths, generation_id=authorization.generation_id, revision_id=authorization.revision_id,
            completion_raw=preparation.completion_raw, expected_completion_sha256=preparation.completion_sha256,
            expected_artifact_inventory_sha256=authorization.artifact_inventory_sha256,
            startup_raw=preparation.startup_raw, expected_startup_sha256=preparation.startup_sha256,
            attempt_id=authorization.attempt_id, expected_reservation_sha256=authorization.reservation_sha256,
        )
        if current._payload_sha256 != observed._payload_sha256:
            raise PersonalLocalSearchDenied("PERSONAL_LOCAL_SEARCH_OUTPUT_CHANGED")

    counts = {"attempts": 0, "successes": 0}
    def query_attempt(count: int) -> None:
        counts["attempts"] += count
        revalidate()
    def query_success(count: int) -> None:
        revalidate()
        counts["successes"] += count
    result = search_video_window_snapshot(
        snapshot=snapshot, runtime=runtime, query=preparation.query, top_k=authorization.top_k,
        revalidate=revalidate, on_query_attempt=query_attempt, on_query_success=query_success,
    )
    resource_after = sample_and_enforce()
    resource_observations = {
        key: resource_after[key] if resource_after[key] is not None else resource_before[key]
        for key in ("rss_bytes", "mps_driver_bytes", "temp_bytes")
    }
    resource_observations["classification"] = (
        "SAMPLED" if any(value is not None for value in resource_observations.values()) else "NOT_OBSERVED"
    )
    evidence = PersonalLocalSearchEvidence(
        authorization_sha256=authorization.sha256, completion_sha256=preparation.completion_sha256,
        authorization_mode=authorization.authorization_mode,
        authorization_reference=authorization.authorization_reference,
        query_attempt_id=authorization.query_attempt_id,
        generation_id=snapshot.generation_id, revision_id=snapshot.revision_id,
        query_sha256=authorization.query_sha256, runtime_identity=runtime.profile.profile_fingerprint,
        top_k=authorization.top_k, hit_count=len(result.hits),
        artifact_inventory_sha256=observed.artifact_inventory_sha256,
        execution=PersonalLocalSearchExecutionEvidence(
            constructor_entries=int(preparation.construction_gate._claimed),
            query_encoding_attempts=counts["attempts"],
            query_encoding_successes=counts["successes"],
            elapsed_wall_clock_ms=int((time.monotonic() - started) * 1000),
            resource_observations=resource_observations,
        ),
    )
    return result, evidence
