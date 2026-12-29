"""Authorized, bounded multi-member Personal Local VIDEO_WINDOW retrieval."""
from __future__ import annotations

from ._implementation_sources import READ_MODULES

from dataclasses import dataclass
from fractions import Fraction
import hashlib
import math
import os
from pathlib import Path
import resource
import tempfile
import time
from types import SimpleNamespace
from typing import Mapping

import numpy as np

from gate0.canonical_json import canonical_bytes
from persistent_local_index.video_persistence import video_revision_paths

from .eg2_model_loader import load_controlled_local_eg2_runtime
from .local_semantic import RealEG2Profile
from .ordinary_v2_output_evidence import read_persistent_personal_local_video_snapshot
from .personal_local_library_artifacts import read_library_snapshot
from .personal_local_library_session import (
    AuthorizedLibraryQuery,
    PersonalLocalLibrarySearchConstructionGate,
    PersonalLocalLibrarySearchDenied,
)
from .personal_local_library_snapshot import (
    PersonalLocalLibraryPreparationBounds,
    PersonalLocalLibraryReadBounds,
)
from .personal_local_video import PersonalLocalStartupConfig, _attempt_directory
from .video_retrieval import score_video_window_vectors


_DEFAULT_D01_FINGERPRINT = "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176"
_FORBIDDEN_CROSSOVER_KEYS = (
    "personal_local_gate",
    "personal_local_search_gate",
    "personal_local_library_search_gate",
    "precall_binding",
)
_TEMPORAL_INT_FIELDS = (
    "stream_index",
    "start_pts",
    "end_pts_exclusive",
    "timebase_num",
    "timebase_den",
)


def _sample_process_resources(started_at: float, temp_root: Path):
    """Sample only process RSS and temporary storage; never imports/probes Torch."""
    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    rss = int(usage) if os.uname().sysname == "Darwin" else int(usage) * 1024
    temp_bytes = (
        sum(path.stat().st_size for path in temp_root.rglob("*") if path.is_file())
        if temp_root.exists()
        else 0
    )
    return SimpleNamespace(
        elapsed_seconds=max(0.0, time.monotonic() - started_at),
        peak_rss_bytes=rss,
        temp_bytes=temp_bytes,
    )


@dataclass(frozen=True, slots=True)
class PersonalLocalLibrarySearchHit:
    rank: int
    score: float
    generation_id: str
    revision_id: str
    row_id: int
    expected_ordinal: int
    window_fingerprint: str
    occurrence_id: str
    source_revision_id: str
    source_sha256: str
    stream_index: int
    start_pts: int
    end_pts_exclusive: int
    timebase_num: int
    timebase_den: int
    processor_receipt: Mapping[str, object]
    policy: Mapping[str, object]
    evidence_class: str = "MATCHED"
    binding_eligible: bool = False


@dataclass(frozen=True, slots=True)
class PersonalLocalLibrarySearchResult:
    query_id: str
    snapshot_sha256: str
    query_sha256: str
    compatibility_sha256: str
    hits: tuple[PersonalLocalLibrarySearchHit, ...]


