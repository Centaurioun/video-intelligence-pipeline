"""Dataset contracts, rights gates, judgment rubrics, and group-disjoint split checks.

Reuses canonical VIP modules:
- `gate0.split` (`relation_components`)
- `gate1.canonical_json` (`sha256_digest`)
- `gate1.contracts.types` (`EVIDENCE_CLASSES`)
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass
from fractions import Fraction
import re
from typing import Any, Literal, Mapping, Sequence

from gate0.split import relation_components
from gate1.canonical_json import sha256_digest
from gate1.contracts.types import EVIDENCE_CLASSES

from eg2_research.provenance import TemporalCoordinate

SPLIT_NAMES: frozenset[str] = frozenset({"train", "val", "test"})
RELEVANCE_STATES: frozenset[str] = frozenset(
    {"STRICT", "BROAD_ONLY", "IRRELEVANT", "UNKNOWN", "UNJUDGED"}
)
# Strictly preserve Gate-1's 5 approved assertion evidence classes.
EVIDENCE_CLASSES = EVIDENCE_CLASSES
EVIDENCE_STATUSES: frozenset[str] = frozenset(
    {
        "OBSERVED",
        "NOT_OBSERVED",
        "SYNTHETIC_ONLY",
        "SYNTHETIC_FIXTURE",
        "SYNTHETIC_DRY_RUN",
    }
)

_CONCEPT_FAMILIES = frozenset(
    {
        "static_pose",
        "dynamic_motion",
        "setting_garment",
        "non_ballet",
        "unknown",
        "object",
    }
)
_MODALITIES = frozenset({"image", "video", "audio"})
_QUERY_MODALITIES = frozenset({"image", "video", "both"})
_LANGUAGES = frozenset({"FR", "EN", "TR", "MIXED"})
_SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")


class SplitLeakageError(ValueError):
    """Raised when connected media/performer/session groups cross split boundaries."""


def _validate_opaque_id(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{field_name} must be a non-empty opaque string")
    if "/" in value or "\\" in value or value.startswith("file:") or ".." in value:
        raise ValueError(f"NON_OPAQUE_ID:{field_name}:{value!r}")


def _validate_sha256_hex(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not _SHA256_HEX_RE.fullmatch(value):
        raise ValueError(f"INVALID_SHA256:{field_name}")


def _json_safe(value: Any) -> Any:
    if isinstance(value, Fraction):
        return f"{value.numerator}/{value.denominator}"
    if isinstance(value, tuple):
        return [_json_safe(item) for item in value]
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, Mapping):
        return {str(k): _json_safe(v) for k, v in sorted(value.items())}
    if hasattr(value, "__dataclass_fields__"):
        return _json_safe(asdict(value))
    return value


@dataclass(frozen=True)
class RightsRecord:
    """Explicit copyright, training, minors-exclusion, and cloud-egress governance."""

    rights_cleared: bool
    training_cleared: bool
    cloud_transfer_cleared: bool
    minors_excluded: bool
    license_or_grant_ref: str
    pii_redacted: bool
    derived_artifact_cleared: bool | None = None
    retention_deletion_ref: str | None = None

    def __post_init__(self) -> None:
        for flag_name in (
            "rights_cleared",
            "training_cleared",
            "cloud_transfer_cleared",
            "minors_excluded",
            "pii_redacted",
        ):
            if not isinstance(getattr(self, flag_name), bool):
                raise ValueError(f"{flag_name} must be a bool")
        if not isinstance(self.license_or_grant_ref, str) or not self.license_or_grant_ref:
            raise ValueError("license_or_grant_ref must be a non-empty string")
        if self.derived_artifact_cleared is not None and not isinstance(
            self.derived_artifact_cleared, bool
        ):
            raise ValueError("derived_artifact_cleared must be a bool or None")
        if self.retention_deletion_ref is not None and (
            not isinstance(self.retention_deletion_ref, str)
            or not self.retention_deletion_ref
        ):
            raise ValueError("retention_deletion_ref must be a non-empty string or None")

    def is_training_allowed(self) -> bool:
        if self.derived_artifact_cleared is False:
            return False
        return bool(
            self.rights_cleared and self.training_cleared and self.minors_excluded
        )

    def assert_training_allowed(self) -> None:
        if not self.is_training_allowed():
            raise ValueError(
                "TRAINING_RIGHTS_DENIED: requires rights_cleared, training_cleared, and minors_excluded"
            )

    def is_cloud_transfer_allowed(self) -> bool:
        return bool(self.cloud_transfer_cleared)

    def assert_cloud_transfer_allowed(self) -> None:
        if not self.is_cloud_transfer_allowed():
            raise ValueError("CLOUD_TRANSFER_DENIED: cloud_transfer_cleared is False")


@dataclass(frozen=True)
class SampleRecord:
    """Dataset sample with opaque identity, group keys, temporal PTS, and rights."""

    sample_id: str
    source_id: str
    source_revision_sha256: str
    group_id: str
    performer_group_id: str
    session_id: str
    derived_from_asset_id: str | None
    modality: Literal["image", "video", "audio"]
    temporal: TemporalCoordinate | None
    rights: RightsRecord
    synthetic_only: bool

    def __post_init__(self) -> None:
        _validate_opaque_id(self.sample_id, "sample_id")
        _validate_opaque_id(self.source_id, "source_id")
        _validate_sha256_hex(self.source_revision_sha256, "source_revision_sha256")
        for key_name in ("group_id", "performer_group_id", "session_id"):
            val = getattr(self, key_name)
            if not isinstance(val, str) or not val:
                raise ValueError(f"{key_name} must be a non-empty string")
        if self.derived_from_asset_id is not None:
            _validate_opaque_id(self.derived_from_asset_id, "derived_from_asset_id")
        if self.modality not in _MODALITIES:
            raise ValueError(f"INVALID_MODALITY:{self.modality!r}")
        if self.modality == "video":
            if not isinstance(self.temporal, TemporalCoordinate):
                raise ValueError(
                    "VIDEO_TEMPORAL_COORDINATE_REQUIRED: video samples require TemporalCoordinate"
                )
        elif self.temporal is not None and not isinstance(
            self.temporal, TemporalCoordinate
        ):
            raise ValueError("temporal must be TemporalCoordinate or None")
        if not isinstance(self.rights, RightsRecord):
            raise ValueError("rights must be a RightsRecord")
        if not isinstance(self.synthetic_only, bool):
            raise ValueError("synthetic_only must be a bool")


@dataclass(frozen=True)
class ConceptSpec:
    """Controlled domain concept definition with multilingual aliases and hard negatives."""

    concept_id: str
    canonical_fr: str
    family: Literal[
        "static_pose",
        "dynamic_motion",
        "setting_garment",
        "non_ballet",
        "unknown",
        "object",
    ]
    en_description: str
    tr_aliases: tuple[str, ...]
    required_visible_evidence: str
    hard_negatives: tuple[str, ...]

    def __post_init__(self) -> None:
        for field_name in (
            "concept_id",
            "canonical_fr",
            "en_description",
            "required_visible_evidence",
        ):
            val = getattr(self, field_name)
            if not isinstance(val, str) or not val:
                raise ValueError(f"{field_name} must be a non-empty string")
        if self.family not in _CONCEPT_FAMILIES:
            raise ValueError(f"INVALID_CONCEPT_FAMILY:{self.family!r}")
        if not isinstance(self.tr_aliases, tuple) or not all(
            isinstance(x, str) and x for x in self.tr_aliases
        ):
            raise ValueError("tr_aliases must be a tuple of non-empty strings")
        if not isinstance(self.hard_negatives, tuple) or not all(
            isinstance(x, str) and x for x in self.hard_negatives
        ):
            raise ValueError("hard_negatives must be a tuple of non-empty strings")


@dataclass(frozen=True)
class QuerySpec:
    """Evaluation or training query with explicit language and judgment-pool status."""

    query_id: str
    text: str
    language: Literal["FR", "EN", "TR", "MIXED"]
    concept_id: str | None
    modality: Literal["image", "video", "both"]
    judged_pool_complete: bool = False
    has_positive: bool | None = None

    def __post_init__(self) -> None:
        _validate_opaque_id(self.query_id, "query_id")
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("text must be a non-empty string")
        if self.language not in _LANGUAGES:
            raise ValueError(f"INVALID_LANGUAGE:{self.language!r}")
        if self.concept_id is not None and (
            not isinstance(self.concept_id, str) or not self.concept_id
        ):
            raise ValueError("concept_id must be a non-empty string or None")
        if self.modality not in _QUERY_MODALITIES:
            raise ValueError(f"INVALID_QUERY_MODALITY:{self.modality!r}")
        if not isinstance(self.judged_pool_complete, bool):
            raise ValueError("judged_pool_complete must be a bool")
        if self.has_positive is not None and not isinstance(self.has_positive, bool):
            raise ValueError("has_positive must be a bool or None")


@dataclass(frozen=True)
class JudgmentRecord:
    """Explicit relevance judgment preserving UNKNOWN/UNJUDGED and evidence separation."""

    query_id: str
    sample_id: str
    reviewer_id: str
    relevance_state: str
    grade: int | None
    evidence_class: str | None
    evidence_status: str = "SYNTHETIC_FIXTURE"
    rubric_version: str = "v1"
    synthetic_only: bool = True
    uncertainty: str | None = None
    adjudication_ref: str | None = None

    def __post_init__(self) -> None:
        _validate_opaque_id(self.query_id, "query_id")
        _validate_opaque_id(self.sample_id, "sample_id")
        if not isinstance(self.reviewer_id, str) or not self.reviewer_id:
            raise ValueError("reviewer_id must be a non-empty string")
        if self.relevance_state not in RELEVANCE_STATES:
            raise ValueError(f"INVALID_RELEVANCE_STATE:{self.relevance_state!r}")
        if not isinstance(self.synthetic_only, bool):
            raise ValueError("synthetic_only must be a bool")
        if not isinstance(self.rubric_version, str) or not self.rubric_version:
            raise ValueError("rubric_version must be a non-empty string")
        if self.uncertainty is not None and (
            not isinstance(self.uncertainty, str) or not self.uncertainty
        ):
            raise ValueError("uncertainty must be a non-empty string or None")
        if self.adjudication_ref is not None and (
            not isinstance(self.adjudication_ref, str) or not self.adjudication_ref
        ):
            raise ValueError("adjudication_ref must be a non-empty string or None")

        if self.relevance_state in {"UNKNOWN", "UNJUDGED"}:
            if self.grade is not None:
                raise ValueError(
                    f"GRADE_FORBIDDEN_FOR_{self.relevance_state}: grade must be None"
                )
        else:
            if type(self.grade) is not int or not (0 <= self.grade <= 3):
                raise ValueError(
                    "grade must be an integer in 0..3 for STRICT/BROAD_ONLY/IRRELEVANT"
                )

        if self.evidence_status not in EVIDENCE_STATUSES:
            raise ValueError(f"INVALID_EVIDENCE_STATUS:{self.evidence_status!r}")
        if self.synthetic_only:
            if self.evidence_class is not None and self.evidence_class != "EDITORIAL_INFERENCE":
                raise ValueError(
                    "synthetic_only judgments may only use evidence_class=None or 'EDITORIAL_INFERENCE'"
                )
            if self.evidence_class is not None and self.evidence_class not in EVIDENCE_CLASSES:
                raise ValueError(f"INVALID_EVIDENCE_CLASS:{self.evidence_class!r}")
        else:
            if self.evidence_class not in EVIDENCE_CLASSES:
                raise ValueError(
                    f"NON_SYNTHETIC_REQUIRES_EVIDENCE_CLASS:{self.evidence_class!r}"
                )
            if self.evidence_status.startswith("SYNTHETIC"):
                raise ValueError(
                    f"SYNTHETIC_STATUS_FORBIDDEN_WHEN_NOT_SYNTHETIC:{self.evidence_status!r}"
                )


@dataclass(frozen=True)
class TripletRecord:
    """Contrastive triplet record with explicit split and hard-negative provenance."""

    triplet_id: str
    anchor_query: str
    concept_id: str
    positive_sample_id: str
    negative_sample_id: str
    split: Literal["train", "val", "test"]
    hard_negative_type: str

    def __post_init__(self) -> None:
        _validate_opaque_id(self.triplet_id, "triplet_id")
        if not isinstance(self.anchor_query, str) or not self.anchor_query.strip():
            raise ValueError("anchor_query must be a non-empty string")
        if not isinstance(self.concept_id, str) or not self.concept_id:
            raise ValueError("concept_id must be a non-empty string")
        _validate_opaque_id(self.positive_sample_id, "positive_sample_id")
        _validate_opaque_id(self.negative_sample_id, "negative_sample_id")
        if self.positive_sample_id == self.negative_sample_id:
            raise ValueError("positive_sample_id and negative_sample_id must differ")
        if self.split not in SPLIT_NAMES:
            raise ValueError(f"INVALID_SPLIT:{self.split!r}")
        if not isinstance(self.hard_negative_type, str) or not self.hard_negative_type:
            raise ValueError("hard_negative_type must be a non-empty string")


def validate_group_disjoint_splits(
    samples: Sequence[SampleRecord],
    split_by_sample_id: Mapping[str, str],
    *,
    required_splits: frozenset[str] = SPLIT_NAMES,
    extra_group_axes: Mapping[str, Mapping[str, str]] | None = None,
) -> dict[str, str]:
    """Fail closed if any connected leakage group spans multiple splits."""
    if not samples:
        raise SplitLeakageError("EMPTY_SAMPLE_COLLECTION")
    for split_name in required_splits:
        if split_name not in SPLIT_NAMES:
            raise ValueError(f"INVALID_REQUIRED_SPLIT:{split_name!r}")

    sample_ids: list[str] = []
    seen_ids: set[str] = set()
    by_source_id: dict[str, list[str]] = defaultdict(list)
    by_revision_sha: dict[str, list[str]] = defaultdict(list)
    by_group_id: dict[str, list[str]] = defaultdict(list)
    by_performer_group: dict[str, list[str]] = defaultdict(list)
    by_session_id: dict[str, list[str]] = defaultdict(list)
    by_derived_from: dict[str, list[str]] = defaultdict(list)

    for sample in samples:
        if sample.sample_id in seen_ids:
            raise SplitLeakageError(f"DUPLICATE_SAMPLE_ID:{sample.sample_id}")
        seen_ids.add(sample.sample_id)
        sample_ids.append(sample.sample_id)

        if sample.sample_id not in split_by_sample_id:
            raise SplitLeakageError(f"MISSING_SPLIT_ASSIGNMENT:{sample.sample_id}")
        assigned = split_by_sample_id[sample.sample_id]
        if assigned not in SPLIT_NAMES:
            raise SplitLeakageError(
                f"INVALID_SPLIT_ASSIGNMENT:{sample.sample_id}:{assigned!r}"
            )

        by_source_id[sample.source_id].append(sample.sample_id)
        by_revision_sha[sample.source_revision_sha256].append(sample.sample_id)
        by_group_id[sample.group_id].append(sample.sample_id)
        by_performer_group[sample.performer_group_id].append(sample.sample_id)
        by_session_id[sample.session_id].append(sample.sample_id)
        if sample.derived_from_asset_id is not None:
            by_derived_from[sample.derived_from_asset_id].append(sample.sample_id)

    for sid, assigned in split_by_sample_id.items():
        if sid not in seen_ids:
            raise SplitLeakageError(f"UNKNOWN_SAMPLE_IN_SPLIT_MAP:{sid}")
        if assigned not in SPLIT_NAMES:
            raise SplitLeakageError(f"INVALID_SPLIT_ASSIGNMENT:{sid}:{assigned!r}")

    extra_buckets: list[dict[str, list[str]]] = []
    if extra_group_axes is not None:
        if not isinstance(extra_group_axes, Mapping):
            raise ValueError("extra_group_axes must be a Mapping[str, Mapping[str, str]] or None")
        for axis_name, axis_map in extra_group_axes.items():
            if not isinstance(axis_name, str) or not axis_name.strip():
                raise ValueError("extra_group_axes keys must be non-empty strings")
            if not isinstance(axis_map, Mapping):
                raise ValueError(f"extra_group_axes[{axis_name!r}] must be a Mapping[str, str]")
            bucket: dict[str, list[str]] = defaultdict(list)
            for sid, group_val in axis_map.items():
                if sid not in seen_ids or group_val is None:
                    continue
                if not isinstance(group_val, str) or not group_val:
                    raise ValueError(
                        f"extra_group_axes[{axis_name!r}][{sid!r}] must be a non-empty string"
                    )
                bucket[group_val].append(sid)
            extra_buckets.append(bucket)

    edges: list[tuple[str, str]] = []
    for bucket in (
        by_source_id,
        by_revision_sha,
        by_group_id,
        by_performer_group,
        by_session_id,
        by_derived_from,
        *extra_buckets,
    ):
        for members in bucket.values():
            if len(members) > 1:
                head = members[0]
                for other in members[1:]:
                    edges.append((head, other))

    # Connect derived assets to parent sample_id or parent source_id if present.
    for sample in samples:
        parent_ref = sample.derived_from_asset_id
        if parent_ref is None:
            continue
        if parent_ref in seen_ids:
            edges.append((sample.sample_id, parent_ref))
        for source_match in by_source_id.get(parent_ref, ()):
            edges.append((sample.sample_id, source_match))

    components = relation_components(sample_ids, edges)
    for component in components:
        component_splits = {split_by_sample_id[sid] for sid in component}
        if len(component_splits) > 1:
            raise SplitLeakageError(
                f"LEAKAGE_DETECTED: connected component {component[:4]} spans splits {sorted(component_splits)}"
            )

    present_splits = {split_by_sample_id[sid] for sid in sample_ids}
    missing_required = sorted(set(required_splits) - present_splits)
    if missing_required:
        raise SplitLeakageError(f"EMPTY_REQUIRED_SPLITS:{missing_required}")

    return {sid: split_by_sample_id[sid] for sid in sample_ids}


@dataclass(frozen=True)
class DatasetBundle:
    """Complete self-contained dataset bundle for offline validation and evaluation."""

    bundle_id: str
    samples: tuple[SampleRecord, ...]
    concepts: tuple[ConceptSpec, ...]
    queries: tuple[QuerySpec, ...]
    judgments: tuple[JudgmentRecord, ...]
    triplets: tuple[TripletRecord, ...]
    split_by_sample_id: Mapping[str, str]
    synthetic_only: bool
    human_gold_accepted: bool = False


@dataclass(frozen=True)
class DatasetValidationReport:
    """Deterministic validation result and canonical digests for a DatasetBundle."""

    valid: bool
    dataset_digest: str
    split_digest: str
    sample_count: int
    group_count: int
    split_counts: Mapping[str, int]
    synthetic_only: bool
    human_gold_accepted: bool
    errors: tuple[str, ...]


def validate_dataset_bundle(
    bundle: DatasetBundle,
    *,
    require_training_rights: bool = False,
    required_splits: frozenset[str] = SPLIT_NAMES,
    extra_group_axes: Mapping[str, Mapping[str, str]] | None = None,
) -> DatasetValidationReport:
    """Validate opaque IDs, temporal PTS, rights, splits, triplets, and gold boundaries."""
    errors: list[str] = []

    if not isinstance(bundle.bundle_id, str) or not bundle.bundle_id:
        errors.append("INVALID_BUNDLE_ID")
    if not isinstance(bundle.synthetic_only, bool):
        errors.append("INVALID_SYNTHETIC_ONLY_FLAG")
    if not isinstance(bundle.human_gold_accepted, bool):
        errors.append("INVALID_HUMAN_GOLD_FLAG")

    if bundle.synthetic_only and bundle.human_gold_accepted:
        errors.append(
            "SYNTHETIC_HUMAN_GOLD_FORBIDDEN: synthetic_only=True cannot set human_gold_accepted=True"
        )

    samples_by_id: dict[str, SampleRecord] = {}
    for sample in bundle.samples:
        if sample.sample_id in samples_by_id:
            errors.append(f"DUPLICATE_SAMPLE_ID:{sample.sample_id}")
        else:
            samples_by_id[sample.sample_id] = sample
        if sample.modality == "video" and not isinstance(
            sample.temporal, TemporalCoordinate
        ):
            errors.append(f"MISSING_VIDEO_TEMPORAL_COORDINATE:{sample.sample_id}")
        if bundle.synthetic_only and not sample.synthetic_only:
            errors.append(f"NON_SYNTHETIC_SAMPLE_IN_SYNTHETIC_BUNDLE:{sample.sample_id}")
        if not bundle.synthetic_only and sample.synthetic_only:
            errors.append(f"SYNTHETIC_SAMPLE_IN_REAL_BUNDLE:{sample.sample_id}")

    try:
        validated_splits = validate_group_disjoint_splits(
            bundle.samples,
            bundle.split_by_sample_id,
            required_splits=required_splits,
            extra_group_axes=extra_group_axes,
        )
    except (SplitLeakageError, ValueError) as exc:
        errors.append(str(exc))
        validated_splits = {
            s.sample_id: bundle.split_by_sample_id.get(s.sample_id, "")
            for s in bundle.samples
        }

    if require_training_rights:
        for sample in bundle.samples:
            if validated_splits.get(sample.sample_id) == "train":
                if not sample.rights.is_training_allowed():
                    errors.append(f"TRAINING_RIGHTS_MISSING:{sample.sample_id}")
                if not bundle.synthetic_only:
                    if sample.rights.derived_artifact_cleared is not True:
                        errors.append(f"DERIVED_ARTIFACT_RIGHTS_MISSING:{sample.sample_id}")
                    if not sample.rights.retention_deletion_ref:
                        errors.append(f"RETENTION_DELETION_REF_MISSING:{sample.sample_id}")

    queries_by_id: dict[str, QuerySpec] = {}
    for query in bundle.queries:
        if query.query_id in queries_by_id:
            errors.append(f"DUPLICATE_QUERY_ID:{query.query_id}")
        else:
            queries_by_id[query.query_id] = query

    concepts_by_id: dict[str, ConceptSpec] = {}
    for concept in bundle.concepts:
        if concept.concept_id in concepts_by_id:
            errors.append(f"DUPLICATE_CONCEPT_ID:{concept.concept_id}")
        else:
            concepts_by_id[concept.concept_id] = concept

    seen_judgment_pairs: set[tuple[str, str]] = set()
    for judgment in bundle.judgments:
        pair = (judgment.query_id, judgment.sample_id)
        if pair in seen_judgment_pairs:
            errors.append(
                f"DUPLICATE_JUDGMENT_PAIR:{judgment.query_id}:{judgment.sample_id}"
            )
        else:
            seen_judgment_pairs.add(pair)
        if judgment.query_id not in queries_by_id:
            errors.append(f"JUDGMENT_UNKNOWN_QUERY:{judgment.query_id}")
        if judgment.sample_id not in samples_by_id:
            errors.append(f"JUDGMENT_UNKNOWN_SAMPLE:{judgment.sample_id}")
        if bundle.synthetic_only and not judgment.synthetic_only:
            errors.append(
                f"NON_SYNTHETIC_JUDGMENT_IN_SYNTHETIC_BUNDLE:{judgment.query_id}:{judgment.sample_id}"
            )
        if bundle.human_gold_accepted and (
            judgment.synthetic_only or judgment.evidence_class is None
        ):
            errors.append(
                f"HUMAN_GOLD_REQUIRES_OBSERVED_JUDGMENT:{judgment.query_id}:{judgment.sample_id}"
            )

    seen_triplets: set[str] = set()
    for triplet in bundle.triplets:
        if triplet.triplet_id in seen_triplets:
            errors.append(f"DUPLICATE_TRIPLET_ID:{triplet.triplet_id}")
        seen_triplets.add(triplet.triplet_id)

        if require_training_rights and triplet.split != "train":
            errors.append(
                f"NON_TRAIN_TRIPLET_IN_TRAINING_BUNDLE:{triplet.triplet_id}:{triplet.split}"
            )

        pos = samples_by_id.get(triplet.positive_sample_id)
        neg = samples_by_id.get(triplet.negative_sample_id)
        if pos is None:
            errors.append(f"TRIPLET_UNKNOWN_POSITIVE:{triplet.triplet_id}")
        else:
            pos_split = validated_splits.get(pos.sample_id)
            if pos_split != triplet.split:
                errors.append(
                    f"TRIPLET_POSITIVE_SPLIT_MISMATCH:{triplet.triplet_id}:{pos_split}!={triplet.split}"
                )
            if require_training_rights and not pos.rights.is_training_allowed():
                errors.append(
                    f"TRIPLET_POSITIVE_RIGHTS_MISSING:{triplet.triplet_id}:{pos.sample_id}"
                )
        if neg is None:
            errors.append(f"TRIPLET_UNKNOWN_NEGATIVE:{triplet.triplet_id}")
        else:
            neg_split = validated_splits.get(neg.sample_id)
            if neg_split != triplet.split:
                errors.append(
                    f"TRIPLET_NEGATIVE_SPLIT_MISMATCH:{triplet.triplet_id}:{neg_split}!={triplet.split}"
                )
            if require_training_rights and not neg.rights.is_training_allowed():
                errors.append(
                    f"TRIPLET_NEGATIVE_RIGHTS_MISSING:{triplet.triplet_id}:{neg.sample_id}"
                )

    split_counts = {
        name: sum(
            1 for s in bundle.samples if validated_splits.get(s.sample_id) == name
        )
        for name in sorted(SPLIT_NAMES)
    }
    group_count = len({s.group_id for s in bundle.samples})

    dataset_digest = sha256_digest(
        {
            "bundle_id": bundle.bundle_id,
            "samples": _json_safe(bundle.samples),
            "concepts": _json_safe(bundle.concepts),
            "queries": _json_safe(bundle.queries),
            "judgments": _json_safe(bundle.judgments),
            "triplets": _json_safe(bundle.triplets),
            "split_by_sample_id": {
                str(k): str(v)
                for k, v in sorted(bundle.split_by_sample_id.items())
            },
            "synthetic_only": bundle.synthetic_only,
            "human_gold_accepted": bundle.human_gold_accepted,
        }
    )
    split_digest = sha256_digest(
        {
            "split_by_sample_id": {
                str(k): str(v)
                for k, v in sorted(bundle.split_by_sample_id.items())
            }
        }
    )

    return DatasetValidationReport(
        valid=len(errors) == 0,
        dataset_digest=dataset_digest,
        split_digest=split_digest,
        sample_count=len(bundle.samples),
        group_count=group_count,
        split_counts=split_counts,
        synthetic_only=bundle.synthetic_only,
        human_gold_accepted=bundle.human_gold_accepted,
        errors=tuple(errors),
    )


__all__ = [
    "SPLIT_NAMES",
    "RELEVANCE_STATES",
    "EVIDENCE_CLASSES",
    "EVIDENCE_STATUSES",
    "SplitLeakageError",
    "RightsRecord",
    "SampleRecord",
    "ConceptSpec",
    "QuerySpec",
    "JudgmentRecord",
    "TripletRecord",
    "validate_group_disjoint_splits",
    "DatasetBundle",
    "DatasetValidationReport",
    "validate_dataset_bundle",
]
