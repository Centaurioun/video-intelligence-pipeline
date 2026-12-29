"""Digest-sealed receipt for one local REAL non-production preview.

This profile is intentionally separate from :mod:`real_receipt`, which records
preparation/editorial history.  It records only measured technical preview
evidence and never confers export, production, Gate-3, or synthetic authority.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Any, Generic, Mapping, TypeVar

from ._preview_auth_io import (
    check_fixture_evidence as _fixture_evidence_check,
    prepare_receipt_target,
    seal_preview_evidence_file,
    sha256_regular_nofollow,
    write_sealed_receipt_bytes,
)
from ._real_preview_builders import (
    FixturePreviewBuildDeps, PreviewBuildRequest, RealPreviewBuildDeps,
    compose_fixture_preview_receipt, compose_real_preview_receipt,
)
from ._real_preview_common import (
    FIXTURE_NOT_OBSERVED_REQUIRED, FIXTURE_SCHEMA, FIXTURE_SCHEMA_V1,
    FIXTURE_SCHEMA_V2, FIXTURE_SCOPE, RealPreviewReceiptError,
    ReceiptDurabilityError, SCHEMA, SCHEMA_V1, SCHEMA_V2, SCOPE,
    _ALLOWED_ATTESTATION_STATUSES, _ALLOWED_RECEIPT_STATUSES, _DIGEST_FIELDS,
    _FIELDS, _FIXTURE_LIFECYCLE_FIELDS, _FORBIDDEN, _assert_receipt_digest,
    _canonical, _digest, _required_map, _resolve_preview_receipt_status, _scan,
    _sha, _success_artifact_boundary, _validated_attestation_status,
    fixture_receipt_digest, load_sealed_receipt, receipt_digest,
)
from ._real_preview_validation import (
    validate_fixture_preview_record, validate_real_preview_record,
)
from .human_decision import load_human_decision
from .real_plan import load_real_plan
from .review_bundle import load_review_bundle

_ReceiptT = TypeVar("_ReceiptT", bound="_SealedPreviewReceipt")


def _file_sha256(path: str | os.PathLike[str]) -> str:
    _, digest = sha256_regular_nofollow(Path(path), label="preview artifact")
    return digest


class _SealedPreviewReceipt:
    """Common digest-sealed record envelope shared by disjoint preview receipt profiles."""

    _validator: Any
    _digester: Any

    def __init__(self, record: dict[str, Any], record_digest: str) -> None:
        self.record, self.record_digest = record, record_digest

    @classmethod
    def create(
        cls: type[_ReceiptT],
        record: Mapping[str, Any],
        *,
        authorized_output_root: str | os.PathLike[str] | None = None,
    ) -> _ReceiptT:
        value = cls._validator(
            record,
            authorized_output_root=authorized_output_root,
            boundary_checker=_success_artifact_boundary,
        )
        return cls(value, cls._digester(value))

    def to_record(self) -> dict[str, Any]:
        return {**self.record, "record_digest": self.record_digest}


class RealPreviewReceipt(_SealedPreviewReceipt):
    """Digest-sealed receipt for one local REAL non-production preview."""

    _validator = staticmethod(validate_real_preview_record)
    _digester = staticmethod(receipt_digest)


class FixturePreviewReceipt(_SealedPreviewReceipt):
    """Digest-sealed receipt for one generated-media fixture preview.

    This profile is disjoint from :class:`RealPreviewReceipt`: it records only
    fixture-scoped measured-technical evidence, and it can never be loaded as a
    REAL receipt (or vice versa) because schema and scope are identity-checked.
    """

    _validator = staticmethod(validate_fixture_preview_record)
    _digester = staticmethod(fixture_receipt_digest)


@dataclass(frozen=True)
class _ReceiptPersistenceProfile(Generic[_ReceiptT]):
    receipt_cls: type[_ReceiptT]
    type_error: str
    label: str
    differ_error: str
    loader_name: str
    default_root_to_parent: bool

    def load(
        self,
        path: str | os.PathLike[str],
        root: str | os.PathLike[str] | None,
    ) -> _ReceiptT:
        return load_sealed_receipt(
            path, authorized_output_root=root, label=self.label,
            create_receipt=self.receipt_cls.create,
        )


_REAL_PROFILE = _ReceiptPersistenceProfile(
    receipt_cls=RealPreviewReceipt,
    type_error="receipt must be RealPreviewReceipt",
    label="preview receipt",
    differ_error="sealed preview receipt differs",
    loader_name="load_real_preview_receipt",
    default_root_to_parent=True,
)
_FIXTURE_PROFILE = _ReceiptPersistenceProfile(
    receipt_cls=FixturePreviewReceipt,
    type_error="fixture preview receipt required",
    label="fixture preview receipt",
    differ_error="sealed fixture preview receipt differs",
    loader_name="_load_sealed_fixture_receipt",
    default_root_to_parent=False,
)


def _effective_root(
    target: Path,
    authorized_output_root: str | os.PathLike[str] | None,
    *,
    default_to_parent: bool,
) -> str | os.PathLike[str] | None:
    if authorized_output_root is not None or not default_to_parent:
        return authorized_output_root
    return target.parent


def _save_profile_receipt(
    receipt: Any,
    path: str | os.PathLike[str],
    authorized_output_root: str | os.PathLike[str] | None,
    profile: _ReceiptPersistenceProfile,
) -> Path:
    if not isinstance(receipt, profile.receipt_cls):
        raise TypeError(profile.type_error)
    target = Path(path)
    prepare_receipt_target(target, authorized_output_root)
    root = _effective_root(
        target, authorized_output_root, default_to_parent=profile.default_root_to_parent
    )
    profile.receipt_cls.create(receipt.record, authorized_output_root=root)
    loader = globals()[profile.loader_name]
    return write_sealed_receipt_bytes(
        target,
        _canonical(receipt.to_record()) + b"\n",
        verify_existing=lambda existing: _assert_receipt_digest(
            loader(existing, authorized_output_root=root),
            receipt.record_digest,
            profile.differ_error,
        ),
        durability_error_cls=ReceiptDurabilityError,
    )


def save_real_preview_receipt(
    receipt: RealPreviewReceipt,
    path: str | os.PathLike[str],
    *,
    authorized_output_root: str | os.PathLike[str] | None = None,
) -> Path:
    return _save_profile_receipt(receipt, path, authorized_output_root, _REAL_PROFILE)


def load_real_preview_receipt(
    path: str | os.PathLike[str],
    *,
    authorized_output_root: str | os.PathLike[str] | None = None,
) -> RealPreviewReceipt:
    return _REAL_PROFILE.load(path, authorized_output_root)


def _load_sealed_fixture_receipt(
    path: str | os.PathLike[str],
    *,
    authorized_output_root: str | os.PathLike[str] | None = None,
) -> FixturePreviewReceipt:
    return _FIXTURE_PROFILE.load(path, authorized_output_root)


def save_fixture_preview_receipt(
    receipt: FixturePreviewReceipt,
    path: str | os.PathLike[str],
    *,
    authorized_output_root: str | os.PathLike[str] | None = None,
) -> Path:
    return _save_profile_receipt(receipt, path, authorized_output_root, _FIXTURE_PROFILE)


def load_fixture_preview_receipt(
    path: str | os.PathLike[str],
    *,
    authorized_output_root: str | os.PathLike[str] | None = None,
) -> FixturePreviewReceipt:
    return _load_sealed_fixture_receipt(path, authorized_output_root=authorized_output_root)


def build_real_preview_receipt(
    *,
    plan_artifacts: Any,
    authorization: Any,
    preview: Any,
    verifier: Mapping[str, Any],
    technical_qc: Mapping[str, Any],
    run_id: str,
    attempt_id: str,
    plan_ref: str,
    verifier_ref: str = "verifier.json",
    technical_qc_ref: str = "technical-qc.json",
) -> RealPreviewReceipt:
    """Compose the closed preview receipt from measured chain observations."""
    request = PreviewBuildRequest(
        plan_artifacts, authorization, preview, verifier, technical_qc,
        run_id, attempt_id, plan_ref, verifier_ref, technical_qc_ref,
    )
    deps = RealPreviewBuildDeps(
        load_plan=load_real_plan,
        load_bundle=load_review_bundle,
        load_decision=load_human_decision,
        file_sha256=_file_sha256,
        create_receipt=RealPreviewReceipt.create,
    )
    return compose_real_preview_receipt(request, deps)


def build_fixture_preview_receipt(
    *,
    plan_artifacts: Any,
    authorization: Any,
    preview: Any,
    verifier: Mapping[str, Any],
    technical_qc: Mapping[str, Any],
    run_id: str,
    attempt_id: str,
    plan_ref: str,
    verifier_ref: str = "verifier.json",
    technical_qc_ref: str = "technical-qc.json",
) -> FixturePreviewReceipt:
    """Compose the sealed fixture receipt from fixture-chain observations only.

    No ReviewBundle, HumanDecisionArtifact, human provenance pin, model or
    provider reference is accepted; the lifecycle identity is the fixture
    EditorialDecision plus its MEASURED refinement evidence digest.
    """
    request = PreviewBuildRequest(
        plan_artifacts, authorization, preview, verifier, technical_qc,
        run_id, attempt_id, plan_ref, verifier_ref, technical_qc_ref,
    )
    deps = FixturePreviewBuildDeps(
        file_sha256=_file_sha256,
        create_receipt=FixturePreviewReceipt.create,
    )
    return compose_fixture_preview_receipt(request, deps)


__all__ = [
    "RealPreviewReceipt", "RealPreviewReceiptError", "ReceiptDurabilityError",
    "SCHEMA", "SCHEMA_V1", "SCHEMA_V2",
    "receipt_digest", "seal_preview_evidence_file", "save_real_preview_receipt",
    "load_real_preview_receipt", "build_real_preview_receipt",
    "FixturePreviewReceipt", "FIXTURE_SCHEMA", "FIXTURE_SCHEMA_V1",
    "FIXTURE_SCHEMA_V2", "FIXTURE_SCOPE",
    "FIXTURE_NOT_OBSERVED_REQUIRED", "fixture_receipt_digest",
    "save_fixture_preview_receipt", "load_fixture_preview_receipt",
    "build_fixture_preview_receipt",
]