def current_personal_local_library_search_implementation_sha256() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def current_personal_local_library_implementation_sha256() -> str:
    root = Path(__file__).resolve().parents[2]
    paths = (
        *(root / relative for relative in READ_MODULES),
        Path(__file__),
        root / "src" / "vip_fvs" / "eg2_model_loader.py",
        root / "src" / "vip_fvs" / "ordinary_v2_output_evidence.py",
        root / "src" / "vip_fvs" / "personal_local_library_artifacts.py",
        root / "src" / "vip_fvs" / "personal_local_library_session.py",
        root / "src" / "vip_fvs" / "personal_local_library_snapshot.py",
    )
    records = [
        {"path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        for path in paths
    ]
    return hashlib.sha256(canonical_bytes(records)).hexdigest()


def _member_preparation_bounds(lease: AuthorizedLibraryQuery) -> PersonalLocalLibraryPreparationBounds:
    bounds = lease.read_bounds
    return PersonalLocalLibraryPreparationBounds(
        max_members=bounds["max_members"],
        max_manifest_bytes=bounds["max_member_artifact_bytes"],
        max_member_artifact_bytes=bounds["max_member_artifact_bytes"],
        max_total_artifact_bytes=bounds["max_artifact_bytes"],
        max_window_rows=bounds["max_window_rows"],
        max_result_candidates=bounds["max_result_candidates"],
        max_vector_bytes=min(bounds["max_vector_bytes"], bounds["max_member_artifact_bytes"]),
    )


def _read_bounds(lease: AuthorizedLibraryQuery) -> PersonalLocalLibraryReadBounds:
    bounds = lease.read_bounds
    return PersonalLocalLibraryReadBounds(
        max_member_artifact_bytes=bounds["max_member_artifact_bytes"],
        max_total_artifact_bytes=bounds["max_artifact_bytes"],
        max_window_rows=bounds["max_window_rows"],
        max_result_candidates=bounds["max_result_candidates"],
        max_vector_bytes=bounds["max_vector_bytes"],
    )


def _tie_key(score: float, hit: PersonalLocalLibrarySearchHit) -> tuple[object, ...]:
    return (
        -score,
        hit.occurrence_id.encode("utf-8"),
        hit.source_revision_id.encode("utf-8"),
        hit.source_sha256.encode("utf-8"),
        hit.stream_index,
        Fraction(hit.start_pts * hit.timebase_num, hit.timebase_den),
        Fraction(hit.end_pts_exclusive * hit.timebase_num, hit.timebase_den),
        hit.window_fingerprint.encode("utf-8"),
        hit.generation_id.encode("utf-8"),
        hit.revision_id.encode("utf-8"),
        hit.expected_ordinal,
        hit.row_id,
    )


def _validate_runtime_compatibility(snapshot: object, profile: object) -> None:
    if type(profile) is not RealEG2Profile:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_RUNTIME_PROFILE_INVALID")
    compatibility = snapshot.compatibility.to_dict()
    expected_d01 = getattr(profile, "d01_fingerprint", _DEFAULT_D01_FINGERPRINT)
    expected_pairs = (
        (compatibility["video_space_id"], compatibility["semantic_space_id"]),
        (compatibility["representation_kind"], "VIDEO_WINDOW"),
        (compatibility["profile_fingerprint"], profile.profile_fingerprint),
        (compatibility["runtime_identity"], profile.profile_fingerprint),
        (compatibility["model_identity"], profile.model_identity),
        (compatibility["processor_identity"], profile.processor_identity),
        (compatibility["encoder_contract"], profile.encoder_contract_id),
        (compatibility["dimension"], profile.dimension),
        (compatibility["dtype"], profile.dtype),
        (profile.normalization, "l2"),
        (compatibility["d01_fingerprint"], expected_d01),
        (compatibility["normalization_tolerance"], profile.normalization_tolerance),
        (compatibility["window_construction"].get("id"), profile.window_construction_id),
        (compatibility["sampling_policy"].get("id"), profile.sampling_policy_id),
        (compatibility["sampling_policy"].get("version"), profile.sampling_policy_version),
        (compatibility["preprocessing"].get("id"), profile.preprocessing_id),
        (compatibility["stream_selection"].get("id"), profile.stream_selection_policy_id),
        (compatibility["source_time_policy"].get("id"), profile.source_time_policy_id),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_VIDEO_WINDOW_RUNTIME_INCOMPATIBLE")


def _require_within_library_deadline(lease: AuthorizedLibraryQuery) -> None:
    if time.monotonic() >= lease.monotonic_deadline:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_QUERY_DEADLINE_EXCEEDED")


def _check_aggregate_member_bounds(
    lease: AuthorizedLibraryQuery,
    bounds: PersonalLocalLibraryPreparationBounds,
) -> None:
    members = tuple(dict(item) for item in lease.members)
    total_artifacts = sum(sum(member["artifact_sizes"].values()) for member in members)
    total_rows = sum(member["persisted_window_count"] for member in members)
    total_vectors = sum(member["artifact_sizes"]["vectors.f32"] for member in members)
    checks = (
        len(members) > bounds.max_members,
        total_artifacts > bounds.max_total_artifact_bytes,
        total_rows > bounds.max_window_rows,
        total_rows > bounds.max_result_candidates,
        total_vectors > bounds.max_vector_bytes,
    )
    if any(checks):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_AGGREGATE_READ_BOUND_EXCEEDED")


def _read_verified_member_snapshot(
    member: object,
    read_bounds: PersonalLocalLibraryReadBounds,
) -> tuple[object, object]:
    item = member.to_dict()
    startup_raw = canonical_bytes(item["startup_config"])
    startup = PersonalLocalStartupConfig.from_canonical_bytes(
        startup_raw, expected_sha256=item["startup_sha256"],
    )
    attempt_root = _attempt_directory(startup, item["attempt_id"])
    paths = video_revision_paths(
        attempt_root, item["video_generation_id"], item["video_revision_id"],
    )
    completion_raw = canonical_bytes(item["completion_record"])
    observed, output = read_persistent_personal_local_video_snapshot(
        paths,
        generation_id=item["video_generation_id"],
        revision_id=item["video_revision_id"],
        completion_raw=completion_raw,
        expected_completion_sha256=item["completion_sha256"],
        expected_artifact_inventory_sha256=item["completion_record"]["artifact_inventory_sha256"],
        startup_raw=startup_raw,
        expected_startup_sha256=item["startup_sha256"],
        attempt_id=item["attempt_id"],
        expected_reservation_sha256=item["reservation_sha256"],
        aggregate_read_bounds=read_bounds,
    )
    provenance_pairs = (
        (output.source_identity, item["occurrence_id"]),
        (output.source_revision_id, item["source_revision_id"]),
        (output.source_sha256, item["source_sha256"]),
        (output.persisted_window_count, item["persisted_window_count"]),
    )
    if any(actual != expected for actual, expected in provenance_pairs):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_PROVENANCE_CHANGED")
    return observed, output


def _validate_library_lease_and_gate(
    lease: AuthorizedLibraryQuery,
) -> tuple[PersonalLocalLibrarySearchConstructionGate, dict[str, int]]:
    if type(lease) is not AuthorizedLibraryQuery:
        raise PersonalLocalLibrarySearchDenied("AUTHORIZED_LIBRARY_QUERY_REQUIRED")
    gate = lease.construction_gate
    if type(gate) is not PersonalLocalLibrarySearchConstructionGate:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_CONSTRUCTION_GATE_INVALID")
    gate_lease_pairs = (
        (gate.authorization_sha256, lease.authorization_sha256),
        (gate.snapshot_sha256, lease.snapshot_sha256),
        (gate.query_id, lease.query_id),
        (gate.query_implementation_sha256, lease.query_implementation_sha256),
        (gate.library_implementation_sha256, lease.library_implementation_sha256),
        (gate.monotonic_deadline, lease.monotonic_deadline),
    )
    if any(actual != expected for actual, expected in gate_lease_pairs):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_CONSTRUCTION_GATE_LEASE_MISMATCH")
    if (
        lease.query_implementation_sha256 != current_personal_local_library_search_implementation_sha256()
        or lease.library_implementation_sha256 != current_personal_local_library_implementation_sha256()
    ):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_IMPLEMENTATION_COMMITMENT_MISMATCH")
    authorization = gate._session.authorization.to_dict()
    resource_limits = {
        "rss_bytes": authorization["max_rss_bytes"],
        "mps_driver_bytes": authorization["max_mps_driver_bytes"],
        "temp_bytes": authorization["max_temp_bytes"],
    }
    return gate, resource_limits


def _is_valid_temporal_bounds(window: Mapping[str, object]) -> bool:
    num, den = window["timebase_num"], window["timebase_den"]
    checks = (
        window["stream_index"] >= 0,
        window["start_pts"] >= 0,
        window["end_pts_exclusive"] > window["start_pts"],
        num > 0,
        den > 0,
        math.gcd(num, den) == 1,
    )
    return all(checks)


def _is_valid_window_temporal_provenance(window: Mapping[str, object], source_sha256: str) -> bool:
    if window.get("source_sha256") != source_sha256:
        return False
    if any(type(window.get(name)) is not int for name in _TEMPORAL_INT_FIELDS):
        return False
    return _is_valid_temporal_bounds(window)


def _validate_member_window_provenance(member: object, record: object) -> Mapping[str, object]:
    if len(record.occurrence_bindings) != 1:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MEMBER_OCCURRENCE_CARDINALITY_INVALID")
    binding = record.occurrence_bindings[0]
    if binding.occurrence_id != member.occurrence_id or binding.source_revision_id != member.source_revision_id:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_WINDOW_PROVENANCE_INVALID")
    window = record.metadata
    if not _is_valid_window_temporal_provenance(window, member.source_sha256):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_WINDOW_TEMPORAL_PROVENANCE_INVALID")
    return window


def _validate_and_project_member_window(
    member: object,
    snapshot: object,
    record: object,
    vector: bytes,
    member_row: int,
    dim: int,
) -> tuple[np.ndarray, PersonalLocalLibrarySearchHit]:
    if record.vector_row_id != member_row or record.vector_row_id >= len(snapshot.vectors):
        raise PersonalLocalLibrarySearchDenied("LIBRARY_VECTOR_ROW_ID_INVALID")
    vector_values = np.frombuffer(vector, dtype="<f4")
    if vector_values.shape != (dim,) or not np.isfinite(vector_values).all():
        raise PersonalLocalLibrarySearchDenied("LIBRARY_PERSISTED_VECTOR_INVALID")
    window = _validate_member_window_provenance(member, record)
    hit = PersonalLocalLibrarySearchHit(
        rank=0,
        score=0.0,
        generation_id=member.video_generation_id,
        revision_id=member.video_revision_id,
        row_id=record.vector_row_id,
        expected_ordinal=record.expected_ordinal,
        window_fingerprint=str(window["window_fingerprint"]),
        occurrence_id=member.occurrence_id,
        source_revision_id=member.source_revision_id,
        source_sha256=member.source_sha256,
        stream_index=window["stream_index"],
        start_pts=window["start_pts"],
        end_pts_exclusive=window["end_pts_exclusive"],
        timebase_num=window["timebase_num"],
        timebase_den=window["timebase_den"],
        processor_receipt=record.processor_receipt,
        policy=dict(snapshot.policy),
    )
    return vector_values, hit


def _collect_member_window_rows(
    member: object,
    snapshot: object,
    matrix: np.ndarray,
    metadata: list[PersonalLocalLibrarySearchHit],
) -> None:
    member_row = 0
    for record, vector in zip(snapshot.records, snapshot.vectors, strict=True):
        vector_values, hit = _validate_and_project_member_window(
            member, snapshot, record, vector, member_row, matrix.shape[1],
        )
        matrix[len(metadata)] = vector_values
        metadata.append(hit)
        member_row += 1
    if member_row != member.persisted_window_count:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_WINDOW_ROW_COUNT_CHANGED")


def _build_verified_window_matrix(
    verified_snapshot: object,
    member_data: tuple[tuple[object, object], ...],
    max_result_candidates: int,
) -> tuple[np.ndarray, list[PersonalLocalLibrarySearchHit]]:
    total_rows = sum(member.persisted_window_count for member in verified_snapshot.members)
    matrix = np.empty(
        (total_rows, verified_snapshot.compatibility.to_dict()["dimension"]),
        dtype=np.dtype("<f4"),
    )
    metadata: list[PersonalLocalLibrarySearchHit] = []
    for member, (snapshot, _output) in zip(verified_snapshot.members, member_data, strict=True):
        _collect_member_window_rows(member, snapshot, matrix, metadata)
    if len(metadata) != total_rows:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_WINDOW_ROW_COUNT_CHANGED")
    if len(matrix) > max_result_candidates:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_RESULT_CANDIDATE_BOUND_EXCEEDED")
    return matrix, metadata


def _project_ranked_hits(
    ranked: list[tuple[float, PersonalLocalLibrarySearchHit]],
    top_k: int,
) -> tuple[PersonalLocalLibrarySearchHit, ...]:
    return tuple(
        PersonalLocalLibrarySearchHit(
            rank=rank,
            score=score,
            generation_id=hit.generation_id,
            revision_id=hit.revision_id,
            row_id=hit.row_id,
            expected_ordinal=hit.expected_ordinal,
            window_fingerprint=hit.window_fingerprint,
            occurrence_id=hit.occurrence_id,
            source_revision_id=hit.source_revision_id,
            source_sha256=hit.source_sha256,
            stream_index=hit.stream_index,
            start_pts=hit.start_pts,
            end_pts_exclusive=hit.end_pts_exclusive,
            timebase_num=hit.timebase_num,
            timebase_den=hit.timebase_den,
            processor_receipt=hit.processor_receipt,
            policy=hit.policy,
        )
        for rank, (score, hit) in enumerate(ranked[:top_k], 1)
    )


def _constructor_was_claimed(gate: PersonalLocalLibrarySearchConstructionGate) -> bool:
    ledger = gate._session._read_ledger()
    return any(
        entry["event"] == "CONSTRUCTOR_CLAIMED" and entry["payload"].get("debit_id") == gate.debit_id
        for entry in ledger
    )


def _record_failed_library_outcome(
    lease: AuthorizedLibraryQuery,
    gate: PersonalLocalLibrarySearchConstructionGate,
    query_attempts: int | None,
    query_successes: int | None,
) -> None:
    try:
        claimed = _constructor_was_claimed(gate)
        lease.record_outcome(
            "FAILED_AFTER_CONSTRUCTOR" if claimed else "FAILED_BEFORE_CONSTRUCTOR",
            constructor_entries=1 if claimed else 0,
            query_encoding_attempts=query_attempts if claimed else 0,
            query_encoding_successes=query_successes if claimed else 0,
        )
    except Exception:
        pass


def _validate_supplied_loader_commitments(
    request: Mapping[str, object],
    identity: object,
    expected_profiles: tuple[str, ...],
) -> None:
    supplied_profiles = request.get("expected_profile_fingerprints")
    if supplied_profiles is not None and tuple(supplied_profiles) != expected_profiles:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_RUNTIME_PROFILE_COMMITMENT_MISMATCH")
    supplied_inventory = request.get("artifact_inventory_sha256")
    if supplied_inventory is not None and supplied_inventory != identity.model_inventory_sha256:
        raise PersonalLocalLibrarySearchDenied("LIBRARY_MODEL_INVENTORY_COMMITMENT_MISMATCH")
    supplied_representation = request.get("representation_version")
    if supplied_representation is not None and supplied_representation != "direct-modality-v2":
        raise PersonalLocalLibrarySearchDenied("LIBRARY_RUNTIME_REPRESENTATION_MISMATCH")


def _is_within_resource_limit(observed: object, limit: int) -> bool:
    if observed is None:
        return True
    return type(observed) is int and 0 <= observed <= limit


def _build_library_search_result(
    lease: AuthorizedLibraryQuery,
    verified_snapshot: object,
    ranked: list[tuple[float, PersonalLocalLibrarySearchHit]],
) -> PersonalLocalLibrarySearchResult:
    return PersonalLocalLibrarySearchResult(
        query_id=lease.query_id,
        snapshot_sha256=lease.snapshot_sha256,
        query_sha256=hashlib.sha256(lease.query.encode("utf-8")).hexdigest(),
        compatibility_sha256=verified_snapshot.compatibility.sha256,
        hits=_project_ranked_hits(ranked, lease.top_k),
    )


class PersonalLocalLibrarySearchExecutor:
    """M2 lease executor; runtime construction is delegated to the shared loader once."""

    def __init__(
        self,
        *,
        state_root: str | Path,
        loader_request: Mapping[str, object],
        runtime_loader=load_controlled_local_eg2_runtime,
        resource_sampler=None,
        process_resource_sampler=None,
    ):
        self._state_root = Path(state_root)
        self._loader_request = dict(loader_request)
        self._runtime_loader = runtime_loader
        self._resource_sampler = resource_sampler
        self._process_resource_sampler = process_resource_sampler or _sample_process_resources

    def _ensure_verified_model_bundle(self, request: dict[str, object]) -> None:
        if self._runtime_loader is not load_controlled_local_eg2_runtime:
            return
        if "verified_model_bundle" in request:
            return
        from .eg2_model_loader import verify_eg2_model_bundle

        request["verified_model_bundle"] = verify_eg2_model_bundle(
            request["model_root"],
            _allow_unpinned_digests_for_test=bool(request.get("_offline_override_for_test")),
        )

    def _controlled_library_loader_request(
        self,
        gate: PersonalLocalLibrarySearchConstructionGate,
    ) -> dict[str, object]:
        from .eg2_model_loader import _build_direct_modality_eg2_profiles
        from .local_semantic import DirectModalityEG2Identity

        request = dict(self._loader_request)
        identity = request.get("direct_modality_identity")
        if type(identity) is not DirectModalityEG2Identity:
            raise PersonalLocalLibrarySearchDenied("LIBRARY_DIRECT_MODALITY_IDENTITY_REQUIRED")
        profiles = _build_direct_modality_eg2_profiles(identity)
        expected_profiles = tuple(profile.profile_fingerprint for profile in profiles)
        _validate_supplied_loader_commitments(request, identity, expected_profiles)
        self._ensure_verified_model_bundle(request)
        request.update({
            "artifact_inventory_sha256": identity.model_inventory_sha256,
            "expected_profile_fingerprints": expected_profiles,
            "model_entry_observations_out": [],
            "personal_local_library_search_gate": gate,
            "processor_observations_out": [],
            "representation_version": "direct-modality-v2",
        })
        return request

    def _read_all(self, lease: AuthorizedLibraryQuery):
        _require_within_library_deadline(lease)
        bounds = _member_preparation_bounds(lease)
        _check_aggregate_member_bounds(lease, bounds)
        snapshot = read_library_snapshot(
            state_root=self._state_root,
            expected_snapshot_sha256=lease.snapshot_sha256,
            preparation_bounds=bounds,
        )
        if tuple(member.to_dict() for member in snapshot.members) != tuple(dict(item) for item in lease.members):
            raise PersonalLocalLibrarySearchDenied("LIBRARY_SNAPSHOT_MEMBERSHIP_CHANGED")
        read_bounds = _read_bounds(lease)
        snapshots: list[tuple[object, object]] = []
        for member in snapshot.members:
            _require_within_library_deadline(lease)
            snapshots.append(_read_verified_member_snapshot(member, read_bounds))
        return snapshot, tuple(snapshots)

    def _check_resource_boundary(
        self,
        boundary: str,
        lease: AuthorizedLibraryQuery,
        temp_root: Path,
        resource_limits: Mapping[str, int],
    ) -> None:
        _require_within_library_deadline(lease)
        sampler = self._process_resource_sampler if boundary == "before_constructor" else self._resource_sampler
        if sampler is None:
            from .eg2_model_loader import sample_local_mps_resources
            sampler = sample_local_mps_resources
        sample = sampler(time.monotonic(), temp_root)
        values: dict[str, object] = {
            "rss_bytes": getattr(sample, "peak_rss_bytes", None),
            "temp_bytes": getattr(sample, "temp_bytes", None),
        }
        # Before the shared loader runs, enforce only process-local limits.
        # The loader owns controlled MPS initialization and initial MPS
        # telemetry; None remains unavailable rather than becoming zero.
        if boundary != "before_constructor":
            values["mps_driver_bytes"] = getattr(sample, "mps_driver_bytes", None)
        for name, observed in values.items():
            if not _is_within_resource_limit(observed, resource_limits[name]):
                raise PersonalLocalLibrarySearchDenied("LIBRARY_RESOURCE_LIMIT_EXCEEDED")

    def _prepare_loader_before_constructor(
        self,
        verified_snapshot: object,
        gate: PersonalLocalLibrarySearchConstructionGate,
    ) -> None:
        if verified_snapshot.compatibility.sha256 != gate.compatibility_sha256:
            raise PersonalLocalLibrarySearchDenied("LIBRARY_COMPATIBILITY_BINDING_CHANGED")
        if any(name in self._loader_request for name in _FORBIDDEN_CROSSOVER_KEYS):
            raise PersonalLocalLibrarySearchDenied("LIBRARY_RUNTIME_AUTHORITY_CROSSOVER")
        from .eg2_model_loader import _build_direct_modality_eg2_profiles
        identity = self._loader_request.get("direct_modality_identity")
        profiles = _build_direct_modality_eg2_profiles(identity)
        _validate_runtime_compatibility(verified_snapshot, profiles[1])

    def execute(self, lease: AuthorizedLibraryQuery) -> PersonalLocalLibrarySearchResult:
        with tempfile.TemporaryDirectory(prefix="vip-library-query-") as temp_root:
            return self._execute(lease, Path(temp_root))

    def _execute(self, lease: AuthorizedLibraryQuery, temp_root: Path) -> PersonalLocalLibrarySearchResult:
        gate, resource_limits = _validate_library_lease_and_gate(lease)
        constructor_entries = 0
        query_attempts: int | None = 0
        query_successes: int | None = 0
        completed = False
        try:
            verified_snapshot, member_data = self._read_all(lease)
            self._prepare_loader_before_constructor(verified_snapshot, gate)
            self._check_resource_boundary("before_constructor", lease, temp_root, resource_limits)
            _point_runtime, video_runtime = self._runtime_loader(**self._controlled_library_loader_request(gate))
            constructor_entries = 1
            self._check_resource_boundary("after_constructor", lease, temp_root, resource_limits)
            _validate_runtime_compatibility(verified_snapshot, video_runtime.profile)
            query_attempts = 1
            self._check_resource_boundary("before_query_encoding", lease, temp_root, resource_limits)
            query_vectors = video_runtime.embed_texts((lease.query,))
            query_successes = 1
            self._check_resource_boundary("after_query_encoding", lease, temp_root, resource_limits)
            _require_within_library_deadline(lease)
            matrix, metadata = _build_verified_window_matrix(
                verified_snapshot, member_data, lease.read_bounds["max_result_candidates"],
            )
            self._read_all(lease)  # whole membership and artifacts revalidated before scoring
            self._check_resource_boundary("before_scoring", lease, temp_root, resource_limits)
            scores = score_video_window_vectors(query_vectors[0], matrix, video_runtime.profile)
            ranked = sorted(
                ((float(score), metadata[ordinal]) for score, ordinal in scores),
                key=lambda item: _tie_key(item[0], item[1]),
            )
            self._read_all(lease)  # whole membership and artifacts revalidated before result publication
            self._check_resource_boundary("before_result_publication", lease, temp_root, resource_limits)
            _require_within_library_deadline(lease)
            result = _build_library_search_result(lease, verified_snapshot, ranked)
            lease.record_outcome(
                "COMPLETED",
                constructor_entries=constructor_entries,
                query_encoding_attempts=query_attempts,
                query_encoding_successes=query_successes,
            )
            completed = True
            return result
        finally:
            if not completed:
                _record_failed_library_outcome(lease, gate, query_attempts, query_successes)
