"""NT5-P6-T3 retrieval metrics and paired evaluation (Ruling 078 + Ruling 079 closure)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from enum import Enum
import math
import random
from types import MappingProxyType
from typing import Mapping

from gate0.identity import digest_json
from vip_fvs.eval_contracts import (
    EvaluationDomain,
    EvalJudgmentRecord,
    EvalJudgmentRecordV2,
    JudgmentTrack,
    MetricValue,
    ObservationStatus,
    RelevanceLabel,
    VerifiedJudgmentAuthorities,
    VerifiedMovementAnnotationManifest,
    verify_judgment_authorities,
    verify_movement_annotation_manifest,
)
from vip_fvs.eval_partitions import (
    PrimaryMetricUniverse,
    VerifiedPartitionManifest,
    derive_primary_metric_universe,
    verify_partition_manifest,
)

METRIC_INPUT_SCHEMA_VERSION = "vip.eval.metric_input.v2"
EVIDENCE_METRIC_INPUT_SCHEMA_VERSION = "vip.eval.metric_input.v3"
COMPARISON_SCOPE_SCHEMA_VERSION = "vip.eval.comparison_scope.v2"
QUERY_RESULT_SCHEMA_VERSION = "vip.eval.query_metrics_result.v2"
AGGREGATE_REPORT_SCHEMA_VERSION = "vip.eval.aggregate_metrics_report.v2"
ARM_IDENTITY_SCHEMA_VERSION = "vip.eval.arm_identity.v1"


class MetricInputContract(str, Enum):
    """Explicit provenance class; the enum value binds the exact input schema."""

    LEGACY_SYNTHETIC = METRIC_INPUT_SCHEMA_VERSION
    EVIDENCE_QUALIFIED = EVIDENCE_METRIC_INPUT_SCHEMA_VERSION

    @property
    def evidence_qualified(self) -> bool:
        return self is MetricInputContract.EVIDENCE_QUALIFIED

_ACTUAL_JUDGMENT_LABELS = frozenset(
    {RelevanceLabel.STRICT, RelevanceLabel.BROAD_ONLY, RelevanceLabel.IRRELEVANT}
)


class RetrievalExecutionStatus(str, Enum):
    SUCCESS = "SUCCESS"
    SUCCESS_EXHAUSTED = "SUCCESS_EXHAUSTED"
    SUCCESS_TRUNCATED = "SUCCESS_TRUNCATED"
    FAILED = "FAILED"
    UNEXECUTED = "UNEXECUTED"


class CandidateMappingState(str, Enum):
    MAPPED = "MAPPED"
    UNMAPPED = "UNMAPPED"
    AMBIGUOUS = "AMBIGUOUS"
    INVALID_OR_INCOMPATIBLE = "INVALID_OR_INCOMPATIBLE"


class QueryPopulationClass(str, Enum):
    KNOWN_POSITIVE = "KNOWN_POSITIVE"
    CONFIRMED_NO_POSITIVE = "CONFIRMED_NO_POSITIVE"
    INSUFFICIENT_JUDGMENT = "INSUFFICIENT_JUDGMENT"


class CutoffSupportReason(str, Enum):
    SUPPORTED_PREFIX = "SUPPORTED_PREFIX"
    VERIFIED_EXHAUSTION = "VERIFIED_EXHAUSTION"
    PREFIX_TOO_SHORT = "PREFIX_TOO_SHORT"
    EXHAUSTION_UNVERIFIED = "EXHAUSTION_UNVERIFIED"
    EXECUTION_UNAVAILABLE = "EXECUTION_UNAVAILABLE"


@dataclass(frozen=True)
class RankPrefixSupport:
    """Evidence attached to a route result; depth declarations are not support."""

    emitted_candidate_count: int
    complete_prefix_length: int | None = None
    eligible_universe_digest: str | None = None
    exhaustion_verified: bool = False

    def __post_init__(self) -> None:
        if type(self.emitted_candidate_count) is not int or self.emitted_candidate_count < 0:
            raise ValueError("emitted_candidate_count must be a non-negative integer")
        if self.complete_prefix_length is not None and (
            type(self.complete_prefix_length) is not int
            or self.complete_prefix_length < 0
            or self.complete_prefix_length > self.emitted_candidate_count
        ):
            raise ValueError("complete_prefix_length must be within emitted candidate count")
        if type(self.exhaustion_verified) is not bool:
            raise TypeError("exhaustion_verified must be bool")
        if self.eligible_universe_digest is not None and (
            type(self.eligible_universe_digest) is not str
            or len(self.eligible_universe_digest) != 64
            or any(c not in "0123456789abcdef" for c in self.eligible_universe_digest)
        ):
            raise ValueError("eligible_universe_digest must be lowercase SHA-256 hex")
        if self.exhaustion_verified and self.eligible_universe_digest is None:
            raise ValueError("verified exhaustion requires eligible_universe_digest")

    def projection(self) -> dict[str, object]:
        return {
            "emitted_candidate_count": self.emitted_candidate_count,
            "complete_prefix_length": self.complete_prefix_length,
            "eligible_universe_digest": self.eligible_universe_digest,
            "exhaustion_verified": self.exhaustion_verified,
        }


@dataclass(frozen=True)
class MetricPolicy:
    policy_version: str
    k_values: tuple[int, ...] = (1, 5, 10)
    max_evaluated_depth: int = 10
    rr_cutoff: int = 10
    ndcg_cutoff: int = 10
    tie_breaking_policy: str = "upstream_score_desc_id_asc"
    duplicate_credit_policy: str = "first_occurrence_only"

    def __post_init__(self) -> None:
        if type(self.policy_version) is not str or not self.policy_version.strip():
            raise ValueError("policy_version must be non-empty")
        if (
            type(self.k_values) is not tuple
            or not self.k_values
            or any(type(k) is not int or k <= 0 for k in self.k_values)
        ):
            raise ValueError("k_values must be a non-empty tuple of positive ints")
        if type(self.max_evaluated_depth) is not int or self.max_evaluated_depth <= 0:
            raise ValueError("max_evaluated_depth must be a positive int")
        if type(self.rr_cutoff) is not int or self.rr_cutoff <= 0:
            raise ValueError("rr_cutoff must be a positive int")
        if type(self.ndcg_cutoff) is not int or self.ndcg_cutoff <= 0:
            raise ValueError("ndcg_cutoff must be a positive int")
        if max(self.k_values) > self.max_evaluated_depth:
            raise ValueError("max(k_values) cannot exceed max_evaluated_depth")
        if self.rr_cutoff > self.max_evaluated_depth:
            raise ValueError("rr_cutoff cannot exceed max_evaluated_depth")
        if self.ndcg_cutoff > self.max_evaluated_depth:
            raise ValueError("ndcg_cutoff cannot exceed max_evaluated_depth")
        if self.duplicate_credit_policy != "first_occurrence_only":
            raise ValueError("unsupported duplicate_credit_policy")

    @property
    def policy_digest(self) -> str:
        return digest_json(
            {
                "policy_version": self.policy_version,
                "k_values": list(self.k_values),
                "max_evaluated_depth": self.max_evaluated_depth,
                "rr_cutoff": self.rr_cutoff,
                "ndcg_cutoff": self.ndcg_cutoff,
                "tie_breaking_policy": self.tie_breaking_policy,
                "duplicate_credit_policy": self.duplicate_credit_policy,
            }
        )


@dataclass(frozen=True)
class ArmIdentity:
    """Stable arm label; synthetic defaults never claim a route was executed."""

    arm_id: str
    query_modality: str
    target_representation: str
    route_contract_version: str
    generation_revision: str
    semantic_space_profile_identity: str
    schema_version: str = ARM_IDENTITY_SCHEMA_VERSION

    def __post_init__(self) -> None:
        for name in ("arm_id", "query_modality", "target_representation", "route_contract_version", "generation_revision", "semantic_space_profile_identity", "schema_version"):
            value = getattr(self, name)
            if type(value) is not str or not value.strip():
                raise ValueError(f"{name} must be non-empty")
        allowed = {("TEXT", "POINT"), ("TEXT", "VIDEO_WINDOW"), ("IMAGE", "POINT"), ("VIDEO", "VIDEO_WINDOW")}
        if (self.query_modality, self.target_representation) not in allowed:
            raise ValueError("unsupported query modality / target representation pair")
        if self.schema_version != ARM_IDENTITY_SCHEMA_VERSION:
            raise ValueError("unsupported arm identity schema")

    def projection(self) -> dict[str, str]:
        return {"schema_version": self.schema_version, "arm_id": self.arm_id,
                "query_modality": self.query_modality, "target_representation": self.target_representation,
                "route_contract_version": self.route_contract_version, "generation_revision": self.generation_revision,
                "semantic_space_profile_identity": self.semantic_space_profile_identity}


@dataclass(frozen=True)
class RankedCandidate:
    rank: int
    movement_instance_id: str | None
    mapping_state: CandidateMappingState = CandidateMappingState.MAPPED

    def __post_init__(self) -> None:
        if type(self.rank) is not int or self.rank <= 0:
            raise ValueError("rank must be a positive integer (bool rejected)")
        if not isinstance(self.mapping_state, CandidateMappingState):
            raise TypeError("mapping_state must be CandidateMappingState")
        if self.mapping_state == CandidateMappingState.INVALID_OR_INCOMPATIBLE:
            raise ValueError("INVALID_OR_INCOMPATIBLE candidate refuses scoring")
        if self.mapping_state == CandidateMappingState.MAPPED:
            if type(self.movement_instance_id) is not str or not self.movement_instance_id.strip():
                raise ValueError("MAPPED candidate requires movement_instance_id")


@dataclass(frozen=True)
class ComparisonScope:
    """Immutable, versioned comparison-scope contract (F79-04)."""

    evaluation_case_id: str
    evaluation_domain: EvaluationDomain
    track: JudgmentTrack
    annotation_version: str
    judgment_manifest_id: str
    gallery_universe_digest: str
    frozen_pool_digest: str
    case_relevance_digest: str
    policy_digest: str
    partition_class: str = "PRIMARY"
    schema_version: str = COMPARISON_SCOPE_SCHEMA_VERSION
    arm_identity: ArmIdentity = ArmIdentity("synthetic-contract", "TEXT", "POINT", "synthetic.v1", "fixture.v1", "synthetic-space")
    evaluation_id: str = ""
    partition_manifest_id: str = ""
    partition_commitment: str = ""
    annotation_identity_schema: str = ""
    annotation_commitment: str = ""
    query_population_commitment: str = ""
    ordered_query_ids: tuple[str, ...] = ()
    ordered_gallery_ids: tuple[str, ...] = ()
    ordered_pool_membership: tuple[str, ...] = ()
    judgment_manifest_schema: str = ""
    judgment_content_commitment: str = ""
    component_leakage_assignment_commitment: str = ""

    def population_projection(self) -> dict[str, object]:
        """Evaluation-wide scope; query-specific judgment authority is excluded."""
        p = self.shared_projection()
        for key in ("evaluation_case_id", "frozen_pool_digest", "ordered_pool_membership",
                    "judgment_manifest_id", "judgment_manifest_schema",
                    "judgment_content_commitment"):
            p.pop(key, None)
        return p

    def query_case_projection(self) -> dict[str, object]:
        return {
            "evaluation_case_id": self.evaluation_case_id,
            "judgment_manifest_id": self.judgment_manifest_id,
            "judgment_manifest_schema": self.judgment_manifest_schema,
            "judgment_content_commitment": self.judgment_content_commitment,
            "frozen_pool_digest": self.frozen_pool_digest,
            "ordered_pool_membership": list(self.ordered_pool_membership),
            "case_relevance_digest": self.case_relevance_digest,
        }

    def shared_projection(self) -> dict[str, object]:
        """Scope shared across arms; arm identity remains a separate commitment."""
        return {
            "schema_version": self.schema_version,
            "evaluation_id": self.evaluation_id,
            "evaluation_domain": self.evaluation_domain.value,
            "track": self.track.value,
            "annotation_version": self.annotation_version,
            "annotation_identity_schema": self.annotation_identity_schema,
            "annotation_commitment": self.annotation_commitment,
            "partition_manifest_id": self.partition_manifest_id,
            "partition_commitment": self.partition_commitment,
            "query_population_commitment": self.query_population_commitment,
            "ordered_query_ids": list(self.ordered_query_ids),
            "gallery_universe_digest": self.gallery_universe_digest,
            "ordered_gallery_ids": list(self.ordered_gallery_ids),
            "frozen_pool_digest": self.frozen_pool_digest,
            "ordered_pool_membership": list(self.ordered_pool_membership),
            "judgment_manifest_id": self.judgment_manifest_id,
            "judgment_manifest_schema": self.judgment_manifest_schema,
            "judgment_content_commitment": self.judgment_content_commitment,
            "policy_digest": self.policy_digest,
            "partition_class": self.partition_class,
            "component_leakage_assignment_commitment": self.component_leakage_assignment_commitment,
        }


@dataclass(frozen=True)
class MetricAuthorityBinding:
    """Token-backed T1/T2 authorities and independent roots consumed by Task5."""

    verified_partition: VerifiedPartitionManifest
    expected_partition_input_commitment: str
    expected_partition_commitment: str
    verified_annotation: VerifiedMovementAnnotationManifest
    expected_annotation_commitment: str
    primary_metric_universe: PrimaryMetricUniverse | None
    verified_judgment_authorities: tuple[VerifiedJudgmentAuthorities, ...]
    judgment_expected_commitments: tuple[tuple[str, str], ...]

    def __post_init__(self) -> None:
        if not isinstance(self.verified_partition, VerifiedPartitionManifest):
            raise TypeError("verified_partition must be VerifiedPartitionManifest")
        if not isinstance(self.verified_annotation, VerifiedMovementAnnotationManifest):
            raise TypeError("verified_annotation must be VerifiedMovementAnnotationManifest")
        if type(self.verified_judgment_authorities) is not tuple or any(
            not isinstance(a, VerifiedJudgmentAuthorities) for a in self.verified_judgment_authorities
        ):
            raise TypeError("verified_judgment_authorities must be a tuple of verified authorities")
        if type(self.judgment_expected_commitments) is not tuple or any(
            type(pair) is not tuple or len(pair) != 2 for pair in self.judgment_expected_commitments
        ):
            raise TypeError("judgment_expected_commitments must be ordered manifest/pool root pairs")


def _reverify_metric_authority_binding(binding: MetricAuthorityBinding) -> tuple[object, object, PrimaryMetricUniverse, tuple[VerifiedJudgmentAuthorities, ...]]:
    partition = verify_partition_manifest(binding.verified_partition.manifest,
        expected_input_commitment=binding.expected_partition_input_commitment,
        expected_manifest_digest=binding.expected_partition_commitment)
    annotation = verify_movement_annotation_manifest(binding.verified_annotation.manifest,
        expected_manifest_digest=binding.expected_annotation_commitment)
    universe = derive_primary_metric_universe(partition, annotation)
    if binding.primary_metric_universe is not None and binding.primary_metric_universe != universe:
        raise ValueError("supplied primary metric universe differs from freshly derived universe")
    if len(binding.verified_judgment_authorities) != len(binding.judgment_expected_commitments):
        raise ValueError("judgment authorities and independent roots differ in length")
    checked = []
    for authority, (expected_manifest, expected_pool) in zip(
        binding.verified_judgment_authorities, binding.judgment_expected_commitments
    ):
        value = verify_judgment_authorities(authority.records, authority.manifest, authority.pool,
            expected_manifest_commitment=expected_manifest, expected_pool_commitment=expected_pool)
        if value is None:
            raise ValueError("judgment authority failed independent verification")
        checked.append(value)
    return partition, annotation, universe, tuple(checked)


@dataclass(frozen=True)
class QueryMetricInput:
    evaluation_case_id: str
    query_id: str
    track: JudgmentTrack
    evaluation_domain: EvaluationDomain
    annotation_version: str
    judgment_manifest_id: str
    gallery_universe: frozenset[str]
    frozen_judgment_pool: frozenset[str]
    judgments: tuple[EvalJudgmentRecord, ...]
    submitted_ranking: tuple[RankedCandidate, ...]
    execution_status: RetrievalExecutionStatus
    declared_ranking_depth: int
    policy: MetricPolicy
    partition_class: str = "PRIMARY"
    schema_version: str = METRIC_INPUT_SCHEMA_VERSION
    rank_prefix_support: RankPrefixSupport | None = None
    eligible_universe_digest: str | None = None
    arm_identity: ArmIdentity | None = None
    evaluation_id: str = "synthetic-evaluation"
    partition_manifest_id: str = "synthetic-partition"
    expected_partition_commitment: str = ""
    verified_partition_commitment: str = ""
    annotation_identity_schema: str = "synthetic-annotation-identity.v1"
    expected_annotation_commitment: str = ""
    verified_annotation_commitment: str = ""
    query_population_commitment: str = ""
    ordered_query_ids: tuple[str, ...] = ()
    ordered_gallery_ids: tuple[str, ...] = ()
    ordered_pool_membership: tuple[str, ...] = ()
    judgment_manifest_schema: str = "vip.eval.judgment_manifest.v1"
    judgment_content_commitment: str = ""
    component_leakage_assignment_commitment: str = ""
    authority_binding: "MetricAuthorityBinding | None" = None

    def __post_init__(self) -> None:
        if self.evaluation_domain != EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION:
            raise ValueError("QueryMetricInput requires EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION")
        if not isinstance(self.track, JudgmentTrack):
            raise TypeError("track must be JudgmentTrack")
        if not isinstance(self.execution_status, RetrievalExecutionStatus):
            raise TypeError("execution_status must be RetrievalExecutionStatus")
        if type(self.gallery_universe) is not frozenset:
            raise TypeError("gallery_universe must be frozenset")
        if type(self.frozen_judgment_pool) is not frozenset:
            raise TypeError("frozen_judgment_pool must be frozenset")
        if type(self.judgments) is not tuple or type(self.submitted_ranking) is not tuple:
            raise TypeError("judgments and submitted_ranking must be immutable tuples")
        if type(self.declared_ranking_depth) is not int or self.declared_ranking_depth < 0:
            raise ValueError("declared_ranking_depth must be a non-negative integer")
        if not isinstance(self.policy, MetricPolicy):
            raise TypeError("policy must be MetricPolicy")
        if self.schema_version not in (METRIC_INPUT_SCHEMA_VERSION, EVIDENCE_METRIC_INPUT_SCHEMA_VERSION):
            raise ValueError("unsupported metric input schema")
        if self.arm_identity is None:
            object.__setattr__(self, "arm_identity", ArmIdentity("synthetic-contract", "TEXT", "POINT", "synthetic.v1", "fixture.v1", "synthetic-space"))
        elif not isinstance(self.arm_identity, ArmIdentity):
            raise TypeError("arm_identity must be ArmIdentity")
        if self.schema_version == EVIDENCE_METRIC_INPUT_SCHEMA_VERSION and not isinstance(self.rank_prefix_support, RankPrefixSupport):
            raise ValueError("evidence-qualified metric input requires RankPrefixSupport")
        if self.schema_version == EVIDENCE_METRIC_INPUT_SCHEMA_VERSION and (
            type(self.eligible_universe_digest) is not str
            or len(self.eligible_universe_digest) != 64
            or any(c not in "0123456789abcdef" for c in self.eligible_universe_digest)
        ):
            raise ValueError("evidence-qualified metric input requires eligible_universe_digest")
        if (
            self.schema_version == EVIDENCE_METRIC_INPUT_SCHEMA_VERSION
            and self.rank_prefix_support is not None
            and self.rank_prefix_support.eligible_universe_digest != self.eligible_universe_digest
        ):
            raise ValueError("rank-prefix receipt must bind the committed eligible universe")
        if self.schema_version == METRIC_INPUT_SCHEMA_VERSION and self.rank_prefix_support is not None:
            raise ValueError("legacy metric input cannot carry evidence-qualified support")
        if self.rank_prefix_support is not None and self.rank_prefix_support.emitted_candidate_count != len(self.submitted_ranking):
            raise ValueError("emitted_candidate_count must match submitted ranking length")
        if (
            self.rank_prefix_support is not None
            and self.rank_prefix_support.exhaustion_verified
            and self.rank_prefix_support.eligible_universe_digest != self.eligible_universe_digest
        ):
            raise ValueError("exhaustion receipt must match the committed eligible universe")
        if not self.frozen_judgment_pool.issubset(self.gallery_universe):
            raise ValueError("frozen_judgment_pool must be a subset of gallery_universe")

        # These are external authority roots supplied by the caller. Never synthesize
        # expected roots from the metric input being verified.
        if self.schema_version == EVIDENCE_METRIC_INPUT_SCHEMA_VERSION:
            if self.authority_binding is not None:
                self._bind_verified_authorities()
            for name in ("evaluation_id", "partition_manifest_id", "annotation_identity_schema", "judgment_manifest_schema"):
                if type(getattr(self, name)) is not str or not getattr(self, name).strip():
                    raise ValueError(f"{name} must be non-empty")
            for name in ("expected_partition_commitment", "verified_partition_commitment",
                         "expected_annotation_commitment", "verified_annotation_commitment",
                         "query_population_commitment", "judgment_content_commitment",
                         "component_leakage_assignment_commitment"):
                value = getattr(self, name)
                if type(value) is not str or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
                    raise ValueError(f"{name} must be lowercase SHA-256 hex")
            if self.expected_partition_commitment != self.verified_partition_commitment:
                raise ValueError("independently expected partition commitment mismatch")
            if self.expected_annotation_commitment != self.verified_annotation_commitment:
                raise ValueError("independently expected annotation commitment mismatch")
            if type(self.ordered_query_ids) is not tuple or not self.ordered_query_ids or len(set(self.ordered_query_ids)) != len(self.ordered_query_ids) or self.query_id not in self.ordered_query_ids:
                raise ValueError("ordered_query_ids must be unique and include query_id")
            if self.authority_binding is None and digest_json(list(self.ordered_query_ids)) != self.query_population_commitment:
                raise ValueError("query population commitment mismatch")
            if type(self.ordered_gallery_ids) is not tuple or set(self.ordered_gallery_ids) != set(self.gallery_universe) or len(set(self.ordered_gallery_ids)) != len(self.ordered_gallery_ids):
                raise ValueError("ordered_gallery_ids must exactly match gallery_universe")
            if type(self.ordered_pool_membership) is not tuple or set(self.ordered_pool_membership) != set(self.frozen_judgment_pool) or len(set(self.ordered_pool_membership)) != len(self.ordered_pool_membership):
                raise ValueError("ordered_pool_membership must exactly match frozen_judgment_pool")
            if digest_json(list(self.ordered_gallery_ids)) != digest_json(sorted(self.gallery_universe)):
                raise ValueError("gallery commitment mismatch")
            if digest_json(list(self.ordered_pool_membership)) != digest_json(sorted(self.frozen_judgment_pool)):
                raise ValueError("frozen pool commitment mismatch")

        seen_mid: set[str] = set()
        for j in self.judgments:
            if not isinstance(j, EvalJudgmentRecord):
                raise TypeError("judgments must contain EvalJudgmentRecord")
            if (
                j.query_id != self.query_id
                or j.track != self.track
                or j.evaluation_domain != self.evaluation_domain
                or j.annotation_version != self.annotation_version
                or j.manifest_id != self.judgment_manifest_id
            ):
                raise ValueError("judgment record mismatch with QueryMetricInput")
            if j.movement_instance_id not in self.frozen_judgment_pool:
                raise ValueError(f"judgment {j.movement_instance_id} is outside frozen_judgment_pool")
            if j.movement_instance_id in seen_mid:
                raise ValueError(f"duplicate judgment for {j.movement_instance_id}")
            seen_mid.add(j.movement_instance_id)

        expected_rank = 1
        for rc in self.submitted_ranking:
            if not isinstance(rc, RankedCandidate):
                raise TypeError("submitted_ranking must contain RankedCandidate")
            if rc.rank != expected_rank:
                raise ValueError("submitted_ranking must have contiguous ranks starting at 1")
            if rc.mapping_state == CandidateMappingState.MAPPED and rc.movement_instance_id not in self.gallery_universe:
                raise ValueError(f"mapped candidate {rc.movement_instance_id} is outside gallery_universe")
            expected_rank += 1

    @property
    def input_commitment(self) -> str:
        body = {
            "schema_version": self.schema_version,
            "evaluation_case_id": self.evaluation_case_id,
            "query_id": self.query_id,
            "track": self.track.value,
            "evaluation_domain": self.evaluation_domain.value,
            "annotation_version": self.annotation_version,
            "judgment_manifest_id": self.judgment_manifest_id,
            "gallery_universe": sorted(self.gallery_universe),
            "frozen_judgment_pool": sorted(self.frozen_judgment_pool),
            "judgments": [j.judgment_digest for j in sorted(self.judgments, key=lambda x: x.movement_instance_id)],
            "submitted_ranking": [
                {"rank": r.rank, "mid": r.movement_instance_id, "state": r.mapping_state.value}
                for r in self.submitted_ranking
            ],
            "execution_status": self.execution_status.value,
            "declared_ranking_depth": self.declared_ranking_depth,
            "partition_class": self.partition_class,
            "policy_digest": self.policy.policy_digest,
            "arm_identity": self.arm_identity.projection(),
            "rank_prefix_support": self.rank_prefix_support.projection() if self.rank_prefix_support else None,
            "eligible_universe_digest": self.eligible_universe_digest,
            "scope_authorities": self.comparison_scope.shared_projection(),
        }
        return digest_json(body)

    @property
    def comparison_scope(self) -> ComparisonScope:
        return ComparisonScope(
            evaluation_case_id=self.evaluation_case_id,
            evaluation_domain=self.evaluation_domain,
            track=self.track,
            annotation_version=self.annotation_version,
            judgment_manifest_id=self.judgment_manifest_id,
            gallery_universe_digest=digest_json(sorted(self.gallery_universe)),
            frozen_pool_digest=digest_json(sorted(self.frozen_judgment_pool)),
            case_relevance_digest=digest_json(
                [
                    {"mid": j.movement_instance_id, "rel": j.relevance.value}
                    for j in sorted(self.judgments, key=lambda x: x.movement_instance_id)
                ]
            ),
            policy_digest=self.policy.policy_digest,
            partition_class=self.partition_class,
            arm_identity=self.arm_identity,
            evaluation_id=self.evaluation_id,
            partition_manifest_id=self.partition_manifest_id,
            partition_commitment=self.verified_partition_commitment or self.expected_partition_commitment,
            annotation_identity_schema=self.annotation_identity_schema,
            annotation_commitment=self.verified_annotation_commitment or self.expected_annotation_commitment,
            query_population_commitment=self.query_population_commitment,
            ordered_query_ids=self.ordered_query_ids,
            ordered_gallery_ids=self.ordered_gallery_ids,
            ordered_pool_membership=self.ordered_pool_membership,
            judgment_manifest_schema=self.judgment_manifest_schema,
            judgment_content_commitment=self.judgment_content_commitment,
            component_leakage_assignment_commitment=self.component_leakage_assignment_commitment,
        )

    def _bind_verified_authorities(self) -> None:
        binding = self.authority_binding
        if not isinstance(binding, MetricAuthorityBinding):
            raise ValueError("evidence-qualified metric input requires verified authority binding")
        verified_partition = verify_partition_manifest(
            binding.verified_partition.manifest,
            expected_input_commitment=binding.expected_partition_input_commitment,
            expected_manifest_digest=binding.expected_partition_commitment,
        )
        verified_annotation = verify_movement_annotation_manifest(
            binding.verified_annotation.manifest,
            expected_manifest_digest=binding.expected_annotation_commitment,
        )
        derived = derive_primary_metric_universe(verified_partition, verified_annotation)
        if binding.primary_metric_universe is not None and binding.primary_metric_universe != derived:
            raise ValueError("supplied primary metric universe differs from freshly derived universe")
        partition = verified_partition.manifest
        query_asset_ids = partition.primary_query_ids
        query_entries = {e.asset_id: e for e in derived.crosswalk.entries if e.role.value == "QUERY"}
        if (len(query_entries) != len(query_asset_ids) or set(query_entries) != set(query_asset_ids)
                or any(e.disposition.value != "MAPPED" or len(e.movement_instance_ids) != 1
                       for e in query_entries.values())):
            raise ValueError("each primary query asset requires exactly one MAPPED crosswalk entry")
        if query_asset_ids != tuple(a.pool.query_id for a in binding.verified_judgment_authorities):
            raise ValueError("judgment query population must exactly match ordered primary query asset IDs")
        if len(binding.judgment_expected_commitments) != len(query_asset_ids):
            raise ValueError("expected judgment authority roots must cover the complete query population")
        checked_authorities: list[VerifiedJudgmentAuthorities] = []
        for authority, (expected_manifest, expected_pool) in zip(
            binding.verified_judgment_authorities, binding.judgment_expected_commitments
        ):
            checked = verify_judgment_authorities(
                authority.records, authority.manifest, authority.pool,
                expected_manifest_commitment=expected_manifest,
                expected_pool_commitment=expected_pool,
            )
            if checked is None:
                raise ValueError("judgment authority failed independent verification")
            checked_authorities.append(checked)
        query_index = query_asset_ids.index(self.query_id) if self.query_id in query_asset_ids else -1
        if query_index < 0:
            raise ValueError("query_id must be a primary query asset ID")
        current_authority = checked_authorities[query_index]
        if self.judgments != current_authority.records:
            raise ValueError("metric judgments must be the verified records for this query")
        if tuple(sorted(self.frozen_judgment_pool)) != current_authority.pool.eligible_movement_instance_ids:
            raise ValueError("metric pool differs from verified query pool")
        if tuple(sorted(self.gallery_universe)) != derived.gallery_movement_instance_ids:
            raise ValueError("metric gallery differs from derived primary gallery universe")
        if (current_authority.pool.gallery_universe_id != digest_json(list(derived.gallery_movement_instance_ids))
                or not set(current_authority.pool.eligible_movement_instance_ids).issubset(derived.gallery_movement_instance_ids)):
            raise ValueError("verified judgment pool is bound to an incompatible gallery")
        if self.evaluation_id != current_authority.manifest.evaluation_id:
            raise ValueError("evaluation identity differs from verified judgment authority")
        if current_authority.manifest.annotation_identity != verified_annotation.manifest.annotation_manifest_version:
            raise ValueError("judgment authority annotation identity differs from verified annotation")
        if (current_authority.manifest.ordered_query_ids != (self.query_id,)
                or any(a.manifest.evaluation_id != self.evaluation_id for a in checked_authorities)
                or any(a.manifest.ordered_query_ids != (asset,) for asset, a in zip(query_asset_ids, checked_authorities))):
            raise ValueError("ordered query-specific judgment manifests do not exactly cover primary query population")
        components = dict(partition.asset_to_component)
        component_commitment = digest_json({"schema_version": partition.schema_version,
            "partition_commitment": verified_partition.commitment,
            "asset_to_component": dict(sorted(components.items()))})
        authority_commitments = [
            {"query_asset_id": asset, "judgment_manifest_commitment": a.manifest_commitment,
             "frozen_pool_commitment": a.pool_commitment}
            for asset, a in zip(query_asset_ids, checked_authorities)
        ]
        # Replace caller-copied scope values with values derived from verified content.
        assignments = {
            "expected_partition_commitment": binding.expected_partition_commitment,
            "verified_partition_commitment": verified_partition.commitment,
            "partition_manifest_id": verified_partition.manifest.manifest_digest,
            "expected_annotation_commitment": binding.expected_annotation_commitment,
            "verified_annotation_commitment": verified_annotation.commitment,
            "annotation_identity_schema": verified_annotation.manifest.schema_version,
            "ordered_query_ids": query_asset_ids,
            "query_population_commitment": digest_json({"partition": verified_partition.commitment,
                "annotation": verified_annotation.commitment, "query_asset_ids": list(query_asset_ids),
                "judgment_authorities": authority_commitments}),
            "ordered_gallery_ids": derived.gallery_movement_instance_ids,
            "ordered_pool_membership": current_authority.pool.eligible_movement_instance_ids,
            "judgment_manifest_schema": current_authority.manifest.schema_version,
            "judgment_content_commitment": current_authority.manifest_commitment,
            "component_leakage_assignment_commitment": component_commitment,
        }
        for name, value in assignments.items():
            object.__setattr__(self, name, value)


def verify_metric_input_commitment(validated_input: QueryMetricInput, *, expected_commitment: str) -> bool:
    if not isinstance(validated_input, QueryMetricInput):
        return False
    return validated_input.input_commitment == expected_commitment


@dataclass(frozen=True)
class QueryMetricsResult:
    evaluation_case_id: str
    query_id: str
    track: JudgmentTrack
    comparison_scope: ComparisonScope
    execution_status: RetrievalExecutionStatus
    strict_population: QueryPopulationClass
    broad_population: QueryPopulationClass
    strict_precision_at: Mapping[int, MetricValue]
    broad_precision_at: Mapping[int, MetricValue]
    strict_pooled_recall_at: Mapping[int, MetricValue]
    broad_pooled_recall_at: Mapping[int, MetricValue]
    strict_exhaustive_recall_at: Mapping[int, MetricValue]
    broad_exhaustive_recall_at: Mapping[int, MetricValue]
    strict_rr: MetricValue
    broad_rr: MetricValue
    pooled_ndcg_at_10: MetricValue
    exhaustive_ndcg_at_10: MetricValue
    retrieved_judgment_coverage: float | None
    unknown_rank_coverage: float | None
    pool_judgment_coverage: float | None
    gallery_judgment_coverage: float | None
    actually_judged_rank_count: int
    explicit_unknown_rank_count: int
    missing_judgment_rank_count: int
    duplicate_hit_count: int
    unmapped_rank_count: int
    ambiguous_rank_count: int
    emitted_candidate_count: int
    unique_movement_count: int
    rank_cutoff_support: Mapping[int, CutoffSupportReason]
    validated_input_commitment: str = ""
    schema_version: str = QUERY_RESULT_SCHEMA_VERSION
    authority_binding: MetricAuthorityBinding | None = None
    authority_binding_required: bool = False
    input_contract: MetricInputContract | None = None
    result_integrity_commitment: str = ""

    def __post_init__(self) -> None:
        if self.schema_version != QUERY_RESULT_SCHEMA_VERSION:
            raise ValueError("unsupported query result schema")
        if not isinstance(self.input_contract, MetricInputContract):
            raise ValueError("query result requires explicit originating input contract")
        if self.authority_binding_required != self.input_contract.evidence_qualified:
            raise ValueError("query result authority classification disagrees with originating input schema")
        if not self.input_contract.evidence_qualified and self.authority_binding is not None:
            raise ValueError("legacy query result cannot carry evidence authority binding")


def _not_observed_map(k_values: tuple[int, ...]) -> Mapping[int, MetricValue]:
    return MappingProxyType({k: MetricValue(ObservationStatus.NOT_OBSERVED, None) for k in k_values})


def compute_query_metrics(
    validated_input: QueryMetricInput,
    *,
    policy: MetricPolicy,
    expected_input_commitment: str,
) -> QueryMetricsResult:
    """Pure function computing UNKNOWN-preserving, duplicate-credit-once query metrics."""
    if not isinstance(validated_input, QueryMetricInput):
        raise TypeError("validated_input must be QueryMetricInput")
    if policy != validated_input.policy:
        raise ValueError("calculation policy must match committed input policy")
    if type(expected_input_commitment) is not str or not verify_metric_input_commitment(
        validated_input, expected_commitment=expected_input_commitment
    ):
        raise ValueError("metric input commitment mismatch")

    judgments_by_mid = {j.movement_instance_id: j.relevance for j in validated_input.judgments}
    actually_judged_mids = {mid for mid, rel in judgments_by_mid.items() if rel in _ACTUAL_JUDGMENT_LABELS}
    strict_positives = {mid for mid, rel in judgments_by_mid.items() if rel == RelevanceLabel.STRICT}
    broad_positives = {
        mid for mid, rel in judgments_by_mid.items() if rel in (RelevanceLabel.STRICT, RelevanceLabel.BROAD_ONLY)
    }

    # F79-01: Only STRICT/BROAD_ONLY/IRRELEVANT establish completed judgment
    gallery_complete = len(validated_input.gallery_universe) > 0 and validated_input.gallery_universe.issubset(
        actually_judged_mids
    )

    def _pop(pos_set: set[str]) -> QueryPopulationClass:
        if len(pos_set) > 0:
            return QueryPopulationClass.KNOWN_POSITIVE
        if gallery_complete:
            return QueryPopulationClass.CONFIRMED_NO_POSITIVE
        return QueryPopulationClass.INSUFFICIENT_JUDGMENT

    strict_pop = _pop(strict_positives)
    broad_pop = _pop(broad_positives)

    pool_cov = (
        len(actually_judged_mids & validated_input.frozen_judgment_pool) / len(validated_input.frozen_judgment_pool)
        if validated_input.frozen_judgment_pool
        else None
    )
    gal_cov = (
        len(actually_judged_mids & validated_input.gallery_universe) / len(validated_input.gallery_universe)
        if validated_input.gallery_universe
        else None
    )

    if validated_input.execution_status in (RetrievalExecutionStatus.FAILED, RetrievalExecutionStatus.UNEXECUTED):
        no_k = _not_observed_map(policy.k_values)
        no_v = MetricValue(ObservationStatus.NOT_OBSERVED, None)
        result = QueryMetricsResult(
            evaluation_case_id=validated_input.evaluation_case_id,
            query_id=validated_input.query_id,
            track=validated_input.track,
            comparison_scope=validated_input.comparison_scope,
            execution_status=validated_input.execution_status,
            strict_population=strict_pop,
            broad_population=broad_pop,
            strict_precision_at=no_k,
            broad_precision_at=no_k,
            strict_pooled_recall_at=no_k,
            broad_pooled_recall_at=no_k,
            strict_exhaustive_recall_at=no_k,
            broad_exhaustive_recall_at=no_k,
            strict_rr=no_v,
            broad_rr=no_v,
            pooled_ndcg_at_10=no_v,
            exhaustive_ndcg_at_10=no_v,
            retrieved_judgment_coverage=None,
            unknown_rank_coverage=None,
            pool_judgment_coverage=pool_cov,
            gallery_judgment_coverage=gal_cov,
            actually_judged_rank_count=0,
            explicit_unknown_rank_count=0,
            missing_judgment_rank_count=0,
            duplicate_hit_count=0,
            unmapped_rank_count=0,
            ambiguous_rank_count=0,
            emitted_candidate_count=len(validated_input.submitted_ranking),
            unique_movement_count=len({r.movement_instance_id for r in validated_input.submitted_ranking if r.movement_instance_id is not None}),
            rank_cutoff_support=MappingProxyType({k: CutoffSupportReason.EXECUTION_UNAVAILABLE for k in sorted(set(policy.k_values) | {policy.rr_cutoff, policy.ndcg_cutoff})}),
            validated_input_commitment=validated_input.input_commitment,
            authority_binding=validated_input.authority_binding,
            authority_binding_required=validated_input.schema_version == EVIDENCE_METRIC_INPUT_SCHEMA_VERSION,
            input_contract=(MetricInputContract.EVIDENCE_QUALIFIED if validated_input.schema_version == EVIDENCE_METRIC_INPUT_SCHEMA_VERSION else MetricInputContract.LEGACY_SYNTHETIC),
        )
        object.__setattr__(result, "result_integrity_commitment", query_metrics_result_commitment(result))
        return result

    seen_mids: set[str] = set()
    dup_count = 0
    unmapped_count = 0
    ambiguous_count = 0
    judged_ranks = 0
    explicit_unknown_ranks = 0
    missing_judgment_ranks = 0
    credited_strict_ranks: list[int] = []
    credited_broad_ranks: list[int] = []
    dcg_10 = 0.0

    for rc in validated_input.submitted_ranking:
        if rc.mapping_state == CandidateMappingState.UNMAPPED:
            unmapped_count += 1
            continue
        if rc.mapping_state == CandidateMappingState.AMBIGUOUS:
            ambiguous_count += 1
            continue
        mid = rc.movement_instance_id
        assert mid is not None
        rel = judgments_by_mid.get(mid)
        if rel in _ACTUAL_JUDGMENT_LABELS:
            judged_ranks += 1
        elif rel == RelevanceLabel.UNKNOWN:
            explicit_unknown_ranks += 1
        else:
            missing_judgment_ranks += 1

        if mid in seen_mids:
            dup_count += 1
            continue
        seen_mids.add(mid)

        if rel == RelevanceLabel.STRICT:
            credited_strict_ranks.append(rc.rank)
            credited_broad_ranks.append(rc.rank)
            if rc.rank <= policy.ndcg_cutoff:
                dcg_10 += 3.0 / math.log2(rc.rank + 1)
        elif rel == RelevanceLabel.BROAD_ONLY:
            credited_broad_ranks.append(rc.rank)
            if rc.rank <= policy.ndcg_cutoff:
                dcg_10 += 1.0 / math.log2(rc.rank + 1)

    n_ret = len(validated_input.submitted_ranking)
    ret_cov = judged_ranks / n_ret if n_ret > 0 else None
    unk_cov = explicit_unknown_ranks / n_ret if n_ret > 0 else None

    is_evidence_qualified = validated_input.schema_version == EVIDENCE_METRIC_INPUT_SCHEMA_VERSION
    is_truncated = validated_input.execution_status == RetrievalExecutionStatus.SUCCESS_TRUNCATED
    avail_depth = validated_input.declared_ranking_depth if is_truncated else policy.max_evaluated_depth

    def cutoff_reason(cutoff: int) -> CutoffSupportReason:
        if not is_evidence_qualified:
            return CutoffSupportReason.SUPPORTED_PREFIX
        if validated_input.execution_status in (RetrievalExecutionStatus.FAILED, RetrievalExecutionStatus.UNEXECUTED):
            return CutoffSupportReason.EXECUTION_UNAVAILABLE
        support = validated_input.rank_prefix_support
        assert support is not None
        if support.complete_prefix_length is not None and support.complete_prefix_length >= cutoff:
            return CutoffSupportReason.SUPPORTED_PREFIX
        if (
            validated_input.execution_status == RetrievalExecutionStatus.SUCCESS_EXHAUSTED
            and support.exhaustion_verified
            and support.eligible_universe_digest == validated_input.eligible_universe_digest
        ):
            return CutoffSupportReason.VERIFIED_EXHAUSTION
        if validated_input.execution_status == RetrievalExecutionStatus.SUCCESS_EXHAUSTED:
            return CutoffSupportReason.EXHAUSTION_UNVERIFIED
        return CutoffSupportReason.PREFIX_TOO_SHORT

    s_p: dict[int, MetricValue] = {}
    b_p: dict[int, MetricValue] = {}
    s_pr: dict[int, MetricValue] = {}
    b_pr: dict[int, MetricValue] = {}
    s_er: dict[int, MetricValue] = {}
    b_er: dict[int, MetricValue] = {}
    cutoff_support: dict[int, CutoffSupportReason] = {
        k: cutoff_reason(k) for k in sorted(set(policy.k_values) | {policy.rr_cutoff, policy.ndcg_cutoff})
    }

    for k in policy.k_values:
        reason = cutoff_support[k]
        if (is_evidence_qualified and reason not in (CutoffSupportReason.SUPPORTED_PREFIX, CutoffSupportReason.VERIFIED_EXHAUSTION)) or (not is_evidence_qualified and is_truncated and k > avail_depth):
            no_v = MetricValue(ObservationStatus.NOT_OBSERVED, None)
            s_p[k] = no_v
            b_p[k] = no_v
            s_pr[k] = no_v
            b_pr[k] = no_v
            s_er[k] = no_v
            b_er[k] = no_v
            continue
        s_hits = sum(1 for r in credited_strict_ranks if r <= k)
        b_hits = sum(1 for r in credited_broad_ranks if r <= k)
        s_p[k] = MetricValue(ObservationStatus.OBSERVED, s_hits / k) if strict_positives else MetricValue(ObservationStatus.NOT_OBSERVED, None)
        b_p[k] = MetricValue(ObservationStatus.OBSERVED, b_hits / k) if broad_positives else MetricValue(ObservationStatus.NOT_OBSERVED, None)
        s_pr[k] = MetricValue(ObservationStatus.OBSERVED, s_hits / len(strict_positives)) if strict_positives else MetricValue(ObservationStatus.NOT_OBSERVED, None)
        b_pr[k] = MetricValue(ObservationStatus.OBSERVED, b_hits / len(broad_positives)) if broad_positives else MetricValue(ObservationStatus.NOT_OBSERVED, None)
        s_er[k] = MetricValue(ObservationStatus.OBSERVED, s_hits / len(strict_positives)) if (gallery_complete and strict_positives) else MetricValue(ObservationStatus.NOT_OBSERVED, None)
        b_er[k] = MetricValue(ObservationStatus.OBSERVED, b_hits / len(broad_positives)) if (gallery_complete and broad_positives) else MetricValue(ObservationStatus.NOT_OBSERVED, None)

    rr_s_hits = [r for r in credited_strict_ranks if r <= policy.rr_cutoff]
    rr_b_hits = [r for r in credited_broad_ranks if r <= policy.rr_cutoff]
    rr_supported = cutoff_reason(policy.rr_cutoff) in (CutoffSupportReason.SUPPORTED_PREFIX, CutoffSupportReason.VERIFIED_EXHAUSTION)
    if (is_evidence_qualified and not rr_supported) or (not is_evidence_qualified and is_truncated and avail_depth < policy.rr_cutoff):
        s_rr = MetricValue(ObservationStatus.NOT_OBSERVED, None)
        b_rr = MetricValue(ObservationStatus.NOT_OBSERVED, None)
    else:
        s_rr = (
            MetricValue(ObservationStatus.OBSERVED, 1.0 / rr_s_hits[0])
            if rr_s_hits
            else (MetricValue(ObservationStatus.OBSERVED, 0.0) if strict_positives else MetricValue(ObservationStatus.NOT_OBSERVED, None))
        )
        b_rr = (
            MetricValue(ObservationStatus.OBSERVED, 1.0 / rr_b_hits[0])
            if rr_b_hits
            else (MetricValue(ObservationStatus.OBSERVED, 0.0) if broad_positives else MetricValue(ObservationStatus.NOT_OBSERVED, None))
        )

    grades = sorted(
        [2 if rel == RelevanceLabel.STRICT else 1 for rel in judgments_by_mid.values() if rel in (RelevanceLabel.STRICT, RelevanceLabel.BROAD_ONLY)],
        reverse=True,
    )[: policy.ndcg_cutoff]
    idcg_10 = sum(((2 ** g) - 1) / math.log2(idx + 2) for idx, g in enumerate(grades))
    ndcg_supported = cutoff_reason(policy.ndcg_cutoff) in (CutoffSupportReason.SUPPORTED_PREFIX, CutoffSupportReason.VERIFIED_EXHAUSTION)
    if (is_evidence_qualified and not ndcg_supported) or (not is_evidence_qualified and is_truncated and avail_depth < policy.ndcg_cutoff):
        pooled_ndcg = MetricValue(ObservationStatus.NOT_OBSERVED, None)
        exh_ndcg = MetricValue(ObservationStatus.NOT_OBSERVED, None)
    else:
        pooled_ndcg = MetricValue(ObservationStatus.OBSERVED, dcg_10 / idcg_10) if idcg_10 > 0 else MetricValue(ObservationStatus.NOT_OBSERVED, None)
        exh_ndcg = pooled_ndcg if gallery_complete else MetricValue(ObservationStatus.NOT_OBSERVED, None)

    result = QueryMetricsResult(
        evaluation_case_id=validated_input.evaluation_case_id,
        query_id=validated_input.query_id,
        track=validated_input.track,
        comparison_scope=validated_input.comparison_scope,
        execution_status=validated_input.execution_status,
        strict_population=strict_pop,
        broad_population=broad_pop,
        strict_precision_at=MappingProxyType(s_p),
        broad_precision_at=MappingProxyType(b_p),
        strict_pooled_recall_at=MappingProxyType(s_pr),
        broad_pooled_recall_at=MappingProxyType(b_pr),
        strict_exhaustive_recall_at=MappingProxyType(s_er),
        broad_exhaustive_recall_at=MappingProxyType(b_er),
        strict_rr=s_rr,
        broad_rr=b_rr,
        pooled_ndcg_at_10=pooled_ndcg,
        exhaustive_ndcg_at_10=exh_ndcg,
        retrieved_judgment_coverage=ret_cov,
        unknown_rank_coverage=unk_cov,
        pool_judgment_coverage=pool_cov,
        gallery_judgment_coverage=gal_cov,
        actually_judged_rank_count=judged_ranks,
        explicit_unknown_rank_count=explicit_unknown_ranks,
        missing_judgment_rank_count=missing_judgment_ranks,
        duplicate_hit_count=dup_count,
        unmapped_rank_count=unmapped_count,
        ambiguous_rank_count=ambiguous_count,
        emitted_candidate_count=n_ret,
        unique_movement_count=len({r.movement_instance_id for r in validated_input.submitted_ranking if r.movement_instance_id is not None}),
        rank_cutoff_support=MappingProxyType(cutoff_support),
        validated_input_commitment=validated_input.input_commitment,
        authority_binding=validated_input.authority_binding,
        authority_binding_required=validated_input.schema_version == EVIDENCE_METRIC_INPUT_SCHEMA_VERSION,
        input_contract=(MetricInputContract.EVIDENCE_QUALIFIED if validated_input.schema_version == EVIDENCE_METRIC_INPUT_SCHEMA_VERSION else MetricInputContract.LEGACY_SYNTHETIC),
    )
    object.__setattr__(result, "result_integrity_commitment", query_metrics_result_commitment(result))
    return result


@dataclass(frozen=True)
class AggregateMetricSummary:
    """Numerator/denominator accounting for one aggregate metric."""

    numerator: float
    denominator: int
    observed_count: int
    unobserved_count: int
    unobserved_reasons: Mapping[str, int]
    value: MetricValue


@dataclass(frozen=True)
class AggregateMetricsReport:
    total_queries: int
    observed_strict_rr_count: int
    observed_broad_rr_count: int
    unobserved_strict_rr_count: int
    strict_known_positive_count: int
    strict_confirmed_no_positive_count: int
    strict_insufficient_judgment_count: int
    strict_mrr: MetricValue
    broad_mrr: MetricValue
    schema_version: str = AGGREGATE_REPORT_SCHEMA_VERSION
    ordered_query_commitments: tuple[str, ...] = ()
    population_counts: Mapping[str, int] = MappingProxyType({})
    metric_summaries: Mapping[str, AggregateMetricSummary] = MappingProxyType({})
    report_commitment: str = ""
    shared_scope_projection: Mapping[str, object] = MappingProxyType({})
    arm_identity_projection: Mapping[str, str] = MappingProxyType({})


def _result_projection(r: QueryMetricsResult) -> dict[str, object]:
    def metric(v: MetricValue) -> dict[str, object]:
        return {"status": v.status.value, "value": v.value}

    def metric_map(values: Mapping[int, MetricValue]) -> dict[str, object]:
        return {str(k): metric(v) for k, v in sorted(values.items())}

    return {
        "evaluation_case_id": r.evaluation_case_id, "query_id": r.query_id,
        "schema_version": r.schema_version,
        "input_contract": r.input_contract.value if r.input_contract else None,
        "authority_binding_required": r.authority_binding_required,
        "validated_input_commitment": r.validated_input_commitment,
        "track": r.track.value, "scope": {
            "evaluation_case_id": r.comparison_scope.evaluation_case_id,
            "evaluation_domain": r.comparison_scope.evaluation_domain.value,
            "track": r.comparison_scope.track.value,
            "annotation_version": r.comparison_scope.annotation_version,
            "judgment_manifest_id": r.comparison_scope.judgment_manifest_id,
            "gallery_universe_digest": r.comparison_scope.gallery_universe_digest,
            "frozen_pool_digest": r.comparison_scope.frozen_pool_digest,
            "case_relevance_digest": r.comparison_scope.case_relevance_digest,
            "policy_digest": r.comparison_scope.policy_digest,
            "partition_class": r.comparison_scope.partition_class,
            "schema_version": r.comparison_scope.schema_version,
            "arm_identity": r.comparison_scope.arm_identity.projection(),
            **r.comparison_scope.shared_projection(),
        },
        "query_case_authority": r.comparison_scope.query_case_projection(),
        "execution_status": r.execution_status.value,
        "strict_population": r.strict_population.value, "broad_population": r.broad_population.value,
        "strict_precision_at": metric_map(r.strict_precision_at), "broad_precision_at": metric_map(r.broad_precision_at),
        "strict_pooled_recall_at": metric_map(r.strict_pooled_recall_at), "broad_pooled_recall_at": metric_map(r.broad_pooled_recall_at),
        "strict_exhaustive_recall_at": metric_map(r.strict_exhaustive_recall_at), "broad_exhaustive_recall_at": metric_map(r.broad_exhaustive_recall_at),
        "strict_rr": metric(r.strict_rr), "broad_rr": metric(r.broad_rr),
        "pooled_ndcg_at_10": metric(r.pooled_ndcg_at_10), "exhaustive_ndcg_at_10": metric(r.exhaustive_ndcg_at_10),
        "coverage": [r.retrieved_judgment_coverage, r.unknown_rank_coverage, r.pool_judgment_coverage, r.gallery_judgment_coverage],
        "counts": [r.actually_judged_rank_count, r.explicit_unknown_rank_count, r.missing_judgment_rank_count,
                   r.duplicate_hit_count, r.unmapped_rank_count, r.ambiguous_rank_count, r.emitted_candidate_count, r.unique_movement_count],
        "cutoff_support": {str(k): v.value for k, v in sorted(r.rank_cutoff_support.items())},
    }


def _aggregate_projection(report: AggregateMetricsReport) -> dict[str, object]:
    return {
        "schema_version": report.schema_version,
        "shared_scope": dict(report.shared_scope_projection),
        "arm_identity": dict(report.arm_identity_projection),
        "ordered_query_commitments": list(report.ordered_query_commitments),
        "population_counts": dict(sorted(report.population_counts.items())),
        "metric_summaries": {
            name: {"numerator": item.numerator, "denominator": item.denominator,
                   "observed_count": item.observed_count, "unobserved_count": item.unobserved_count,
                   "unobserved_reasons": dict(sorted(item.unobserved_reasons.items())),
                   "value": {"status": item.value.status.value, "value": item.value.value}}
            for name, item in sorted(report.metric_summaries.items())
        },
        "total_queries": report.total_queries,
        "observed_strict_rr_count": report.observed_strict_rr_count,
        "observed_broad_rr_count": report.observed_broad_rr_count,
        "unobserved_strict_rr_count": report.unobserved_strict_rr_count,
        "strict_known_positive_count": report.strict_known_positive_count,
        "strict_confirmed_no_positive_count": report.strict_confirmed_no_positive_count,
        "strict_insufficient_judgment_count": report.strict_insufficient_judgment_count,
        "strict_mrr": [report.strict_mrr.status.value, report.strict_mrr.value],
        "broad_mrr": [report.broad_mrr.status.value, report.broad_mrr.value],
    }


def query_metrics_result_commitment(result: QueryMetricsResult) -> str:
    """Canonical query-result digest, excluding any stored digest field."""
    if not isinstance(result, QueryMetricsResult):
        raise TypeError("result must be QueryMetricsResult")
    return digest_json(_result_projection(result))


def verify_query_metrics_result(result: QueryMetricsResult, *, expected_commitment: str) -> bool:
    """Compare a recomputed query-result digest with an independently held root."""
    return (isinstance(result, QueryMetricsResult) and type(expected_commitment) is str
            and result.result_integrity_commitment == expected_commitment
            and query_metrics_result_commitment(result) == expected_commitment)


def verify_aggregate_report(report: AggregateMetricsReport, *, expected_commitment: str) -> bool:
    """Verify report content against a separately held expected digest."""
    return (
        isinstance(report, AggregateMetricsReport)
        and type(expected_commitment) is str
        and report.report_commitment == expected_commitment
        and digest_json(_aggregate_projection(report)) == expected_commitment
    )


def aggregate_query_metrics(results: tuple[QueryMetricsResult, ...]) -> AggregateMetricsReport:
    if results:
        if any(not r.result_integrity_commitment or query_metrics_result_commitment(r) != r.result_integrity_commitment for r in results):
            raise ValueError("aggregate query result integrity mismatch (incompatible metric scopes or verified authority content)")
        ref_scope = results[0].comparison_scope
        contracts = tuple(r.input_contract for r in results)
        if any(not isinstance(contract, MetricInputContract) for contract in contracts):
            raise ValueError("aggregate results require explicit originating input schema classification")
        if len(set(contracts)) != 1:
            raise ValueError("aggregate cannot mix legacy and evidence-qualified input schemas")
        authority_bound = contracts[0] is MetricInputContract.EVIDENCE_QUALIFIED
        if any(r.authority_binding_required != authority_bound or (r.authority_binding is not None) != authority_bound for r in results):
            raise ValueError("aggregate authority classification is inconsistent with originating input schema")
        if authority_bound:
            expected_ids = ref_scope.ordered_query_ids
            for result in results:
                binding = result.authority_binding
                if not result.authority_binding_required or binding is None:
                    raise ValueError("authority-bound aggregate requires verified authority for every query result")
                partition, annotation, universe, authorities = _reverify_metric_authority_binding(binding)
                ids = partition.manifest.primary_query_ids
                authority_commitments = [
                    {"query_asset_id": asset, "judgment_manifest_commitment": authority.manifest_commitment,
                     "frozen_pool_commitment": authority.pool_commitment}
                    for asset, authority in zip(ids, authorities)
                ]
                pop_commitment = digest_json({"partition": partition.commitment,
                    "annotation": annotation.commitment, "query_asset_ids": list(ids),
                    "judgment_authorities": authority_commitments})
                scope = result.comparison_scope
                if result.query_id in ids:
                    current = authorities[ids.index(result.query_id)]
                    component_commitment = digest_json({"schema_version": partition.manifest.schema_version,
                        "partition_commitment": partition.commitment,
                        "asset_to_component": dict(sorted(partition.manifest.asset_to_component.items()))})
                    query_scope_ok = (
                        current.pool.query_id == result.query_id
                        and current.pool.gallery_universe_id == digest_json(list(universe.gallery_movement_instance_ids))
                        and scope.judgment_manifest_id == current.manifest.manifest_id
                        and scope.judgment_manifest_schema == current.manifest.schema_version
                        and scope.judgment_content_commitment == current.manifest_commitment
                        and scope.frozen_pool_digest == digest_json(list(current.pool.eligible_movement_instance_ids))
                        and scope.ordered_pool_membership == current.pool.eligible_movement_instance_ids
                        and scope.case_relevance_digest == digest_json([
                            {"mid": j.movement_instance_id, "rel": j.relevance.value}
                            for j in sorted(current.records, key=lambda j: j.movement_instance_id)])
                        and scope.component_leakage_assignment_commitment == component_commitment
                    )
                else:
                    query_scope_ok = False
                if (ids != expected_ids or result.query_id not in ids
                        or scope.partition_commitment != partition.commitment
                        or scope.annotation_commitment != annotation.commitment
                        or scope.query_population_commitment != pop_commitment
                        or scope.ordered_gallery_ids != universe.gallery_movement_instance_ids
                        or not query_scope_ok):
                    raise ValueError("query result scope differs from verified authority content")
        for r in results[1:]:
            scope = r.comparison_scope
            compatible_scope = (scope.population_projection() == ref_scope.population_projection()
                                if authority_bound else scope.shared_projection() == ref_scope.shared_projection())
            if not compatible_scope or scope.arm_identity != ref_scope.arm_identity:
                raise ValueError("cannot aggregate incompatible metric scopes")
        if len({(r.evaluation_case_id, r.query_id) for r in results}) != len(results):
            raise ValueError("duplicate query result identity in aggregate")
        if authority_bound and tuple(r.query_id for r in results) != ref_scope.ordered_query_ids:
            raise ValueError("aggregate results must exactly match ordered primary query population")

    s_obs = [r.strict_rr.value for r in results if r.strict_rr.status == ObservationStatus.OBSERVED and r.strict_rr.value is not None]
    b_obs = [r.broad_rr.value for r in results if r.broad_rr.status == ObservationStatus.OBSERVED and r.broad_rr.value is not None]
    pop_counts = {
        f"strict:{c.value}": sum(1 for r in results if r.strict_population == c)
        for c in QueryPopulationClass
    } | {
        f"broad:{c.value}": sum(1 for r in results if r.broad_population == c)
        for c in QueryPopulationClass
    }
    summaries: dict[str, AggregateMetricSummary] = {}

    def summarize(name: str, values: list[MetricValue], reasons: list[str]) -> None:
        observed = [float(v.value) for v in values if v.status == ObservationStatus.OBSERVED and v.value is not None]
        reason_counts: dict[str, int] = defaultdict(int)
        for reason in reasons:
            reason_counts[reason] += 1
        denominator = len(observed)
        summaries[name] = AggregateMetricSummary(
            numerator=sum(observed), denominator=denominator, observed_count=denominator,
            unobserved_count=len(values) - denominator, unobserved_reasons=MappingProxyType(dict(reason_counts)),
            value=MetricValue(ObservationStatus.OBSERVED, sum(observed) / denominator) if denominator else MetricValue(ObservationStatus.NOT_OBSERVED, None),
        )

    summarize("strict_rr", [r.strict_rr for r in results], ["EXECUTION_UNAVAILABLE" if r.execution_status in (RetrievalExecutionStatus.FAILED, RetrievalExecutionStatus.UNEXECUTED) else "NO_OBSERVED_VALUE" for r in results if r.strict_rr.status == ObservationStatus.NOT_OBSERVED])
    summarize("broad_rr", [r.broad_rr for r in results], ["EXECUTION_UNAVAILABLE" if r.execution_status in (RetrievalExecutionStatus.FAILED, RetrievalExecutionStatus.UNEXECUTED) else "NO_OBSERVED_VALUE" for r in results if r.broad_rr.status == ObservationStatus.NOT_OBSERVED])
    for attr in ("strict_precision_at", "broad_precision_at", "strict_pooled_recall_at", "broad_pooled_recall_at", "strict_exhaustive_recall_at", "broad_exhaustive_recall_at"):
        cutoffs = sorted({k for r in results for k in getattr(r, attr)})
        for k in cutoffs:
            vals = [getattr(r, attr).get(k, MetricValue(ObservationStatus.NOT_OBSERVED, None)) for r in results]
            rs = []
            for r, v in zip(results, vals):
                if v.status == ObservationStatus.NOT_OBSERVED:
                    support = r.rank_cutoff_support.get(k)
                    rs.append("EXECUTION_UNAVAILABLE" if r.execution_status in (RetrievalExecutionStatus.FAILED, RetrievalExecutionStatus.UNEXECUTED) else (support.value if support else "NO_POSITIVE_DENOMINATOR"))
            summarize(f"{attr}@{k}", vals, rs)
    report = AggregateMetricsReport(
        total_queries=len(results),
        observed_strict_rr_count=len(s_obs),
        observed_broad_rr_count=len(b_obs),
        unobserved_strict_rr_count=len(results) - len(s_obs),
        strict_known_positive_count=sum(1 for r in results if r.strict_population == QueryPopulationClass.KNOWN_POSITIVE),
        strict_confirmed_no_positive_count=sum(1 for r in results if r.strict_population == QueryPopulationClass.CONFIRMED_NO_POSITIVE),
        strict_insufficient_judgment_count=sum(1 for r in results if r.strict_population == QueryPopulationClass.INSUFFICIENT_JUDGMENT),
        strict_mrr=MetricValue(ObservationStatus.OBSERVED, sum(s_obs) / len(s_obs)) if s_obs else MetricValue(ObservationStatus.NOT_OBSERVED, None),
        broad_mrr=MetricValue(ObservationStatus.OBSERVED, sum(b_obs) / len(b_obs)) if b_obs else MetricValue(ObservationStatus.NOT_OBSERVED, None),
        ordered_query_commitments=tuple(query_metrics_result_commitment(r) for r in results),
        population_counts=MappingProxyType(pop_counts),
        metric_summaries=MappingProxyType(summaries),
        shared_scope_projection=MappingProxyType(
            (results[0].comparison_scope.population_projection() if authority_bound
             else results[0].comparison_scope.shared_projection()) if results else {}
        ),
        arm_identity_projection=MappingProxyType(results[0].comparison_scope.arm_identity.projection() if results else {}),
    )
    object.__setattr__(report, "report_commitment", digest_json(_aggregate_projection(report)))
    return report


@dataclass(frozen=True)
class PairedComparisonCase:
    evaluation_case_id: str
    component_id: str
    arm_a: QueryMetricsResult
    arm_b: QueryMetricsResult
    arm_a_expected_commitment: str | None = None
    arm_b_expected_commitment: str | None = None

    def __post_init__(self) -> None:
        if type(self.evaluation_case_id) is not str or not self.evaluation_case_id.strip():
            raise ValueError("evaluation_case_id must be non-empty")
        if type(self.component_id) is not str or not self.component_id.strip():
            raise ValueError("component_id must be non-empty and bound to the paired case")
        sa = self.arm_a.comparison_scope
        sb = self.arm_b.comparison_scope
        if sa.evaluation_case_id != self.evaluation_case_id or sb.evaluation_case_id != self.evaluation_case_id:
            raise ValueError("paired arms must share evaluation_case_id")
        if sa.evaluation_domain != sb.evaluation_domain:
            raise ValueError("paired arms must share evaluation_domain")
        if sa.track != sb.track:
            raise ValueError("paired arms must share JudgmentTrack")
        if sa.gallery_universe_digest != sb.gallery_universe_digest:
            raise ValueError("paired arms must share gallery_universe")
        if sa.frozen_pool_digest != sb.frozen_pool_digest:
            raise ValueError("paired arms must share frozen_judgment_pool")
        if sa.case_relevance_digest != sb.case_relevance_digest:
            raise ValueError("paired arms must share case relevance content")
        if sa.policy_digest != sb.policy_digest:
            raise ValueError("paired arms must share metric policy")
        if sa.annotation_version != sb.annotation_version:
            raise ValueError("paired arms must share annotation_version")
        if sa.judgment_manifest_id != sb.judgment_manifest_id:
            raise ValueError("paired arms must share judgment_manifest_id")
        if sa.shared_projection() != sb.shared_projection():
            raise ValueError("paired arms must share complete comparison scope")
        if sa.partition_class != sb.partition_class:
            raise ValueError("paired arms must share partition_class")
        evidence = self.arm_a.input_contract == MetricInputContract.EVIDENCE_QUALIFIED
        if evidence != (self.arm_b.input_contract == MetricInputContract.EVIDENCE_QUALIFIED):
            raise ValueError("paired arms cannot mix originating input schemas")
        if evidence:
            if not verify_query_metrics_result(self.arm_a, expected_commitment=self.arm_a_expected_commitment or ""):
                raise ValueError("evidence-qualified paired arm A requires an independent result commitment")
            if not verify_query_metrics_result(self.arm_b, expected_commitment=self.arm_b_expected_commitment or ""):
                raise ValueError("evidence-qualified paired arm B requires an independent result commitment")
        elif self.arm_a_expected_commitment is not None or self.arm_b_expected_commitment is not None:
            if (self.arm_a_expected_commitment is not None and not verify_query_metrics_result(self.arm_a, expected_commitment=self.arm_a_expected_commitment)) or (self.arm_b_expected_commitment is not None and not verify_query_metrics_result(self.arm_b, expected_commitment=self.arm_b_expected_commitment)):
                raise ValueError("paired legacy result commitment mismatch")


def _validate_authority_bound_paired_population(cases: tuple[PairedComparisonCase, ...]) -> None:
    """Reverify a complete evidence-qualified paired population before any statistics."""
    if not cases:
        return
    results = tuple(result for case in cases for result in (case.arm_a, case.arm_b))
    if any(not result.result_integrity_commitment or query_metrics_result_commitment(result) != result.result_integrity_commitment for result in results):
        raise ValueError("paired query result integrity mismatch against input schema or authority")
    if any(not isinstance(result.input_contract, MetricInputContract) for result in results):
        raise ValueError("paired results require explicit originating input schema classification")
    contracts = {result.input_contract for result in results}
    if len(contracts) != 1:
        raise ValueError("paired results cannot mix legacy and evidence-qualified input schemas")
    evidence_bound = contracts == {MetricInputContract.EVIDENCE_QUALIFIED}
    if any(result.authority_binding_required != evidence_bound or (result.authority_binding is not None) != evidence_bound for result in results):
        raise ValueError("paired authority classification is inconsistent with originating input schema")
    if not evidence_bound:
        return  # Preserve the historical synthetic schema behavior.

    reference_partition = reference_annotation = reference_authorities = None
    expected_query_ids: tuple[str, ...] | None = None
    ordered_case_query_ids: list[str] = []
    reference_population_projection: dict[str, object] | None = None
    reference_arm_a_identity: ArmIdentity | None = None
    reference_arm_b_identity: ArmIdentity | None = None
    for case in cases:
        arm_results = (case.arm_a, case.arm_b)
        if not all(result.authority_binding_required and result.authority_binding is not None for result in arm_results):
            raise ValueError("authority-bound paired population requires verified authority for both arms")
        if (not verify_query_metrics_result(case.arm_a, expected_commitment=case.arm_a_expected_commitment or "")
                or not verify_query_metrics_result(case.arm_b, expected_commitment=case.arm_b_expected_commitment or "")):
            raise ValueError("paired arm result commitment differs from independent expected commitment")
        if case.arm_a.query_id != case.arm_b.query_id:
            raise ValueError("paired arms must have exact query-case authority matching")
        if case.arm_a.comparison_scope.query_case_projection() != case.arm_b.comparison_scope.query_case_projection():
            raise ValueError("paired arms must have exact query-case authority matching")
        ordered_case_query_ids.append(case.arm_a.query_id)
        for result in arm_results:
            binding = result.authority_binding
            assert binding is not None
            partition, annotation, universe, authorities = _reverify_metric_authority_binding(binding)
            ids = partition.manifest.primary_query_ids
            authority_commitments = [
                {"query_asset_id": asset, "judgment_manifest_commitment": authority.manifest_commitment,
                 "frozen_pool_commitment": authority.pool_commitment}
                for asset, authority in zip(ids, authorities)
            ]
            population_commitment = digest_json({"partition": partition.commitment,
                "annotation": annotation.commitment, "query_asset_ids": list(ids),
                "judgment_authorities": authority_commitments})
            component_commitment = digest_json({"schema_version": partition.manifest.schema_version,
                "partition_commitment": partition.commitment,
                "asset_to_component": dict(sorted(partition.manifest.asset_to_component.items()))})
            scope = result.comparison_scope
            if (scope.ordered_query_ids != ids or scope.query_population_commitment != population_commitment
                    or scope.partition_commitment != partition.commitment
                    or scope.partition_manifest_id != partition.manifest.manifest_digest
                    or scope.annotation_commitment != annotation.commitment
                    or scope.annotation_identity_schema != annotation.manifest.schema_version
                    or scope.annotation_version != annotation.manifest.annotation_manifest_version
                    or scope.component_leakage_assignment_commitment != component_commitment
                    or scope.ordered_gallery_ids != universe.gallery_movement_instance_ids
                    or scope.gallery_universe_digest != digest_json(list(universe.gallery_movement_instance_ids))
                    or result.query_id not in ids):
                raise ValueError("paired result scope differs from verified evaluation authority")
            index = ids.index(result.query_id)
            current = authorities[index]
            if (current.pool.query_id != result.query_id
                    or scope.judgment_manifest_id != current.manifest.manifest_id
                    or scope.judgment_manifest_schema != current.manifest.schema_version
                    or scope.judgment_content_commitment != current.manifest_commitment
                    or scope.frozen_pool_digest != digest_json(list(current.pool.eligible_movement_instance_ids))
                    or scope.ordered_pool_membership != current.pool.eligible_movement_instance_ids
                    or scope.case_relevance_digest != digest_json([
                        {"mid": j.movement_instance_id, "rel": j.relevance.value}
                        for j in sorted(current.records, key=lambda j: j.movement_instance_id)])):
                raise ValueError("paired result query-case authority differs from verified judgment/pool authority")
            if expected_query_ids is None:
                expected_query_ids = ids
                reference_partition, reference_annotation = partition.commitment, annotation.commitment
                reference_authorities = tuple((a.manifest_commitment, a.pool_commitment) for a in authorities)
                reference_population_projection = scope.population_projection()
            elif (ids != expected_query_ids or partition.commitment != reference_partition
                    or annotation.commitment != reference_annotation
                    or tuple((a.manifest_commitment, a.pool_commitment) for a in authorities) != reference_authorities
                    or scope.population_projection() != reference_population_projection):
                raise ValueError("paired results carry mismatched per-query judgment or pool authorities")
            if result is case.arm_a:
                if reference_arm_a_identity is None:
                    reference_arm_a_identity = scope.arm_identity
                elif scope.arm_identity != reference_arm_a_identity:
                    raise ValueError("arm A identity must remain stable across the complete query population")
            else:
                if reference_arm_b_identity is None:
                    reference_arm_b_identity = scope.arm_identity
                elif scope.arm_identity != reference_arm_b_identity:
                    raise ValueError("arm B identity must remain stable across the complete query population")
    assert expected_query_ids is not None
    if tuple(ordered_case_query_ids) != expected_query_ids:
        raise ValueError("paired cases must exactly cover the complete ordered evaluation population")
    if reference_arm_a_identity == reference_arm_b_identity:
        raise ValueError("paired arms must retain distinct arm identities")
    for case in cases:
        expected_component = case.arm_a.authority_binding.verified_partition.manifest.asset_to_component.get(case.arm_a.query_id)  # type: ignore[union-attr]
        if expected_component is None or case.component_id != expected_component:
            raise ValueError("paired component_id differs from verified component assignment")
    # Preserve the first verified manifest roots for the caller-facing bootstrap
    # authority check without accepting caller-asserted component membership.


@dataclass(frozen=True)
class PairedComparisonReport:
    observed_case_count: int
    excluded_case_count: int
    mean_strict_rr_delta: MetricValue
    nominal_case_count: int = 0
    eligible_case_ids: tuple[str, ...] = ()
    excluded_case_ids: tuple[str, ...] = ()
    input_commitments: tuple[str, ...] = ()
    report_commitment: str = ""
    population_commitment: str = ""
    query_case_commitments: tuple[str, ...] = ()
    exclusion_reasons: tuple[tuple[str, str], ...] = ()
    paired_case_records: tuple[tuple[object, ...], ...] = ()


def _paired_comparison_projection(report: PairedComparisonReport) -> dict[str, object]:
    return {
        "observed_case_count": report.observed_case_count,
        "excluded_case_count": report.excluded_case_count,
        "mean_strict_rr_delta": [report.mean_strict_rr_delta.status.value, report.mean_strict_rr_delta.value],
        "nominal_case_count": report.nominal_case_count,
        "eligible_case_ids": report.eligible_case_ids,
        "excluded_case_ids": report.excluded_case_ids,
        "exclusion_reasons": report.exclusion_reasons,
        "population_commitment": report.population_commitment,
        "query_case_commitments": report.query_case_commitments,
        "input_commitments": report.input_commitments,
        "paired_case_records": report.paired_case_records,
    }


def verify_paired_comparison_report(report: PairedComparisonReport, *, expected_commitment: str) -> bool:
    """Verify every paired-report field against an independently held root."""
    try:
        return (isinstance(report, PairedComparisonReport)
            and type(expected_commitment) is str
            and report.report_commitment == expected_commitment
            and digest_json(_paired_comparison_projection(report)) == expected_commitment)
    except (AttributeError, TypeError, ValueError):
        return False


def compute_paired_comparison(cases: tuple[PairedComparisonCase, ...]) -> PairedComparisonReport:
    _validate_authority_bound_paired_population(cases)
    seen_cases: set[str] = set()
    for c in cases:
        if c.evaluation_case_id in seen_cases:
            raise ValueError(f"duplicate evaluation_case_id in paired comparison: {c.evaluation_case_id}")
        seen_cases.add(c.evaluation_case_id)

    deltas: list[float] = []
    eligible: list[str] = []
    excluded_ids: list[str] = []
    exclusion_reasons: list[tuple[str, str]] = []
    for c in cases:
        if (
            c.arm_a.strict_rr.status == ObservationStatus.OBSERVED
            and c.arm_b.strict_rr.status == ObservationStatus.OBSERVED
            and c.arm_a.strict_rr.value is not None
            and c.arm_b.strict_rr.value is not None
        ):
            deltas.append(float(c.arm_a.strict_rr.value) - float(c.arm_b.strict_rr.value))
            eligible.append(c.evaluation_case_id)
        else:
            excluded_ids.append(c.evaluation_case_id)
            unavailable = c.arm_a.execution_status in (RetrievalExecutionStatus.FAILED, RetrievalExecutionStatus.UNEXECUTED) or c.arm_b.execution_status in (RetrievalExecutionStatus.FAILED, RetrievalExecutionStatus.UNEXECUTED)
            exclusion_reasons.append((c.evaluation_case_id, "EXECUTION_UNAVAILABLE" if unavailable else "METRIC_NOT_OBSERVED"))
    mean_delta = MetricValue(ObservationStatus.OBSERVED, sum(deltas) / len(deltas)) if deltas else MetricValue(ObservationStatus.NOT_OBSERVED, None)
    commitments = tuple(query_metrics_result_commitment(r) for c in cases for r in (c.arm_a, c.arm_b))
    population_commitment = digest_json(cases[0].arm_a.comparison_scope.population_projection()) if cases else ""
    query_case_commitments = tuple(digest_json(c.arm_a.comparison_scope.query_case_projection()) for c in cases)
    case_records = tuple((c.evaluation_case_id, c.component_id,
        commitments[i * 2], commitments[i * 2 + 1],
        tuple(sorted(c.arm_a.comparison_scope.arm_identity.projection().items())),
        tuple(sorted(c.arm_b.comparison_scope.arm_identity.projection().items())),
        query_case_commitments[i], c.arm_a.strict_rr.status.value, c.arm_a.strict_rr.value,
        c.arm_b.strict_rr.status.value, c.arm_b.strict_rr.value) for i, c in enumerate(cases))
    report = PairedComparisonReport(observed_case_count=len(deltas), excluded_case_count=len(excluded_ids), mean_strict_rr_delta=mean_delta,
        nominal_case_count=len(cases), eligible_case_ids=tuple(eligible), excluded_case_ids=tuple(excluded_ids), input_commitments=commitments,
        population_commitment=population_commitment, query_case_commitments=query_case_commitments,
        exclusion_reasons=tuple(exclusion_reasons), paired_case_records=case_records)
    object.__setattr__(report, "report_commitment", digest_json(_paired_comparison_projection(report)))
    return report


@dataclass(frozen=True)
class BootstrapAuthority:
    """Immutable pre-results authority for paired uncertainty computation."""
    population_commitment: str
    metric_policy_commitments: tuple[tuple[str, str], ...]
    nominal_partition_scope: str
    confidence_level: float
    seed: int
    num_resamples: int
    estimand: str
    min_independent_components: int

    def __post_init__(self) -> None:
        if type(self.population_commitment) is not str or len(self.population_commitment) != 64:
            raise ValueError("precommitted population commitment must be SHA-256")
        if type(self.metric_policy_commitments) is not tuple or not self.metric_policy_commitments:
            raise ValueError("precommitted per-metric policy commitments are required")
        if type(self.nominal_partition_scope) is not str or not self.nominal_partition_scope.strip():
            raise ValueError("precommitted nominal partition scope is required")
        if type(self.seed) is not int or type(self.num_resamples) is not int or self.num_resamples <= 0:
            raise ValueError("invalid precommitted bootstrap seed/resample count")
        if type(self.min_independent_components) is not int or self.min_independent_components <= 0:
            raise ValueError("invalid precommitted independent component threshold")
        if not (0 < float(self.confidence_level) < 1) or self.estimand != "query_weighted_paired_mean_delta":
            raise ValueError("invalid precommitted interval policy")

    @property
    def commitment(self) -> str:
        return digest_json({"population": self.population_commitment, "metric_policies": self.metric_policy_commitments,
            "nominal_partition_scope": self.nominal_partition_scope, "confidence_level": self.confidence_level,
            "seed": self.seed, "num_resamples": self.num_resamples, "estimand": self.estimand,
            "min_independent_components": self.min_independent_components})


@dataclass(frozen=True)
class BootstrapConfig:
    num_resamples: int = 1000
    seed: int = 0
    confidence_level: float = 0.95
    min_independent_components: int = 4
    estimand: str = "query_weighted_paired_mean_delta"
    authority: BootstrapAuthority | None = None

    def __post_init__(self) -> None:
        if type(self.num_resamples) is not int or self.num_resamples <= 0:
            raise ValueError("num_resamples must be a positive int")
        if type(self.seed) is not int:
            raise TypeError("seed must be an int")
        if type(self.confidence_level) not in (int, float) or not (0.0 < float(self.confidence_level) < 1.0):
            raise ValueError("confidence_level must be in (0, 1)")
        if type(self.min_independent_components) is not int or self.min_independent_components <= 0:
            raise ValueError("min_independent_components must be a positive int")
        if self.estimand != "query_weighted_paired_mean_delta":
            raise ValueError("unsupported bootstrap estimand")
        if self.authority is not None and (self.authority.seed != self.seed or self.authority.num_resamples != self.num_resamples
                or self.authority.confidence_level != self.confidence_level or self.authority.min_independent_components != self.min_independent_components
                or self.authority.estimand != self.estimand):
            raise ValueError("bootstrap config differs from precommitted authority")


@dataclass(frozen=True)
class BootstrapUncertaintyReport:
    independent_component_count: int
    estimand: str
    ci_low: MetricValue
    ci_high: MetricValue
    unobserved_reason: str | None = None
    metric_summaries: Mapping[str, "BootstrapMetricSummary"] = MappingProxyType({})
    authority_commitment: str = ""
    input_commitments: tuple[str, ...] = ()
    report_commitment: str = ""
    bootstrap_means: tuple[float, ...] = ()
    interval_method: str = "empirical_component_percentile_v1"
    population_commitment: str = ""
    query_case_commitments: tuple[str, ...] = ()
    confidence_level: float = 0.95
    seed: int = 0
    num_resamples: int = 0
    min_independent_components: int = 0
    paired_case_records: tuple[tuple[object, ...], ...] = ()


@dataclass(frozen=True)
class BootstrapMetricSummary:
    nominal_case_count: int
    eligible_case_ids: tuple[str, ...]
    excluded_case_ids: tuple[str, ...]
    independent_component_count: int
    unobserved_reason: str | None
    ci_low: MetricValue
    ci_high: MetricValue
    exclusion_reasons: tuple[tuple[str, str], ...] = ()
    eligible_component_ids: tuple[str, ...] = ()
    bootstrap_means: tuple[float, ...] = ()


def _bootstrap_uncertainty_projection(report: BootstrapUncertaintyReport) -> dict[str, object]:
    return {
        "independent_component_count": report.independent_component_count,
        "estimand": report.estimand,
        "ci_low": [report.ci_low.status.value, report.ci_low.value],
        "ci_high": [report.ci_high.status.value, report.ci_high.value],
        "unobserved_reason": report.unobserved_reason,
        "metric_summaries": {name: {
            "nominal_case_count": s.nominal_case_count,
            "eligible_case_ids": s.eligible_case_ids,
            "excluded_case_ids": s.excluded_case_ids,
            "eligible_component_ids": s.eligible_component_ids,
            "independent_component_count": s.independent_component_count,
            "unobserved_reason": s.unobserved_reason,
            "ci_low": [s.ci_low.status.value, s.ci_low.value],
            "ci_high": [s.ci_high.status.value, s.ci_high.value],
            "exclusion_reasons": s.exclusion_reasons,
            "bootstrap_means": s.bootstrap_means,
        } for name, s in sorted(report.metric_summaries.items())},
        "authority_commitment": report.authority_commitment,
        "population_commitment": report.population_commitment,
        "query_case_commitments": report.query_case_commitments,
        "input_commitments": report.input_commitments,
        "bootstrap_means": report.bootstrap_means,
        "interval_method": report.interval_method,
        "confidence_level": report.confidence_level,
        "seed": report.seed,
        "num_resamples": report.num_resamples,
        "min_independent_components": report.min_independent_components,
        "paired_case_records": report.paired_case_records,
    }


def verify_bootstrap_uncertainty_report(report: BootstrapUncertaintyReport, *, expected_commitment: str) -> bool:
    """Verify all interval, eligibility, input, arm, and configuration fields."""
    try:
        return (isinstance(report, BootstrapUncertaintyReport)
            and type(expected_commitment) is str
            and report.report_commitment == expected_commitment
            and digest_json(_bootstrap_uncertainty_projection(report)) == expected_commitment)
    except (AttributeError, TypeError, ValueError):
        return False


def bootstrap_paired_components(
    cases: tuple[PairedComparisonCase, ...],
    *,
    config: BootstrapConfig,
) -> BootstrapUncertaintyReport:
    """Paired connected-component bootstrap with query-weighted mean delta estimand (F79-05)."""
    _validate_authority_bound_paired_population(cases)
    if cases and any(case.arm_a.authority_binding_required for case in cases) and config.authority is None:
        raise ValueError("evidence-qualified bootstrap requires precommitted BootstrapAuthority")
    seen_cases: set[str] = set()
    by_metric: dict[str, dict[str, list[tuple[str, float]]]] = {"strict_rr": defaultdict(list), "broad_rr": defaultdict(list)}
    excluded: dict[str, list[str]] = {"strict_rr": [], "broad_rr": []}
    exclusion_reasons: dict[str, list[tuple[str, str]]] = {"strict_rr": [], "broad_rr": []}
    for c in cases:
        if c.evaluation_case_id in seen_cases:
            raise ValueError(f"duplicate evaluation_case_id in bootstrap: {c.evaluation_case_id}")
        seen_cases.add(c.evaluation_case_id)
        for name in by_metric:
            va, vb = getattr(c.arm_a, name), getattr(c.arm_b, name)
            if va.status == vb.status == ObservationStatus.OBSERVED and va.value is not None and vb.value is not None:
                by_metric[name][c.component_id].append((c.evaluation_case_id, float(va.value) - float(vb.value)))
            else:
                excluded[name].append(c.evaluation_case_id)
                unavailable = c.arm_a.execution_status in (RetrievalExecutionStatus.FAILED, RetrievalExecutionStatus.UNEXECUTED) or c.arm_b.execution_status in (RetrievalExecutionStatus.FAILED, RetrievalExecutionStatus.UNEXECUTED)
                exclusion_reasons[name].append((c.evaluation_case_id, "EXECUTION_UNAVAILABLE" if unavailable else "METRIC_NOT_OBSERVED"))

    if config.authority is not None and cases:
        scope = cases[0].arm_a.comparison_scope
        if digest_json(scope.population_projection()) != config.authority.population_commitment:
            raise ValueError("paired population differs from precommitted bootstrap authority")
        if scope.partition_class != config.authority.nominal_partition_scope:
            raise ValueError("nominal partition scope differs from precommitted bootstrap authority")
        policies = tuple(sorted((name, scope.policy_digest) for name in by_metric))
        if tuple(sorted(config.authority.metric_policy_commitments)) != policies:
            raise ValueError("per-metric policy differs from precommitted bootstrap authority")

    summaries: dict[str, BootstrapMetricSummary] = {}
    intervals: dict[str, tuple[MetricValue, MetricValue]] = {}
    sampled_means_by_metric: dict[str, tuple[float, ...]] = {}
    for name, groups in by_metric.items():
        comp_ids = sorted(groups)
        n_comp = len(comp_ids)
        eligible_ids = tuple(cid for cid in (c.evaluation_case_id for c in cases)
            if any(cid == case_id for vals in groups.values() for case_id, _ in vals))
        reason = "INSUFFICIENT_INDEPENDENT_COMPONENTS" if n_comp < config.min_independent_components else None
        if not comp_ids or reason:
            low = high = MetricValue(ObservationStatus.NOT_OBSERVED, None)
        else:
            rng = random.Random(config.seed)
            means: list[float] = []
            for _ in range(config.num_resamples):
                sampled = [comp_ids[rng.randrange(n_comp)] for _ in range(n_comp)]
                vals = [value for component in sampled for _, value in groups[component]]
                means.append(sum(vals) / len(vals))
            means.sort()
            sampled_means_by_metric[name] = tuple(means)
            alpha = (1.0 - config.confidence_level) / 2.0
            low = MetricValue(ObservationStatus.OBSERVED, means[max(0, int(math.floor(alpha * len(means))))])
            high = MetricValue(ObservationStatus.OBSERVED, means[min(len(means) - 1, int(math.ceil((1-alpha)*len(means))-1))])
        intervals[name] = (low, high)
        eligible_components = tuple(comp_ids)
        summaries[name] = BootstrapMetricSummary(len(cases), eligible_ids, tuple(excluded[name]), n_comp, reason, low, high,
            tuple(exclusion_reasons[name]), eligible_components, sampled_means_by_metric.get(name, ()))

    comp_ids = sorted(by_metric["strict_rr"].keys())
    n_comp = len(comp_ids)
    ci_low, ci_high = intervals["strict_rr"]
    roots = tuple(query_metrics_result_commitment(r) for case in cases for r in (case.arm_a, case.arm_b))
    population_commitment = digest_json(cases[0].arm_a.comparison_scope.population_projection()) if cases else ""
    query_case_commitments = tuple(digest_json(case.arm_a.comparison_scope.query_case_projection()) for case in cases)
    case_records = tuple((case.evaluation_case_id, case.component_id,
        roots[i * 2], roots[i * 2 + 1],
        tuple(sorted(case.arm_a.comparison_scope.arm_identity.projection().items())),
        tuple(sorted(case.arm_b.comparison_scope.arm_identity.projection().items())), query_case_commitments[i])
        for i, case in enumerate(cases))
    authority_commitment = config.authority.commitment if config.authority else digest_json({
        "num_resamples": config.num_resamples, "seed": config.seed,
        "confidence_level": config.confidence_level, "minimum_components": config.min_independent_components,
        "estimand": config.estimand, "interval_method": "empirical_component_percentile_v1",
    })
    reason = summaries["strict_rr"].unobserved_reason
    report = BootstrapUncertaintyReport(
        independent_component_count=n_comp, estimand=config.estimand, ci_low=ci_low, ci_high=ci_high,
        unobserved_reason=reason, metric_summaries=MappingProxyType(summaries),
        authority_commitment=authority_commitment, input_commitments=roots,
        bootstrap_means=sampled_means_by_metric.get("strict_rr", ()),
        population_commitment=population_commitment, query_case_commitments=query_case_commitments,
        confidence_level=config.confidence_level, seed=config.seed, num_resamples=config.num_resamples,
        min_independent_components=config.min_independent_components, paired_case_records=case_records)
    object.__setattr__(report, "report_commitment", digest_json(_bootstrap_uncertainty_projection(report)))
    return report
