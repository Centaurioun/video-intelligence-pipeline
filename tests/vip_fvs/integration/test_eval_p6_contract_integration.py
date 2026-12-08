"""Model-free cross-subsystem integration qualification for NT5-P6 (Ruling 080)."""

from __future__ import annotations

from fractions import Fraction
import uuid
import random
from dataclasses import replace

import pytest
from gate0.identity import digest_json

from vip_fvs.eval_contracts import (
    EvaluationDomain,
    EvalAssetRecord,
    EvalJudgmentRecord,
    EvalRightsRecord,
    JudgmentTrack,
    MappingOutcome,
    MovementAnnotationManifest,
    MovementInstanceUnit,
    ObservationStatus,
    RelevanceLabel,
    VerifiedSourceOccurrenceBinding,
    map_candidate_to_movement_instances,
)
from vip_fvs.eval_metrics import (
    ArmIdentity,
    BootstrapConfig,
    BootstrapAuthority,
    CandidateMappingState,
    MetricInputContract,
    MetricPolicy,
    PairedComparisonCase,
    QueryMetricInput,
    RankedCandidate,
    RetrievalExecutionStatus,
    bootstrap_paired_components,
    compute_paired_comparison,
    compute_query_metrics,
    query_metrics_result_commitment,
    verify_query_metrics_result,
    verify_paired_comparison_report,
    verify_bootstrap_uncertainty_report,
    aggregate_query_metrics,
    verify_aggregate_report,
)
from vip_fvs.eval_partitions import (
    AssetRole,
    ChallengeDefinition,
    EvalPartitionName,
    NearDuplicatePolicy,
    PartitionInventory,
    SupplementalLineageRecord,
    build_eval_partitions,
    verify_partition_manifest_commitment,
)
from vip_fvs.visual_rag_contracts import (
    PointCandidateIdentity,
    RationalTimebase,
    VideoWindowCandidateIdentity,
)

_SHA_1 = "1" * 64
_SHA_2 = "2" * 64
_SHA_3 = "3" * 64
_SHA_4 = "4" * 64
_UUID_1 = str(uuid.UUID("11111111-1111-4111-8111-111111111111"))


