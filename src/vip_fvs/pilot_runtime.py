"""Receipt-first, isolated runtime composition for an explicitly authorized pilot.

This adapter deliberately does not create authority or controlled-runtime tokens.
The caller supplies an independently verified authority decision and a pinned
R223 qualification receipt; the existing controlled loader remains the only
production construction seam.
"""
from __future__ import annotations

from ._implementation_sources import INVENTORY, PERSISTENCE, PILOT_RUNTIME

import hashlib
from pathlib import Path
from typing import Callable, Mapping

from .eg2_candidate_identity import EG2CandidatePrecallBinding
from .local_semantic import DirectModalityEG2Identity
from .pilot_authority import PilotRunBudget

from ._pilot_runtime_evidence import (
    _load_qualification_receipt,
    _operational_expected_values,
    _receipt_identity,
    pilot_preconstruction_snapshot_digest,
    verify_qualified_technical_identity,
)
from ._pilot_runtime_fake import run_test_only_operational_fake_constructor
from ._pilot_runtime_loader import (
    load_actual_pilot_runtime_impl as _load_actual_pilot_runtime_impl,
    load_receipt_first_pilot_runtime_impl as _load_receipt_first_pilot_runtime_impl,
)
from ._pilot_runtime_types import (
    ModelFreeRuntimeFactory,
    PilotRuntime,
    PilotRuntimeError,
    TestOnlyOperationalFakeResult,
    VerifiedEG2TechnicalIdentity,
    VerifiedPilotAuthority,
    VerifiedPilotBuildPreconstruction,
    VerifiedPilotPreconstruction,
    _ATTEMPT_ID_PATTERN,
    _EG2_TECHNICAL_IDENTITY_SEAL,
    _MODEL_FREE_FACTORY_SEAL,
    _ModelFreeWrapper,
    _PILOT_RUNTIME_SEAL,
    _TEST_ONLY_FAKE_CONSTRUCTOR_SCOPE_TOKEN,
    _budgeted_call,
    _canonical,
    _digest,
    _issue_verified_authority,
    _plain,
    _stage_c_telemetry_path,
    issue_model_free_runtime_factory,
)
from ._pilot_runtime_validation import (
    _authority_runtime_identity,
    issue_runtime_authority_from_pilot,
    issue_runtime_authority_from_pilot_build_impl as _issue_runtime_authority_from_pilot_build_impl,
    validate_authority_build_index_identity as _validate_authority_build_index_identity,
    validate_authority_index_identity as _validate_authority_index_identity,
    verify_pilot_build_preconstruction_impl as _verify_pilot_build_preconstruction_impl,
    verify_pilot_preconstruction,
)


def pilot_schema_compatibility_digest() -> str:
    """Commit the exact existing authenticated persistence reader, runtime and shared ranker source."""
    repo_root = Path(__file__).resolve().parents[2]
    paths = {
        "authenticated_reader": repo_root / "experiments/persistent_local_index/video_persistence.py",
        **{name: repo_root / name for name in (INVENTORY, *PERSISTENCE, *PILOT_RUNTIME)},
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


def verify_pilot_build_preconstruction(
    authority: VerifiedPilotAuthority,
    binding: EG2CandidatePrecallBinding,
    operational_release: object,
    profiles: tuple[object, object],
) -> VerifiedPilotBuildPreconstruction:
    """Validate BUILD authority before an index exists; RETRIEVAL needs a later proof."""
    return _verify_pilot_build_preconstruction_impl(
        authority, binding, operational_release, profiles, pilot_schema_compatibility_digest
    )


def issue_runtime_authority_from_pilot_build(
    authority: object,
    binding: EG2CandidatePrecallBinding,
    operational_release: object,
    technical_identity_sha256: str,
    profiles: tuple[object, object],
) -> VerifiedPilotAuthority:
    """Project one phase BUILD proof into the frozen loader contract without a second budget."""
    return _issue_runtime_authority_from_pilot_build_impl(
        authority,
        binding,
        operational_release,
        technical_identity_sha256,
        profiles,
        pilot_schema_compatibility_digest,
    )


def _authority_index_identity(
    authority: VerifiedPilotAuthority,
    profiles: tuple[object, object],
) -> None:
    _validate_authority_index_identity(authority, profiles, pilot_schema_compatibility_digest)


def _authority_build_index_identity(
    authority: VerifiedPilotAuthority,
    record: Mapping[str, object],
) -> None:
    """Validate pre-build index identity without requiring a future admission receipt."""
    _validate_authority_build_index_identity(authority, record, pilot_schema_compatibility_digest)


def _load_actual_pilot_runtime(
    *,
    binding: EG2CandidatePrecallBinding,
    expected_values: Mapping[str, object],
    operational_release: object,
    reservation_dir: str | Path,
    model_root: str | Path,
    binding_record: Mapping[str, object],
    direct_modality_identity: DirectModalityEG2Identity,
    profiles: tuple[object, object],
    expected_profile_fingerprints: tuple[str, str],
    expected_binding_sha256: str,
    authority: VerifiedPilotAuthority,
    budget: PilotRunBudget,
) -> tuple[object, object]:
    """Enter the frozen, single qualified loader under the R234 one-shot scope."""
    return _load_actual_pilot_runtime_impl(
        binding=binding,
        expected_values=expected_values,
        operational_release=operational_release,
        reservation_dir=reservation_dir,
        model_root=model_root,
        binding_record=binding_record,
        direct_modality_identity=direct_modality_identity,
        profiles=profiles,
        expected_profile_fingerprints=expected_profile_fingerprints,
        expected_binding_sha256=expected_binding_sha256,
        authority=authority,
        budget=budget,
        schema_digest_fn=pilot_schema_compatibility_digest,
    )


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
    return _load_receipt_first_pilot_runtime_impl(
        receipt_path=receipt_path,
        expected_receipt_raw_sha256=expected_receipt_raw_sha256,
        expected_receipt_canonical_sha256=expected_receipt_canonical_sha256,
        precall_binding=precall_binding,
        expected_binding_sha256=expected_binding_sha256,
        direct_modality_identity=direct_modality_identity,
        expected_profile_fingerprints=expected_profile_fingerprints,
        model_root=model_root,
        authority_verifier=authority_verifier,
        preconstruction_result=preconstruction_result,
        execution_mode=execution_mode,
        model_free_factory=model_free_factory,
        operational_release=operational_release,
        schema_digest_fn=pilot_schema_compatibility_digest,
    )


__all__ = [
    "ModelFreeRuntimeFactory",
    "PilotRuntime",
    "PilotRuntimeError",
    "VerifiedEG2TechnicalIdentity",
    "TestOnlyOperationalFakeResult",
    "VerifiedPilotAuthority",
    "VerifiedPilotPreconstruction",
    "VerifiedPilotBuildPreconstruction",
    "issue_model_free_runtime_factory",
    "load_receipt_first_pilot_runtime",
    "run_test_only_operational_fake_constructor",
    "pilot_preconstruction_snapshot_digest",
    "verify_pilot_preconstruction",
    "verify_pilot_build_preconstruction",
    "verify_qualified_technical_identity",
]
