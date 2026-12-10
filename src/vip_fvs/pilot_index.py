"""First-index bootstrap and pilot-only admission over shared VIDEO_WINDOW persistence."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import threading
import time
from pathlib import Path
from typing import Mapping, Sequence

from persistent_local_index.video_persistence import (
    VideoBuildSpec, VideoIdentity, VideoRevisionPaths, build_video_identity,
    open_video_revision, append_video_window, begin_video_finalization,
    resume_video_finalization, publish_pilot_video_admission,
    PilotAdmissionTrustExpectation, read_pilot_video_revision,
    AdmittedVideoRevisionSnapshot, video_revision_paths,
)

from .pilot_authority import PilotBuildAuthority, PilotRetrievalAuthority
from .pilot_runtime import ModelFreeRuntimeFactory, issue_model_free_runtime_factory


class PilotIndexError(ValueError):
    """Invalid build scope, incomplete coverage, or failed pilot authentication."""


@dataclass(frozen=True)
class PilotWindowInput:
    window: object
    processor_receipt: object
    occurrences: tuple[Mapping[str, object], ...]
    vector: object


@dataclass(frozen=True)
class PilotIndexBuild:
    identity: VideoIdentity
    paths: VideoRevisionPaths
    seal: Mapping[str, object]
    admission_receipt: Mapping[str, object]
    admission_receipt_sha256: str


class AuthenticatedPilotIndexSnapshot:
    """Reader-issued handle kept distinct from ordinary admitted snapshots."""
    __slots__ = ("snapshot", "build_authority_sha256", "retrieval_authority_sha256",
                 "admission_receipt_sha256", "_run_state")
    _SEAL = object()

    def __init__(self, snapshot, build_sha, retrieval_sha, admission_sha, run_state, *, _seal=None):
        if _seal is not self._SEAL:
            raise TypeError("AuthenticatedPilotIndexSnapshot is reader-issued")
        self.snapshot = snapshot
        self.build_authority_sha256 = build_sha
        self.retrieval_authority_sha256 = retrieval_sha
        self.admission_receipt_sha256 = admission_sha
        self._run_state = run_state


@dataclass
class _PilotIndexRunState:
    limits: tuple[int, int, int, int]
    started: float
    queries: int
    lock: threading.Lock


_RUN_STATES: dict[str, _PilotIndexRunState] = {}
_RUN_STATES_LOCK = threading.Lock()


@dataclass(frozen=True)
class PilotIndexRetrievalResult:
    authority_sha256: str
    query_sha256: str
    generation_id: str
    revision_id: str
    evidence_class: str
    evidence_scope: str
    qualifying: bool
    hits: tuple[object, ...]


class VerifiedIndexPreconstruction:
    """Opaque preconstruction proof for the model-free index runtime only."""
    __slots__ = ("build_authority_sha256", "snapshot_sha256", "query_sha256", "_seal")
    _SEAL = object()

    def __init__(self, build_sha, snapshot_sha, query_sha, *, _seal=None):
        if _seal is not self._SEAL:
            raise TypeError("VerifiedIndexPreconstruction is verifier-issued")
        object.__setattr__(self, "build_authority_sha256", build_sha)
        object.__setattr__(self, "snapshot_sha256", snapshot_sha)
        object.__setattr__(self, "query_sha256", query_sha)
        object.__setattr__(self, "_seal", self._SEAL)

    def __setattr__(self, _name, _value):
        raise AttributeError("VerifiedIndexPreconstruction is immutable")


@dataclass(frozen=True)
class PilotIndexRuntime:
    point_runtime: object
    video_runtime: object
    authority_sha256: str


def _snapshot_sha256(snapshot: AdmittedVideoRevisionSnapshot) -> str:
    def plain(value):
        if isinstance(value, Mapping):
            return {key: plain(item) for key, item in value.items()}
        if type(value) in (list, tuple):
            return [plain(item) for item in value]
        return value
    projection = {
        "generation_id": snapshot.generation_id,
        "revision_id": snapshot.revision_id,
        "video_space_id": snapshot.video_space_id,
        "runtime_identity": snapshot.runtime_identity,
        "records": [plain(record.metadata) for record in snapshot.records],
        "vectors_sha256": [hashlib.sha256(vector).hexdigest() for vector in snapshot.vectors],
    }
    raw = json.dumps(projection, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                     allow_nan=False).encode("ascii")
    return hashlib.sha256(raw).hexdigest()


def verify_index_preconstruction(
    build_authority: PilotBuildAuthority,
    authenticated: AuthenticatedPilotIndexSnapshot,
    query: str,
) -> VerifiedIndexPreconstruction:
    if (type(build_authority) is not PilotBuildAuthority
            or type(authenticated) is not AuthenticatedPilotIndexSnapshot
            or authenticated.build_authority_sha256 != build_authority.digest):
        raise PilotIndexError("PILOT_PRECONSTRUCTION_AUTHORITY_MISMATCH")
    if type(query) is not str or not query:
        raise PilotIndexError("PILOT_PRECONSTRUCTION_QUERY_INVALID")
    query_sha = hashlib.sha256(query.encode("utf-8")).hexdigest()
    if query_sha != build_authority.payload["queries"].get("query_sha256"):
        raise PilotIndexError("PILOT_PRECONSTRUCTION_QUERY_SCOPE_MISMATCH")
    snapshot = authenticated.snapshot
    planned = build_authority.payload["planned_index"]
    expected = planned.get("window_fingerprints")
    actual = tuple(record.metadata.get("window_fingerprint") for record in snapshot.records)
    if (type(query) is not str or not query or not snapshot.records
            or type(expected) not in (list, tuple) or actual != tuple(expected)):
        raise PilotIndexError("PILOT_PRECONSTRUCTION_COVERAGE_MISMATCH")
    snapshot_sha = _snapshot_sha256(snapshot)
    return VerifiedIndexPreconstruction(build_authority.digest, snapshot_sha, query_sha,
                                        _seal=VerifiedIndexPreconstruction._SEAL)


def load_model_free_index_runtime(
    build_authority: PilotBuildAuthority,
    authenticated: AuthenticatedPilotIndexSnapshot,
    preconstruction: VerifiedIndexPreconstruction,
    query: str,
    profiles: tuple[object, object],
) -> PilotIndexRuntime:
    """Construct only deterministic wrappers after authority/snapshot verification."""
    if (type(build_authority) is not PilotBuildAuthority
            or type(authenticated) is not AuthenticatedPilotIndexSnapshot
            or type(preconstruction) is not VerifiedIndexPreconstruction
            or preconstruction.build_authority_sha256 != build_authority.digest
            or authenticated.build_authority_sha256 != build_authority.digest
            or preconstruction.snapshot_sha256 != _snapshot_sha256(authenticated.snapshot)
            or preconstruction.query_sha256 != hashlib.sha256(query.encode("utf-8")).hexdigest()):
        raise PilotIndexError("PILOT_PRECONSTRUCTION_RESULT_INVALID")
    factory = issue_model_free_runtime_factory(profiles)
    point, video = factory(profiles=profiles)
    return PilotIndexRuntime(point, video, build_authority.digest)


def _identity_projection(identity: VideoIdentity) -> dict[str, object]:
    return {
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "space_id": identity.video_space_id,
        "policy_id": identity.video_policy_id,
        "declared_inventory_sha256": identity.declared_inventory_sha256,
        "expected_coverage_sha256": identity.expected_coverage_sha256,
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
    }


def _planned_identity_projection(identity: VideoIdentity) -> dict[str, object]:
    projection = _identity_projection(identity)
    projection.pop("immutable_manifest_sha256")
    return projection


def build_pilot_index(
    authority: PilotBuildAuthority,
    spec: VideoBuildSpec,
    windows: Sequence[PilotWindowInput],
    index_root: str | Path,
) -> PilotIndexBuild:
    """Build and seal a complete isolated index using only authority-bound fixtures."""
    if type(authority) is not PilotBuildAuthority:
        raise PilotIndexError("PILOT_BUILD_AUTHORITY_REQUIRED")
    if type(windows) not in (tuple, list) or not windows:
        raise PilotIndexError("PILOT_EXPECTED_WINDOWS_REQUIRED")
    payload = authority.payload
    identity = build_video_identity(spec)
    planned = payload["planned_index"]
    if planned.get("identity") != _planned_identity_projection(identity):
        raise PilotIndexError("PILOT_BUILD_INDEX_IDENTITY_MISMATCH")
    authorized_assets = payload["corpus"].get("assets")
    actual_asset_map: dict[tuple[str, str], str] = {}
    for item in identity.declared_inventory:
        key = (item["source_sha256"], item["source_revision_id"])
        if key in actual_asset_map and actual_asset_map[key] != item["authorization_ref"]:
            raise PilotIndexError("PILOT_BUILD_ASSET_AUTHORIZATION_AMBIGUOUS")
        actual_asset_map[key] = item["authorization_ref"]
    actual_assets = sorted((source, revision, authorization_ref)
                           for (source, revision), authorization_ref in actual_asset_map.items())
    if (type(authorized_assets) not in (list, tuple)
            or sorted((item["source_sha256"], item["source_revision_id"], item["authorization_ref"])
                      for item in authorized_assets) != actual_assets):
        raise PilotIndexError("PILOT_BUILD_SOURCE_SCOPE_MISMATCH")
    if payload["corpus"].get("declared_inventory_sha256") != identity.declared_inventory_sha256:
        raise PilotIndexError("PILOT_BUILD_INVENTORY_COMMITMENT_MISMATCH")
    if payload["representation"].get("profile_fingerprint") != identity.runtime_identity:
        raise PilotIndexError("PILOT_BUILD_REPRESENTATION_MISMATCH")
    if (payload["sampling"].get("window_construction_id") != spec.policy["window_construction_id"]
            or payload["sampling"].get("sampling_policy_id") != spec.policy["sampling_policy_id"]
            or payload["sampling"].get("sampling_policy_version") != spec.policy["sampling_policy_version"]):
        raise PilotIndexError("PILOT_BUILD_SAMPLING_POLICY_MISMATCH")
    expected_windows = tuple(item["window_fingerprint"] for item in identity.expected_coverage)
    actual_windows = tuple(getattr(item.window, "window_fingerprint", None) for item in windows)
    if actual_windows != expected_windows:
        # OrderedVideoWindow exposes the fingerprint through its canonical helper.
        from .eg2_runtime import ordered_video_window_fingerprint
        actual_windows = tuple(ordered_video_window_fingerprint(item.window) for item in windows)
    if actual_windows != expected_windows or len(windows) > payload["limits"]["max_windows"]:
        raise PilotIndexError("PILOT_BUILD_WINDOW_COVERAGE_MISMATCH")
    if spec.qualification_mode != "SYNTHETIC":
        raise PilotIndexError("PILOT_BUILD_MODEL_FREE_ONLY")
    if len(actual_asset_map) > payload["limits"]["max_assets"]:
        raise PilotIndexError("PILOT_BUILD_ASSET_LIMIT_EXCEEDED")
    paths = video_revision_paths(Path(index_root), identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        for item in windows:
            append_video_window(store, item.window, item.processor_receipt, item.occurrences, item.vector)
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    receipt, receipt_digest = publish_pilot_video_admission(
        paths, seal, build_authority_sha256=authority.digest,
        trusted_authorization_ref=f"pilot-build:{authority.authority_id}",
    )
    return PilotIndexBuild(identity, paths, seal, receipt, receipt_digest)


def authenticate_pilot_index(
    build: PilotIndexBuild,
    authority: PilotRetrievalAuthority,
) -> AuthenticatedPilotIndexSnapshot:
    """Authenticate exact pilot receipt/artifacts against post-build authority."""
    if type(authority) is not PilotRetrievalAuthority:
        raise PilotIndexError("PILOT_RETRIEVAL_AUTHORITY_REQUIRED")
    payload = authority.payload
    if (payload["build_authority_sha256"] != authority.build_authority_sha256
            or payload["pilot_admission_receipt_sha256"] != build.admission_receipt_sha256
            or payload["sealed_index"] != _identity_projection(build.identity)
            or payload["artifact_inventory"] != build.admission_receipt["artifact_inventory"]):
        raise PilotIndexError("PILOT_RETRIEVAL_BUILD_BINDING_MISMATCH")
    expectation = PilotAdmissionTrustExpectation(
        build.identity.video_generation_id, build.identity.video_revision_id,
        build.admission_receipt_sha256, authority.build_authority_sha256,
    )
    try:
        snapshot = read_pilot_video_revision(build.paths, expectation)
    except ValueError as exc:
        raise PilotIndexError(str(exc)) from exc
    limits = payload["limits"]
    limits_key = tuple(limits[key] for key in ("max_assets", "max_windows", "max_queries", "max_runtime_seconds"))
    with _RUN_STATES_LOCK:
        state = _RUN_STATES.get(authority.digest)
        if state is None:
            state = _PilotIndexRunState(limits_key, time.monotonic(), 0, threading.Lock())
            _RUN_STATES[authority.digest] = state
        elif state.limits != limits_key:
            raise PilotIndexError("PILOT_RETRIEVAL_LIMITS_CHANGED")
    return AuthenticatedPilotIndexSnapshot(
        snapshot, authority.build_authority_sha256, authority.digest,
        build.admission_receipt_sha256, state, _seal=AuthenticatedPilotIndexSnapshot._SEAL,
    )


def retrieve_pilot_index(
    authenticated: AuthenticatedPilotIndexSnapshot,
    runtime: object,
    query: str,
    authority: PilotRetrievalAuthority,
    *, top_k: int = 10,
) -> PilotIndexRetrievalResult:
    """Use model-free text encoding and the shared VIDEO_WINDOW ranker."""
    if type(authenticated) is not AuthenticatedPilotIndexSnapshot:
        raise PilotIndexError("PILOT_AUTHENTICATED_SNAPSHOT_REQUIRED")
    if type(authority) is not PilotRetrievalAuthority:
        raise PilotIndexError("PILOT_RETRIEVAL_AUTHORITY_REQUIRED")
    payload = authority.payload
    if (authenticated.retrieval_authority_sha256 != authority.digest
            or authenticated.build_authority_sha256 != authority.build_authority_sha256
            or authenticated.admission_receipt_sha256 != payload["pilot_admission_receipt_sha256"]):
        raise PilotIndexError("PILOT_RETRIEVAL_AUTHORITY_SNAPSHOT_MISMATCH")
    if type(query) is not str or hashlib.sha256(query.encode("utf-8")).hexdigest() != payload["queries"].get("query_sha256"):
        raise PilotIndexError("PILOT_RETRIEVAL_QUERY_SCOPE_MISMATCH")
    if getattr(runtime, "authority_sha256", None) != authenticated.build_authority_sha256:
        raise PilotIndexError("PILOT_MODEL_FREE_RUNTIME_AUTHORITY_MISMATCH")
    if top_k < 1 or top_k > 100:
        raise PilotIndexError("PILOT_RETRIEVAL_TOP_K_INVALID")
    state = authenticated._run_state
    with state.lock:
        if state.limits[2] >= 0 and state.queries >= state.limits[2]:
            raise PilotIndexError("PILOT_QUERY_LIMIT_EXCEEDED")
        if time.monotonic() - state.started >= state.limits[3]:
            raise PilotIndexError("PILOT_RUNTIME_LIMIT_EXCEEDED")
        state.queries += 1
    try:
        profile = runtime.video_runtime.profile
        if profile.profile_fingerprint != payload["representation"].get("profile_fingerprint"):
            raise PilotIndexError("PILOT_RETRIEVAL_PROFILE_MISMATCH")
        vector = runtime.video_runtime.embed_texts((query,))[0]
        from .video_retrieval import _require_compatible_snapshot, _score_video_window_snapshot
        snapshot = authenticated.snapshot
        _require_compatible_snapshot(snapshot, snapshot.generation_id, snapshot.revision_id, runtime.video_runtime)
        hits = _score_video_window_snapshot(snapshot, vector, profile, top_k)
        return PilotIndexRetrievalResult(
            authority.digest, hashlib.sha256(query.encode("utf-8")).hexdigest(),
            snapshot.generation_id, snapshot.revision_id,
            evidence_class="MEASURED", evidence_scope="MODEL_FREE_SYNTHETIC_FIXTURE",
            qualifying=False, hits=hits,
        )
    except BaseException:
        # Reservations are nonrefundable, matching the signed query ceiling.
        raise
