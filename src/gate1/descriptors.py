"""Capability descriptors and stage-specific Gate 1 provenance envelopes."""

from dataclasses import dataclass
from typing import Any

from .errors import ErrorCode, Gate1Error
from .types import ProviderStatus, StageStatus


ALLOWED_DESCRIPTOR_FIELDS = frozenset({
    "capability_id", "capability_revision", "operation", "input_modalities",
    "output_modalities", "input_mode", "canonical_space_ref",
    "canonical_representation_ref", "config_digest", "requested_model",
    "resolved_model", "model_status", "provider_family", "provider_status",
    "backend", "backend_status", "runtime", "runtime_status", "api_revision",
    "api_status", "timing_semantics", "timing_status", "validation_status",
    "provenance_refs", "fixture_kind",
})
MATERIAL_DESCRIPTOR_FIELDS = frozenset({
    "operation", "input_modalities", "output_modalities", "input_mode",
    "canonical_space_ref", "canonical_representation_ref", "config_digest",
    "requested_model", "resolved_model", "model_status", "provider_family",
    "provider_status", "backend", "backend_status", "runtime", "runtime_status",
    "api_revision", "api_status", "timing_semantics", "timing_status", "validation_status",
})
_OBS_STATUS = {"NOT_OBSERVED", "REQUESTED", "OBSERVED"}
_IDENTITY_FIELDS = {"capability_id", "capability_revision", "operation"}
_NULLABLE_STRING_FIELDS = {"requested_model", "resolved_model", "provider_family", "backend", "runtime", "api_revision", "timing_semantics"}


def _invalid(marker: str, detail: str = "") -> None:
    raise Gate1Error(ErrorCode(marker), detail)


@dataclass(frozen=True, slots=True)
class CapabilityDescriptor:
    """A closed projection of one operation-specific capability."""

    values: dict[str, Any]

    @property
    def runtime_status(self) -> str:
        return str(self.values.get("runtime_status", "NOT_OBSERVED"))

    def to_canonical_projection(self) -> dict[str, Any]:
        return dict(self.values)


@dataclass(frozen=True, slots=True)
class CommonEnvelope:
    values: dict[str, Any]

    def to_canonical_projection(self) -> dict[str, Any]:
        return dict(self.values)


class RankingEnvelope(CommonEnvelope):
    pass


class CandidateEnvelope(CommonEnvelope):
    pass


class ArmOutputEnvelope(CommonEnvelope):
    pass


class EvaluationEnvelope(CommonEnvelope):
    pass


COMMON_ENVELOPE_FIELDS = frozenset({
    "comparison_id", "protocol_id", "arm_id", "capability_ref", "source_refs",
    "revision_refs", "split_ref", "query_refs", "execution_input_refs", "run_id",
    "attempt_id", "invocation_refs", "policy_decision_refs", "output_artifact_refs",
    "stage_status", "provider_status", "coverage_refs", "failure_refs",
    "resource_observation_refs", "ranking_artifact_ref", "ranking_artifact_digest",
    "evaluation_input_refs", "report_artifact_ref",
})
_LABEL_KEYS = frozenset({"gold_label_refs", "judgment_refs", "reviewer_refs", "adjudication_refs", "label_version_ref", "labels", "judgments", "reviewers", "adjudications"})
EVALUATION_ONLY_FIELDS = frozenset({"gold_label_refs", "judgment_refs", "reviewer_refs", "adjudication_refs", "label_version_ref"})
_PRE_EVALUATION = {"ranking", "candidate", "arm_output"}
_REF_FIELDS = frozenset({"source_refs", "revision_refs", "query_refs", "execution_input_refs", "invocation_refs", "policy_decision_refs", "output_artifact_refs", "coverage_refs", "failure_refs", "resource_observation_refs", "evaluation_input_refs", "gold_label_refs", "judgment_refs", "reviewer_refs", "adjudication_refs"})