def test_end_to_end_t1_t2_t3_synthetic_integration() -> None:
    # 1. T2 Partition Manifest
    a_q = EvalAssetRecord("aq", "src-q", "rev-q", "occ-q", "evt-q", "sess-q", "perf-q", "grp-q", None, None, _SHA_1)
    a_g = EvalAssetRecord("ag", "src-g", "rev-g", "occ-g", "evt-g", "sess-g", "perf-g", "grp-g", None, None, _SHA_2)
    r_q = EvalRightsRecord("aq", True, True, False, False, True, "g1", True, True, "ret-1")
    r_g = EvalRightsRecord("ag", True, True, False, False, True, "g1", True, True, "ret-1")
    s_q = SupplementalLineageRecord("aq", _SHA_1, True, True)
    s_g = SupplementalLineageRecord("ag", _SHA_2, True, True)
    inv = PartitionInventory(
        assets=(a_q, a_g),
        rights=(r_q, r_g),
        role_assignments={"aq": AssetRole.QUERY, "ag": AssetRole.GALLERY},
        supplemental=(s_q, s_g),
        near_dup_policy=NearDuplicatePolicy("phash", "v1", 64, 4, "ndup.v1"),
    )
    pm = build_eval_partitions(inv)
    assert verify_partition_manifest_commitment(
        pm, expected_input_commitment=inv.input_commitment, expected_manifest_digest=pm.manifest_digest
    )

    # 2. T1 Movement Annotation Manifest & Canonical POINT + VIDEO_WINDOW Mapping
    unit = MovementInstanceUnit(
        source_id="src-g",
        source_sha256=_SHA_2,
        source_revision_id="rev-g",
        occurrence_id="occ-g",
        stream_index=0,
        timebase=RationalTimebase(1, 30),
        start_pts=90,
        end_pts_exclusive=180,
        coordinate_domain="SYNTHETIC_PTS",
        annotation_manifest_version="ann.v1",
        annotation_manifest_digest=_SHA_3,
        coordinate_origin="SYNTHETIC_ORIGIN_0",
    )
    binding = VerifiedSourceOccurrenceBinding("src-g", _SHA_2, "rev-g", "occ-g", "SYNTHETIC_ORIGIN_0")
    am = MovementAnnotationManifest("ann.v1", "SYNTHETIC_PTS", Fraction(1, 2), (unit,), (binding,))

    pt = PointCandidateIdentity(_SHA_3, _SHA_4, "pt-1", "rev-g", _SHA_2, "occ-g", 0, 120, RationalTimebase(1, 30))
    vid = VideoWindowCandidateIdentity(_SHA_3, _UUID_1, _SHA_4, _SHA_1, _SHA_2, _SHA_2, 0, 180, 360, RationalTimebase(1, 60), "occ-g")

    res_pt = map_candidate_to_movement_instances(pt, am, expected_manifest_digest=am.manifest_digest)
    res_vid = map_candidate_to_movement_instances(vid, am, expected_manifest_digest=am.manifest_digest)
    assert res_pt.outcome == MappingOutcome.UNIQUE_MAPPED
    assert res_vid.outcome == MappingOutcome.UNIQUE_MAPPED
    assert res_pt.matched_instance_ids == res_vid.matched_instance_ids

    mid = res_pt.matched_instance_ids[0]

    # 3. T3 Verified Metric Inputs & Paired Comparison
    policy = MetricPolicy("metrics.v1")
    gallery = frozenset({mid})
    pool = frozenset({mid})
    j_pt = EvalJudgmentRecord("q-pt", mid, JudgmentTrack.TRACK_E_EXPLORATORY, RelevanceLabel.STRICT, "ann.v1", "synth", "man-1", EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION)
    j_vid = EvalJudgmentRecord("q-vid", mid, JudgmentTrack.TRACK_E_EXPLORATORY, RelevanceLabel.STRICT, "ann.v1", "synth", "man-1", EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION)

    qi_pt = QueryMetricInput("case-1", "q-pt", JudgmentTrack.TRACK_E_EXPLORATORY, EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION, "ann.v1", "man-1", gallery, pool, (j_pt,), (RankedCandidate(1, mid),), RetrievalExecutionStatus.SUCCESS, 10, policy)
    qi_vid = QueryMetricInput("case-1", "q-vid", JudgmentTrack.TRACK_E_EXPLORATORY, EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION, "ann.v1", "man-1", gallery, pool, (j_vid,), (RankedCandidate(1, mid),), RetrievalExecutionStatus.SUCCESS, 10, policy)

    m_pt = compute_query_metrics(qi_pt, policy=policy, expected_input_commitment=qi_pt.input_commitment)
    m_vid = compute_query_metrics(qi_vid, policy=policy, expected_input_commitment=qi_vid.input_commitment)
    paired = compute_paired_comparison((PairedComparisonCase("case-1", pm.asset_to_component["ag"], m_pt, m_vid),))
    assert paired.mean_strict_rr_delta.value == pytest.approx(0.0)


def test_integration_negative_guards() -> None:
    # Tampered partition manifest refused
    a1 = EvalAssetRecord("a1", "src-1", "rev-1", "occ-1", "evt-1", "sess-1", "perf-1", "grp-1", None, None, _SHA_1)
    inv = PartitionInventory(
        (a1,),
        (EvalRightsRecord("a1", True, True, False, False, True, "g1", True, True, "ret-1"),),
        {"a1": AssetRole.QUERY},
        (SupplementalLineageRecord("a1", _SHA_1, True, True),),
        NearDuplicatePolicy("phash", "v1", 64, 4, "ndup.v1"),
    )
    pm = build_eval_partitions(inv)
    assert not verify_partition_manifest_commitment(
        replace(pm, primary_query_ids=()), expected_input_commitment=pm.input_commitment, expected_manifest_digest=pm.manifest_digest
    )

    # Incompatible coordinate origin refused
    unit = MovementInstanceUnit("src-1", _SHA_1, "rev-1", "occ-1", 0, RationalTimebase(1, 30), 90, 180, "SYNTHETIC_PTS", "ann.v1", _SHA_2, coordinate_origin="ORIGIN_A")
    binding = VerifiedSourceOccurrenceBinding("src-1", _SHA_1, "rev-1", "occ-1", coordinate_origin="ORIGIN_B")
    am = MovementAnnotationManifest("ann.v1", "SYNTHETIC_PTS", Fraction(1, 2), (unit,), (binding,))
    pt = PointCandidateIdentity(_SHA_3, _SHA_4, "pt-1", "rev-1", _SHA_1, "occ-1", 0, 120, RationalTimebase(1, 30))
    assert map_candidate_to_movement_instances(pt, am, expected_manifest_digest=am.manifest_digest).outcome == MappingOutcome.UNMAPPED


