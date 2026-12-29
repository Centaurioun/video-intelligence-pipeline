"""Core sealed types, error class, and canonical helpers for pilot_runtime."""
from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import re
from types import MappingProxyType
from typing import Callable, Mapping

from .eg2_candidate_identity import EG2CandidatePrecallBinding
from .pilot_authority import PilotRunBudget


_ATTEMPT_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


class PilotRuntimeError(ValueError):
    """Raised when a receipt-first pilot runtime cannot be proven safe to load."""


def _canonical(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _plain(value: object) -> object:
    if isinstance(value, Mapping):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_plain(item) for item in value]
    return value


def _digest(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(char in "0123456789abcdef" for char in value)
    )


def _budgeted_call(
    budget: PilotRunBudget,
    call: Callable[[], object],
    refusal_code: str,
) -> object:
    before = budget.snapshot().refusal_count
    try:
        return call()
    except Exception:
        if budget.snapshot().refusal_count == before:
            budget.record_refusal(refusal_code)
        raise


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


class VerifiedPilotPreconstruction:
    """Opaque proof that exact preconstruction commitments match one authority."""

    __slots__ = ("authority_sha256", "snapshot_sha256", "scope_sha256", "_seal")
    _SEAL = object()

    def __init__(
        self,
        authority_sha256: str,
        snapshot_sha256: str,
        scope_sha256: str,
        *,
        _seal: object | None = None,
    ):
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

    __slots__ = (
        "authority_id",
        "authority_sha256",
        "scope_sha256",
        "runtime_scope",
        "index_scope",
        "run_budget",
        "test_only",
        "phase_build_authority",
    )
    _SEAL = object()

    def __init__(
        self,
        authority_id: str,
        authority_sha256: str,
        scope_sha256: str,
        *,
        runtime_scope: Mapping[str, object] | None = None,
        index_scope: Mapping[str, object] | None = None,
        run_budget: PilotRunBudget | None = None,
        test_only: bool = True,
        phase_build_authority: object | None = None,
        _seal: object | None = None,
    ):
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


def _issue_verified_authority(
    authority_id: str,
    authority_sha256: str,
    scope_sha256: str,
    runtime_scope: Mapping[str, object] | None = None,
    index_scope: Mapping[str, object] | None = None,
    run_budget: PilotRunBudget | None = None,
    *,
    test_only: bool = True,
    phase_build_authority: object | None = None,
) -> VerifiedPilotAuthority:
    """Private constructor for an independently trusted authority verifier."""
    return VerifiedPilotAuthority(
        authority_id,
        authority_sha256,
        scope_sha256,
        runtime_scope=runtime_scope,
        index_scope=index_scope,
        run_budget=run_budget,
        test_only=test_only,
        phase_build_authority=phase_build_authority,
        _seal=VerifiedPilotAuthority._SEAL,
    )


class VerifiedPilotBuildPreconstruction:
    """Verifier-issued BUILD token that does not require a not-yet-built index."""

    __slots__ = ("authority_sha256", "binding_sha256", "release_sha256", "workload_sha256", "_seal")
    _SEAL = object()

    def __init__(
        self,
        authority_sha256: str,
        binding_sha256: str,
        release_sha256: str,
        workload_sha256: str,
        *,
        _seal: object | None = None,
    ):
        if _seal is not self._SEAL:
            raise TypeError("VerifiedPilotBuildPreconstruction is verifier-issued")
        if not all(_digest(item) for item in (authority_sha256, binding_sha256, release_sha256, workload_sha256)):
            raise TypeError("verified BUILD preconstruction digests are invalid")
        for name, value in (
            ("authority_sha256", authority_sha256),
            ("binding_sha256", binding_sha256),
            ("release_sha256", release_sha256),
            ("workload_sha256", workload_sha256),
            ("_seal", self._SEAL),
        ):
            object.__setattr__(self, name, value)

    def __setattr__(self, _name: str, _value: object) -> None:
        raise AttributeError("VerifiedPilotBuildPreconstruction is immutable")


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


def _stage_c_telemetry_path(operational_release: object) -> Path:
    payload = getattr(operational_release, "payload", None)
    if not isinstance(payload, Mapping):
        raise PilotRuntimeError("PILOT_OPERATIONAL_EVIDENCE_NAMESPACE_INVALID")
    namespace = payload.get("evidence_namespace")
    attempt_id = payload.get("attempt_id")
    if type(namespace) is not str or type(attempt_id) is not str:
        raise PilotRuntimeError("PILOT_OPERATIONAL_EVIDENCE_NAMESPACE_INVALID")
    ns_path = Path(namespace)
    if not ns_path.is_absolute() or str(ns_path) != namespace or ns_path.is_symlink():
        raise PilotRuntimeError("PILOT_OPERATIONAL_EVIDENCE_NAMESPACE_INVALID")
    if not _ATTEMPT_ID_PATTERN.fullmatch(attempt_id):
        raise PilotRuntimeError("PILOT_OPERATIONAL_EVIDENCE_NAMESPACE_INVALID")
    return ns_path / f"stage-c-telemetry-{attempt_id}.json"