def _is_ref(value: Any) -> bool:
    return isinstance(value, dict) and len(value) == 1 and next(iter(value)) in {
        "source_occurrence_id", "source_revision_id", "split_id", "query_id",
        "artifact_id", "attempt_id", "invocation_id", "policy_decision_id",
        "capability_id", "space_id", "representation_id", "unit_id",
        "evaluation_input_id", "report_artifact_id",
    } and isinstance(next(iter(value.values())), str) and bool(next(iter(value.values())).strip())


def validate_descriptor(raw: dict[str, Any]) -> CapabilityDescriptor:
    """Validate and faithfully project a closed operation capability record."""
    if not isinstance(raw, dict):
        _invalid("INVALID_DESCRIPTOR", "expected object")
    if "space_id" in raw or "representation_id" in raw:
        _invalid("CANONICAL_SPACE_REDEFINITION")
    unknown = set(raw) - ALLOWED_DESCRIPTOR_FIELDS
    if unknown:
        _invalid("UNKNOWN_DESCRIPTOR_FIELD", ", ".join(sorted(unknown)))
    required = {"capability_id", "capability_revision", "operation", "input_modalities", "output_modalities", "config_digest", "provenance_refs"}
    required.add("fixture_kind")
    missing = required - set(raw)
    if missing:
        _invalid("MISSING_DESCRIPTOR_FIELD", ", ".join(sorted(missing)))
    if not all(isinstance(raw[k], str) and raw[k].strip() for k in ("capability_id", "capability_revision", "operation")):
        _invalid("INVALID_DESCRIPTOR_IDENTITY")
    if not isinstance(raw["fixture_kind"], str) or raw["fixture_kind"] not in {"SYNTHETIC", "OBSERVED"}:
        _invalid("INVALID_FIXTURE_KIND")
    for field in _NULLABLE_STRING_FIELDS:
        if field in raw and raw[field] is not None and (not isinstance(raw[field], str) or not raw[field].strip()):
            _invalid("INVALID_OBSERVATION_VALUE", field)
    digest = raw["config_digest"]
    if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        _invalid("INVALID_CONFIG_DIGEST")
    for field in ("input_modalities", "output_modalities"):
        modalities = raw[field]
        if not isinstance(modalities, list) or not modalities or any(
            not isinstance(item, dict) or not isinstance(item.get("modality"), str) or not item["modality"].strip()
            or ("mode" in item and (not isinstance(item["mode"], str) or item["mode"] not in {"query", "source", "context", "candidate"}))
            or (field == "input_modalities" and (not isinstance(item.get("mode"), str) or item.get("mode") not in {"query", "source", "context", "candidate"}))
            for item in modalities
        ):
            _invalid("INVALID_TAGGED_MODALITY", field)
    if "provenance_refs" in raw and (not isinstance(raw["provenance_refs"], list) or any(not _is_ref(ref) for ref in raw["provenance_refs"])):
        _invalid("INVALID_PROVENANCE_REF")
    for field in ("canonical_space_ref", "canonical_representation_ref"):
        expected_key = "space_id" if field == "canonical_space_ref" else "representation_id"
        if field in raw and (not _is_ref(raw[field]) or expected_key not in raw[field]):
            _invalid("INVALID_CANONICAL_REFERENCE", field)
    fixture = raw.get("fixture_kind")
    if fixture == "SYNTHETIC":
        # A synthetic fixture may REQUEST a model but may never assert a RESOLVED or
        # OBSERVED real-world state. Nullable declared/target fields (provider_family,
        # backend, runtime, api_revision, timing_semantics) stay permitted because the
        # framework treats them as material comparison fields; what is refused is a
        # resolved identity or an OBSERVED status, which only a real observation could
        # supply. ``requested_model`` is a request and remains permitted.
        for field in ("provider_status", "model_status", "backend_status", "runtime_status", "api_status", "timing_status", "validation_status"):
            value = raw.get(field)
            if value not in (None, "NOT_OBSERVED", "REQUESTED"):
                _invalid("SYNTHETIC_RESOLUTION_FORBIDDEN", field)
        if raw.get("resolved_model") is not None:
            _invalid("SYNTHETIC_RESOLUTION_FORBIDDEN", "resolved_model")
    for field in ("provider_status", "model_status", "backend_status", "runtime_status", "api_status", "timing_status", "validation_status"):
        if field in raw and (not isinstance(raw[field], str) or raw[field] not in _OBS_STATUS):
            _invalid("INVALID_OBSERVATION_STATUS", field)
    return CapabilityDescriptor(dict(raw))