def _trusted_task7_execution():
    """Compose the existing verified synthetic authority fixture through the caller boundary."""
    from tests.vip_fvs.unit.test_eval_metrics import _authority_metric_inputs, _policy

    binding, source_inputs = _authority_metric_inputs()
    components = dict(binding.verified_partition.manifest.asset_to_component)
    policy = replace(_policy(), rr_cutoff=1)
    # This state models the trusted caller's frozen contract before the evaluator
    # runs. It remains separate from mutable/replaced result objects below.
    population = tuple(qi.query_id for qi in source_inputs)
    # Freeze population, policy and bootstrap configuration before producing any
    # per-arm metric result, matching the trusted-caller execution order.
    components = dict(binding.verified_partition.manifest.asset_to_component)
    preflight_input = replace(source_inputs[0], policy=policy)
    policy_digest = preflight_input.comparison_scope.policy_digest
    authority = BootstrapAuthority(
        population_commitment=digest_json(preflight_input.comparison_scope.population_projection()),
        metric_policy_commitments=(("broad_rr", policy_digest), ("strict_rr", policy_digest)),
        nominal_partition_scope=preflight_input.comparison_scope.partition_class,
        confidence_level=0.95, seed=0, num_resamples=64,
        estimand="query_weighted_paired_mean_delta", min_independent_components=1,
    )
    config = BootstrapConfig(num_resamples=64, seed=0, min_independent_components=1, authority=authority)
    frozen = {
        "partition_commitment": binding.verified_partition.commitment,
        "partition_membership": tuple(sorted(binding.verified_partition.manifest.primary_query_ids)),
        "annotation_commitment": binding.verified_annotation.commitment,
        "query_ids": population,
        "case_ids": tuple(qi.evaluation_case_id for qi in source_inputs),
        "components": components,
        "policy_commitment": policy_digest,
        "bootstrap_commitment": authority.commitment,
        "input_commitments": {},
        "result_commitments": {},
    }
    cases = []
    for qi in source_inputs:
        for arm, identity in (
            ("a", ArmIdentity("trusted-text", "TEXT", "POINT", "route-a", "gen-a", "space-a")),
            ("b", ArmIdentity("trusted-image", "IMAGE", "POINT", "route-b", "gen-b", "space-b")),
        ):
            arm_input = replace(qi, policy=policy, arm_identity=identity)
            frozen["input_commitments"][(qi.query_id, arm)] = arm_input.input_commitment
            result = compute_query_metrics(
                arm_input, policy=policy,
                expected_input_commitment=frozen["input_commitments"][(qi.query_id, arm)],
            )
            frozen["result_commitments"][(qi.query_id, arm)] = query_metrics_result_commitment(result)
            if arm == "a":
                result_a = result
            else:
                result_b = result
        case_id = result_a.evaluation_case_id
        assert case_id == result_b.evaluation_case_id
        cases.append(PairedComparisonCase(
            case_id, components[result_a.query_id], result_a, result_b,
            frozen["result_commitments"][(result_a.query_id, "a")],
            frozen["result_commitments"][(result_b.query_id, "b")],
        ))
    return frozen, tuple(cases), config


def _caller_accepts_results(frozen, cases) -> bool:
    """Trusted caller verifies original commitments and contract before statistics."""
    from vip_fvs.eval_metrics import MetricInputContract

    if tuple(case.evaluation_case_id for case in cases) != frozen["case_ids"]:
        return False
    for case in cases:
        for arm, result in (("a", case.arm_a), ("b", case.arm_b)):
            if result.input_contract is not MetricInputContract.EVIDENCE_QUALIFIED:
                return False
            if not verify_query_metrics_result(
                result,
                expected_commitment=frozen["result_commitments"][(result.query_id, arm)],
            ):
                return False
            scope = result.comparison_scope
            if (scope.partition_commitment != frozen["partition_commitment"]
                    or scope.annotation_commitment != frozen["annotation_commitment"]
                    or scope.ordered_query_ids != frozen["query_ids"]):
                return False
            if case.component_id != frozen["components"].get(result.query_id):
                return False
    return True


