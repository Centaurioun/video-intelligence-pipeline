"""Shared constants, errors, digest primitives, and boundary helpers for preview receipts."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Callable, Mapping

from ._preview_auth_io import (
    ensure_within_output_root,
    read_regular_nofollow_bytes,
    reject_symlink_ancestors,
    sha256_regular_nofollow,
)


class RealPreviewReceiptError(ValueError):
    """Raised when real preview receipt verification fails closed."""


class ReceiptDurabilityError(RealPreviewReceiptError):
    """Raised when a receipt is visibly committed on disk but durability fsync failed."""

    def __init__(
        self,
        message: str,
        *,
        receipt_path: Path,
        receipt_visible: bool = True,
        durability_confirmed: bool = False,
    ) -> None:
        super().__init__(message)
        self.receipt_path = receipt_path
        self.receipt_visible = receipt_visible
        self.durability_confirmed = durability_confirmed


RealPreviewReceiptError.__module__ = "vip_fvs.real_preview_receipt"
ReceiptDurabilityError.__module__ = "vip_fvs.real_preview_receipt"

SCHEMA = "vip_fvs.real_preview_receipt.v1"
SCHEMA_V1 = "vip_fvs.real_preview_receipt.v1"
SCHEMA_V2 = "vip_fvs.real_preview_receipt.v2"
_REAL_SCHEMAS = frozenset({SCHEMA_V1, SCHEMA_V2})
SCOPE = "LOCAL_REAL_NON_PRODUCTION_PREVIEW"
FIXTURE_SCHEMA = "vip_fvs.fixture_preview_receipt.v1"
FIXTURE_SCHEMA_V1 = "vip_fvs.fixture_preview_receipt.v1"
FIXTURE_SCHEMA_V2 = "vip_fvs.fixture_preview_receipt.v2"
_FIXTURE_SCHEMAS = frozenset({FIXTURE_SCHEMA_V1, FIXTURE_SCHEMA_V2})
FIXTURE_SCOPE = "LOCAL_FIXTURE_NON_PRODUCTION_PREVIEW"

_FIELDS = {
    "schema", "receipt_id", "run_id", "attempt_id", "status", "scope",
    "source", "lifecycle", "authorization", "preview", "verifier",
    "technical_qc", "tooling", "production_eligible", "export_eligible", "NOT_OBSERVED",
}
_DIGEST_FIELDS = (
    "source_sha256", "review_bundle_digest", "decision_digest", "plan_digest",
    "placement_digest", "mapping_digest", "authorization_digest", "output_sha256",
    "source_sha256_before", "source_sha256_after", "preview_digest", "digest",
    "ffprobe_digest", "ffmpeg_digest", "configuration_digest",
)
_FORBIDDEN = {
    "gate3", "gate3_receipt", "m3", "M3", "synthetic", "synthetic_suite",
    "rendered_output", "production_claim", "visual_claim", "audio_claim", "technical_qc_claim",
}
_V1_RECEIPT_STATUSES = frozenset({"SUCCEEDED", "REFUSED", "FAILED"})
_V2_RECEIPT_STATUSES = frozenset({"SUCCEEDED", "BLOCKED", "REFUSED", "FAILED"})
_V1_ATTESTATION_STATUSES = frozenset({"PASS", "FAIL", "NOT_OBSERVED"})
_V2_ATTESTATION_STATUSES = frozenset({"PASS", "FAIL", "BLOCKED", "NOT_OBSERVED"})
_ALLOWED_RECEIPT_STATUSES = _V2_RECEIPT_STATUSES
_ALLOWED_ATTESTATION_STATUSES = _V2_ATTESTATION_STATUSES

_SOURCE_FIELDS = frozenset({
    "source_revision_id", "source_sha256", "source_byte_count", "selected_stream_index", "timebase",
})
_TIMEBASE_FIELDS = frozenset({"num", "den"})
_REAL_LIFECYCLE_FIELDS = frozenset({
    "review_bundle_ref", "review_bundle_digest", "review_bundle_dependency_digest",
    "decision_ref", "decision_digest", "plan_ref", "plan_digest",
    "placement_digest", "mapping_digest",
})
_FIXTURE_LIFECYCLE_FIELDS = {
    "decision_digest", "decision_id", "principal_kind", "fixture_scope",
    "refinement_id", "refinement_evidence_digest", "plan_ref", "plan_digest",
    "placement_digest", "mapping_digest", "plan_scope",
}
_AUTHORIZATION_FIELDS = frozenset({
    "authorization_id", "authorization_digest", "policy_identity", "scope",
})
_PREVIEW_FIELDS = frozenset({
    "output_ref", "output_sha256", "output_byte_count",
    "source_sha256_before", "source_sha256_after",
    "source_byte_count_before", "source_byte_count_after",
    "source_start_pts", "source_end_pts", "preview_digest",
})
_ATTESTATION_FIELDS = frozenset({"status", "attempt_id", "digest", "artifact_ref", "evidence_class"})
_TOOLING_FIELDS = frozenset({"ffprobe_digest", "ffmpeg_digest", "configuration_digest"})

FIXTURE_NOT_OBSERVED_REQUIRED = (
    "human editorial authority", "visual editorial suitability", "audio observation",
    "production render capability", "provider/cloud inference",
)
REAL_NOT_OBSERVED_DEFAULT = (
    "VISUALLY_OBSERVED", "AUDIO_OBSERVED",
    "provider/cloud inference", "production/export authority",
)
_HEX_DIGITS = frozenset("0123456789abcdef")


@dataclass(frozen=True)
class _SuccessArtifactRefs:
    output: Path
    verifier: Path
    technical_qc: Path


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def receipt_digest(record: Mapping[str, Any]) -> str:
    return _digest({key: record[key] for key in _FIELDS})


def fixture_receipt_digest(record: Mapping[str, Any]) -> str:
    return receipt_digest(record)


def _required_map(value: Any, keys: set[str] | frozenset[str], name: str) -> None:
    if not isinstance(value, Mapping) or set(value) != keys:
        raise ValueError(f"{name} fields mismatch")


def _is_sha256_hex(value: Any) -> bool:
    if not isinstance(value, str) or len(value) != 64:
        return False
    return _HEX_DIGITS.issuperset(value)


def _sha(value: Any, name: str) -> None:
    if not _is_sha256_hex(value):
        raise ValueError(f"{name} must be a SHA-256 digest")


def _require_non_empty_text(value: Any, message: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(message)


def _is_non_bool_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require_int_at_least(value: Any, minimum: int, message: str) -> None:
    if not _is_non_bool_int(value) or value < minimum:
        raise ValueError(message)


def _assert_receipt_digest(existing: Any, expected_digest: str, differ_message: str) -> None:
    if existing.record_digest != expected_digest:
        raise ValueError(differ_message)


def _extract_success_refs(value: Mapping[str, Any]) -> _SuccessArtifactRefs:
    output_ref = Path(value["preview"]["output_ref"])
    verifier_ref = Path(value["verifier"]["artifact_ref"])
    qc_ref = Path(value["technical_qc"]["artifact_ref"])
    if not output_ref.is_absolute():
        raise ValueError("SUCCEEDED preview output_ref must be absolute")
    if not verifier_ref.is_absolute() or not qc_ref.is_absolute():
        raise ValueError("SUCCEEDED preview attestation refs must be absolute")
    return _SuccessArtifactRefs(output=output_ref, verifier=verifier_ref, technical_qc=qc_ref)


def _measure_contained_artifacts(
    refs: _SuccessArtifactRefs,
    authorized_output_root: str | os.PathLike[str] | None,
) -> dict[str, tuple[int, str]]:
    if authorized_output_root is None:
        raise ValueError("SUCCEEDED preview authorized_output_root is required")
    measured: dict[str, tuple[int, str]] = {}
    for name, ref in (("output", refs.output), ("verifier", refs.verifier), ("technical_qc", refs.technical_qc)):
        label = f"SUCCEEDED preview {name}"
        reject_symlink_ancestors(ref, label=label)
        ensure_within_output_root(ref, authorized_output_root)
        measured[name] = sha256_regular_nofollow(ref, label=label)
    return measured


def _verify_attestation_measurements(
    value: Mapping[str, Any],
    refs: _SuccessArtifactRefs,
    measured: Mapping[str, tuple[int, str]],
) -> None:
    if refs.verifier.resolve() == refs.technical_qc.resolve():
        raise ValueError("SUCCEEDED preview verifier and technical_qc must be distinct files")
    preview = value["preview"]
    if measured["output"] != (preview["output_byte_count"], preview["output_sha256"]):
        raise ValueError("SUCCEEDED preview output digest or byte-count mismatch")
    for name in ("verifier", "technical_qc"):
        if measured[name][1] != value[name]["digest"]:
            raise ValueError(
                f"SUCCEEDED preview receipt artifact digest mismatch: {value[name]['artifact_ref']}"
            )


def _success_artifact_boundary(
    value: Mapping[str, Any],
    *,
    authorized_output_root: str | os.PathLike[str] | None = None,
) -> None:
    """Revalidate every success artifact and keep it in one output directory without following symlinks."""
    refs = _extract_success_refs(value)
    measured = _measure_contained_artifacts(refs, authorized_output_root)
    _verify_attestation_measurements(value, refs, measured)


def _scan_mapping(value: Mapping[str, Any], path: str) -> None:
    if _FORBIDDEN.intersection(value):
        raise ValueError(f"{path} contains non-preview claim")
    for key, item in value.items():
        _scan(item, f"{path}.{key}")


def _scan(value: Any, path: str = "receipt") -> None:
    if isinstance(value, Mapping):
        _scan_mapping(value, path)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _scan(item, f"{path}[{index}]")


def _allowed_statuses_for_schema(
    schema: str, *, v2_schema: str
) -> tuple[frozenset[str], frozenset[str]]:
    if schema == v2_schema:
        return _V2_RECEIPT_STATUSES, _V2_ATTESTATION_STATUSES
    return _V1_RECEIPT_STATUSES, _V1_ATTESTATION_STATUSES


def _validated_attestation_status(evidence: Mapping[str, Any], name: str) -> str:
    status = evidence.get("status")
    if not isinstance(status, str) or status not in _V2_ATTESTATION_STATUSES:
        raise ValueError(f"invalid {name} status: {status!r}")
    return status


def _resolve_preview_receipt_status(verifier_status: str, qc_status: str) -> str:
    statuses = {verifier_status, qc_status}
    if statuses == {"PASS"}:
        return "SUCCEEDED"
    if "FAIL" in statuses:
        return "FAILED"
    return "BLOCKED" if statuses & {"BLOCKED", "NOT_OBSERVED"} else "FAILED"


def load_sealed_receipt(
    path: str | os.PathLike[str],
    *,
    authorized_output_root: str | os.PathLike[str] | None,
    label: str,
    create_receipt: Callable[..., Any],
) -> Any:
    """Read, canonically verify, and construct a sealed preview receipt."""
    target = Path(path)
    if authorized_output_root is not None:
        ensure_within_output_root(target, authorized_output_root)
    raw = read_regular_nofollow_bytes(target, label=label)
    if not raw.endswith(b"\n"):
        raise ValueError(f"{label} is not canonical sealed JSON")
    record = json.loads(raw[:-1].decode("utf-8"))
    supplied = record.pop("record_digest", None)
    receipt = create_receipt(record, authorized_output_root=authorized_output_root)
    canonical_raw = _canonical({**record, "record_digest": supplied}) + b"\n"
    if supplied != receipt.record_digest or canonical_raw != raw:
        raise ValueError(f"{label} digest or canonical encoding mismatch")
    return receipt