def validate_envelope(raw: dict[str, Any], kind: str) -> CommonEnvelope:
    """Validate common lineage fields and the pre-evaluation label firewall."""
    if kind not in {*_PRE_EVALUATION, "evaluation"}:
        _invalid("INVALID_ENVELOPE_KIND", kind)
    if not isinstance(raw, dict):
        _invalid("INVALID_ENVELOPE", "expected object")
    labels = set(raw) & _LABEL_KEYS
    if kind in _PRE_EVALUATION and labels:
        _invalid("LABEL_FIELD_FORBIDDEN", ", ".join(sorted(labels)))
    downstream_fields = {"ranking_artifact_ref", "ranking_artifact_digest", "evaluation_input_refs", "report_artifact_ref"}
    allowed = (COMMON_ENVELOPE_FIELDS - downstream_fields) | (downstream_fields | EVALUATION_ONLY_FIELDS if kind == "evaluation" else frozenset())
    if set(raw) - allowed:
        _invalid("UNKNOWN_ENVELOPE_FIELD", ", ".join(sorted(set(raw) - allowed)))
    for field in _REF_FIELDS & set(raw):
        val = raw[field]
        if not isinstance(val, list) or any(not _is_ref(ref) for ref in val):
            _invalid("INVALID_TYPED_REFERENCE", field)
    for field in ("comparison_id", "protocol_id", "arm_id", "run_id", "attempt_id", "stage_status"):
        if field not in raw:
            _invalid("MISSING_ENVELOPE_FIELD", field)
        if not isinstance(raw[field], str) or not raw[field].strip():
            _invalid("INVALID_ENVELOPE_ID_OR_STATUS", field)
    if raw["stage_status"] not in {item.value for item in StageStatus}:
        _invalid("INVALID_STAGE_STATUS")
    if "provider_status" in raw and (not isinstance(raw["provider_status"], str) or raw["provider_status"] not in {item.value for item in ProviderStatus}):
        _invalid("INVALID_PROVIDER_STATUS")
    scalar_ref_fields = {"capability_ref", "split_ref", "ranking_artifact_ref", "report_artifact_ref", "label_version_ref"}
    for field in scalar_ref_fields & set(raw):
        if not _is_ref(raw[field]):
            _invalid("INVALID_TYPED_REFERENCE", field)
    expected_ref_tags = {"capability_ref": "capability_id", "split_ref": "split_id", "ranking_artifact_ref": "artifact_id", "report_artifact_ref": "report_artifact_id", "label_version_ref": "artifact_id"}
    for field, tag in expected_ref_tags.items():
        if field in raw and tag not in raw[field]:
            _invalid("INVALID_TYPED_REFERENCE", field)
    if kind == "evaluation" and not {"ranking_artifact_ref", "ranking_artifact_digest", "evaluation_input_refs"} <= set(raw):
        _invalid("EVALUATION_REQUIRES_SEALED_RANKING_AND_INPUTS")
    if kind == "evaluation" and (not _is_ref(raw["ranking_artifact_ref"]) or not _is_sha256(raw["ranking_artifact_digest"])):
        _invalid("INVALID_SEALED_RANKING_REFERENCE")
    return {"ranking": RankingEnvelope, "candidate": CandidateEnvelope, "arm_output": ArmOutputEnvelope, "evaluation": EvaluationEnvelope}[kind](dict(raw))


def _is_sha256(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)