def _unsafe_case(case, *, arm_a=None, arm_b=None, component_id=None):
    """Model replacement after the caller's commit point without dataclass revalidation."""
    changed = object.__new__(PairedComparisonCase)
    for name in ("evaluation_case_id", "component_id", "arm_a", "arm_b",
                 "arm_a_expected_commitment", "arm_b_expected_commitment"):
        value = getattr(case, name)
        if name == "arm_a" and arm_a is not None:
            value = arm_a
        elif name == "arm_b" and arm_b is not None:
            value = arm_b
        elif name == "component_id" and component_id is not None:
            value = component_id
        object.__setattr__(changed, name, value)
    return changed


def test_task7_trusted_caller_composes_authority_and_verifiable_reports() -> None:
    frozen, cases, config = _trusted_task7_execution()
    # Fixture authority holds these golden report roots before any report is
    # computed. They were independently checked against the synthetic fixture.
    expected_report_roots = {
        "paired": "4618814f87a1c0d01b703c445beb3c5b4f48ee91c09a591fac4c90bbf87edad2",
        "bootstrap": "89a267b4511b8de0f6d038b258b376ab75b5331a2977615d9ea2309ba1a23f2e",
        "aggregate": "e2585ac4a5c4c3afe978f0dab7d913f74deb331325a41bfed3364cd6a08dbb53",
    }
    assert _caller_accepts_results(frozen, cases)
    paired = compute_paired_comparison(cases)
    bootstrap = bootstrap_paired_components(cases, config=config)
    assert paired.nominal_case_count == len(frozen["query_ids"])
    assert paired.population_commitment == digest_json(cases[0].arm_a.comparison_scope.population_projection())
    assert bootstrap.independent_component_count == len({frozen["components"][qid] for qid in frozen["query_ids"]})
    assert bootstrap.authority_commitment == config.authority.commitment
    assert verify_paired_comparison_report(paired, expected_commitment=expected_report_roots["paired"])
    assert verify_bootstrap_uncertainty_report(bootstrap, expected_commitment=expected_report_roots["bootstrap"])
    aggregate = aggregate_query_metrics(tuple(case.arm_a for case in cases))
    assert aggregate.total_queries == len(frozen["query_ids"])
    assert verify_aggregate_report(aggregate, expected_commitment=expected_report_roots["aggregate"])
    from vip_fvs.eval_metrics import (
        _aggregate_projection, _bootstrap_uncertainty_projection,
        _paired_comparison_projection,
    )
    # An attacker can change content and recompute each embedded digest; the
    # pre-frozen caller roots still reject all three replacement reports.
    paired_forgery = replace(paired, mean_strict_rr_delta=type(paired.mean_strict_rr_delta)(ObservationStatus.OBSERVED, 9.0))
    object.__setattr__(paired_forgery, "report_commitment", digest_json(_paired_comparison_projection(paired_forgery)))
    bootstrap_forgery = replace(bootstrap, seed=bootstrap.seed + 1)
    object.__setattr__(bootstrap_forgery, "report_commitment", digest_json(_bootstrap_uncertainty_projection(bootstrap_forgery)))
    aggregate_forgery = replace(aggregate, total_queries=aggregate.total_queries + 1)
    object.__setattr__(aggregate_forgery, "report_commitment", digest_json(_aggregate_projection(aggregate_forgery)))
    assert not verify_paired_comparison_report(paired_forgery, expected_commitment=expected_report_roots["paired"])
    assert not verify_bootstrap_uncertainty_report(bootstrap_forgery, expected_commitment=expected_report_roots["bootstrap"])
    assert not verify_aggregate_report(aggregate_forgery, expected_commitment=expected_report_roots["aggregate"])
    assert aggregate.shared_scope_projection["partition_commitment"] == frozen["partition_commitment"]
    assert aggregate.shared_scope_projection["policy_digest"] == frozen["policy_commitment"]
    assert compute_paired_comparison(cases).report_commitment == paired.report_commitment
    assert bootstrap_paired_components(cases, config=config).report_commitment == bootstrap.report_commitment
    deltas = [float(case.arm_a.strict_rr.value) - float(case.arm_b.strict_rr.value)
              for case in cases if case.arm_a.strict_rr.value is not None and case.arm_b.strict_rr.value is not None]
    assert paired.mean_strict_rr_delta.value == pytest.approx(sum(deltas) / len(deltas))
    grouped = {}
    for case in cases:
        if case.arm_a.strict_rr.value is not None and case.arm_b.strict_rr.value is not None:
            grouped.setdefault(case.component_id, []).append(float(case.arm_a.strict_rr.value) - float(case.arm_b.strict_rr.value))
    component_ids = sorted(grouped)
    rng = random.Random(config.seed)
    sampled_means = []
    for _ in range(config.num_resamples):
        sampled_components = [component_ids[rng.randrange(len(component_ids))] for _ in component_ids]
        sampled_values = [value for component in sampled_components for value in grouped[component]]
        sampled_means.append(sum(sampled_values) / len(sampled_values))
    assert bootstrap.bootstrap_means == tuple(sorted(sampled_means))


