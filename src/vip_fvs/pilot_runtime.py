"""Receipt-first, isolated runtime composition for an explicitly authorized pilot.

This adapter deliberately does not create authority or controlled-runtime tokens.
The caller supplies an independently verified authority decision and a pinned
R223 qualification receipt; the existing controlled loader remains the only
production construction seam.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import partial
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Callable, Mapping
from types import MappingProxyType

import numpy as np

from .eg2_candidate_identity import EG2CandidatePrecallBinding
from .eg2_model_loader import (
    PINNED_EG2_MODEL_REVISION,
    _build_direct_modality_eg2_profiles,
    load_controlled_local_eg2_runtime,
    verify_eg2_model_bundle,
)
from .local_semantic import DirectModalityEG2Identity
from .pilot_authority import PilotRunBudget


_ATTEMPT_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


class PilotRuntimeError(ValueError):
    """Raised when a receipt-first pilot runtime cannot be proven safe to load."""


@dataclass(frozen=True)
class VerifiedEG2TechnicalIdentity:
    """Opaque proof of accepted historical EG2 identity, separate from operation authority."""

    sha256: str
    receipt_raw_sha256: str
    receipt_canonical_sha256: str
    candidate_binding_sha256: str
    point_profile_fingerprint: str
    video_profile_fingerprint: str
    dimension: int
    profiles: tuple[object, object]
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self):
        if self._seal is not _EG2_TECHNICAL_IDENTITY_SEAL:
            raise TypeError("VerifiedEG2TechnicalIdentity is verifier-issued")


_EG2_TECHNICAL_IDENTITY_SEAL = object()


def verify_qualified_technical_identity(
    *, preflight_path: str | Path, expected_preflight_sha256: str,
    receipt_path: str | Path, binding_path: str | Path,
) -> VerifiedEG2TechnicalIdentity:
    """Reconcile the pinned model-free live record with native R223 receipt evidence."""
    preflight_file = Path(preflight_path)
    if preflight_file.is_symlink() or not preflight_file.is_file():
        raise PilotRuntimeError("PILOT_LIVE_IDENTITY_PREFLIGHT_INVALID")
    preflight_raw = preflight_file.read_bytes()
    if hashlib.sha256(preflight_raw).hexdigest() != expected_preflight_sha256:
        raise PilotRuntimeError("PILOT_LIVE_IDENTITY_PREFLIGHT_DIGEST_MISMATCH")
    try:
        preflight = json.loads(preflight_raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PilotRuntimeError("PILOT_LIVE_IDENTITY_PREFLIGHT_INVALID") from exc
    if (type(preflight) is not dict or preflight.get("schema_id") != "vip07.r233-live-identity-preflight.v1"
            or preflight.get("all_checks_pass") is not True
            or type(preflight.get("checks")) is not dict
            or not preflight["checks"] or any(value is not True for value in preflight["checks"].values())):
        raise PilotRuntimeError("PILOT_LIVE_IDENTITY_PREFLIGHT_NOT_MATCHED")
    evidence = preflight.get("historical_qualification")
    live = preflight.get("live_identity")
    if type(evidence) is not dict or type(live) is not dict:
        raise PilotRuntimeError("PILOT_LIVE_IDENTITY_PREFLIGHT_INVALID")
    expected_raw = evidence.get("receipt_raw_sha256")
    expected_canonical = evidence.get("receipt_canonical_sha256")
    binding_sha = evidence.get("candidate_binding_sha256")
    binding_file = Path(binding_path)
    if binding_file.is_symlink() or not binding_file.is_file():
        raise PilotRuntimeError("PILOT_PRECALL_BINDING_PATH_INVALID")
    binding_raw = binding_file.read_bytes()
    if hashlib.sha256(binding_raw).hexdigest() != evidence.get("candidate_binding_file_sha256"):
        raise PilotRuntimeError("PILOT_PRECALL_BINDING_FILE_DIGEST_MISMATCH")
    binding = EG2CandidatePrecallBinding.from_json(binding_raw)
    if binding.sha256 != binding_sha:
        raise PilotRuntimeError("PILOT_PRECALL_BINDING_DIGEST_MISMATCH")
    record = binding.canonical_record()
    receipt = _load_qualification_receipt(receipt_path, expected_raw_sha256=expected_raw,
                                          expected_canonical_sha256=expected_canonical)
    identity_values = {
        "model_revision": live.get("model_revision"),
        "model_inventory_sha256": live.get("model_inventory_sha256"),
        "weights_sha256": live.get("weights_sha256"),
        "processor_digest": live.get("processor_sha256"),
        "tokenizer_inventory_sha256": live.get("tokenizer_inventory_sha256"),
        "effective_modality_config_sha256": live.get("effective_modality_config_sha256"),
        "runtime_lock_sha256": live.get("runtime_lock_sha256"),
        "runtime_identity": live.get("runtime_id"),
        "package_set_sha256": live.get("package_set_sha256"),
        "lexical_interpreter_sha256": live.get("interpreter_sha256"),
        "source_implementation_digests": live.get("qualified_implementation_sha256"),
        "point_profile_fingerprint": live.get("point_profile_fingerprint"),
        "video_profile_fingerprint": live.get("video_window_profile_fingerprint"),
    }
    if any(record.get(key) != value for key, value in identity_values.items()):
        raise PilotRuntimeError("PILOT_LIVE_IDENTITY_BINDING_MISMATCH")
    prompt = live.get("prompt_identity")
    if type(prompt) is not dict or prompt != {
        "name": "Retrieval-query", "task": "search result", "text": "task: search result | query: "
    }:
        raise PilotRuntimeError("PILOT_DIRECT_MODALITY_PROMPT_MISMATCH")
    direct = DirectModalityEG2Identity(
        representation_id=record["point_profile_id"], representation_version=2,
        model_revision=record["model_revision"], model_inventory_sha256=record["model_inventory_sha256"],
        weights_sha256=record["weights_sha256"], processor_identity="EmbeddingGemma2Processor",
        processor_digest=record["processor_digest"], tokenizer_inventory_sha256=record["tokenizer_inventory_sha256"],
        effective_modality_config_sha256=record["effective_modality_config_sha256"],
        runtime_lock_sha256=record["runtime_lock_sha256"], runtime_identity=record["runtime_identity"],
        package_set_sha256=record["package_set_sha256"], lexical_interpreter_sha256=record["lexical_interpreter_sha256"],
        encoder_contract_id="vip07-real-eg2-point-direct-modality-contract-v2",
        encoder_implementation_sha256=record["source_implementation_digests"]["model_loader"],
        prompt_name=prompt["name"], prompt_task=prompt["task"], prompt_text=prompt["text"],
        route_contract_id="vip07-eg2-direct-modality-route-v2",
        preprocessing_policy_id="vip07-real-eg2-point-direct-modality-preprocessing-v2", capability_kind="POINT",
    )
    profiles = _build_direct_modality_eg2_profiles(direct)
    if tuple(p.profile_fingerprint for p in profiles) != (
        record["point_profile_fingerprint"], record["video_profile_fingerprint"]
    ):
        raise PilotRuntimeError("PILOT_PROFILE_FINGERPRINTS_MISMATCH")
    _receipt_identity(receipt, binding, profiles)
    technical = {
        "receipt_raw_sha256": expected_raw, "receipt_canonical_sha256": expected_canonical,
        "candidate_binding_sha256": binding.sha256,
        "point_profile_fingerprint": profiles[0].profile_fingerprint,
        "video_profile_fingerprint": profiles[1].profile_fingerprint,
        "model_revision": record["model_revision"], "model_inventory_sha256": record["model_inventory_sha256"],
        "weights_sha256": record["weights_sha256"], "processor_digest": record["processor_digest"],
        "tokenizer_inventory_sha256": record["tokenizer_inventory_sha256"],
        "effective_modality_config_sha256": record["effective_modality_config_sha256"],
        "runtime_lock_sha256": record["runtime_lock_sha256"], "runtime_identity": record["runtime_identity"],
        "package_set_sha256": record["package_set_sha256"],
        "source_implementation_digests": record["source_implementation_digests"],
        "historical_source_commit": evidence.get("source_commit"),
        "historical_source_tree": evidence.get("source_tree"),
    }
    return VerifiedEG2TechnicalIdentity(
        hashlib.sha256(_canonical(technical)).hexdigest(), expected_raw, expected_canonical,
        binding.sha256, profiles[0].profile_fingerprint, profiles[1].profile_fingerprint,
        profiles[1].dimension, profiles, _seal=_EG2_TECHNICAL_IDENTITY_SEAL,
    )


class VerifiedPilotPreconstruction:
    """Opaque proof that exact preconstruction commitments match one authority."""

    __slots__ = ("authority_sha256", "snapshot_sha256", "scope_sha256", "_seal")
    _SEAL = object()

    def __init__(self, authority_sha256: str, snapshot_sha256: str, scope_sha256: str,
                 *, _seal: object | None = None):
        if _seal is not self._SEAL:
            raise TypeError("VerifiedPilotPreconstruction is verifier-issued")
        if not all(_digest(value) for value in (authority_sha256, snapshot_sha256, scope_sha256)):
            raise TypeError("verified preconstruction digests must be lowercase SHA-256")
        object.__setattr__(self, "authority_sha256", authority_sha256)
        object.__setattr__(self, "snapshot_sha256", snapshot_sha256)
        object.__setattr__(self, "scope_sha256", scope_sha256)
        object.__setattr__(self, "_seal", self._SEAL)

    def __setattr__(self, _name: str, _value: object) -> None:
        raise AttributeError("VerifiedPilotPreconstruction is immutable")


def verify_pilot_preconstruction(
    authority: VerifiedPilotAuthority,
    authenticated_snapshot: object,
    video_profile: object,
    query: str,
) -> VerifiedPilotPreconstruction:
    """Issue a startup token only after exact authenticated snapshot validation."""
    from .pilot_retrieval import AuthenticatedPilotVideoSnapshot

    if type(authority) is not VerifiedPilotAuthority:
        raise PilotRuntimeError("PILOT_AUTHORITY_NOT_INDEPENDENTLY_VERIFIED")
    if type(authenticated_snapshot) is not AuthenticatedPilotVideoSnapshot:
        raise PilotRuntimeError("PILOT_PRECONSTRUCTION_SNAPSHOT_NOT_AUTHENTICATED")
    if authenticated_snapshot.authority_sha256 != authority.authority_sha256:
        raise PilotRuntimeError("PILOT_PRECONSTRUCTION_SCOPE_MISMATCH")
    snapshot = authenticated_snapshot.snapshot
    index = authority.index_scope
    if (snapshot.generation_id != index.get("video_window_generation_id")
            or snapshot.revision_id != index.get("video_window_revision_id")
            or snapshot.video_space_id != index.get("video_space_id")
            or snapshot.runtime_identity != index.get("video_profile_fingerprint")
            or getattr(video_profile, "profile_fingerprint", None) != index.get("video_profile_fingerprint")
            or authenticated_snapshot.admission_receipt_sha256 != index.get("admission_receipt_sha256")
            or hashlib.sha256(query.encode("utf-8")).hexdigest() != authority.run_budget.query_sha256):
        raise PilotRuntimeError("PILOT_PRECONSTRUCTION_SCOPE_MISMATCH")
    windows = tuple(record.metadata.get("window_fingerprint") for record in snapshot.records)
    if windows != index.get("window_fingerprints") or not windows or len(windows) != len(set(windows)):
        raise PilotRuntimeError("PILOT_PRECONSTRUCTION_SCOPE_MISMATCH")
    assets = tuple((record.metadata.get("source_sha256"), binding.source_revision_id)
                   for record in snapshot.records for binding in record.occurrence_bindings)
    try:
        authority.run_budget.bind_assets(assets)
    except ValueError as exc:
        raise PilotRuntimeError("PILOT_PRECONSTRUCTION_SCOPE_MISMATCH") from exc
    scope = {
        "authority_sha256": authority.authority_sha256,
        "snapshot_generation_id": snapshot.generation_id,
        "snapshot_revision_id": snapshot.revision_id,
        "snapshot_space_id": snapshot.video_space_id,
        "profile_fingerprint": getattr(video_profile, "profile_fingerprint", None),
        "query_sha256": hashlib.sha256(query.encode("utf-8")).hexdigest(),
    }
    snapshot_digest = pilot_preconstruction_snapshot_digest(snapshot)
    return VerifiedPilotPreconstruction(
        authority.authority_sha256, snapshot_digest,
        hashlib.sha256(_canonical(scope)).hexdigest(),
        _seal=VerifiedPilotPreconstruction._SEAL,
    )


def pilot_preconstruction_snapshot_digest(snapshot: object) -> str:
    """Canonical digest of the immutable authenticated retrieval snapshot."""
    return hashlib.sha256(_canonical({
        "generation_id": snapshot.generation_id,
        "revision_id": snapshot.revision_id,
        "video_space_id": snapshot.video_space_id,
        "records": [_plain(record.metadata) for record in snapshot.records],
        "vectors_sha256": [hashlib.sha256(vector).hexdigest() for vector in snapshot.vectors],
    })).hexdigest()


@dataclass(frozen=True)
class ModelFreeRuntimeFactory:
    """Deterministic synthetic wrappers; it has no loader/model callback."""

    profiles: tuple[object, object]
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _MODEL_FREE_FACTORY_SEAL:
            raise TypeError("ModelFreeRuntimeFactory is issued by its constructor helper")

    def __call__(self, **_kwargs):
        point, video = self.profiles
        if point.profile_fingerprint == video.profile_fingerprint:
            raise PilotRuntimeError("PILOT_MODEL_FREE_PROFILE_PAIR_INVALID")
        return (_ModelFreeWrapper(point), _ModelFreeWrapper(video))


class _ModelFreeWrapper:
    def __init__(self, profile: object):
        self.profile = profile
        self.model = self

    def embed_texts(self, texts):
        import numpy as np

        values = np.zeros((len(texts), self.profile.dimension), dtype=np.float32)
        if self.profile.dimension:
            values[:, 0] = 1.0
        return values


_MODEL_FREE_FACTORY_SEAL = object()


def issue_model_free_runtime_factory(profiles: tuple[object, object]) -> ModelFreeRuntimeFactory:
    """Construct the deterministic nonqualifying wrappers without a loader seam."""
    if type(profiles) is not tuple or len(profiles) != 2:
        raise PilotRuntimeError("PILOT_MODEL_FREE_PROFILE_PAIR_INVALID")
    return ModelFreeRuntimeFactory(profiles, _seal=_MODEL_FREE_FACTORY_SEAL)


class VerifiedPilotAuthority:
    """Opaque result type issued only after an authority verifier succeeds."""

    __slots__ = ("authority_id", "authority_sha256", "scope_sha256", "runtime_scope", "index_scope",
                 "run_budget", "test_only", "phase_build_authority")
    _SEAL = object()

    def __init__(self, authority_id: str, authority_sha256: str, scope_sha256: str,
                 *, runtime_scope: Mapping[str, object] | None = None,
                 index_scope: Mapping[str, object] | None = None,
                 run_budget: PilotRunBudget | None = None, test_only: bool = True,
                 phase_build_authority: object | None = None, _seal: object | None = None):
        if _seal is not self._SEAL:
            raise TypeError("VerifiedPilotAuthority is verifier-issued")
        object.__setattr__(self, "authority_id", authority_id)
        object.__setattr__(self, "authority_sha256", authority_sha256)
        object.__setattr__(self, "scope_sha256", scope_sha256)
        object.__setattr__(self, "runtime_scope", MappingProxyType(dict(runtime_scope or {})))
        object.__setattr__(self, "index_scope", MappingProxyType(dict(index_scope or {})))
        object.__setattr__(self, "run_budget", run_budget)
        object.__setattr__(self, "test_only", test_only)
        object.__setattr__(self, "phase_build_authority", phase_build_authority)

    def __setattr__(self, _name: str, _value: object) -> None:
        raise AttributeError("VerifiedPilotAuthority is immutable")


class VerifiedPilotBuildPreconstruction:
    """Verifier-issued BUILD token that does not require a not-yet-built index."""

    __slots__ = ("authority_sha256", "binding_sha256", "release_sha256", "workload_sha256", "_seal")
    _SEAL = object()

    def __init__(self, authority_sha256: str, binding_sha256: str, release_sha256: str,
                 workload_sha256: str, *, _seal: object | None = None):
        if _seal is not self._SEAL:
            raise TypeError("VerifiedPilotBuildPreconstruction is verifier-issued")
        if not all(_digest(item) for item in (
                authority_sha256, binding_sha256, release_sha256, workload_sha256)):
            raise TypeError("verified BUILD preconstruction digests are invalid")
        for name, value in (("authority_sha256", authority_sha256), ("binding_sha256", binding_sha256),
                            ("release_sha256", release_sha256), ("workload_sha256", workload_sha256),
                            ("_seal", self._SEAL)):
            object.__setattr__(self, name, value)

    def __setattr__(self, _name: str, _value: object) -> None:
        raise AttributeError("VerifiedPilotBuildPreconstruction is immutable")


def verify_pilot_build_preconstruction(
    authority: VerifiedPilotAuthority,
    binding: EG2CandidatePrecallBinding,
    operational_release: object,
    profiles: tuple[object, object],
) -> VerifiedPilotBuildPreconstruction:
    """Validate BUILD authority before an index exists; RETRIEVAL needs a later proof."""
    from . import pilot_authority

    if type(operational_release) is not pilot_authority.VerifiedPilotOperationalRelease:
        raise PilotRuntimeError("PILOT_OPERATIONAL_RELEASE_REQUIRED")
    try:
        status = pilot_authority.verify_operational_release_snapshot(operational_release)
    except Exception as exc:
        raise PilotRuntimeError("PILOT_OPERATIONAL_RELEASE_UNVERIFIED") from exc
    if status.get("test_only") is not False:
        raise PilotRuntimeError("PILOT_BUILD_TEST_ONLY_RELEASE")
    if (type(authority) is not VerifiedPilotAuthority
            or type(binding) is not EG2CandidatePrecallBinding
            or type(profiles) is not tuple or len(profiles) != 2):
        raise PilotRuntimeError("PILOT_BUILD_PRECONSTRUCTION_AUTHORITY_INVALID")
    record = binding.canonical_record()
    if (tuple(getattr(profile, "profile_fingerprint", None) for profile in profiles)
            != (record.get("point_profile_fingerprint"), record.get("video_profile_fingerprint"))):
        raise PilotRuntimeError("PILOT_BUILD_PRECONSTRUCTION_PROFILE_MISMATCH")
    if (record.get("schema_id") != "vip07.eg2-operational-pilot-binding.v1"
            or record.get("operational_scope") != "REAL_EG2_PILOT"
            or operational_release.payload.get("operation") != "BUILD"):
        raise PilotRuntimeError("PILOT_BUILD_PRECONSTRUCTION_SCOPE_INVALID")
    release = record["operational_execution"]["release"]
    workload = record["operational_execution"]["source_workload"]
    if (status.get("release_sha256") != release.get("release_sha256")
            or status.get("operational_scope_sha256") != release.get("operational_scope_sha256")
            or status.get("workload_sha256") != workload.get("workload_sha256")
            or status.get("attempt_id") != record.get("attempt_id")
            or status.get("reservation_id") != workload.get("reservation_id")
            or status.get("evidence_namespace") != workload.get("evidence_namespace")
            or release.get("test_only") is not status.get("test_only")
            or operational_release.digest != release.get("release_sha256")):
        raise PilotRuntimeError("PILOT_BUILD_PRECONSTRUCTION_SCOPE_MISMATCH")
    try:
        _authority_runtime_identity(authority, record, profiles)
        _authority_build_index_identity(authority, record)
    except Exception as exc:
        raise PilotRuntimeError("PILOT_BUILD_PRECONSTRUCTION_AUTHORITY_MISMATCH") from exc
    return VerifiedPilotBuildPreconstruction(
        authority.authority_sha256, binding.sha256, operational_release.digest,
        str(workload["workload_sha256"]), _seal=VerifiedPilotBuildPreconstruction._SEAL,
    )


def _issue_verified_authority(authority_id: str, authority_sha256: str,
                              scope_sha256: str,
                              runtime_scope: Mapping[str, object] | None = None,
                              index_scope: Mapping[str, object] | None = None,
                              run_budget: PilotRunBudget | None = None, *, test_only: bool = True,
                              phase_build_authority: object | None = None) -> VerifiedPilotAuthority:
    """Private constructor for an independently trusted authority verifier."""
    return VerifiedPilotAuthority(authority_id, authority_sha256, scope_sha256,
                                  runtime_scope=runtime_scope, index_scope=index_scope,
                                  run_budget=run_budget,
                                  test_only=test_only, phase_build_authority=phase_build_authority,
                                  _seal=VerifiedPilotAuthority._SEAL)


def issue_runtime_authority_from_pilot(authority: object) -> VerifiedPilotAuthority:
    """Bind startup to the exact digest and runtime commitments of a verified pilot authority."""
    from .pilot_authority import PilotAuthority

    if type(authority) is not PilotAuthority:
        raise PilotRuntimeError("PILOT_AUTHORITY_NOT_INDEPENDENTLY_VERIFIED")
    return _issue_verified_authority(
        authority.authority_id, authority.digest,
        hashlib.sha256(_canonical({
            "corpus": _plain(authority.corpus), "queries": _plain(authority.queries),
            "runtime": _plain(authority.runtime), "index": _plain(authority.index),
        })).hexdigest(),
        runtime_scope=authority.runtime,
        index_scope=authority.index,
        run_budget=authority.run_budget,
    )


def issue_runtime_authority_from_pilot_build(
    authority: object, binding: EG2CandidatePrecallBinding, operational_release: object,
    technical_identity_sha256: str, profiles: tuple[object, object],
) -> VerifiedPilotAuthority:
    """Project one phase BUILD proof into the frozen loader contract without a second budget."""
    from . import pilot_authority

    if (type(authority) is not pilot_authority.PilotBuildAuthority
            or type(binding) is not EG2CandidatePrecallBinding
            or not _digest(technical_identity_sha256)
            or type(profiles) is not tuple or len(profiles) != 2
            or type(operational_release) is not pilot_authority.VerifiedPilotOperationalRelease):
        raise PilotRuntimeError("PILOT_BUILD_RUNTIME_AUTHORITY_REQUIRED")
    try:
        status = pilot_authority.verify_operational_release_snapshot(operational_release)
        record = binding.canonical_record()
        phase = authority.payload
        execution = record["operational_execution"]
        planned = phase["planned_index"]
        planned_identity = planned["identity"]
        profile_pair = profiles
        if tuple(getattr(profile, "profile_fingerprint", None) for profile in profile_pair) != (
                record["point_profile_fingerprint"], record["video_profile_fingerprint"]):
            raise ValueError("profile pair does not match operational binding")
        runtime_scope = {
            "representation_pair_digest": hashlib.sha256(_canonical({
                "point_profile_fingerprint": profile_pair[0].profile_fingerprint,
                "video_profile_fingerprint": profile_pair[1].profile_fingerprint,
            })).hexdigest(),
            "model_inventory_digest": record["model_inventory_sha256"],
            "processor_digest": record["processor_digest"],
            "tokenizer_inventory_digest": record["tokenizer_inventory_sha256"],
            "lock_digest": record["runtime_lock_sha256"],
            "package_set_digest": record["package_set_sha256"],
            "code_identity_digest": hashlib.sha256(_canonical(record["source_implementation_digests"])).hexdigest(),
        }
        index_scope = {
            "video_window_generation_id": planned_identity["generation_id"],
            "video_window_revision_id": planned_identity["revision_id"],
            "video_space_id": planned_identity["space_id"],
            "video_profile_fingerprint": phase["representation"]["profile_fingerprint"],
            "schema_compatibility_digest": pilot_schema_compatibility_digest(),
            "window_fingerprints": tuple(planned["window_fingerprints"]),
        }
    except Exception as exc:
        raise PilotRuntimeError("PILOT_BUILD_RUNTIME_SCOPE_INVALID") from exc
    release = execution["release"]
    workload = execution["source_workload"]
    build = execution["build_authority"]
    if (record.get("schema_id") != "vip07.eg2-operational-pilot-binding.v1"
            or build.get("operation") != "BUILD"
            or build.get("envelope_sha256") != authority.digest
            or operational_release.payload.get("build_authority_sha256") != authority.digest
            or (not status.get("test_only") and (
                authority.test_only
                or type(authority.operational_release) is not pilot_authority.VerifiedPilotOperationalRelease
                or authority.operational_release.digest != operational_release.digest
                or authority.trust_config_sha256 != operational_release.trust_config_sha256
            ))
            or release.get("release_sha256") != operational_release.digest
            or release.get("test_only") is not status.get("test_only")
            or status.get("workload_sha256") != workload.get("workload_sha256")
            or phase["representation"].get("profile_fingerprint") != profiles[1].profile_fingerprint
            or phase["representation"].get("technical_identity_sha256") != technical_identity_sha256
            or planned_identity.get("generation_id") != record.get("video_generation_id")
            or planned_identity.get("revision_id") != record.get("video_revision_id")
            or planned_identity.get("space_id") != record.get("video_space_id")
            or planned_identity.get("declared_inventory_sha256") != record.get("fixture_inventory_sha256")
            or planned_identity.get("expected_coverage_sha256") != record.get("expected_coverage_sha256")
            or set(item.get("authorization_ref") for item in phase["corpus"]["assets"])
            != set(workload.get("authorization_refs", ()) )):
        raise PilotRuntimeError("PILOT_BUILD_RUNTIME_SCOPE_MISMATCH")
    return _issue_verified_authority(
        authority.authority_id, authority.digest,
        hashlib.sha256(_canonical({"build_authority_sha256": authority.digest,
                                   "binding_sha256": binding.sha256,
                                   "release_sha256": operational_release.digest})).hexdigest(),
        runtime_scope=runtime_scope, index_scope=index_scope,
        run_budget=authority.run_budget,
        test_only=(status.get("test_only") is True or authority.test_only),
        phase_build_authority=authority,
    )


@dataclass(frozen=True)
class PilotRuntime:
    point_runtime: object
    video_runtime: object
    authority_id: str
    authority_sha256: str
    qualification_receipt_sha256: str
    qualification_receipt_canonical_sha256: str
    precall_binding_sha256: str
    point_profile_fingerprint: str
    video_profile_fingerprint: str
    preconstruction_result: object
    run_budget: PilotRunBudget
    operational_binding: EG2CandidatePrecallBinding | None = field(default=None, repr=False, compare=False)
    operational_release: object | None = field(default=None, repr=False, compare=False)
    phase_build_authority: object | None = field(default=None, repr=False, compare=False)
    stage_c_telemetry_path: Path | None = field(default=None, repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _PILOT_RUNTIME_SEAL:
            raise TypeError("PilotRuntime is issued only by load_receipt_first_pilot_runtime")


_PILOT_RUNTIME_SEAL = object()


@dataclass(frozen=True)
class TestOnlyOperationalFakeResult:
    """Explicitly nonqualifying result from the isolated R234 fake-constructor path."""

    constructor_calls: int
    qualifying: bool = False
    provenance: str = "TEST_ONLY_FAKE_CONSTRUCTOR"
    point_runtime: object | None = field(default=None, repr=False, compare=False)
    video_runtime: object | None = field(default=None, repr=False, compare=False)
    shared_loader_pair: bool = False
    processor_observations: tuple[Mapping[str, object], ...] = field(default=(), repr=False, compare=False)
    model_entry_observations: tuple[Mapping[str, object], ...] = field(default=(), repr=False, compare=False)
    video_batch: object | None = field(default=None, repr=False, compare=False)


_TEST_ONLY_FAKE_CONSTRUCTOR_SCOPE_TOKEN = object()


def _load_pilot_eg2_runtime_in_scope(
    *,
    model_root: Path,
    binding: object,
    status_revalidator: object,
    consume_reservation: object,
    allow_unpinned_for_test: bool = False,
    test_only_harness_token: object | None = None,
    loader_kwargs: dict[str, object],
):
    verified_bundle = verify_eg2_model_bundle(
        model_root, _allow_unpinned_digests_for_test=allow_unpinned_for_test,
    )
    scope_kwargs: dict[str, object] = {
        "status_revalidator": status_revalidator,
        "consume_reservation": consume_reservation,
        "now_utc": lambda: datetime.now(timezone.utc),
    }
    if test_only_harness_token is not None:
        scope_kwargs["_test_only_harness_token"] = test_only_harness_token
    with eg2_candidate_identity.operational_release_scope(binding, **scope_kwargs):
        return load_controlled_local_eg2_runtime(
            model_root=model_root,
            verified_model_bundle=verified_bundle,
            **loader_kwargs,
        )


def run_test_only_operational_fake_constructor(
    *, binding: EG2CandidatePrecallBinding, expected_values: Mapping[str, object],
    operational_release: object, reservation_dir: str | Path,
    model_root: str | Path, direct_modality_identity: DirectModalityEG2Identity,
    ordered_windows: tuple[object, ...],
) -> TestOnlyOperationalFakeResult:
    """Exercise the frozen loader using only this harness's fixed test doubles.

    Callers supply fixture identity and files, never executable/model seams. The
    fixed constructor discards the path and returns one inert object; fixed Torch
    reports MPS availability solely so the frozen loader can build its wrappers.
    This is model-free and always nonqualifying.
    """
    from . import eg2_candidate_identity, pilot_authority
    from .eg2_runtime import OrderedVideoFrame, OrderedVideoWindow

    if type(binding) is not EG2CandidatePrecallBinding:
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_BINDING_REQUIRED")
    if type(expected_values) is not dict:
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_EXPECTED_VALUES_INVALID")
    if type(operational_release) is not pilot_authority.VerifiedPilotOperationalRelease:
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_PROOF_REQUIRED")
    proof_status = pilot_authority.verify_operational_release_snapshot(operational_release)
    if proof_status.get("test_only") is not True:
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_PROOF_REQUIRED")
    if type(direct_modality_identity) is not DirectModalityEG2Identity:
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_IDENTITY_INVALID")
    if type(ordered_windows) is not tuple or not ordered_windows:
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_WINDOWS_REQUIRED")
    import torch as real_torch
    model_root_path = Path(model_root)
    if model_root_path.is_symlink() or not model_root_path.is_dir():
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_MODEL_FIXTURE_INVALID")
    if any(
        type(window) is not OrderedVideoWindow
        or any(type(frame) is not OrderedVideoFrame or type(frame.payload) is not real_torch.Tensor
               or frame.payload.device.type != "cpu" or frame.payload.requires_grad
               for frame in window.frames)
        for window in ordered_windows
    ):
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_FRAME_FIXTURE_INVALID")
    constructor_calls = 0
    constructed_models: list[object] = []
    fake_encode_calls = 0
    profile_dimension = _build_direct_modality_eg2_profiles(direct_modality_identity)[1].dimension
    record = binding.canonical_record()
    workload = record["operational_execution"]["source_workload"]
    reservation_marker = Path(reservation_dir) / (
        "operational-" + hashlib.sha256(str(workload["reservation_id"]).encode("utf-8")).hexdigest()
        + ".consumed.json"
    )

    class FixedSentenceTransformer:
        def __init__(self, _path: str, **kwargs: object) -> None:
            nonlocal constructor_calls
            if kwargs != {
                "device": "mps", "local_files_only": True,
                "model_kwargs": {"torch_dtype": FixedTorch.bfloat16},
            }:
                raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_LOADER_ARGUMENTS_INVALID")
            if reservation_marker.is_symlink() or not reservation_marker.is_file():
                raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_RESERVATION_NOT_CONSUMED")
            try:
                consumed = json.loads(reservation_marker.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_RESERVATION_INVALID") from exc
            if (consumed.get("attempt_id") != record["attempt_id"]
                    or consumed.get("reservation_id") != workload["reservation_id"]
                    or consumed.get("workload_sha256") != workload["workload_sha256"]
                    or consumed.get("release_sha256") != record["operational_execution"]["release"]["release_sha256"]
                    or consumed.get("evidence_namespace") != workload["evidence_namespace"]):
                raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_RESERVATION_MISMATCH")
            constructor_calls += 1
            constructed_models.append(self)
            self.module = type("FixedModule", (), {})()
            self.module.modality_config = {"text": {"enabled": True}, "message": {"enabled": True}}
            self.module.processor = FixedProcessor()
            self.module.auto_model = FixedAutoModel()

        def encode(self, _inputs: object, **_kwargs: object) -> object:
            nonlocal fake_encode_calls
            batch = self.module.processor.last_output
            self.module.auto_model.forward(
                num_frames_per_video=batch["num_frames_per_video"],
                pixel_values_videos=batch["pixel_values_videos"],
                video_position_ids=batch["video_position_ids"],
            )
            fake_encode_calls += 1
            vector = np.zeros((1, profile_dimension), dtype=np.float32)
            vector[0, 0] = 1.0
            return vector

        def encode_query(self, _queries: object, **_kwargs: object) -> object:
            self.module.auto_model.forward(input_ids=real_torch.ones((1, 1), dtype=real_torch.int64))
            vector = np.zeros((1, profile_dimension), dtype=np.float32)
            vector[0, 0] = 1.0
            return vector

        def __getitem__(self, index: int) -> object:
            if index != 0:
                raise IndexError(index)
            return self.module

    class FixedTorch:
        bfloat16 = object()
        Tensor = real_torch.Tensor
        float16 = real_torch.float16
        float32 = real_torch.float32
        equal = staticmethod(real_torch.equal)

        class mps:
            @staticmethod
            def current_allocated_memory() -> int:
                return 0

            @staticmethod
            def driver_allocated_memory() -> int:
                return 0

        class backends:
            class mps:
                @staticmethod
                def is_available() -> bool:
                    return True

    class FixedAutoModel:
        def forward(self, **_model_inputs: object) -> object:
            return None

    class FixedProcessor:
        last_output: Mapping[str, object]

        def __call__(self, *, videos: list[list[object]], text: list[str],
                     do_sample_frames: bool, add_timestamps: bool, max_frames: int,
                     max_soft_tokens: int, return_tensors: str) -> Mapping[str, object]:
            import torch

            frames = videos[0]
            if (len(videos) != 1 or not frames or text != ["<|video|>"]
                    or do_sample_frames is not False or add_timestamps is not False
                    or max_frames != len(frames) or max_soft_tokens != 140 or return_tensors != "pt"):
                raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_PROCESSOR_ARGUMENTS_INVALID")
            pixels = torch.stack(tuple(torch.as_tensor(frame, dtype=torch.float32) for frame in frames))
            self.last_output = {
                "input_ids": torch.ones((1, 1), dtype=torch.int64),
                "num_frames_per_video": torch.tensor([len(frames)], dtype=torch.int64),
                "pixel_values_videos": pixels,
                "video_position_ids": torch.arange(len(frames), dtype=torch.int64),
            }
            return self.last_output

    # The frozen loader captures a single model in the shared video encoder
    # closure used by both runtime wrappers. Keep the constructor and Torch
    # implementations local so callers cannot substitute executable seams.
    point_runtime = video_runtime = None
    processor_observations: list[dict[str, object]] = []
    model_entry_observations: list[dict[str, object]] = []

    status_revalidator = partial(pilot_authority.revalidate_operational_release_status, operational_release)
    consume_reservation = partial(
        pilot_authority.consume_operational_reservation,
        reservation_dir=str(reservation_dir),
    )
    try:
        point_runtime, video_runtime = _load_pilot_eg2_runtime_in_scope(
            model_root=model_root_path,
            binding=binding,
            status_revalidator=status_revalidator,
            consume_reservation=consume_reservation,
            allow_unpinned_for_test=True,
            test_only_harness_token=_TEST_ONLY_FAKE_CONSTRUCTOR_SCOPE_TOKEN,
            loader_kwargs={
                "model_revision": str(binding.canonical_record()["model_revision"]),
                "weights_sha256": str(binding.canonical_record()["weights_sha256"]),
                "processor_digest": str(binding.canonical_record()["processor_digest"]),
                "processor_observations_out": processor_observations,
                "artifact_inventory_sha256": str(binding.canonical_record()["model_inventory_sha256"]),
                "representation_version": "direct-modality-v2",
                "direct_modality_identity": direct_modality_identity,
                "expected_profile_fingerprints": (
                    _build_direct_modality_eg2_profiles(direct_modality_identity)[0].profile_fingerprint,
                    _build_direct_modality_eg2_profiles(direct_modality_identity)[1].profile_fingerprint,
                ),
                "precall_binding": binding,
                "expected_binding_digest": binding.sha256,
                "expected_binding_values": expected_values,
                "model_entry_observations_out": model_entry_observations,
                "_sentence_transformer_cls": FixedSentenceTransformer,
                "_torch_module": FixedTorch(),
                "_offline_override_for_test": True,
            },
        )
        video_batch = video_runtime.encode_video_windows(ordered_windows)
    except Exception as exc:
        if constructor_calls:
            raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_CONSTRUCTOR_BOUNDARY_BROKEN") from exc
        raise
    from .local_semantic import CheckedRealEG2Runtime
    encoder_model = next((cell.cell_contents for cell in (video_runtime.video_encoder.__closure__ or ())
                          if cell.cell_contents is constructed_models[0]), None) if constructed_models else None
    video_observations = [row for row in processor_observations if row.get("modality") == "video"]
    model_video_observations = [row for row in model_entry_observations
                                if row.get("video_correspondence", {}).get("matched") is True]
    if (constructor_calls != 1 or fake_encode_calls != len(ordered_windows)
            or len(video_observations) != len(ordered_windows)
            or len(model_video_observations) != len(ordered_windows)
            or len(constructed_models) != 1 or encoder_model is None
            or type(point_runtime) is not CheckedRealEG2Runtime
            or type(video_runtime) is not CheckedRealEG2Runtime
            or point_runtime is video_runtime
            or point_runtime.video_encoder is not video_runtime.video_encoder
            or point_runtime.is_test_double is not True or video_runtime.is_test_double is not True):
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_CONSTRUCTOR_COUNT_INVALID")
    return TestOnlyOperationalFakeResult(
        constructor_calls=constructor_calls, point_runtime=point_runtime,
        video_runtime=video_runtime, shared_loader_pair=True,
        processor_observations=tuple(MappingProxyType(dict(row)) for row in processor_observations),
        model_entry_observations=tuple(MappingProxyType(dict(row)) for row in model_entry_observations),
        video_batch=video_batch,
    )


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def _plain(value: object) -> object:
    if isinstance(value, Mapping):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_plain(item) for item in value]
    return value


def _digest(value: object) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(char in "0123456789abcdef" for char in value))


def _budgeted_call(budget: PilotRunBudget, call: Callable[[], object], refusal_code: str) -> object:
    before = budget.snapshot().refusal_count
    try:
        return call()
    except Exception:
        if budget.snapshot().refusal_count == before:
            budget.record_refusal(refusal_code)
        raise


def pilot_schema_compatibility_digest() -> str:
    """Commit the exact existing authenticated persistence reader and shared ranker source."""
    repo_root = Path(__file__).resolve().parents[2]
    paths = {
        "authenticated_reader": repo_root / "experiments/persistent_local_index/video_persistence.py",
        "shared_ranker": Path(__file__).with_name("video_retrieval.py"),
    }
    source_digests: dict[str, str] = {}
    for name, path in paths.items():
        if path.is_symlink() or not path.is_file():
            raise PilotRuntimeError("PILOT_SCHEMA_COMPATIBILITY_SOURCE_UNAVAILABLE")
        source_digests[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    contract = {
        "schema_contract": "vip07.r228.synthetic-video-schema-compatibility.v1",
        "qualification_mode": "SYNTHETIC",
        "manifest_schema_id": "vip07.video-manifest.v1",
        "generation_schema_id": "vip07.video-generation.v1",
        "space_schema_id": "vip07.video-space.v1",
        "policy_schema_id": "vip07.video-policy.v1",
        "seal_schema_id": "vip07.video-seal-receipt.v1",
        "admission_schema_id": "vip07.video-admission-receipt.v1",
        "reader": "persistent_local_index.video_persistence.read_admitted_video_revision",
        "ranker": "vip_fvs.video_retrieval._score_video_window_snapshot",
        "implementation_sha256": source_digests,
    }
    return hashlib.sha256(_canonical(contract)).hexdigest()


def _load_qualification_receipt(path: str | Path, *, expected_raw_sha256: str,
                                expected_canonical_sha256: str) -> dict[str, object]:
    source = Path(path)
    if source.is_symlink() or not source.is_file():
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_PATH_INVALID")
    raw = source.read_bytes()
    if not _digest(expected_raw_sha256) or hashlib.sha256(raw).hexdigest() != expected_raw_sha256:
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_RAW_DIGEST_MISMATCH")
    try:
        receipt = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_INVALID") from exc
    if not isinstance(receipt, dict):
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_INVALID")
    if not _digest(expected_canonical_sha256) or hashlib.sha256(_canonical(receipt)).hexdigest() != expected_canonical_sha256:
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_CANONICAL_DIGEST_MISMATCH")
    if (receipt.get("schema_id") != "vip07.real-eg2-direct-modality-qualification-receipt.v2"
            or receipt.get("campaign_id") != "vip07-r223-eg2-shared-retrieval-007"
            or receipt.get("disposition") != "QUALIFIED_REAL_EG2"
            or receipt.get("is_qualified_real_eg2") is not True
            or receipt.get("is_test_double") is not False
            or receipt.get("operational_scope") != "SYNTHETIC_ONLY"
            or receipt.get("internal_model_consumption") != "NOT_OBSERVED"):
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_NOT_ACCEPTED_R223")
    predicates = receipt.get("qualification_predicates")
    if not isinstance(predicates, dict) or predicates.get("failed_predicate_ids") != []:
        raise PilotRuntimeError("PILOT_QUALIFICATION_PREDICATES_INVALID")
    inner = predicates.get("predicates")
    if not isinstance(inner, dict) or not inner or any(value is not True for value in inner.values()):
        raise PilotRuntimeError("PILOT_QUALIFICATION_PREDICATES_INVALID")
    return receipt


def _receipt_identity(receipt: Mapping[str, object], binding: EG2CandidatePrecallBinding,
                      profiles: tuple[object, object]) -> None:
    record = binding.canonical_record()
    operational = record.get("schema_id") == "vip07.eg2-operational-pilot-binding.v1"
    qualification = (record.get("operational_execution", {}).get("qualification_evidence", {})
                     if operational else {})
    expected_profiles = {
        "point_profile_fingerprint": profiles[0].profile_fingerprint,
        "video_profile_fingerprint": profiles[1].profile_fingerprint,
    }
    receipt_profiles = receipt.get("profiles")
    expected = {
        "candidate_binding_sha256": (qualification.get("historical_binding_sha256")
                                       if operational else binding.sha256),
        "model_loads": 1,
        "model_loaded": True,
        "profile_id": record["point_profile_id"],
        "profile_fingerprint": expected_profiles["point_profile_fingerprint"],
    }
    if any(receipt.get(key) != value for key, value in expected.items()):
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_IDENTITY_MISMATCH")
    if not isinstance(receipt_profiles, dict) or any(
        receipt_profiles.get(key) != value for key, value in expected_profiles.items()
    ):
        raise PilotRuntimeError("PILOT_QUALIFICATION_PROFILE_PAIR_MISMATCH")
    if any(record.get(key) != value for key, value in expected_profiles.items()):
        raise PilotRuntimeError("PILOT_BINDING_PROFILE_PAIR_MISMATCH")
    for key in (
        "model_revision", "model_inventory_sha256", "weights_sha256", "processor_digest",
        "tokenizer_inventory_sha256", "runtime_lock_sha256", "package_set_sha256",
        "lexical_interpreter_sha256", "runtime_identity", "effective_modality_config_sha256",
    ):
        # The qualification receipt's committed artifact inventory is checked against
        # the full identity in the trusted binding before the loader is entered.
        if not record.get(key):
            raise PilotRuntimeError("PILOT_BINDING_RUNTIME_IDENTITY_INCOMPLETE")
    inv = receipt.get("artifact_inventory")
    if not isinstance(inv, list) or not inv:
        raise PilotRuntimeError("PILOT_QUALIFICATION_ARTIFACT_INVENTORY_MISSING")
    observed_inventory = hashlib.sha256(_canonical(inv)).hexdigest()
    if observed_inventory != record["model_inventory_sha256"]:
        raise PilotRuntimeError("PILOT_QUALIFICATION_ARTIFACT_INVENTORY_MISMATCH")


def _operational_expected_values(record: Mapping[str, object]) -> dict[str, object]:
    """Freeze every operational binding value except release-derived claims."""
    expected = {key: value for key, value in record.items() if key != "operational_execution"}
    execution = record.get("operational_execution")
    if not isinstance(execution, Mapping):
        raise PilotRuntimeError("PILOT_OPERATIONAL_BINDING_INVALID")
    for section, fields in execution.items():
        if section == "release":
            continue
        if not isinstance(fields, Mapping):
            raise PilotRuntimeError("PILOT_OPERATIONAL_BINDING_INVALID")
        for key, value in fields.items():
            expected[f"operational_execution.{section}.{key}"] = value
    return expected


def _load_actual_pilot_runtime(
    *, binding: EG2CandidatePrecallBinding, expected_values: Mapping[str, object],
    operational_release: object, reservation_dir: str | Path, model_root: str | Path,
    binding_record: Mapping[str, object], direct_modality_identity: DirectModalityEG2Identity,
    profiles: tuple[object, object], expected_profile_fingerprints: tuple[str, str],
    expected_binding_sha256: str,
    authority: VerifiedPilotAuthority, budget: PilotRunBudget,
) -> tuple[object, object]:
    """Enter the frozen, single qualified loader under the R234 one-shot scope."""
    from . import eg2_candidate_identity, pilot_authority
    from .local_semantic import CheckedRealEG2Runtime

    if (type(operational_release) is not pilot_authority.VerifiedPilotOperationalRelease
            or type(binding) is not EG2CandidatePrecallBinding
            or type(authority) is not VerifiedPilotAuthority
            or type(budget) is not PilotRunBudget or authority.run_budget is not budget):
        raise PilotRuntimeError("PILOT_OPERATIONAL_STARTUP_PROOF_INVALID")
    execution = binding_record["operational_execution"]
    try:
        release_status = pilot_authority.verify_operational_release_snapshot(operational_release)
    except Exception as exc:
        raise PilotRuntimeError("PILOT_OPERATIONAL_STARTUP_RELEASE_UNVERIFIED") from exc
    if (execution["build_authority"].get("operation") != "BUILD"
            or execution["release"].get("test_only") is not False
            or release_status.get("test_only") is not False
            or execution["release"].get("test_only") is not release_status.get("test_only")
            or release_status.get("release_sha256") != execution["release"].get("release_sha256")
            or release_status.get("operational_scope_sha256") != execution["release"].get("operational_scope_sha256")
            or expected_values.get("schema_id") != "vip07.eg2-operational-pilot-binding.v1"):
        raise PilotRuntimeError("PILOT_OPERATIONAL_STARTUP_BINDING_INVALID")
    try:
        budget.check_runtime("before-actual-model-startup")
        _authority_runtime_identity(authority, binding_record, profiles)
        _authority_build_index_identity(authority, binding_record)
    except Exception as exc:
        budget.terminate("ACTUAL_STARTUP_AUTHORITY_INVALID")
        raise PilotRuntimeError("PILOT_OPERATIONAL_STARTUP_AUTHORITY_INVALID") from exc

    processor_observations: list[dict[str, object]] = []
    model_entry_observations: list[dict[str, object]] = []
    status_revalidator = partial(
        pilot_authority.revalidate_operational_release_status, operational_release,
    )
    consume_reservation = partial(
        pilot_authority.consume_operational_reservation,
        reservation_dir=str(reservation_dir),
    )
    telemetry_path = _stage_c_telemetry_path(operational_release)
    if telemetry_path.exists() or telemetry_path.is_symlink():
        raise PilotRuntimeError("PILOT_OPERATIONAL_TELEMETRY_ALREADY_EXISTS")
    ceilings = operational_release.payload.get("resource_ceilings")
    if not isinstance(ceilings, Mapping):
        raise PilotRuntimeError("PILOT_OPERATIONAL_RESOURCE_CEILINGS_INVALID")
    stage_limits = {
        "max_text_inputs": ceilings["max_encoded_inputs"],
        "max_image_inputs": ceilings["max_encoded_inputs"],
        "max_video_inputs": ceilings["max_encoded_inputs"],
        "max_rss_bytes": ceilings["max_rss_bytes"],
        "max_mps_driver_bytes": ceilings["max_mps_driver_bytes"],
        "max_temp_disk_bytes": ceilings["max_temp_bytes"],
        "temp_root": str(telemetry_path.parent),
    }
    for key, value in stage_limits.items():
        if key != "temp_root" and (type(value) is not int or value <= 0):
            raise PilotRuntimeError("PILOT_OPERATIONAL_RESOURCE_CEILINGS_INVALID")
    prior_telemetry = os.environ.get("VIP_FVS_STAGE_C_TELEMETRY_OUT")
    prior_limits = os.environ.get("VIP_FVS_STAGE_C_LIMITS_JSON")
    os.environ["VIP_FVS_STAGE_C_TELEMETRY_OUT"] = str(telemetry_path)
    os.environ["VIP_FVS_STAGE_C_LIMITS_JSON"] = json.dumps(
        stage_limits, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False,
    )
    try:
        point_runtime, video_runtime = _load_pilot_eg2_runtime_in_scope(
            model_root=model_root,
            binding=binding,
            status_revalidator=status_revalidator,
            consume_reservation=consume_reservation,
            loader_kwargs={
                "model_revision": str(binding_record["model_revision"]),
                "weights_sha256": str(binding_record["weights_sha256"]),
                "processor_digest": str(binding_record["processor_digest"]),
                "processor_observations_out": processor_observations,
                "artifact_inventory_sha256": str(binding_record["model_inventory_sha256"]),
                "representation_version": "direct-modality-v2",
                "direct_modality_identity": direct_modality_identity,
                "expected_profile_fingerprints": expected_profile_fingerprints,
                "precall_binding": binding,
                "expected_binding_digest": expected_binding_sha256,
                "expected_binding_values": expected_values,
                "model_entry_observations_out": model_entry_observations,
            },
        )
    except Exception as exc:
        budget.terminate("ACTUAL_STARTUP_FAILED")
        raise PilotRuntimeError("PILOT_OPERATIONAL_STARTUP_FAILED") from exc
    finally:
        if prior_telemetry is None:
            os.environ.pop("VIP_FVS_STAGE_C_TELEMETRY_OUT", None)
        else:
            os.environ["VIP_FVS_STAGE_C_TELEMETRY_OUT"] = prior_telemetry
        if prior_limits is None:
            os.environ.pop("VIP_FVS_STAGE_C_LIMITS_JSON", None)
        else:
            os.environ["VIP_FVS_STAGE_C_LIMITS_JSON"] = prior_limits
    if (type(point_runtime) is not CheckedRealEG2Runtime
            or type(video_runtime) is not CheckedRealEG2Runtime
            or point_runtime is video_runtime
            or point_runtime.is_test_double is not False
            or video_runtime.is_test_double is not False
            or point_runtime.video_encoder is not video_runtime.video_encoder):
        budget.terminate("ACTUAL_RUNTIME_PAIR_INVALID")
        raise PilotRuntimeError("PILOT_OPERATIONAL_RUNTIME_PAIR_INVALID")
    return point_runtime, video_runtime


def _authority_runtime_identity(authority: VerifiedPilotAuthority, record: Mapping[str, object],
                                profiles: tuple[object, object]) -> None:
    """Require the independently verified operation scope to pin this exact R223 runtime."""
    scope = getattr(authority, "runtime_scope", None)
    if not isinstance(scope, Mapping):
        raise PilotRuntimeError("PILOT_AUTHORITY_RUNTIME_SCOPE_MISSING")
    pair_digest = hashlib.sha256(_canonical({
        "point_profile_fingerprint": profiles[0].profile_fingerprint,
        "video_profile_fingerprint": profiles[1].profile_fingerprint,
    })).hexdigest()
    code_digest = hashlib.sha256(_canonical(record["source_implementation_digests"])).hexdigest()
    expected = {
        "representation_pair_digest": pair_digest,
        "model_inventory_digest": record["model_inventory_sha256"],
        "processor_digest": record["processor_digest"],
        "tokenizer_inventory_digest": record["tokenizer_inventory_sha256"],
        "lock_digest": record["runtime_lock_sha256"],
        "package_set_digest": record["package_set_sha256"],
        "code_identity_digest": code_digest,
    }
    if any(scope.get(key) != value for key, value in expected.items()):
        raise PilotRuntimeError("PILOT_AUTHORITY_RUNTIME_SCOPE_MISMATCH")


def _authority_index_identity(authority: VerifiedPilotAuthority, profiles: tuple[object, object]) -> None:
    scope = authority.index_scope
    if not isinstance(scope, Mapping):
        raise PilotRuntimeError("PILOT_AUTHORITY_INDEX_SCOPE_MISSING")
    if scope.get("video_profile_fingerprint") != profiles[1].profile_fingerprint:
        raise PilotRuntimeError("PILOT_AUTHORITY_INDEX_PROFILE_MISMATCH")
    if scope.get("schema_compatibility_digest") != pilot_schema_compatibility_digest():
        raise PilotRuntimeError("PILOT_AUTHORITY_SCHEMA_COMPATIBILITY_MISMATCH")
    for key in ("video_window_generation_id", "video_space_id", "admission_receipt_sha256"):
        if not _digest(scope.get(key)):
            raise PilotRuntimeError("PILOT_AUTHORITY_INDEX_SCOPE_INVALID")
    if type(scope.get("video_window_revision_id")) is not str or not scope["video_window_revision_id"]:
        raise PilotRuntimeError("PILOT_AUTHORITY_INDEX_SCOPE_INVALID")


def _authority_build_index_identity(authority: VerifiedPilotAuthority,
                                    record: Mapping[str, object]) -> None:
    """Validate pre-build index identity without requiring a future admission receipt."""
    scope = authority.index_scope
    if not isinstance(scope, Mapping):
        raise PilotRuntimeError("PILOT_AUTHORITY_INDEX_SCOPE_MISSING")
    try:
        identity = {
            "video_window_generation_id": record["video_generation_id"],
            "video_window_revision_id": record["video_revision_id"],
            "video_space_id": record["video_space_id"],
            "video_profile_fingerprint": record["video_profile_fingerprint"],
            "schema_compatibility_digest": pilot_schema_compatibility_digest(),
        }
    except KeyError as exc:
        raise PilotRuntimeError("PILOT_OPERATIONAL_BUILD_INDEX_IDENTITY_MISSING") from exc
    if any(scope.get(key) != value for key, value in identity.items()):
        raise PilotRuntimeError("PILOT_AUTHORITY_BUILD_INDEX_IDENTITY_MISMATCH")
    windows = scope.get("window_fingerprints")
    if (type(windows) not in {tuple, list} or not windows
            or any(not _digest(item) for item in windows)
            or len(windows) != len(set(windows))):
        raise PilotRuntimeError("PILOT_AUTHORITY_BUILD_WINDOW_SCOPE_INVALID")


def load_receipt_first_pilot_runtime(
    *,
    receipt_path: str | Path,
    expected_receipt_raw_sha256: str,
    expected_receipt_canonical_sha256: str,
    precall_binding: EG2CandidatePrecallBinding,
    expected_binding_sha256: str,
    direct_modality_identity: DirectModalityEG2Identity,
    expected_profile_fingerprints: tuple[str, str],
    model_root: str | Path,
    authority_verifier: Callable[[], VerifiedPilotAuthority],
    preconstruction_result: object,
    execution_mode: str,
    model_free_factory: ModelFreeRuntimeFactory | None = None,
    operational_release: object | None = None,
) -> PilotRuntime:
    """Validate pinned evidence before either model-free or operational startup."""
    actual_mode = execution_mode == "ACTUAL_PILOT"
    if execution_mode == "ACTUAL_PILOT":
        if operational_release is None:
            raise PilotRuntimeError("PILOT_OPERATIONAL_RELEASE_REQUIRED")
        from . import pilot_authority
        if type(operational_release) is not pilot_authority.VerifiedPilotOperationalRelease:
            raise PilotRuntimeError("PILOT_OPERATIONAL_RELEASE_REQUIRED")
        try:
            release_status = pilot_authority.verify_operational_release_snapshot(operational_release)
        except Exception as exc:
            raise PilotRuntimeError("PILOT_OPERATIONAL_RELEASE_UNVERIFIED") from exc
        if release_status.get("test_only") is not False:
            raise PilotRuntimeError("ACTUAL_PILOT_TEST_ONLY_RELEASE")
        if (type(precall_binding) is EG2CandidatePrecallBinding
                and release_status.get("test_only")
                != precall_binding.canonical_record().get("operational_execution", {}).get(
                    "release", {}).get("test_only")):
            raise PilotRuntimeError("PILOT_OPERATIONAL_RELEASE_CLASSIFICATION_MISMATCH")
        if operational_release.payload.get("operation") != "BUILD":
            raise PilotRuntimeError("PILOT_OPERATIONAL_BUILD_RELEASE_REQUIRED")
    elif execution_mode != "MODEL_FREE":
        raise PilotRuntimeError("PILOT_EXECUTION_MODE_INVALID")
    if actual_mode:
        if model_free_factory is not None:
            raise PilotRuntimeError("PILOT_ACTUAL_MODEL_FREE_FACTORY_FORBIDDEN")
    else:
        if type(model_free_factory) is not ModelFreeRuntimeFactory:
            raise PilotRuntimeError("PILOT_MODEL_FREE_FACTORY_REQUIRED")
        if operational_release is not None:
            raise PilotRuntimeError("PILOT_MODEL_FREE_RELEASE_MUST_BE_ABSENT")
    if type(precall_binding) is not EG2CandidatePrecallBinding:
        raise PilotRuntimeError("PILOT_PRECALL_BINDING_REQUIRED")
    if not _digest(expected_binding_sha256) or precall_binding.sha256 != expected_binding_sha256:
        raise PilotRuntimeError("PILOT_PRECALL_BINDING_DIGEST_MISMATCH")
    record = precall_binding.canonical_record()
    if actual_mode:
        if (record.get("schema_id") != "vip07.eg2-operational-pilot-binding.v1"
                or record.get("operational_scope") != "REAL_EG2_PILOT"
                or record.get("task_id") != "VIP07-R234-OPERATIONAL-LOADER-AUTHORITY-AND-PILOT-EXECUTION-BOUNDARY"):
            raise PilotRuntimeError("PILOT_OPERATIONAL_PRECALL_BINDING_REQUIRED")
        qualification = record["operational_execution"]["qualification_evidence"]
        if (qualification.get("receipt_raw_sha256") != expected_receipt_raw_sha256
                or qualification.get("receipt_canonical_sha256") != expected_receipt_canonical_sha256):
            raise PilotRuntimeError("PILOT_OPERATIONAL_QUALIFICATION_EVIDENCE_MISMATCH")
    elif (record.get("model_revision") != PINNED_EG2_MODEL_REVISION
          or record.get("operational_scope") != "SYNTHETIC_ONLY"
          or record.get("task_id") != "VIP07-R223-QUALIFICATION-PREDICATE-AND-EVIDENCE-CLOSURE"):
        raise PilotRuntimeError("PILOT_PRECALL_BINDING_NOT_R223")
    if type(direct_modality_identity) is not DirectModalityEG2Identity:
        raise PilotRuntimeError("PILOT_DIRECT_MODALITY_IDENTITY_REQUIRED")
    profiles = _build_direct_modality_eg2_profiles(direct_modality_identity)
    actual_fingerprints = tuple(profile.profile_fingerprint for profile in profiles)
    if expected_profile_fingerprints != actual_fingerprints:
        raise PilotRuntimeError("PILOT_PROFILE_FINGERPRINTS_MISMATCH")
    if (record.get("point_profile_fingerprint"), record.get("video_profile_fingerprint")) != actual_fingerprints:
        raise PilotRuntimeError("PILOT_BINDING_PROFILE_FINGERPRINTS_MISMATCH")
    receipt = _load_qualification_receipt(
        receipt_path, expected_raw_sha256=expected_receipt_raw_sha256,
        expected_canonical_sha256=expected_receipt_canonical_sha256,
    )
    _receipt_identity(receipt, precall_binding, profiles)
    if not callable(authority_verifier):
        raise PilotRuntimeError("PILOT_AUTHORITY_VERIFIER_REQUIRED")
    authority = authority_verifier()
    if actual_mode:
        from .pilot_authority import PilotBuildAuthority

        if type(authority) is not PilotBuildAuthority:
            raise PilotRuntimeError("PILOT_BUILD_PHASE_AUTHORITY_REQUIRED")
        authority = issue_runtime_authority_from_pilot_build(
            authority, precall_binding, operational_release,
            record["operational_execution"]["qualification_evidence"]["technical_identity_sha256"],
            profiles,
        )
    if (type(authority) is not VerifiedPilotAuthority
            or not authority.authority_id.strip() or not _digest(authority.authority_sha256)
            or not _digest(authority.scope_sha256)):
        raise PilotRuntimeError("PILOT_AUTHORITY_NOT_INDEPENDENTLY_VERIFIED")
    if actual_mode and authority.test_only:
        raise PilotRuntimeError("ACTUAL_PILOT_TEST_ONLY_BUILD_AUTHORITY")
    if (type(authority.run_budget) is not PilotRunBudget
            or authority.run_budget.authority_id != authority.authority_id
            or authority.run_budget.authority_sha256 != authority.authority_sha256):
        raise PilotRuntimeError("PILOT_RUN_BUDGET_AUTHORITY_MISMATCH")
    try:
        authority.run_budget.check_runtime("before-preconstruction")
    except ValueError as exc:
        raise PilotRuntimeError(str(exc)) from exc
    _budgeted_call(authority.run_budget,
                   lambda: _authority_runtime_identity(authority, record, profiles),
                   "PILOT_AUTHORITY_RUNTIME_SCOPE_REJECTED")
    if actual_mode:
        try:
            _authority_build_index_identity(authority, record)
        except Exception as exc:
            authority.run_budget.record_refusal("PILOT_AUTHORITY_BUILD_INDEX_SCOPE_REJECTED")
            raise PilotRuntimeError("PILOT_AUTHORITY_BUILD_INDEX_SCOPE_REJECTED") from exc
        if (type(preconstruction_result) is not VerifiedPilotBuildPreconstruction
                or preconstruction_result.authority_sha256 != authority.authority_sha256
                or preconstruction_result.binding_sha256 != precall_binding.sha256
                or preconstruction_result.release_sha256 != operational_release.digest
                or preconstruction_result.workload_sha256 != record["operational_execution"]["source_workload"]["workload_sha256"]):
            authority.run_budget.record_refusal("PILOT_BUILD_PRECONSTRUCTION_RESULT_INVALID")
            raise PilotRuntimeError("PILOT_BUILD_PRECONSTRUCTION_RESULT_INVALID")
    else:
        _budgeted_call(authority.run_budget,
                       lambda: _authority_index_identity(authority, profiles),
                       "PILOT_AUTHORITY_INDEX_SCOPE_REJECTED")
    if not actual_mode and (type(preconstruction_result) is not VerifiedPilotPreconstruction
                            or preconstruction_result.authority_sha256 != authority.authority_sha256):
        authority.run_budget.record_refusal("PILOT_PRECONSTRUCTION_RESULT_INVALID")
        raise PilotRuntimeError("PILOT_PRECONSTRUCTION_RESULT_INVALID")
    if not isinstance(authority.authority_id, str) or not authority.authority_id.strip():
        raise PilotRuntimeError("PILOT_AUTHORITY_NOT_INDEPENDENTLY_VERIFIED")
    if authority.run_budget.snapshot().asset_count <= 0:
        authority.run_budget.record_refusal("PILOT_RUN_BUDGET_ASSETS_NOT_BOUND")
        raise PilotRuntimeError("PILOT_RUN_BUDGET_ASSETS_NOT_BOUND")
    try:
        authority.run_budget.check_runtime("before-runtime-startup")
    except ValueError as exc:
        raise PilotRuntimeError(str(exc)) from exc
    if actual_mode:
        point_runtime, video_runtime = _load_actual_pilot_runtime(
            binding=precall_binding, expected_values=_operational_expected_values(record),
            operational_release=operational_release, reservation_dir=record[
                "operational_execution"]["source_workload"]["evidence_namespace"],
            model_root=model_root, binding_record=record, direct_modality_identity=direct_modality_identity,
            profiles=profiles, expected_profile_fingerprints=expected_profile_fingerprints,
            expected_binding_sha256=expected_binding_sha256,
            authority=authority, budget=authority.run_budget,
        )
    else:
        point_runtime, video_runtime = _budgeted_call(
            authority.run_budget,
            lambda: model_free_factory(profiles=profiles),
            "PILOT_MODEL_FREE_STARTUP_FAILED",
        )
    try:
        authority.run_budget.check_runtime("after-runtime-startup")
    except ValueError as exc:
        raise PilotRuntimeError(str(exc)) from exc
    if (point_runtime is video_runtime
            or getattr(getattr(point_runtime, "profile", None), "profile_fingerprint", None) != actual_fingerprints[0]
            or getattr(getattr(video_runtime, "profile", None), "profile_fingerprint", None) != actual_fingerprints[1]):
        raise PilotRuntimeError("PILOT_RUNTIME_WRAPPER_PAIR_MISMATCH")
    return PilotRuntime(
        point_runtime, video_runtime, authority.authority_id, authority.authority_sha256,
        expected_receipt_raw_sha256, expected_receipt_canonical_sha256,
        precall_binding.sha256, actual_fingerprints[0], actual_fingerprints[1],
        preconstruction_result,
        authority.run_budget,
        operational_binding=precall_binding if actual_mode else None,
        operational_release=operational_release if actual_mode else None,
        phase_build_authority=authority.phase_build_authority if actual_mode else None,
        stage_c_telemetry_path=(
            _stage_c_telemetry_path(operational_release) if actual_mode else None
        ),
        _seal=_PILOT_RUNTIME_SEAL,
    )


def _stage_c_telemetry_path(operational_release: object) -> Path:
    payload = getattr(operational_release, "payload", None)
    if not isinstance(payload, Mapping):
        raise PilotRuntimeError("PILOT_OPERATIONAL_EVIDENCE_NAMESPACE_INVALID")
    namespace = payload.get("evidence_namespace")
    attempt_id = payload.get("attempt_id")
    if (type(namespace) is not str or not Path(namespace).is_absolute()
            or str(Path(namespace)) != namespace or Path(namespace).is_symlink()
            or type(attempt_id) is not str or not _ATTEMPT_ID_PATTERN.fullmatch(attempt_id)):
        raise PilotRuntimeError("PILOT_OPERATIONAL_EVIDENCE_NAMESPACE_INVALID")
    return Path(namespace) / f"stage-c-telemetry-{attempt_id}.json"


__all__ = [
    "ModelFreeRuntimeFactory", "PilotRuntime", "PilotRuntimeError", "VerifiedEG2TechnicalIdentity",
    "TestOnlyOperationalFakeResult", "VerifiedPilotAuthority", "VerifiedPilotPreconstruction",
    "VerifiedPilotBuildPreconstruction",
    "issue_model_free_runtime_factory", "load_receipt_first_pilot_runtime",
    "run_test_only_operational_fake_constructor",
    "pilot_preconstruction_snapshot_digest", "verify_pilot_preconstruction",
    "verify_pilot_build_preconstruction",
    "verify_qualified_technical_identity",
]
