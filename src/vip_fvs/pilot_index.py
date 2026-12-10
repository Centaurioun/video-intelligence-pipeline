"""First-index bootstrap and pilot-only admission over shared VIDEO_WINDOW persistence."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Callable, Mapping, Sequence

from persistent_local_index.video_persistence import (
    VideoBuildSpec, VideoIdentity, VideoRevisionPaths, build_video_identity,
    open_video_revision, append_video_window, begin_video_finalization,
    resume_video_finalization, publish_pilot_video_admission,
    PilotAdmissionTrustExpectation, read_pilot_video_revision,
    AdmittedVideoRevisionSnapshot, video_revision_paths,
)

from .pilot_authority import PilotBuildAuthority, PilotBudgetSnapshot, PilotRetrievalAuthority, PilotRunBudget
from .pilot_runtime import VerifiedEG2TechnicalIdentity, issue_model_free_runtime_factory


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
    run_budget: PilotRunBudget
    budget: PilotBudgetSnapshot


class AuthenticatedPilotIndexSnapshot:
    """Reader-issued handle kept distinct from ordinary admitted snapshots."""
    __slots__ = ("snapshot", "build_authority_sha256", "retrieval_authority_sha256",
                 "admission_receipt_sha256", "snapshot_sha256", "run_budget",
                 "_build_authority", "_retrieval_authority", "_seal")
    _SEAL = object()

    def __init__(self, snapshot, build_authority, retrieval_authority, admission_sha, *, _seal=None):
        if _seal is not self._SEAL:
            raise TypeError("AuthenticatedPilotIndexSnapshot is reader-issued")
        object.__setattr__(self, "snapshot", snapshot)
        object.__setattr__(self, "build_authority_sha256", build_authority.digest)
        object.__setattr__(self, "retrieval_authority_sha256", retrieval_authority.digest)
        object.__setattr__(self, "admission_receipt_sha256", admission_sha)
        object.__setattr__(self, "snapshot_sha256", _snapshot_sha256(snapshot))
        object.__setattr__(self, "run_budget", build_authority.run_budget)
        object.__setattr__(self, "_build_authority", build_authority)
        object.__setattr__(self, "_retrieval_authority", retrieval_authority)
        object.__setattr__(self, "_seal", self._SEAL)

    def __setattr__(self, _name, _value):
        raise AttributeError("AuthenticatedPilotIndexSnapshot is immutable")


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
    budget: PilotBudgetSnapshot


class VerifiedIndexPreconstruction:
    """Opaque preconstruction proof for the model-free index runtime only."""
    __slots__ = ("build_authority_sha256", "snapshot_sha256", "query_sha256",
                 "technical_identity_sha256", "_seal")
    _SEAL = object()

    def __init__(self, build_sha, snapshot_sha, query_sha, technical_identity_sha256=None, *, _seal=None):
        if _seal is not self._SEAL:
            raise TypeError("VerifiedIndexPreconstruction is verifier-issued")
        object.__setattr__(self, "build_authority_sha256", build_sha)
        object.__setattr__(self, "snapshot_sha256", snapshot_sha)
        object.__setattr__(self, "query_sha256", query_sha)
        object.__setattr__(self, "technical_identity_sha256", technical_identity_sha256)
        object.__setattr__(self, "_seal", self._SEAL)

    def __setattr__(self, _name, _value):
        raise AttributeError("VerifiedIndexPreconstruction is immutable")


class PilotIndexRuntime:
    __slots__ = ("point_runtime", "video_runtime", "build_authority_sha256",
                 "retrieval_authority_sha256", "snapshot_sha256", "technical_identity_sha256",
                 "run_budget", "_seal")
    _SEAL = object()

    def __init__(self, point_runtime, video_runtime, authenticated=None, *, build_authority=None,
                 technical_identity_sha256=None, _seal=None):
        if _seal is not self._SEAL:
            raise TypeError("PilotIndexRuntime is factory-issued")
        object.__setattr__(self, "point_runtime", point_runtime)
        object.__setattr__(self, "video_runtime", video_runtime)
        if authenticated is None:
            if type(build_authority) is not PilotBuildAuthority:
                raise TypeError("pre-build PilotIndexRuntime requires verified BUILD authority")
            object.__setattr__(self, "build_authority_sha256", build_authority.digest)
            object.__setattr__(self, "retrieval_authority_sha256", None)
            object.__setattr__(self, "snapshot_sha256", None)
            object.__setattr__(self, "run_budget", build_authority.run_budget)
        else:
            object.__setattr__(self, "build_authority_sha256", authenticated.build_authority_sha256)
            object.__setattr__(self, "retrieval_authority_sha256", authenticated.retrieval_authority_sha256)
            object.__setattr__(self, "snapshot_sha256", authenticated.snapshot_sha256)
            object.__setattr__(self, "run_budget", authenticated.run_budget)
        object.__setattr__(self, "technical_identity_sha256", technical_identity_sha256)
        object.__setattr__(self, "_seal", self._SEAL)

    def __setattr__(self, _name, _value):
        raise AttributeError("PilotIndexRuntime is immutable")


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


def _revalidate(authority, revalidator: Callable[[object], object], expected_type):
    budget = getattr(authority, "run_budget", None)
    if type(budget) is not PilotRunBudget or not callable(revalidator):
        raise PilotIndexError("PILOT_AUTHORITY_REVALIDATOR_REQUIRED")
    try:
        current = revalidator(authority)
    except Exception as exc:
        budget.terminate("AUTHORITY_REVALIDATION_FAILED")
        raise PilotIndexError("PILOT_AUTHORITY_NO_LONGER_VALID") from exc
    if (type(current) is not expected_type or current.digest != authority.digest
            or current.authority_id != authority.authority_id
            or current.run_budget is not budget):
        budget.terminate("AUTHORITY_CHANGED")
        raise PilotIndexError("PILOT_AUTHORITY_CHANGED")
    budget.check_runtime("authority-revalidation")
    return current


def verify_index_preconstruction(
    build_authority: PilotBuildAuthority,
    authenticated: AuthenticatedPilotIndexSnapshot,
    query: str,
    *, authority_revalidator: Callable[[object], object],
) -> VerifiedIndexPreconstruction:
    _revalidate(build_authority, authority_revalidator, PilotBuildAuthority)
    _revalidate(authenticated._retrieval_authority, authority_revalidator, PilotRetrievalAuthority)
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
    if _snapshot_sha256(snapshot) != authenticated.snapshot_sha256:
        raise PilotIndexError("PILOT_AUTHENTICATED_SNAPSHOT_CHANGED")
    planned = build_authority.payload["planned_index"]
    expected = planned.get("window_fingerprints")
    actual = tuple(record.metadata.get("window_fingerprint") for record in snapshot.records)
    if (type(query) is not str or not query or not snapshot.records
            or type(expected) not in (list, tuple) or actual != tuple(expected)):
        raise PilotIndexError("PILOT_PRECONSTRUCTION_COVERAGE_MISMATCH")
    snapshot_sha = _snapshot_sha256(snapshot)
    _revalidate(build_authority, authority_revalidator, PilotBuildAuthority)
    _revalidate(authenticated._retrieval_authority, authority_revalidator, PilotRetrievalAuthority)
    return VerifiedIndexPreconstruction(build_authority.digest, snapshot_sha, query_sha,
                                        build_authority.payload["representation"]["technical_identity_sha256"],
                                        _seal=VerifiedIndexPreconstruction._SEAL)


def load_model_free_index_runtime(
    build_authority: PilotBuildAuthority,
    authenticated: AuthenticatedPilotIndexSnapshot,
    preconstruction: VerifiedIndexPreconstruction,
    query: str,
    profiles: tuple[object, object],
    *, authority_revalidator: Callable[[object], object],
) -> PilotIndexRuntime:
    """Construct only deterministic wrappers after authority/snapshot verification."""
    _revalidate(build_authority, authority_revalidator, PilotBuildAuthority)
    _revalidate(authenticated._retrieval_authority, authority_revalidator, PilotRetrievalAuthority)
    authenticated.run_budget.check_runtime("before-runtime-construction")
    if (type(build_authority) is not PilotBuildAuthority
            or type(authenticated) is not AuthenticatedPilotIndexSnapshot
            or type(preconstruction) is not VerifiedIndexPreconstruction
            or preconstruction.build_authority_sha256 != build_authority.digest
            or preconstruction.technical_identity_sha256 != build_authority.payload["representation"]["technical_identity_sha256"]
            or authenticated.build_authority_sha256 != build_authority.digest
            or preconstruction.snapshot_sha256 != _snapshot_sha256(authenticated.snapshot)
            or preconstruction.query_sha256 != hashlib.sha256(query.encode("utf-8")).hexdigest()
            or authenticated.snapshot_sha256 != _snapshot_sha256(authenticated.snapshot)):
        raise PilotIndexError("PILOT_PRECONSTRUCTION_RESULT_INVALID")
    point, video = _construct_model_free_wrappers(build_authority, profiles,
        build_authority.payload["representation"]["technical_identity_sha256"])
    _revalidate(build_authority, authority_revalidator, PilotBuildAuthority)
    _revalidate(authenticated._retrieval_authority, authority_revalidator, PilotRetrievalAuthority)
    authenticated.run_budget.check_runtime("after-runtime-construction")
    return PilotIndexRuntime(point, video, authenticated,
        technical_identity_sha256=build_authority.payload["representation"]["technical_identity_sha256"],
        _seal=PilotIndexRuntime._SEAL)


def _construct_model_free_wrappers(build_authority, profiles, technical_identity_sha256):
    if type(build_authority) is not PilotBuildAuthority:
        raise PilotIndexError("PILOT_BUILD_AUTHORITY_REQUIRED")
    pair = tuple(getattr(profile, "profile_fingerprint", None) for profile in profiles)
    if (len(pair) != 2 or pair[1] != build_authority.payload["representation"].get("profile_fingerprint")
            or technical_identity_sha256 != build_authority.payload["representation"].get("technical_identity_sha256")):
        raise PilotIndexError("PILOT_TECHNICAL_IDENTITY_AUTHORITY_MISMATCH")
    factory = issue_model_free_runtime_factory(profiles)
    point, video = factory(profiles=profiles)
    return point, video


def prepare_model_free_build_runtime(
    build_authority: PilotBuildAuthority,
    technical_identity: VerifiedEG2TechnicalIdentity,
    *, authority_revalidator: Callable[[object], object],
) -> PilotIndexRuntime:
    """Construct the one deterministic runtime session before the first index exists."""
    _revalidate(build_authority, authority_revalidator, PilotBuildAuthority)
    if (type(technical_identity) is not VerifiedEG2TechnicalIdentity
            or technical_identity.dimension != 768
            or technical_identity.sha256 != build_authority.payload["representation"].get("technical_identity_sha256")
            or technical_identity.video_profile_fingerprint != build_authority.payload["representation"].get("profile_fingerprint")):
        raise PilotIndexError("PILOT_TECHNICAL_IDENTITY_AUTHORITY_MISMATCH")
    build_authority.run_budget.check_runtime("before-build-runtime-construction")
    point, video = _construct_model_free_wrappers(
        build_authority, technical_identity.profiles, technical_identity.sha256,
    )
    _revalidate(build_authority, authority_revalidator, PilotBuildAuthority)
    build_authority.run_budget.check_runtime("after-build-runtime-construction")
    return PilotIndexRuntime(point, video, build_authority=build_authority,
        technical_identity_sha256=technical_identity.sha256, _seal=PilotIndexRuntime._SEAL)


def bind_model_free_runtime_to_index(
    runtime_session: PilotIndexRuntime,
    authenticated: AuthenticatedPilotIndexSnapshot,
    retrieval_authority: PilotRetrievalAuthority,
    technical_identity: VerifiedEG2TechnicalIdentity,
    *, authority_revalidator: Callable[[object], object],
) -> PilotIndexRuntime:
    """Bind completed artifacts to the existing runtime wrappers without reconstruction."""
    if (type(runtime_session) is not PilotIndexRuntime
            or runtime_session.retrieval_authority_sha256 is not None
            or type(authenticated) is not AuthenticatedPilotIndexSnapshot
            or type(retrieval_authority) is not PilotRetrievalAuthority
            or type(technical_identity) is not VerifiedEG2TechnicalIdentity):
        raise PilotIndexError("PILOT_RUNTIME_SESSION_BINDING_INVALID")
    build_authority = authenticated._build_authority
    _revalidate(build_authority, authority_revalidator, PilotBuildAuthority)
    _revalidate(retrieval_authority, authority_revalidator, PilotRetrievalAuthority)
    if (runtime_session.build_authority_sha256 != build_authority.digest
            or runtime_session.run_budget is not build_authority.run_budget
            or authenticated.retrieval_authority_sha256 != retrieval_authority.digest
            or authenticated.build_authority_sha256 != build_authority.digest
            or runtime_session.technical_identity_sha256 != technical_identity.sha256
            or retrieval_authority.payload["representation"].get("technical_identity_sha256") != technical_identity.sha256
            or authenticated.snapshot_sha256 != _snapshot_sha256(authenticated.snapshot)):
        raise PilotIndexError("PILOT_RUNTIME_SESSION_BINDING_MISMATCH")
    build_authority.run_budget.check_runtime("before-index-runtime-binding")
    return PilotIndexRuntime(runtime_session.point_runtime, runtime_session.video_runtime, authenticated,
        technical_identity_sha256=technical_identity.sha256, _seal=PilotIndexRuntime._SEAL)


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
    *, authority_revalidator: Callable[[object], object],
) -> PilotIndexBuild:
    """Build and seal a complete isolated index using only authority-bound fixtures."""
    if type(authority) is not PilotBuildAuthority:
        raise PilotIndexError("PILOT_BUILD_AUTHORITY_REQUIRED")
    _revalidate(authority, authority_revalidator, PilotBuildAuthority)
    budget = authority.run_budget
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
    try:
        budget.bind_assets(tuple(actual_asset_map))
        budget.bind_windows(len(windows))
    except ValueError as exc:
        raise PilotIndexError(str(exc)) from exc
    budget.check_runtime("before-index-bootstrap")
    paths = video_revision_paths(Path(index_root), identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        for item in windows:
            _revalidate(authority, authority_revalidator, PilotBuildAuthority)
            budget.check_runtime("before-window-write")
            append_video_window(store, item.window, item.processor_receipt, item.occurrences, item.vector)
            budget.check_runtime("after-window-write")
        _revalidate(authority, authority_revalidator, PilotBuildAuthority)
        budget.check_runtime("before-finalization")
        begin_video_finalization(store)
        budget.check_runtime("after-finalization-start")
    _revalidate(authority, authority_revalidator, PilotBuildAuthority)
    budget.check_runtime("before-seal")
    seal = resume_video_finalization(paths, identity)
    budget.check_runtime("after-seal")
    _revalidate(authority, authority_revalidator, PilotBuildAuthority)
    receipt, receipt_digest = publish_pilot_video_admission(
        paths, seal, build_authority_sha256=authority.digest,
        trusted_authorization_ref=f"pilot-build:{authority.authority_id}",
    )
    budget.check_runtime("after-pilot-admission")
    _revalidate(authority, authority_revalidator, PilotBuildAuthority)
    return PilotIndexBuild(identity, paths, seal, receipt, receipt_digest, budget, budget.snapshot())


def authenticate_pilot_index(
    build: PilotIndexBuild,
    authority: PilotRetrievalAuthority,
    *, authority_revalidator: Callable[[object], object],
) -> AuthenticatedPilotIndexSnapshot:
    """Authenticate exact pilot receipt/artifacts against post-build authority."""
    if type(authority) is not PilotRetrievalAuthority:
        raise PilotIndexError("PILOT_RETRIEVAL_AUTHORITY_REQUIRED")
    if build.run_budget is not authority.run_budget:
        raise PilotIndexError("PILOT_RETRIEVAL_RUN_BUDGET_MISMATCH")
    _revalidate(authority.build_authority, authority_revalidator, PilotBuildAuthority)
    _revalidate(authority, authority_revalidator, PilotRetrievalAuthority)
    authority.run_budget.check_runtime("before-pilot-authentication")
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
    _revalidate(authority.build_authority, authority_revalidator, PilotBuildAuthority)
    _revalidate(authority, authority_revalidator, PilotRetrievalAuthority)
    authority.run_budget.check_runtime("after-pilot-authentication")
    return AuthenticatedPilotIndexSnapshot(snapshot, authority.build_authority, authority,
                                           build.admission_receipt_sha256,
                                           _seal=AuthenticatedPilotIndexSnapshot._SEAL)


def retrieve_pilot_index(
    authenticated: AuthenticatedPilotIndexSnapshot,
    runtime: object,
    query: str,
    authority: PilotRetrievalAuthority,
    *, authority_revalidator: Callable[[object], object], top_k: int = 10,
) -> PilotIndexRetrievalResult:
    """Use model-free text encoding and the shared VIDEO_WINDOW ranker."""
    if type(authenticated) is not AuthenticatedPilotIndexSnapshot:
        raise PilotIndexError("PILOT_AUTHENTICATED_SNAPSHOT_REQUIRED")
    if type(authority) is not PilotRetrievalAuthority:
        raise PilotIndexError("PILOT_RETRIEVAL_AUTHORITY_REQUIRED")
    _revalidate(authority.build_authority, authority_revalidator, PilotBuildAuthority)
    _revalidate(authority, authority_revalidator, PilotRetrievalAuthority)
    payload = authority.payload
    if (authenticated.retrieval_authority_sha256 != authority.digest
            or authenticated.build_authority_sha256 != authority.build_authority_sha256
            or authenticated.admission_receipt_sha256 != payload["pilot_admission_receipt_sha256"]):
        raise PilotIndexError("PILOT_RETRIEVAL_AUTHORITY_SNAPSHOT_MISMATCH")
    if type(query) is not str or hashlib.sha256(query.encode("utf-8")).hexdigest() != payload["queries"].get("query_sha256"):
        raise PilotIndexError("PILOT_RETRIEVAL_QUERY_SCOPE_MISMATCH")
    if (type(runtime) is not PilotIndexRuntime
            or runtime.build_authority_sha256 != authenticated.build_authority_sha256
            or runtime.retrieval_authority_sha256 != authority.digest
            or runtime.snapshot_sha256 != authenticated.snapshot_sha256
            or runtime.technical_identity_sha256 != payload["representation"].get("technical_identity_sha256")):
        raise PilotIndexError("PILOT_MODEL_FREE_RUNTIME_REQUIRED")
    if authenticated.run_budget is not authority.run_budget:
        raise PilotIndexError("PILOT_RETRIEVAL_RUN_BUDGET_MISMATCH")
    if runtime.run_budget is not authority.run_budget:
        raise PilotIndexError("PILOT_RETRIEVAL_RUN_BUDGET_MISMATCH")
    if _snapshot_sha256(authenticated.snapshot) != authenticated.snapshot_sha256:
        raise PilotIndexError("PILOT_AUTHENTICATED_SNAPSHOT_CHANGED")
    if getattr(runtime, "build_authority_sha256", None) != authenticated.build_authority_sha256:
        raise PilotIndexError("PILOT_MODEL_FREE_RUNTIME_AUTHORITY_MISMATCH")
    if top_k < 1 or top_k > 100:
        raise PilotIndexError("PILOT_RETRIEVAL_TOP_K_INVALID")
    profile = runtime.video_runtime.profile
    if profile.profile_fingerprint != payload["representation"].get("profile_fingerprint"):
        raise PilotIndexError("PILOT_RETRIEVAL_PROFILE_MISMATCH")
    from .video_retrieval import _require_compatible_snapshot, _score_video_window_snapshot
    snapshot = authenticated.snapshot
    _require_compatible_snapshot(snapshot, snapshot.generation_id, snapshot.revision_id, runtime.video_runtime)
    budget = authority.run_budget
    try:
        budget.reserve_query(hashlib.sha256(query.encode("utf-8")).hexdigest())
    except ValueError as exc:
        raise PilotIndexError(str(exc)) from exc
    reservation_active = True
    try:
        vector = runtime.video_runtime.embed_texts((query,))[0]
        _revalidate(authority.build_authority, authority_revalidator, PilotBuildAuthority)
        _revalidate(authority, authority_revalidator, PilotRetrievalAuthority)
        budget.check_runtime("after-query-encoding")
        hits = _score_video_window_snapshot(snapshot, vector, profile, top_k)
        _revalidate(authority.build_authority, authority_revalidator, PilotBuildAuthority)
        _revalidate(authority, authority_revalidator, PilotRetrievalAuthority)
        budget.check_runtime("after-ranking")
        reservation_active = False
        budget.finish_query()
        return PilotIndexRetrievalResult(
            authority.digest, hashlib.sha256(query.encode("utf-8")).hexdigest(),
            snapshot.generation_id, snapshot.revision_id,
            evidence_class="MEASURED", evidence_scope="MODEL_FREE_SYNTHETIC_FIXTURE",
            qualifying=False, hits=hits, budget=budget.snapshot(),
        )
    except BaseException:
        # Reservations are nonrefundable, matching the signed query ceiling.
        if reservation_active:
            budget.abort_query()
        raise