@pytest.mark.parametrize("field,value", [
    ("judgment_content_commitment", "f" * 64),
    ("partition_commitment", "e" * 64),
])
def test_task7_postcommit_authority_mutation_refused_by_trusted_caller(field: str, value: str) -> None:
    frozen, cases, _ = _trusted_task7_execution()
    original = cases[0]
    changed_scope = replace(original.arm_a.comparison_scope, **{field: value})
    changed = replace(original.arm_a, comparison_scope=changed_scope)
    object.__setattr__(changed, "result_integrity_commitment", query_metrics_result_commitment(changed))
    replaced_case = _unsafe_case(original, arm_a=changed)
    mutated = (replaced_case, *cases[1:])
    assert not _caller_accepts_results(frozen, mutated)
    with pytest.raises(ValueError):
        compute_paired_comparison(mutated)


def test_task7_downgrade_and_replacement_commitment_refused_by_trusted_caller() -> None:
    frozen, cases, _ = _trusted_task7_execution()
    original = cases[0]
    downgraded = replace(original.arm_a)
    object.__setattr__(downgraded, "authority_binding", None)
    object.__setattr__(downgraded, "authority_binding_required", False)
    object.__setattr__(downgraded, "input_contract", MetricInputContract.LEGACY_SYNTHETIC)
    object.__setattr__(downgraded, "result_integrity_commitment", query_metrics_result_commitment(downgraded))
    assert not _caller_accepts_results(frozen, (_unsafe_case(original, arm_a=downgraded), *cases[1:]))

    replacement = replace(original.arm_a, emitted_candidate_count=original.arm_a.emitted_candidate_count + 1)
    object.__setattr__(replacement, "result_integrity_commitment", query_metrics_result_commitment(replacement))
    assert query_metrics_result_commitment(replacement) != frozen["result_commitments"][(replacement.query_id, "a")]
    assert not _caller_accepts_results(frozen, (_unsafe_case(original, arm_a=replacement), *cases[1:]))


def test_task7_frozen_input_commitment_refuses_judgment_mutation_before_metrics() -> None:
    from tests.vip_fvs.unit.test_eval_metrics import _authority_metric_inputs, _policy

    _, source_inputs = _authority_metric_inputs()
    trusted_input = source_inputs[0]
    original_commitment = trusted_input.input_commitment
    with pytest.raises(ValueError, match="verified records for this query|input commitment mismatch"):
        changed = replace(trusted_input, judgments=())
        compute_query_metrics(changed, policy=_policy(), expected_input_commitment=original_commitment)


def test_task8_actual_judgment_and_partition_content_mutations_refused_before_metrics() -> None:
    from tests.vip_fvs.unit.test_eval_metrics import _authority_metric_inputs, _policy
    binding, inputs = _authority_metric_inputs()
    trusted = inputs[0]
    original_root = trusted.authority_binding.judgment_expected_commitments[0][1]
    for changed_judgment in (
        replace(trusted.judgments[0], relevance=RelevanceLabel.IRRELEVANT),
        replace(trusted.judgments[0], movement_instance_id="forged-membership"),
    ):
        with pytest.raises(ValueError):
            mutated_judgments = replace(trusted, judgments=(changed_judgment, *trusted.judgments[1:]))
            compute_query_metrics(mutated_judgments, policy=_policy(), expected_input_commitment=trusted.input_commitment)
    mutated_partition = replace(binding.verified_partition.manifest,
        primary_query_ids=("forged-membership", *binding.verified_partition.manifest.primary_query_ids[1:]))
    assert not verify_partition_manifest_commitment(
        mutated_partition,
        expected_input_commitment=binding.verified_partition.manifest.input_commitment,
        expected_manifest_digest=binding.verified_partition.commitment,
    )
    assert original_root == binding.judgment_expected_commitments[0][1]
    changed_verified_partition = replace(binding.verified_partition, manifest=mutated_partition)
    changed_binding = replace(binding, verified_partition=changed_verified_partition)
    with pytest.raises(ValueError):
        changed_input = replace(trusted, authority_binding=changed_binding)
        compute_query_metrics(changed_input, policy=_policy(), expected_input_commitment=trusted.input_commitment)


def test_task8_unsupported_prefix_refused_and_paired_delta_is_nonzero() -> None:
    from tests.vip_fvs.unit.test_eval_metrics import _evidence_input, _j, _qinput, _rc

    unsupported = _evidence_input(
        status=RetrievalExecutionStatus.SUCCESS_TRUNCATED,
        ranking=(_rc(1, "M-01"),), prefix=1,
    )
    unsupported_result = compute_query_metrics(
        unsupported, policy=unsupported.policy,
        expected_input_commitment=unsupported.input_commitment,
    )
    assert unsupported_result.strict_precision_at[5].status is ObservationStatus.NOT_OBSERVED

    legacy_empty = _qinput("legacy-empty", (),
        (_j("legacy-empty", "M-01", RelevanceLabel.STRICT),),
        frozenset({"M-01"}), frozenset({"M-01"}))
    legacy_result = compute_query_metrics(legacy_empty, policy=legacy_empty.policy,
        expected_input_commitment=legacy_empty.input_commitment)
    assert legacy_result.strict_precision_at[1].status is ObservationStatus.OBSERVED
    assert legacy_result.strict_precision_at[1].value == 0.0

    from vip_fvs.eval_metrics import ArmIdentity
    gallery = frozenset({"M-01", "M-02"})
    judgments = (_j("delta-q", "M-01", RelevanceLabel.STRICT),
                 _j("delta-q", "M-02", RelevanceLabel.IRRELEVANT))
    base = _qinput("delta-q", (), judgments, gallery, gallery, case_id="delta-case")
    arm_a_input = replace(base, submitted_ranking=(_rc(1, "M-01"),), arm_identity=ArmIdentity("arm-a", "TEXT", "POINT", "route-a", "gen-a", "space-a"))
    arm_b_input = replace(base, submitted_ranking=(_rc(1, "M-02"), _rc(2, "M-01")), arm_identity=ArmIdentity("arm-b", "IMAGE", "POINT", "route-b", "gen-b", "space-b"))
    arm_a = compute_query_metrics(arm_a_input, policy=arm_a_input.policy, expected_input_commitment=arm_a_input.input_commitment)
    arm_b = compute_query_metrics(arm_b_input, policy=arm_b_input.policy, expected_input_commitment=arm_b_input.input_commitment)
    paired = compute_paired_comparison((PairedComparisonCase("delta-case", "component-delta", arm_a, arm_b),))
    assert paired.mean_strict_rr_delta.status is ObservationStatus.OBSERVED
    assert paired.mean_strict_rr_delta.value == pytest.approx(0.5)


@pytest.mark.parametrize("mutation", ["missing", "reordered", "component"])
def test_task7_trusted_caller_rejects_population_and_component_substitution(mutation: str) -> None:
    frozen, cases, _ = _trusted_task7_execution()
    if mutation == "missing":
        candidate = cases[:-1]
    elif mutation == "reordered":
        candidate = tuple(reversed(cases))
    else:
        candidate = (_unsafe_case(cases[0], component_id="forged-component"), *cases[1:])
    assert not _caller_accepts_results(frozen, candidate)
    with pytest.raises(ValueError):
        compute_paired_comparison(candidate)


def test_task7_report_recommitment_does_not_replace_original_caller_commitment() -> None:
    frozen, cases, config = _trusted_task7_execution()
    paired = compute_paired_comparison(cases)
    bootstrap = bootstrap_paired_components(cases, config=config)
    paired_original = paired.report_commitment
    bootstrap_original = bootstrap.report_commitment
    paired_changed = replace(paired, observed_case_count=paired.observed_case_count + 1)
    bootstrap_changed = replace(bootstrap, independent_component_count=bootstrap.independent_component_count + 1)
    # Even if a changed report's embedded digest is recalculated by an attacker,
    # the original caller-held commitment remains authoritative.
    from vip_fvs.eval_metrics import _paired_comparison_projection, _bootstrap_uncertainty_projection
    object.__setattr__(paired_changed, "report_commitment", digest_json(_paired_comparison_projection(paired_changed)))
    object.__setattr__(bootstrap_changed, "report_commitment", digest_json(_bootstrap_uncertainty_projection(bootstrap_changed)))
    assert not verify_paired_comparison_report(paired_changed, expected_commitment=paired_original)
    assert not verify_bootstrap_uncertainty_report(bootstrap_changed, expected_commitment=bootstrap_original)
